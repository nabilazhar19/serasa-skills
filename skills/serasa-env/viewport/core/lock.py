"""
core/lock.py - kunci versi resmi serasa-env (tampilan + kode Viewport Analisis Lingkungan, skrip, plugin, data).

LOCK.json di folder skill (atau folder bersama SerasaEnv) berisi sha256 tiap file resmi. Agen TIDAK boleh mengubah file ini;
perbaikan masuk lewat repo skill lalu dipasang ulang (scripts/setup.py). Viewport menampilkan peringatan bila ada yang berbeda,
`tools.py check` gagal, dan setup.py mengembalikan file resmi.
"""
import glob, hashlib, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # .../serasa-env atau .../SerasaEnv
LOCK = os.path.join(ROOT, "LOCK.json")
PATTERNS = ["viewport/web/*.html", "viewport/web/*.js", "viewport/web/*.css", "viewport/web/engine/*.js", "viewport/web/vendor/*.js",
            "viewport/server.py", "viewport/tools.py", "viewport/core/*.py", "scripts/*.py", "scripts/*.rb", "data/*.json"]


def files():
    out = []
    for p in PATTERNS: out += glob.glob(os.path.join(ROOT, *p.split("/")))
    return sorted(os.path.relpath(f, ROOT).replace(os.sep, "/") for f in out)


def sha(path):
    with open(path, "rb") as f: return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()   # CRLF (Windows/git) dianggap sama


def write(version):
    with open(LOCK, "w", encoding="utf-8") as f:
        json.dump({"version": version, "files": {x: sha(os.path.join(ROOT, x)) for x in files()}}, f, indent=1)
    return LOCK


def check():
    try:
        with open(LOCK, encoding="utf-8") as f: lock = json.load(f)
    except (OSError, ValueError): return {"ok": False, "changed": ["LOCK.json hilang"], "version": None}
    changed = []
    for rel, h in lock.get("files", {}).items():
        try: ok = sha(os.path.join(ROOT, *rel.split("/"))) == h
        except OSError: ok = False
        if not ok: changed.append(rel)
    extra = [x for x in files() if x not in lock.get("files", {})]
    return {"ok": not changed and not extra, "changed": changed + [x + " (baru)" for x in extra], "version": lock.get("version")}
