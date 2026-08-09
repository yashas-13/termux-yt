#!/usr/bin/env python3
"""
TERMUXATOR scheduler — Autonomous daily Short generator & uploader.
Runs via cron: 0 9 * * * python3 ~/termux-yt/scheduler.py
"""
import json, sys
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
    """Pick next unpublished video, in content order."""
    available = [c for c in CONTENT if c["id"] not in uploaded]
    if not available:
        return None
    return available[0]

def main():
    uploaded = load_uploaded()
    nxt = pick_next(uploaded)
    if not nxt:
        print("🎉 All content published! Update content.json for more.")
        return

    print(f"\n🎬 Generating: {nxt['id']} — {nxt['title']}")

    big = nxt.get("big", "TERMUXATOR")
    claim = nxt.get("claim", "")
    mp4 = gen_video(nxt["id"], nxt["commands"], big, claim, nxt["title"], nxt.get("lab", "001"))
    thumb = gen_thumb(nxt["id"], nxt["title"], nxt.get("lab", "001"), big)
    meta = gen_meta(nxt["id"], nxt["title"], nxt["pillar"], nxt.get("series"), claim, big)

    print(f"📦 Video: {mp4}")
    print(f"🖼  Thumb: {thumb}")
    print(f"📝 Title: {meta['title']}")

    try:
        upload_video(str(mp4), meta["title"], meta["description"], meta["tags"], meta["privacy"])
        uploaded.append(nxt["id"])
        save_uploaded(uploaded)
        print("✅ Published & logged!")
    except Exception as e:
        print(f"❌ Upload failed: {e}")

if __name__ == "__main__":
    main()