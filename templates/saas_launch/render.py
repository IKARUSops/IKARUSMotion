#!/usr/bin/env python3
"""Deterministic headless-Chrome JPEG frame capture piped straight into FFmpeg."""
import json, os, pathlib, shutil, subprocess, sys
from playwright.sync_api import sync_playwright

DIR = pathlib.Path(__file__).resolve().parent
cfg_path = pathlib.Path(sys.argv[1])
wav_path = pathlib.Path(sys.argv[2])
out_path = pathlib.Path(sys.argv[3])
cfg = json.loads(cfg_path.read_text())

FPS = int(cfg.get("fps", 30))
DUR = float(cfg.get("duration", 24))
N_FRAMES = int(round(DUR * FPS))
W, H = (720, 1280) if cfg.get("aspect", "16:9") == "9:16" else (1280, 720)
out_path.parent.mkdir(parents=True, exist_ok=True)


def _find_chrome() -> str | None:
    """Find system Chrome/Chromium on Linux or Windows; return None to use Playwright Chromium."""
    for name in ("google-chrome", "chromium"):
        found = shutil.which(name)
        if found:
            return found
    candidates = [
        "/usr/bin/google-chrome",
        r"C:/Program Files/Google/Chrome/Application/chrome.exe",
        r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    ]
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(str(pathlib.Path(local_app_data) / "Google/Chrome/Application/chrome.exe"))
    for path in candidates:
        if pathlib.Path(path).exists():
            return path
    return None


ff_cmd = [
    "ffmpeg", "-v", "error", "-y",
    "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
    "-i", str(wav_path),
    "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
    str(out_path),
]

ff = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
scene_url = (DIR / "scene.html").as_uri()

try:
    with sync_playwright() as p:
        launch_kwargs = {
            "headless": True,
            "args": [
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu-sandbox",
                "--font-render-hinting=none",
            ],
        }
        chrome_path = _find_chrome()
        if chrome_path:
            launch_kwargs["executable_path"] = chrome_path
        browser = p.chromium.launch(**launch_kwargs)
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.on("pageerror", lambda err: sys.exit(f"page error: {err}"))
        page.goto(scene_url, wait_until="load")
        page.evaluate("([cfg, w, h]) => window.initScene(cfg, w, h)", [cfg, W, H])
        for i in range(N_FRAMES):
            page.evaluate("(t) => window.renderFrame(t)", i / FPS)
            ff.stdin.write(page.screenshot(type="jpeg", quality=94, animations="disabled"))
            if (i + 1) % 120 == 0 or i + 1 == N_FRAMES:
                print(f"frame {i + 1}/{N_FRAMES}", file=sys.stderr, flush=True)
        browser.close()
finally:
    if ff.stdin:
        ff.stdin.close()
    rc = ff.wait()
if rc != 0:
    sys.exit(f"ffmpeg exited with code {rc}")
print(f"video: {out_path} ({W}x{H} @ {FPS}fps, {N_FRAMES} frames, {out_path.stat().st_size} bytes)")
