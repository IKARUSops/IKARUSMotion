#!/usr/bin/env python3
"""Losslessly mix and remux voiceover + ducked music onto an existing MP4."""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".flac", ".ogg")


def _resolve_existing(raw: str, label: str) -> pathlib.Path:
    p = pathlib.Path(raw).expanduser()
    if p.exists():
        return p.resolve()
    candidate = (REPO_ROOT / raw).resolve()
    if candidate.exists():
        return candidate
    sys.exit(f"{label} not found: {raw}")


def _find_cue_file(cues_dir: pathlib.Path, cue: dict) -> pathlib.Path:
    raw_file = pathlib.Path(cue["file"])
    direct = cues_dir / raw_file.name
    if direct.exists():
        return direct.resolve()
    stem = raw_file.stem
    for alt_stem in (stem, cue["id"]):
        for ext in AUDIO_EXTS:
            candidate = cues_dir / f"{alt_stem}{ext}"
            if candidate.exists():
                return candidate.resolve()
    sys.exit(f"Missing cue audio for '{cue['id']}' in {cues_dir} (expected {raw_file.name} or {stem}{AUDIO_EXTS})")


def _probe_stream(path: pathlib.Path) -> tuple[float, float, str]:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "stream=codec_type,width,height,r_frame_rate,duration",
        "-of", "json",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    v_dur, a_dur, meta = 0.0, 0.0, ""
    for st in data.get("streams", []):
        if st.get("codec_type") == "video":
            v_dur = float(st.get("duration") or 0.0)
            meta = f"{st.get('width')}x{st.get('height')} @ {st.get('r_frame_rate')}"
        elif st.get("codec_type") == "audio":
            a_dur = float(st.get("duration") or 0.0)
    return v_dur, a_dur, meta


