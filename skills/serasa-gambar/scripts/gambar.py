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
        s.S = TT.std(); s.L = spek; s.G = G; s.M = M; s.k = spek["skala"]; s.d = ezdxf.readfile(TT.TPL); s.ms = s.d.modelspace(); s.n = {}; s.o = (0, 0); s.L0 = G.get("L0", 0); s.kunci = "umum"; s.cer = 1
    # koordinat: model cm -> mm asli, digeser supaya pas di lembar
    def p(s, x, y): return (s.o[0] * s.k + s.cer * x * 10, s.o[1] * s.k + y * 10)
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
    def pola(s, h, jenis):
        """abu, pekat, atau nama pola AutoCAD (ANSI31, GRAVEL, EARTH, AR-SAND, ...) dengan skala yang ikut skala gambar"""
        if jenis in ("abu", "pekat"): h.set_solid_fill(rgb=ABU if jenis == "abu" else GELAP)
        else: h.set_pattern_fill(jenis, scale=s.S["arsir"].get(jenis, .3) * s.k, angle=45 if jenis == "EARTH" else 0)
    def arsir(s, g, layer, jenis):
        for f in (g.geoms if hasattr(g, "geoms") else [g]):
            if f.geom_type != "Polygon" or f.area < .05: continue
            h = s.ms.add_hatch(dxfattribs={"layer": layer}); s.pola(h, jenis); h.paths.add_polyline_path([s.p(*c) for c in f.exterior.coords[:-1]], is_closed=True, flags=1)
            for r in f.interiors: h.paths.add_polyline_path([s.p(*c) for c in r.coords[:-1]], is_closed=True, flags=16)
            s.cap(h)
    def poli(s, g, layer, jenis=""):
        if g is None or g.is_empty: return
        if jenis: s.arsir(g, "A - Hatch" if jenis not in ("abu", "pekat") else layer, jenis)
        for f in (g.geoms if hasattr(g, "geoms") else [g]):
            if f.geom_type != "Polygon": continue
            s.garis(f.exterior.coords, layer, True)
            for r in f.interiors: s.garis(r.coords, layer, True)
    def teks(s, t, x, y, h=None, al=TA.MIDDLE_CENTER, layer="N - Text", m=True, rot=0):
        e = s.ms.add_text(t, height=(h or s.S["teks_mm"]["biasa"]) * s.k, dxfattribs={"style": "SERASA", "layer": layer, "rotation": rot}); e.set_placement(s.p(x, y) if m else s.q(x, y), align=al); return s.cap(e)
    def lebar(s, t, h): return sum(s.S["lebar"].get(c, .66) for c in t) * h        # mm kertas, metrik Arial Narrow
    def penutup(s, x0, y0, x1, y1, m=True):
        """bidang yang menutup garis di belakang teks"""
        e = s.ms.add_wipeout([s.p(*p) if m else s.q(*p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]); e.dxf.layer = "N - Wipeout"; return s.cap(e)
    def label(s, t, x, y, h=None, tebal=False):
        """teks di tengah gambar dengan penutup"""
        h = h or s.S["teks_mm"]["biasa"]; k = s.k / 10; w = s.lebar(t, h) / 2 + .6; s.penutup(x - w * k, y - (h / 2 + .5) * k, x + w * k, y + (h / 2 + .5) * k); e = s.teks(t, x, y, h)
        if tebal: e.dxf.style = "SERASA TEBAL"
        return e
    def ruang(s, n, x, y, f):
        k = s.k / 10; h = s.S["teks_mm"]["ruang"]; w = s.lebar(n, h) / 2 + .6; s.penutup(x - w * k, y + 1.3 * k, x + w * k, y + (3.3 + h / 2 + .5) * k); s.blok("SRS_PEIL", x, y, {"NAMA": n, "FFL": "FFL." + fmt(f)})
    def isi(s, P, layer="N - Notasi", m=True):
        h = s.ms.add_hatch(dxfattribs={"layer": layer}); h.set_solid_fill(); h.paths.add_polyline_path([s.p(*q) if m else s.q(*q) for q in P], is_closed=True); return s.cap(h)
    def keterangan(s, D, xt, sisi, jarak=2.6):
        """keterangan bahan: teks berjajar di kolom xt (cm), garisnya menunjuk titik (x, y). D = [(x, y, teks)], sisi 'kiri' atau 'kanan' dilihat di kertas"""
        k = s.k / 10; h = s.S["teks_mm"]["keterangan"]; arah = (-1 if sisi == "kiri" else 1) * s.cer; D = sorted(D, key=lambda d: -d[1]); ys, bar = [], [d[2].split("|") for d in D]
        for (x, y, _), b in zip(D, bar):                       # dari atas ke bawah, tidak saling menimpa
            t = len(b) * jarak * k; y0 = min(y, ys[-1][1] - 1.0 * k - t / 2) if ys else y; ys.append((y0, y0 - t / 2))
        lebih = min((y0 for y0, _ in ys), default=0)
        for (x, y, _), b, (y0, _) in zip(D, bar, ys):
            for i, t in enumerate(b): s.teks(t, xt, y0 + ((len(b) - 1) / 2 - i) * jarak * k, h, TA.MIDDLE_RIGHT if sisi == "kiri" else TA.MIDDLE_LEFT)
            a = xt - arah * 1.6 * k; c = a - arah * 4 * k; s.garis([(a, y0), (c, y0), (x, y)], "N - Notasi"); r = .38 * k; s.isi([(x + r * math.cos(w * math.pi / 6), y + r * math.sin(w * math.pi / 6)) for w in range(12)])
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
        if arah == "x" and s.cer < 0: a, b = b, a
        if arah == "y" and s.cer < 0 and ke: g = di + ke * 2.6 * s.k / 10
        if arah == "x": e = s.ms.add_linear_dim(base=s.p(a, di), p1=s.p(a, g), p2=s.p(b, g), angle=0, dimstyle=f"SRS-{s.k}", dxfattribs={"layer": "N - Dimension"})
        else: e = s.ms.add_linear_dim(base=s.p(di, a), p1=s.p(g, a), p2=s.p(g, b), angle=90, dimstyle=f"SRS-{s.k}", dxfattribs={"layer": "N - Dimension"})
        e.render(); s.latar(e.dimension); s.cap(e.dimension)
    def latar(s, e):
        for m in s.d.blocks.get(e.dxf.geometry).query("MTEXT"): m.set_bg_color("canvas", scale=1.15)
    def rantai(s, t, di, arah, ke=0):
        t = sorted(set(round(x, 1) for x in t)); t = [x for i, x in enumerate(t) if not i or x - t[i - 1] > 1.2]
        for a, b in zip(t, t[1:]): s.ukur(a, b, di, arah, ke)
    def hindari(s, a, b, kotak):
        """garis a-b yang putus di belakang teks"""
        g = LineString([a, b]).difference(satukan([box(*q) for q in kotak])) if kotak else LineString([a, b])
        return [list(x.coords) for x in (g.geoms if hasattr(g, "geoms") else [g]) if x.length > 4 * s.k / 10]
    def catatan(s): return (s.L.get("catatan") or []) + s.G.get("catatan", [])
    def simpan(s, f):
        G = s.G; lay = s.d.layouts.get("Layout1"); isi = {**G["kop"], **dict(zip(("JUDUL", "JUDUL2"), [x.strip() for x in bungkus(s.L["judul"], 20)][:2])), "SKALA": s.L.get("teks_skala") or f"1 : {s.k}", "KODE": s.L["no"][:2], "NOMOR": s.L["no"]}; c = []
        for i, t in enumerate(s.catatan(), 1): c += bungkus(f"{i}. {t}", 36)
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


def bungkus(t, n, inden="    "):
    """potong teks jadi beberapa baris, baris lanjutan menjorok. Ukuran seperti 15 X 20 dan 20 CM tidak dipotong di tengah"""
    import re
    t = re.sub(r"(?<=\d) (?=(?:X|CM|MM|M|MPA)\b)|(?<=\bX) (?=\d)", "\x01", t); o, b = [], ""
    for w in t.split(" "):
        if not w: continue
        if b and len(b) + len(w) + 1 > n: o.append(b); b = inden + w
        else: b = b + " " + w if b.strip() else b + w
    return [x.replace("\x01", " ") for x in o + [b]]


# ------------------------------------------------------------------ isi lembar
def gambar_as(s, tepi=None, jeda=5):
    """garis as, balon, dan dua rantai ukuran (antar as, total). tepi: batas gambar (cm), ukuran ditaruh di luarnya"""
    X, Yy = s.G["as"]["x"], s.G["as"]["y"]; k = s.k / 10; x0, x1, y0, y1 = X[0][1], X[-1][1], Yy[0][1], Yy[-1][1]; t = tepi or (x0, y0, x1, y1); e = 6 * k
    kr, bw = max(20 * k, x0 - t[0] + jeda * k), max(20 * k, y0 - t[1] + jeda * k); bk, bb = kr + 15 * k, bw + 15 * k; s.kunci = "as"
    for n, x in X: s.garis([(x, y0 - bb + 4.6 * k), (x, y1 + e)], "N - Grid")
    for n, y in Yy: s.garis([(x0 - bk + 4.6 * k, y), (x1 + e, y)], "N - Grid")
    s.kunci = "ukuran-as"; s.rantai([x for _, x in X], y0 - bw, "x", 1); s.rantai([y for _, y in Yy], x0 - kr, "y", 1)
    if len(X) > 2: s.ukur(x0, x1, y0 - bw - 6 * k, "x", 1)
    if len(Yy) > 2: s.ukur(y0, y1, x0 - kr - 6 * k, "y", 1)
    s.kunci = "balon-as"
    for n, x in X: s.blok("SRS_AS", x, y0 - bb, {"NO": n}, layer="N - Grid")
    for n, y in Yy: s.blok("SRS_AS", x0 - bk, y, {"NO": n}, layer="N - Grid")
    return bk, bb


def tanda_potongan(s, n, ax, pos, no, arah, tp):
    """tanda potongan SGK: lingkaran di sisi arah pandang, garis titik-strip, bendera kecil di ujung lain"""
    k = s.k / 10; s.kunci = f"potongan-{n}"; r = 7 * k * arah; A = [(pos, tp[3] + 5.5 * k), (pos, tp[1] - 1.5 * k)] if ax == "x" else [(tp[2] + 5.5 * k, pos), (tp[0] - 1.5 * k, pos)]; w = (lambda u, v: (u, v)) if ax == "x" else (lambda u, v: (v, u)); (u0, v0), (u1, v1) = [w(*q) for q in A]
    s.garis([w(u0 + r, v0), w(u0, v0)], "N - Potongan"); s.garis([w(u0, v0), w(u1, v1)], "N - Potongan", lt="SRS_AS"); s.isi([w(u1, v1), w(u1, v1 - 2 * k), w(u1 + 6.2 * k * arah, v1 - 2 * k)], "N - Potongan")
    s.blok("SRS_POTONGAN_" + (("KANAN" if arah > 0 else "KIRI") if ax == "x" else ("ATAS" if arah > 0 else "BAWAH")), *w(u0 + r, v0), {"NO": n, "LEMBAR": no})


def judul(s, x, y, t, sk=None):
    s.kunci = "judul"; s.blok("SRS_JUDUL", x, y, {"JUDUL": t, "SKALA": f"SKALA 1 : {sk or s.k}"}, m=False); s.garis([(x - .8, y), (x + s.lebar(t, s.S["teks_mm"]["judul"]) + .8, y)], "N - Notasi", m=False)


URUT = ["urugan", "lantai", "pondasi", "dinding", "bata", "kolom", "ring", "sloof", "latei"]


def potong_kelas(s, ax, pos, ids, kecuali=()):
    """gambar semua yang terpotong, dinding yang nyambung disatukan, bata merah dipisah dari hebel"""
    K = s.S["kelas"]; kel = {}
    for i in ids:
        c = s.M.E[i]["c"]
        if c in kecuali: continue
        if c == "dinding" and str(s.M.E[i].get("t") or "").startswith("W-BM"): c = "bata"
        g = s.M.iris(i, ax, pos)
        if g is not None and not g.is_empty: kel.setdefault(c, []).append(g)
    G = {c: satukan(a, .05) for c, a in kel.items()}; bt = [G[c] for c in ("kolom", "ring", "latei", "sloof") if c in G]
    for c in ("dinding", "bata"):
        if bt and c in G: G[c] = G[c].difference(satukan(bt).buffer(.05))
    if "dinding" in G and "bata" in G: G["dinding"] = G["dinding"].difference(G["bata"].buffer(.05))
    for c in sorted(G, key=lambda c: URUT.index(c) if c in URUT else 20): l, a, _ = K.get(c, ["0", "", 0]); s.kunci = "potong-" + c; s.poli(G[c], l, a)
    return G


def denah(s):
    """denah: geometri dulu, lalu as, ukuran, tanda potongan, dan terakhir kode serta nama ruang supaya hurufnya di atas garis"""
    G, M, E = s.G, s.M, s.M.E; z = s.L0 + s.L.get("tinggi", 1.2) * 100; X, Yy = G["as"]["x"], G["as"]["y"]; k = s.k / 10; s.o = tuple(s.L.get("di", (72, 62))); s.o = (s.o[0] - X[0][1] * 10 / s.k, s.o[1] - Yy[0][1] * 10 / s.k)
    ids = [e["i"] for e in E if e["c"] not in ("plumbing", "listrik", "pondasi", "sloof", "urugan", "ring", "latei", "rangka", "atap", "keramik", "lain")]; H = Y.susun(M, ids, 2, -1, z, detail=("sanitair", "perabot")); K = s.S["kelas"]
    XY = [q for L in H.values() for p in L for q in p]
    for i, L in H.items():
        c = E[i]["c"]; s.kunci = f"bawah-{c}-{E[i].get('k') or i}"; ly = "A - Wall Inside" if c == "dinding" else K.get(c, ["0"])[0]
        for p in L: s.garis(p, ly)
    C = potong_kelas(s, 2, z, [e["i"] for e in E if e["c"] not in ("plumbing", "listrik", "sanitair", "perabot", "keramik", "lain")])
    at = satukan([g for g in (M.bayang(e["i"], 2, -1)[0] for e in E if e["c"] == "atap") if g is not None]); s.kunci = "tepi-atap"
    XY += list(at.convex_hull.exterior.coords); tp = (min(q[0] for q in XY), min(q[1] for q in XY), max(q[0] for q in XY), max(q[1] for q in XY)); s.garis(at.convex_hull.simplify(2).exterior.coords, "S - Atap", True, lt="SRS_PUTUS")
    # daun pintu dan letak kode kusen
    s.kunci = "bukaan"; kode = []; kus = [e for e in E if e["c"] == "kusen" and e.get("b")]
    for e in kus:
        b = e["b"]; kd = (e.get("t") or "").upper(); mx, my = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2; mend = b[3] - b[0] > b[4] - b[1]; d = G.get("daun", {}).get(kd); t = 5.6 * k
        sb = d["sisi"] if d else (1 if (my < 400 if not mend else my > 600) else -1); sb = G.get("sisi_kode", {}).get(kd + ("" if mend else "|y"), sb); kode.append((kd, mx + (0 if mend else sb * t), my + (sb * t if mend else 0)))
        if d and mend:
            w = b[3] - b[0] - 8; hx = b[0] + 4 if d["engsel"] == "kiri" else b[3] - 4; a = -sb; y = my; ar = 1 if d["engsel"] == "kiri" else -1; s.garis([(hx, y), (hx + 4 * ar, y), (hx + 4 * ar, y + a * w), (hx, y + a * w)], "A - Kusen", True)
            c0 = s.p(hx, y); r = w * 10; a0, a1 = sorted((0 if ar > 0 else 180, 90 if a > 0 else 270)) if not (ar > 0 and a < 0) else (270, 360); s.cap(s.ms.add_arc(c0, r, a0, a1, dxfattribs={"layer": "A - Kusen", "lineweight": 5}))
    bk, bb = gambar_as(s, tp, 9); s.kunci = "ukuran-bukaan"; D = satukan([C[c] for c in ("dinding", "bata", "kolom") if c in C]).buffer(.6, join_style=2).buffer(-.6, join_style=2); (x0, x1), (y0, y1) = (X[0][1], X[-1][1]), (Yy[0][1], Yy[-1][1])
    def titik(l, ax):                                              # ujung dinding di garis as + tepi kusen yang menempel di dinding itu
        g = D.intersection(l); o = []
        for f in (g.geoms if hasattr(g, "geoms") else [g]):
            if not f.is_empty and f.geom_type == "LineString": o += [f.bounds[ax], f.bounds[ax + 2]]
        if not o: return o
        lo, hi = min(o), max(o); return o + [v for e in kus for v in (e["b"][ax], e["b"][ax + 3]) if LineString(l).distance(box(e["b"][0], e["b"][1], e["b"][3], e["b"][4])) < 8 and lo < v < hi and (e["b"][ax + 3] - e["b"][ax]) > 25]
    ka, at_ = max(x1 + 10 * k, tp[2] + 13 * k), max(y1 + 9 * k, tp[3] + 13 * k); s.rantai(titik(LineString([(x1, y0 - 60), (x1, y1 + 60)]), 1), ka, "y", -1); s.rantai(titik(LineString([(x0 - 60, y1), (x1 + 60, y1)]), 0), at_, "x", -1)
    bx = at.convex_hull.bounds; s.ukur(bx[0], bx[2], at_ + 6 * k, "x", -1)
    for jl in G.get("ukuran_dalam", [["x", [y for n, y in Yy if n == G.get("as_depan", Yy[0][0])][0], -13]]):       # rantai di dalam denah: sumbu, letak as, jarak mm kertas
        l = LineString([(x0 - 60, jl[1]), (x1 + 60, jl[1])]) if jl[0] == "x" else LineString([(jl[1], y0 - 60), (jl[1], y1 + 60)]); t = titik(l, 0 if jl[0] == "x" else 1); t = [v for v in t if not jl[3:] or jl[3] - 1 <= v <= jl[4] + 1] + (jl[5] if len(jl) > 5 else []); s.rantai(t, jl[1] + jl[2] * k, jl[0], 1 if jl[2] < 0 else -1)
    for n, ax, pos, no, *ar in G.get("potongan", []): tanda_potongan(s, n, ax, pos, no, ar[0] if ar else 1, tp)
    s.kunci = "tampak"
    for n, sisi, no, *g in G.get("tampak", []):
        g = g[0] if g else (x0 + x1) / 2 if sisi in ("bawah", "atas") else (y0 + y1) / 2; q = {"bawah": (g, y0 - bb), "atas": (g, at_ + 15 * k), "kiri": (x0 - bk - 13 * k, g), "kanan": (ka + 15 * k, g)}[sisi]; s.blok("SRS_TAMPAK_" + {"bawah": "ATAS", "atas": "BAWAH", "kiri": "KANAN", "kanan": "KIRI"}[sisi], *q, {"NO": n, "LEMBAR": no})
    s.kunci = "kode"
    for kd, x, y in kode: s.blok("SRS_BUKAAN", x, y, {"KODE": kd})
    for j, kd, x, y, *ar in G.get("tanda", []):
        if j == "W": s.blok("SRS_DINDING_" + ar[0].upper(), x, y, {"KODE": kd})
        elif j == "F": s.blok("SRS_LANTAI", x, y, {"KODE": kd})
        elif j == "B": s.blok("SRS_BUKAAN", x, y, {"KODE": kd})
        elif j == "BEDA": s.blok("SRS_BEDA", x, y, {"NILAI": kd})
        elif j == "FD": s.blok("SRS_FD", x, y)
        elif j == "MIRING": s.blok("SRS_MIRING", x, y, {"NILAI": kd}, rot=float(ar[0]) if ar else 0)
    s.kunci = "ruang"
    for n, x, y, f in G["ruang"]: s.ruang(n, x, y, f)
    s.kunci = "utara"; s.blok("SRS_UTARA", *s.L.get("utara", (233, 262)), m=False); notasi(s); judul(s, 12, 14, s.L["judul"])


def notasi(s, x=252, y=274):
    """daftar notasi. Awalan kode: ^ dinding, * lantai, # arsir, ! simbol, ~ garis putus; tanpa awalan = kusen"""
    s.kunci = "notasi"; x_, y_ = x, y
    for jd, isi, *di in s.L.get("notasi", []):
        if di: x, y = di[0]
        if jd: s.teks(jd, x, y, s.S["teks_mm"]["judul_notasi"], TA.MIDDLE_LEFT, m=False); y -= 6.4
        for kd, t in isi:
            L = [b.strip() for b in bungkus(t, 58)]; a, v = kd[0], kd[1:]; g = 12
            if a == "#":
                P = [(x, y - 2.2), (x + 10, y - 2.2), (x + 10, y + 2.2), (x, y + 2.2)]; h = s.ms.add_hatch(dxfattribs={"layer": "A - Hatch"})
                s.pola(h, v); h.paths.add_polyline_path([s.q(*p) for p in P], is_closed=True); s.cap(h); s.garis(P, "N - Notasi", True, m=False); g = 13
            elif a == "^": s.blok("SRS_DINDING_ATAS", x + 3.2, y - .3, {"KODE": v}, m=False)
            elif a == "*": s.blok("SRS_LANTAI", x + 3.2, y, {"KODE": v}, m=False)
            elif a == "~": s.garis([(x, y), (x + 9, y)], "S - Atap", lt="SRS_PUTUS", m=False); g = 13
            elif a == "!": s.blok("SRS_" + v, x + 4.5, y, {"NILAI": ""}, m=False); g = 13
            else: s.blok("SRS_BUKAAN", x + 3.2, y, {"KODE": kd}, m=False)
            for i, b in enumerate(L): s.teks(b, x + g, y + (len(L) - 1) * 1.35 - 2.7 * i, s.S["teks_mm"]["notasi"], TA.MIDDLE_LEFT, m=False)
            y -= 6.6 if len(L) < 2 else 7.2
        y -= 3


def potongan(s):
    """potongan. arah 1 = melihat ke sumbu positif, -1 = sebaliknya; gambar dicermin otomatis supaya kiri kanannya benar"""
    G, M, E = s.G, s.M, s.M.E; ax = {"x": 0, "y": 1}[s.L["sumbu"]]; pos = s.L["pos"]; ar = s.L.get("arah", 1); s.cer = -ar if ax == 0 else ar; A = G["as"]["y" if ax == 0 else "x"]; k = s.k / 10; u0, u1 = A[0][1], A[-1][1]; dx, dy = s.L.get("di", (72, 150)); kiri, kanan = (u0, u1) if s.cer > 0 else (u1, u0); s.o = (dx - s.cer * kiri * 10 / s.k, dy - s.L0 * 10 / s.k); g = s.cer
    mep = ("plumbing", "listrik", "lain"); H = Y.susun(M, [e["i"] for e in E if e["c"] not in mep + ("pondasi", "urugan", "sloof", "luar")], ax, ar, pos, detail=("sanitair", "kusen")); K = s.S["kelas"]; tanah = G["tanah"] + s.L0 if "tanah" in G else None; U = [q[0] for L in H.values() for p in L for q in p]; ul, ur = (min(U), max(U)) if g > 0 else (max(U), min(U))
    for i, L in H.items():
        c = E[i]["c"]; s.kunci = f"belakang-{c}-{E[i].get('k') or i}"; ly = "N - Section" if c in ("dinding", "kolom", "ring", "lantai", "keramik", "latei") else K.get(c, ["0"])[0]
        for p in L: s.garis(p, ly)
    C = potong_kelas(s, ax, pos, [e["i"] for e in E if e["c"] not in mep + ("sanitair", "perabot")]); s.kunci = "tanah"
    if tanah is not None:
        t0, t1 = sorted((kiri - g * 20 * k, kanan + g * 14 * k)); T = box(t0, tanah - 5 * k, t1, tanah)
        for q in C.values(): T = T.difference(q.buffer(.2))
        s.arsir(T, "A - Hatch", "EARTH"); s.garis([(t0, tanah), (t1, tanah)], "N - Section", lw=25)
    zt = max(e["b"][5] for e in E if e.get("b") and e["c"] == "atap"); zb = min(e["b"][2] for e in E if e["c"] == "pondasi" and e.get("b")); sy = s.L.get("jarak_as", 22) * k; s.kunci = "as"
    for n, u in A: s.garis([(u, zb - sy - 10.4 * k), (u, zt + 6 * k)], "N - Grid")
    s.kunci = "ukuran"; s.rantai([u for _, u in A], zb - sy, "x", 1); s.ukur(u0, u1, zb - sy - 6 * k, "x", 1); s.rantai([ul, ur] + [A[0][1], A[-1][1]], zt + 10 * k, "x", -1)
    lv = sorted(s.L.get("level") or G.get("level", [])); s.rantai([s.L0 + z * 100 for z, _ in lv], ul - g * s.L.get("jarak_kiri", 40) * k, "y", g); s.kunci = "balon-as"
    for n, u in A: s.blok("SRS_AS", u, zb - sy - 15 * k, {"NO": n}, layer="N - Grid")
    s.kunci = "level"; xl = ur + g * s.L.get("jarak_level", 46) * k; atas = None
    for z, n in reversed(lv):                                      # peil garis SGK; yang berdekatan digeser turun dengan garis miring
        y = s.L0 + z * 100; yt = y if atas is None or atas - y >= 7.4 * k else atas - 7.4 * k; atas = yt; xa = xl if yt == y else xl + g * 6 * k
        if yt != y: s.garis([(xl - g * 4.7 * k, y), (xl, y), (xa - g * 4.7 * k, yt)], "N - Notasi")
        s.blok("SRS_PEIL_GARIS", xa, yt, {"NAMA": n, "PEIL": fmt(z)})
    s.kunci = "keterangan"; kt = s.L.get("keterangan", {})
    for sisi, xt in (("kiri", ul - g * 9 * k), ("kanan", ur + g * 9 * k)):
        if kt.get(sisi): s.keterangan([(u, s.L0 + z * 100, t) for u, z, t in kt[sisi]], xt, sisi)
    for u, z, t in kt.get("bawah", []):                            # lapisan lantai: garis turun lalu ke teks
        i = kt["bawah"].index([u, z, t]); y = zb - (5 + i * 4) * k; ut = kt.get("bawah_di", u) ; s.garis([(u, s.L0 + z * 100), (u, y), (ut - g * 1.2 * k, y)], "N - Notasi"); s.teks(t, ut, y, s.S["teks_mm"]["keterangan"], TA.MIDDLE_LEFT); r = .38 * k; s.isi([(u + r * math.cos(w * math.pi / 6), s.L0 + z * 100 + r * math.sin(w * math.pi / 6)) for w in range(12)])
    s.kunci = "ruang"
    for n, q in (s.L.get("ruang") or {}).items(): q = q if isinstance(q, list) else [q, 62]; s.label(n, q[0], s.L0 + q[1], s.S["teks_mm"]["ruang"])
    for u, z in s.L.get("ffl", []): s.blok("SRS_FFL", u, s.L0 + z * 100, {"PEIL": fmt(z)})
    for u, z in s.L.get("ch", []): s.blok("SRS_CH", u, s.L0 + z * 100, {"PEIL": "CH.+%.3f" % z})
    notasi(s, 110, 92); denah_kunci(s, ar); judul(s, 12, 14, s.L["judul"])


def denah_kunci(s, ar):
    """denah kecil di pojok yang menunjukkan letak potongan"""
    Q = s.G.get("kunci"); P = next((q for q in s.G.get("potongan", []) if q[3] == s.L["no"]), None)
    if not Q or not P: return
    s.kunci = "denah-kunci"; x0, y0, x1, y1 = min(q[0] for q in Q), min(q[1] for q in Q), max(q[2] for q in Q), max(q[3] for q in Q); sk = 40 / (y1 - y0); ox, oy = s.L.get("kunci_di", (303, 18)); f = lambda x, y: (ox + (x - x0) * sk, oy + (y - y0) * sk)
    for a, b, c, d, dalam in Q:
        R = [f(a, b), f(c, b), f(c, d), f(a, d)]
        if dalam: h = s.ms.add_hatch(dxfattribs={"layer": "A - Hatch"}); h.set_solid_fill(rgb=(232, 232, 232)); h.paths.add_polyline_path([s.q(*q) for q in R], is_closed=True); s.cap(h)
        s.garis(R, "N - Notasi", True, m=False)
    n, ax, pos, no = P[:4]; w = (lambda u, v: (u, v)) if ax == "x" else (lambda u, v: (v, u)); u = f(pos, y0)[0] if ax == "x" else f(x0, pos)[1]; v0, v1 = (f(x0, y1)[1] + 8, f(x0, y0)[1] - 3) if ax == "x" else (f(x1, y0)[0] + 8, f(x0, y0)[0] - 3)
    s.garis([w(u + 7 * ar, v0), w(u, v0)], "N - Potongan", m=False); s.garis([w(u, v0), w(u, v1)], "N - Potongan", lt="SRS_AS", m=False); s.isi([w(u, v1), w(u, v1 - 2), w(u + 6.2 * ar, v1 - 2)], "N - Potongan", m=False); s.blok("SRS_POTONGAN_" + (("KANAN" if ar > 0 else "KIRI") if ax == "x" else ("ATAS" if ar > 0 else "BAWAH")), *w(u + 7 * ar, v0), {"NO": n, "LEMBAR": no}, m=False)
    s.teks("DENAH KUNCI", ox - 7, oy + 2, 2.0, TA.MIDDLE_RIGHT, m=False); s.blok("SRS_UTARA", ox + (x1 - x0) * sk + 17, oy + 12, m=False)


def denah_struktur(s):
    """dua denah berdampingan seperti DED Puri Bintaro: pondasi di kiri, sloof dan kolom di kanan"""
    G, M, E = s.G, s.M, s.M.E; X, Yy = G["as"]["x"], G["as"]["y"]; K = s.S["kelas"]; kd = G.get("kode_tipe", {}); k = s.k / 10; sil = lambda e: M.bayang(e["i"], 2, -1)[0]
    for (dx, dy), jd, kel in zip(((52, 66), (230, 66)), ("DENAH PONDASI", "DENAH SLOOF DAN KOLOM"), (("pondasi",), ("sloof", "kolom"))):
        s.kt = []; s.o = (dx - X[0][1] * 10 / s.k, dy - Yy[0][1] * 10 / s.k); tag = jd[6:9].lower(); T = []
        for c in kel:
            s.kunci = f"{tag}-{c}"; l, a, _ = K[c]; g = [(e, sil(e)) for e in E if e["c"] == c]; g = [x for x in g if x[1] is not None]
            if c == "kolom": g = [x for x in g if x[0]["b"][2] < s.L0 + 5]
            if c == "pondasi":
                menerus = [(e, q) for e, q in g if "setempat" not in e["n"].lower()]; at = satukan([x for x in (M.iris(e["i"], 2, e["b"][5] - 1) for e, _ in menerus) if x is not None], .05).buffer(.8, join_style=2).buffer(-.8, join_style=2); s.poli(at, l, "GRAVEL")
                u = satukan([q for e, q in menerus], .05).buffer(1.2, join_style=2).buffer(-1.2, join_style=2)
                for f in (u.geoms if hasattr(u, "geoms") else [u]):
                    for r in [f.exterior, *f.interiors]: s.garis(r.coords, "S - Atap", True, lt="SRS_PUTUS")
                for e, q in g:
                    if "setempat" in e["n"].lower(): s.poli(box(*q.bounds), l, "GRAVEL")
            else: s.poli(satukan([q for _, q in g], .05).buffer(.6, join_style=2).buffer(-.6, join_style=2), l, "pekat" if c == "kolom" else "abu")
            for e, q in g:
                t = kd.get(e.get("t")); b = e["b"]
                if t: T.append((c, t, b, "setempat" in e["n"].lower()))
        gambar_as(s); s.kunci = f"{tag}-kode"
        for c, t, b, st in T:
            w, h = b[3] - b[0], b[4] - b[1]; mx, my = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2; n = len(s.ms)
            if c == "kolom" or st: e = s.tanda(t, b[3] + 3.6 * k, b[4] + 2.6 * k, 2.0)
            elif w > h: e = s.tanda(t, mx, b[4] + 2.4 * k, 2.1)
            else: e = s.tanda(t, b[0] - 2.4 * k, my, 2.1, rot=90)
            if c != "kolom": e.dxf.style = "SERASA TEBAL"
        judul(s, dx - 40, 14, jd)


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
        for bs, p1, p2, a in (((cx, cy + h / 2 + 5), (cx - b / 2, cy + h / 2), (cx + b / 2, cy + h / 2), 0), ((cx - b / 2 - 5, cy), (cx - b / 2, cy - h / 2), (cx - b / 2, cy + h / 2), 90)): e = s.ms.add_linear_dim(base=s.q(*bs), p1=s.q(*p1), p2=s.q(*p2), angle=a, dimstyle=st, dxfattribs={"layer": "N - Dimension"}); e.render(); s.latar(e.dimension); s.cap(e.dimension)
    judul(s, 12, 14, s.L["judul"])


JENIS = {"denah": denah, "potongan": potongan, "denah-struktur": denah_struktur, "tabel-tulangan": tabel_tulangan}


# ------------------------------------------------------------------ PDF
def baca_ctb(f):
    """gaya plot AutoCAD (CTB) -> {warna: (rgb atau None, tebal mm atau None, layar %)}. Di file CTB, tebal 0 berarti ikut objek, selain itu
       menunjuk baris tebal-1 di tabelnya (dicocokkan dengan PDF cetakan AutoCAD)"""
    import re, zlib
    raw = open(f, "rb").read(); i = min(x for x in (raw.find(b"\x78\xda"), raw.find(b"\x78\x9c"), raw.find(b"\x78\x01")) if x > 0); t = zlib.decompress(raw[i:]).decode("latin1"); j = t.index("custom_lineweight_table{"); T = [float(m) for m in re.findall(r"^\s*\d+=([\d.]+)", t[j:], re.M)]; P = {}
    for m in re.finditer(r"\n (\d+)\{\n(.*?)\n \}", t[t.index("plot_style{"):j], re.S):
        d = dict(re.findall(r"^\s*(\w+)=(.*)$", m[2], re.M)); lw, c = int(d.get("lineweight", 0)), int(d.get("mode_color", d.get("color", -1))); P[int(m[1]) + 1] = (None if c == -1 or not int(d.get("color_policy", 1)) & 4 else ((c >> 16) & 255, (c >> 8) & 255, c & 255), T[lw - 1] if lw else None, int(d.get("screen", 100)))
    return P


def siap_cetak(d, k):
    """salinan di memori untuk dicetak: garis putus dipaskan ke tiap sudut seperti AutoCAD, dan latar huruf ukuran digambar"""
    pola_ = {l.dxf.name: [t.value for t in l.pattern_tags.tags if t.code == 49] for l in d.linetypes}
    for L, sk in ((d.modelspace(), k), (d.layouts.get("Layout1"), 1)):
        for e in list(L.query("LWPOLYLINE LINE")):
            lt = e.dxf.get("linetype", "BYLAYER"); lt = d.layers.get(e.dxf.layer).dxf.linetype if lt.upper() == "BYLAYER" else lt; A = pola_.get(lt)
            if not A: continue
            P = [(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)] if e.dxftype() == "LINE" else [(q[0], q[1]) for q in e.get_points("xy")] + ([tuple(e[0][:2])] if e.closed else []); u, g = sum(abs(v) for v in A), A[0]; sc = e.dxf.get("ltscale", 1)
            for p, q in zip(P, P[1:]):
                j = math.dist(p, q); n = max(0, round((j / sc - g) / u)); atr = {"layer": e.dxf.layer, "color": e.dxf.get("color", 256), "lineweight": e.dxf.get("lineweight", -1)}
                L.add_line(p, q, dxfattribs={**atr, "linetype": lt if n else "Continuous", "ltscale": j / (n * u + g) if n else 1})
            L.delete_entity(e)
    for b in d.blocks:
        if not b.name.upper().startswith("*D"): continue
        for m in list(b.query("MTEXT")):
            if not m.dxf.get("bg_fill", 0): continue
            from ezdxf.tools.text_size import mtext_size
            z = mtext_size(m); t = m.dxf.char_height; w, h = z.total_width + .25 * t, t * 1.2; r = math.radians(m.get_rotation()); c, si = math.cos(r), math.sin(r); ap = m.dxf.attachment_point - 1; cx, cy = (-((ap % 3) - 1)) * z.total_width / 2, ((ap // 3) - 1) * z.total_height / 2; o = m.dxf.insert
            b.unlink_entity(m); b.add_wipeout([(o.x + (cx + a) * c - (cy + v) * si, o.y + (cx + a) * si + (cy + v) * c) for a, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]); b.add_entity(m)


def pdf(f, ke, ctb=None):
    """cetak DXF jadi PDF vektor A3 dengan gaya plot kantor (tebal pena dan warna dari CTB)"""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext, config as C
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.colors import aci2rgb
    d = ezdxf.readfile(f); L = d.layouts.get("Layout1"); V = [v for v in L.viewports() if v.dxf.status > 1 or v.dxf.view_height / max(v.dxf.height, 1e-6) > 1.01]; k = round(V[-1].dxf.view_height / V[-1].dxf.height) if V else 1; siap_cetak(d, k)
    for n, h in (("SERASA", "LiberationSansNarrow-Regular.ttf"), ("SERASA TEBAL", "LiberationSansNarrow-Bold.ttf")):
        if n in d.styles: d.styles.get(n).dxf.font = h
    ctx = RenderContext(d); PN = baca_ctb(ctb or os.path.join(os.path.dirname(TT.TPL), TT.std()["kertas"]["ctb"]))

    class F(Frontend):
        def override_properties(self, e, p):
            if p.layer == "Defpoints": p.is_visible = False
            t = e.dxftype(); vs = getattr(self.pipeline, "current_vp_scale", 1.0) or 1.0; p.linetype_scale = (e.dxf.get("ltscale", 1) or 1) * vs * vs       # PSLTSCALE 0: panjang garis putus ikut skala viewport
            if t == "WIPEOUT" or (t == "HATCH" and e.rgb): return
            rgb, lw, layar = PN.get(p.pen, (None, None, 100)); c = rgb or tuple(aci2rgb(p.pen if 0 < p.pen < 256 else 7)); c = tuple(round(255 - (255 - v) * layar / 100) for v in c)
            if rgb is None and p.pen in (7, 255): c = (0, 0, 0)
            p.color = "#%02x%02x%02x" % c
            if lw: p.lineweight = lw

    class B(MatplotlibBackend):
        def draw_solid_lines(self, lines, properties):
            from matplotlib.collections import LineCollection
            lw = self.get_lineweight(properties); r = max(lw, .2) * 25.4 / 72 / 2; A = [((a.x, a.y), (b.x, b.y)) if not a.isclose(b) else ((a.x - r, a.y), (a.x + r, a.y)) for a, b in lines]
            if A: self.ax.add_collection(LineCollection(A, linewidths=[lw if abs(p[0] - q[0]) > 2.01 * r or abs(p[1] - q[1]) > 1e-9 else r * 2 * 72 / 25.4 for p, q in A], color=properties.color, zorder=self._get_z(), capstyle="butt"))
        def draw_filled_paths(self, paths, properties):
            from ezdxf.addons.drawing.matplotlib import to_matplotlib_path; from matplotlib.patches import PathPatch; from shapely.geometry import Polygon
            P = [q for p in paths if len(p) for q in (p.sub_paths() if p.has_sub_paths else [p])]; V = []
            for p in P: v = [(c.x, c.y) for c in p.control_vertices()]; V.append(Polygon(v).buffer(0) if len(v) > 3 else None)
            for i, p in enumerate(P):
                d = sum(1 for j, v in enumerate(V) if j != i and v and V[i] and v.area > V[i].area and v.contains(V[i].representative_point())); p.clockwise() if d % 2 else p.counter_clockwise()
            if P: self.ax.add_patch(PathPatch(to_matplotlib_path(P), color=properties.color, linewidth=0, fill=True, zorder=self._get_z()))
    g = plt.figure(figsize=(420 / 25.4, 297 / 25.4)); ax = g.add_axes([0, 0, 1, 1]); b = B(ax)
    F(ctx, b, config=C.Configuration(background_policy=C.BackgroundPolicy.WHITE, lineweight_policy=C.LineweightPolicy.ABSOLUTE, lineweight_scaling=72 / 25.4, min_lineweight=.04, min_dash_length=.1 / k, hatch_policy=C.HatchPolicy.NORMAL, line_policy=C.LinePolicy.ACCURATE)).draw_layout(L, finalize=False)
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
