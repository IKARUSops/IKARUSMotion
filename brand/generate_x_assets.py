#!/usr/bin/env python3
"""Generate White + Obsidian + Signal Vermilion (#FF2338) X avatar (800x800) and banner (1500x500)."""
import pathlib
from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent

AVATAR_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 800px; height: 800px; overflow: hidden; background: #FFFFFF; }
  .canvas {
    position: relative; width: 800px; height: 800px;
    display: flex; align-items: center; justify-content: center;
    background:
      radial-gradient(460px circle at 50% 50%, rgba(255,35,56,0.10), transparent 70%),
      #FFFFFF;
  }
  .grid {
    position: absolute; inset: 0;
    background-image: radial-gradient(rgba(10,10,12,0.09) 1.6px, transparent 1.6px);
    background-size: 38px 38px;
    mask-image: radial-gradient(circle at 50% 50%, #000 38%, transparent 82%);
    -webkit-mask-image: radial-gradient(circle at 50% 50%, #000 38%, transparent 82%);
  }
  .badge {
    position: relative; width: 428px; height: 428px; border-radius: 108px;
    background: linear-gradient(140deg, #FF2338 0%, #E0162B 60%, #C81028 100%);
    box-shadow:
      0 34px 72px rgba(255,35,56,0.34),
      0 18px 36px rgba(10,10,12,0.16),
      inset 0 4px 10px rgba(255,255,255,0.28);
    display: flex; align-items: center; justify-content: center;
  }
</style></head>
<body>
  <div class="canvas">
    <div class="grid"></div>
    <div class="badge">
      <svg width="248" height="248" viewBox="0 0 48 48" fill="none">
        <path d="M24 4.5L41.5 14.5V33.5L24 43.5L6.5 33.5V14.5L24 4.5Z"
              stroke="#FFFFFF" stroke-width="4" stroke-linejoin="round"/>
        <path d="M24 14L33 19.2V28.8L24 34L15 28.8V19.2L24 14Z" fill="#0A0A0C"/>
      </svg>
    </div>
  </div>
</body></html>"""

BANNER_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1500px; height: 500px; overflow: hidden; background: #060607;
    font-family: 'Liberation Sans', 'DejaVu Sans', sans-serif;
    color: #FFFFFF; -webkit-font-smoothing: antialiased;
  }
  .mono { font-family: 'Liberation Mono', 'DejaVu Sans Mono', monospace; }
  .canvas {
    position: relative; width: 1500px; height: 500px;
    background:
      radial-gradient(640px circle at 76% 32%, rgba(255,35,56,0.22), transparent 64%),
      radial-gradient(480px circle at 46% 88%, rgba(255,35,56,0.10), transparent 62%),
      #060607;
  }
  .grid {
    position: absolute; inset: 0;
    background-image: radial-gradient(rgba(255,255,255,0.09) 1.3px, transparent 1.3px);
    background-size: 36px 36px;
    mask-image: radial-gradient(ellipse 84% 84% at 62% 48%, #000 32%, transparent 100%);
    -webkit-mask-image: radial-gradient(ellipse 84% 84% at 62% 48%, #000 32%, transparent 100%);
  }
  .accent-line {
    position: absolute; top: 0; left: 0; right: 0; height: 5px;
    background: linear-gradient(90deg, #FF2338 0%, #C81028 45%, transparent 88%);
  }
  /* Bottom-left (x < 360, y > 260) intentionally clear for X avatar crop */
  .content {
    position: absolute; left: 380px; top: 0; bottom: 0; right: 350px;
    display: flex; flex-direction: column; justify-content: center;
  }
  .eyebrow {
    display: inline-flex; width: fit-content; align-items: center; gap: 9px;
    font-size: 13px; font-weight: 700; letter-spacing: 0.14em; color: #FF5768;
    padding: 7px 14px; border-radius: 999px; margin-bottom: 20px;
    background: rgba(255,35,56,0.12); border: 1px solid rgba(255,35,56,0.40);
  }
  .eyebrow i { width: 8px; height: 8px; border-radius: 50%; background: #FF2338; box-shadow: 0 0 10px #FF2338; }
  h1 {
    font-size: 76px; font-weight: 800; letter-spacing: -0.045em; line-height: 1.0;
    margin-bottom: 16px; display: flex; align-items: baseline; gap: 18px;
  }
  h1 .w { color: #FFFFFF; }
  h1 .r { color: #FF2338; text-shadow: 0 0 42px rgba(255,35,56,0.45); }
  .sub { font-size: 24px; color: #B4B4BC; line-height: 1.38; margin-bottom: 30px; max-width: 720px; }
  .pills { display: flex; gap: 12px; flex-wrap: nowrap; }
  .pill {
    font-size: 14px; font-weight: 700; color: #F4F4F5;
    padding: 10px 18px; border-radius: 10px; white-space: nowrap;
    background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.16);
  }
  .pill.hi {
    color: #FFFFFF; background: #FF2338;
    border-color: transparent; box-shadow: 0 0 30px rgba(255,35,56,0.48);
  }
  .decor {
    position: absolute; right: 54px; top: 96px; width: 280px; padding: 20px;
    border-radius: 16px; background: #101013;
    border: 1px solid rgba(255,35,56,0.34);
    box-shadow: 0 28px 70px rgba(0,0,0,0.68), 0 0 42px rgba(255,35,56,0.12);
  }
  .decor-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
  .decor-tag { font-size: 11px; font-weight: 700; color: #FFFFFF; background: #FF2338; padding: 3px 9px; border-radius: 6px; letter-spacing: 0.08em; }
  .chk { font-size: 14px; color: #E4E4E7; line-height: 2.05; display: flex; align-items: center; gap: 10px; }
  .chk b { color: #FF2338; font-weight: 800; }
  .bars { display: flex; align-items: flex-end; gap: 6px; height: 34px; margin-top: 14px; }
  .bars span { flex: 1; border-radius: 4px; background: linear-gradient(180deg, #FFFFFF, #FF2338); }
</style></head>
<body>
  <div class="canvas">
    <div class="accent-line"></div>
    <div class="grid"></div>

    <div class="content">
      <div class="eyebrow mono"><i></i> CODE-FIRST LAUNCH STUDIO</div>
      <h1><span class="w">IKARUS</span><span class="r">MOTION</span></h1>
      <div class="sub">Code-First Launch Videos for Dev Tools, SaaS &amp; 3D Products</div>
      <div class="pills mono">
        <span class="pill hi">Free 8s Custom Preview</span>
        <span class="pill">16:9 + 9:16 + Sound</span>
        <span class="pill">48h · From $25</span>
      </div>
    </div>

    <div class="decor mono">
      <div class="decor-top">
        <span style="font-size:12px;color:#9A9AA2">launch.json</span>
        <span class="decor-tag">4K · 60</span>
      </div>
      <div class="chk"><b>✓</b> Split-wipe showcase</div>
      <div class="chk"><b>✓</b> Live UI + zoom</div>
      <div class="chk"><b>✓</b> 120 BPM synced audio</div>
      <div class="chk"><b>✓</b> Ready in 48 hours</div>
      <div class="bars">
        <span style="height:35%"></span>
        <span style="height:75%"></span>
        <span style="height:55%"></span>
        <span style="height:100%"></span>
        <span style="height:68%"></span>
        <span style="height:88%"></span>
        <span style="height:45%"></span>
      </div>
    </div>
  </div>
</body></html>"""

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="/usr/bin/google-chrome",
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )
    av = browser.new_page(viewport={"width": 800, "height": 800}, device_scale_factor=1)
    av.set_content(AVATAR_HTML, wait_until="load")
    av.screenshot(path=str(OUT / "x_avatar_800x800.png"))

    bn = browser.new_page(viewport={"width": 1500, "height": 500}, device_scale_factor=1)
    bn.set_content(BANNER_HTML, wait_until="load")
    bn.screenshot(path=str(OUT / "x_banner_1500x500.png"))
    browser.close()

print(f"generated: {OUT / 'x_avatar_800x800.png'}")
print(f"generated: {OUT / 'x_banner_1500x500.png'}")
