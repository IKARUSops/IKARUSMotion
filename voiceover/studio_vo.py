#!/usr/bin/env python3
"""Unified commercial-safe multi-model voiceover CLI backed by voiceover/voice_catalog.json."""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.request
import wave

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
VOICE_DIR = pathlib.Path(__file__).resolve().parent
CATALOG_PATH = VOICE_DIR / "voice_catalog.json"


def _load_catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _resolve_path(raw: str, base: pathlib.Path | None = None) -> pathlib.Path:
    p = pathlib.Path(raw).expanduser()
    if p.exists():
        return p.resolve()
    if base is not None:
        c = (base / raw).resolve()
        if c.exists():
            return c
    r = (REPO_ROOT / raw).resolve()
    if r.exists():
        return r
    sys.exit(f"File not found: {raw}")


def _parse_acts(raw: str | None) -> set[str] | None:
    if not raw:
        return None
    out = set()
    for part in raw.split(","):
        tok = part.strip().lower()
        if not tok:
            continue
        out.add(f"act{tok}" if tok.isdigit() else tok)
    return out


def parse_kokoro_blend(spec: str, valid_ids: set[str]) -> list[tuple[str, float]]:
    """Parse single Kokoro voice or blend ('af_heart(0.6)+af_bella(0.4)' or 'af_heart,af_bella')."""
    if not spec or not spec.strip():
        raise ValueError("Empty Kokoro voice spec")
    raw_parts = [p.strip() for p in re.split(r"[+,]", spec.strip()) if p.strip()]
    parsed: list[tuple[str, float]] = []
    pat = re.compile(r"^([a-z]{2}_[a-z0-9_]+)(?:\(([0-9]*\.?[0-9]+)\))?$", re.IGNORECASE)
    for part in raw_parts:
        m = pat.match(part)
        if not m:
            raise ValueError(f"Invalid Kokoro voice token: '{part}'")
        vid = m.group(1).lower()
        if vid not in valid_ids:
            raise ValueError(f"Unknown Kokoro voice ID '{vid}'. Run --list-voices --model kokoro")
        weight = float(m.group(2)) if m.group(2) is not None else 1.0
        if weight <= 0:
            raise ValueError(f"Kokoro voice weight must be > 0: '{part}'")
        parsed.append((vid, weight))
    total = sum(w for _, w in parsed)
    return [(vid, w / total) for vid, w in parsed]


def _measure_wav_dur(path: pathlib.Path) -> float:
    try:
        with wave.open(str(path), "rb") as wf:
            rate = wf.getframerate()
            return wf.getnframes() / float(rate) if rate else 0.0
    except Exception:
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True, text=True, check=False,
        )
        try:
            return float(res.stdout.strip())
        except ValueError:
            return 0.0


def _write_config_with_vo(
    script_data: dict,
    out_dir: pathlib.Path,
    script_path: pathlib.Path,
    duck_db: float | None = None,
    vo_gain: float | None = None,
    music_gain: float | None = None,
    vo_polish: bool | None = None,
) -> pathlib.Path:
    base_rel = script_data.get("base_config", "templates/saas_launch/config.json")
    base_path = pathlib.Path(base_rel)
    if not base_path.is_absolute():
        cand = (REPO_ROOT / base_path).resolve()
        base_path = cand if cand.exists() else (script_path.resolve().parent / base_path).resolve()
    cfg = json.loads(base_path.read_text(encoding="utf-8"))
    mix = script_data.get("mix", {})
    cfg["duck_db"] = float(mix.get("duck_db", -8.5)) if duck_db is None else float(duck_db)
    cfg["vo_gain"] = float(mix.get("vo_gain", 1.0)) if vo_gain is None else float(vo_gain)
    cfg["music_gain_with_vo"] = float(mix.get("music_gain_with_vo", 0.78)) if music_gain is None else float(music_gain)
    cfg["vo_polish"] = bool(mix.get("vo_polish", True)) if vo_polish is None else bool(vo_polish)
    cfg["voiceover"] = [
        {
            "id": cue["id"],
            "file": str((out_dir / cue["file"]).resolve()),
            "at": float(cue["at"]),
            "max_dur": float(cue["max_dur"]),
            "gain": float(cue.get("gain", 1.0)),
            "trim_silence": bool(cue.get("trim_silence", True)),
        }
        for cue in script_data["cues"]
    ]
    out_cfg = out_dir / "config_with_vo.json"
    out_cfg.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_cfg


