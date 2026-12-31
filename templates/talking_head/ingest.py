#!/usr/bin/env python3
"""Ingestion, normalization, silence compaction, SRT/ASR, face tracking, and LUFS audio mastering."""
from __future__ import annotations

from difflib import SequenceMatcher
import hashlib
import json
import math
import pathlib
import re
import subprocess
import sys
import unicodedata
import wave

import numpy as np
from scipy import signal

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from templates.talking_head.schema import CaptionChunk, FaceBox, FaceTrack

SR = 48000


def sha256_file(path: pathlib.Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest for cache invalidation and lineage manifests."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            buf = f.read(chunk_size)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def probe_media(path: pathlib.Path) -> dict:
    """Return video geometry, codec, fps, duration, and audio presence via ffprobe."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(proc.stdout)
    v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    if v_stream is None:
        raise RuntimeError(f"No video stream found in {path}")
    raw_fps = v_stream.get("r_frame_rate", "30/1")
    num, den = (raw_fps.split("/") + ["1"])[:2]
    fps = float(num) / max(1.0, float(den))
    dur = float(v_stream.get("duration") or data.get("format", {}).get("duration") or 0.0)
    return {
        "width": int(v_stream.get("width", 1280)),
        "height": int(v_stream.get("height", 720)),
        "fps": fps,
        "codec_name": str(v_stream.get("codec_name", "")),
        "pix_fmt": str(v_stream.get("pix_fmt", "")),
        "duration": dur,
        "has_audio": a_stream is not None,
        "audio_duration": float(a_stream.get("duration") or dur) if a_stream else 0.0,
    }


def _video_polish_chain(enhance: str, color_preset: str = "none") -> str:
    parts = []
    if enhance == "low":
        parts.append("hqdn3d=1.2:1.2:4:4,unsharp=5:5:0.45:3:3:0.2")
    elif enhance == "medium":
        parts.append("hqdn3d=1.8:1.8:6:6,unsharp=5:5:0.65:3:3:0.25,eq=contrast=1.04:saturation=1.05")
    if color_preset == "clean_studio":
        parts.append("eq=contrast=1.05:brightness=0.015:saturation=1.04")
    return ("," + ",".join(parts)) if parts else ""


def normalize_clips(
    inputs: list[pathlib.Path],
    out_mp4: pathlib.Path,
    width: int = 1280,
    height: int = 720,
    fps: int = 30,
    enhance: str = "off",
    color_preset: str = "none",
) -> dict:
    """Merge 1+ clips onto one CFR master clock with locked resolution and 48 kHz audio."""
    if not inputs:
        raise ValueError("At least one input clip is required.")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    polish = _video_polish_chain(enhance, color_preset)
    scale_crop = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},setsar=1,fps={fps}{polish},format=yuv420p"
    )
    infos = [probe_media(inp) for inp in inputs]

    if len(inputs) == 1:
        info = infos[0]
        if info["has_audio"]:
            cmd = [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(inputs[0]),
                "-vf", scale_crop,
                "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
                "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
                str(out_mp4),
            ]
        else:
            cmd = [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(inputs[0]),
                "-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate={SR}",
                "-vf", scale_crop,
                "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
                "-c:a", "aac", "-b:a", "128k", "-ar", str(SR), "-ac", "2",
                "-t", f"{info['duration']:.6f}",
                str(out_mp4),
            ]
        subprocess.run(cmd, check=True)
        return probe_media(out_mp4)

    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    filter_parts = []
    concat_refs = []
    for idx, (inp, info) in enumerate(zip(inputs, infos)):
        cmd += ["-i", str(inp)]
        filter_parts.append(f"[{idx}:v]{scale_crop}[v{idx}]")
        if info["has_audio"]:
            filter_parts.append(f"[{idx}:a]aresample={SR},aformat=sample_fmts=fltp:channel_layouts=stereo[a{idx}]")
        else:
            filter_parts.append(
                f"aevalsrc=0:channel_layout=stereo:sample_rate={SR}:duration={info['duration']:.6f}[a{idx}]"
            )
        concat_refs.append(f"[v{idx}][a{idx}]")

    filter_parts.append(f"{''.join(concat_refs)}concat=n={len(inputs)}:v=1:a=1[vout][aout]")
    cmd += [
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    return probe_media(out_mp4)


def detect_keep_ranges(
    media_path: pathlib.Path,
    min_silence_sec: float = 0.45,
    pad_sec: float = 0.12,
    rel_db_thresh: float = -32.0,
) -> list[tuple[float, float]]:
    """Return human-safe speech keep ranges preserving natural breaths (avoids robotic chopping)."""
    from voiceover.mixer import load_audio_mono

    info = probe_media(media_path)
    dur = info["duration"]
    if not info["has_audio"] or dur <= 0.5:
        return [(0.0, dur)]
    sig = load_audio_mono(media_path, sr=16000)
    if sig.size < 1600:
        return [(0.0, dur)]
    peak = float(np.max(np.abs(sig)))
    if peak < 1e-4:
        return [(0.0, dur)]

    win = 800  # 50 ms frame
    n_blocks = len(sig) // win
    blocks = sig[: n_blocks * win].reshape(n_blocks, win)
    rms = np.sqrt(np.mean(blocks * blocks, axis=1) + 1e-12)
    thresh = max(1e-4, peak * (10.0 ** (rel_db_thresh / 20.0)))
    voiced = rms >= thresh

    # Build raw silent spans longer than min_silence_sec
    silences: list[tuple[float, float]] = []
    sil_start = None
    for idx, v in enumerate(voiced):
        t = idx * 0.05
        if not v and sil_start is None:
            sil_start = t
        elif v and sil_start is not None:
            if t - sil_start >= min_silence_sec:
                silences.append((sil_start + pad_sec, max(sil_start + pad_sec, t - pad_sec)))
            sil_start = None
    if sil_start is not None and (dur - sil_start) >= min_silence_sec:
        silences.append((sil_start + pad_sec, dur))

    keeps: list[tuple[float, float]] = []
    cursor = 0.0
    for s0, s1 in silences:
        if s1 <= s0:
            continue
        if s0 > cursor + 0.05:
            keeps.append((round(cursor, 3), round(s0, 3)))
        cursor = s1
    if cursor < dur - 0.05:
        keeps.append((round(cursor, 3), round(dur, 3)))
    return keeps or [(0.0, dur)]


def remap_captions(captions: list[CaptionChunk], keep_ranges: list[tuple[float, float]]) -> list[CaptionChunk]:
    """Shift caption timestamps cleanly onto a compacted keep-range timeline."""
    out: list[CaptionChunk] = []
    offset_map: list[tuple[float, float, float]] = []
    acc = 0.0
    for a, b in keep_ranges:
        offset_map.append((a, b, acc))
        acc += b - a

    def map_t(t: float) -> float:
        for a, b, off in offset_map:
            if t < a:
                return off
            if a <= t <= b:
                return off + (t - a)
        return acc

    for cap in captions:
        ns, ne = map_t(cap.start), map_t(cap.end)
        if ne > ns + 0.1:
            out.append(cap.model_copy(update={"start": round(ns, 3), "end": round(ne, 3)}))
    return out


_TS_RE = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)")


def _ts_to_sec(raw: str) -> float:
    m = _TS_RE.search(raw)
    if not m:
        raise ValueError(f"Invalid SRT timestamp: {raw}")
    h, mi, s, ms = (int(x) for x in m.groups())
    return h * 3600.0 + mi * 60.0 + s + ms / 1000.0


def parse_srt(srt_path: pathlib.Path) -> list[CaptionChunk]:
    """Parse UTF-8 Bangla or English SRT file into CaptionChunk entries."""
    raw = srt_path.read_text(encoding="utf-8-sig")
    blocks = re.split(r"\r?\n\r?\n+", raw.strip())
    chunks: list[CaptionChunk] = []
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        ts_idx = 1 if "-->" in lines[1] else (0 if "-->" in lines[0] else -1)
        if ts_idx < 0:
            continue
        parts = lines[ts_idx].split("-->")
        if len(parts) != 2:
            continue
        start = _ts_to_sec(parts[0])
        end = _ts_to_sec(parts[1])
        text = " ".join(lines[ts_idx + 1 :])
        if text and end > start:
            chunks.append(CaptionChunk(start=start, end=end, text=text))
    return chunks


def transcribe_local(
    media_path: pathlib.Path,
    language: str | None = None,
    model_size: str = "large-v3-turbo",
    out_words_json: pathlib.Path | None = None,
) -> list[CaptionChunk]:
    """Transcribe locally with faster-whisper and optionally persist word-level timestamps."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed in this environment. "
            "On your RTX 3050/3060 machine run: pip install faster-whisper"
        ) from exc

    try:
        model = WhisperModel(model_size, device="cuda", compute_type="int8_float16")
    except Exception:
        model = WhisperModel(model_size, device="cpu", compute_type="int8")

    segments, _ = model.transcribe(str(media_path), language=language, word_timestamps=True, vad_filter=True)
    chunks: list[CaptionChunk] = []
    words_dump: list[dict] = []
    for seg in segments:
        txt = (seg.text or "").strip()
        if txt:
            chunks.append(CaptionChunk(start=float(seg.start), end=float(seg.end), text=txt))
        for w in getattr(seg, "words", None) or []:
            words_dump.append({"start": round(float(w.start), 3), "end": round(float(w.end), 3), "word": w.word})

    if out_words_json is not None:
        out_words_json.parent.mkdir(parents=True, exist_ok=True)
        out_words_json.write_text(json.dumps({"words": words_dump}, ensure_ascii=False, indent=2), encoding="utf-8")
    return chunks


