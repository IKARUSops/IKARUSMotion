#!/usr/bin/env python3
"""Generate clean White + Signal Vermilion (#E61E32) X avatar and real-screenshot banner (zero AI tells)."""
import base64, pathlib
from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent
shot_bytes = (OUT.parent / "templates/saas_launch/assets/site_catalog_all.jpg").read_bytes()
SITE_SHOT = "data:image/jpeg;base64," + base64.b64encode(shot_bytes).decode("ascii")

AVATAR_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 800px; height: 800px; overflow: hidden; background: #FFFFFF; }
  .canvas {
    position: relative; width: 800px; height: 800px;
    display: flex; align-items: center; justify-content: center;
    background: #FFFFFF;
  }
  .badge {
    width: 440px; height: 440px; border-radius: 108px;
    background: #E61E32;
    box-shadow: 0 32px 68px rgba(230,30,50,0.28), 0 14px 28px rgba(10,10,12,0.12);
    display: flex; align-items: center; justify-content: center;
  }
</style></head>
<body>
  <div class="canvas">
    <div class="badge">
      <svg width="250" height="250" viewBox="0 0 48 48" fill="none">
        <path d="M24 4.5L41.5 14.5V33.5L24 43.5L6.5 33.5V14.5L24 4.5Z"
              stroke="#FFFFFF" stroke-width="4" stroke-linejoin="round"/>
        <path d="M24 14L33 19.2V28.8L24 34L15 28.8V19.2L24 14Z" fill="#070709"/>
      </svg>
    </div>
  </div>
</body></html>"""

BANNER_HTML = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1500px; height: 500px; overflow: hidden; background: #070709;
    font-family: 'Liberation Sans', 'DejaVu Sans', sans-serif;
    color: #FFFFFF; -webkit-font-smoothing: antialiased;
  }}
  .mono {{ font-family: 'Liberation Mono', 'DejaVu Sans Mono', monospace; }}
  .canvas {{
    position: relative; width: 1500px; height: 500px;
    background:
      radial-gradient(560px circle at 44% 50%, rgba(230,30,50,0.22), transparent 64%),
      #070709;
  }}
  /* Bottom-left (x < 360, y > 260) clear for X avatar overlap */
  .copy {{
    position: absolute; left: 378px; top: 0; bottom: 0; width: 570px;
    display: flex; flex-direction: column; justify-content: center;
  }}
  h1 {{
    font-size: 66px; font-weight: 700; letter-spacing: -0.045em; line-height: 1.0;
    margin-bottom: 16px; display: flex; align-items: baseline; gap: 14px;
  }}
  h1 .r {{ color: #E61E32; }}
  .sub {{
    font-size: 22px; color: #B4B4BC; line-height: 1.38; margin-bottom: 24px; max-width: 520px;
  }}
  .facts {{
    font-size: 14px; color: #FFFFFF; font-weight: 600;
    display: flex; gap: 18px; align-items: center;
  }}
  .facts span {{ color: #E61E32; }}
  /* Real screenshot of our live portfolio site angled on the right */
  .shot-wrap {{
    position: absolute; right: -42px; top: 54px; width: 560px; height: 392px;
    border-radius: 14px; overflow: hidden;
    border: 1px solid rgba(255,255,255,0.16);
    box-shadow: 0 32px 80px rgba(0,0,0,0.82);
    transform: perspective(1200px) rotateY(-10deg) rotateX(2deg);
    background: #0B0B0E;
  }}
  .shot-wrap img {{
    width: 100%; height: 100%; object-fit: cover; object-position: left top;
  }}
</style></head>
<body>
  <div class="canvas">
    <div class="copy">
      <h1><span>IKARUS</span><span class="r">MOTION</span></h1>
      <div class="sub">Launch videos for software, SaaS, and 3D products. Built from real screens.</div>
      <div class="facts mono">
        <div>48h delivery</div>
        <span>/</span>
        <div>Free 8s preview</div>
        <span>/</span>
        <div>From $25</div>
      </div>
    </div>
    <div class="shot-wrap">
      <img src="{SITE_SHOT}" alt="" />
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
    bn.wait_for_timeout(200)
    bn.screenshot(path=str(OUT / "x_banner_1500x500.png"))
    browser.close()

print("updated:", OUT / "x_avatar_800x800.png", OUT / "x_banner_1500x500.png")