def _maybe_remux(args, out_cfg: pathlib.Path, duck_db, vo_gain, music_gain, no_polish) -> None:
    if not args.apply_to_video:
        return
    apply_py = VOICE_DIR / "apply_vo.py"
    cmd = [
        sys.executable, str(apply_py),
        "--config", str(out_cfg),
        "--video", str(args.apply_to_video),
        "--out", str(args.out_video),
    ]
    if duck_db is not None:
        cmd += ["--duck-db", str(duck_db)]
    if vo_gain is not None:
        cmd += ["--vo-gain", str(vo_gain)]
    if music_gain is not None:
        cmd += ["--music-gain", str(music_gain)]
    if no_polish:
        cmd.append("--no-polish")
    print(f"remuxing voiceover onto {args.apply_to_video} -> {args.out_video} ...")
    subprocess.run(cmd, check=True)


def _list_models(catalog: dict) -> None:
    print("Commercial-safe voiceover models:")
    for m in catalog["models"]:
        print(f"  - {m['id']:<12} | {m['name']} | {m['license']}")
        print(f"    VRAM: {m['vram_gb']} | Langs: {', '.join(m['languages'])}")
        print(f"    Best: {m['strengths']}")
    print("\nBlocked / non-commercial models (never use for paid client deliveries):")
    for b in catalog["blocked_models"]:
        print(f"  - {b['name']}: {b['reason']}")


def _list_casts(catalog: dict) -> None:
    print("Client personalization casting presets (--cast <id>):")
    for p in catalog["casting_presets"]:
        prim = f"{p['primary']['model']}:{p['primary']['voice']}"
        back = f"{p['backup']['model']}:{p['backup']['voice']}"
        print(f"  - {p['id']:<22} | {p['label']}")
        print(f"    Primary: {prim:<38} Backup: {back} | duck={p['duck_db']} dB")
        print(f"    Clients: {', '.join(p['client_types'])}")


def _lang_match(item_lang: str, want: str | None) -> bool:
    if not want:
        return True
    w = want.lower()
    il = item_lang.lower()
    return il == w or il.startswith(w + "-") or (w == "en" and il.startswith("en"))


def _list_voices(catalog: dict, model: str, lang: str | None) -> None:
    show = model.lower()
    if show in ("all", "qwen3", "qwen3-design"):
        if not lang or any(_lang_match(l, lang) for l in ("en", "zh", "ja", "ko", "de", "fr", "ru", "pt", "es", "it")):
            print("\n[Qwen3-TTS CustomVoice speakers (9)]")
            for v in catalog["voices"]["qwen3_custom"]:
                if lang and not _lang_match(v["native_lang"], lang) and not any(_lang_match(x, lang) for x in v["languages"]):
                    continue
                print(f"  qwen3:{v['id']:<10} | {v['gender']:<6} | native={v['native_lang']:<10} | {v['timbre']}")
            print("\n[Qwen3-TTS VoiceDesign presets (8)]")
            for v in catalog["voices"]["qwen3_design_presets"]:
                if lang and not _lang_match("en", lang):
                    continue
                print(f"  qwen3-design:{v['id']:<24} | {v['gender']:<6} | {v['best_for']}")

    if show in ("all", "orpheus"):
        rows = [v for v in catalog["voices"]["orpheus"] if _lang_match(v["lang"], lang)]
        if rows:
            print(f"\n[Orpheus TTS 3B voices ({len(rows)} shown / 25 total)]")
            for v in rows:
                rank = f"rank {v['realism_rank']}" if v["realism_rank"] else "multilingual"
                print(f"  orpheus:{v['id']:<10} | {v['lang']:<3} | {v['gender']:<6} | {rank:<12} | {v['timbre']}")
            print(f"  Emotive tags: {' '.join(catalog['voices']['orpheus_tags'])}")

    if show in ("all", "kokoro"):
        rows = [v for v in catalog["voices"]["kokoro"] if _lang_match(v["lang"], lang)]
        if rows:
            print(f"\n[Kokoro-82M voices ({len(rows)} shown / 54 total)]")
            for v in rows:
                f0 = f"{v['f0_hz']}Hz" if v["f0_hz"] else "-"
                print(f"  kokoro:{v['id']:<14} | {v['lang']:<5} | {v['gender']:<6} | grade={v['grade']:<8} | F0={f0:<6} | {v['timbre']}")
            if not lang or _lang_match("en-us", lang) or _lang_match("en-gb", lang):
                print("  Curated blends:")
                for b in catalog["voices"]["kokoro_blends"]:
                    print(f"    kokoro:{b['id']:<34} | {b['best_for']}")

    if show in ("all", "indextts25"):
        if not lang or any(_lang_match(x, lang) for x in ("en", "zh", "ja", "es", "ar")):
            print("\n[IndexTTS-2.5 emotion vector profiles (4)]")
            print(f"  Axis order: {catalog['voices']['indextts25_axis_order']}")
            for p in catalog["voices"]["indextts25_profiles"]:
                print(f"  indextts25:{p['id']:<20} | {p['emo_vector']} | {p['best_for']}")

    if show in ("all", "dia"):
        if not lang or _lang_match("en", lang):
            print("\n[Nari Labs Dia 1.6B dialogue templates (2)]")
            for t in catalog["voices"]["dia_templates"]:
                print(f"  dia:{t['id']:<22} | cues={','.join(t['cues'])} | {t['best_for']}")


