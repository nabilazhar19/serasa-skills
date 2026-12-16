#!/usr/bin/env python3
"""gambar.py: bikin lembar gambar kerja DXF dari data proyek.

  gambar.py daftar <folder data>
  gambar.py bikin  <folder data> -o <folder keluar> [--lembar AR-0201,ST-0201] [--pdf]

Folder data berisi gambar.json (isi kop, as, ruang, daftar lembar), elemen.json, dan model.json.
Gambar dibuat di atas templat/serasa-a3.dxf, jadi layer, kop, dan simbolnya ikut template terbaru.
Kalau lembar yang sama sudah pernah diedit di AutoCAD (disimpan DXF), editannya tidak ditimpa: objek yang lu ubah atau tambah
tetap ada, yang diganti cuma objek buatan skrip yang belum disentuh.
"""
import argparse, hashlib, json, math, os, sys
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from shapely.geometry import LineString, box

SINI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SINI)
import proyeksi as Y
from proyeksi import satukan
import templat as TT

ABU, GELAP = (205, 205, 205), (90, 90, 90)
fmt = lambda m: ("%+.3f" % m if abs(m) > .0005 else "±0.000")


class Lembar:
    def __init__(s, spek, G, M):
        s.S = TT.std(); s.L = spek; s.G = G; s.M = M; s.k = spek["skala"]; s.d = ezdxf.readfile(TT.TPL); s.ms = s.d.modelspace(); s.n = {}; s.o = (0, 0); s.L0 = G.get("L0", 0); s.kunci = "umum"
    # koordinat: model cm -> mm asli, digeser supaya pas di lembar
    def p(s, x, y): return (s.o[0] * s.k + x * 10, s.o[1] * s.k + y * 10)
    def q(s, x, y): return (x * s.k, y * s.k)                 # mm kertas (dari pojok bingkai)
    def cap(s, e, kunci=None):
        k = kunci or s.kunci; s.n[k] = s.n.get(k, 0) + 1; e.set_xdata("SERASA", [(1000, f"{k}#{s.n[k]}"), (1000, sidik(e))]); return e
    def garis(s, pts, layer, tutup=False, lt=None, m=True, lw=None):
        P = [s.p(*p) for p in pts] if m else [s.q(*p) for p in pts]; a = {"layer": layer}
        if lt: a["linetype"] = lt
        if lw: a["lineweight"] = lw
        a["ltscale"] = s.k
        if tutup and len(P) > 2 and P[0] == P[-1]: P = P[:-1]
        return s.cap(s.ms.add_lwpolyline(P, close=tutup, dxfattribs=a))
    def arsir(s, g, layer, jenis, jarak=1.0):
        for f in (g.geoms if hasattr(g, "geoms") else [g]):
            if f.geom_type != "Polygon" or f.area < .05: continue
            h = s.ms.add_hatch(dxfattribs={"layer": layer})
            if jenis == "abu": h.set_solid_fill(rgb=ABU)
            elif jenis == "pekat": h.set_solid_fill(rgb=GELAP)
            else: h.set_pattern_fill("SERASA_" + jenis, definition=pola(jenis, jarak * s.k))
            h.paths.add_polyline_path([s.p(*c) for c in f.exterior.coords[:-1]], is_closed=True, flags=1)
            for r in f.interiors: h.paths.add_polyline_path([s.p(*c) for c in r.coords[:-1]], is_closed=True, flags=16)
            s.cap(h)
    def poli(s, g, layer, jenis="", jarak=1.0):
        if g is None or g.is_empty: return
        if jenis: s.arsir(g, "A - Hatch" if jenis not in ("abu", "pekat") else layer, jenis, jarak)
        for f in (g.geoms if hasattr(g, "geoms") else [g]):
            if f.geom_type != "Polygon": continue
            s.garis(f.exterior.coords, layer, True)
            for r in f.interiors: s.garis(r.coords, layer, True)
    def teks(s, t, x, y, h=None, al=TA.MIDDLE_CENTER, layer="N - Text", m=True, rot=0):
        e = s.ms.add_text(t, height=(h or s.S["teks_mm"]["biasa"]) * s.k, dxfattribs={"style": "SERASA", "layer": layer, "rotation": rot}); e.set_placement(s.p(x, y) if m else s.q(x, y), align=al); return s.cap(e)
    def tanda(s, t, x, y, h, al=TA.MIDDLE_CENTER, rot=0):
        """teks kode yang minggir sendiri kalau tempatnya sudah dipakai"""
        k = s.k / 10; kt = s.__dict__.setdefault("kt", []); w = (len(t) * .62 * h + 1) * k; tg = (h + 1) * k
        for i in (0, 1, -1, 2, -2, 3, -3):
            a, b = (x + i * 7 * k, y) if not rot else (x, y + i * 7 * k)
            if not any(abs(a - p) < w and abs(b - q) < tg * 1.3 for p, q in kt): break
        kt.append((a, b)); return s.teks(t, a, b, h, al, rot=rot)
    def blok(s, n, x, y, isi=None, rot=0, m=True, layer="N - Notasi", sk=1, ke=None):
        b = (ke or s.ms).add_blockref(n, s.p(x, y) if m else s.q(x, y), dxfattribs={"layer": layer, "xscale": s.k * sk, "yscale": s.k * sk, "rotation": rot}); b.add_auto_attribs({k: str(v) for k, v in (isi or {}).items()})
        if rot:
            for a in b.attribs: a.dxf.rotation = 0
        return s.cap(b)
    def ukur(s, a, b, di, arah, ke=0):
        """satu ukuran: arah 'x' mendatar di y=di, 'y' tegak di x=di, cm. ke: +1/-1 arah bangunan, untuk garis bantu pendek"""
        if abs(b - a) < 1.2: return
        g = di + ke * 2.6 * s.k / 10
        if arah == "x": e = s.ms.add_linear_dim(base=s.p(a, di), p1=s.p(a, g), p2=s.p(b, g), angle=0, dimstyle=f"SRS-{s.k}", dxfattribs={"layer": "N - Dimension"})
        else: e = s.ms.add_linear_dim(base=s.p(di, a), p1=s.p(g, a), p2=s.p(g, b), angle=90, dimstyle=f"SRS-{s.k}", dxfattribs={"layer": "N - Dimension"})
        e.render(); s.cap(e.dimension)
    def rantai(s, t, di, arah, ke=0):
        t = sorted(set(round(x, 1) for x in t)); t = [x for i, x in enumerate(t) if not i or x - t[i - 1] > 1.2]
        for a, b in zip(t, t[1:]): s.ukur(a, b, di, arah, ke)
    def hindari(s, a, b, kotak):
        """garis a-b yang putus di belakang teks"""
        g = LineString([a, b]).difference(satukan([box(*q) for q in kotak])) if kotak else LineString([a, b])
        return [list(x.coords) for x in (g.geoms if hasattr(g, "geoms") else [g]) if x.length > 4 * s.k / 10]
    def catatan(s): return (s.L.get("catatan") or []) + s.G.get("catatan", [])
    def simpan(s, f):
        G = s.G; lay = s.d.layouts.get("Layout1"); isi = {**G["kop"], **dict(zip(("JUDUL", "JUDUL2"), [x.strip() for x in bungkus(s.L["judul"], 18)][:2])), "SKALA": s.L.get("teks_skala") or f"1 : {s.k}", "KODE": s.L["no"][:2], "NOMOR": s.L["no"]}; c = []
        for i, t in enumerate(s.catatan(), 1): c += bungkus(f"{i}. {t}", 33)
        isi.update({f"CAT{i+1}": t for i, t in enumerate(c[:18])}); b = lay.add_blockref("SRS_KOP_A3", (0, 0), dxfattribs={"layer": "K - Kop"}); b.add_auto_attribs(isi); s.cap(b, "kop")
        for e in b.attribs:
            e.dxf.layer = "K - Isi"
            if e.dxf.tag == "JUDUL" and "JUDUL2" not in isi: e.set_placement((e.dxf.align_point.x, 40.3), align=TA.MIDDLE_CENTER)
        if not G["kop"].get("KONSULTAN1"): l = lay.add_blockref("SRS_LOGO", (377, 127), dxfattribs={"layer": "K - Isi"}); s.cap(l, "logo")
        x0, y0, x1, y1 = s.S["kertas"]["bingkai"]; kx = s.S["kertas"]["kop_x"]; w, h = kx - x0, y1 - y0
        v = lay.add_viewport(center=(x0 + w / 2, y0 + h / 2), size=(w, h), view_center_point=(w / 2 * s.k, h / 2 * s.k), view_height=h * s.k, dxfattribs={"layer": "Defpoints"}); v.dxf.status = 2
        s.d.set_modelspace_vport(h * s.k * 1.05, (w / 2 * s.k, h / 2 * s.k)); s.d.layouts.set_active_layout("Layout1"); r = gabung(s.d, f) if os.path.exists(f) else None; s.d.saveas(f); return r


