#!/usr/bin/env python3
"""
termux_yt_scheduler.py — Autonomous daily Short generator & uploader.
Runs via cron: 0 9 * * * /data/data/com.termux/files/usr/bin/python3 ~/termux-yt/scheduler.py
"""
import json, sys, os, random
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from engine import gen_video, gen_thumb, gen_meta
from uploader import upload_video

CONTENT = json.loads(Path(__file__).with_name("content.json").read_text())
UPLOADED_LOG = Path.home() / "termux-yt" / "uploaded.json"

def load_uploaded():
    if UPLOADED_LOG.exists():
        return json.loads(UPLOADED_LOG.read_text())
    return []

def save_uploaded(lst):
    UPLOADED_LOG.write_text(json.dumps(lst, indent=2))

def pick_next(uploaded):
    """Pick next unpublished video, with series preference."""
    available = [c for c in CONTENT if c["id"] not in uploaded]
    if not available:
        return None
    # Prefer series order: complete one series before moving on
    series_map = {}
    for c in available:
        s = c.get("series") or "OTHER"
        series_map.setdefault(s, []).append(c)
    for s in ["TERMUX POWER", "AI × TERMUX", "TERMUX DEV", "TERMUX AUTO", "TERMUX SEC", "TERMUX EXTREME"]:
        if series_map.get(s):
            return series_map[s][0]
    return available[0]

def main():
    uploaded = load_uploaded()
    nxt = pick_next(uploaded)
    if not nxt:
        print("🎉 All content published! Update content.json for more.")
        return

    print(f"\n🎬 Generating: {nxt['id']} — {nxt['title']}")
    
    mp4 = gen_video(nxt["id"], nxt["commands"], nxt.get("title_lines"))
    thumb = gen_thumb(nxt["id"], nxt.get("thumb_title", nxt["title"]), nxt.get("series",""))
    meta = gen_meta(nxt["id"], nxt["title"], nxt["pillar"], nxt.get("series"))

    print(f"📦 Video: {mp4}")
    print(f"🖼  Thumb: {thumb}")
    print(f"📝 Title: {meta['title']}")

    try:
        upload_video(str(mp4), meta["title"], meta["description"], meta["tags"], meta["privacy"])
        uploaded.append(nxt["id"])
        save_uploaded(uploaded)
        print(f"✅ Published & logged!")
    except Exception as e:
        print(f"❌ Upload failed: {e}")

if __name__ == "__main__":
    main()