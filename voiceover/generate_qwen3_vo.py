#!/usr/bin/env python3
"""Local Apache 2.0 Qwen3-TTS voiceover generator for RTX 3060 12GB (with 4GB fallback)."""
import argparse
import gc
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def _pick_attn_impl() -> str:
    """Use flash_attention_2 only when installed; otherwise fall back safely to sdpa."""
    if importlib.util.find_spec("flash_attn") is not None:
        return "flash_attention_2"
    return "sdpa"


def _pick_dtype(torch_mod, override: str):
    if override == "bf16":
        return torch_mod.bfloat16
    if override == "fp16":
        return torch_mod.float16
    if override == "fp32":
        return torch_mod.float32
    if torch_mod.cuda.is_available():
        major, _ = torch_mod.cuda.get_device_capability(0)
        return torch_mod.bfloat16 if major >= 8 else torch_mod.float16
    return torch_mod.float32


def _model_id(mode: str, preset: str) -> str:
    size = "0.6B" if preset == "4gb" else "1.7B"
    if mode == "custom":
        return f"Qwen/Qwen3-TTS-12Hz-{size}-CustomVoice"
    if mode == "clone":
        return f"Qwen/Qwen3-TTS-12Hz-{size}-Base"
    return "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign"


def _parse_acts(raw: str | None) -> set[str] | None:
    if not raw:
        return None
    wanted = set()
    for part in raw.split(","):
        tok = part.strip().lower()
        if not tok:
            continue
        if tok.isdigit():
            wanted.add(f"act{tok}")
        else:
            wanted.add(tok)
    return wanted


