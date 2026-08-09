#!/usr/bin/env python3
"""
TERMUXATOR WebApp — Local preview gallery + YouTube upload.
Run: python3 webapp.py → open http://localhost:8123
"""
import json, os, threading, mimetypes, html
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import sys
sys.path.insert(0, str(Path(__file__).parent))

from engine import gen_video, gen_thumb, gen_meta
from uploader import upload_video

ROOT = Path(__file__).parent
VIDEOS = ROOT / "videos"
THUMBS = ROOT / "thumbnails"
CONTENT_FILE = ROOT / "content.json"
UPLOADED_FILE = ROOT / "uploaded.json"
WEB_DIR = ROOT / "web"
WEB_DIR.mkdir(exist_ok=True)

with open(CONTENT_FILE) as f:
    CONTENT = json.load(f)

def load_uploaded():
    if UPLOADED_FILE.exists():
        return set(json.load(UPLOADED_FILE))
    return set()

def save_uploaded(s):
    UPLOADED_FILE.write_text(json.dumps(list(s), indent=2))

UPLOADED = load_uploaded()

# ─── Upload state (global for single-user) ────────────────────────────
UPLOAD_STATE = {
    "id": None, "status": "idle", "progress": 0,
    "video_id": None, "error": None, "auth_url": None, "auth_code": None,
}
UPLOAD_LOCK = threading.Lock()

def build_gallery():
    items = []
    for c in CONTENT:
        vid = c["id"]
        items.append({
            "id": vid,
            "title": c["title"],
            "big": c.get("big", ""),
            "pillar": c["pillar"],
            "lab": c.get("lab", ""),
            "video": f"/videos/{vid}.mp4",
            "thumb": f"/thumbnails/{vid}.jpg",
            "uploaded": vid in UPLOADED,
        })
    return items

# ─── Background upload worker ─────────────────────────────────────────
def upload_worker(vid, title, desc, tags, privacy):
    global UPLOAD_STATE
    def set_state(**kw):
        with UPLOAD_LOCK:
            UPLOAD_STATE.update(kw)

    def auth_cb(url, code):
        set_state(status="waiting_auth", auth_url=url, auth_code=code)

    def progress_cb(pct):
        set_state(status="uploading", progress=round(pct * 100))

    try:
        set_state(id=vid, status="init", progress=0, error=None, video_id=None)
        meta = next(c for c in CONTENT if c["id"] == vid)
        mp4 = VIDEOS / f"{vid}.mp4"
        upload_video(str(mp4), title, desc, tags, privacy, progress_cb)
        UPLOADED.add(vid)
        save_uploaded(UPLOADED)
        set_state(status="done", progress=100)
    except BaseException as e:
        set_state(status="error", error=str(e))

# ─── HTTP Handler ─────────────────────────────────────────────────────
class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self.send_response(302)
            self.send_header("Location", "/web/")
            self.end_headers()
            return

        if path.startswith("/api/videos"):
            self._json(build_gallery())
            return

        if path == "/api/upload/status":
            with UPLOAD_LOCK:
                self._json(dict(UPLOAD_STATE))
            return

        if path.startswith("/videos/") or path.startswith("/thumbnails/"):
            super().do_GET()
            return

        if path.startswith("/web/"):
            rel = path[len("/web/"):].split("?")[0]
            if not rel:
                rel = "index.html"
            fp = WEB_DIR / rel
            if fp.is_file():
                ctype, _ = mimetypes.guess_type(str(fp))
                data = fp.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self.send_error(404)
            return

        self.send_error(404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/upload":
            self.send_error(404)
            return

        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode())
        vid = body.get("id")
        title = body.get("title", "")
        desc = body.get("description", "")
        tags = body.get("tags", [])
        privacy = body.get("privacy", "private")

        with UPLOAD_LOCK:
            if UPLOAD_STATE["status"] in ("init", "uploading", "waiting_auth"):
                self._json({"error": "Upload in progress"}, 409)
                return

        # Start upload thread
        threading.Thread(target=upload_worker, args=(vid, title, desc, tags, privacy), daemon=True).start()
        self._json({"status": "started"})

    def _json(self, data, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, fmt, *args):
        pass  # quiet

# ─── Run ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    PORT = 8123
    server = ThreadingHTTPServer(("", PORT), Handler)
    print(f"🌐 TERMUXATOR web UI → http://localhost:{PORT}")
    print(f"   Serve: {ROOT}")
    server.serve_forever()