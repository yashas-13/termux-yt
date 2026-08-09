# 📱 YASHAS TECH — Termux YouTube Shorts Automation Pipeline

100% local, lightweight YouTube automation pipeline for Termux. Generates vertical code/terminal walkthrough videos, overlay thumbnails, and auto-generated SEO metadata.

---

## 📁 Repository Structure

```
~/termux-yt/
├── engine.py           # Core video (FFmpeg + ASS) & thumbnail renderer
├── uploader.py         # Resumable YouTube API Uploader (Zero pip dependencies)
├── scheduler.py        # Cron runner (loads content.json, builds next, uploads)
├── content.json        # 20-Shorts content database (commands, metadata)
├── uploaded.json       # Logs of already published IDs
├── batch_meta.json     # Generated title, description, and tags metadata for copy/paste
├── README.md           # This document
├── videos/             # Rendered vertical MP4 videos (720x1280)
└── thumbnails/         # Rendered HUD terminal style thumbnails (1280x720)
```

---

## ⚡ Setup & Run

### 1. Requirements

Ensure you have system dependencies installed:
```bash
pkg update && pkg upgrade -y
pkg install python nodejs git ffmpeg -y
```

### 2. Generate Next Batch of Videos & Thumbnails

You can generate all remaining video and thumbnail assets by running:
```bash
python3 -c "
import json, sys
sys.path.insert(0, '.')
from engine import gen_video, gen_thumb, gen_meta
content = json.loads(open('content.json').read())
for c in content:
    mp4 = gen_video(c['id'], c['commands'], c.get('title_lines'))
    thumb = gen_thumb(c['id'], c.get('thumb_title', c['title']), c.get('series',''))
    print(f'✅ Generated {c[\"id\"]}')
"
```

### 3. YouTube API Credentials (OAuth Setup for Uploads)

YouTube Data API v3 write/upload operations require a user session token.

1. Visit the [Google Cloud Console](https://console.cloud.google.com).
2. Create/select a project with the **YouTube Data API v3** enabled.
3. Go to **APIs & Services** > **Credentials**.
4. Click **Create Credentials** > **OAuth client ID**.
5. Select Application Type: **Desktop app**.
6. Download the credential JSON, and save it on your phone to:
   `~/.config/termux-yt/client_secrets.json`

---

## 🤖 Automate Daily Uploads

Add the scheduler script to your Termux crontab to generate and upload a new video automatically every morning at 9:00 AM:

```bash
# Add to crontab
echo "0 9 * * * python3 /data/data/com.termux/files/home/termux-yt/scheduler.py" | crontab -
```

On the first run, the script will output a Google OAuth link. Open it in your mobile browser, sign in to your channel's Google account, paste the code back, and the pipeline is fully authorized for future headless daily uploads.

---

## 📦 Manual Upload Reference

If uploading manually via the YouTube Studio App, reference `batch_meta.json` in this directory for copy-paste friendly Titles, Descriptions, Tags, and Video links:

```bash
cat batch_meta.json
```

---

*Powered by Yashas Tech Termux Automation Engine.*