def _write_config_with_vo(script_data: dict, out_dir: pathlib.Path, script_path: pathlib.Path) -> pathlib.Path:
    base_rel = script_data.get("base_config", "templates/saas_launch/config.json")
    base_path = pathlib.Path(base_rel)
    if not base_path.is_absolute():
        candidate = (REPO_ROOT / base_path).resolve()
        if candidate.exists():
            base_path = candidate
        else:
            base_path = (script_path.resolve().parent / base_path).resolve()
    cfg = json.loads(base_path.read_text(encoding="utf-8"))

    # Copy/rewrite asset paths relative to out_dir so templates/saas_launch/render.py still finds assets if needed
    mix = script_data.get("mix", {})
    cfg["duck_db"] = float(mix.get("duck_db", -8.5))
    cfg["vo_gain"] = float(mix.get("vo_gain", 1.0))
    cfg["music_gain_with_vo"] = float(mix.get("music_gain_with_vo", 0.78))
    cfg["vo_polish"] = bool(mix.get("vo_polish", True))

    vo_cues = []
    for cue in script_data["cues"]:
        wav_path = (out_dir / cue["file"]).resolve()
        vo_cues.append({
            "id": cue["id"],
            "file": str(wav_path),
            "at": float(cue["at"]),
            "max_dur": float(cue["max_dur"]),
            "gain": float(cue.get("gain", 1.0)),
            "trim_silence": bool(cue.get("trim_silence", True)),
        })
    cfg["voiceover"] = vo_cues

    out_cfg = out_dir / "config_with_vo.json"
    out_cfg.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_cfg


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Generate emotional per-act voiceover WAVs using Apache 2.0 Qwen3-TTS."
    )
    ap.add_argument("--script", default="voiceover/script_demo_24s.json", help="Timed script JSON path")
    ap.add_argument("--out-dir", default="voiceover/out", help="Output directory for WAVs and config_with_vo.json")
    ap.add_argument(
        "--mode",
        choices=("custom", "design-clone", "clone"),
        default="custom",
        help="custom (speaker + instruct), design-clone (VoiceDesign ref -> Base clone), or clone (Base + --ref-audio)",
    )
    ap.add_argument(
        "--preset",
        choices=("12gb", "4gb"),
        default="12gb",
        help="12gb uses 1.7B models (RTX 3060 recommended); 4gb uses 0.6B fallback (RTX 3050 laptop)",
    )
    ap.add_argument("--speaker", default=None, help="CustomVoice speaker (default from script JSON, e.g. Ryan, Aiden)")
    ap.add_argument("--language", default=None, help="Target language (default from script JSON, e.g. English)")
    ap.add_argument("--ref-audio", default=None, help="Reference WAV path/URL for --mode clone")
    ap.add_argument("--ref-text", default=None, help="Exact transcript of --ref-audio for --mode clone")
    ap.add_argument("--x-vector-only", action="store_true", help="Clone using speaker embedding only (no ref_text)")
    ap.add_argument("--design-instruct", default=None, help="Voice persona description for --mode design-clone")
    ap.add_argument("--design-text", default=None, help="Reference line spoken when building --mode design-clone voice")
    ap.add_argument("--takes", type=int, default=1, help="Number of takes per cue (saves actN_takeK.wav; copies take 1 to actN.wav)")
    ap.add_argument("--acts", default=None, help="Comma-separated cue subset to regenerate, e.g. 2,5 or act2,act5")
    ap.add_argument("--seed", type=int, default=42, help="Base random seed")
    ap.add_argument("--dtype", choices=("auto", "bf16", "fp16", "fp32"), default="auto", help="Model precision")
    ap.add_argument("--dry-run", action="store_true", help="Validate script and write config_with_vo.json without loading GPU models")
    ap.add_argument("--apply-to-video", default=None, help="Optional MP4 video path to remux voiceover onto after generation")
    ap.add_argument("--out-video", default="out/demo_launch_16x9_vo.mp4", help="Output MP4 path when --apply-to-video is used")
    args = ap.parse_args()

    if args.takes < 1:
        ap.error("--takes must be >= 1")
    if args.mode == "clone" and not args.ref_audio:
        ap.error("--mode clone requires --ref-audio")
    if args.mode == "clone" and not args.x_vector_only and not args.ref_text:
        ap.error("--mode clone requires --ref-text unless --x-vector-only is set")

    script_path = pathlib.Path(args.script)
    if not script_path.exists():
        candidate = REPO_ROOT / args.script
        if candidate.exists():
            script_path = candidate
        else:
            sys.exit(f"Script not found: {args.script}")

    script_data = json.loads(script_path.read_text(encoding="utf-8"))
    cues = script_data.get("cues", [])
    if not cues:
        sys.exit(f"No cues found in {script_path}")

    out_dir = pathlib.Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = (pathlib.Path.cwd() / out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    wanted_acts = _parse_acts(args.acts)
    selected_cues = [c for c in cues if wanted_acts is None or c["id"].lower() in wanted_acts]
    if not selected_cues:
        sys.exit(f"No matching cues for --acts {args.acts}")

    speaker = args.speaker or script_data.get("default_speaker", "Ryan")
    language = args.language or script_data.get("language", "English")
    out_cfg = _write_config_with_vo(script_data, out_dir, script_path)

    if args.dry_run:
        attn = _pick_attn_impl()
        model_name = _model_id(args.mode, args.preset)
        print(f"dry-run OK: mode={args.mode}, preset={args.preset}, model={model_name}, attn={attn}")
        print(f"selected cues ({len(selected_cues)}/{len(cues)}): {[c['id'] for c in selected_cues]}")
        print(f"speaker={speaker}, language={language}, takes={args.takes}")
        if args.preset == "4gb" and args.mode == "custom":
            print("note: 0.6B-CustomVoice ignores per-act instruct prompts; switch to RTX 3060 12GB (--preset 12gb) for emotional instruction control.")
        elif args.preset == "4gb" and args.mode == "design-clone":
            print("note: --mode design-clone requires 1.7B VoiceDesign (12GB VRAM recommended).")
        for cue in selected_cues:
            print(f"  - {cue['id']} @ {cue['at']:.2f}s (max {cue['max_dur']:.2f}s): {cue['text']}")
        print(f"wrote config: {out_cfg}")
        return

    try:
        import soundfile as sf
        import torch
        from qwen_tts import Qwen3TTSModel
    except ImportError as exc:
        sys.exit(
            f"Missing GPU TTS dependency ({exc}). Install on your RTX 3060 PC using voiceover/RTX3060_PC_GUIDE.md."
        )

    device_map = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = _pick_dtype(torch, args.dtype)
    attn_impl = _pick_attn_impl() if torch.cuda.is_available() else "sdpa"
    print(f"runtime: device={device_map}, dtype={dtype}, attn={attn_impl}, mode={args.mode}, preset={args.preset}")

    load_kwargs = {
        "device_map": device_map,
        "dtype": dtype,
        "attn_implementation": attn_impl,
    }

    use_instruct = True
    if args.mode == "custom":
        model_id = _model_id("custom", args.preset)
        if args.preset == "4gb":
            use_instruct = False
            print("note: 0.6B-CustomVoice does not support instruction control; omitting instruct prompts.")
        print(f"loading {model_id} ...")
        model = Qwen3TTSModel.from_pretrained(model_id, **load_kwargs)
        voice_clone_prompt = None
    elif args.mode == "design-clone":
        if args.preset == "4gb":
            sys.exit("--mode design-clone needs 1.7B VoiceDesign (run on RTX 3060 12GB with --preset 12gb).")
        design_id = "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign"
        base_id = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
        design_instruct = args.design_instruct or script_data.get(
            "design_instruct",
            "Warm, grounded male founder voice, natural conversational pace, clean studio mic.",
        )
        design_text = args.design_text or script_data.get(
            "design_ref_text",
            "Most good businesses lose clients in the first five seconds because their online presence feels dated.",
        )
        print(f"stage 1/2: loading {design_id} to design reference voice ...")
        torch.manual_seed(args.seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(args.seed)
        design_model = Qwen3TTSModel.from_pretrained(design_id, **load_kwargs)
        ref_wavs, ref_sr = design_model.generate_voice_design(
            text=design_text,
            language=language,
            instruct=design_instruct,
        )
        ref_path = out_dir / "voice_design_ref.wav"
        sf.write(str(ref_path), ref_wavs[0], ref_sr)
        print(f"saved reference clip: {ref_path} ({len(ref_wavs[0]) / ref_sr:.2f}s)")
        del design_model
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        print(f"stage 2/2: loading {base_id} for consistent multi-act voice clone ...")
        model = Qwen3TTSModel.from_pretrained(base_id, **load_kwargs)
        voice_clone_prompt = model.create_voice_clone_prompt(
            ref_audio=str(ref_path),
            ref_text=design_text,
            x_vector_only_mode=False,
        )
    else:
        base_id = _model_id("clone", args.preset)
        print(f"loading {base_id} ...")
        model = Qwen3TTSModel.from_pretrained(base_id, **load_kwargs)
        voice_clone_prompt = model.create_voice_clone_prompt(
            ref_audio=args.ref_audio,
            ref_text=args.ref_text or "",
            x_vector_only_mode=bool(args.x_vector_only),
        )

    overruns = []
    for cue_idx, cue in enumerate(selected_cues):
        cid = cue["id"]
        text = cue["text"]
        instruct = cue.get("instruct", "")
        max_dur = float(cue["max_dur"])
        primary_path = out_dir / cue["file"]

        for take in range(1, args.takes + 1):
            seed_val = args.seed + cue_idx * 100 + (take - 1)
            torch.manual_seed(seed_val)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(seed_val)

            if args.mode == "custom":
                gen_kwargs = {
                    "text": text,
                    "language": language,
                    "speaker": speaker,
                }
                if use_instruct and instruct:
                    gen_kwargs["instruct"] = instruct
                wavs, sr = model.generate_custom_voice(**gen_kwargs)
            else:
                wavs, sr = model.generate_voice_clone(
                    text=text,
                    language=language,
                    voice_clone_prompt=voice_clone_prompt,
                )

            wav = wavs[0]
            dur_s = len(wav) / float(sr)
            if args.takes > 1:
                take_path = out_dir / f"{pathlib.Path(cue['file']).stem}_take{take}.wav"
                sf.write(str(take_path), wav, sr)
                if take == 1:
                    shutil.copy2(take_path, primary_path)
                dest_label = take_path.name
            else:
                sf.write(str(primary_path), wav, sr)
                dest_label = primary_path.name

            status = "OK" if dur_s <= max_dur else f"OVERRUN (+{dur_s - max_dur:.2f}s)"
            if dur_s > max_dur and take == 1:
                overruns.append((cid, dur_s, max_dur))
            print(f"  [{cid}] take {take}/{args.takes}: {dest_label} ({dur_s:.2f}s / max {max_dur:.2f}s) -> {status}")

    print(f"wrote config: {out_cfg}")
    if overruns:
        print("timing warnings (shorten line or re-roll with --acts):", file=sys.stderr)
        for cid, dur_s, max_dur in overruns:
            print(f"  - {cid}: {dur_s:.2f}s > {max_dur:.2f}s", file=sys.stderr)

    if args.apply_to_video:
        apply_py = pathlib.Path(__file__).with_name("apply_vo.py")
        cmd = [
            sys.executable,
            str(apply_py),
            "--config", str(out_cfg),
            "--video", str(args.apply_to_video),
            "--out", str(args.out_video),
        ]
        print(f"remuxing voiceover onto {args.apply_to_video} -> {args.out_video} ...")
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
