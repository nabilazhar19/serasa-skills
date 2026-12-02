#!/usr/bin/env python3
"""Viewport Analisis Serasa (serasa-env) - server lokal, hanya pustaka bawaan Python.

  python3 server.py --project "<folder proyek>/_serasa_env" [--port 8766] [--open]

GET  /api/ping           {"app": "serasa-env", ...}
GET  /api/project        setelan proyek + elemen + koreksi + komentar + katalog konstruksi + daftar EPW + hasil analisis
GET  /api/model3d        geometri biner (core/mesh.py dari env_model3d.json)
GET  /api/epw?file=..    data iklim per jam (JSON ringkas, di-cache)
GET  /api/version        tanda waktu file proyek -> halaman memuat ulang bila berubah
POST /api/settings       ubah env_project.json (lokasi, utara, EPW, konstruksi per kelas, zona)
POST /api/override       koreksi elemen {eid, cls?, porosity?, operable?, construction?} -> bangun ulang model
POST /api/comment        {eid, text} catatan user untuk agen  ·  {id, status, reply} tandai selesai
POST /api/epw_fetch      {url} unduh EPW (onebuilding) ke folder proyek
POST /api/results        {tab, data} simpan ringkasan hasil analisis (dibaca agen untuk laporan)
"""
import argparse, gzip, hashlib, io, json, os, sys, threading, time, urllib.request, webbrowser, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(BASE)
sys.path.insert(0, BASE); sys.path.insert(0, os.path.join(SKILL, "scripts"))
from core import mesh, lock  # noqa: E402

VERSION = "1.0"
STATE = {"project": None, "mesh": None, "mesh_key": None, "epw": {}}
CT = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
      ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png"}
LOCK = threading.Lock()


def P(*a): return os.path.join(STATE["project"], *a)


def jload(p, default=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError): return default


def jsave(p, obj):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def mt(p):
    try: return os.path.getmtime(p)
    except OSError: return 0


WATCH = ["env_project.json", "env_elements.json", "env_model3d.json", "env_overrides.json", "env_comments.json", "env_status.json"]


def version():
    return hashlib.md5("|".join(f"{n}:{mt(P(n))}" for n in WATCH).encode()).hexdigest()[:12]


def epw_files():
    out = []
    for d in (P("epw"), os.path.join(SKILL, "data", "epw")):
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.lower().endswith(".epw"): out.append({"file": f, "dir": "project" if d == P("epw") else "skill"})
    return out


def parse_epw(name):
    if name in STATE["epw"]: return STATE["epw"][name]
    for d in (P("epw"), os.path.join(SKILL, "data", "epw")):
        f = os.path.join(d, name)
        if os.path.isfile(f): break
    else: return None
    lines = open(f, encoding="latin-1").read().splitlines()
    h = lines[0].split(",")
    cols = {"T": 6, "Td": 7, "RH": 8, "P": 9, "IR": 12, "GHI": 13, "DNI": 14, "DHI": 15, "WD": 20, "WS": 21, "CC": 22}
    data = {k: [] for k in cols}
    for ln in lines[8:]:
        p = ln.split(",")
        if len(p) < 22: continue
        for k, i in cols.items(): data[k].append(round(float(p[i]), 2))
    out = {"file": name, "city": h[1], "region": h[2], "country": h[3], "wmo": h[5], "lat": float(h[6]), "lon": float(h[7]), "tz": float(h[8]),
           "elev": float(h[9]), "hours": len(data["T"]), **data}
    STATE["epw"][name] = out
    return out


def project_view():
    cfg = jload(P("env_project.json"), {}) or {}
    el = jload(P("env_elements.json"), {"elements": [], "levels": []})
    return {"app": "serasa-env", "version": VERSION, "folder": STATE["project"], "settings": cfg,
            "elements": el.get("elements", []), "levels": el.get("levels", []),
            "overrides": jload(P("env_overrides.json"), {}) or {}, "comments": jload(P("env_comments.json"), []) or [],
            "constructions": jload(os.path.join(SKILL, "data", "constructions.json"), {}),
            "epw_files": epw_files(), "epw_catalog": jload(os.path.join(SKILL, "data", "epw_catalog_idn.json"), []),
            "lock": lock.check(), "status": jload(P("env_status.json"), {}) or {}, "results": {f[:-5]: jload(P("results", f)) for f in sorted(os.listdir(P("results")))} if os.path.isdir(P("results")) else {},
            "rev": version(), "model_rev": mt(P("env_model3d.json"))}


