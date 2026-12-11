#!/usr/bin/env python3
"""
SampleGrab server - runs on your PC.

  * Grabs audio from YouTube (and other sites yt-dlp supports) into your "crate" folder
  * Serves the chopper web app to your phone
  * Saves chops you send from the phone into a folder on your PC (ready for the MPC software)

Start:   python server.py
Needs:   pip install -U yt-dlp      (ffmpeg optional, only used if a video has no m4a audio)
"""
import hmac
import io
import json
import mimetypes
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

# ---------------------------------------------------------------- settings
HERE = Path(__file__).resolve().parent
WEB_DIR = HERE / "web"
DATA_DIR = Path(os.environ.get("SAMPLEGRAB_DATA", HERE / "SampleGrab Data")).resolve()
CRATE_DIR = DATA_DIR / "crate"          # full grabbed tracks
CHOPS_DIR = DATA_DIR / "chops"          # chops sent from the phone, one folder per project
LIBRARY_DIR = DATA_DIR / "library"      # your sample folders, copied from the phone
PROGRAMS_DIR = DATA_DIR / "programs"    # MPC programs (.xpm + WAVs), ready to copy to the SD card
PORT = int(os.environ.get("SAMPLEGRAB_PORT", "8787"))
PIN_FILE = DATA_DIR / "pin.txt"
MAX_UPLOAD = 500 * 1024 * 1024          # 500 MB cap for chop uploads

for d in (CRATE_DIR, CHOPS_DIR, LIBRARY_DIR, PROGRAMS_DIR):
    d.mkdir(parents=True, exist_ok=True)


def load_pin() -> str:
    pin = os.environ.get("SAMPLEGRAB_PIN", "").strip()
    if pin:
        return pin
    if PIN_FILE.exists():
        pin = PIN_FILE.read_text(encoding="utf-8").strip()
        if pin:
            return pin
    pin = f"{secrets.randbelow(10**6):06d}"
    PIN_FILE.write_text(pin, encoding="utf-8")
    return pin


PIN = load_pin()
_grab_lock = threading.Lock()   # one download at a time keeps YouTube happy


def safe_name(s: str, fallback: str = "untitled", limit: int = 80) -> str:
    s = re.sub(r"[^\w\- ]+", "", s or "", flags=re.UNICODE).strip()
    s = re.sub(r"\s+", " ", s)
    return (s[:limit].strip() or fallback)


# ---------------------------------------------------------------- grabbing
def grab(url: str) -> dict:
    try:
        import yt_dlp  # noqa
    except ImportError:
        raise RuntimeError("yt-dlp is not installed on the PC. Run:  pip install -U yt-dlp")

    import yt_dlp

    # Ask for info first so a repeat grab comes straight from the crate.
    base_opts = {"quiet": True, "no_warnings": True, "noplaylist": True}
    with yt_dlp.YoutubeDL(base_opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get("_type") == "playlist":
        entries = [e for e in (info.get("entries") or []) if e]
        if not entries:
            raise RuntimeError("That link is a playlist with nothing in it.")
        info = entries[0]

    vid = safe_name(f"{info.get('extractor_key', 'web')}-{info.get('id', 'x')}", "clip")
    meta_path = CRATE_DIR / f"{vid}.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if (CRATE_DIR / meta["file"]).exists():
            meta["cached"] = True
            return meta

    opts = dict(base_opts)
    opts.update({
        # m4a (AAC) decodes in every phone browser, including iPhone Safari
        "format": "bestaudio[ext=m4a]/bestaudio[acodec^=mp4a]/bestaudio/best",
        "outtmpl": str(CRATE_DIR / f"{vid}.%(ext)s"),
    })
    with _grab_lock, yt_dlp.YoutubeDL(opts) as ydl:
        info2 = ydl.extract_info(info.get("webpage_url") or url, download=True)
        path = Path(ydl.prepare_filename(info2))

    if not path.exists():
        # yt-dlp may have changed the extension
        found = sorted(CRATE_DIR.glob(f"{vid}.*"), key=lambda p: p.stat().st_mtime, reverse=True)
        found = [p for p in found if p.suffix != ".json"]
        if not found:
            raise RuntimeError("Download finished but the audio file wasn't found.")
        path = found[0]

    if path.suffix.lower() not in (".m4a", ".mp4", ".mp3", ".aac", ".wav") and shutil.which("ffmpeg"):
        out = path.with_suffix(".m4a")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vn",
                        "-c:a", "aac", "-b:a", "256k", str(out)], check=True)
        path.unlink(missing_ok=True)
        path = out

    meta = {
        "id": vid,
        "file": path.name,
        "title": info2.get("title") or info.get("title") or vid,
        "uploader": info2.get("uploader") or info2.get("channel") or "",
        "duration": info2.get("duration") or 0,
        "thumb": info2.get("thumbnail") or "",
        "source": info2.get("webpage_url") or url,
        "grabbed": int(time.time()),
    }
    meta_path.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    meta["cached"] = False
    return meta


