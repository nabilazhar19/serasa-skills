#!/usr/bin/env python3
"""paket.py: ubah hasil Serasa.sync jadi paket data viewport dan gambar kerja.

  paket.py <folder _serasa> [-o <folder keluar>]

Masuk : model_elements.json (elemen berkode), model3d.json (mesh per elemen, dashboard.per_elemen: true), project.json, katalog.json
Keluar: elemen.json (kelas, tahap kerja, ukuran, letak), model.json (geometri ringkas, cm), tahap.json (urutan kerja)
Paket yang sama dipakai semua mode viewport dan skill serasa-gambar, jadi nggak ada data yang diketik dua kali.
"""
import argparse, base64, json, os, re, sys
import numpy as np

# awalan kode tipe -> kelas. Yang tidak kena awalan dilihat dari kategori katalog, lalu tag SketchUp.
AWAL = [("PD", "pondasi"), ("BP", "pondasi"), ("SL", "sloof"), ("KD", "keramik"), ("K", "kolom"), ("RB", "ring"), ("LT", "latei"), ("BC", "balok"), ("B", "balok"), ("PL", "plat"), ("TG", "tangga"), ("TC", "tiang"),
        ("W", "dinding"), ("PP", "dinding"), ("F", "lantai"), ("UR", "urugan"), ("RA", "rangka"), ("R", "atap"), ("PF", "plafon"), ("MD", "meja"), ("SN", "sanitair"), ("E", "listrik"), ("PB", "plumbing"), ("ST", "luar")]
KATEGORI = {"pondasi": "pondasi", "struktur": "balok", "dinding": "dinding", "lantai": "lantai", "atap": "atap", "rangka": "rangka", "kusen": "kusen", "tanah": "urugan", "perabot": "perabot", "lansekap": "luar", "plafon": "plafon", "sanitair": "sanitair", "listrik": "listrik", "plumbing": "plumbing"}
TAG = [(r"MEP.*PLB|PLUMB|PIPA", "plumbing"), (r"MEP|ELK|LISTRIK", "listrik"), (r"SITE|TAPAK|LUAR|LANSEKAP", "luar"), (r"SANIT", "sanitair"), (r"(^|/)INT(ERIOR)?(/|$)|FURN|PERABOT|_3DW", "perabot"), (r"KUSEN|PINTU|JENDELA", "kusen"), (r"RANGKA|KUDA", "rangka"), (r"ATAP", "atap"), (r"DINDING|WALL", "dinding"), (r"URUG|PASIR|GALIAN", "urugan"), (r"SLOOF", "sloof"), (r"RING", "ring"), (r"TIANG", "tiang"), (r"LANTAI|FLOOR", "lantai"), (r"PLAFON|CEIL", "plafon"), (r"KOLOM", "kolom"), (r"BALOK", "balok"), (r"PONDASI", "pondasi"), (r"STR", "balok")]


def kelas(tipe, tag, kat):
    t = str(tipe or "").upper(); k = (kat.get("tipe") or {}).get(tipe or "", {}) if isinstance(kat.get("tipe"), dict) else {}
    if k.get("kategori") == "kusen" or re.match(r"^(P|J|PJ|JP|G|BV)\d*[A-Z]?$", t): return "kusen"
    for a, c in AWAL:
        if re.match(rf"^{a}(-|\d|$)", t): return c
    if k.get("kategori") in KATEGORI: return KATEGORI[k["kategori"]]
    for rx, c in TAG:
        if re.search(rx, str(tag or ""), re.I): return c
    return "lain"


STR_KELAS = ("pondasi", "sloof", "kolom", "ring", "latei", "tiang", "balok", "rangka", "plat", "pelat", "dak", "tangga", "urugan", "bore")
MEP_KELAS = ("plumbing", "listrik", "mep", "ac", "hydrant")


def ikut_disiplin(c, e):
    """atribut serasa.disiplin menang atas tebakan dari kode tipe, supaya lapisan STR/ARS/MEP di viewport cocok dengan model"""
    d = str(e.get("disiplin") or "").upper()
    if d == "MEP" and c not in MEP_KELAS: return "plumbing" if str(e.get("sys") or "").startswith(("air", "vent", "luapan")) else "listrik"
    if d == "STR" and c == "lain":                       # tipe tak dikenal tapi elemen struktur: tebak dari bentuknya
        b = e.get("bbox") or [0] * 6; return "kolom" if (b[5] - b[2]) > max(b[3] - b[0], b[4] - b[1]) else "balok"
    return c