def sidik(e):
    t = e.dxftype(); r = lambda p: ",".join("%.1f" % c for c in list(p)[:2])
    if t == "LWPOLYLINE": v = "|".join("%.1f,%.1f" % (p[0], p[1]) for p in e.get_points("xy"))
    elif t in ("TEXT", "ATTRIB"): v = e.dxf.text + r(e.dxf.align_point if e.dxf.hasattr("align_point") else e.dxf.insert)
    elif t == "INSERT": v = e.dxf.name + r(e.dxf.insert) + "|".join(a.dxf.text for a in e.attribs)
    elif t == "HATCH": v = "|".join(r(p) for b in e.paths for p in getattr(b, "vertices", []))
    elif t == "DIMENSION": v = r(e.dxf.defpoint) + r(e.dxf.defpoint2) + r(e.dxf.defpoint3) + (e.dxf.text or "")
    else: v = t
    return hashlib.md5((t + e.dxf.layer + v).encode()).hexdigest()[:12]


def gabung(baru, lama_f):
    """bawa editan manual dari file lama: objek tanpa tanda = tambahan user, tanda beda sidik = diubah user"""
    from ezdxf.addons import Importer
    lama = ezdxf.readfile(lama_f); tambah, ubah, hapus = [], {}, set(); ada = set()
    for e in lama.modelspace():
        if not e.has_xdata("SERASA"): tambah.append(e); continue
        x = [v for c, v in e.get_xdata("SERASA")]; ada.add(x[0])
        if sidik(e) != x[1]: ubah[x[0]] = e
    ms = baru.modelspace(); buang = []
    for e in ms:
        if not e.has_xdata("SERASA"): continue
        k = e.get_xdata("SERASA")[0][1]
        if k in ubah: buang.append(e)
        elif k not in ada and lama.header.custom_vars.get("SERASA_KUNCI", "") and k in lama.header.custom_vars.get("SERASA_KUNCI").split(";"): hapus.add(k); buang.append(e)
    for e in buang: ms.delete_entity(e)
    if tambah or ubah: im = Importer(lama, baru); im.import_entities(tambah + list(ubah.values()), ms); im.finalize()
    return {"ditambah_user": len(tambah), "diubah_user": len(ubah), "dihapus_user": len(hapus)}