def model_lite():
    """Geometri per elemen untuk viewport 3D: segitiga dunia (cm, int16, base64), relatif ke tengah tapak; genteng -> permukaan atap ringan."""
    import base64, array, math
    f = P("env_model3d.json"); key = mt(f)
    if STATE.get("lite_key") == key: return STATE["lite"]
    m = jload(f); els = {e["eid"]: e for e in (jload(P("env_elements.json"), {}) or {}).get("elements", [])}
    defs = m["defs"]; xs, ys = [], []
    for o in m["objects"]:
        xs += [o["bbox"][0], o["bbox"][3]]; ys += [o["bbox"][1], o["bbox"][4]]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    out = []
    for o in m["objects"]:
        e = els.get(o["pid"], {}); cls = e.get("cls", "lain"); pts = []
        for di, M, inh in o["leaves"]:
            g = defs[di]; v = g["v"]; t = g["t"]
            for i in t:
                x, y, z = v[3*i], v[3*i+1], v[3*i+2]
                pts.append((M[0]*x+M[3]*y+M[6]*z+M[9], M[1]*x+M[4]*y+M[7]*z+M[10], M[2]*x+M[5]*y+M[8]*z+M[11]))
        if cls == "atap_genteng" and len(pts) > 3000:   # heightfield 25 cm dari puncak genteng
            gsz = 250.0; x0 = min(p[0] for p in pts); y0 = min(p[1] for p in pts); Z = {}
            for x, y, z in pts:
                k = (int((x - x0) // gsz), int((y - y0) // gsz)); Z[k] = max(Z.get(k, -1e9), z)
            pts = []
            for (a, b) in list(Z.keys()):
                c4 = [(a, b), (a+1, b), (a+1, b+1), (a, b+1)]
                if all(k in Z for k in c4):
                    q = [(x0 + i*gsz + gsz/2, y0 + j*gsz + gsz/2, Z[(i, j)] + 20) for i, j in c4]
                    pts += [q[0], q[1], q[2], q[0], q[2], q[3]]
        arr = array.array("h", [max(-32768, min(32767, round(c))) for p in pts for c in ((p[0]-cx)/10, (p[1]-cy)/10, p[2]/10)])
        if sys.byteorder != "little": arr.byteswap()
        out.append({"e": o["pid"], "c": cls, "n": o["name"], "b": base64.b64encode(arr.tobytes()).decode()})
    res = json.dumps({"unit": "cm", "origin": [cx, cy, 0], "els": out}, separators=(",", ":")).encode()
    STATE["lite"] = gzip.compress(res, 5); STATE["lite_key"] = key
    return STATE["lite"]


TILE_SRC = {"osm": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
            "sat": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"}


def tile(src, z, x, y):
    d = os.path.join(os.path.expanduser("~"), ".serasa_env_cache", "tiles", src, str(z), str(x)); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, f"{y}.img")
    if not os.path.isfile(f):
        req = urllib.request.Request(TILE_SRC[src].format(z=z, x=x, y=y), headers={"User-Agent": "serasa-env/0.2 (viewport analisis lokal)"})
        open(f, "wb").write(urllib.request.urlopen(req, timeout=20).read())
    return open(f, "rb").read()


def model_bytes():
    f = P("env_model3d.json"); key = mt(f)
    if STATE["mesh_key"] != key:
        b, _ = mesh.pack(f); STATE["mesh"] = gzip.compress(b, 5); STATE["mesh_key"] = key
    return STATE["mesh"]


def rebuild():
    import build_env_model
    buf = io.StringIO(); old = sys.stdout; sys.stdout = buf
    try: build_env_model.main(STATE["project"])
    finally: sys.stdout = old
    return buf.getvalue().strip()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, body, ctype, gz=False):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store")
        if gz: self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def _json(self, code, obj, gz=True):
        b = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
        if gz and len(b) > 1400 and "gzip" in (self.headers.get("Accept-Encoding") or ""): return self._send(code, gzip.compress(b, 5), CT[".json"], True)
        return self._send(code, b, CT[".json"])

    def do_GET(self):
        path, _, qs = self.path.partition("?")
        q = dict(x.split("=", 1) for x in qs.split("&") if "=" in x)
        try:
            if path == "/api/ping": return self._json(200, {"app": "serasa-env", "version": VERSION, "project": STATE["project"]})
            if path == "/api/version": return self._json(200, {"rev": version(), "model_rev": mt(P("env_model3d.json"))})
            if path == "/api/project": return self._json(200, project_view())
            if path == "/api/model3d":
                if not os.path.isfile(P("env_model3d.json")): return self._json(404, {"error": "env_model3d.json belum ada"})
                return self._send(200, model_bytes(), "application/octet-stream", gz=True)
            if path == "/api/model_lite":
                if not os.path.isfile(P("env_model3d.json")): return self._json(404, {"error": "env_model3d.json belum ada"})
                return self._send(200, model_lite(), CT[".json"], gz=True)
            if path.startswith("/api/tile/"):
                _, _, _, src, z, x, y = path.split("/")
                b = tile(src, int(z), int(x), int(y))
                self.send_response(200); self.send_header("Content-Type", "image/png" if src == "osm" else "image/jpeg"); self.send_header("Cache-Control", "max-age=604800")
                self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
            if path == "/api/epw":
                from urllib.parse import unquote
                d = parse_epw(unquote(q.get("file", "")))
                return self._json(200, d) if d else self._json(404, {"error": "EPW tidak ditemukan"})
            f = os.path.normpath(os.path.join(BASE, "web", "index.html" if path == "/" else path.lstrip("/")))
            if not f.startswith(os.path.join(BASE, "web")) or not os.path.isfile(f): return self._json(404, {"error": "tidak ada"})
            b = open(f, "rb").read(); ct = CT.get(os.path.splitext(f)[1], "application/octet-stream")
            if len(b) > 1400 and ct.startswith(("text", "application/json")): return self._send(200, gzip.compress(b, 5), ct, True)
            return self._send(200, b, ct)
        except Exception as e:
            return self._json(500, {"error": f"{type(e).__name__}: {e}"})

    def do_POST(self):
        origin = self.headers.get("Origin")
        if origin and not origin.startswith(("http://localhost", "http://127.0.0.1")): return self._json(403, {"error": "origin"})
        n = int(self.headers.get("Content-Length") or 0); body = json.loads(self.rfile.read(n) or b"{}")
        path = self.path
        try:
            with LOCK:
                if path == "/api/settings":
                    cfg = jload(P("env_project.json"), {}) or {}
                    for k, v in body.items():
                        if isinstance(v, dict) and isinstance(cfg.get(k), dict): cfg[k].update(v)
                        else: cfg[k] = v
                    jsave(P("env_project.json"), cfg); return self._json(200, {"ok": True, "settings": cfg})
                if path == "/api/override":
                    ov = jload(P("env_overrides.json"), {}) or {}
                    eid = body.pop("eid"); cur = ov.get(eid, {})
                    for k, v in body.items():
                        if v is None: cur.pop(k, None)
                        else: cur[k] = v
                    if cur: cur["at"] = time.strftime("%Y-%m-%d %H:%M"); ov[eid] = cur
                    else: ov.pop(eid, None)
                    jsave(P("env_overrides.json"), ov)
                    msg = rebuild() if "cls" in body else "ok"
                    return self._json(200, {"ok": True, "msg": msg})
                if path == "/api/comment":
                    cm = jload(P("env_comments.json"), []) or []
                    if "id" in body:
                        for c in cm:
                            if c["id"] == body["id"]: c.update({k: v for k, v in body.items() if k in ("status", "reply")})
                    else:
                        cm.append({"id": max([c["id"] for c in cm] + [0]) + 1, "eid": body.get("eid"), "text": body["text"],
                                   "status": "open", "at": time.strftime("%Y-%m-%d %H:%M"), "ctx": body.get("ctx")})
                    jsave(P("env_comments.json"), cm); return self._json(200, {"ok": True, "comments": cm})
                if path == "/api/results":
                    os.makedirs(P("results"), exist_ok=True)
                    jsave(P("results", body["tab"] + ".json"), {"at": time.strftime("%Y-%m-%d %H:%M"), **body["data"]})
                    return self._json(200, {"ok": True})
                if path == "/api/epw_fetch":
                    url = body["url"]
                    if not url.startswith("https://climate.onebuilding.org/"): return self._json(400, {"error": "hanya climate.onebuilding.org"})
                    os.makedirs(P("epw"), exist_ok=True)
                    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url, timeout=60).read()))
                    name = [x for x in z.namelist() if x.lower().endswith(".epw")][0]
                    open(P("epw", os.path.basename(name)), "wb").write(z.read(name))
                    return self._json(200, {"ok": True, "file": os.path.basename(name)})
                if path == "/api/stop":
                    threading.Thread(target=lambda: (time.sleep(0.3), os._exit(0))).start(); return self._json(200, {"ok": True})
            return self._json(404, {"error": "tidak ada"})
        except Exception as e:
            return self._json(500, {"error": f"{type(e).__name__}: {e}"})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--project", required=True); ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--open", action="store_true"); a = ap.parse_args()
    STATE["project"] = os.path.abspath(os.path.expanduser(a.project))
    try:
        info = json.load(urllib.request.urlopen(f"http://127.0.0.1:{a.port}/api/ping", timeout=1.5))
        if info.get("app") == "serasa-env":
            if info.get("project") != STATE["project"]:
                urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{a.port}/api/stop", data=b"{}", method="POST"), timeout=2); time.sleep(0.6)
            else:
                if a.open: webbrowser.open(f"http://localhost:{a.port}")
                print("sudah berjalan"); return
    except Exception:
        pass
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    print(f"Viewport Analisis Serasa: http://localhost:{a.port}  ({STATE['project']})", flush=True)
    if a.open: threading.Timer(0.6, lambda: webbrowser.open(f"http://localhost:{a.port}")).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