def track_face(media_path: pathlib.Path, duration: float, sample_fps: float = 2.0) -> FaceTrack:
    """Detect smoothed face bounding boxes via OpenCV with explicit provenance reporting."""
    err_msg: str | None = None
    try:
        import cv2  # type: ignore

        cap = cv2.VideoCapture(str(media_path))
        if not cap.isOpened():
            raise RuntimeError("Could not open video for face tracking")
        src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        step = max(1, int(round(src_fps / max(0.5, sample_fps))))
        boxes: list[FaceBox] = []
        sampled = 0
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % step == 0:
                sampled += 1
                h, w = frame.shape[:2]
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(48, 48))
                if len(faces) > 0:
                    fx, fy, fw, fh = max(faces, key=lambda r: r[2] * r[3])
                    boxes.append(
                        FaceBox(
                            t=idx / src_fps,
                            cx=float((fx + fw * 0.5) / w),
                            cy=float((fy + fh * 0.5) / h),
                            w=float(fw / w),
                            h=float(fh / h),
                        )
                    )
            idx += 1
        cap.release()
        if boxes:
            smooth: list[FaceBox] = [boxes[0]]
            alpha = 0.25
            for b in boxes[1:]:
                p = smooth[-1]
                smooth.append(
                    FaceBox(
                        t=b.t,
                        cx=p.cx + alpha * (b.cx - p.cx),
                        cy=p.cy + alpha * (b.cy - p.cy),
                        w=p.w + alpha * (b.w - p.w),
                        h=p.h + alpha * (b.h - p.h),
                    )
                )
            return FaceTrack(
                boxes=smooth,
                source="opencv",
                coverage_ratio=round(len(boxes) / max(1, sampled), 3),
                error=None,
            )
        err_msg = "OpenCV ran but detected 0 faces"
    except Exception as exc:
        err_msg = str(exc)

    return FaceTrack(
        boxes=[
            FaceBox(t=0.0, cx=0.50, cy=0.33, w=0.20, h=0.32),
            FaceBox(t=max(0.1, duration), cx=0.50, cy=0.33, w=0.20, h=0.32),
        ],
        source="fallback",
        coverage_ratio=0.0,
        error=err_msg,
    )


