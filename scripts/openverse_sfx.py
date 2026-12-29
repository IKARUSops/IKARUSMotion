#!/usr/bin/env python3
"""Commercial-safe Openverse CC0 SFX fetcher (no API key required).

Searches api.openverse.org/v1/audio/ with mandatory license=cc0&source=freesound
filters, respects the anonymous 200 req/day quota (one search per category),
and records every downloaded asset verbatim into credits.txt.
"""
import argparse
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

API_URL = "https://api.openverse.org/v1/audio/"


def safe_slug(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip().lower()).strip("_")
    return (slug[:48] or "sfx")


def search_openverse_cc0(query: str, limit: int, max_duration_ms: int) -> list[dict]:
    params = urllib.parse.urlencode({
        "q": query,
        "license": "cc0",
        "source": "freesound",
        "page_size": max(1, min(20, limit * 2)),
    })
    req = urllib.request.Request(
        f"{API_URL}?{params}",
        headers={"User-Agent": "IKARUSMotion-SFX/1.0 (commercial-safe CC0 lookup)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    picked = []
    for item in data.get("results", []):
        if item.get("license") != "cc0":
            continue
        dur = item.get("duration") or 0
        if max_duration_ms and dur and dur > max_duration_ms:
            continue
        if not item.get("url"):
            continue
        picked.append(item)
        if len(picked) >= limit:
            break
    return picked


def main() -> int:
    parser = argparse.ArgumentParser(description="Search and download CC0 Freesound SFX via Openverse.")
    parser.add_argument("--query", required=True, help="Single category search term (e.g. 'whoosh', 'paper flip').")
    parser.add_argument("--limit", type=int, default=5, help="Max files to return (default: 5).")
    parser.add_argument("--max-ms", type=int, default=12000, help="Skip clips longer than N ms (0 = no cap).")
    parser.add_argument("--out", default="sfx", help="Output directory for downloaded audio and credits.txt.")
    parser.add_argument("--dry-run", action="store_true", help="Print candidates without downloading.")
    args = parser.parse_args()

    try:
        items = search_openverse_cc0(args.query, args.limit, args.max_ms)
    except Exception as exc:
        print(f"Openverse lookup failed: {exc}", file=sys.stderr)
        return 1

    if not items:
        print(f"No CC0 Freesound results matched '{args.query}'.")
        return 0

    out_dir = pathlib.Path(args.out)
    if not args.dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
    credits_path = out_dir / "credits.txt"

    for idx, item in enumerate(items, 1):
        title = item.get("title") or "untitled"
        dur_s = (item.get("duration") or 0) / 1000.0
        ext = (item.get("filetype") or "mp3").lower().lstrip(".")
        if ext not in ("mp3", "wav", "ogg", "flac", "m4a"):
            ext = "mp3"
        src_url = item.get("foreign_landing_url") or item.get("url")
        audio_url = item["url"]
        creator = item.get("creator") or "unknown"
        fname = f"{safe_slug(args.query)}_{idx:02d}_{safe_slug(title)}.{ext}"

        print(f"[{idx}] {title} ({dur_s:.2f}s, {ext}, CC0) by {creator}")
        print(f"    source: {src_url}")
        if args.dry_run:
            continue

        dest = out_dir / fname
        req = urllib.request.Request(audio_url, headers={"User-Agent": "IKARUSMotion-SFX/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dest.write_bytes(resp.read())

        credit_line = (
            f"{fname} | title={title} | creator={creator} | license=cc0 | "
            f"source={src_url} | attribution={item.get('attribution') or 'CC0 Public Domain'}\n"
        )
        with credits_path.open("a", encoding="utf-8") as cf:
            cf.write(credit_line)
        print(f"    saved -> {dest}")

    if not args.dry_run:
        print(f"Logged CC0 metadata in {credits_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