def _orpheus_http_tts(api_url: str, text: str, voice: str, out_wav: pathlib.Path) -> None:
    payload = json.dumps({
        "model": "orpheus",
        "input": text,
        "voice": voice,
        "response_format": "wav",
    }).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            audio = resp.read()
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Orpheus API request failed at {api_url}: {exc}. Start LM Studio + Orpheus-FastAPI first."
        ) from exc
    if len(audio) < 44:
        raise RuntimeError(f"Orpheus API returned tiny/empty audio ({len(audio)} bytes) for voice '{voice}'")
    out_wav.write_bytes(audio)


def _resolve_emo_vector(raw: str | None, catalog: dict) -> list[float] | None:
    if not raw:
        return None
    profiles = {p["id"]: p["emo_vector"] for p in catalog["voices"]["indextts25_profiles"]}
    if raw in profiles:
        return list(profiles[raw])
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if len(parts) != 8:
        raise ValueError(
            f"--emo-vector must be a preset name ({', '.join(profiles)}) or exactly 8 comma-separated floats"
        )
    return [float(x) for x in parts]


def _run_qwen_delegated(args, model_kind: str, voice: str, catalog: dict, out_dir: pathlib.Path, script_path: pathlib.Path, out_cfg: pathlib.Path, duck_db, vo_gain, music_gain, no_polish) -> None:
    gen_py = VOICE_DIR / "generate_qwen3_vo.py"
    cmd = [
        sys.executable, str(gen_py),
        "--script", str(script_path),
        "--out-dir", str(out_dir),
        "--preset", args.preset,
        "--seed", str(args.seed),
    ]
    if args.acts:
        cmd += ["--acts", args.acts]
    if args.dry_run:
        cmd.append("--dry-run")

    design_map = {p["id"]: p for p in catalog["voices"]["qwen3_design_presets"]}
    if model_kind == "qwen3-design":
        cmd += ["--mode", "design-clone"]
        if voice in design_map:
            preset = design_map[voice]
            cmd += ["--design-instruct", preset["instruct"], "--design-text", preset["ref_text"]]
    elif model_kind == "qwen3-clone":
        cmd += ["--mode", "clone"]
        if not args.ref_audio:
            sys.exit("--model qwen3-clone requires --ref-audio")
        cmd += ["--ref-audio", str(args.ref_audio)]
        if args.ref_text:
            cmd += ["--ref-text", args.ref_text]
        else:
            cmd.append("--x-vector-only")
    else:
        valid_speakers = {v["id"] for v in catalog["voices"]["qwen3_custom"]}
        if voice not in valid_speakers:
            sys.exit(f"Unknown Qwen3 CustomVoice speaker '{voice}'. Valid: {sorted(valid_speakers)}")
        cmd += ["--mode", "custom", "--speaker", voice]

    subprocess.run(cmd, check=True)
    if not args.dry_run:
        _maybe_remux(args, out_cfg, duck_db, vo_gain, music_gain, no_polish)


def _run_cues_orpheus(args, voice: str, catalog: dict, selected_cues: list[dict], out_dir: pathlib.Path, out_cfg: pathlib.Path, duck_db, vo_gain, music_gain, no_polish) -> None:
    valid_map = {v["id"]: v for v in catalog["voices"]["orpheus"]}
    if voice not in valid_map:
        sys.exit(f"Unknown Orpheus voice '{voice}'. Run --list-voices --model orpheus")
    vinfo = valid_map[voice]
    if args.dry_run:
        print(f"dry-run OK: model=orpheus, voice={voice} ({vinfo['lang']}, {vinfo['timbre']})")
        print(f"  api_url={args.api_url}, gguf={vinfo['model_gguf']}")
        print(f"  selected cues: {[c['id'] for c in selected_cues]}")
        print(f"  wrote config: {out_cfg}")
        return
    for cue in selected_cues:
        out_wav = out_dir / cue["file"]
        _orpheus_http_tts(args.api_url, cue["text"], voice, out_wav)
        dur = _measure_wav_dur(out_wav)
        status = "OK" if dur <= float(cue["max_dur"]) else f"OVERRUN (+{dur - float(cue['max_dur']):.2f}s)"
        print(f"  [{cue['id']}] {out_wav.name} ({dur:.2f}s / max {cue['max_dur']:.2f}s) -> {status}")
    _maybe_remux(args, out_cfg, duck_db, vo_gain, music_gain, no_polish)