def _synth_music_bed(
    n: int,
    dur: float,
    swoosh_times: list[float],
    chord_time: float,
    music_style: str = "subtle_pulse",
    seed: int = 31,
) -> np.ndarray:
    """Clean music bed + filtered air swooshes + resolving chord (zero chime/pop/click SFX)."""
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    stereo = np.zeros((n, 2), dtype=np.float64)

    if music_style != "none":
        pad = (
            0.052 * np.sin(2.0 * np.pi * 65.41 * t)
            + 0.028 * np.sin(2.0 * np.pi * 98.00 * t)
            + 0.015 * np.sin(2.0 * np.pi * 130.81 * t)
        )
        if music_style == "warm_pad":
            pad += 0.014 * np.sin(2.0 * np.pi * 196.00 * t) * (0.65 + 0.35 * np.sin(2.0 * np.pi * 0.25 * t))
        fade_in = np.clip(t / 0.25, 0.0, 1.0)
        fade_out = np.clip((dur - t) / 0.55, 0.0, 1.0)
        pad *= fade_in * fade_out
        stereo[:, 0] += pad
        stereo[:, 1] += pad

    if music_style == "subtle_pulse":
        beat_sec = 0.5
        bass_notes = [65.41, 65.41, 73.42, 82.41, 98.00, 82.41, 73.42, 65.41]
        bt = 0.0
        beat_idx = 0
        while bt < max(0.0, chord_time - 0.15):
            s0 = int(bt * SR)
            klen = min(int(0.17 * SR), n - s0)
            if klen > 0:
                kt = np.arange(klen, dtype=np.float64) / SR
                kfreq = 48.0 + 74.0 * np.exp(-kt * 25.0)
                kick = 0.20 * np.sin(2.0 * np.pi * np.cumsum(kfreq) / SR) * np.exp(-kt * 16.0)
                stereo[s0 : s0 + klen, 0] += kick
                stereo[s0 : s0 + klen, 1] += kick
            bfreq = bass_notes[beat_idx % len(bass_notes)]
            blen = min(int(0.42 * SR), n - s0)
            if blen > 0:
                bt_arr = np.arange(blen, dtype=np.float64) / SR
                env = np.clip(bt_arr / 0.012, 0.0, 1.0) * np.exp(-bt_arr * 5.4)
                tone = 0.095 * (np.sin(2.0 * np.pi * bfreq * bt_arr) + 0.30 * np.sin(2.0 * np.pi * 2.0 * bfreq * bt_arr)) * env
                pan = 0.07 * math.sin(beat_idx * 0.9)
                stereo[s0 : s0 + blen, 0] += tone * (1.0 - pan)
                stereo[s0 : s0 + blen, 1] += tone * (1.0 + pan)
            hs0 = int((bt + 0.25) * SR)
            hlen = min(int(0.06 * SR), n - hs0)
            if hs0 < n and hlen > 16 and bt + 0.25 < chord_time - 0.1:
                ht = np.arange(hlen, dtype=np.float64) / SR
                sos_h = signal.butter(3, [4200, 9200], btype="bandpass", fs=SR, output="sos")
                hf = signal.sosfilt(sos_h, rng.standard_normal(hlen)) * np.exp(-ht * 48.0) * 0.025
                stereo[hs0 : hs0 + hlen, 0] += hf * 0.95
                stereo[hs0 : hs0 + hlen, 1] += hf * 1.05
            bt += beat_sec
            beat_idx += 1

    # Soft filtered air swooshes at layout transitions
    for st in swoosh_times:
        half = 0.24
        s0 = max(0, int((st - half) * SR))
        s1 = min(n, int((st + half) * SR))
        slen = s1 - s0
        if slen < 64:
            continue
        wt = np.linspace(-1.0, 1.0, slen)
        noise = rng.standard_normal(slen)
        sos_lo = signal.butter(3, [220, 1100], btype="bandpass", fs=SR, output="sos")
        sos_hi = signal.butter(3, [560, 2300], btype="bandpass", fs=SR, output="sos")
        lo = signal.sosfilt(sos_lo, noise)
        hi = signal.sosfilt(sos_hi, noise)
        sweep = 0.5 * (wt + 1.0)
        sw = ((1.0 - sweep) * lo + sweep * hi) * np.exp(-(wt ** 2) * 5.2) * 0.18
        stereo[s0:s1, 0] += sw * np.sqrt(1.0 - 0.30 * sweep)
        stereo[s0:s1, 1] += sw * np.sqrt(0.70 + 0.30 * sweep)

    if music_style != "none":
        cs0 = max(0, int(chord_time * SR))
        clen = n - cs0
        if clen > 32:
            ct = np.arange(clen, dtype=np.float64) / SR
            cenv = np.clip(ct / 0.035, 0.0, 1.0) * np.exp(-ct * 1.25)
            tail_fade = np.clip((dur - chord_time - ct) / 0.42, 0.0, 1.0)
            sub = 0.20 * np.sin(2.0 * np.pi * (49.0 + 40.0 * np.exp(-ct * 18.0)) * ct) * np.exp(-ct * 4.5)
            for f_l, f_r, amp in zip(
                [130.81, 196.00, 246.94, 329.63],
                [130.95, 195.80, 247.15, 329.25],
                [0.085, 0.070, 0.052, 0.045],
            ):
                stereo[cs0:, 0] += amp * np.sin(2.0 * np.pi * f_l * ct) * cenv * tail_fade
                stereo[cs0:, 1] += amp * np.sin(2.0 * np.pi * f_r * ct) * cenv * tail_fade
            stereo[cs0:, 0] += sub
            stereo[cs0:, 1] += sub

    return stereo