def urutan(tier, level):
    """daftar tahap kerja: (id, fase, nama, kelas, level). Rumah 1 lantai: dinding dulu, kolom praktis dicor bertahap.
       Dua lantai ke atas: rangka beton per lantai sampai atap, baru dinding dan finishing per lantai."""
    o = [("awal", "Persiapan", (), None), ("struktur", "Galian dan pondasi", ("pondasi",), None), ("struktur", "Sloof", ("sloof",), None), ("mep", "Pipa bawah lantai", ("plumbing-bawah",), None)]
    if str(tier or "").upper() == "S" or len(level) < 2:
        o += [("struktur", "Dinding, kolom, latei", ("dinding", "kolom", "latei"), None), ("struktur", "Ring balok", ("ring", "plat", "tangga"), None), ("struktur", "Tiang dan balok baja", ("tiang", "balok"), None)]
        akhir = [None]
    else:
        for lv in level: o += [("struktur", f"Kolom dan tangga {lv}", ("kolom", "tiang", "tangga"), lv), ("struktur", f"Balok dan pelat di atas {lv}", ("balok", "ring", "plat"), lv)]
        akhir = list(level)
    o += [("arsitektur", "Rangka atap", ("rangka",), None), ("arsitektur", "Penutup atap", ("atap",), None)]
    for lv in akhir:
        x = f" {lv}" if lv else ""
        if lv: o.append(("arsitektur", "Dinding dan latei" + x, ("dinding", "latei"), lv))
        o += [("mep", "Pipa dan kabel dalam dinding" + x, ("plumbing", "listrik"), lv), ("arsitektur", "Urugan dan lantai" + x, ("urugan", "lantai", "meja"), lv), ("arsitektur", "Kusen, pintu, jendela" + x, ("kusen",), lv), ("finishing", "Plafon, keramik, cat" + x, ("plafon", "keramik"), lv), ("finishing", "Sanitair dan perabot" + x, ("sanitair", "perabot"), lv)]
    o.append(("finishing", "Halaman dan serah terima", ("luar", "lain"), None))
    return [dict(id=i, f=f, n=n, c=list(c), lv=lv) for i, (f, n, c, lv) in enumerate(o, 1)]


# objek belum berkode: kelas ditebak dari nama material (tag arsitektur per lantai tidak memberi tahu jenisnya)
MAT_KELAS = [(r"grass|rumput|groundcover|river rock|pebble|pechay|plant|daun|blacktop|aspal|batu kolam|sand", "luar"),
             (r"bitumen|shingle|roof|genteng|atap|polycarb|onduline", "atap"),
             (r"glass|kaca|mirror|cermin|steel_smoke|alumin|inkalum|kusen|frame|\bJS\d|\bJ\d+\b|\bP\d+\b", "kusen"),
             (r"chrome|hansgrohe|toto|kloset|closet|wastafel|shower|kran|faucet|stainless", "sanitair"),
             (r"keramik|ceramic|granit|marble|niro|spc|laminat|parquet|parket|flooring|polished concrete|terrazzo|tile|ubin|carpet|karpet", "keramik"),
             (r"plafon|ceiling|gypsum|grc board", "plafon"),
             (r"solid surface|countertop|meja", "meja"),
             (r"travertine|andesit|paving", "luar"), (r"cedar|cladding|wpc|<silver>|<red>|<blue>|<charcoal>|<snow>", "dinding"),
             (r"wood|kayu|plastic|fabric|kain|leather|sofa|bronze|furnit", "perabot"),
             (r"brick|bata|hebel|bata ringan|plester|acian|paint|cat |color|colour|concrete|beton|wall|dinding|stone|batu|<auto>|white|gray|grey|\[0\d\d\d_|material\d+|^_$", "dinding")]


def kelas_mat(mat):
    for pola, k in MAT_KELAS:
        if re.search(pola, str(mat or ""), re.I): return k
    return "lain"


def level_z(z, LV):
    """kode level dari tinggi (cm): level tertinggi yang lantainya di bawah titik itu"""
    lv = None
    for k, zz in LV:
        if z >= zz - 30: lv = k
    return lv


