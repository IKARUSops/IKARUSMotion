#!/usr/bin/env python3
"""Automated AI-marker linter for public site, video config, X setup, and outreach copy."""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGETS = [
    ROOT / "docs/index.html",
    ROOT / "docs/catalogue.html",
    ROOT / "docs/404.html",
    ROOT / "templates/saas_launch/config.json",
    ROOT / "templates/hyperframes_launch/config.json",
    ROOT / "templates/stickman_explainer/config.json",
    ROOT / "templates/stickman_explainer/script_explainer_18s.json",
    ROOT / "templates/talking_head/sample_plan.json",
    ROOT / "voiceover/script_demo_24s.json",
    ROOT / "voiceover/voice_catalog.json",
    ROOT / "voiceover/VOICE_CASTING_MEMO.md",
    ROOT / "voiceover/RTX3060_PC_GUIDE.md",
    ROOT / "brand/X_PROFILE_SETUP.md",
    ROOT / "outreach/dm_templates.md",
]

BANNED_WORDS = [
    "deterministic", "seamless", "elevate", "delve", "tapestry",
    "unleash", "cutting-edge", "game-changer", "revolutionize",
    "next-gen", "powered by", "bloat",
]
PURPLE_HEX = re.compile(r"#(?:6366f1|8b5cf6|a78bfa|a855f7|c084fc)\b", re.IGNORECASE)
WEIGHT_RE = re.compile(r"font-weight\s*:\s*(?:800|900)\b")
HEX_RE = re.compile(r"#[0-9a-fA-F]{3,6}\b")

issues = []

for path in TARGETS:
    if not path.exists():
        issues.append(f"MISSING FILE: {path}")
        continue
    text = path.read_text(encoding="utf-8")
    rel = path.relative_to(ROOT)
    lines = text.splitlines()

    for idx, line in enumerate(lines, 1):
        # Skip HTML comments for copy checks
        if "<!--" in line and "-->" in line and path.suffix == ".html":
            continue
        if "—" in line:
            issues.append(f"{rel}:{idx} [em-dash] Found em dash (—)")
        if "→" in line and path.suffix in (".html", ".json"):
            issues.append(f"{rel}:{idx} [U21-arrow] Found arrow (→) in UI/config")
        low = line.lower()
        for w in BANNED_WORDS:
            if w in low:
                issues.append(f"{rel}:{idx} [ai-buzzword] Found '{w}'")
        if path.suffix == ".html":
            if WEIGHT_RE.search(line):
                issues.append(f"{rel}:{idx} [U19-weight] Found font-weight 800/900")
            if "backdrop-filter" in low:
                issues.append(f"{rel}:{idx} [glass-slop] Found backdrop-filter")
            if PURPLE_HEX.search(line):
                issues.append(f"{rel}:{idx} [purple-slop] Found banned indigo/violet hex")
            if "background-clip" in low and "text" in low:
                issues.append(f"{rel}:{idx} [U17-grad-text] Found gradient text clip")

    if path.name == "index.html":
        if ":focus-visible" not in text:
            issues.append(f"{rel} [a11y] Missing :focus-visible outline styles")
        if "prefers-reduced-motion" not in text:
            issues.append(f"{rel} [a11y] Missing prefers-reduced-motion media query")
        m = re.search(r"<footer[^>]*>(.*?)</footer>", text, re.DOTALL | re.IGNORECASE)
        if m and HEX_RE.search(m.group(1)):
            issues.append(f"{rel} [U5-leak] Found leaked hex code inside <footer>")

if issues:
    print("AI-MARKER AUDIT FAILED:")
    for item in issues:
        print("  -", item)
    sys.exit(1)

print(f"AI-MARKER AUDIT PASSED ({len(TARGETS)} files checked, 0 violations)")