def _apply_vocal_polish(sig: np.ndarray, sr: int = SR) -> np.ndarray:
    """Broadcast vocal chain matching voiceover/mixer.py (85 Hz HPF, -1.8 dB 260 Hz, +2.2 dB 3 kHz, soft comp)."""
    from voiceover.mixer import _peaking_eq

    sos_hp = signal.butter(2, 85.0, btype="highpass", fs=sr, output="sos")
    out = signal.sosfilt(sos_hp, sig)
    out = _peaking_eq(out, sr, 260.0, -1.8, 1.1)
    out = _peaking_eq(out, sr, 3000.0, 2.2, 0.9)
    rms = float(np.sqrt(np.mean(out * out) + 1e-12))
    if rms > 1e-5:
        out = out * (0.14 / rms)
    return np.tanh(out * 1.15) * 0.85


def _compute_duck_envelope(speech: np.ndarray, sr: int = SR, duck_db: float = -8.5) -> np.ndarray:
    """Smooth sidechain ducking envelope dropping music by duck_db while speaker is talking."""
    win = max(1, int(0.035 * sr))
    energy = np.convolve(np.abs(speech), np.ones(win, dtype=np.float64) / win, mode="same")
    active = (energy > 0.015).astype(np.float64)
    rel = max(1, int(0.26 * sr))
    rel_k = np.exp(-np.arange(rel, dtype=np.float64) / (0.09 * sr))
    rel_k /= rel_k.sum()
    smooth = np.clip(np.convolve(active, rel_k, mode="same") * 1.6, 0.0, 1.0)
    duck_gain = 10.0 ** (duck_db / 20.0)
    return 1.0 - smooth * (1.0 - duck_gain)


