#!/usr/bin/env python3
"""
termux_yt_engine.py — Video generation + thumbnail + SEO + upload engine.
Used by termux_yt_scheduler.py for autonomous daily uploads.
"""
import os, sys, json, subprocess, random
from pathlib import Path

ROOT = Path.home() / "termux-yt"
VIDEOS = ROOT / "videos"
THUMBS = ROOT / "thumbnails"
META   = ROOT / "metadata"
for p in (VIDEOS, THUMBS, META): p.mkdir(parents=True, exist_ok=True)

FONT = "monospace"
RES_X, RES_Y = 720, 1280

SIM = {
    "pkg update": "All packages up to date.\n",
    "pkg upgrade": "Processing triggers...\n",
    "pkg install": "Downloading... Done.\n",
    "npm install": "added 42 packages in 3s\n",
    "npm start": "Listening on :3000\n",
    "pip install": "Successfully installed.\n",
    "git clone": "Cloning... done.\n",
    "curl": '{"ok":true}\n',
    "node": "v22.15.0\n",
    "python3": "Python 3.11.9\n",
    "uname -a": "Linux aarch64 Android\n",
    "free -h": "Mem:  6.2G  1.1G  4.8G\n",
    "ls": "scripts/  videos/  downloads/\n",
    "pwd": "/data/data/com.termux/files/home\n",
    "whoami": "u0_a123\n",
    "proot-distro": "Installation finished!\n",
    "vncserver": "New desktop localhost:1\n",
    "9router": "Listening on :20128\n",
    "forge": "Mission started.\n",
    "msfconsole": "=[ metasploit v6.4 ]\n",
    "sysbench": "CPU: 1284 events/sec\n",
    "omniroute": "Models: gpt-4o, claude\n",
    "ssh-keygen": "Key generated.\n",
    "crond": "crond started\n",
}

def sim(cmd):
    c = cmd.strip()
    for k, v in sorted(SIM.items(), key=lambda x: -len(x[0])):
        if c.startswith(k): return v
    if "version" in c: return "v1.2.3\n"
    return "[ok]\n"

def fmt(s):
    h=int(s//3600); m=int((s%3600)//60); sec=s%60
    return f"{h}:{m:02d}:{sec:05.2f}"

def gen_ass(events, name):
    screen, lines = [""], []
    for i, (t, chunk) in enumerate(events):
        en = events[i+1][0] if i+1<len(events) else t+2
        for ch in chunk:
            if ch=="\n": screen.append("")
            elif ch!="\r": screen[-1]+=ch
        s = "Title" if screen[0].startswith("#") else "Term"
        txt = "\\N".join(screen).replace("\\","\\\\").replace("{","\\{").replace("}","\\}")
        lines.append(f"Dialogue: 0,{fmt(t)},{fmt(en)},{s},,0,0,0,,{txt}")
    return f"""[Script Info]
Title: {name}
ScriptType: v4.00+
PlayResX: {RES_X}
PlayResY: {RES_Y}
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, BorderStyle, Outline, Alignment, MarginL, MarginR, MarginV
Style: Term,{FONT},32,&H0000FF00,&H00000000,1,1,0,7,30,30,60
Style: Title,{FONT},42,&H00FFFFFF,&H00000000,1,1,2,2,30,30,120
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
{chr(10).join(lines)}
"""

def gen_video(script_id, commands, title_lines=None):
    events, t = [], 0.0
    for line in (title_lines or []):
        events.append((t, f"# {line}\n")); t += 1.0
    for cmd in commands:
        events.append((t, "~/ $ ")); t += 0.15
        for ch in cmd: events.append((t, ch)); t += 0.035
        events.append((t, "\n")); t += 0.2
        out = sim(cmd)
        events.append((t, out)); t += 0.5
        events.append((t, "\n")); t += 0.15
    dur = events[-1][0] + 1.5
    ass_path = VIDEOS / f"{script_id}.ass"
    ass_path.write_text(gen_ass(events, script_id))
    mp4 = VIDEOS / f"{script_id}.mp4"
    subprocess.run(["ffmpeg","-y","-f","lavfi","-i",f"color=c=black:s={RES_X}x{RES_Y}:d={dur:.1f}:r=30",
        "-vf",f"ass={ass_path}","-c:v","libx264","-preset","fast","-crf","26","-pix_fmt","yuv420p",str(mp4)],
        check=True, capture_output=True)
    return mp4

def gen_thumb(script_id, title, subtitle=""):
    tp = THUMBS / f"{script_id}.jpg"
    txt = f"TERMUX LAB\\n\\n{title}\\n{subtitle}"
    subprocess.run(["ffmpeg","-y","-f","lavfi","-i",f"color=c=#0d1117:s=1280x720",
        "-vf",f"drawtext=text='{txt}':fontcolor=white:fontsize=44:x=(w-text_w)/2:y=(h-text_h)/2:box=1:boxcolor=#000000AA:boxborderw=20",
        "-vframes","1","-q:v","2",str(tp)], check=True, capture_output=True)
    return tp

def gen_meta(script_id, title, pillar, series=None):
    hooks = ["Your Android can do THIS.","No PC. Just Termux.","I turned my phone into a server."]
    tags = ["termux","android","linux",pillar.lower(),"shorts"] + ([series.lower()] if series else [])
    return {
        "title": f"{title} | Termux #{random.randint(1,99):02d}",
        "description": f"{random.choice(hooks)}\n\n{title}\n\n📱 YASHAS TECH\n\n{' '.join('#'+t for t in tags[:5])}",
        "tags": tags, "privacy": "public", "categoryId": "28"
    }

# ─── YOUTUBE UPLOAD ────────────────────────────────────────────────────
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CREDS = Path.home() / ".config" / "termux-yt"
SECRETS = CREDS / "client_secrets.json"
TOKEN   = CREDS / "token.json"

def get_yt():
    try:
        from googleapiclient.discovery import build
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
    except ImportError:
        subprocess.run([sys.executable,"-m","pip","install","-q","google-api-python-client","google-auth-oauthlib"], check=True)
        from googleapiclient.discovery import build
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials

    if not SECRETS.exists(): return None
    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token: creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(SECRETS), SCOPES)
            creds = flow.run_local_server(port=0, open_browser=False)
        TOKEN.write_text(creds.to_json()); os.chmod(TOKEN, 0o600)
    return build("youtube", "v3", credentials=creds)

def upload(yt, path, title, desc, tags, priv="public"):
    from googleapiclient.http import MediaFileUpload
    body = {"snippet":{"title":title,"description":desc,"tags":tags,"categoryId":"28"},
            "status":{"privacyStatus":priv,"selfDeclaredMadeForKids":False}}
    media = MediaFileUpload(str(path), chunksize=-1, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status: print(f"  Upload {int(status.progress()*100)}%")
    print(f"  ✅ Uploaded: https://youtu.be/{resp.get('id')}")
    return resp.get("id")