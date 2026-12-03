"""M-Film Darkroom for the PC: develops the rolls on an M-Film card with the camera's own
darkroom code (engine/mfilm-engine.exe, built from M-Film's fos_dev.c), at the camera's
sizes or the sensor's full resolution, X-Pan included.

    python server.py [--port 8765] [--out "<folder>"] [--no-browser]

Serves a page on http://127.0.0.1:<port>/ (this computer only).
"""

import argparse
import hashlib
import io
import json
import os
import string
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from PIL import Image

import contact
import rolls as cardlib
import rawfiles
from i18n import CONTACT_FILES, pick, system_lang, t

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ENGINE_DIR = os.path.join(ROOT, "engine")
ENGINE = os.path.join(ENGINE_DIR, "mfilm-engine.exe")
STATIC = os.path.join(HERE, "static")
CACHE = os.path.join(os.environ.get("LOCALAPPDATA", tempfile.gettempdir()), "MFilmDarkroom", "previews")
SIZES = {"S": 0, "M": 1, "L": 2, "F": 3}
GROUPS = 4                  # colour, slide, black & white, cine; the page names them
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

state = {"out": "", "cards": set()}     # the output folder; card folders scanned (files served from there only)
jobs = {}


# ---------------------------------------------------------------- the engine

def engine_env(extra=None):
    env = dict(os.environ)
    env["FOS_FILMS"] = os.path.join(ENGINE_DIR, "FOSFILMS.BIN")
    # relative to the engine's folder (it runs there): M-Film keeps this path in 128 characters,
    # which a darkroom unzipped deep in a user's folders would pass
    env["FOS_LUT_DIR"] = "DARKROOM"
    for k in ("FOS_SIZE", "FOS_STAMP", "FOS_XPAN", "FOS_MIX", "FOS_JPEG"):
        env.pop(k, None)
    env.update(extra or {})
    return env


def load_films():
    out = subprocess.run([ENGINE, "-L"], capture_output=True, text=True, env=engine_env(), cwd=ENGINE_DIR,
                         creationflags=NO_WINDOW, check=True).stdout
    films = []
    for line in out.splitlines():
        p = line.split("\t")
        if len(p) < 8:
            continue
        g = int(p[7]) if p[7].isdigit() else 0
        films.append({"index": int(p[0]), "key": p[1], "brand": p[2], "name": p[3], "process": p[4],
                      "iso": int(p[5]) if p[5].isdigit() else 0, "short": p[6],
                      "group": g if 0 <= g < GROUPS else GROUPS,
                      "sample": os.path.isfile(os.path.join(STATIC, "films", p[1] + ".jpg"))})
    return films


FILMS = []
FILM_BY_KEY = {}


def develop_frame(frame, film_key, size, stamp, xpan, out_path, lang="en"):
    """One frame through the engine; returns '' or the engine's complaint."""
    tmp = os.path.join(tempfile.gettempdir(), f"mfilm-{uuid.uuid4().hex}.FOP")
    src = frame["path"]
    mfr = ""
    if frame.get("mfr"):
        # a RAW file from outside M-Film: through LibRaw (an M-Film CR2 goes to the engine as it is)
        mfr = tmp[:-4] + ".MFR"
        try:
            rawfiles.to_mfr(src, mfr)
        except Exception as e:
            return t(lang, "raw_unreadable", e=e)
        src = mfr
    env = {"FOS_JPEG": out_path, "FOS_FRAME": str(frame["no"]), "FOS_WHEN": frame["when"] or "",
           "FOS_FSTOP": frame["fstop"] or ""}
    if SIZES[size]:
        env["FOS_SIZE"] = str(SIZES[size])
    if stamp:
        env["FOS_STAMP"] = "1"
    if xpan:
        env["FOS_XPAN"] = "1"
    try:
        r = subprocess.run([ENGINE, "-f", film_key, src, tmp], capture_output=True, text=True,
                           env=engine_env(env), cwd=ENGINE_DIR, creationflags=NO_WINDOW, timeout=600)
        if r.returncode != 0 or not os.path.isfile(out_path):
            msg = (r.stderr or r.stdout or "").strip().splitlines()
            return msg[-1] if msg else t(lang, "engine_code", code=r.returncode)
        return ""
    except subprocess.TimeoutExpired:
        return t(lang, "engine_timeout")
    finally:
        for f in (tmp, mfr):
            try:
                if f:
                    os.remove(f)
            except OSError:
                pass