def _apply_loudnorm(raw_wav: pathlib.Path, out_wav: pathlib.Path, target_lufs: float = -14.0, true_peak: float = -1.5) -> None:
    """Run FFmpeg two-pass EBU R128 loudness normalization preserving exact sample length."""
    pass1 = subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_wav),
            "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    m = re.search(r"\{\s*\"input_i\".*?\}", pass1.stderr, re.S)
    if not m:
        out_wav.write_bytes(raw_wav.read_bytes())
        return
    try:
        stats = json.loads(m.group(0))
        flt = (
            f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}:linear=true"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_wav), "-af", flt, "-ar", str(SR), "-ac", "2", str(out_wav)],
            check=True,
        )
    except Exception:
        out_wav.write_bytes(raw_wav.read_bytes())


def build_master_audio(
    src_media: pathlib.Path | None,
    out_wav: pathlib.Path,
    dur: float,
    swoosh_times: list[float],
    chord_time: float,
    music_bed: bool = True,
    music_style: str = "subtle_pulse",
    target_lufs: float = -14.0,
    seed: int = 31,
) -> dict:
    """Create exact N_SAMPLES stereo 48 kHz WAV with speech polish, ducking, and EBU R128 loudnorm."""
    n = round(dur * SR)
    stereo = np.zeros((n, 2), dtype=np.float64)
    speech_detected = False
    eff_style = music_style if music_bed else "none"
    bed = _synth_music_bed(n, dur, swoosh_times, chord_time, music_style=eff_style, seed=seed)

    if src_media is not None and probe_media(src_media)["has_audio"]:
        from voiceover.mixer import load_audio_mono

        raw_sp = load_audio_mono(src_media, sr=SR)
        if raw_sp.size > 0:
            sp = np.pad(raw_sp, (0, n - len(raw_sp))) if len(raw_sp) < n else raw_sp[:n]
            rms_db = 20.0 * math.log10(max(1e-8, float(np.sqrt(np.mean(sp * sp)))))
            if rms_db > -45.0:
                speech_detected = True
                polished = _apply_vocal_polish(sp, SR)
                if eff_style != "none":
                    duck = _compute_duck_envelope(polished, SR, duck_db=-8.5)
                    bed[:, 0] *= duck
                    bed[:, 1] *= duck
                stereo[:, 0] += polished
                stereo[:, 1] += polished

    stereo += bed
    stereo = np.tanh(stereo * 1.12)
    peak = float(np.max(np.abs(stereo))) or 1.0
    if peak > 0.001:
        stereo = stereo / peak * (10.0 ** (-1.8 / 20.0))

    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_wav = out_wav.with_suffix(".pre_norm.wav")
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    # Apply two-pass loudnorm when signal is audible; otherwise keep exact WAV
    if float(np.sqrt(np.mean(stereo * stereo))) > 1e-4:
        _apply_loudnorm(raw_wav, out_wav, target_lufs=target_lufs, true_peak=-1.5)
    else:
        out_wav.write_bytes(raw_wav.read_bytes())
    raw_wav.unlink(missing_ok=True)

    return {
        "samples": n,
        "duration": n / SR,
        "speech_detected": speech_detected,
        "music_style": eff_style,
        "target_lufs": target_lufs,
        "seed": seed,
    }


