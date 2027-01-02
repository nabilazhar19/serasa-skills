#!/usr/bin/env python3
"""audit_masuk.py: baca folder proyek, hasilkan draf kartu proyek (<= 4 KB).

Pakai:
  python3 audit_masuk.py "<folder proyek>"                  -> cetak draf kartu
  python3 audit_masuk.py "<folder proyek>" -o kartu.json    -> tulis file
  python3 audit_masuk.py --induk "<folder induk>"           -> semua subfolder, satu JSON

Hanya membaca nama file, tanggal, dan 400 byte pertama SKP/DWG (untuk versi).
Isi file tidak dibuka. Folder kredensial, tekstur, dan arsip dilewati.
"""
import argparse, datetime, json, os, re, sys

LEWAT = re.compile(r"(^\.|^_serasa_keys$|^node_modules$|^__pycache__$|^_3dw$|^textures?$|^_?arsip$|^archive$|embedded_files$)", re.I)
RAHASIA = re.compile(r"(token|secret|credential|oauth|sa-keys|\.env$|\.pem$)", re.I)
EXT = {"skp": (".skp",), "cad": (".dwg", ".dxf"), "pdf": (".pdf",), "xls": (".xlsx", ".xls"),
       "gbr": (".jpg", ".jpeg", ".png", ".webp"), "lo": (".layout",)}
DWG = {"AC1009": "R12", "AC1014": "R14", "AC1015": "2000", "AC1018": "2004", "AC1021": "2007", "AC1024": "2010", "AC1027": "2013", "AC1032": "2018"}
# kata kunci di nama file atau folder -> jenis isi
JENIS = [("struktur", r"\bstr\b|strukt|struct|\bS[T]?-?\d{3}|pondasi|kolom|balok|sloof|footplate|rebar|\betabs"),
         ("mep", r"\bmep\b|plumb|\bP\d{3}\b|\bE\d{3}\b|elektr|electr|listrik|\bkabel|\bair (bersih|kotor)"),
         ("ded", r"\bded\b|detail engineering|gambar kerja|shop ?drawing|construction plan"),
         ("denah", r"denah|floor ?plan|layout plan|\bA1\d{2}\b"),
         ("potongan", r"potongan|section|\bA3\d{2}\b"),
         ("tampak", r"tampak|elevation|fasad|facade|\bA2\d{2}\b"),
         ("rab", r"\brab\b|\bboq\b|\bbq\b|\bqto\b|anggaran|spesifikasi pekerjaan"),
         ("mom", r"\bmom\b|minute|notulen|transkrip|transcript"),
         ("survei", r"survey|survei|ukur|existing|kontur"),
         ("render", r"render")]
JENIS = [(k, re.compile(p, re.I)) for k, p in JENIS]
UKUR = r"_serasa_tools|_serasa_env|serasa_env|_serasa$"


def versi_skp(p):
    try:
        b = open(p, "rb").read(400)
    except OSError:
        return None
    m = re.search(rb"\{\x00(?:[0-9.]\x00)+\}\x00", b)
    return 2000 + int(m.group(0).decode("utf-16-le").strip("{}").split(".")[0]) if m else None


def versi_dwg(p):
    try:
        return DWG.get(open(p, "rb").read(6).decode("ascii", "ignore"))
    except OSError:
        return None


def tgl(t):
    return datetime.date.fromtimestamp(t).isoformat() if t else None


def pindai(akar):
    n = {k: 0 for k in EXT}; baru = {}; jenis = {}; vs, vd = {}, {}; modul = {}; akhir = 0
    for d, dd, ff in os.walk(akar):
        for x in dd:
            if re.search(UKUR, x):
                modul.setdefault(x, os.path.join(d, x))
        dd[:] = [x for x in dd if not LEWAT.search(x)]
        rel = os.path.relpath(d, akar)
        for f in ff:
            if f.startswith((".", "~")) or RAHASIA.search(f):
                continue
            e = os.path.splitext(f)[1].lower(); k = next((k for k, x in EXT.items() if e in x), None)
            p = os.path.join(d, f)
            try:
                m = os.path.getmtime(p)
            except OSError:
                continue
            akhir = max(akhir, m)
            if not k:
                continue
            n[k] += 1; nm = f if rel == "." else os.path.join(rel, f)
            if k != "gbr" and m > baru.get(k, (0,))[0]:
                baru[k] = (m, nm)
            if "_serasa" in rel or "/output" in "/" + rel or "analysis" in rel:
                continue            # hasil kerja alat, bukan sumber
            teks = (os.path.splitext(f)[0] + " " + ("" if rel == "." else rel.split(os.sep)[-1])).replace("_", " ")
            for j, rx in JENIS:
                if rx.search(teks) and (k != "gbr" or j == "render") and (j != "render" or k == "gbr"):
                    a = jenis.setdefault(j, [0, 0, ""]); a[0] += 1
                    if m > a[1]:
                        a[1], a[2] = m, nm
            if k == "skp":
                v = versi_skp(p); vs[v] = vs.get(v, 0) + 1
            if k == "cad" and e == ".dwg":
                v = versi_dwg(p); vd[v] = vd.get(v, 0) + 1
    return n, baru, jenis, vs, vd, modul, akhir