def _volumedetect(path: pathlib.Path) -> tuple[str, str]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i", str(path),
        "-af", "volumedetect",
        "-vn", "-sn", "-dn",
        "-f", "null", os.devnull,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    stderr = res.stderr
    mean_m = re.search(r"mean_volume:\s*([-\d.]+\s*dB)", stderr)
    max_m = re.search(r"max_volume:\s*([-\d.]+\s*dB)", stderr)
    return (mean_m.group(1) if mean_m else "n/a", max_m.group(1) if max_m else "n/a")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Build voiceover + sidechain-ducked audio and remux losslessly onto an MP4."
    )
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--config", help="Config JSON already containing 'voiceover'")
    src.add_argument("--single-vo", help="Single voiceover file (.wav/.mp3/.m4a), e.g. post Adobe Podcast Enhance")
    src.add_argument("--cues-dir", help="Directory containing act1..act5 audio clips matching --script")

    ap.add_argument("--video", default="docs/assets/demo_launch_16x9.mp4", help="Source MP4 video")
    ap.add_argument("--out", default="out/demo_launch_16x9_vo.mp4", help="Destination MP4 video")
    ap.add_argument("--script", default="voiceover/script_demo_24s.json", help="Timed script JSON for --cues-dir")
    ap.add_argument("--base-config", default="templates/saas_launch/config.json", help="Base template config JSON")
    ap.add_argument("--audio-script", default="templates/saas_launch/audio.py", help="Audio synthesizer script path")
    ap.add_argument("--offset", type=float, default=0.0, help="Start offset (seconds) for --single-vo")
    ap.add_argument("--duck-db", type=float, default=None, help="Override sidechain duck depth in dB (e.g. -8.5)")
    ap.add_argument("--vo-gain", type=float, default=None, help="Override voiceover gain multiplier")
    ap.add_argument("--music-gain", type=float, default=None, help="Override music gain multiplier when voiceover is active")
    ap.add_argument("--no-polish", action="store_true", help="Disable internal EQ/compression (use for pre-enhanced audio)")
    args = ap.parse_args()

    video_path = _resolve_existing(args.video, "Video")
    audio_script = _resolve_existing(args.audio_script, "Audio script")
    out_path = pathlib.Path(args.out).expanduser()
    if not out_path.is_absolute():
        out_path = (pathlib.Path.cwd() / out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    tmp_files: list[pathlib.Path] = []
    try:
        if args.config:
            cfg_path = _resolve_existing(args.config, "Config")
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if not cfg.get("voiceover"):
                sys.exit(f"Config '{cfg_path}' does not contain a 'voiceover' field")
            if args.duck_db is not None:
                cfg["duck_db"] = args.duck_db
            if args.vo_gain is not None:
                cfg["vo_gain"] = args.vo_gain
            if args.music_gain is not None:
                cfg["music_gain_with_vo"] = args.music_gain
            if args.no_polish:
                cfg["vo_polish"] = False
            # Resolve relative paths against original config dir when writing temp override
            if any(v is not None for v in (args.duck_db, args.vo_gain, args.music_gain)) or args.no_polish:
                vo_spec = cfg["voiceover"]
                if isinstance(vo_spec, str) and not pathlib.Path(vo_spec).is_absolute():
                    cfg["voiceover"] = str((cfg_path.parent / vo_spec).resolve())
                elif isinstance(vo_spec, list):
                    for cue in vo_spec:
                        if cue.get("file") and not pathlib.Path(cue["file"]).is_absolute():
                            cue["file"] = str((cfg_path.parent / cue["file"]).resolve())
                fd, tmp_cfg_name = tempfile.mkstemp(prefix="ikarus_vo_cfg_", suffix=".json")
                os.close(fd)
                cfg_path = pathlib.Path(tmp_cfg_name)
                cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
                tmp_files.append(cfg_path)
        else:
            base_cfg_path = _resolve_existing(args.base_config, "Base config")
            cfg = json.loads(base_cfg_path.read_text(encoding="utf-8"))
            if args.single_vo:
                vo_path = _resolve_existing(args.single_vo, "Voiceover audio")
                cfg["voiceover"] = str(vo_path)
                cfg["vo_offset"] = float(args.offset)
                cfg["duck_db"] = -8.5 if args.duck_db is None else args.duck_db
                cfg["vo_gain"] = 1.0 if args.vo_gain is None else args.vo_gain
                cfg["music_gain_with_vo"] = 0.78 if args.music_gain is None else args.music_gain
                cfg["vo_polish"] = not args.no_polish
            else:
                script_path = _resolve_existing(args.script, "Script")
                script_data = json.loads(script_path.read_text(encoding="utf-8"))
                cues_dir = _resolve_existing(args.cues_dir, "Cues directory")
                mix = script_data.get("mix", {})
                cfg["duck_db"] = float(mix.get("duck_db", -8.5)) if args.duck_db is None else args.duck_db
                cfg["vo_gain"] = float(mix.get("vo_gain", 1.0)) if args.vo_gain is None else args.vo_gain
                cfg["music_gain_with_vo"] = float(mix.get("music_gain_with_vo", 0.78)) if args.music_gain is None else args.music_gain
                cfg["vo_polish"] = False if args.no_polish else bool(mix.get("vo_polish", True))
                cfg["voiceover"] = [
                    {
                        "id": cue["id"],
                        "file": str(_find_cue_file(cues_dir, cue)),
                        "at": float(cue["at"]),
                        "max_dur": float(cue["max_dur"]),
                        "gain": float(cue.get("gain", 1.0)),
                        "trim_silence": bool(cue.get("trim_silence", True)),
                    }
                    for cue in script_data["cues"]
                ]

            fd, tmp_cfg_name = tempfile.mkstemp(prefix="ikarus_vo_cfg_", suffix=".json")
            os.close(fd)
            cfg_path = pathlib.Path(tmp_cfg_name)
            cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp_files.append(cfg_path)

        fd, tmp_wav_name = tempfile.mkstemp(prefix="ikarus_vo_mix_", suffix=".wav")
        os.close(fd)
        wav_path = pathlib.Path(tmp_wav_name)
        tmp_files.append(wav_path)

        subprocess.run([sys.executable, str(audio_script), str(cfg_path), str(wav_path)], check=True)

        same_file = out_path.resolve() == video_path.resolve()
        if same_file:
            fd, tmp_mp4_name = tempfile.mkstemp(prefix="ikarus_remux_", suffix=".mp4", dir=str(out_path.parent))
            os.close(fd)
            target_mp4 = pathlib.Path(tmp_mp4_name)
            tmp_files.append(target_mp4)
        else:
            target_mp4 = out_path

        ff_cmd = [
            "ffmpeg",
            "-v", "error",
            "-y",
            "-i", str(video_path),
            "-i", str(wav_path),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(target_mp4),
        ]
        subprocess.run(ff_cmd, check=True)

        if same_file:
            os.replace(target_mp4, out_path)
            tmp_files.remove(target_mp4)

        v_dur, a_dur, meta = _probe_stream(out_path)
        mean_db, max_db = _volumedetect(out_path)
        print(
            f"remuxed: {out_path} ({meta}, video={v_dur:.6f}s, audio={a_dur:.6f}s, "
            f"mean={mean_db}, max={max_db})"
        )
    finally:
        for f in tmp_files:
            try:
                if f.exists():
                    f.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    main()
