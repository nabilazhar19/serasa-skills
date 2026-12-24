#!/usr/bin/env python3
"""
tools.py - perintah Viewport Analisis Lingkungan untuk agen AI apa pun (Claude, Codex, ChatGPT, dll.). Windows & Mac.

  python3 tools.py init     --project DIR [--title "0114 · JRM House"] [--export NAMA_model3d.json] [--lat -6.29 --lon 106.72]
                            [--ignore-tags "Tag A" "Tag B"]
  python3 tools.py prepare  --project DIR          # klasifikasi elemen + bangun model analisis (setelah SerasaEnv.export)
  python3 tools.py open     --project DIR          # nyalakan server (port 8766) & buka browser; pindah proyek bila perlu
  python3 tools.py ensure   --project DIR          # sama tanpa membuka browser
  python3 tools.py status   --project DIR --message "Mengekspor model" [--stage kerja|selesai]
  python3 tools.py elements --project DIR [--need]  # daftar elemen (yang perlu konfirmasi saja dengan --need)
  python3 tools.py rooms    --project DIR          # ruang hasil deteksi viewport (id, nama, lantai, luas, pusat mm)
  python3 tools.py room-name --project DIR --id "L1@136.5,12" --name "Living Room"   (atau --map nama.json {id: nama})
  python3 tools.py override --project DIR --eid "14514586:3" --cls kaca_jendela [--porosity 0.4] [--operable ya|tidak] [--reset]
  python3 tools.py notes    --project DIR          # catatan terbuka dari tombol Catatan di viewport
  python3 tools.py note-done --project DIR --id N [--reply "yang dikerjakan"]
  python3 tools.py results  --project DIR          # ringkasan hasil semua tab (untuk laporan)
  python3 tools.py stop                            # hentikan server
  python3 tools.py check                           # Python, kunci versi resmi, plugin SketchUp, server
  python3 tools.py lock --version X                # (pengembang skill saja) perbarui LOCK.json

DIR = folder proyek (yang berisi file .skp atau folder SKP/), atau langsung folder _serasa_env-nya.
"""
import argparse, json, os, subprocess, sys, time, urllib.request, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
PORT = 8766


def env_dir(p):
    p = os.path.abspath(os.path.expanduser(p))
    return p if os.path.basename(p) == "_serasa_env" else os.path.join(p, "_serasa_env")


