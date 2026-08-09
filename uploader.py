#!/usr/bin/env python3
"""
uploader.py — YouTube upload via stdlib only. Chunked resumable upload + device OAuth flow.
"""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "termux-yt"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
CLIENT_SECRETS = CONFIG_DIR / "client_secrets.json"
TOKEN_FILE     = CONFIG_DIR / "token.json"

YT_SCOPES = "https://www.googleapis.com/auth/youtube.upload"

# ─── OAuth Helpers ─────────────────────────────────────────────────────
def load_client_id():
    if not CLIENT_SECRETS.exists():
        raise SystemExit(f"Missing: {CLIENT_SECRETS}\n"
                         "1. https://console.cloud.google.com\n"
                         "2. Create OAuth Desktop App credentials\n"
                         f"3. Save JSON to {CLIENT_SECRETS}")
    data = json.loads(CLIENT_SECRETS.read_text())
    web_or_installed = data.get("web") or data.get("installed") or data
    return web_or_installed["client_id"], web_or_installed.get("client_secret", "")

def http_post(url, body_dict):
    data = urllib.parse.urlencode(body_dict).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())

def load_token():
    if TOKEN_FILE.exists():
        return json.loads(TOKEN_FILE.read_text())
    return {}

def save_token(tok):
    TOKEN_FILE.write_text(json.dumps(tok, indent=2))

def refresh_access(client_id, client_secret):
    tok = load_token()
    if "refresh_token" not in tok:
        return None
    resp = http_post("https://oauth2.googleapis.com/token", {
        "client_id": client_id, "client_secret": client_secret,
        "refresh_token": tok["refresh_token"], "grant_type": "refresh_token",
    })
    tok["access_token"] = resp["access_token"]
    save_token(tok)
    return resp["access_token"]

def device_flow_auth(client_id, client_secret, flow_cb=None):
    """Device code OAuth flow. flow_cb(url, code) for web UI; CLI otherwise."""
    resp = http_post("https://oauth2.googleapis.com/device/code", {
        "client_id": client_id, "scope": YT_SCOPES,
    })
    user_code   = resp["user_code"]
    device_code = resp["device_code"]
    interval    = resp.get("interval", 5)
    verify_url  = resp.get("verification_url", resp.get("verification_uri", "https://accounts.google.com/device"))
    if flow_cb:
        flow_cb(verify_url, user_code)
    else:
        print(f"\n📱  Open: {verify_url}")
        print(f"🔑  Code: {user_code}\n")
        input("Press Enter after authorising...\n")
    attempts = 0
    while attempts < 120:
        time.sleep(interval)
        try:
            resp = http_post("https://oauth2.googleapis.com/token", {
                "client_id": client_id, "client_secret": client_secret,
                "device_code": device_code,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            })
            if "access_token" in resp:
                tok = {"access_token": resp["access_token"],
                       "refresh_token": resp.get("refresh_token", "")}
                save_token(tok)
                return resp["access_token"]
        except Exception:
            pass
        attempts += 1
    raise SystemExit("Auth timed out")

def get_access_token(flow_cb=None):
    client_id, client_secret = load_client_id()
    tok = load_token()
    if tok.get("refresh_token"):
        try:
            return refresh_access(client_id, client_secret)
        except Exception:
            pass
    return device_flow_auth(client_id, client_secret, flow_cb)

# ─── Resumable Upload ──────────────────────────────────────────────────
def upload_video(video_path, title, description, tags=None, privacy="public", progress_cb=None):
    """Chunked resumable upload. progress_cb(fraction) reports progress."""
    if not os.path.exists(video_path):
        raise FileNotFoundError(video_path)

    access_token = get_access_token()
    file_size = os.path.getsize(video_path)
    metadata = {
        "snippet": {"title": title, "description": description,
                     "tags": tags or [], "categoryId": "28"},
        "status":  {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    headers = {
        "Authorization":           f"Bearer {access_token}",
        "Content-Type":            "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(file_size),
        "X-Upload-Content-Type":  "video/mp4",
    }
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos"
        "?uploadType=resumable&part=snippet,status",
        data=json.dumps(metadata).encode(), headers=headers)
    resp = urllib.request.urlopen(req)
    upload_url = resp.headers.get("Location") or resp.headers.get("location")
    if not upload_url:
        raise RuntimeError("No upload URL")

    print(f"  ⏳ Uploading {file_size/1024/1024:.1f}MB...")
    CHUNK = 8 * 1024 * 1024
    pos = 0
    video_id = None
    with open(video_path, "rb") as f:
        while pos < file_size:
            end = min(pos + CHUNK, file_size)
            chunk = f.read(end - pos)
            req2 = urllib.request.Request(upload_url, data=chunk, method="PUT", headers={
                "Content-Type":   "video/mp4",
                "Content-Length": str(end - pos),
                "Content-Range":  f"bytes {pos}-{end-1}/{file_size}",
            })
            try:
                resp2 = urllib.request.urlopen(req2)
                if resp2.status in (200, 201):
                    result = json.loads(resp2.read())
                    video_id = result.get("id")
                    break
            except urllib.error.HTTPError as e:
                if e.code == 308:
                    pass
                else:
                    raise RuntimeError(f"Upload failed {e.code}: {e.read().decode()}") from e
            pos = end
            if progress_cb:
                progress_cb(pos / file_size)
    print(f"  🎉 https://youtu.be/{video_id}")
    return video_id

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: uploader.py <video.mp4> <title> [desc] [tags] [privacy]")
        sys.exit(1)
    upload_video(sys.argv[1], sys.argv[2],
                 sys.argv[3] if len(sys.argv) > 3 else "",
                 [t.strip() for t in sys.argv[4].split(",") if t.strip()] if len(sys.argv) > 4 else [],
                 sys.argv[5] if len(sys.argv) > 5 else "private")