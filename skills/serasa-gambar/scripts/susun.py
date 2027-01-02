#!/usr/bin/env python3
"""susun.py: menyusun isi lembar gambar kerja dari data proyek, hasilnya digambar LayOut oleh sgk_lembar.rb.

  susun.py daftar <folder data>
  susun.py bikin  <folder data> -o lembar.json [--lembar AR-0201,ST-0201]

Folder data berisi gambar.json (kop, as, ruang, daftar lembar), elemen.json, dan model.json. Semua letak di kertas dalam mm dari
pojok kiri atas, semua koordinat bangunan dalam cm dunia SketchUp. Garis benda di belakang bidang potong datang dari viewport SKP.
"""
import argparse, json, math, os, re, sys
from shapely.geometry import LineString, Polygon, box

SINI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SINI)
import proyeksi as Y
from lembar import kop_lembar
from proyeksi import satukan

STD = json.load(open(os.path.join(SINI, "..", "sgk", "standar.json"), encoding="utf-8"))
TB = {k: STD["garis"][v] for k, v in {"hatch": "arsir", "tipis": "bantu", "sedang": "sedang", "potong": "potong", "tebal": "tanah"}.items()}
fmt = lambda m: ("%+.3f" % m if abs(m) > .0005 else "±0.000")
R = lambda v: round(float(v), 3)
def bulat(v, g=.5, tol=.22): b = round(v / g) * g; return b if abs(b - v) <= tol else round(v, 1)      # cm
def polys(g): return [] if g is None or g.is_empty else [f for f in (g.geoms if hasattr(g, "geoms") else [g]) if f.geom_type == "Polygon" and f.area > .02]
def lebar(t, h): return sum(STD["lebar"].get(c, .7) for c in t.upper()) * h


def tanpa_lubang(g):
    """poligon berlubang dibelah supaya bisa diisi warna di LayOut"""
    o = []
    for f in polys(g):
        if not len(f.interiors): o.append(f); continue
        x = Polygon(f.interiors[0]).representative_point().x; a, b, c, d = f.bounds
        for q in (box(a - 1, b - 1, x, d + 1), box(x, b - 1, c + 1, d + 1)): o += tanpa_lubang(f.intersection(q))
    return o


class Lembar:
    def __init__(s, L, G, M): s.L, s.G, s.M, s.k, s.I, s.L0, s.cer, s.ox, s.oy = L, G, M, L.get("skala", 50), [], G.get("L0", 0), 1, 0, 0; s.SC = []
    def px(s, X): return R(s.ox + s.cer * X * 10 / s.k)
    def py(s, V): return R(s.oy - V * 10 / s.k)
    def P(s, C): C = list(C); C = C[:-1] if len(C) > 3 and C[0] == C[-1] else C; return [[s.px(a), s.py(b)] for a, b in C]
    def op(s, f, *a, lp=None, **o): s.I.append([f, lp, list(a), o])
    def loops(s, g): return [s.P(r.coords) for f in polys(g) for r in [f.exterior, *f.interiors]]
    def rapi(s, g, t=None): return g.simplify(t or (.1 if s.k > 25 else .01)) if g is not None else g
    def garis(s, a, b, w="tipis", lp="GARIS POTONG", **o): s.op("garis", s.px(a[0]), s.py(a[1]), s.px(b[0]), s.py(b[1]), TB[w], lp=lp, **o)
    def bidang(s, g, jenis, w="sedang", latar=True):
        g = s.rapi(g)
        if polys(g): s.op("bidang", ":" + jenis, [s.P(f.exterior.coords) for f in tanpa_lubang(g)], s.loops(g), TB[w] if w else None, latar)
    def dinding(s, g, jenis, plester):
        """garis luar tebal, inti berhatch, sisa tebalnya plester"""
        g = s.rapi(g)
        if not polys(g): return
        s.op("tutup", [s.P(f.exterior.coords) for f in tanpa_lubang(g)]); inti = g.buffer(-plester, join_style=2)
        if polys(inti): s.op("bidang", ":" + jenis, [], s.loops(inti), TB["hatch"], False)
        for l in s.loops(g): s.op("poli", l, TB["potong"], lp="GARIS POTONG")
    def dim(s, arah, pos, nilai, ext=None, persis=False):
        """rantai ukuran. nilai = koordinat bangunan (cm), pos = letak rantai di kertas"""
        n = sorted({R((s.px if arah == "h" else s.py)(v if persis else bulat(v))) for v in nilai}); n = [v for i, v in enumerate(n) if not i or v - n[i - 1] > .24]
        if len(n) > 1: s.op("dim", ":" + arah, R(pos), n, s.k, **({"ext": ext} if ext else {}))
    def kolom(s, x=262, y=14):
        """keterangan di kanan: daftar bagian [jenis, judul, isi], atau beberapa kolom [{x, y, isi: [bagian, ...]}]"""
        K = s.L.get("kolom", [])
        for d in K if K and isinstance(K[0], dict) else [{"isi": K}] if K else []: s.op("kolom", d.get("x", x), d.get("y", y), d["isi"])
    def judul(s, t=None, x=18, y=276): s.op("judul", x, y, t or s.L["judul"], s.k)
    def bahan(s, e):
        for p, b in STD["bahan"]:
            if re.match(p, str(e.get("t") or "")): return b
        return STD["bahan_kelas"].get(e["c"], "")
    def potong(s, ax, pos, pilih, batas=None):
        """semua elemen yang terpotong, dikumpulkan per bahan. Dinding dikumpulkan per tipe supaya tebal yang beda tetap ada garisnya"""
        O = {}
        for e in s.M.E:
            if not pilih(e): continue
            b = s.bahan(e)
            if not b: continue
            g = s.M.iris(e["i"], ax, pos)
            if g is None or g.is_empty: continue
            if batas is not None: g = g.intersection(batas)
            if polys(g): O.setdefault((b, e.get("t") if b in ("hebel", "bata") else ""), []).append(g)
        hls = s.k <= 25; O = {k: satukan(v, .005 if hls and k[0] in ("logam", "atap") else .05) for k, v in O.items()}; O = {k: g if hls and k[0] in ("logam", "atap") else g.buffer(.06, join_style=2).buffer(-.06, join_style=2) for k, g in O.items()}; bt = O.get(("beton", ""))
        for k in list(O):
            if k[0] in ("hebel", "bata", "plur", "pasir", "tanah"):
                if bt is not None: O[k] = O[k].difference(bt.buffer(.06, join_style=2))
                if k[0] == "hebel":
                    for j in O:
                        if j[0] == "bata": O[k] = O[k].difference(O[j].buffer(.06, join_style=2))
        return O
    def gambar_potong(s, O, denah=False):
        urut = STD["urut"]
        for (b, t), g in sorted(O.items(), key=lambda q: (urut.index(q[0][0]) if q[0][0] in urut else 99, q[0][1] or "")):
            if b == "hebel" or (b == "bata" and denah): s.dinding(g, b, STD["plester"].get(b, 1.25))
            else: w, lt = STD["gaya"].get(b, ["sedang", False]); s.bidang(g, {"kusen": "keramik", "atap": "logam"}.get(b, b), w, lt)
    def hasil(s):
        K = kop_lembar(s.G["kop"], s.L["no"]); return {"no": s.L["no"], "judul": s.L["judul"], "kop": {**K, "judul": s.L["judul"], "skala": s.L.get("teks_skala") or f"1 : {s.k}", "nomor": s.L["no"], "kode": s.L["no"][:2]}, "isi": s.I}


