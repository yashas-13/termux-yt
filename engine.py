#!/usr/bin/env python3
"""
TERMUXATOR Engine — Video generation with 30-sec hook→context→build→payoff→loop structure.
Generates 720x1280 vertical Shorts with cinematic HUD overlay.
Zero pip dependencies — stdlib only (subprocess + pathlib).
"""
import subprocess, random
from pathlib import Path

ROOT = Path.home() / "termux-yt"
VIDEOS = ROOT / "videos"
THUMBS = ROOT / "thumbnails"
META   = ROOT / "metadata"
for p in (VIDEOS, THUMBS, META): p.mkdir(parents=True, exist_ok=True)

FONT = "monospace"
RES_X, RES_Y = 720, 1280

# ─── Simulated outputs (fast typing feel) ──────────────────────────────
SIM = {
    "pkg update":"All packages up to date.","pkg upgrade":"Processing triggers...","pkg install":"Downloaded 42 packages.","npm install":"added 42 packages","npm start":"Server running on :3000","pip install":"Successfully installed","git clone":"Cloning... done.","curl":"ok","node":"v22.15.0","python3":"Hello from Android!","uname -a":"Linux aarch64 Android","free -h":"Mem:  6.2G  1.1G  4.8G","ls":"scripts/  videos/  downloads/","pwd":"/data/data/com.termux/files/home","whoami":"u0_a123","proot-distro":"Installing Ubuntu... done!","forge":"Mission complete.","sysbench":"CPU: 1284 events/sec","ssh-keygen":"Key generated.","crond":"crond started","9router":"Listening on :20128","nmap":"Nmap scan report for host","nginx":"nginx started","msfconsole":"metasploit v6.4","omniroute":"Models: gpt-4o, claude, gemini"
}
def sim(cmd):
    c=cmd.strip()
    for k,v in sorted(SIM.items(),key=lambda x:-len(x[0])):
        if c.startswith(k): return v
    if "version" in c or "--version" in c: return "v1.2.3"
    return "[success]"

