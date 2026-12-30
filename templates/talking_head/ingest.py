#!/usr/bin/env python3
"""Ingestion, normalization, SRT parsing, optional local ASR/face tracking, and audio mastering."""
from __future__ import annotations

import json
import math
import pathlib
import re
import subprocess
import sys
import wave

import numpy as np
from scipy import signal

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from templates.talking_head.schema import CaptionChunk, FaceBox, FaceTrack

SR = 48000


def probe_media(path: pathlib.Path) -> dict:
    """Return video geometry, fps, duration, and audio presence via ffprobe."""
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
        "duration": dur,
        "has_audio": a_stream is not None,
        "audio_duration": float(a_stream.get("duration") or dur) if a_stream else 0.0,
    }


def _enhance_chain(enhance: str) -> str:
    if enhance == "low":
        return ",hqdn3d=1.2:1.2:4:4,unsharp=5:5:0.45:3:3:0.2"
    if enhance == "medium":
        return ",hqdn3d=1.8:1.8:6:6,unsharp=5:5:0.65:3:3:0.25,eq=contrast=1.04:saturation=1.05"
    return ""


def normalize_clips(
    inputs: list[pathlib.Path],
    out_mp4: pathlib.Path,
    width: int = 1280,
    height: int = 720,
    fps: int = 30,
    enhance: str = "off",
) -> dict:
    """Merge 1+ clips onto one CFR master clock with locked resolution and 48 kHz audio."""
    if not inputs:
        raise ValueError("At least one input clip is required.")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    enh = _enhance_chain(enhance)
    scale_crop = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},setsar=1,fps={fps}{enh},format=yuv420p"
    )

    if len(inputs) == 1:
        info = probe_media(inputs[0])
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

    # Multi-clip merge-first normalization via filter_complex concat.
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    filter_parts = []
    concat_refs = []
    for idx, inp in enumerate(inputs):
        cmd += ["-i", str(inp)]
        filter_parts.append(f"[{idx}:v]{scale_crop}[v{idx}]")
        if probe_media(inp)["has_audio"]:
            filter_parts.append(f"[{idx}:a]aresample={SR},aformat=sample_fmts=fltp:channel_layouts=stereo[a{idx}]")
        else:
            dur = probe_media(inp)["duration"]
            filter_parts.append(f"aevalsrc=0:channel_layout=stereo:sample_rate={SR}:duration={dur:.6f}[a{idx}]")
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
) -> list[CaptionChunk]:
    """Transcribe locally with faster-whisper when installed (RTX 3050 4GB / RTX 3060 12GB)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed in this environment. "
            "On your RTX 3050/3060 machine run: pip install faster-whisper"
        ) from exc

    device = "cuda"
    compute_type = "int8_float16"
    try:
        model = WhisperModel(model_size, device=device, compute_type=compute_type)
    except Exception:
        model = WhisperModel(model_size, device="cpu", compute_type="int8")

    segments, _ = model.transcribe(str(media_path), language=language, word_timestamps=True, vad_filter=True)
    chunks: list[CaptionChunk] = []
    for seg in segments:
        txt = (seg.text or "").strip()
        if txt:
            chunks.append(CaptionChunk(start=float(seg.start), end=float(seg.end), text=txt))
    return chunks


def track_face(media_path: pathlib.Path, duration: float, sample_fps: float = 2.0) -> FaceTrack:
    """Detect smoothed face bounding boxes via MediaPipe/OpenCV when available, else studio portrait center."""
    try:
        import cv2  # type: ignore

        cap = cv2.VideoCapture(str(media_path))
        if not cap.isOpened():
            raise RuntimeError("Could not open video for face tracking")
        src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        step = max(1, int(round(src_fps / max(0.5, sample_fps))))
        boxes: list[FaceBox] = []
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % step == 0:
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
            # Exponential smoothing to eliminate frame-to-frame jitter.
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
            return FaceTrack(boxes=smooth)
    except Exception:
        pass

    # Clean studio talking-head fallback for CPU VMs without OpenCV/MediaPipe.
    return FaceTrack(
        boxes=[
            FaceBox(t=0.0, cx=0.50, cy=0.33, w=0.20, h=0.32),
            FaceBox(t=max(0.1, duration), cx=0.50, cy=0.33, w=0.20, h=0.32),
        ]
    )


def _synth_music_bed(n: int, dur: float, swoosh_times: list[float], chord_time: float, seed: int = 31) -> np.ndarray:
    """Clean 120 BPM warm bass/kick groove + filtered swooshes + single resolving chord (zero chime/click SFX)."""
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    stereo = np.zeros((n, 2), dtype=np.float64)

    # Subtle sub pad bed
    pad = (
        0.048 * np.sin(2.0 * np.pi * 65.41 * t)
        + 0.025 * np.sin(2.0 * np.pi * 98.00 * t)
        + 0.012 * np.sin(2.0 * np.pi * 130.81 * t)
    )
    fade_in = np.clip(t / 0.25, 0.0, 1.0)
    fade_out = np.clip((dur - t) / 0.55, 0.0, 1.0)
    pad *= fade_in * fade_out
    stereo[:, 0] += pad
    stereo[:, 1] += pad

    # Warm 120 BPM soft kick + muted bass pulse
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

    # Single warm resolving chord + soft low sub hit at outro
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
    """Broadcast vocal chain matching voiceover/mixer.py (85 Hz HPF, -1.8 dB 260 Hz, +2.2 dB 3 kHz, RMS comp)."""
    from voiceover.mixer import _peaking_eq

    sos_hp = signal.butter(2, 85.0, btype="highpass", fs=sr, output="sos")
    out = signal.sosfilt(sos_hp, sig)
    out = _peaking_eq(out, sr, 260.0, -1.8, 1.1)
    out = _peaking_eq(out, sr, 3000.0, 2.2, 0.9)
    rms = float(np.sqrt(np.mean(out * out) + 1e-12))
    if rms > 1e-5:
        out = out * (0.14 / rms)
    # Soft compression above threshold
    out = np.tanh(out * 1.15) * 0.85
    return out


def _compute_duck_envelope(speech: np.ndarray, sr: int = SR, duck_db: float = -8.5) -> np.ndarray:
    """Smooth sidechain ducking envelope dropping music by duck_db while speaker is talking."""
    win = max(1, int(0.035 * sr))
    kernel = np.ones(win, dtype=np.float64) / win
    energy = np.convolve(np.abs(speech), kernel, mode="same")
    active = (energy > 0.015).astype(np.float64)
    # Smooth release (~260ms)
    rel = max(1, int(0.26 * sr))
    rel_k = np.exp(-np.arange(rel, dtype=np.float64) / (0.09 * sr))
    rel_k /= rel_k.sum()
    smooth = np.clip(np.convolve(active, rel_k, mode="same") * 1.6, 0.0, 1.0)
    duck_gain = 10.0 ** (duck_db / 20.0)
    return 1.0 - smooth * (1.0 - duck_gain)


def build_master_audio(
    src_media: pathlib.Path | None,
    out_wav: pathlib.Path,
    dur: float,
    swoosh_times: list[float],
    chord_time: float,
    music_bed: bool = True,
) -> dict:
    """Create exact N_SAMPLES stereo 48 kHz WAV with speech polish + -8.5 dB sidechain ducking."""
    n = round(dur * SR)
    stereo = np.zeros((n, 2), dtype=np.float64)
    speech_detected = False

    bed = _synth_music_bed(n, dur, swoosh_times, chord_time) if music_bed else np.zeros((n, 2), dtype=np.float64)

    if src_media is not None and probe_media(src_media)["has_audio"]:
        from voiceover.mixer import load_audio_mono

        raw_sp = load_audio_mono(src_media, sr=SR)
        if raw_sp.size > 0:
            if len(raw_sp) < n:
                sp = np.pad(raw_sp, (0, n - len(raw_sp)))
            else:
                sp = raw_sp[:n]
            rms_db = 20.0 * math.log10(max(1e-8, float(np.sqrt(np.mean(sp * sp)))))
            if rms_db > -45.0:
                speech_detected = True
                polished = _apply_vocal_polish(sp, SR)
                if music_bed:
                    duck = _compute_duck_envelope(polished, SR, duck_db=-8.5)
                    bed[:, 0] *= duck
                    bed[:, 1] *= duck
                stereo[:, 0] += polished
                stereo[:, 1] += polished

    stereo += bed
    stereo = np.tanh(stereo * 1.12)
    peak = float(np.max(np.abs(stereo))) or 1.0
    target_peak = 10.0 ** (-1.8 / 20.0)
    stereo = stereo / peak * target_peak

    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    return {"samples": n, "duration": n / SR, "speech_detected": speech_detected}