def _tokenize_caption(text: str) -> list[str]:
    """Unicode-safe word tokenizer supporting English and Bangla UTF-8 captions."""
    normalized = unicodedata.normalize("NFC", text).lower()
    out: list[str] = []
    cur: list[str] = []
    for ch in normalized:
        cat = unicodedata.category(ch)
        if cat[0] in ("L", "M", "N"):
            cur.append(ch)
        else:
            if cur:
                out.append("".join(cur))
                cur = []
    if cur:
        out.append("".join(cur))
    return out


def _cue_fields(cue: dict | CaptionChunk) -> tuple[float, float, str]:
    if isinstance(cue, CaptionChunk):
        return float(cue.start), float(cue.end), str(cue.text)
    return float(cue["start"]), float(cue["end"]), str(cue["text"])


def detect_retakes(
    captions: list[dict | CaptionChunk],
    similarity_threshold: float = 0.62,
    max_gap_s: float = 6.0,
) -> list[dict]:
    """Propose false-start prefix restarts and repeated-take redos (keep later clean take).

    Supports both English and Bangla Unicode text. Candidates are review-gated
    proposals so intentional emphasis is never silently deleted.
    """
    proposals: list[dict] = []
    if len(captions) < 2:
        return proposals

    for i in range(len(captions) - 1):
        s1, e1, t1 = _cue_fields(captions[i])
        s2, _e2, t2 = _cue_fields(captions[i + 1])
        gap = s2 - e1
        if gap > max_gap_s:
            continue
        w1 = _tokenize_caption(t1)
        w2 = _tokenize_caption(t2)
        if len(w1) < 2 or len(w2) < 2:
            continue

        reason: str | None = None
        overlap = 0.0

        # Pattern 1: shorter aborted prefix restart followed by equal/longer completion
        if len(w1) <= len(w2):
            prefix_matches = sum(1 for a, b in zip(w1, w2[: len(w1)]) if a == b)
            prefix_ratio = prefix_matches / len(w1)
            if prefix_ratio >= similarity_threshold and prefix_matches >= 2:
                reason = "prefix_restart"
                overlap = prefix_ratio

        # Pattern 2: full or near-full repeated-take redo
        if reason is None:
            set1, set2 = set(w1), set(w2)
            jaccard = len(set1 & set2) / max(1, len(set1 | set2))
            seq_ratio = SequenceMatcher(None, w1, w2).ratio()
            best_sim = max(jaccard, seq_ratio)
            if best_sim >= similarity_threshold:
                reason = "repeated_take"
                overlap = best_sim

        if reason is not None:
            proposals.append(
                {
                    "drop_index": i,
                    "keep_index": i + 1,
                    "drop_start": round(s1, 3),
                    "drop_end": round(e1, 3),
                    "overlap_ratio": round(overlap, 3),
                    "reason": reason,
                    "drop_text": t1,
                    "keep_text": t2,
                }
            )
    return proposals


def filter_retakes(
    captions: list[dict | CaptionChunk],
    similarity_threshold: float = 0.62,
    max_gap_s: float = 6.0,
) -> tuple[list[dict | CaptionChunk], list[dict]]:
    """Return (kept_captions, dropped_proposals) using detect_retakes()."""
    proposals = detect_retakes(
        captions,
        similarity_threshold=similarity_threshold,
        max_gap_s=max_gap_s,
    )
    drop_indices = {p["drop_index"] for p in proposals}
    kept = [c for idx, c in enumerate(captions) if idx not in drop_indices]
    return kept, proposals