def _run_cues_kokoro(args, voice_spec: str, catalog: dict, selected_cues: list[dict], out_dir: pathlib.Path, out_cfg: pathlib.Path, duck_db, vo_gain, music_gain, no_polish) -> None:
    valid_ids = {v["id"] for v in catalog["voices"]["kokoro"]}
    blend = parse_kokoro_blend(voice_spec, valid_ids)
    lang_code = args.kokoro_lang or blend[0][0][0]
    if args.dry_run:
        print(f"dry-run OK: model=kokoro, voice={voice_spec}, lang_code={lang_code}, speed={args.speed}")
        print(f"  normalized blend: {[(v, round(w, 3)) for v, w in blend]}")
        print(f"  selected cues: {[c['id'] for c in selected_cues]}")
        print(f"  wrote config: {out_cfg}")
        return
    try:
        import numpy as np
        import soundfile as sf
        import torch
        from kokoro import KPipeline
    except ImportError as exc:
        sys.exit(f"Missing Kokoro dependency ({exc}). Install: pip install kokoro soundfile torch")

    pipeline = KPipeline(lang_code=lang_code)
    if len(blend) == 1:
        voice_arg = blend[0][0]
    else:
        packs = [pipeline.load_single_voice(vid) * weight for vid, weight in blend]
        voice_arg = torch.sum(torch.stack(packs), dim=0)

    for cue in selected_cues:
        chunks = [audio for _, _, audio in pipeline(cue["text"], voice=voice_arg, speed=args.speed)]
        if not chunks:
            sys.exit(f"Kokoro produced empty audio for cue '{cue['id']}'")
        full = np.concatenate([np.asarray(c, dtype=np.float32) for c in chunks])
        out_wav = out_dir / cue["file"]
        sf.write(str(out_wav), full, 24000)
        dur = len(full) / 24000.0
        status = "OK" if dur <= float(cue["max_dur"]) else f"OVERRUN (+{dur - float(cue['max_dur']):.2f}s)"
        print(f"  [{cue['id']}] {out_wav.name} ({dur:.2f}s / max {cue['max_dur']:.2f}s) -> {status}")
    _maybe_remux(args, out_cfg, duck_db, vo_gain, music_gain, no_polish)


