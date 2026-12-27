#!/usr/bin/env python3
"""Generate crisp X (Twitter) avatar (800x800) and banner (1500x500) matching IKARUS Motion."""
import pathlib
from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent

AVATAR_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 800px; height: 800px; overflow: hidden; background: #07090F; }
  .canvas {
    position: relative; width: 800px; height: 800px;
    display: flex; align-items: center; justify-content: center;
    background:
      radial-gradient(460px circle at 28% 24%, rgba(56,189,248,0.28), transparent 68%),
      radial-gradient(460px circle at 76% 78%, rgba(167,139,250,0.26), transparent 68%),
      #07090F;
  }
  .grid {
    position: absolute; inset: 0;
    background-image: radial-gradient(rgba(148,163,184,0.22) 1.6px, transparent 1.6px);
    background-size: 40px 40px;
    mask-image: radial-gradient(circle at 50% 50%, #000 38%, transparent 82%);
    -webkit-mask-image: radial-gradient(circle at 50% 50%, #000 38%, transparent 82%);
  }
  .badge {
    position: relative; width: 430px; height: 430px; border-radius: 108px;
    background: linear-gradient(135deg, #38BDF8 0%, #60A5FA 48%, #A78BFA 100%);
    box-shadow:
      0 0 110px rgba(56,189,248,0.42),
      0 0 170px rgba(167,139,250,0.25),
      inset 0 4px 10px rgba(255,255,255,0.42),
      0 32px 70px rgba(0,0,0,0.65);
    display: flex; align-items: center; justify-content: center;
  }
</style></head>
<body>
  <div class="canvas">
    <div class="grid"></div>
    <div class="badge">
      <svg width="248" height="248" viewBox="0 0 48 48" fill="none">
        <path d="M24 4.5L41.5 14.5V33.5L24 43.5L6.5 33.5V14.5L24 4.5Z"
              stroke="#07090F" stroke-width="3.8" stroke-linejoin="round"/>
        <path d="M24 14L33 19.2V28.8L24 34L15 28.8V19.2L24 14Z" fill="#07090F"/>
      </svg>
    </div>
  </div>
</body></html>"""

BANNER_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1500px; height: 500px; overflow: hidden; background: #07090F;
    font-family: 'Liberation Sans', 'DejaVu Sans', sans-serif;
    color: #F8FAFC; -webkit-font-smoothing: antialiased;
  }
  .mono { font-family: 'Liberation Mono', 'DejaVu Sans Mono', monospace; }
  .canvas {
    position: relative; width: 1500px; height: 500px;
    background:
      radial-gradient(640px circle at 22% 18%, rgba(56,189,248,0.18), transparent 68%),
      radial-gradient(620px circle at 84% 82%, rgba(167,139,250,0.18), transparent 66%),
      #07090F;
  }
  .grid {
    position: absolute; inset: 0;
    background-image: radial-gradient(rgba(148,163,184,0.18) 1.4px, transparent 1.4px);
    background-size: 36px 36px;
    mask-image: radial-gradient(ellipse 84% 82% at 62% 48%, #000 32%, transparent 100%);
    -webkit-mask-image: radial-gradient(ellipse 84% 82% at 62% 48%, #000 32%, transparent 100%);
  }
  .accent-line {
    position: absolute; top: 0; left: 0; right: 0; height: 4px;
    background: linear-gradient(90deg, #38BDF8, #A78BFA, transparent 88%);
  }
  .vignette {
    position: absolute; inset: 0;
    background: radial-gradient(ellipse 95% 95% at 55% 50%, transparent 55%, rgba(0,0,0,0.48) 100%);
  }
  /* Subtle decorative terminal card peeking top-right */
  .decor {
    position: absolute; right: 56px; top: 52px; width: 290px; padding: 16px 18px;
    border-radius: 14px; background: rgba(14,19,32,0.72);
    border: 1px solid rgba(148,163,184,0.20);
    box-shadow: 0 24px 60px rgba(0,0,0,0.55);
    opacity: 0.72;
  }
  .dots { display: flex; gap: 6px; margin-bottom: 12px; }
  .dots span { width: 9px; height: 9px; border-radius: 50%; }
  .code { font-size: 13px; line-height: 1.75; color: #94A3B8; }
  .code b { color: #38BDF8; font-weight: 700; }
  .code em { color: #34D399; font-style: normal; }
  /* Bottom-left (x < 360, y > 260) intentionally empty for X avatar crop */
  .content {
    position: absolute; left: 380px; top: 0; bottom: 0; right: 340px;
    display: flex; flex-direction: column; justify-content: center;
  }
  .eyebrow {
    display: inline-flex; width: fit-content; align-items: center; gap: 9px;
    font-size: 13px; font-weight: 700; letter-spacing: 0.14em; color: #38BDF8;
    padding: 7px 14px; border-radius: 999px; margin-bottom: 20px;
    background: rgba(15,23,42,0.85);
    border: 1px solid rgba(56,189,248,0.36);
  }
  .eyebrow i { width: 8px; height: 8px; border-radius: 50%; background: #34D399; box-shadow: 0 0 10px #34D399; }
  h1 {
    font-size: 74px; font-weight: 700; letter-spacing: -0.04em; line-height: 1.02;
    background: linear-gradient(180deg, #FFFFFF 22%, #CBD5E1 100%);
    -webkit-background-clip: text; background-clip: text; color: transparent;
    margin-bottom: 16px;
  }
  .sub { font-size: 24px; color: #94A3B8; line-height: 1.38; margin-bottom: 30px; max-width: 720px; }
  .pills { display: flex; gap: 12px; flex-wrap: nowrap; }
  .pill {
    font-size: 14px; font-weight: 700; color: #E2E8F0;
    padding: 10px 18px; border-radius: 10px; white-space: nowrap;
    background: rgba(15,23,42,0.84); border: 1px solid rgba(148,163,184,0.24);
  }
  .pill.hi {
    color: #07090F; background: linear-gradient(135deg, #38BDF8, #BAE6FD);
    border-color: transparent; box-shadow: 0 0 28px rgba(56,189,248,0.35);
  }
</style></head>
<body>
  <div class="canvas">
    <div class="accent-line"></div>
    <div class="grid"></div>
    <div class="vignette"></div>

    <div class="content">
      <div class="eyebrow mono"><i></i> DETERMINISTIC CODE2VIDEO STUDIO</div>
      <h1>IKARUS Motion</h1>
      <div class="sub">Code-First Launch Videos for Dev Tools, SaaS &amp; 3D Products</div>
      <div class="pills mono">
        <span class="pill hi">Free 8s Custom Preview</span>
        <span class="pill">16:9 + 9:16 + Sound</span>
        <span class="pill">48h · From $25</span>
      </div>
    </div>

    <div class="decor mono">
      <div class="dots">
        <span style="background:#FF5F57"></span>
        <span style="background:#FEBC2E"></span>
        <span style="background:#28C840"></span>
      </div>
      <div class="code">
        <div><b>$</b> render launch.json</div>
        <div><em>✓</em> 16:9 &amp; 9:16 synced</div>
        <div><em>✓</em> audio mastered</div>
        <div><em>⚡</em> ready in 48h</div>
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