def pola(j, d):
    r = math.sqrt(.5)
    if j == "ANSI31": return [[45, (0, 0), (-d * r, d * r), []]]
    if j == "GRAVEL": return [[20, (0, 0), (-d * .6, d * 1.5), [d * 1.6, -d * .7]], [95, (d * .4, 0), (-d * 1.7, d * .1), [d * 1.1, -d * .9]], [150, (0, d * .5), (-d * .8, -d * 1.4), [d * 1.2, -d * .8]]]
    return [[0, (0, 0), (d * .7, d * .9), [0, -d * 1.4]], [0, (d * .5, d * .4), (d * .4, d * 1.1), [0, -d * 1.7]]]


def bungkus(t, n, inden="    "):
    """potong teks jadi beberapa baris, baris lanjutan menjorok"""
    o, b = [], ""
    for w in t.split():
        if b and len(b) + len(w) + 1 > n: o.append(b); b = inden + w
        else: b = b + " " + w if b.strip() else b + w
    return o + [b]


# ------------------------------------------------------------------ isi lembar
def gambar_as(s, tepi=None):
    """garis as, balon, dan dua rantai ukuran (antar as, total). tepi: batas gambar (cm), ukuran ditaruh di luarnya"""
    X, Yy = s.G["as"]["x"], s.G["as"]["y"]; k = s.k / 10; x0, x1, y0, y1 = X[0][1], X[-1][1], Yy[0][1], Yy[-1][1]; t = tepi or (x0, y0, x1, y1); e = 6 * k
    kr, bw = max(20 * k, x0 - t[0] + 5 * k), max(20 * k, y0 - t[1] + 5 * k); bk, bb = kr + 10 * k, bw + 10 * k; s.kunci = "as"
    for n, x in X: s.garis([(x, y0 - bb + 4.6 * k), (x, y1 + e)], "N - Grid"); s.blok("SRS_AS", x, y0 - bb, {"NO": n}, layer="N - Grid")
    for n, y in Yy: s.garis([(x0 - bk + 4.6 * k, y), (x1 + e, y)], "N - Grid"); s.blok("SRS_AS", x0 - bk, y, {"NO": n}, layer="N - Grid")
    s.kunci = "ukuran-as"; s.rantai([x for _, x in X], y0 - bw, "x", 1); s.rantai([y for _, y in Yy], x0 - kr, "y", 1)
    if len(X) > 2: s.ukur(x0, x1, y0 - bw - 4.5 * k, "x", 1)
    if len(Yy) > 2: s.ukur(y0, y1, x0 - kr - 4.5 * k, "y", 1)


