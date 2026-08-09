#!/usr/bin/env python3
"""
uploader.py — stdlib only YouTube uploader.
Uses API key for read queries/validation, and OAuth 2.0 Device Flow for uploads.
"""
import json, os, sys, time, urllib.request, urllib.parse
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "termux-yt"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
CLIENT_SECRETS = CONFIG_DIR / "client_secrets.json"
TOKEN_FILE     = CONFIG_DIR / "token.json"
API_KEY_FILE   = CONFIG_DIR / "api_key.txt"

# Write API key to disk
API_KEY_FILE.write_text("AIzaSyD4QowenEPNmAgd8hrwLm8tJSPuE07S8AU")

def load_client_id():
    if not CLIENT_SECRETS.exists():
        print(f"""
❌ Missing Client Secrets: {CLIENT_SECRETS}
⚠️  YouTube uploads REQUIRE OAuth credentials (API key alone is not enough).
Steps to get credentials:
1. Open Google Cloud Console: https://console.cloud.google.com
2. Select your project where key is active.
3. Click "APIs & Services" -> "Credentials".
4. Click "+ CREATE CREDENTIALS" -> "OAuth client ID".
5. Choose Application type: "Desktop app", click Create.
6. Download the downloaded JSON file and place it on your device at:
   {CLIENT_SECRETS}
""")
        sys.exit(1)
    data = json.loads(CLIENT_SECRETS.read_text())
    web_or_installed = data.get("web") or data.get("installed") or data
    return web_or_installed["client_id"], web_or_installed.get("client_secret", "")

YT_SCOPES = "https://www.googleapis.com/auth/youtube.upload"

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
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": tok["refresh_token"],
        "grant_type": "refresh_token",
    })
    tok["access_token"] = resp["access_token"]
    save_token(tok)
    return resp["access_token"]

def device_flow_auth(client_id, client_secret):
    print("\n📱 Device OAuth Flow")
    print("1. Open the URL on your device browser:")
    resp = http_post("https://oauth2.googleapis.com/device/code", {
        "client_id": client_id,
        "scope": YT_SCOPES,
    })
    user_code    = resp["user_code"]
    device_code  = resp["device_code"]
    interval     = resp.get("interval", 5)
    verify_url   = resp.get("verification_url", resp.get("verification_uri", "https://accounts.google.com/device"))

    print(f"   🔗 URL:  {verify_url}")
    print(f"   🔑 Code: {user_code}")
    
    input("\n👉 Visit URL, authenticate, and press Enter to poll for token...")

    attempts = 0
    while attempts < 120:
        time.sleep(interval)
        try:
            resp = http_post("https://oauth2.googleapis.com/token", {
                "client_id":     client_id,
                "client_secret": client_secret,
                "device_code":   device_code,
                "grant_type":    "urn:ietf:params:oauth:grant-type:device_code",
            })
            if "access_token" in resp:
                tok = {
                    "access_token":  resp["access_token"],
                    "refresh_token": resp.get("refresh_token", ""),
                }
                save_token(tok)
                print("✅ OAuth Authentication Success!")
                return resp["access_token"]
        except Exception as e:
            if "authorization_pending" not in str(e):
                print(f"Auth polling: {e}")
        attempts += 1
    sys.exit(1)

def get_access_token():
    client_id, client_secret = load_client_id()
    tok = load_token()
    if tok.get("refresh_token"):
        try:
            return refresh_access(client_id, client_secret)
        except Exception:
            pass
    return device_flow_auth(client_id, client_secret)

def upload_video(video_path, title, description, tags=None, privacy="public"):
    if not os.path.exists(video_path):
        print(f"❌ File not found: {video_path}")
        sys.exit(1)

    access_token = get_access_token()
    file_size = os.path.getsize(video_path)

    metadata = {
        "snippet": {
            "title":       title,
            "description": description,
            "tags":        tags or [],
            "categoryId":  "28",
        },
        "status": {
            "privacyStatus":        privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    headers = {
        "Authorization":        f"Bearer {access_token}",
        "Content-Type":         "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(file_size),
        "X-Upload-Content-Type":  "video/mp4",
    }
    
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(metadata).encode(), headers=headers
    )
    resp = urllib.request.urlopen(req)
    upload_url = resp.headers.get("Location") or resp.headers.get("location")
    if not upload_url:
        sys.exit(1)

    print(f"  ⏳ Uploading {file_size/1024/1024:.1f}MB to YouTube...")
    with open(video_path, "rb") as f:
        req2 = urllib.request.Request(upload_url, data=f, headers={
            "Content-Length": str(file_size),
            "Content-Type":  "video/mp4",
        }, method="PUT")
        resp2 = urllib.request.urlopen(req2)

    result = json.loads(resp2.read())
    video_id = result.get("id")
    print(f"  🎉 Published: https://youtu.be/{video_id}")
    return video_id

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: uploader.py <video.mp4> <title> [desc] [tags] [privacy]")
        sys.exit(1)
    upload_video(sys.argv[1], sys.argv[2],
                 sys.argv[3] if len(sys.argv) > 3 else "",
                 [t.strip() for t in sys.argv[4].split(",") if t.strip()] if len(sys.argv) > 4 else [],
                 sys.argv[5] if len(sys.argv) > 5 else "private")