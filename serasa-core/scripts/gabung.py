#!/usr/bin/env python3
"""gabung.py: satukan hasil kerja beberapa orang di proyek yang sama, per kode elemen.

Tiap sync dicatat sebagai rev. SKP tahu rev terakhir yang dia ambil (basis). Kalau sementara itu orang lain sudah sync,
perubahan dua-duanya digabung tiga arah: basis, hasil gua, hasil dia. Elemen yang diubah dua orang dengan isi beda
tidak ditebak: dilaporkan sebagai tabrakan dan sync berhenti.

  gabung.py <basis.json> <punya_gua.json> <punya_dia.json>      cek dari terminal
"""
import json, sys

ISI = ("tipe", "level", "ruang", "disiplin", "fase", "n", "vol", "dims", "up", "side", "dn", "hz", "bbox", "axis")


def _b(v):
    if isinstance(v, float): return round(v, 3)
    if isinstance(v, (list, tuple)): return tuple(_b(x) for x in v)
    return v


def sidik(e):
    """isi elemen yang dianggap berarti. Kunci yang tidak ada dilewati, supaya data lama tetap bisa dibandingkan"""
    return {k: _b(e[k]) for k in ISI if e.get(k) not in (None, "")}


def sama(a, b):
    if a is None or b is None: return a is b
    x, y = sidik(a), sidik(b); k = set(x) & set(y)
    return all(x[i] == y[i] for i in k)


def gabung(basis, gua, dia, lingkup=None):
    """-> (hasil, laporan). lingkup: fungsi(elemen) yang True kalau elemen itu tanggung jawab SKP ini (misal per disiplin)"""
    B, G, D = ({e["kode"]: e for e in x or [] if e.get("kode")} for x in (basis, gua, dia)); H = {}
    L = {"dari_dia": [], "dari_gua": [], "tabrakan": [], "dihapus_dia": [], "dihapus_gua": []}
    for k in list(G) + [k for k in D if k not in G]:
        b, g, d = B.get(k), G.get(k), D.get(k)
        if lingkup and g is None and d is not None and not lingkup(d): H[k] = d; continue
        if g is not None and d is not None:
            if sama(g, d): H[k] = g
            elif b is not None and sama(g, b): H[k] = d; L["dari_dia"].append(k)
            elif b is not None and sama(d, b): H[k] = g; L["dari_gua"].append(k)
            else: H[k] = g; L["tabrakan"].append(k)
        elif g is not None:
            if b is None: H[k] = g; L["dari_gua"].append(k)
            elif sama(g, b): L["dihapus_dia"].append(k)
            else: H[k] = g; L["tabrakan"].append(k)
        else:
            if b is None: H[k] = d; L["dari_dia"].append(k)
            elif sama(d, b): L["dihapus_gua"].append(k)
            else: H[k] = d; L["tabrakan"].append(k)
    return list(H.values()), L


def ringkas(L, nama="orang lain"):
    r = lambda a: ", ".join(a[:8]) + (f", dan {len(a) - 8} lagi" if len(a) > 8 else "")
    o = []
    if L["dari_dia"]: o.append(f"{len(L['dari_dia'])} elemen dari {nama} ikut masuk, belum ada di SKP lu: {r(L['dari_dia'])}")
    if L["dihapus_dia"]: o.append(f"{len(L['dihapus_dia'])} elemen sudah dihapus {nama}, masih ada di SKP lu: {r(L['dihapus_dia'])}")
    if L["tabrakan"]: o.append(f"{len(L['tabrakan'])} elemen diubah dua orang dengan isi beda: {r(L['tabrakan'])}")
    return o


if __name__ == "__main__":
    f = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:4]]; f = [x.get("elements") or x.get("elemen") if isinstance(x, dict) else x for x in f]
    h, l = gabung(*f); print(len(h), "elemen"); print("\n".join(ringkas(l)) or "tidak ada beda"); sys.exit(4 if l["tabrakan"] else 0)