def judul(s, x, y, t, sk=None):
    s.kunci = "judul"; s.blok("SRS_JUDUL", x, y, {"JUDUL": t, "SKALA": f"SKALA 1 : {sk or s.k}"}, m=False); s.garis([(x - .8, y), (x + max(16, len(t) * 3.1), y)], "N - Notasi", m=False)


def potong_kelas(s, ax, pos, ids, kecuali=()):
    """gambar semua yang terpotong, dinding yang nyambung disatukan"""
    K = s.S["kelas"]; kel = {}
    for i in ids:
        c = s.M.E[i]["c"]
        if c in kecuali: continue
        g = s.M.iris(i, ax, pos)
        if g is not None and not g.is_empty: kel.setdefault(c, []).append(g)
    G = {c: satukan(a, .05) for c, a in kel.items()}; bt = [G[c] for c in ("kolom", "ring", "latei", "sloof") if c in G]
    if bt and "dinding" in G: G["dinding"] = G["dinding"].difference(satukan(bt).buffer(.05))
    for c in sorted(G, key=lambda c: ["urugan", "lantai", "pondasi", "dinding", "kolom", "ring", "sloof", "latei"].index(c) if c in ("urugan", "lantai", "pondasi", "dinding", "kolom", "ring", "sloof", "latei") else 20):
        l, a, j = K.get(c, ["0", "", 0]); s.kunci = "potong-" + c; s.poli(G[c], l, {"AR-CONC": "titik", "AR-SAND": "titik"}.get(a, a), {"ANSI31": 1.1, "GRAVEL": 1.3, "AR-CONC": .9, "AR-SAND": .6}.get(a, 1))
    return G


def denah(s):
    G, M, E = s.G, s.M, s.M.E; z = s.L0 + s.L.get("tinggi", 1.2) * 100; X, Yy = G["as"]["x"], G["as"]["y"]; k = s.k / 10; s.o = tuple(s.L.get("di", (50, 62))); s.o = (s.o[0] - X[0][1] * 10 / s.k, s.o[1] - Yy[0][1] * 10 / s.k)
    ids = [e["i"] for e in E if e["c"] not in ("plumbing", "listrik", "pondasi", "sloof", "urugan", "ring", "latei", "rangka", "atap", "keramik")]; H = Y.susun(M, ids, 2, -1, z, detail=("sanitair", "perabot")); K = s.S["kelas"]
    XY = [q for L in H.values() for p in L for q in p]
    for i, L in H.items():
        c = E[i]["c"]; s.kunci = f"bawah-{c}-{E[i].get('k') or i}"; ly = "A - Wall Inside" if c == "dinding" else K.get(c, ["0"])[0]
        for p in L: s.garis(p, ly)
    C = potong_kelas(s, 2, z, [e["i"] for e in E if e["c"] not in ("plumbing", "listrik", "sanitair", "perabot", "keramik")])
    at = satukan([g for g in (M.bayang(e["i"], 2, -1)[0] for e in E if e["c"] == "atap") if g is not None]); s.kunci = "tepi-atap"
    XY += list(at.convex_hull.exterior.coords); tp = (min(q[0] for q in XY), min(q[1] for q in XY), max(q[0] for q in XY), max(q[1] for q in XY)); s.garis(at.convex_hull.simplify(2).exterior.coords, "S - Atap", True, lt="SRS_PUTUS"); kotak = []
    s.kunci = "bukaan"
    for e in E:
        if e["c"] != "kusen" or not e.get("b"): continue
        b = e["b"]; kd = (e.get("t") or "").upper(); mx, my = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2; mend = b[3] - b[0] > b[4] - b[1]; d = G.get("daun", {}).get(kd); t = 5.2 * k
        sb = d["sisi"] if d else (1 if (my < 400 if not mend else my > 600) else -1); sb = G.get("sisi_kode", {}).get(kd + ("" if mend else "|y"), sb)
        bx, by = mx + (0 if mend else sb * t), my + (sb * t if mend else 0); s.blok("SRS_BUKAAN", bx, by, {"KODE": kd}); kotak.append((bx - 3.4 * k, by - 3.4 * k, bx + 3.4 * k, by + 3.4 * k))
        if d and mend:
            w = b[3] - b[0] - 8; hx = b[0] + 4 if d["engsel"] == "kiri" else b[3] - 4; a = -sb; y = my; ar = 1 if d["engsel"] == "kiri" else -1; s.garis([(hx, y), (hx + 4 * ar, y), (hx + 4 * ar, y + a * w), (hx, y + a * w)], "A - Kusen", True)
            c0 = s.p(hx, y); r = w * 10; a0, a1 = sorted((0 if ar > 0 else 180, 90 if a > 0 else 270)) if not (ar > 0 and a < 0) else (270, 360); s.cap(s.ms.add_arc(c0, r, a0, a1, dxfattribs={"layer": "A - Kusen", "lineweight": 9}))
    s.kunci = "ruang"
    for n, x, y, f in G["ruang"]: s.blok("SRS_PEIL", x, y, {"NAMA": n, "FFL": "FFL." + fmt(f)}); w = max(9, len(n) * 1.2 + 1) * k; kotak.append((x - w, y - 5.5 * k, x + w, y + 3 * k))
    gambar_as(s, tp); s.kunci = "ukuran-bukaan"; D = satukan([C[c] for c in ("dinding", "kolom") if c in C]).buffer(.6, join_style=2).buffer(-.6, join_style=2); (x0, x1), (y0, y1) = (X[0][1], X[-1][1]), (Yy[0][1], Yy[-1][1])
    def titik(g, ax):
        o = []
        for f in (g.geoms if hasattr(g, "geoms") else [g]):
            if f.is_empty or f.geom_type not in ("LineString",): continue
            o += [f.bounds[ax], f.bounds[ax + 2]]
        return o
    ka, at_ = max(x1 + 10 * k, tp[2] + 5 * k), max(y1 + 9 * k, tp[3] + 5 * k)
    for (ax, c, di, ar) in ((1, x1, ka, "y"), (0, y1, at_, "x")): l = LineString([(c, y0 - 60), (c, y1 + 60)]) if ax else LineString([(x0 - 60, c), (x1 + 60, c)]); s.rantai(titik(D.intersection(l), ax), di, ar, -1)
    yb = [y for n, y in Yy if n == G.get("as_depan", Yy[0][0])][0]; s.rantai(titik(D.intersection(LineString([(x0 - 60, yb), (x1 + 60, yb)])), 0), yb - 13 * k, "x", 1)
    s.kunci = "tanda-potongan"
    for n, ax, pos, no in G.get("potongan", []):
        a, b = ((pos, tp[1] + 2 * k), (pos, at_ + 11 * k)) if ax == "x" else ((tp[0] + 2 * k, pos), (ka + 11 * k, pos))
        for q in s.hindari(a, b, kotak): s.garis(q, "N - Potongan", lt="SRS_AS")
        s.blok("SRS_POTONGAN_KANAN" if ax == "x" else "SRS_POTONGAN_ATAS", *b, {"NO": n, "LEMBAR": no})
    s.kunci = "utara"; s.blok("SRS_UTARA", 222, 262, m=False); notasi(s); judul(s, 12, 14, s.L["judul"])