# ------------------------------------------------------------------ bagian bersama
ARAH = {("z", -1): "atas", ("y", 1): "utara", ("y", -1): "selatan", ("x", 1): "timur", ("x", -1): "barat"}
def viewport(s, scene, sumbu, pos, kotak, klip=None, arah=-1, potong=True, mati=(), tanah=None):
    """kotak = [u0, v0, u1, v1] cm dunia yang harus kelihatan. Scene yang tidak ditulis di gambar.json dibuat sendiri oleh SGKLembar.scene"""
    if not scene:
        scene = "GK-" + s.L["no"].replace("-", "") + " " + (s.L.get("judul") or "").title(); c = [(kotak[0] + kotak[2]) * 5, (kotak[1] + kotak[3]) * 5]; tg = {"z": [*c, pos * 10], "x": [pos * 10, *c], "y": [c[0], pos * 10, c[1]]}[sumbu]
        s.SC.append({"nama": scene, "arah": ARAH[(sumbu, arah)], "potong": tg if potong else [0, 0, tanah * 10 - 1] if tanah is not None else None, "normal": None if potong else [0, 0, 1], "tengah": tg, "mati": list(s.G.get("tag_mati", [])) + list(s.L.get("tag_mati", [])) + list(mati)})
    t = {"z": [0, 0, pos * 10], "x": [pos * 10, 0, 0], "y": [0, pos * 10, 0]}[sumbu]; f = lambda q: [min(s.px(q[0]), s.px(q[2])), s.py(q[3]), max(s.px(q[0]), s.px(q[2])), s.py(q[1])]
    a = [s.G.get("skp", ""), scene, s.k, f(kotak), t, [s.px(0), s.py(0)]] + ([f(klip)] if klip else []); s.op("pandang", *a)


def as_denah(s, t, kiri=6, bawah=3, lapis=0):
    """garis as, simbol, rantai as dan total. t = batas gambar di kertas [kiri, atas, kanan, bawah]. lapis = jumlah rantai detail di bawah"""
    X, Yy = s.G["as"]["x"], s.G["as"]["y"]; x0, x1, y0, y1 = X[0][1], X[-1][1], Yy[0][1], Yy[-1][1]; kr = t[0] - kiri; bw = t[3] + bawah + 6.5 * lapis; dua = len(X) > 2, len(Yy) > 2; bx = kr - (16.5 if dua[1] else 10); by = bw + (17.5 if dua[0] else 11)
    for n, x in X: s.op("as_garis", s.px(x), s.py(y1) - 5.5, s.px(x), R(by - 4.5)); s.op("as_simbol", s.px(x), R(by), n)
    for n, y in Yy: s.op("as_garis", s.px(x1) + 4.5, s.py(y), R(bx + 4.5), s.py(y)); s.op("as_simbol", R(bx), s.py(y), n)
    s.dim("h", bw, [x for _, x in X], -3); s.dim("v", kr, [y for _, y in Yy])
    if dua[0]: s.dim("h", bw + 6.5, [x0, x1], -3)
    if dua[1]: s.dim("v", kr - 6.5, [y0, y1])
    return R(bx), R(by)