def tahap_el(e, T, L0, LV=None):
    """tahap satu elemen. L0 = peil lantai dasar (cm), LV = [(kode level, ambang z)] buat elemen yang levelnya kosong"""
    c, b, lv = e["c"], e.get("b"), e.get("lv")
    # pipa yang sisi atasnya di bawah lantai dasar dipasang dan diuji sebelum tanahnya ditutup, bukan bareng pipa di dinding
    if c == "plumbing" and "kolam" in str(e.get("sys") or ""): c = "luar"                  # pipa dan alat kolam ikut pekerjaan halaman
    elif c == "plumbing" and b and b[5] < L0 - 4: c = "plumbing-bawah"
    elif c == "pondasi" and b and b[2] > L0 + 100: c = "plumbing"                          # umpak alat di atap dipasang bareng alatnya, bukan bareng pondasi
    p = [t for t in T if c in t["c"]]; ada = {t["lv"] for t in p}
    if lv not in ada and b and LV: lv = level_z(b[2], [x for x in LV if x[0] in ada])      # toren, filter, menara tanpa level: ikut tingginya, bukan jatuh ke lantai dasar
    return next((t["id"] for t in p if t["lv"] == lv), None) or (p[0]["id"] if p else T[-1]["id"])


def bungkus(parts, mats, U=.05):
    """koordinat int16 kelipatan U cm; kalau bangunannya besar, kelipatannya ikut dibesarkan supaya muat"""
    V = np.concatenate([p[2] for p in parts]); lo, hi = V.min(0), V.max(0); O = np.round((lo + hi) / 2); U = max(U, float((hi - lo).max()) / 65000); ch, pos, idx = [], [], []
    for i, m, v in parts:
        q, inv = np.unique(np.round((v - O) / U).astype(np.int64), axis=0, return_inverse=True); f = inv.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        for a in range(0, len(f), 20000):                       # indeks uint16: potong kalau titiknya kebanyakan
            g = f[a:a + 20000]; u, inv2 = np.unique(g.reshape(-1), return_inverse=True)
            if len(g): ch.append([i, m, len(u), len(g) * 3]); pos.append(q[u].astype("<i2").tobytes()); idx.append(inv2.astype("<u2").tobytes())
    pb = b"".join(pos); return dict(o=O.tolist(), u=U, mats=mats, ch=ch, np=len(pb), b=base64.b64encode(pb + b"".join(idx)).decode())