def notasi(s, x=248, y=270):
    s.kunci = "notasi"
    for jd, isi in s.L.get("notasi", []):
        s.teks(jd, x, y, 2.6, TA.MIDDLE_LEFT, m=False); y -= 7
        for kd, t in isi:
            if kd.startswith("#"):
                g = [(x, y - 2.2), (x + 10, y - 2.2), (x + 10, y + 2.2), (x, y + 2.2)]; h = s.ms.add_hatch(dxfattribs={"layer": "A - Hatch"}); j = kd[1:]
                h.set_solid_fill(rgb=ABU if j == "abu" else GELAP) if j in ("abu", "pekat") else h.set_pattern_fill("SERASA_" + j, definition=pola(j, (1.1 if j == "ANSI31" else 1.0) * s.k)); h.paths.add_polyline_path([s.q(*p) for p in g], is_closed=True); s.cap(h); s.garis(g, "N - Notasi", True, m=False); s.teks(t, x + 13, y, 2.1, TA.MIDDLE_LEFT, m=False); y -= 6.2; continue
            s.blok("SRS_BUKAAN", x + 3, y, {"KODE": kd}, m=False); L = bungkus(t, 58)
            for i, b in enumerate(L): s.teks(b.strip(), x + 9, y + (1.4 if len(L) > 1 else 0) - 3 * i, 2.1, TA.MIDDLE_LEFT, m=False)
            y -= 7
        y -= 3.5