def _run_cues_indextts(args, voice: str, catalog: dict, selected_cues: list[dict], out_dir: pathlib.Path, out_cfg: pathlib.Path, duck_db, vo_gain, music_gain, no_polish) -> None:
    if not (0.5 <= args.duration_factor <= 2.0):
        sys.exit("--duration-factor must be between 0.5 and 2.0")
    raw_vec = args.emo_vector
    if not raw_vec and voice in {p["id"] for p in catalog["voices"]["indextts25_profiles"]}:
        raw_vec = voice
    emo_vector = _resolve_emo_vector(raw_vec, catalog)
    if not args.ref_audio:
        sys.exit("--model indextts25 requires --ref-audio <clean_speaker.wav>")
    if args.dry_run:
        print(f"dry-run OK: model=indextts25, ref_audio={args.ref_audio}, lang={args.lang}")
        print(f"  duration_factor={args.duration_factor}, emo_alpha={args.emo_alpha}, emo_vector={emo_vector}, use_emo_text={args.use_emo_text}")
        print(f"  use_qwen_emo={bool(args.use_emo_text)} (required for IndexTTS-2.5 use_emo_text)")
        print(f"  selected cues: {[c['id'] for c in selected_cues]}")
        print(f"  wrote config: {out_cfg}")
        return

    it_dir = pathlib.Path(args.indextts_dir).expanduser().resolve()
    if it_dir.exists() and str(it_dir) not in sys.path:
        sys.path.insert(0, str(it_dir))
    is_v25 = True
    try:
        from indextts.infer_v2_5 import IndexTTS2
    except ImportError:
        try:
            from indextts.infer_v2 import IndexTTS2
            is_v25 = False
        except ImportError as exc:
            sys.exit(f"IndexTTS not found ({exc}). Set --indextts-dir or INDEXTTS_DIR (see RTX3060_PC_GUIDE.md).")

    ckpt_dir = it_dir / ("checkpoints" if is_v25 else "checkpoints_2")
    cfg_file = ckpt_dir / "config.yaml"
    if is_v25:
        tts = IndexTTS2(
            cfg_path=str(cfg_file),
            model_dir=str(ckpt_dir),
            use_bf16=True,
            use_qwen_emo=bool(args.use_emo_text),
        )
    else:
        tts = IndexTTS2(cfg_path=str(cfg_file), model_dir=str(ckpt_dir), use_fp16=False, use_cuda_kernel=False, use_deepspeed=False)

    for cue in selected_cues:
        out_wav = out_dir / cue["file"]
        kwargs = {
            "spk_audio_prompt": str(args.ref_audio),
            "text": cue["text"],
            "output_path": str(out_wav),
            "verbose": False,
        }
        if is_v25:
            kwargs["lang"] = args.lang.upper()
            kwargs["duration_factor"] = float(args.duration_factor)
        if args.emo_audio:
            kwargs["emo_audio_prompt"] = str(args.emo_audio)
            kwargs["emo_alpha"] = float(args.emo_alpha)
        elif emo_vector is not None:
            kwargs["emo_vector"] = emo_vector
            kwargs["use_random"] = False
        elif args.use_emo_text:
            kwargs["use_emo_text"] = True
            kwargs["emo_alpha"] = float(args.emo_alpha)
        tts.infer(**kwargs)
        dur = _measure_wav_dur(out_wav)
        status = "OK" if dur <= float(cue["max_dur"]) else f"OVERRUN (+{dur - float(cue['max_dur']):.2f}s)"
        print(f"  [{cue['id']}] {out_wav.name} ({dur:.2f}s / max {cue['max_dur']:.2f}s) -> {status}")
    _maybe_remux(args, out_cfg, duck_db, vo_gain, music_gain, no_polish)


def _format_dia_text(text: str) -> str:
    if "[S1]" in text or "[S2]" in text:
        return text
    return f"[S1] {text.strip()} [S1]"


def _run_cues_dia(args, voice: str, catalog: dict, selected_cues: list[dict], out_dir: pathlib.Path, out_cfg: pathlib.Path, duck_db, vo_gain, music_gain, no_polish) -> None:
    tmpl_map = {t["id"]: t for t in catalog["voices"]["dia_templates"]}
    if args.dry_run:
        print(f"dry-run OK: model=dia, checkpoint=nari-labs/Dia-1.6B-0626, voice_template={voice}")
        if voice in tmpl_map:
            print(f"  template sample: {tmpl_map[voice]['sample']}")
        for c in selected_cues:
            print(f"  - {c['id']}: {_format_dia_text(c['text'])}")
        print(f"  wrote config: {out_cfg}")
        return
    try:
        import torch
        from transformers import AutoProcessor, DiaForConditionalGeneration
    except ImportError as exc:
        sys.exit(f"Missing Dia dependency ({exc}). Install transformers from git main and torch CUDA.")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device != "cuda":
        print("warning: Dia 1.6B upstream recommends CUDA GPU (no fast CPU fallback).", file=sys.stderr)
    checkpoint = "nari-labs/Dia-1.6B-0626"
    processor = AutoProcessor.from_pretrained(checkpoint)
    model = DiaForConditionalGeneration.from_pretrained(
        checkpoint,
        torch_dtype=torch.bfloat16 if device == "cuda" else torch.float32,
    ).to(device)

    for idx, cue in enumerate(selected_cues):
        torch.manual_seed(args.seed + idx * 100)
        prompt_text = _format_dia_text(cue["text"])
        inputs = processor(text=[prompt_text], padding=True, return_tensors="pt").to(device)
        outputs = model.generate(**inputs, max_new_tokens=3072, guidance_scale=3.0, temperature=1.8, top_p=0.90, top_k=45)
        decoded = processor.batch_decode(outputs)
        out_wav = out_dir / cue["file"]
        processor.save_audio(decoded, str(out_wav))
        dur = _measure_wav_dur(out_wav)
        status = "OK" if dur <= float(cue["max_dur"]) else f"OVERRUN (+{dur - float(cue['max_dur']):.2f}s)"
        print(f"  [{cue['id']}] {out_wav.name} ({dur:.2f}s / max {cue['max_dur']:.2f}s) -> {status}")
    _maybe_remux(args, out_cfg, duck_db, vo_gain, music_gain, no_polish)