def paket(d, out):
    rd = lambda n, x=None: json.load(open(os.path.join(d, n), encoding="utf-8")) if os.path.exists(os.path.join(d, n)) else x
    me = rd("model_elements.gabung.json") or rd("model_elements.json") or sys.exit("model_elements.json tidak ada: jalankan Serasa.sync dulu"); m3 = rd("model3d.json") or sys.exit("model3d.json tidak ada: jalankan Serasa.sync dengan dashboard.model3d")
    pj = rd("project.json", {}); kat = rd("katalog.json", {}); meta = pj.get("meta", {}); per = [m for m in m3["meshes"] if m.get("k")]
    if not per: sys.exit("model3d.json belum per elemen. Isi \"dashboard\": {\"per_elemen\": true} di serasa.json, lalu sync ulang.")
    bar = {}
    for r in ((rd("bbs.json") or {}).get("rows") or []):
        if isinstance(r, dict) and r.get("kode"): bar.setdefault(r["kode"], []).append([r.get("bentuk"), r.get("d"), r.get("jml"), r.get("potong"), r.get("kg")])
    lv = sorted({e.get("level") for e in me["elements"] if e.get("level")}, key=lambda s: float((re.search(r"[-+]?\d+(?:\.\d+)?", s) or re.match("", "0")).group(0) or 0)); inti = [x for x in lv if any(e.get("level") == x and kelas(e.get("tipe"), e.get("tag"), kat) in ("kolom", "dinding") for e in me["elements"])] or lv
    LVZ = sorted(((x["kode"], float(x.get("z") or 0)) for x in pj.get("level") or [] if isinstance(x, dict) and x.get("kode") in inti), key=lambda t: t[1])
    T = urutan(meta.get("tier"), inti); L0 = next((float(x.get("elev") or 0) for x in pj.get("level") or [] if isinstance(x, dict) and x.get("kode") == "L+000"), 0.0); E, peta = [], {}
    for e in me["elements"]:
        c = ikut_disiplin(kelas(e.get("tipe"), e.get("tag"), kat), e); x = dict(i=len(E), k=e.get("kode"), t=e.get("tipe"), n=e.get("nama"), c=c, v=e.get("vol"), d=e.get("dims"), b=e.get("bbox"), lv=e.get("level"), r=e.get("ruang"))
        for a, b in (("sys", "sys"), ("D", "D")):
            if e.get(a) not in (None, ""): x[b] = e[a]
        if bar.get(e.get("kode")): x["bar"] = bar[e["kode"]]
        if e.get("fase"): x["fase"] = e["fase"]
        x["th"] = tahap_el(x, T, L0, LVZ); peta[e.get("kode")] = x["i"]; E.append(x)
    mats, mi, parts, ekor = [], {}, [], {}
    for m in m3["meshes"]:
        if not m.get("p"): continue
        key = (m.get("mat"), tuple(m.get("c") or ()), m.get("a", 1))
        if key not in mi: mi[key] = len(mats); mats.append(dict(n=m.get("mat"), c=m.get("c"), a=m.get("a", 1)))
        v = np.array(m["p"], float).reshape(-1, 3); i = peta.get(m.get("k"))
        if i is None:                                          # belum berkode: satu elemen per tag, supaya tetap kelihatan
            tg = m.get("tag") or "Untagged"; lvm = level_z(float(v[:, 2].min()), LVZ) if LVZ else None
            ky = (tg, m.get("mat") or "_", lvm)   # satu elemen per tag, material, dan lantai: tahapnya bisa ditebak dari material dan tingginya
            if ky not in ekor:
                c0 = kelas(None, tg, kat)
                if c0 == "lain":                               # kayu, kain, dan sejenisnya di tag arsitektur itu finishing, bukan perabot yang boleh disembunyikan
                    c0 = kelas_mat(ky[1]); c0 = "lain" if c0 == "perabot" and re.search(r"(^|/)ARS", tg, re.I) else c0
                x = dict(i=len(E), k=None, t=None, n=f"{tg.split('/')[-1]} · {ky[1]} (belum berkode)", c=c0, b=None, lv=lvm); x["th"] = tahap_el(x, T, L0, LVZ); ekor[ky] = x["i"]; E.append(x)
            i = ekor[ky]; a = E[i]["b"]; b = [*v.min(0).tolist(), *v.max(0).tolist()]; E[i]["b"] = b if a is None else [*[min(p, q) for p, q in zip(a[:3], b[:3])], *[max(p, q) for p, q in zip(a[3:], b[3:])]]
        parts.append((i, mi[key], v))
    # tahap lantai teratas yang tidak punya objek sama sekali dibuang, nomor tahap dirapatkan lagi
    top = T[-2]["lv"] if len(T) > 1 else None; n = {t["id"]: sum(e["th"] == t["id"] for e in E) for t in T}
    T2 = [t for t in T if not (top and t["lv"] == top and t["f"] != "struktur" and not n[t["id"]])]
    baru = {t["id"]: i for i, t in enumerate(T2, 1)}
    for t in T2: t["id"] = baru[t["id"]]
    for e in E: e["th"] = baru.get(e["th"], e["th"])
    T = T2
    os.makedirs(out, exist_ok=True); tulis = lambda n, o: json.dump(o, open(os.path.join(out, n), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    tulis("elemen.json", E); tulis("model.json", bungkus(parts, mats)); tulis("tahap.json", [dict(t, jumlah=sum(e["th"] == t["id"] for e in E)) for t in T])
    return E, T, [e for e in E if e["c"] == "lain"], ekor


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("data"); a.add_argument("-o", "--keluar"); o = a.parse_args()
    k = o.keluar or os.path.join(o.data, "viewport"); E, T, lain, ekor = paket(o.data, k)
    print(f"{len(E)} elemen, {len(T)} tahap kerja -> {k}"); print("  " + " · ".join(f"{t['id']} {t['n']} ({sum(e['th'] == t['id'] for e in E)})" for t in T))
    if ekor: print("belum berkode, dikelompokkan per tag:", ", ".join(dict.fromkeys(t for t, *_ in ekor)))
    if lain: print("kelas belum dikenal:", ", ".join(sorted({str(e['t'] or e['n']) for e in lain})[:12]))