def card_rolls(card):
    """M-Film's rolls (from their logs) and, with rawpy, every other RAW frame (a Sony's, a Canon
    without M-Film such as the 1000D) by folder, day and camera."""
    out = []
    in_rolls = set()
    if cardlib.find_dcim(card):
        for r in cardlib.scan(card):
            r.update({"id": f"R{r['number']:03d}", "kind": "canon"})
            # a roll from M-Film for Sony names ARW files: those go through LibRaw (MFRAW), and the
            # f-number the camera knew comes from the file when the log hasn't one
            for f in r["frames"]:
                p = f["path"].lower()
                if p.endswith((".jpg", ".jpeg")):
                    f["kind"] = "jpeg"
                elif f["kind"] == "raw" and rawfiles.is_raw(p) and not p.endswith(".cr2"):
                    f["mfr"] = True
                    if not f.get("fstop") or f["fstop"] == "?":
                        try:
                            f["fstop"] = rawfiles.exif(f["path"])[1]
                        except Exception:
                            pass
            r["raws"] = sum(1 for f in r["frames"] if f["kind"] == "raw")
            out.append(r)
            in_rolls.update(os.path.normcase(os.path.abspath(f["path"])) for f in r["frames"])
    if rawfiles.available():
        for r in rawfiles.scan(card, skip=in_rolls):
            n = len(r["frames"])
            r.update({"number": None, "film": "", "exposures": n, "format": "135", "loaded": r["day"],
                      "rewound": False, "shot": n, "raws": n})
            out.append(r)
    return out


def roll_label(r, lang="en"):
    return t(lang, "roll", n=r["number"]) if r["kind"] == "canon" else f"{r['model'] or r['tag']}, {r['day']}"


def roll_prefix(r):
    """the start of its folders' names in the output folder"""
    return f"ROLL_{r['number']:03d} " if r["kind"] == "canon" else f"{r['tag']}_{r['day']}_{r['folder']} "


def roll_folder(roll, film, size, xpan):
    name = f"{roll_prefix(roll)}{film['short'] or film['key']}"
    if xpan:
        name += " XPAN"
    if size != "F":
        name += f" {size}"
    return os.path.join(state["out"], name)