def ada_modul(modul):
    h = {}
    for x, p in modul.items():
        try:
            isi = set(os.listdir(p))
        except OSError:
            continue
        if {"viewport.json", "rab_input.json", "serasa.json"} & isi:
            h["rab"] = x
        if {"env_project.json", "env_elements.json"} & isi:
            h["env"] = x
    return h


def kesiapan(n, j, m):
    """status: jalan (modul sudah pernah jalan), siap, sebagian, belum."""
    skp, cad = n["skp"] > 0, n["cad"] > 0; ada = lambda *a: any(x in j for x in a)
    def s(nama, siap, sebagian, kurang):
        if nama in m:
            return {"s": "jalan", "kurang": kurang}
        return {"s": "siap" if siap else "sebagian" if sebagian else "belum", "kurang": kurang}
    r = {}
    r["rab"] = s("rab", skp and (cad or ada("denah", "ded")), skp or cad or ada("ded"),
                 [x for x, t in (("SKP", skp), ("denah CAD atau PDF", cad or ada("denah", "ded"))) if not t])
    r["env"] = s("env", skp, cad, [x for x, t in (("SKP", skp),) if not t])
    r["struktur"] = s("struktur", ada("struktur") and (skp or cad), skp or cad,
                      [x for x, t in (("gambar atau SKP struktur", ada("struktur")),) if not t])
    r["gambar"] = s("gambar", ada("ded"), cad or skp, [x for x, t in (("set DED", ada("ded")),) if not t])
    r["konstruksi"] = s("konstruksi", ada("ded") and (ada("rab") or "rab" in m) and skp, ada("ded") or cad,
                        [x for x, t in (("DED", ada("ded")), ("RAB", ada("rab") or "rab" in m), ("SKP", skp)) if not t])
    return r


def tanya(n, j, vs):
    q = ["Siapa penanggung jawab proyek ini: arsitek, struktur, RAB, MEP, lapangan, prinsipal?",
         "Lokasi persis (kelurahan atau koordinat) dan arah utara?",
         "Target biaya dan level spek?",
         "Sekarang di gerbang mana: G0 brief, G1 konsep, G2 skematik, G3 pengembangan, G4 DED, atau sudah di lapangan?"]
    if n["skp"] > 1:
        q.append(f"Ada {n['skp']} SKP. File mana yang jadi acuan?")
    if n["cad"] > 8:
        q.append(f"Ada {n['cad']} file CAD. Set mana yang terakhir dipakai?")
    if n["skp"] == 0:
        q.append("Belum ada SKP. Modelnya dibuat dari denah CAD atau ada file di tempat lain?")
    return q


def kartu(akar):
    akar = os.path.abspath(os.path.expanduser(akar)); nama = os.path.basename(akar.rstrip(os.sep))
    n, baru, j, vs, vd, modul, akhir = pindai(akar); m = ada_modul(modul)
    g = re.match(r"^0*(\d{2,5})[_ -]+(.*)$", nama)
    return {"v": 1, "kode": g.group(1).zfill(4) if g else None, "nama": (g.group(2) if g else nama).strip().title(),
            "folder": nama, "diubah": tgl(akhir), "jumlah": n,
            "terbaru": {k: {"f": v[1], "t": tgl(v[0])} for k, v in baru.items()},
            "isi": {k: {"n": v[0], "f": v[2], "t": tgl(v[1])} for k, v in sorted(j.items())},
            "versi": {"skp": {str(k): v for k, v in sorted(vs.items(), key=lambda x: str(x[0]))}, "dwg": {str(k): v for k, v in sorted(vd.items(), key=lambda x: str(x[0]))}},
            "modul": m, "siap": kesiapan(n, j, m), "tanya": tanya(n, j, vs)}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder"); a.add_argument("-o", "--keluar"); a.add_argument("--induk", action="store_true"); a.add_argument("--lewati", default="")
    o = a.parse_args()
    if o.induk:
        lw = {x.strip() for x in o.lewati.split(",") if x.strip()}
        h = [kartu(os.path.join(o.folder, d)) for d in sorted(os.listdir(o.folder))
             if os.path.isdir(os.path.join(o.folder, d)) and not LEWAT.search(d) and not d.startswith(("#", "_")) and d not in lw]
    else:
        h = kartu(o.folder)
    t = json.dumps(h, ensure_ascii=False, indent=None if o.induk else 1)
    if o.keluar:
        open(o.keluar, "w", encoding="utf-8").write(t); print(o.keluar, len(t), "byte")
    else:
        print(t)


if __name__ == "__main__":
    sys.exit(main())