def _print_human_adobe_guide(script_data: dict, duck_db: float, music_gain: float) -> None:
    print("Selected workflow: human_adobe (100% commercial-safe human voice + free Adobe Podcast Enhance Speech v2)")
    print("1. Record one continuous clip (15 cm from phone mic, 1s pause between lines) using:")
    lines = script_data.get("bangla_human_script") or script_data.get("cues", [])
    for row in lines:
        print(f"   [{row['id']} @ {row['at']:.2f}s / max {row['max_dur']:.2f}s] {row['text']}")
    print("2. Clean the clip for free at https://podcast.adobe.com/en/enhance and save to voiceover/recordings/demo_enhanced.wav")
    print("3. Run:")
    print(f"   python voiceover/apply_vo.py --single-vo voiceover/recordings/demo_enhanced.wav --offset 0.25 --duck-db {duck_db} --music-gain {music_gain} --no-polish --video docs/assets/demo_launch_16x9.mp4 --out out/demo_launch_16x9_vo.mp4")


def _run_audition(args, catalog: dict, pairs: list[str], line: str, out_dir: pathlib.Path) -> None:
    aud_dir = out_dir / "auditions"
    aud_dir.mkdir(parents=True, exist_ok=True)
    print(f"Auditioning {len(pairs)} voice(s) on: \"{line}\"")
    for raw in pairs:
        if ":" not in raw:
            sys.exit(f"Audition item must be model:voice, got '{raw}'")
        model_id, voice_id = raw.split(":", 1)
        model_id = model_id.strip().lower()
        voice_id = voice_id.strip()
        safe_voice = re.sub(r"[^a-zA-Z0-9_-]+", "_", voice_id)
        out_wav = aud_dir / f"{model_id}_{safe_voice}.wav"

        if args.dry_run:
            if model_id == "kokoro":
                parse_kokoro_blend(voice_id, {v["id"] for v in catalog["voices"]["kokoro"]})
            elif model_id == "orpheus" and voice_id not in {v["id"] for v in catalog["voices"]["orpheus"]}:
                sys.exit(f"Unknown Orpheus audition voice '{voice_id}'")
            elif model_id == "qwen3" and voice_id not in {v["id"] for v in catalog["voices"]["qwen3_custom"]}:
                sys.exit(f"Unknown Qwen3 audition speaker '{voice_id}'")
            print(f"  dry-run [OK] {model_id}:{voice_id} -> {out_wav}")
            continue

        tmp_script = aud_dir / f"_tmp_{model_id}_{safe_voice}.json"
        tmp_data = {
            "base_config": "templates/saas_launch/config.json",
            "language": args.language or "English",
            "default_speaker": voice_id if model_id == "qwen3" else "Ryan",
            "cues": [{
                "id": "act1",
                "file": out_wav.name,
                "at": 0.25,
                "max_dur": 8.0,
                "gain": 1.0,
                "trim_silence": True,
                "text": line,
                "instruct": "Warm, natural studio voice, authentic conversational pace.",
            }],
        }
        tmp_script.write_text(json.dumps(tmp_data, indent=2, ensure_ascii=False), encoding="utf-8")
        try:
            tmp_cfg = _write_config_with_vo(tmp_data, aud_dir, tmp_script)
            if model_id in ("qwen3", "qwen3-design", "qwen3-clone"):
                _run_qwen_delegated(args, model_id, voice_id, catalog, aud_dir, tmp_script, tmp_cfg, None, None, None, False)
            elif model_id == "orpheus":
                _run_cues_orpheus(args, voice_id, catalog, tmp_data["cues"], aud_dir, tmp_cfg, None, None, None, False)
            elif model_id == "kokoro":
                _run_cues_kokoro(args, voice_id, catalog, tmp_data["cues"], aud_dir, tmp_cfg, None, None, None, False)
            elif model_id == "indextts25":
                _run_cues_indextts(args, voice_id, catalog, tmp_data["cues"], aud_dir, tmp_cfg, None, None, None, False)
            elif model_id == "dia":
                _run_cues_dia(args, voice_id, catalog, tmp_data["cues"], aud_dir, tmp_cfg, None, None, None, False)
            elif model_id == "human_adobe":
                _print_human_adobe_guide(tmp_data, -8.5, 0.78)
            else:
                sys.exit(f"Unsupported audition model '{model_id}'")
        finally:
            if tmp_script.exists():
                tmp_script.unlink()
            cfg_tmp = aud_dir / "config_with_vo.json"
            if cfg_tmp.exists():
                cfg_tmp.unlink()