def crate_list() -> list:
    items = []
    for m in CRATE_DIR.glob("*.json"):
        try:
            meta = json.loads(m.read_text(encoding="utf-8"))
            if (CRATE_DIR / meta["file"]).exists():
                items.append(meta)
        except Exception:
            pass
    items.sort(key=lambda x: x.get("grabbed", 0), reverse=True)
    return items


def save_chops(project: str, body: bytes, root: Path = CHOPS_DIR) -> dict:
    project = safe_name(project, "chops")
    dest = root / project
    dest.mkdir(parents=True, exist_ok=True)
    saved = []
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        for zi in z.infolist():
            if zi.is_dir():
                continue
            name = Path(zi.filename).name            # drop any folders -> no zip-slip
            stem, ext = os.path.splitext(name)
            if ext.lower() not in (".wav", ".xpm", ".txt", ".json"):
                continue
            name = safe_name(stem, "chop") + ext.lower()
            (dest / name).write_bytes(z.read(zi))
            saved.append(name)
    return {"folder": str(dest), "files": saved}


# ---------------------------------------------------------------- http
class Handler(BaseHTTPRequestHandler):
    server_version = "SampleGrab/1.0"

    def log_message(self, fmt, *args):
        sys.stdout.write("  %s  %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    # helpers
    def _cors(self):
        origin = self.headers.get("Origin")
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "X-Pin, Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Max-Age", "86400")
            if self.headers.get("Access-Control-Request-Private-Network"):
                self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send(self, code, body: bytes, ctype="application/json", extra=None):
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj).encode("utf-8"))

    def _authed(self, q) -> bool:
        given = self.headers.get("X-Pin") or (q.get("pin", [""])[0])
        return bool(given) and hmac.compare_digest(given.strip(), PIN)

    def _body(self) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_UPLOAD:
            raise ValueError("Upload too big")
        return self.rfile.read(n) if n else b""

    # routes
    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        path = unquote(u.path)

        if path.startswith("/api/"):
            if not self._authed(q):
                return self._json(401, {"error": "Wrong or missing PIN"})
            if path == "/api/ping":
                return self._json(200, {"ok": True, "ffmpeg": bool(shutil.which("ffmpeg"))})
            if path == "/api/crate":
                return self._json(200, {"items": crate_list()})
            if path.startswith("/api/audio/"):
                name = Path(path[len("/api/audio/"):]).name
                f = CRATE_DIR / name
                if not f.is_file() or f.suffix == ".json":
                    return self._json(404, {"error": "Not in crate"})
                ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                return self._send(200, f.read_bytes(), ctype)
            return self._json(404, {"error": "Unknown"})

        # static web app
        rel = path.lstrip("/") or "index.html"
        f = (WEB_DIR / rel).resolve()
        if WEB_DIR not in f.parents or not f.is_file():
            f = WEB_DIR / "index.html"        # share-target and unknown paths land on the app
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        if f.suffix == ".webmanifest":
            ctype = "application/manifest+json"
        self._send(200, f.read_bytes(), ctype)

    do_HEAD = do_GET

    def do_POST(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if not self._authed(q):
            return self._json(401, {"error": "Wrong or missing PIN"})
        try:
            if u.path == "/api/grab":
                data = json.loads(self._body() or b"{}")
                url = (data.get("url") or "").strip()
                m = re.search(r"https?://\S+", url)
                if not m:
                    return self._json(400, {"error": "Paste a link that starts with http"})
                print(f"  grabbing {m.group(0)}")
                return self._json(200, grab(m.group(0)))
            if u.path == "/api/save":
                project = q.get("project", ["chops"])[0]
                return self._json(200, save_chops(project, self._body()))
            if u.path == "/api/library":
                return self._json(200, save_chops(q.get("folder", ["Samples"])[0], self._body(), LIBRARY_DIR))
            if u.path == "/api/program":
                return self._json(200, save_chops(q.get("name", ["Program"])[0], self._body(), PROGRAMS_DIR))
            return self._json(404, {"error": "Unknown"})
        except Exception as e:  # keep messages readable on the phone
            msg = str(e)
            msg = re.sub(r"\x1b\[[0-9;]*m", "", msg).replace("ERROR: ", "")
            print("  !!", msg)
            return self._json(500, {"error": msg[:400]})


def main():
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("=" * 56)
    print("  SampleGrab is running")
    print(f"  On this PC:      http://localhost:{PORT}")
    print(f"  Your PIN:        {PIN}      (change it in {PIN_FILE})")
    print(f"  Crate folder:    {CRATE_DIR}")
    print(f"  Chops folder:    {CHOPS_DIR}")
    print(f"  Sample folders:  {LIBRARY_DIR}")
    print(f"  MPC programs:    {PROGRAMS_DIR}")
    print("  Phone: open your Cloudflare Tunnel address (see README)")
    print("  Stop with Ctrl+C")
    print("=" * 56)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n  bye")


if __name__ == "__main__":
    main()