# ─── ASS helpers ───────────────────────────────────────────────────────
def ts(s):
    h=int(s//3600);m=int((s%3600)//60);sec=s%60
    return f"{h}:{m:02d}:{sec:05.2f}"

def esc(s):
    return s.replace("\\","\\\\").replace("{","\\{").replace("}","\\}")

# ─── Generate ASS subtitle file ────────────────────────────────────────
def gen_ass(meta, commands):
    """
    30-second structure:
      0.0–1.5  HOOK       — big claim text centered
      1.5–3.0  CONTEXT    — "NO LAPTOP. NO PC." + brand
      3.0–10.0 COMMANDS   — terminal typing (fast, 4 commands)
      10.0–20.0 BUILD     — progress bar filling + status labels
      20.0–27.0 PAYOFF    — result text (success output lines)
      27.0–31.0 LOOP      — "AND THIS IS ONLY TERMUX." then cut
    """
    big   = meta.get("big","TERMUXATOR")
    claim = meta.get("claim","No PC. Just Termux.")
    lab   = meta.get("lab","001")
    title = meta.get("title","TERMUXATOR")
    lines=[]

    # ─── Style definitions ─────────────────────────────────────────────
    styles = (
        "Style: Hook,monospace,64,&H00FFFFFF,&H00000000,1,1,0,2,30,30,400\n"
        "Style: Claim,monospace,30,&H00AAAAFF,&H00000000,1,1,0,2,30,30,520\n"
        "Style: Brand,monospace,18,&H0000CCFF,&H00000000,1,1,0,2,30,30,1240\n"
        "Style: Term,monospace,26,&H0000FF00,&H00000000,1,1,0,7,40,40,200\n"
        "Style: Status,monospace,18,&H0000CCFF,&H00000000,1,1,0,5,40,40,1240\n"
        "Style: Progress,monospace,20,&H0000FF00,&H00000000,1,1,0,5,40,40,1180\n"
        "Style: Result,monospace,22,&H0000FF88,&H00000000,1,1,0,7,40,40,200\n"
        "Style: Loop,monospace,44,&H00FFFFFF,&H00000000,1,1,0,2,30,30,480\n"
        "Style: HUD,monospace,16,&H00555555,&H00000000,1,1,0,5,40,40,1260\n"
    )

    def add(dur, style, text):
        lines.append(f"Dialogue: 0,{ts(dur[0])},{ts(dur[1])},{style},,0,0,0,,{esc(text)}")

    NL = '\\N'
    AN2 = '{' + NL + '\\an2}'
    AN9 = '{' + NL + '\\an9}'

    # ─── HOOK (0.0–1.5): BIG claim text ────────────────────────────────
    add((0.0,1.5),"Hook",f"{AN2}{big}")
    add((0.0,1.5),"HUD",f"{AN9}TERMUXATOR // LAB {lab}")
    add((0.0,1.5),"HUD",f"{AN9}MISSION:{title[:24]}")

    # ─── CONTEXT (1.5–3.0): brand + claim ──────────────────────────────
    add((1.5,3.0),"Hook",f"{AN2}NO LAPTOP.{NL}NO PC.")
    add((1.5,3.0),"Brand",f"{AN2}TERMUXATOR {NL}NO PC. JUST TERMUX.")

    # ─── COMMANDS (3.0–10.0): terminal typing ───────────────────────────
    t=3.0
    for cmd in commands[:4]:
        add((t,t+0.15),"Term","~/ $ ")
        add((t+0.15,t+0.15+len(cmd)*0.03),"Term",f"~/ $ {cmd}")
        t+=0.15+len(cmd)*0.03+0.15
        out = sim(cmd)
        add((t,t+0.8),"Term",out)
        t+=0.8
    cmd_end = max(t+0.5, 10.0)

    # ─── BUILD (10.0–20.0): progress bar + status cycling ───────────────
    bar_full = 640
    for i in range(20):
        s = 10.0 + i*0.5
        e = s + 0.5
        pct = (i+1)/20
        filled = int(bar_full * pct)
        empty  = bar_full - filled
        bar = '\u2588'*int(filled/8) + '\u2591'*int(empty/8)
        label = ['AGENT \u2192 INITIALIZING','AGENT \u2192 INSTALLING','AGENT \u2192 BUILDING','AGENT \u2192 RUNNING','AGENT \u2192 SUCCESS'][min(i//4,4)]
        add((s,e),"Progress",f"{AN2}[{bar}] {int(pct*100)}%")
        add((s,e),"Status",f"{AN2}{label}")

    # ─── PAYOFF (20.0–27.0): result lines ───────────────────────────────
    add((20.0,27.0),"Result",f"{AN2}\u2713 {big}")
    add((21.0,27.0),"Result",f"{AN2}{claim}")
    add((22.0,27.0),"Result",f"{AN2}\u2713 Running on Android \u2014 right now.")

    # ─── LOOP (27.0–31.0): loop hook ───────────────────────────────────
    add((27.0,31.0),"Loop",f"{AN2}AND THIS{NL}IS ONLY TERMUX.")
    add((30.5,31.0),"Hook",f"{AN2}{big}")

    total = 31.0
    header = f"""[Script Info]
Title: TERMUXATOR
ScriptType: v4.00+
PlayResX: {RES_X}
PlayResY: {RES_Y}
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, BorderStyle, Outline, Alignment, MarginL, MarginR, MarginV
{styles}
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
{chr(10).join(lines)}"""
    return header, total

# ─── Generate video ────────────────────────────────────────────────────
def gen_video(script_id, commands, big="", claim="", title="", lab="001"):
    meta={"big":big,"claim":claim,"title":title,"lab":lab}
    ass_text, dur = gen_ass(meta, commands)
    ass_path = VIDEOS / f"{script_id}.ass"
    ass_path.write_text(ass_text)
    mp4 = VIDEOS / f"{script_id}.mp4"
    subprocess.run([
        "ffmpeg","-y",
        "-f","lavfi","-i",f"color=c=black:s={RES_X}x{RES_Y}:d={dur:.1f}:r=30",
        "-vf",f"ass={ass_path}",
        "-c:v","libx264","-preset","fast","-crf","26","-pix_fmt","yuv420p",
        str(mp4)
    ], check=True, capture_output=True)
    return mp4

# ─── Generate thumbnail (3-layer: object + big text + proof) ───────────
def gen_thumb(script_id, title, subtitle="", big=""):
    tp = THUMBS / f"{script_id}.jpg"
    # Layer 1: brand at top, Layer 2: BIG TEXT center, Layer 3: subtitle bottom
    line1 = f"TERMUXATOR\\n\\n{subtitle}"
    line2 = f"{big}"
    subprocess.run([
        "ffmpeg","-y",
        "-f","lavfi","-i",f"color=c=#0d1117:s=1280x720",
        "-vf",
        f"drawtext=text='{line1}':fontcolor=0x00CCFF:fontsize=28:x=(w-text_w)/2:y=80:box=0,"
        f"drawtext=text='{line2}':fontcolor=white:fontsize=52:x=(w-text_w)/2:y=(h-text_h)/2:box=1:boxcolor=#000000CC:boxborderw=24,"
        f"drawtext=text='NO PC. JUST TERMUX.':fontcolor=0x00FF88:fontsize=20:x=(w-text_w)/2:y=640:box=0",
        "-vframes","1","-q:v","2",str(tp)
    ], check=True, capture_output=True)
    return tp

# ─── SEO metadata ──────────────────────────────────────────────────────
def gen_meta(script_id, title, pillar, series="TERMUXATOR", claim="", big=""):
    claim_text = claim or title
    tags = ["termux","android","linux","coding","shorts","termuxator", pillar.lower()]
    desc = (
        f"{claim_text}\n\n"
        f"{title}\n\n"
        f"\U0001f4f1 YASHAS TECH \u2014 {series}\n\n"
        f"{' '.join('#'+t for t in tags[:8])}"
    )
    return {"title":f"{title} | Termux #{script_id[:2]}","description":desc,"tags":tags,"privacy":"public","categoryId":"28"}