def main() -> None:
    ap = argparse.ArgumentParser(description="Unified commercial-safe multi-model voiceover CLI.")
    ap.add_argument("--list-models", action="store_true", help="List all supported commercial-safe and blocked models")
    ap.add_argument("--list-voices", action="store_true", help="List voices from voice_catalog.json")
    ap.add_argument("--list-casts", action="store_true", help="List all 12 client personalization casting presets")
    ap.add_argument("--model", default=None, help="qwen3 | qwen3-design | qwen3-clone | orpheus | kokoro | indextts25 | dia | human_adobe | all")
    ap.add_argument("--voice", default=None, help="Voice ID, VoiceDesign preset, IndexTTS emo profile, Dia template, or Kokoro blend")
    ap.add_argument("--cast", default=None, help="Client personalization preset ID from --list-casts")
    ap.add_argument("--audition", default=None, help="Sample line to synthesize across multiple voices")
    ap.add_argument("--voices", default=None, help="Comma-separated model:voice pairs for --audition")
    ap.add_argument("--audition-cast", default=None, help="Audition primary + backup voices from a casting preset")
    ap.add_argument("--lang", default="EN", help="Filter for --list-voices, or IndexTTS-2.5 language (EN/ZH/JA/ES/AR)")
    ap.add_argument("--language", default=None, help="Override language for audition/script")
    ap.add_argument("--script", default="voiceover/script_demo_24s.json", help="Timed script JSON path")
    ap.add_argument("--out-dir", default="voiceover/out", help="Output directory for generated WAVs and config_with_vo.json")
    ap.add_argument("--acts", default=None, help="Comma-separated cue subset, e.g. 2,5")
    ap.add_argument("--seed", type=int, default=42, help="Base random seed")
    ap.add_argument("--preset", choices=("12gb", "4gb"), default="12gb", help="Qwen3-TTS VRAM preset")
    ap.add_argument("--api-url", default=os.environ.get("ORPHEUS_API_URL", "http://127.0.0.1:5005/v1/audio/speech"), help="Orpheus-FastAPI /v1/audio/speech endpoint")
    ap.add_argument("--speed", type=float, default=1.0, help="Kokoro speed factor (saturates near 2.2)")
    ap.add_argument("--kokoro-lang", default=None, help="Override Kokoro lang_code (a/b/j/z/e/f/h/i/p)")
    ap.add_argument("--ref-audio", default=None, help="Speaker reference WAV for qwen3-clone or indextts25")
    ap.add_argument("--ref-text", default=None, help="Exact transcript for qwen3-clone")
    ap.add_argument("--indextts-dir", default=os.environ.get("INDEXTTS_DIR", str(REPO_ROOT.parent / "index-tts")), help="Path to local index-tts clone")
    ap.add_argument("--emo-audio", default=None, help="Separate emotion reference clip for indextts25")
    ap.add_argument("--emo-alpha", type=float, default=0.75, help="Emotion intensity for indextts25 (0.0-1.0)")
    ap.add_argument("--emo-vector", default=None, help="IndexTTS-2.5 preset name or 8 comma-separated floats")
    ap.add_argument("--use-emo-text", action="store_true", help="Enable text-inferred emotion in IndexTTS-2.5 (sets use_qwen_emo=True)")
    ap.add_argument("--duration-factor", type=float, default=1.0, help="IndexTTS-2.5 speed/duration factor (0.5-2.0)")
    ap.add_argument("--duck-db", type=float, default=None, help="Override sidechain duck depth in dB")
    ap.add_argument("--vo-gain", type=float, default=None, help="Override voiceover gain")
    ap.add_argument("--music-gain", type=float, default=None, help="Override music gain when voiceover is active")
    ap.add_argument("--no-polish", action="store_true", help="Disable internal vocal EQ/compression")
    ap.add_argument("--dry-run", action="store_true", help="Validate config, voices, and paths without loading GPU models")
    ap.add_argument("--apply-to-video", default=None, help="Optional MP4 path to remux voiceover onto")
    ap.add_argument("--out-video", default="out/demo_launch_16x9_vo.mp4", help="Output MP4 path when --apply-to-video is used")
    args = ap.parse_args()

    catalog = _load_catalog()

    if args.list_models:
        _list_models(catalog)
        return
    if args.list_casts:
        _list_casts(catalog)
        return
    if args.list_voices:
        lang_filter = None if args.lang == "EN" and "--lang" not in sys.argv else args.lang
        _list_voices(catalog, args.model or "all", lang_filter)
        return

    out_dir = pathlib.Path(args.out_dir).expanduser()
    if not out_dir.is_absolute():
        out_dir = (pathlib.Path.cwd() / out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    cast_map = {p["id"]: p for p in catalog["casting_presets"]}

    if args.audition or args.audition_cast:
        line = args.audition or "Great businesses shouldn't look invisible online. Request your free preview today."
        if args.audition_cast:
            if args.audition_cast not in cast_map:
                sys.exit(f"Unknown preset '{args.audition_cast}'. Run --list-casts")
            cp = cast_map[args.audition_cast]
            pairs = [
                f"{cp['primary']['model']}:{cp['primary']['voice']}",
                f"{cp['backup']['model']}:{cp['backup']['voice']}",
            ]
        else:
            if not args.voices:
                sys.exit("--audition requires --voices 'model:voice,model:voice'")
            pairs = [p.strip() for p in args.voices.split(",") if p.strip()]
        _run_audition(args, catalog, pairs, line, out_dir)
        return

    duck_db = args.duck_db
    music_gain = args.music_gain
    vo_gain = args.vo_gain
    model_id = args.model
    voice_id = args.voice

    if args.cast:
        if args.cast not in cast_map:
            sys.exit(f"Unknown casting preset '{args.cast}'. Run --list-casts")
        cp = cast_map[args.cast]
        model_id = model_id or cp["primary"]["model"]
        voice_id = voice_id or cp["primary"]["voice"]
        duck_db = cp["duck_db"] if duck_db is None else duck_db
        music_gain = cp["music_gain_with_vo"] if music_gain is None else music_gain
        print(f"cast preset: {cp['id']} ({cp['label']}) -> {model_id}:{voice_id}")

    if not model_id:
        ap.error("Specify --list-models, --list-voices, --list-casts, --cast, --audition, or --model")

    model_id = model_id.lower()
    script_path = _resolve_path(args.script)
    script_data = json.loads(script_path.read_text(encoding="utf-8"))
    cues = script_data.get("cues", [])
    if not cues:
        sys.exit(f"No cues found in {script_path}")
    wanted = _parse_acts(args.acts)
    selected_cues = [c for c in cues if wanted is None or c["id"].lower() in wanted]
    if not selected_cues:
        sys.exit(f"No matching cues for --acts {args.acts}")

    if model_id == "human_adobe":
        _print_human_adobe_guide(script_data, -8.5 if duck_db is None else duck_db, 0.78 if music_gain is None else music_gain)
        return

    default_voices = {
        "qwen3": script_data.get("default_speaker", "Ryan"),
        "qwen3-design": "founder_warm_male",
        "qwen3-clone": "custom_clone",
        "orpheus": "tara",
        "kokoro": "af_heart",
        "indextts25": "warm_founder",
        "dia": "customer_vs_founder",
    }
    if model_id not in default_voices:
        sys.exit(f"Unsupported --model '{model_id}'. Valid: {', '.join(default_voices)} or human_adobe")
    voice_id = voice_id or default_voices[model_id]

    out_cfg = _write_config_with_vo(
        script_data, out_dir, script_path,
        duck_db=duck_db, vo_gain=vo_gain, music_gain=music_gain,
        vo_polish=(False if args.no_polish else None),
    )

    if model_id in ("qwen3", "qwen3-design", "qwen3-clone"):
        _run_qwen_delegated(args, model_id, voice_id, catalog, out_dir, script_path, out_cfg, duck_db, vo_gain, music_gain, args.no_polish)
    elif model_id == "orpheus":
        _run_cues_orpheus(args, voice_id, catalog, selected_cues, out_dir, out_cfg, duck_db, vo_gain, music_gain, args.no_polish)
    elif model_id == "kokoro":
        _run_cues_kokoro(args, voice_id, catalog, selected_cues, out_dir, out_cfg, duck_db, vo_gain, music_gain, args.no_polish)
    elif model_id == "indextts25":
        _run_cues_indextts(args, voice_id, catalog, selected_cues, out_dir, out_cfg, duck_db, vo_gain, music_gain, args.no_polish)
    elif model_id == "dia":
        _run_cues_dia(args, voice_id, catalog, selected_cues, out_dir, out_cfg, duck_db, vo_gain, music_gain, args.no_polish)


if __name__ == "__main__":
    main()