def potongan(s):
    G, M, E = s.G, s.M, s.M.E; ax = {"x": 0, "y": 1}[s.L["sumbu"]]; pos = s.L["pos"]; ar = 1; A = G["as"]["y" if ax == 0 else "x"]; k = s.k / 10; u0, u1 = A[0][1], A[-1][1]; dx, dy = s.L.get("di", (70, 120)); s.o = (dx - u0 * 10 / s.k, dy - s.L0 * 10 / s.k)
    mep = ("plumbing", "listrik"); H = Y.susun(M, [e["i"] for e in E if e["c"] not in mep + ("pondasi", "urugan", "sloof", "luar")], ax, ar, pos, detail=("sanitair", "kusen")); K = s.S["kelas"]
    tanah = G.get("tanah", -20) + s.L0 if "tanah" in G else None
    for i, L in H.items():
        c = E[i]["c"]; s.kunci = f"belakang-{c}-{E[i].get('k') or i}"; ly = "N - Section" if c in ("dinding", "kolom", "ring", "lantai", "keramik", "latei") else K.get(c, ["0"])[0]
        for p in L: s.garis(p, ly, lw=13 if c in ("dinding", "kolom", "ring") else None)
    potong_kelas(s, ax, pos, [e["i"] for e in E if e["c"] not in mep + ("sanitair", "perabot")]); s.kunci = "tanah"
    if tanah is not None: s.garis([(u0 - 14 * k, tanah), (u1 + 14 * k, tanah)], "N - Section", lw=50)
    s.kunci = "as"; zt = max(e["b"][5] for e in E if e.get("b") and e["c"] == "atap"); zb = min(e["b"][2] for e in E if e["c"] == "pondasi" and e.get("b"))
    for n, u in A: s.garis([(u, zb - 14 * k), (u, zt + 7 * k)], "N - Grid"); s.blok("SRS_AS", u, zb - 18.6 * k, {"NO": n}, layer="N - Grid")
    s.kunci = "ukuran"; s.rantai([u for _, u in A], zb - 5 * k, "x", 1); s.ukur(u0, u1, zb - 10.5 * k, "x", 1); lv = s.L.get("level") or G.get("level", []); xl = u1 + 24 * k; s.rantai([s.L0 + z * 100 for z, _ in lv], u0 - 22 * k, "y", 1); s.kunci = "level"
    lp = None
    for z, n in sorted(lv):
        x = xl + (32 * k if lp is not None and (z - lp) * 1000 / s.k < 7 else 0); s.blok("SRS_LEVEL", x, s.L0 + z * 100, {"PEIL": fmt(z), "NAMA": n}); s.garis([(u1 + 12 * k, s.L0 + z * 100), (x - 4 * k, s.L0 + z * 100)], "N - Notasi", lt="SRS_SAMAR"); lp = z
    s.kunci = "ruang"
    for n, x, y, f in G["ruang"]:
        u, t = (y, x) if ax == 0 else (x, y)
        if s.L.get("ruang") and n in s.L["ruang"]: q = s.L["ruang"][n]; q = q if isinstance(q, list) else [q, 62]; s.teks(n, q[0], s.L0 + q[1], 2.6)
    notasi(s, 248, 92); judul(s, 12, 14, s.L["judul"])


def denah_struktur(s):
    """dua denah berdampingan seperti DED Puri Bintaro: pondasi di kiri, sloof dan kolom di kanan"""
    G, M, E = s.G, s.M, s.M.E; X, Yy = G["as"]["x"], G["as"]["y"]; K = s.S["kelas"]; kd = G.get("kode_tipe", {}); k = s.k / 10; sil = lambda e: M.bayang(e["i"], 2, -1)[0]
    for (dx, dy), jd, kel in zip(((46, 60), (224, 60)), ("DENAH PONDASI", "DENAH SLOOF DAN KOLOM"), (("pondasi",), ("kolom", "sloof"))):
        s.kt = []
        s.o = (dx - X[0][1] * 10 / s.k, dy - Yy[0][1] * 10 / s.k); tag = jd[6:9].lower()
        for c in kel:
            s.kunci = f"{tag}-{c}"; l, a, _ = K[c]; g = [(e, sil(e)) for e in E if e["c"] == c]; g = [x for x in g if x[1] is not None]
            if c == "kolom": g = [x for x in g if x[0]["b"][2] < s.L0 + 5]
            if c == "pondasi":
                for e, q in g:
                    if "setempat" in e["n"].lower(): b = q.bounds; s.garis(box(*b).exterior.coords, l, True); s.garis([(b[0], b[1]), (b[2], b[3])], l); s.garis([(b[0], b[3]), (b[2], b[1])], l)
                u = satukan([q for e, q in g if "setempat" not in e["n"].lower()], .05).buffer(1.2, join_style=2).buffer(-1.2, join_style=2); s.poli(u, l); at = satukan([x for x in (M.iris(e["i"], 2, e["b"][5] - 1) for e, _ in g if "setempat" not in e["n"].lower()) if x is not None], .05)
                for f in (at.geoms if hasattr(at, "geoms") else [at]): s.garis(f.exterior.coords, l, True, lt="SRS_PUTUS"); [s.garis(r.coords, l, True, lt="SRS_PUTUS") for r in f.interiors]
            else: s.poli(satukan([q for _, q in g], .05).buffer(.6, join_style=2).buffer(-.6, join_style=2), l, "abu" if c == "kolom" else "")
            s.kunci = f"{tag}-kode-{c}"
            for e, q in g:
                t = kd.get(e.get("t")); b = e["b"]
                if not t: continue
                w, h = b[3] - b[0], b[4] - b[1]; mx, my = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2
                if c == "kolom" or "setempat" in e["n"].lower(): s.tanda(t, b[3] + 3.4 * k, b[4] + 2.6 * k, 2.0)
                elif w > h: s.tanda(t, mx, b[4] + 2.0 * k, 2.2)
                else: s.tanda(t, b[0] - 2.2 * k, my, 2.2, rot=90)
        gambar_as(s); judul(s, dx - 34, 14, jd)