def jload(p, default=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return default


def jsave(p, obj):
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def ping():
    try: return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/ping", timeout=1.5))
    except Exception: return None


def post(path, body):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.load(urllib.request.urlopen(req, timeout=120))


def served(d):   # server jalan untuk proyek ini?
    i = ping(); return bool(i and i.get("app") == "serasa-env" and os.path.abspath(i.get("project") or "") == d)


def python_bg():
    exe = sys.executable
    if os.name == "nt":
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(w): return w
    return exe


def start_server(d):
    if served(d): return "sudah jalan"
    i = ping()
    if i:   # server lain (proyek lain / aplikasi lain) di port ini
        if i.get("app") != "serasa-env": raise SystemExit(f"port {PORT} dipakai aplikasi lain ({i.get('app')})")
        try: post("/api/stop", {})
        except Exception: pass
        time.sleep(0.8)
    with open(os.path.join(HERE, "server.log"), "a", encoding="utf-8") as log:
        kw = dict(stdout=log, stderr=log, stdin=subprocess.DEVNULL, cwd=HERE)
        if os.name == "nt": kw["creationflags"] = 0x00000008 | 0x00000200   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        else: kw["start_new_session"] = True
        subprocess.Popen([python_bg(), os.path.join(HERE, "server.py"), "--project", d, "--port", str(PORT)], **kw)
    for _ in range(60):
        time.sleep(0.25)
        if served(d): return "dinyalakan"
    raise SystemExit("server tidak menyala — lihat viewport/server.log")


# ---------------------------------------------------------------- perintah
def cmd_init(a):
    d = env_dir(a.project); os.makedirs(d, exist_ok=True); os.makedirs(os.path.join(d, "epw"), exist_ok=True)
    p = os.path.join(d, "env_project.json"); cfg = jload(p, {}) or {}
    proj = os.path.dirname(d)
    cfg.setdefault("title", a.title or os.path.basename(proj))
    if a.title: cfg["title"] = a.title
    if a.export: cfg["export"] = a.export
    if not cfg.get("export"):
        ex = sorted(f for f in os.listdir(d) if f.endswith("_model3d.json") and not f.startswith("env_"))
        if ex: cfg["export"] = ex[-1]
    for k in ("lat", "lon", "north", "tz"):
        v = getattr(a, k)
        if v is not None: cfg[k] = v
    cfg.setdefault("tz", 7); cfg.setdefault("north", 90); cfg.setdefault("north_ok", False)
    cfg.setdefault("comfort_max", 29.8); cfg.setdefault("constructions", {}); cfg.setdefault("room_names", {})
    if a.ignore_tags is not None: cfg["ignore_tags"] = a.ignore_tags
    jsave(p, cfg); print("env_project.json:", p); print(json.dumps({k: v for k, v in cfg.items() if k != "constructions"}, ensure_ascii=False))


def cmd_prepare(a):
    d = env_dir(a.project)
    if not jload(os.path.join(d, "env_project.json")): raise SystemExit("belum ada env_project.json — jalankan dulu: tools.py init --project ...")
    if not os.path.exists(os.path.join(d, "leaf_meta.json")): raise SystemExit("belum ada ekspor — jalankan SerasaEnv.export di SketchUp")
    for s in ("classify.py", "build_env_model.py"):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", s), d], capture_output=True, text=True)
        if r.returncode: raise SystemExit(f"{s} gagal:\n{r.stdout}\n{r.stderr}")
        if s == "build_env_model.py" and r.stdout.strip(): print(r.stdout.strip().splitlines()[-1])
    el = jload(os.path.join(d, "env_elements.json"), {}) or {}
    E = el.get("elements", []); rel = [e for e in E if e.get("cls") not in ("abaikan",)]
    need = [e for e in E if e.get("conf") in ("sedang", "rendah") and e.get("cls") in NEEDCLS]
    cnt = {}
    for e in rel: cnt[e["cls"]] = cnt.get(e["cls"], 0) + 1
    print(f"elemen bangunan: {len(E)} · level FFL (mm): {el.get('levels')} · perlu konfirmasi: {len(need)}")
    print("per kelas:", ", ".join(f"{k} {v}" for k, v in sorted(cnt.items(), key=lambda x: -x[1])))


NEEDCLS = {"dinding", "kaca_jendela", "kaca_pintu", "kaca_bouven", "kaca_nako", "kaca_kecil", "kaca_skylight", "roster", "grating", "atap_genteng", "atap", "lantai_dak", "pintu"}


def cmd_open(a, browser=True):
    d = env_dir(a.project)
    if not os.path.exists(os.path.join(d, "env_project.json")): raise SystemExit("belum ada env_project.json — jalankan dulu: tools.py init --project ...")
    print("server:", start_server(d))
    if browser: webbrowser.open(f"http://localhost:{PORT}")
    print(f"Viewport Analisis Lingkungan: http://localhost:{PORT}")


def cmd_status(a):
    d = env_dir(a.project); os.makedirs(d, exist_ok=True)
    jsave(os.path.join(d, "env_status.json"), {"stage": a.stage, "message": a.message, "at": time.strftime("%Y-%m-%d %H:%M:%S")})
    print("status:", a.message)


def cmd_elements(a):
    el = jload(os.path.join(env_dir(a.project), "env_elements.json"), {}) or {}
    for e in el.get("elements", []):
        if a.need and not (e.get("conf") in ("sedang", "rendah") and e.get("cls") in NEEDCLS): continue
        print(f"{e['eid']} | {e.get('cls')} | {e.get('conf')} | {e.get('name')} | {e.get('why', '')}")


def cmd_rooms(a):
    r = jload(os.path.join(env_dir(a.project), "results", "rooms.json"))
    if not r: raise SystemExit("daftar ruang belum ada — buka viewport sekali (ruang dideteksi di halaman), lalu ulangi")
    names = (jload(os.path.join(env_dir(a.project), "env_project.json"), {}) or {}).get("room_names", {})
    print(f"({r.get('at')}) {r.get('catatan', '')}")
    for x in r.get("rooms", []):
        print(f"{x['id']} | Lt.{x['lantai']} | {names.get(x['id'], x['name'])} | {x['luas_m2']} m² | pusat {x['pusat_mm']} mm | tinggi {x['tinggi_m']} m")


def cmd_room_name(a):
    d = env_dir(a.project)
    m = jload(a.map, {}) if a.map else {a.id: a.name}
    if not m or not all(m.values()): raise SystemExit("isi --id dan --name, atau --map file.json {id: nama}")
    if served(d): post("/api/settings", {"room_names": m})
    else:
        p = os.path.join(d, "env_project.json"); cfg = jload(p, {}) or {}; cfg.setdefault("room_names", {}).update(m); jsave(p, cfg)
    print(f"{len(m)} nama ruang disimpan")


CLASSES = ["dinding", "kaca_jendela", "kaca_pintu", "kaca_bouven", "kaca_nako", "kaca_kecil", "kaca_skylight", "roster", "grating",
           "atap_genteng", "atap", "lantai_dak", "pintu", "shading", "kolom", "balok_listplank", "kusen_rangka", "tangga", "railing", "lain", "abaikan"]


def cmd_override(a):
    """koreksi elemen (kelas, porositas, bisa dibuka, konstruksi) — sama dengan koreksi di viewport; model dibangun ulang."""
    d = env_dir(a.project); body = {"eid": a.eid}
    if a.cls:
        if a.cls not in CLASSES: raise SystemExit("kelas tidak dikenal; pilihan: " + ", ".join(CLASSES))
        body["cls"] = a.cls
    if a.porosity is not None: body["porosity"] = a.porosity
    if a.operable is not None: body["operable"] = a.operable == "ya"
    if a.construction: body["construction"] = a.construction
    if a.reset: body = {"eid": a.eid, "cls": None, "porosity": None, "operable": None, "construction": None}
    if len(body) == 1: raise SystemExit("isi minimal satu: --cls / --porosity / --operable ya|tidak / --construction / --reset")
    E = {e["eid"] for e in (jload(os.path.join(d, "env_elements.json"), {}) or {}).get("elements", [])}
    if E and a.eid not in E: raise SystemExit(f"elemen {a.eid} tidak ada — lihat: tools.py elements --project ...")
    if served(d): r = post("/api/override", body); print(r.get("msg") or "ok"); return
    p = os.path.join(d, "env_overrides.json"); ov = jload(p, {}) or {}; cur = ov.get(a.eid, {})
    for k, v in body.items():
        if k == "eid": continue
        if v is None: cur.pop(k, None)
        else: cur[k] = v
    if cur: cur["at"] = time.strftime("%Y-%m-%d %H:%M"); ov[a.eid] = cur
    else: ov.pop(a.eid, None)
    jsave(p, ov)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_env_model.py"), d], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f"build_env_model.py gagal:\n{r.stdout}\n{r.stderr}")
    print((r.stdout.strip().splitlines() or ["ok"])[-1])


def cmd_notes(a):
    cm = jload(os.path.join(env_dir(a.project), "env_comments.json"), []) or []
    op = [c for c in cm if c.get("status") == "open"]
    if not op: print("tidak ada catatan terbuka"); return
    for c in op: print(f"#{c['id']} · {c.get('at')} · elemen {c.get('eid') or '-'} · {json.dumps(c.get('ctx') or {}, ensure_ascii=False)}\n   {c['text']}")


def cmd_note_done(a):
    d = env_dir(a.project); body = {"id": a.id, "status": "done", "reply": a.reply or ""}
    if served(d): post("/api/comment", body)
    else:
        p = os.path.join(d, "env_comments.json"); cm = jload(p, []) or []
        for c in cm:
            if c["id"] == a.id: c.update({"status": "done", "reply": a.reply or ""})
        jsave(p, cm)
    print(f"catatan #{a.id} selesai")


def cmd_results(a):
    rd = os.path.join(env_dir(a.project), "results")
    if not os.path.isdir(rd): raise SystemExit("belum ada hasil — jalankan analisis di viewport (tiap tab menyimpan ringkasannya)")
    for f in sorted(os.listdir(rd)):
        if not f.endswith(".json"): continue
        print(f"== {f[:-5]} ==")
        print(json.dumps(jload(os.path.join(rd, f)), ensure_ascii=False)[:4000])


def cmd_stop(a):
    if not ping(): print("server tidak jalan"); return
    try: post("/api/stop", {})
    except Exception: pass
    print("server dihentikan")


def cmd_lock(a):
    from core import lock
    print("LOCK.json diperbarui:", lock.write(a.version))


def cmd_check(a):
    from core import lock
    ok = sys.version_info >= (3, 8)
    print(f"Python {sys.version.split()[0]} ({sys.executable})" + ("" if ok else " — butuh 3.8+"))
    st = lock.check()
    print(f"kunci versi resmi {st['version']}:", "OK" if st["ok"] else "BERUBAH " + ", ".join(st["changed"]) + "  -> jalankan scripts/setup.py untuk mengembalikan")
    ok = ok and st["ok"]
    rb = os.path.join(ROOT, "scripts", "skp_env.rb")
    plugs = (jload(os.path.join(ROOT, "env.json"), {}) or {}).get("plugins", [])
    if not plugs: print("plugin SketchUp: belum tercatat (jalankan scripts/setup.py atau SerasaEnv.install_plugin)")
    for p in plugs:
        same = os.path.exists(p) and lock.sha(p) == lock.sha(rb)
        print("plugin SketchUp:", p, "OK" if same else "BERBEDA dari versi resmi"); ok = ok and same
    i = ping(); print("server:", f"jalan ({i.get('project')})" if i else "tidak jalan")
    sys.exit(0 if ok else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("--project", required=True); p.add_argument("--title"); p.add_argument("--export")
    for k in ("lat", "lon", "north", "tz"): p.add_argument("--" + k, type=float)
    p.add_argument("--ignore-tags", nargs="*")
    for c in ("prepare", "open", "ensure", "rooms", "notes", "results"): sub.add_parser(c).add_argument("--project", required=True)
    p = sub.add_parser("elements"); p.add_argument("--project", required=True); p.add_argument("--need", action="store_true")
    p = sub.add_parser("status"); p.add_argument("--project", required=True); p.add_argument("--message", required=True); p.add_argument("--stage", default="kerja")
    p = sub.add_parser("room-name"); p.add_argument("--project", required=True); p.add_argument("--id"); p.add_argument("--name"); p.add_argument("--map")
    p = sub.add_parser("override"); p.add_argument("--project", required=True); p.add_argument("--eid", required=True); p.add_argument("--cls")
    p.add_argument("--porosity", type=float); p.add_argument("--operable", choices=["ya", "tidak"]); p.add_argument("--construction"); p.add_argument("--reset", action="store_true")
    p = sub.add_parser("note-done"); p.add_argument("--project", required=True); p.add_argument("--id", type=int, required=True); p.add_argument("--reply")
    sub.add_parser("stop"); sub.add_parser("check")
    p = sub.add_parser("lock"); p.add_argument("--version", required=True)
    a = ap.parse_args()
    {"init": cmd_init, "prepare": cmd_prepare, "open": cmd_open, "ensure": lambda x: cmd_open(x, browser=False), "status": cmd_status,
     "elements": cmd_elements, "rooms": cmd_rooms, "room-name": cmd_room_name, "override": cmd_override, "notes": cmd_notes, "note-done": cmd_note_done,
     "results": cmd_results, "stop": cmd_stop, "check": cmd_check, "lock": cmd_lock}[a.cmd](a)


if __name__ == "__main__":
    main()