def run_job(job):
    req = job["req"]
    card = req["card"]
    lang = req.get("lang", "en")
    by_id = {r["id"]: r for r in card_rolls(card)}
    tasks = []
    for rid in req["rolls"]:
        roll = by_id.get(rid)
        if not roll:
            job["errors"].append(t(lang, "roll_gone", rid=rid))
            continue
        label = roll_label(roll, lang)
        key = req.get("film") or roll["film"]
        film = FILM_BY_KEY.get(key)
        if not film:
            job["errors"].append(t(lang, "choose_film", label=label) if not key else t(lang, "film_unknown", label=label, key=key))
            continue
        xpan = {"roll": roll["format"] == "xpan", "on": True, "off": False}[req.get("xpan", "roll")]
        folder = roll_folder(roll, film, req["size"], xpan)
        os.makedirs(folder, exist_ok=True)
        frames = [f for f in roll["frames"] if f["kind"] == "raw"]
        for f in roll["frames"]:
            if f["kind"] != "raw":
                job["errors"].append(t(lang, "frame_jpeg" if f["kind"] == "jpeg" else "frame_missing", label=label, no=f["no"]))
        rjob = {"id": rid, "title": label, "number": roll["number"] or 0, "film": film["name"], "folder": folder,
                "xpan": xpan, "prints": [], "total": len(frames)}
        job["rolls"].append(rjob)
        for f in frames:
            out = os.path.join(folder, os.path.splitext(os.path.basename(f["path"]))[0] + ".jpg")
            tasks.append((rjob, f, film["key"], xpan, out))
    job["total"] = len(tasks)
    workers = max(1, min(8, (os.cpu_count() or 2) - 1))
    lock = threading.Lock()

    def one(task):
        rjob, f, key, xpan, out = task
        if job["cancel"]:
            return
        err = develop_frame(f, key, req["size"], req.get("stamp"), xpan, out, lang)
        with lock:
            job["done"] += 1
            if err:
                job["errors"].append(t(lang, "frame_error", label=rjob["title"], no=f["no"], err=err))
            else:
                rjob["prints"].append({"no": f["no"], "path": out})
                job["latest"] = out

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(one, tasks))
    if req.get("contact") and not job["cancel"]:
        job["stage"] = "contact"
        for rjob in job["rolls"]:
            prints = sorted((p["no"], p["path"]) for p in rjob["prints"])
            try:
                rjob["sheet"] = contact.make_sheet(prints, os.path.join(rjob["folder"], t(lang, "contact_file")),
                                                   rjob["film"], rjob["title"], rjob["xpan"])
            except Exception as e:      # a sheet that fails leaves the prints as they are
                job["errors"].append(t(lang, "contact_error", label=rjob["title"], e=e))
    for rjob in job["rolls"]:
        rjob["prints"].sort(key=lambda p: p["no"])
    job["stage"] = "cancelled" if job["cancel"] else "done"
    job["finished"] = time.time()


# ---------------------------------------------------------------- the card

def drives():
    """Drives with a DCIM folder (Windows), the likely cards first."""
    out = []
    if os.name != "nt":
        return out
    for letter in string.ascii_uppercase:
        root = f"{letter}:\\"
        if os.path.isdir(os.path.join(root, "DCIM")):
            out.append({"path": root, "label": f"{letter}:"})
    return out


def preview(path, size=520):
    """The CR2's own preview as a small JPEG (cached), upright."""
    st = os.stat(path)
    key = hashlib.sha1(f"{path}|{st.st_size}|{st.st_mtime}|{size}".encode()).hexdigest()
    cached = os.path.join(CACHE, key + ".jpg")
    if os.path.isfile(cached):
        with open(cached, "rb") as f:
            return f.read()
    if rawfiles.is_raw(path) and not path.lower().endswith(".cr2"):
        data = rawfiles.preview_jpeg(path) if rawfiles.available() else None
        try:
            orient = rawfiles.exif(path)[2]
        except Exception:
            orient = 1
    else:
        data, orient = cardlib.cr2_preview(path)
    if not data or len(data) < 1024:
        return None
    try:
        im = Image.open(io.BytesIO(data))
        im.draft("RGB", (size, size))
        im = im.convert("RGB")
    except Exception:           # no usable preview in the file: the page shows a blank frame
        return None
    im.thumbnail((size, size), Image.LANCZOS)
    im = {3: im.transpose(Image.ROTATE_180), 6: im.transpose(Image.ROTATE_270),
          8: im.transpose(Image.ROTATE_90)}.get(orient, im)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    os.makedirs(CACHE, exist_ok=True)
    with open(cached, "wb") as f:
        f.write(buf.getvalue())
    return buf.getvalue()