def tabel_tulangan(s):
    """tabel tulangan model DED Puri Bintaro, satu kotak per tipe"""
    T = s.G["tulangan"]; W, H, gx, gy = 62, 92, 8, 14; kol = 5; s.kunci = "tabel"; n = len(T); bar = math.ceil(n / kol); k10 = s.k
    for i, t in enumerate(T):
        bi, ki = divmod(i, kol); isi = min(kol, n - bi * kol); x = 10 + (350 - isi * W - (isi - 1) * gx) / 2 + ki * (W + gx); y = 284 - 34 - (bi + 1) * H - bi * gy + 24; s.kunci = "tabel-" + t["kode"]; F = lambda a, b, l="K - Isi": s.garis([a, b], l, m=False); xs = x + 19
        s.garis([(x, y), (x + W, y), (x + W, y + H), (x, y + H)], "K - Kop", True, m=False); F((xs, y), (xs, y + H)); R = [("TIPE", t["kode"], 8.5, 3.4), ("POSISI", None, 5.6, 2), ("SENGKANG", None, 5.6, 2), ("TUL. UTAMA", t["utama"], 5.6, 2), ("DIMENSI", t["dimensi"], 5.6, 2)]; yy = y
        for nm, v, h, th in R:
            F((x, yy + h), (x + W, yy + h)); s.teks(nm, x + 9.5, yy + h / 2, th, m=False)
            if v: s.teks(v, (xs + x + W) / 2, yy + h / 2, th, m=False)
            else: xm = (xs + x + W) / 2; F((xm, yy), (xm, yy + h)); a = ("TUMPUAN", "LAPANGAN") if nm == "POSISI" else t["sengkang"]; s.teks(a[0], (xs + xm) / 2, yy + h / 2, 1.9, m=False); s.teks(a[1], (xm + x + W) / 2, yy + h / 2, 1.9, m=False)
            yy += h
        b, h = t["b"] / 10, t["h"] / 10; cx, cy = (xs + x + W) / 2, (yy + y + H) / 2 - 2; s.kunci = "penampang-" + t["kode"]; R0 = lambda m, l, r=0: s.garis([(cx - b / 2 + m, cy - h / 2 + m), (cx + b / 2 - m, cy - h / 2 + m), (cx + b / 2 - m, cy + h / 2 - m), (cx - b / 2 + m, cy + h / 2 - m)], l, True, m=False); R0(0, "S - Kolom"); c = 2.5
        if t["sengkang"][0] != "-": R0(c, "S - Sengkang"); s.garis([(cx - b / 2 + c, cy + h / 2 - c), (cx - b / 2 + c + 2.4, cy + h / 2 - c - 2.4)], "S - Sengkang", m=False)
        r = t["d"] / 20; m = c + .6 + r
        for px, py in t["posisi"]: q = s.ms.add_hatch(dxfattribs={"layer": "S - Tulangan"}); q.set_solid_fill(); q.paths.add_edge_path().add_arc(s.q(cx + px * (b / 2 - m), cy + py * (h / 2 - m)), r * s.k, 0, 360); s.cap(q)
        st = f"SRS-{s.k}"
        for bs, p1, p2, a in (((cx, cy + h / 2 + 5), (cx - b / 2, cy + h / 2), (cx + b / 2, cy + h / 2), 0), ((cx - b / 2 - 5, cy), (cx - b / 2, cy - h / 2), (cx - b / 2, cy + h / 2), 90)): e = s.ms.add_linear_dim(base=s.q(*bs), p1=s.q(*p1), p2=s.q(*p2), angle=a, dimstyle=st, dxfattribs={"layer": "N - Dimension"}); e.render(); s.cap(e.dimension)
    judul(s, 12, 14, s.L["judul"])