def letak_denah(s):
    X, Yy = s.G["as"]["x"], s.G["as"]["y"]; d = s.L.get("di") or s.G.get("di_denah") or [87.5, 212.5]; s.ox, s.oy = d[0] - X[0][1] * 10 / s.k, d[1] + Yy[0][1] * 10 / s.k


def muka(D, l, ax):
    """titik masuk dan keluar garis l di bidang D, di sumbu ax"""
    g = D.intersection(l); return sorted(v for f in (g.geoms if hasattr(g, "geoms") else [g]) if not f.is_empty and f.geom_type == "LineString" for v in (f.bounds[ax], f.bounds[ax + 2]))


# ------------------------------------------------------------------ denah
BUKAN_DENAH = ("plumbing", "listrik", "pondasi", "sloof", "urugan", "ring", "latei", "rangka", "atap", "keramik", "lantai", "sanitair", "perabot", "meja", "luar", "lain", "kusen")
def denah(s):
    G, M, E = s.G, s.M, s.M.E; letak_denah(s); X, Yy = G["as"]["x"], G["as"]["y"]; (x0, x1), (y0, y1) = (X[0][1], X[-1][1]), (Yy[0][1], Yy[-1][1]); z = s.L.get("pos", s.L0 + s.L.get("tinggi", 1.1) * 100)
    sil = lambda c: satukan([g for g in (M.bayang(e["i"], 2, -1)[0] for e in E if e["c"] in c) if g is not None], .05)
    atap, luar, dd = sil(("atap",)), sil(("luar",)), sil(("dinding", "kolom")); B = satukan([g.envelope for g in (atap, luar, dd) if not g.is_empty]); b = B.bounds; t = [s.px(b[0]), s.py(b[3]), s.px(b[2]), s.py(b[1])]
    viewport(s, s.L.get("scene"), "z", z, [b[0] - 10, b[1] - 10, b[2] + 10, b[3] + 10]); O = s.potong(2, z, lambda e: e["c"] not in BUKAN_DENAH); D = satukan([g for (j, _), g in O.items() if j in ("hebel", "bata", "beton")], .05).buffer(.6, join_style=2).buffer(-.6, join_style=2)
    pd = sil(("pondasi", "sloof")).buffer(2, join_style=2).difference(satukan([dd, sil(("lantai", "meja", "kusen"))]).buffer(.4, join_style=2)); pd = satukan([q for q in polys(pd) if q.area > 30])   # tepi pondasi di luar dinding tidak digambar di denah
    if polys(pd): s.op("tutup", [s.P(f.exterior.coords) for f in tanpa_lubang(pd)])
    s.gambar_potong(O, True)
    # pintu digambar terbuka
    kus = [e for e in E if e["c"] == "kusen" and e.get("b")]; kode = []
    for e in kus:
        q = e["b"]; kd = str(e.get("t") or "").upper(); h = q[3] - q[0] > q[4] - q[1]; a, c = (0, 1) if h else (1, 0); u0, u1, v0, v1 = q[a], q[a + 3], q[c], q[c + 3]; vm = (v0 + v1) / 2; W = (lambda u, v: (u, v)) if h else (lambda u, v: (v, u)); d = G.get("daun", {}).get(kd)
        if d:
            f = 4.5; i, j = u0 + f, u1 - f; dl = min(v1 - v0, 8) / 2; bk = -d.get("sisi", -1); s.op("tutup", [s.P([W(i + .4, vm - dl - 2), W(j - .4, vm - dl - 2), W(j - .4, vm + dl + 2), W(i + .4, vm + dl + 2)])])
            for v in (vm - dl, vm + dl): s.garis(W(i, v), W(j, v), c=90)
            ki = d.get("engsel", "kiri") == "kiri"; ue = i + .3 if ki else j - .3; ar = 1 if ki else -1; r = j - i - .6; vb = vm + bk * (dl - 1.6)
            s.op("poli", s.P([W(ue, vb), W(ue + ar * 4, vb), W(ue + ar * 4, vb + bk * r), W(ue, vb + bk * r)]), TB["sedang"], lp="GARIS POTONG", isi=255)
            p = W(ar, 0); o = W(0, bk); w0, w1 = (math.degrees(math.atan2(k[1], k[0])) for k in (p, o)); w1 += 360 if w1 - w0 < -180 else -360 if w1 - w0 > 180 else 0
            cx, cy = W(ue, vb); s.op("busur", s.px(cx), s.py(cy), R(r * 10 / s.k), *sorted((w0, w1)), TB["tipis"], lp="GARIS POTONG")
        tg = (Yy[0][1] + Yy[-1][1]) / 2 if h else (X[0][1] + X[-1][1]) / 2; sb = d["sisi"] if d and "sisi" in d else (1 if vm > tg else -1); sb = G.get("sisi_kode", {}).get(kd + ("" if h else "|y"), sb); kode.append([kd, *W((u0 + u1) / 2, vm + sb * 4.9 * s.k / 10)])
    if not atap.is_empty:
        for f in polys(atap.buffer(2, join_style=2).buffer(-2, join_style=2)): s.op("poli", s.P(f.convex_hull.simplify(2).exterior.coords), TB["sedang"], lp="GARIS POTONG", pola=":putus", ps=1.2)
    # ukuran. D = dinding + kolom yang terpotong
    PT = G.get("potongan", []); ada = {"x": any(q[1] == "x" for q in PT), "y": any(q[1] == "y" for q in PT)}
    def bukaan(l, ax):
        o = muka(D, l, ax); return sorted(o + [v for e in kus for v in (e["b"][ax], e["b"][ax + 3]) if o and l.distance(box(e["b"][0], e["b"][1], e["b"][3], e["b"][4])) < 8 and o[0] < v < o[-1]])
    baris = []
    for _, x in X:                                                  # tebal dinding di tiap as tegak
        c = sorted((w - u, u, w) for y in [b[1] + (b[3] - b[1]) * i / 60 for i in range(1, 60)] for u, w in zip(*[iter(muka(D, LineString([(b[0], y), (b[2], y)]), 0))] * 2) if u - .5 <= x <= w + .5 and w - u < 40)
        if c: baris += list(c[len(c) // 2][1:])
    if len(baris) > 2: s.dim("h", t[3] + 6, baris, -3)
    bx, by = as_denah(s, t, bawah=6, lapis=1 if len(baris) > 2 else 0); kn = t[2] + (21 if ada["y"] else 7); at = t[1] - (13 if ada["x"] else 6)
    sx = bukaan(LineString([(x1, b[1]), (x1, b[3])]), 1); s.dim("v", kn, list(sx), -3); db = D.bounds
    s.dim("v", kn + 6.5, [dd.bounds[1], sx[0], sx[-1]] if sx else [], -3)
    s.dim("h", at, bukaan(LineString([(b[0], y1), (b[2], y1)]), 0)); q = atap.bounds if not atap.is_empty else db; s.dim("h", at - 6.5, [round(q[0]), round(q[2])])
    celah = {}
    dalam = G.get("ukuran_dalam")
    if dalam is None:                                              # otomatis: tiap as yang punya bukaan dan belum kebagian rantai luar
        kena = lambda ax, v: any(min(e["b"][3] - e["b"][0], e["b"][4] - e["b"][1]) == e["b"][ax + 3] - e["b"][ax] and abs((e["b"][ax] + e["b"][ax + 3]) / 2 - v) < 12 for e in kus); dalam = [["x", y, -11.9] for _, y in Yy[:-1] if kena(1, y)] + [["y", x, -11.9] for _, x in X[:-1] if kena(0, x)]
    for sb, letak, jrk, *bts in dalam:         # rantai di dalam denah: sumbu, letak garis bukaan, jarak mm kertas, [dari, sampai, titik tambahan]
        l = LineString([(b[0], letak), (b[2], letak)]) if sb == "x" else LineString([(letak, b[1]), (letak, b[3])]); v = bukaan(l, 0 if sb == "x" else 1); v = [w for w in v if not bts or bts[0] - 1 <= w <= bts[1] + 1] + (bts[2] if len(bts) > 2 else [])
        if sb == "x": p = s.py(letak) - jrk; s.dim("h", p, v, 2.5 if jrk > 0 else -2.5); celah.setdefault("x", []).append((p, min(v), max(v)))
        else: p = s.px(letak) + jrk; s.dim("v", p, v, 2.5 if jrk < 0 else -2.5); celah.setdefault("y", []).append((p, min(v), max(v)))
    for n, sb, pos, no, *ar in PT:
        ar = ar[0] if ar else 1
        c = next((p for p, a, z_ in celah.get(sb, []) if a < pos < z_), None); q = None      # garis potong putus di rantai ukuran, atau berhenti sebelum rantai kalau rantainya di ujung
        if sb == "x":
            akhir = t[3] - 2
            if c: akhir, q = (c - 5, None) if c + 5 > akhir else (akhir, [R(c - 5), R(c + 2)])
            a = [s.px(pos), R(t[1] - 3), s.px(pos), R(akhir), n, no, ":kanan" if ar > 0 else ":kiri"]
        else:
            akhir = t[0] + 2
            if c: akhir, q = (c + 2, None) if c - 8 < akhir else (akhir, [R(c - 5), R(c + 2)])
            a = [R(t[2] + 8), s.py(pos), R(akhir), s.py(pos), n, no, ":atas" if ar > 0 else ":bawah"]
        a += [q] if q else []
        s.op("garis_potong", *a, lp="NOTASI")
    for n, sisi, no, *g in G.get("tampak", []):
        g = g[0] if g else (X[-2][1] + X[-1][1]) / 2 if sisi in ("bawah", "atas") else (Yy[0][1] + Yy[-1][1]) / 2; p = {"bawah": (s.px(g), by, ":atas"), "atas": (s.px(g), R(at - 13.5), ":bawah"), "kiri": (R(bx - 14.5), s.py(g), ":kanan"), "kanan": (R(kn + 19), s.py(g), ":kiri")}[sisi]; s.op("mata_tampak", p[0], p[1], n, no, p[2], lp="NOTASI")
    ruang(s); tanda(s)
    for kd, x, y in kode: s.op("kode_kusen", s.px(x), s.py(y), kd, lp="NOTASI")
    s.op("utara", *s.L.get("utara", [244, 22]), 6.5, lp="NOTASI"); s.judul(); s.kolom()


def ruang(s, lantai=True):
    for n, x, y, f, *kd in s.G["ruang"]:
        s.op("ffl_denah", s.px(x), s.py(y), n, fmt(f), lp="NOTASI")
        if kd and lantai: s.op("kode", s.px(x), R(s.py(y) + 7.2), kd[0], lp="NOTASI")


def tanda(s):
    """tanda di denah. Dinding: titik yang ditulis = muka dindingnya, segitiganya otomatis di depan muka itu"""
    for j, kd, x, y, *a in s.L.get("tanda", s.G.get("tanda", [])):
        p, q = s.px(x), s.py(y)
        if j == "W": dx, dy = {"kiri": (3, 0), "kanan": (-3, 0), "atas": (0, 3), "bawah": (0, -3)}[a[0]]; s.op("kode", R(p + dx), R(q + dy), kd, ":" + a[0], lp="NOTASI")
        elif j in ("F", "C", "R"): s.op("kode", p, q, kd, ":atas", *([] if j == "F" else [":plafon" if j == "C" else ":atap"]), lp="NOTASI")
        elif j == "B": s.op("kode_kusen", p, q, kd, lp="NOTASI")
        elif j == "BEDA": s.op("beda_tinggi", p, q, kd, True, lp="NOTASI")
        elif j == "FD": s.op("fd", p, q, lp="NOTASI")
        elif j == "MIRING": s.op("miring", p, q, a[0] if a else 0, kd or None, a[1] if len(a) > 1 else 5, lp="NOTASI")


# ------------------------------------------------------------------ potongan dan tampak
def letak_tegak(s, sumbu, arah):
    A = s.G["as"]["y" if sumbu == "x" else "x"]; s.cer = -arah if sumbu == "x" else arah; u0, u1 = A[0][1], A[-1][1]; kiri = u0 if s.cer > 0 else u1; d = s.L.get("di", [73.5, 124]); s.ox, s.oy = d[0] - s.cer * kiri * 10 / s.k, d[1] + s.L0 * 10 / s.k; return A


def peil(s, x, lv):
    """garis peil di kanan; yang berdekatan digeser turun"""
    a = None
    for z, n in sorted(lv, reverse=True):
        y = s.py(s.L0 + z * 100); g = 0 if a is None or y - a >= 7.4 else a + 7.4 - y; a = y + g; s.op("lv_garis", R(x), R(x + 3), y, n, fmt(z), dy=R(g), lp="NOTASI")


def keterangan(s, sisi, x, D, h=1.7): s.op("notasi", ":" + sisi, R(x), [[s.px(u), s.py(s.L0 + z * 100), t.replace("|", "\n")] for u, z, t in D], h=h)
def lebar_teks(D, h=1.7): return max((lebar(b, h) for _, _, t in D for b in t.split("|")), default=0)


MEP = ("plumbing", "listrik", "lain")
def potongan(s):
    G, M, E, L = s.G, s.M, s.M.E, s.L; sb = L["sumbu"]; ax = {"x": 0, "y": 1}[sb]; ar = L.get("arah", 1); A = letak_tegak(s, sb, ar); pos = L["pos"]; ui = 1 if ax == 0 else 0
    q = [e["b"] for e in E if e.get("b") and e["c"] not in MEP + ("luar",)]; a0, a1 = min(b[ui] for b in q), max(b[ui + 3] for b in q); zt = max(b[5] for b in q); zb = min(e["b"][2] for e in E if e.get("b") and e["c"] in ("pondasi", "urugan")); th = G["tanah"] + s.L0; l0, l1 = min(s.px(a0), s.px(a1)), max(s.px(a0), s.px(a1)); kl, kn = L.get("keterangan", {}).get("kiri", []), L.get("keterangan", {}).get("kanan", [])
    viewport(s, L.get("scene"), sb, pos, [a0 - 40, th - 130, a1 + 40, zt + 60], arah=ar); g = 38; s.op("tutup", [s.P([(a0 - 48, th), (a1 + 48, th), (a1 + 48, th - 160), (a0 - 48, th - 160)])]); T = box(a0 - g, th - 25, a1 + g, th); O = s.potong(ax, pos, lambda e: e["c"] not in MEP + ("sanitair", "perabot", "luar")); isi = satukan(list(O.values()), .05); s.bidang(T.difference(isi.buffer(.1)), "tanah", None, False)
    for u0, v0, u1, v1 in L.get("hapus", []): s.op("hapus", s.px(u0), s.py(v0), s.px(u1), s.py(v1), .8)
    s.gambar_potong(O); bw = [e["b"] for e in E if e.get("b") and e["b"][ui + 3] - e["b"][ui] < 1e6 and e["c"] in ("dinding", "kolom", "sloof", "lantai", "meja") and e["b"][ax] <= pos <= e["b"][ax + 3]]; m0, m1 = min(b[ui] for b in bw), max(b[ui + 3] for b in bw)
    for p, r in ((a0 - g, m0), (m1, a1 + g)): s.garis((p, th), (r, th), "tebal")
    # ukuran dan as
    lap = L.get("keterangan", {}).get("bawah", []); y = s.py(zb) + (12 + 4 * len(lap) if lap else 8); pd = sorted({v for (j, _), f in O.items() if j in ("batukali",) for w in polys(f) for v in (w.bounds[0], w.bounds[2])})
    if len(pd) > 1: s.dim("h", y, list(pd), -3); y += 6.5
    s.dim("h", y, [u for _, u in A], -3)
    if len(A) > 2: y += 6.5; s.dim("h", y, [A[0][1], A[-1][1]], -3)
    za = L.get("as_atas") or [2.45] * len(A)
    for (n, u), z in zip(A, za): s.op("as_garis", s.px(u), s.py(s.L0 + z * 100), s.px(u), R(y + 6.5)); s.op("as_simbol", s.px(u), R(y + 11), n)
    ov = sorted({a0, a1, *[u for _, u in A]}); s.dim("h", s.py(zt) - 9, list(ov)); lv = sorted(L.get("level") or G["level"]); xk = l0 - 7; xd = xk - lebar_teks(kl) - 4; s.dim("v", xd, [s.L0 + z * 100 for z, _ in lv], persis=True)
    xr = l1 + 8; xe = xr + lebar_teks(kn) + 5; s.dim("v", xe, [s.L0 + z * 100 for z in L.get("ukuran_kanan", [])], -3, True); peil(s, xe + (2 if L.get("ukuran_kanan") else 0), lv)
    for n, r in (L.get("ruang") or {}).items():
        s.op("teks", n, s.px(r[0]), s.py(s.L0 + r[1] * 100), 2.3, j=":cc", latar=True, lp="NOTASI")
        if len(r) > 2: s.op("lv_potong", s.px(r[0]), s.py(s.L0 + r[2] * 100), "FFL", fmt(r[2]), lp="NOTASI")
    for u, z in L.get("ch", []): s.op("ch", s.px(u), s.py(s.L0 + z * 100), fmt(z), lp="NOTASI")
    if kl: keterangan(s, "kiri", xk, kl)
    if kn: keterangan(s, "kanan", xr, kn)
    tx = s.px(L["keterangan"]["bawah_di"]) if lap else 0
    for i, (u, z, t) in enumerate(lap): s.op("leader", s.px(u), s.py(s.L0 + z * 100), tx, R(s.py(zb) + 6 + 4 * i), t, h=1.75, lp="NOTASI")
    tanda(s) if L.get("tanda") else None; s.judul(); s.kolom(); kunci(s, ar)


def kunci(s, ar):
    """denah kecil penunjuk letak potongan"""
    Q = s.G.get("kunci"); P = next((q for q in s.G.get("potongan", []) if q[3] == s.L["no"]), None)
    if not Q or not P: return
    x0, y0, x1, y1 = min(q[0] for q in Q), min(q[1] for q in Q), max(q[2] for q in Q), max(q[3] for q in Q); k = 40 / (y1 - y0); ox, oy = s.L.get("kunci_di", [308, 280]); f = lambda x, y: (R(ox + (x - x0) * k), R(oy - (y - y0) * k)); n, sb, pos, no = P[:4]
    a = [f(pos, 0)[0], f(0, y1)[1] - 8, f(pos, 0)[0], f(0, y0)[1] + 3, n, no, ":kanan" if ar > 0 else ":kiri"] if sb == "x" else [f(x1, 0)[0] + 8, f(0, pos)[1], f(x0, 0)[0] - 3, f(0, pos)[1], n, no, ":atas" if ar > 0 else ":bawah"]
    s.op("denah_kunci", ox, oy, [[R((q[0] - x0) * k), R((q[1] - y0) * k), R((q[2] - x0) * k), R((q[3] - y0) * k), bool(q[4])] for q in Q], a); s.op("utara", R(ox + (x1 - x0) * k + 20), oy - 15, 5, lp="NOTASI")


def tampak(s):
    """satu atau dua tampak per lembar: daftar L['tampak'] = [{scene, judul, sumbu, arah, pos, di, keterangan}]"""
    G, M, E, L0 = s.G, s.M, s.M.E, dict(s.L); th = G["tanah"] + s.L0
    for T in L0["tampak"]:
        s.L = {**L0, **T}; sb, ar = T["sumbu"], T.get("arah", 1); A = letak_tegak(s, sb, ar); ui = 1 if sb == "x" else 0; q = [e["b"] for e in E if e.get("b") and e["c"] not in MEP + ("luar", "pondasi", "urugan", "sloof")]; a0, a1 = min(b[ui] for b in q), max(b[ui + 3] for b in q); zt = max(b[5] for b in q)
        viewport(s, T.get("scene"), sb, T.get("pos", 0), [a0 - 40, th - 25, a1 + 40, zt + 40], arah=ar, potong=False, tanah=th); l0, l1 = min(s.px(a0), s.px(a1)), max(s.px(a0), s.px(a1)); kl, kn = T.get("keterangan", {}).get("kiri", []), T.get("keterangan", {}).get("kanan", [])
        for u0, v0, u1, v1 in T.get("hapus", []): s.op("hapus", s.px(u0), s.py(v0), s.px(u1), s.py(v1), .8)
        s.garis((a0 - 20, th), (a1 + 20, th), "tebal"); yt = s.py(th)
        for n, u in A: s.op("as_garis", s.px(u), R(yt + 1), s.px(u), R(yt + 12.5)); s.op("as_simbol", s.px(u), R(yt + 17), n)
        s.dim("h", yt + 8, [u for _, u in A], -3); s.dim("h", s.py(zt) - 7, T.get("ukuran_atas", [a0, a1])); lv = [q for q in sorted(G["level"]) if q[0] >= G["tanah"] / 100 - .001]; xk, xr = l0 - 7, l1 + 7; s.dim("v", xk - lebar_teks(kl) - 4, [s.L0 + z * 100 for z, _ in lv], persis=True)
        if kl: keterangan(s, "kiri", xk, kl)
        if kn: keterangan(s, "kanan", xr, kn)
        peil(s, xr + lebar_teks(kn) + 4, lv)
        for n, u, z in T.get("kusen", []): s.op("kode_kusen", s.px(u), s.py(s.L0 + z * 100), n, lp="NOTASI")
        s.judul(T["judul"], 18, R(yt + 26))
    s.L = L0; s.kolom()


# ------------------------------------------------------------------ struktur
def denah_pondasi(s):
    """pondasi, sloof, dan kolom dalam satu denah"""
    G, M, E = s.G, s.M, s.M.E; letak_denah(s); X, Yy = G["as"]["x"], G["as"]["y"]; kd = G.get("kode_tipe", {}); st = lambda e: "setempat" in e["n"].lower(); pon = [e for e in E if e["c"] == "pondasi"]; sl = [e for e in E if e["c"] == "sloof"]
    ak = lambda L_, f: satukan([g for g in (f(e) for e in L_) if g is not None], .05).buffer(.8, join_style=2).buffer(-.8, join_style=2); sil = lambda e: M.bayang(e["i"], 2, -1)[0]
    alas = ak(pon, sil); atas = ak(pon, lambda e: M.iris(e["i"], 2, e["b"][5] - 1)); b = alas.union(ak(sl, sil)).bounds; t = [s.px(b[0]), s.py(b[3]), s.px(b[2]), s.py(b[1])]
    for l in s.loops(alas): s.op("poli", l, TB["tipis"], lp="GARIS POTONG", pola=":putus", ps=.8)
    s.bidang(atas, "batukali", "sedang"); g = ak(sl, sil); s.op("tutup", [s.P(f.exterior.coords) for f in tanpa_lubang(g)])
    for f in tanpa_lubang(g): s.op("poli", s.P(f.exterior.coords), None, lp="GARIS POTONG", isi=200)
    for l in s.loops(g): s.op("poli", l, TB["potong"], lp="GARIS POTONG")
    for e in E:
        if e["c"] == "kolom" and e["b"][2] < s.L0 + 5:
            for f in polys(sil(e)): s.op("poli", s.P(f.exterior.coords), TB["sedang"], lp="GARIS POTONG", isi=60)
    B = [e["b"] for e in pon]; tegak = lambda q: q[4] - q[1] > (q[3] - q[0]) * 1.2; rata = lambda q: q[3] - q[0] > (q[4] - q[1]) * 1.2; tp = lambda q: not tegak(q) and not rata(q)
    ux = sorted({R(v) for q in B if tegak(q) or tp(q) for v in (q[0], q[3])}); kn = sorted({R(v) for q in B if (rata(q) or tp(q)) and q[3] > X[-1][1] - 30 for v in (q[1], q[4])}); kr = sorted({R(v) for q in B if (rata(q) or tp(q)) and q[0] < X[0][1] + 5 for v in (q[1], q[4])}); rp = lambda v: [x for i, x in enumerate(v) if not i or x - v[i - 1] > 3]
    s.dim("h", t[3] + 22, list(rp(ux)), -3); s.dim("v", t[2] + 28, list(rp(kn)), -3); s.dim("v", t[0] - 11, list(rp(kr)), 3); as_denah(s, t, kiri=26, bawah=22, lapis=1)
    # kode: di samping elemen, ke arah dalam bangunan, menghindar kalau tempatnya sudah dipakai
    pakai = []; cx, cy = (X[0][1] + X[-1][1]) / 2, (Yy[0][1] + Yy[-1][1]) / 2; pen = satukan([g, alas])
    def taruh(kode, calon):
        w, h = lebar(kode, 1.8) / 2 + .8, 1.7
        for x, y in calon:
            q = box(x - w, y - h, x + w, y + h)
            if not any(q.intersects(p) for p in pakai): break
        pakai.append(q); s.op("teks", kode, R(x), R(y), 1.8, j=":cc", b=True, latar=True, lp="NOTASI")
    kx = [box(s.px(e["b"][0]), s.py(e["b"][4]), s.px(e["b"][3]), s.py(e["b"][1])) for e in pon + sl]; pakai += kx
    for e in sl:
        k = kd.get(e.get("t")); q = e["b"]; mx, my = (q[0] + q[3]) / 2, (q[1] + q[4]) / 2; p, v = s.px(mx), s.py(my)
        if not k: continue
        if rata(q): a = 1 if my < cy else -1; taruh(k, [(p + d, v - a * n) for n in (7.2, -7.2) for d in (0, 8, -8, 16, -16)])
        else: a = 1 if mx < cx else -1; taruh(k, [(p + a * n, v + d) for n in (8, -8) for d in (0, 8, -8, 16, -16)])
    for e in pon:
        k = kd.get(e.get("t"))
        if st(e) and k:
            for f in polys(sil(e)): q = f.bounds; mx, my = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; a, c = (1 if mx < cx else -1), (1 if my < cy else -1); taruh(k, [(s.px(mx) + a * n, s.py(my) - c * m) for n, m in ((8.6, 7.6), (8.6, -7.6), (-8.6, 7.6), (8.6, 12), (-8.6, -7.6))])
    for n, x0, y0, x1, y1, no, tx, ty in s.L.get("detail", []): s.op("detail", s.px(x0), s.py(y1), s.px(x1), s.py(y0), n, no, s.px(tx), s.py(ty), lp="NOTASI")
    s.op("utara", *s.L.get("utara", [244, 22]), 6.5, lp="NOTASI"); s.judul(); s.kolom()


def penulangan(s):
    """penampang semua tipe + detail baku. Detail dipilih di L['aset']: [[nama fungsi, x, y, {ukuran}], ...]"""
    s.op("daftar_penampang", 16, s.L.get("y", 12), [t for t in s.G["tulangan"] if not s.L.get("tipe") or t["kode"] in s.L["tipe"]], 10)
    for n, x, y, o in s.L.get("aset", []): s.op(n, x, y, o)
    for D in s.L.get("detail", []): detail_model(s, D)
    s.kolom()


def detail_model(s, D):
    """potongan kecil dari model: sumbu, pos, kotak [u0, v0, u1, v1] cm, skala, di = letak pojok kiri bawah kotak di kertas"""
    k, o, c, I = s.k, (s.ox, s.oy), s.cer, s.I; s.k = D["skala"]; s.cer = D.get("cermin", 1); u0, v0, u1, v1 = D["kotak"]; s.ox = D["di"][0] - s.cer * (u0 if s.cer > 0 else u1) * 10 / s.k; s.oy = D["di"][1] + v0 * 10 / s.k; ax = {"x": 0, "y": 1, "z": 2}[D["sumbu"]]
    s.gambar_potong(s.potong(ax, D["pos"], lambda e: e["c"] not in MEP + ("sanitair", "perabot", "luar"), box(u0, v0, u1, v1)))
    if D.get("ukuran_bawah"): s.dim("h", D["di"][1] + 5, D["ukuran_bawah"], -3)
    if D.get("ukuran_kiri"): s.dim("v", min(s.px(u0), s.px(u1)) - 5, D["ukuran_kiri"])
    for t, u, v in D.get("teks", []): s.op("teks", t, s.px(u), s.py(v), 1.8, j=":cc", b=True, latar=True, lp="NOTASI")
    if D.get("keterangan"): s.op("notasi", ":kanan", R(max(s.px(u0), s.px(u1)) + 8), [[s.px(u), s.py(v), t.replace("|", "\n")] for u, v, t in D["keterangan"]], h=1.75)
    s.op("judul", D["di"][0], R(D["di"][1] + 15), D["judul"], s.k); s.k, (s.ox, s.oy), s.cer = k, o, c


JENIS = {"denah": denah, "potongan": potongan, "tampak": tampak, "denah-pondasi": denah_pondasi, "penulangan": penulangan}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("aksi", choices=["daftar", "bikin"]); a.add_argument("data"); a.add_argument("-o", "--keluar", default="lembar.json"); a.add_argument("--lembar", default=""); o = a.parse_args(); G = json.load(open(os.path.join(o.data, "gambar.json"), encoding="utf-8"))
    kt = next((json.load(open(f, encoding="utf-8")) for f in (os.path.join(o.data, "kartu.json"), os.path.join(o.data, "..", "kartu.json")) if os.path.exists(f)), {})
    for k, v in (("proyek", kt.get("proyek", {}).get("nama")), ("arsitek", kt.get("pj", {}).get("arsitek")), ("struktur", kt.get("pj", {}).get("struktur"))):      # kop yang kosong diisi dari kartu proyek
        if v and not G["kop"].get(k): G["kop"][k] = str(v).upper()
    if o.aksi == "daftar":
        for l in G["lembar"]: print(l["no"], l["judul"], f"1:{l.get('skala', '-')}", l["jenis"])
        return
    M = Y.Model(o.data); SC = []; mau = {x.strip() for x in o.lembar.split(",") if x.strip()}; H = []
    for l in G["lembar"]:
        if mau and l["no"] not in mau: continue
        s = Lembar(l, G, M); s.op("catatan_kop", (l.get("catatan") or []) + G.get("catatan", [])); JENIS[l["jenis"]](s); H.append(s.hasil()); SC += s.SC; print(l["no"], l["judul"], len(s.I), "perintah")
    json.dump({"lembar": H, "scene": SC}, open(o.keluar, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); print(o.keluar, f"{os.path.getsize(o.keluar) // 1024} KB")


if __name__ == "__main__":
    main()
