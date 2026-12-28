#!/usr/bin/env python3
"""Capture crisp real Playwright screenshots of docs/index.html for video & portfolio review."""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE_URL = (ROOT / "docs/index.html").as_uri()
OUT_ASSETS = ROOT / "templates/saas_launch/assets"
OUT_ASSETS.mkdir(parents=True, exist_ok=True)
OUT_QA = ROOT / "out"
OUT_QA.mkdir(parents=True, exist_ok=True)

def trigger_reveals(page):
    max_y = page.evaluate("document.documentElement.scrollHeight")
    step = 600
    y = 0
    while y < max_y:
        page.evaluate(f"window.scrollTo(0, {y})")
        page.wait_for_timeout(120)
        y += step
    page.evaluate(f"window.scrollTo(0, {max_y})")
    page.wait_for_timeout(350)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(450)


with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path="/usr/bin/google-chrome",
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )
    # 1. QA full-page desktop & mobile + 320px overflow check
    qa_d = b.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    qa_d.goto(SITE_URL, wait_until="load")
    qa_d.wait_for_timeout(450)
    trigger_reveals(qa_d)
    qa_d.screenshot(path=str(OUT_QA / "v3_desktop.png"), full_page=True)

    qa_m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    qa_m.goto(SITE_URL, wait_until="load")
    qa_m.wait_for_timeout(400)
    trigger_reveals(qa_m)
    qa_m.screenshot(path=str(OUT_QA / "v3_mobile.png"), full_page=True)

    qa_320 = b.new_page(viewport={"width": 320, "height": 720}, device_scale_factor=1)
    qa_320.goto(SITE_URL, wait_until="load")
    qa_320.wait_for_timeout(300)
    ov = qa_320.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    sw = qa_320.evaluate("document.documentElement.scrollWidth")
    print(f"320px overflow check: ok={ov} scrollWidth={sw}")

    # 2. High-res 1280x720 screenshots of actual website sections for Act 3 & Act 4 video frames
    vp = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
    vp.goto(SITE_URL, wait_until="load")
    vp.wait_for_timeout(550)
    vp.screenshot(path=str(OUT_ASSETS / "site_hero.jpg"), type="jpeg", quality=92)

    # Hide sticky header when capturing lower sections so full section frames cleanly
    vp.evaluate("document.querySelector('header').style.display='none'")

    def snap_section(selector, name, pad_top=24):
        top = vp.evaluate(f"document.querySelector('{selector}').getBoundingClientRect().top + window.scrollY")
        vp.evaluate(f"window.scrollTo(0, Math.max(0, {top - pad_top}))")
        vp.wait_for_timeout(650)
        vp.screenshot(path=str(OUT_ASSETS / name), type="jpeg", quality=92)

    snap_section("#formats", "site_catalog_all.jpg", 22)
    # Measure exact search input center relative to this scrolled viewport (for animated cursor sync!)
    search_box = vp.evaluate("""() => {
        const r = document.querySelector('#formatSearch').getBoundingClientRect();
        return { x: r.left / window.innerWidth, y: r.top / window.innerHeight, w: r.width / window.innerWidth, h: r.height / window.innerHeight };
    }""")
    print("search_box_norm:", search_box)

    # Actually type "launch" into the real search input on our live page!
    vp.fill("#formatSearch", "launch")
    vp.wait_for_timeout(400)
    vp.screenshot(path=str(OUT_ASSETS / "site_catalog_filtered.jpg"), type="jpeg", quality=92)
    vp.fill("#formatSearch", "")

    snap_section("#specs", "site_bento.jpg", 18)
    snap_section("#pricing", "site_pricing.jpg", 22)

    b.close()

print("captured site screenshots ->", OUT_ASSETS)