JENIS = {"denah": denah, "potongan": potongan, "denah-struktur": denah_struktur, "tabel-tulangan": tabel_tulangan}


# ------------------------------------------------------------------ pratinjau PDF
def pdf(f, ke):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext, config as C
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    d = ezdxf.readfile(f); d.styles.get("SERASA").dxf.font = "LiberationSansNarrow-Regular.ttf"; ctx = RenderContext(d); TERANG = {"N - Grid": "#8a8a8a", "A - Furniture": "#8a8a8a", "A - Hatch": "#7a7a7a", "N - Section": "#555555", "A - Lantai": "#8a8a8a"}

    class F(Frontend):
        def override_properties(self, e, p):
            if p.layer == "Defpoints": p.is_visible = False
            p.linetype_scale = 1 / max(1, e.dxf.get("ltscale", 1) or 1)      # pratinjau sudah menghitung skala viewport sendiri
            if e.dxftype() == "HATCH" and e.dxf.solid_fill and e.rgb: return
            p.color = TERANG.get(p.layer, "#000000")

    class B(MatplotlibBackend):
        def draw_filled_paths(self, paths, properties):
            from ezdxf.addons.drawing.matplotlib import to_matplotlib_path; from matplotlib.patches import PathPatch; from shapely.geometry import Polygon
            P = [q for p in paths if len(p) for q in (p.sub_paths() if p.has_sub_paths else [p])]; V = []
            for p in P: v = [(c.x, c.y) for c in p.control_vertices()]; V.append(Polygon(v).buffer(0) if len(v) > 3 else None)
            for i, p in enumerate(P):
                d = sum(1 for j, v in enumerate(V) if j != i and v and V[i] and v.area > V[i].area and v.contains(V[i].representative_point())); p.clockwise() if d % 2 else p.counter_clockwise()
            if P: self.ax.add_patch(PathPatch(to_matplotlib_path(P), color=properties.color, linewidth=0, fill=True, zorder=self._get_z()))
    g = plt.figure(figsize=(420 / 25.4, 297 / 25.4)); ax = g.add_axes([0, 0, 1, 1]); b = B(ax)
    F(ctx, b, config=C.Configuration(background_policy=C.BackgroundPolicy.WHITE, lineweight_policy=C.LineweightPolicy.ABSOLUTE, min_lineweight=.05, hatch_policy=C.HatchPolicy.NORMAL, line_policy=C.LinePolicy.ACCURATE)).draw_layout(d.layouts.get("Layout1"), finalize=False)
    ax.set_xlim(0, 420); ax.set_ylim(0, 297); ax.set_aspect("equal"); ax.axis("off"); g.savefig(ke, facecolor="white"); plt.close(g)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("aksi", choices=["daftar", "bikin"]); a.add_argument("data"); a.add_argument("-o", "--keluar", default="."); a.add_argument("--lembar", default=""); a.add_argument("--pdf", action="store_true"); o = a.parse_args()
    G = json.load(open(os.path.join(o.data, "gambar.json"), encoding="utf-8"))
    kt = next((json.load(open(f, encoding="utf-8")) for f in (os.path.join(o.data, "kartu.json"), os.path.join(o.data, "..", "kartu.json")) if os.path.exists(f)), {})
    for a1, v in (("PROYEK1", kt.get("proyek", {}).get("nama")), ("ARSITEK", kt.get("pj", {}).get("arsitek")), ("STRUKTUR", kt.get("pj", {}).get("struktur"))):      # kop yang kosong diisi dari kartu proyek
        if v and not G["kop"].get(a1): G["kop"][a1] = str(v).upper()
    if o.aksi == "daftar":
        for l in G["lembar"]: print(l["no"], l["judul"], f"1:{l['skala']}", l["jenis"])
        return
    M = Y.Model(o.data); os.makedirs(o.keluar, exist_ok=True); mau = {x.strip() for x in o.lembar.split(",") if x.strip()}
    for l in G["lembar"]:
        if mau and l["no"] not in mau: continue
        s = Lembar(l, G, M); JENIS[l["jenis"]](s); f = os.path.join(o.keluar, f"{l['no']} {l['judul'].title()}.dxf"); s.d.header.custom_vars.append("SERASA_KUNCI", ";".join(f"{k}#{i+1}" for k, n in s.n.items() for i in range(n))[:60000]); r = s.simpan(f); n = len(s.ms); print(l["no"], l["judul"], f"{n} objek", f"{os.path.getsize(f)//1024} KB", ("editan dipertahankan: " + json.dumps(r)) if r and any(r.values()) else "")
        if o.pdf: pdf(f, f[:-4] + ".pdf")


if __name__ == "__main__":
    main()
