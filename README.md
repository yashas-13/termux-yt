# 📱 TERMUXATOR — Termux YouTube Shorts Automation Pipeline

> **NO PC. JUST TERMUX.**

100% local, lightweight YouTube automation pipeline for Termux (Android). Generates vertical code/terminal videos engineered around the **TERMUXATOR clickbait system** — hook → context → build → payoff → loop — with cinematic HUD overlays.

---

## 🧬 The TERMUXATOR Content Framework

Every Short follows a proven 30-second retention structure:

```
0.0–1.5s   HOOK      Big claim text on black. "ANDROID IS LINUX"
1.5–3.0s   CONTEXT   "NO LAPTOP. NO PC." + brand
3.0–10.0s  COMMANDS  Terminal typing (fast)
10.0–20.0s BUILD     Progress bar + AGENT → status cycling
20.0–27.0s PAYOFF    ✓ Result + proof lines
27.0–31.0s LOOP      "AND THIS IS ONLY TERMUX." → cut to hook
```

Titles use the **"IMPOSSIBLE" formula** — make viewers think *"Wait… Android can do that?"*

| Weak | TERMUXATOR Strong |
|---|---|
| How to install Python in Termux | I WROTE PYTHON ON MY PHONE |
| Run a Python web server in Termux | MY PHONE IS NOW A SERVER |
| Install Ubuntu using proot-distro | ANDROID IS SECRETLY LINUX |

**Rule: exaggerate curiosity, never fabricate the result.** Claim → Prove in the same 30s.

---

## 📁 Repository Structure

```
termux-yt/
├── engine.py           # FFmpeg + ASS renderer (30s structure, HUD, progress)
├── uploader.py         # Stdlib-only YouTube uploader (OAuth device flow)
├── scheduler.py        # Cron runner — next video daily
├── content.json        # 20 TERMUXATOR Shorts (title, big, claim, commands)
├── batch_meta.json     # Generated SEO titles/descriptions/tags
├── README.md
├── videos/             # Rendered 720x1280 vertical MP4s
└── thumbnails/         # HUD-style 1280x720 JPGs
```

---

## ⚡ Quick Start

```bash
pkg update && pkg upgrade -y
pkg install python nodejs git ffmpeg -y
```

Generate all 20 videos + thumbnails:
```bash
python3 -c "
import json, sys; sys.path.insert(0,'.')
from engine import gen_video, gen_thumb, gen_meta
for c in json.load(open('content.json')):
    gen_video(c['id'], c['commands'], c.get('big'), c.get('claim'), c['title'], c.get('lab','001'))
    gen_thumb(c['id'], c['title'], c.get('lab','001'), c['big'])
    print('✅', c['id'])
"
```

---

## 🔐 Upload Credentials (required once)

YouTube uploads need **OAuth client credentials** (API key alone can't upload):

1. [Google Cloud Console](https://console.cloud.google.com) → project
2. Enable **YouTube Data API v3**
3. **Credentials → Create Credentials → OAuth client ID** → **Desktop app**
4. Download JSON → save to `~/.config/termux-yt/client_secrets.json`

First run does the device-code login; afterwards `token.json` auto-refreshes.

---

## 🌐 Live Preview Web App

```bash
python3 webapp.py
# open http://localhost:8123
```

Local HTML/video gallery + one-tap upload: preview each Short, edit title/description/tags/privacy, upload straight from browser. Device-auth prompt appears in-page (no terminal needed). Stdlib server — zero pip deps.

---

## 🤖 Daily Automation

```bash
echo "0 9 * * * python3 /data/data/com.termux/files/home/termux-yt/scheduler.py" | crontab -
```

---

## 📈 Track What Matters (Shorts analytics)

| Metric | Signal |
|---|---|
| Viewed vs swiped | Hook strength |
| Average % viewed | Retention |
| Rewatches | Loop effect |
| Likes/comments/shares | Conversation + virality |
| Subscribers gained | Brand strength |

*Authorized by Yashas Tech / TERMUXATOR.*