def small_print(path, size=900):
    """A developed print, made small for the page (cached beside nothing: kept in memory per call)."""
    im = Image.open(path)
    im.draft("RGB", (size, size))
    im = im.convert("RGB")
    im.thumbnail((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return buf.getvalue()


def under(path, roots):
    p = os.path.normcase(os.path.realpath(path))
    for r in roots:
        r = os.path.normcase(os.path.realpath(r))
        if p == r or p.startswith(r.rstrip("\\/") + os.sep):
            return True
    return False


def roll_public(r, lang="en"):
    """A roll for the page; frame paths are kept (the page asks for previews by path)."""
    developed = []
    if os.path.isdir(state["out"]):
        pre = roll_prefix(r)
        for name in sorted(os.listdir(state["out"])):
            if name.startswith(pre) and os.path.isdir(os.path.join(state["out"], name)):
                folder = os.path.join(state["out"], name)
                files = [x.lower() for x in os.listdir(folder)]
                n = sum(1 for x in files if x.endswith(".jpg") and x not in CONTACT_FILES)
                developed.append({"folder": folder, "name": name, "prints": n,
                                  "sheet": any(x in CONTACT_FILES for x in files)})
    film = FILM_BY_KEY.get(r["film"])
    return {"id": r["id"], "kind": r["kind"], "label": roll_label(r, lang), "day": r.get("day", ""),
            "folder": r.get("folder", ""), "model": r.get("model", ""), "number": r["number"], "film": r["film"], "filmName": film["name"] if film else r["film"],
            "filmBrand": film["brand"] if film else "", "known": bool(film), "exposures": r["exposures"],
            "format": r["format"], "loaded": r["loaded"], "rewound": r["rewound"], "shot": r["shot"],
            "raws": r["raws"], "frames": r["frames"], "developed": developed}


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "MFilmDarkroom"

    def log_message(self, fmt, *args):
        pass

    def send(self, code, body, ctype="application/json; charset=utf-8", cache=False):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def local_only(self):
        """Refuse requests that came from another site (the page's own origin only)."""
        origin = self.headers.get("Origin")
        host = self.headers.get("Host", "")
        if origin and urlparse(origin).netloc != host:
            self.send(403, {"error": t(self.lang, "this_page_only")})
            return False
        return True

    @property
    def lang(self):
        return pick(self.headers.get("X-Lang"))

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path in ("/", "/index.html"):
                return self.static("index.html")
            if u.path.startswith("/static/"):
                return self.static(u.path[len("/static/"):])
            if u.path == "/api/state":
                return self.send(200, {"out": state["out"], "drives": drives(), "films": FILMS,
                                       "cpus": os.cpu_count()})
            if u.path == "/api/scan":
                card = q.get("card", "")
                if not card or not os.path.isdir(card):
                    return self.send(404, {"error": t(self.lang, "dir_missing")})
                rolls = card_rolls(card)
                if not rolls and not cardlib.find_dcim(card):
                    return self.send(404, {"error": t(self.lang, "no_dcim")})
                state["cards"].add(card)
                return self.send(200, {"card": card, "raw": rawfiles.available(), "rolls": [roll_public(r, self.lang) for r in rolls]})
            if u.path == "/api/preview":
                p = q.get("path", "")
                if not under(p, state["cards"]) or not os.path.isfile(p):
                    return self.send(403, {"error": t(self.lang, "forbidden")})
                data = preview(p)
                return self.send(200, data, "image/jpeg", cache=True) if data else self.send(404, {"error": t(self.lang, "no_preview")})
            if u.path == "/api/print":
                p = q.get("path", "")
                if not under(p, [state["out"]]) or not os.path.isfile(p):
                    return self.send(403, {"error": t(self.lang, "forbidden")})
                if q.get("full"):
                    with open(p, "rb") as f:
                        return self.send(200, f.read(), "image/jpeg")
                return self.send(200, small_print(p, int(q.get("size", 900))), "image/jpeg")
            if u.path == "/api/folder":
                folder = q.get("folder", "")
                if not under(folder, [state["out"]]) or not os.path.isdir(folder):
                    return self.send(403, {"error": t(self.lang, "forbidden")})
                files = sorted(x for x in os.listdir(folder) if x.lower().endswith(".jpg"))
                return self.send(200, {"folder": folder, "files": [os.path.join(folder, x) for x in files]})
            if u.path.startswith("/api/job/"):
                job = jobs.get(u.path.rsplit("/", 1)[1])
                if not job:
                    return self.send(404, {"error": t(self.lang, "unknown_job")})
                return self.send(200, {k: v for k, v in job.items() if k != "req"})
            self.send(404, {"error": t(self.lang, "not_found")})
        except Exception as e:
            self.send(500, {"error": str(e)})

    def do_POST(self):
        if not self.local_only():
            return
        u = urlparse(self.path)
        try:
            body = self.json_body()
            if u.path == "/api/develop":
                card = body.get("card", "")
                if card not in state["cards"]:
                    return self.send(400, {"error": t(self.lang, "read_card_first")})
                if body.get("size") not in SIZES or not body.get("rolls"):
                    return self.send(400, {"error": t(self.lang, "choose_size_roll")})
                if body.get("film") and body["film"] not in FILM_BY_KEY:
                    return self.send(400, {"error": t(self.lang, "unknown_film")})
                jid = uuid.uuid4().hex[:10]
                req = {"card": card, "rolls": [str(n) for n in body["rolls"]], "size": body["size"],
                       "film": body.get("film") or None, "stamp": bool(body.get("stamp")),
                       "xpan": body.get("xpan") if body.get("xpan") in ("roll", "on", "off") else "roll",
                       "contact": bool(body.get("contact")), "lang": self.lang}
                jobs[jid] = {"id": jid, "req": req, "stage": "developing", "total": 0, "done": 0, "errors": [],
                             "rolls": [], "latest": "", "cancel": False, "started": time.time(), "finished": 0}
                threading.Thread(target=run_job, args=(jobs[jid],), daemon=True).start()
                return self.send(200, {"id": jid})
            if u.path == "/api/cancel":
                job = jobs.get(body.get("id", ""))
                if job:
                    job["cancel"] = True
                return self.send(200, {"ok": True})
            if u.path == "/api/open":
                folder = body.get("folder", "")
                if not under(folder, [state["out"]]) or not os.path.exists(folder):
                    return self.send(403, {"error": t(self.lang, "forbidden")})
                if os.name == "nt":
                    os.startfile(folder)
                return self.send(200, {"ok": True})
            if u.path == "/api/out":
                out = body.get("out", "").strip()
                out = os.path.abspath(out) if out else ""     # the engine runs in its own folder
                if not out:
                    return self.send(400, {"error": t(self.lang, "give_folder")})
                os.makedirs(out, exist_ok=True)
                state["out"] = out
                return self.send(200, {"out": out})
            self.send(404, {"error": t(self.lang, "not_found")})
        except Exception as e:
            self.send(500, {"error": str(e)})

    def static(self, rel):
        path = os.path.normpath(os.path.join(STATIC, rel))
        if not under(path, [STATIC]) or not os.path.isfile(path):
            return self.send(404, {"error": t(self.lang, "not_found")})
        ctype = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8", ".jpg": "image/jpeg", ".png": "image/png",
                 ".svg": "image/svg+xml"}.get(os.path.splitext(path)[1].lower(), "application/octet-stream")
        with open(path, "rb") as f:
            self.send(200, f.read(), ctype, cache=rel.startswith("films/"))


class Server(ThreadingHTTPServer):
    # Windows lets a second server take a port that is in use when this is on: a darkroom
    # started twice would then answer from the older one
    allow_reuse_address = os.name != "nt"


def main():
    ap = argparse.ArgumentParser(description="M-Film Darkroom")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--out", default=os.path.join(os.path.expanduser("~"), "Pictures", "M-Film Darkroom"))
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(ENGINE):
        sys.exit(t(system_lang(), "engine_missing", path=ENGINE))
    a.out = os.path.abspath(a.out)                  # the engine runs in its own folder
    os.makedirs(a.out, exist_ok=True)
    state["out"] = a.out
    FILMS[:] = load_films()
    FILM_BY_KEY.update({f["key"]: f for f in FILMS})
    url = f"http://127.0.0.1:{a.port}/"
    try:
        srv = Server(("127.0.0.1", a.port), Handler)
    except OSError:
        print(t(system_lang(), "already_running", url=url))
        if not a.no_browser:
            webbrowser.open(url)
        return
    print(t(system_lang(), "running", url=url))
    print(t(system_lang(), "prints_in", out=a.out))
    if not a.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
