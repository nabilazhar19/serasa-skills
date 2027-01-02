#!/usr/bin/env python3
"""
setup.py - pasang serasa-env (Viewport Analisis Lingkungan) di komputer ini (Windows & Mac). Aman dijalankan berulang.

  python3 scripts/setup.py            # pasang / perbarui semuanya
  python3 scripts/setup.py --check    # hanya cek, tidak mengubah apa pun

Yang dikerjakan:
 1. Salin skill (viewport/, scripts/, data/, LOCK.json) ke folder bersama:
      Mac      ~/Library/Application Support/SerasaEnv
      Windows  %APPDATA%\\SerasaEnv
    -> satu viewport untuk semua proyek, semua versi SketchUp, dan semua agen (Claude, Codex, ChatGPT, dll.).
    File kode yang bukan bagian versi resmi dinonaktifkan (berakhiran .tidak-resmi), tidak dihapus.
 2. Pasang plugin SketchUp (serasa_env.rb) ke folder Plugins SEMUA versi SketchUp yang ada.
 3. Catat path Python di env.json (dipakai plugin untuk menyalakan viewport tanpa Terminal).
Hanya butuh Python 3.8+ (pustaka standar); tidak ada library tambahan.
"""
import argparse, glob, json, os, shutil, sys, time

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "1.0"
SKIP = {"__pycache__", "server.log", ".DS_Store"}
WIN = os.name == "nt"
COPY_DIRS = ("viewport", "scripts", "data")
COPY_FILES = ("LOCK.json", "AGENTS.md", "SKILL.md", "setup.command", "setup.bat", "INSTALL-MANUAL.md")


def home():
    if WIN: return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~\\AppData\\Roaming"), "SerasaEnv")
    if sys.platform == "darwin": return os.path.expanduser("~/Library/Application Support/SerasaEnv")
    return os.path.expanduser("~/.local/share/SerasaEnv")


def sketchup_plugin_dirs():
    """folder Plugins untuk setiap versi SketchUp yang terpasang / pernah dibuka."""
    root = os.path.join(os.environ.get("APPDATA", ""), "SketchUp") if WIN else os.path.expanduser("~/Library/Application Support")
    found = set()
    for d in glob.glob(os.path.join(root, "SketchUp 20*")):
        if os.path.isdir(d): found.add(os.path.join(d, "SketchUp", "Plugins"))
    if WIN:   # terpasang tapi belum pernah dibuka
        for pf in {os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramW6432", r"C:\Program Files")}:
            for d in glob.glob(os.path.join(pf, "SketchUp", "SketchUp 20*")):
                found.add(os.path.join(root, os.path.basename(d), "SketchUp", "Plugins"))
    elif sys.platform == "darwin":
        for d in glob.glob("/Applications/SketchUp 20*"):
            found.add(os.path.join(root, os.path.basename(d), "SketchUp", "Plugins"))
    return sorted(found)


def same(a, b):
    try: return open(a, "rb").read() == open(b, "rb").read()
    except OSError: return False


def copy_tree(src, dst):
    n = 0
    for r, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP]
        rel = os.path.relpath(r, src); out = dst if rel == "." else os.path.join(dst, rel)
        os.makedirs(out, exist_ok=True)
        for f in files:
            if f in SKIP or f.endswith(".pyc"): continue
            s, d = os.path.join(r, f), os.path.join(out, f)
            if not same(s, d): shutil.copy2(s, d); n += 1
    return n


def install_home(dst, dry):
    if os.path.abspath(SKILL) == os.path.abspath(dst): return "sudah di folder bersama"
    if dry: return f"akan disalin ke {dst}"
    n = 0
    for d in COPY_DIRS: n += copy_tree(os.path.join(SKILL, d), os.path.join(dst, d))
    for f in COPY_FILES:
        s = os.path.join(SKILL, f)
        if os.path.exists(s) and not same(s, os.path.join(dst, f)): shutil.copy2(s, os.path.join(dst, f)); n += 1
    # file kode tambahan yang bukan versi resmi (mis. tambalan agen) dinonaktifkan, tidak dihapus
    for pat in ("viewport/*.py", "viewport/core/*.py", "viewport/web/*.*", "viewport/web/engine/*.js", "scripts/*.py", "scripts/*.rb"):
        for f in glob.glob(os.path.join(dst, *pat.split("/"))):
            rel = os.path.relpath(f, dst)
            if not os.path.exists(os.path.join(SKILL, rel)) and not f.endswith((".json", ".tidak-resmi", ".log")):
                os.replace(f, f + ".tidak-resmi"); n += 1
    return f"{n} file diperbarui di {dst}"


def install_plugins(dry):
    rb = os.path.join(SKILL, "scripts", "skp_env.rb"); out = []
    for d in sketchup_plugin_dirs():
        target = os.path.join(d, "serasa_env.rb")
        if os.path.exists(os.path.join(d, "serasa_core.rb")):  # satu plugin: serasa_core memuat modul ini dari folder bersama
            out.append(f"{d} (lewat serasa_core)"); continue
        if dry: out.append(f"{target} ({'ada' if os.path.exists(target) else 'belum'})"); continue
        try:
            os.makedirs(d, exist_ok=True); shutil.copy2(rb, target); out.append(target)
        except OSError as e:
            out.append(f"GAGAL {target}: {e}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true"); ap.add_argument("--home", help="(uji) folder bersama lain")
    a = ap.parse_args(); dst = a.home or home(); dry = a.check
    print(f"Serasa Env {VERSION} · Python {sys.version.split()[0]} ({sys.executable})")
    if sys.version_info < (3, 8): sys.exit("Butuh Python 3.8 atau lebih baru.")
    print("folder bersama:", install_home(dst, dry))
    plugs = install_plugins(dry)
    print("plugin SketchUp:" if plugs else "plugin SketchUp: tidak ada SketchUp terdeteksi (buka SketchUp sekali, lalu jalankan lagi)")
    for p in plugs: print("  -", p)
    ok = not any(p.startswith("GAGAL") for p in plugs)
    if not dry:
        os.makedirs(dst, exist_ok=True)
        env = {"version": VERSION, "python": sys.executable, "home": dst, "skill": SKILL,
               "plugins": [p for p in plugs if not p.startswith("GAGAL")], "installed": time.strftime("%Y-%m-%d %H:%M:%S")}
        with open(os.path.join(dst, "env.json"), "w", encoding="utf-8") as f: json.dump(env, f, indent=1)
        print("env.json:", os.path.join(dst, "env.json"))
        print(f"\nViewport: python3 \"{os.path.join(dst, 'viewport', 'tools.py')}\" open --project <folder proyek>")
        if plugs: print("Plugin aktif setelah SketchUp dibuka ulang (atau langsung bila dimuat dengan load). Menu: Extensions › Serasa Env.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
