"""simbol_tampak.py: simbol tambahan buat tampak, potongan, dan potongan prinsip. Umum buat semua proyek, tidak ada data proyek di sini.

v = Pandang, satuan mm asli, sumbu tegak = ketinggian. g = bentuk shapely dalam mm yang sama.
Pegangannya: yang kepotong paling tebal, benda di belakang makin jauh makin tipis, isi plafon dan panggung paling pucat.
"""
import copy, math
from shapely import unary_union
from shapely.affinity import affine_transform
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge
from shapely.prepared import prep
from kertas import G, H, W, batas, geser, halus, lebar
import simbol as S

K4 = S.kotak4
KAYU, BESI_ISI, KACA_ISI = "#ead9bd", "#8a8a8a", "#d5e8f1"


# ================================================================== bantu bentuk
def bagian(g):
    """shapely apa pun -> daftar Polygon"""
    if g is None or g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    return [q for k in getattr(g, "geoms", []) for q in bagian(k)]


def garisan(g):
    """shapely apa pun -> daftar garis [(x, y), ...]"""
    if g is None or g.is_empty: return []
    if g.geom_type == "LineString": return [list(g.coords)]
    if g.geom_type == "LinearRing": return [list(g.coords)]
    return [q for k in getattr(g, "geoms", []) for q in garisan(k)]


def loops(p): return [list(p.exterior.coords)[:-1]] + [list(i.coords)[:-1] for i in p.interiors]


def rapat(g, t=4):
    """nutup celah tipis antar bagian yang mestinya nempel"""
    return g.buffer(t, join_style=2).buffer(-t, join_style=2)


# ================================================================== gambar yang cuma keliatan sebagian
class Saring:
    """bungkus Kertas: semua gambar dipotong bentuk shapely g (mm kertas), jadi simbol apa pun bisa dipakai buat benda yang ketutup sebagian.
    lapis = semuanya ditaruh di satu lapis, jadi yang digambar belakangan nutup yang sebelumnya. maks = garis paling tebal. polos = garisnya aja, tanpa isian (benda di belakangnya tetap kebaca)"""
    def __init__(s, K, g, lapis=None, maks=None, polos=False): s.__dict__.update(K_=K, g=g, p=prep(g), tetap=lapis, maks=maks, polos=polos)
    def __getattr__(s, n): return getattr(s.__dict__["K_"], n)
    def __setattr__(s, n, q): setattr(s.K_, n, q)
    def lapis(s, n): return s.K_.lapis(s.tetap or n)
    def catat(s, *a, **k): pass
    def _w(s, w): return min(w, s.maks) if w and s.maks else w
    def poli(s, p, w=None, c="#000", isi=None, tutup=True, pola=None, ujung=None):
        p = [(float(a), float(b)) for a, b in p]; w = s._w(w); isi = None if s.polos else isi
        if len(p) < 2: return
        l = LineString(p + p[:1] if tutup else p)
        if s.p.contains(l): return s.K_.poli(p, w, c, isi, tutup, pola, ujung)
        if not s.p.intersects(l) and not (isi and len(p) > 2): return
        if isi and len(p) > 2:
            for q in bagian(Polygon(p).buffer(0).intersection(s.g)): s.K_.bidang(loops(q), isi)
        if w:
            k = l.intersection(s.g); k = linemerge(k) if k.geom_type == "MultiLineString" else k
            for q in garisan(k): s.K_.poli(q, w, c, None, False, pola)
    def garis(s, x0, y0, x1, y1, w=.13, c="#000", pola=None): s.poli([(x0, y0), (x1, y1)], w, c, None, False, pola)
    def kotak(s, x0, y0, x1, y1, w=None, c="#000", isi=None, **o): s.poli([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], w, c, isi, **o)
    def bidang(s, loops_, isi=None, w=None, c="#000"):
        isi = None if s.polos else isi
        if isi and loops_:
            for q in bagian(Polygon(loops_[0], loops_[1:]).buffer(0).intersection(s.g)): s.K_.bidang(loops(q), isi)
        for l in loops_ if w else (): s.poli(l, w, c)
    def bulat(s, x, y, r, w=None, c="#000", isi=None, pola=None):
        if s.p.contains(Point(x, y).buffer(r)): return s.K_.bulat(x, y, r, s._w(w), c, None if s.polos else isi, pola)
        s.poli([(x + r * math.cos(i * math.pi / 24), y + r * math.sin(i * math.pi / 24)) for i in range(48)], w, c, isi)
    def busur(s, x, y, r, a0, a1, w=.13, c="#000", pola=None):
        n = max(4, math.ceil(abs(a1 - a0) / 4)); s.poli([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w, c, None, False, pola)
    def banyak(s, g, w=.09, c="#000"):
        o = []
        for a, b, x, y in g:
            l = LineString([(a, b), (x, y)])
            if s.p.contains(l): o.append((a, b, x, y))
            elif s.p.intersects(l): o += [(*q[0], *q[-1]) for q in garisan(l.intersection(s.g))]
        if o: s.K_.banyak(o, s._w(w), c)
    def titik(s, p, r=.1, c="#777"): s.K_.titik([q for q in p if s.p.contains(Point(q))], r, c)
    def teks(s, t, x, y, *a, **k):
        if s.p.contains(Point(x, y)): s.K_.teks(t, x, y, *a, **k)


def saring(v, g, lapis=None, maks=None, polos=False):
    """pandangan yang cuma gambar di dalam bentuk g (mm asli). Pakai buat benda di balik irisan: q = saring(v, bentuk yang keliatan), terus S.pohon_samping(q, ...)"""
    (x0, y0), (ax, ay), (bx, by) = v.T(0, 0), v.T(1000, 0), v.T(0, 1000); q = copy.copy(v)
    q.K = Saring(v.K, affine_transform(g, [(ax - x0) / 1000, (bx - x0) / 1000, (ay - y0) / 1000, (by - y0) / 1000, x0, y0]), lapis, maks, polos); return q


# ================================================================== bukaan dari depan
def tanda_buka(v, x0, z0, x1, z1, jenis, ke=1, c="#6b6b6b"):
    """cara bukanya daun dilihat dari depan. ayun: ujung segitiga di sisi engsel (ke 1 kanan, -1 kiri). jungkit: engsel di atas. geser: panah, ke 0 dua arah. mati: tanpa tanda"""
    o = dict(c=c, tutup=False, pola="halus"); m = (z0 + z1) / 2; w = G["arsir"]
    with v.K.lapis("SANITAIR"), v.K.tag("tanda buka"):
        if jenis == "ayun": a, b = (x0, x1) if ke > 0 else (x1, x0); v.poli([(a, z0), (b, m), (a, z1)], w, **o)
        elif jenis == "jungkit": v.poli([(x0, z0), ((x0 + x1) / 2, z1), (x1, z0)], w, **o)
        elif jenis == "geser":
            l = min((x1 - x0) * .62, 520) / 2; a, b = (x0 + x1) / 2 - l, (x0 + x1) / 2 + l; h = min(l * .35, 60); v.garis(a, m, b, m, G["bantu"], c=c)
            if ke >= 0: v.poli([(b - h * 1.6, m + h), (b, m), (b - h * 1.6, m - h)], G["bantu"], c=c, tutup=False)
            if ke <= 0: v.poli([(a + h * 1.6, m + h), (a, m), (a + h * 1.6, m - h)], G["bantu"], c=c, tutup=False)


def pintu_depan(v, x0, z0, x1, z1, ke=1, atas=None, kusen=50, isi="#f8f6f1", c="#8a8a8a", gagang=1000, papan=0):
    """pintu dilihat dari depan: kusen, daun, panel di atasnya sampai `atas`, tanda buka, gagang di seberang engsel. ke = 1 engselnya di kanan, -1 di kiri. papan = lebar papan kayu tegak"""
    a = atas or z1; k = kusen; w = G["bantu"]
    with v.K.lapis("SANITAIR"), v.K.tag("pintu depan"):
        v.kotak(x0, z0, x1, a, w, c=c, isi="#fff"); v.kotak(x0 + k, z0, x1 - k, z1 - k, w, c=c, isi=isi)
        if a - z1 > 60: v.kotak(x0 + k, z1, x1 - k, a - k * .5, w, c=c, isi=isi)
        if papan: v.banyak([(x, z0, x, a) for x in [x0 + k + papan * i for i in range(1, int((x1 - x0 - 2 * k) / papan) + 1)] if x < x1 - k - 5], G["arsir"], c=c)
        g = (x0 + k + 65) if ke > 0 else (x1 - k - 65); v.kotak(g - 18, z0 + gagang - 90, g + 18, z0 + gagang + 90, w, c=c, isi="#fff"); v.kotak(g - 8, z0 + gagang - 9, g + (1 if ke > 0 else -1) * 118, z0 + gagang + 9, w, c=c, isi="#fff")
    tanda_buka(v, x0 + k, z0, x1 - k, z1 - k, "ayun", ke, c)


# ================================================================== isi ruang dari samping: paling pucat
def _pc(): return dict(c=W["pucat"], isi=W["isi_pucat"])


def lemari_depan(v, x0, z0, x1, z1, daun=470, kaki=0, ambang=(), nama="perabot"):
    """lemari: badan, garis daun, gagang kecil. ambang = tinggi garis mendatar (laci, daun atas)"""
    n = max(1, round((x1 - x0) / daun)) if daun else 1; h = G["bantu"]; j = (x1 - x0) / n
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        v.kotak(x0, z0, x1, z1, h, **_pc())
        if kaki: v.garis(x0, z0 + kaki, x1, z0 + kaki, h, c=W["pucat"])
        for i in range(1, n): v.garis(x0 + i * j, z0 + kaki, x0 + i * j, z1, h, c=W["pucat"])
        for z in ambang: v.garis(x0, z, x1, z, h, c=W["pucat"])
        Z = [z0 + kaki, *sorted(ambang), z1]
        for a, b in zip(Z, Z[1:]) if daun else ():
            for i in range(n):
                g = x0 + (i + (.86 if i % 2 == 0 and n > 1 else .14)) * j; m = min(max((a + b) / 2, a + 60), b - 60); v.garis(g, m - 60, g, m + 60, h, c=W["pucat"])


def rak_depan(v, x0, z0, x1, z1, ambal=(), nama="perabot"):
    """rak terbuka: badan dan ambalan"""
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        v.kotak(x0, z0, x1, z1, G["bantu"], **_pc())
        for z in ambal: v.garis(x0, z, x1, z, G["bantu"], c=W["pucat"]); v.garis(x0, z + 18, x1, z + 18, G["arsir"], c=W["pucat"])


def meja_depan(v, x0, z0, x1, z1, t=40, kaki=45, nama="perabot"):
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        for a in (x0 + 20, x1 - 20 - kaki): v.kotak(a, z0, a + kaki, z1 - t, G["bantu"], **_pc())
        v.kotak(x0, z1 - t, x1, z1, G["bantu"], **_pc())


def ranjang_samping(v, x0, x1, z, kepala=-1, t=430, sandaran=900, nama="perabot"):
    """ranjang dari sisi panjangnya. kepala = -1 di kiri, 1 di kanan"""
    f = (lambda s: x0 + s) if kepala < 0 else (lambda s: x1 - s); L = x1 - x0; h = G["bantu"]; b = z + t * .45
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        if sandaran: v.kotak(f(0), z, f(60), z + sandaran, h, **_pc())
        v.kotak(f(60), z + 40, f(L), b, h, **_pc()); v.kbulat(f(60), b, f(L), z + t, 40, h, **_pc()); v.kbulat(f(100), z + t, f(520), z + t + 110, 50, h, **_pc())
        v.kurva([(f(L * .42), z + t), (f(L * .44), z + t - 90), (f(L * .42), b)], h, tutup=False, c=W["pucat"])


def ranjang_depan(v, x0, x1, z, t=430, sandaran=900, bantal=2, nama="perabot"):
    """ranjang dari ujung kaki atau kepala"""
    h = G["bantu"]; b = z + t * .45
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        if sandaran: v.kotak(x0, z, x1, z + sandaran, h, **_pc())
        l = (x1 - x0 - 120) / bantal
        for i in range(bantal): v.kbulat(x0 + 60 + i * l + 30, z + t - 20, x0 + 60 + (i + 1) * l - 30, z + t + 130, 50, h, **_pc())
        v.kotak(x0 + 20, z + 40, x1 - 20, b, h, **_pc()); v.kbulat(x0 + 10, b, x1 - 10, z + t, 40, h, **_pc())


def kulkas_depan(v, x0, z0, x1, z1, nama="perabot"):
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        m = (x0 + x1) / 2; b = z0 + (z1 - z0) * .4; v.kbulat(x0, z0, x1, z1, 20, G["bantu"], **_pc()); v.garis(x0, b, x1, b, G["bantu"], c=W["pucat"]); v.garis(m, b, m, z1, G["bantu"], c=W["pucat"])
        for s in (-1, 1): v.garis(m + s * 45, b + 180, m + s * 45, z1 - 250, G["bantu"], c=W["pucat"])
        v.garis(x0 + 120, b - 70, x1 - 120, b - 70, G["bantu"], c=W["pucat"])


def mesin_cuci_depan(v, x0, z0, x1, z1, depan=True, nama="perabot"):
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        v.kbulat(x0, z0, x1, z1, 20, G["bantu"], **_pc()); v.garis(x0, z1 - 110, x1, z1 - 110, G["bantu"], c=W["pucat"])
        if depan: r = (x1 - x0) * .32; v.bulat((x0 + x1) / 2, (z0 + z1 - 110) / 2, r, G["bantu"], **_pc()); v.bulat((x0 + x1) / 2, (z0 + z1 - 110) / 2, r * .72, G["arsir"], c=W["pucat"])


def dapur_depan(v, x0, z0, x1, z1, daun=600, atas=None, meja=40, bak=None, kompor=None, nama="perabot"):
    """meja dapur dari depan: lemari bawah, daun meja, bak cuci, kompor, dan lemari atas (z0, z1)"""
    lemari_depan(v, x0, z0, x1, z1 - meja, daun, kaki=100, nama=nama)
    if atas: lemari_depan(v, x0, atas[0], x1, atas[1], daun, nama=nama)
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        v.kotak(x0 - 10, z1 - meja, x1 + 10, z1, G["bantu"], **_pc())
        if bak: v.kurva([(bak, z1), (bak, z1 + 260), (bak + 60, z1 + 330), (bak + 150, z1 + 300), (bak + 160, z1 + 230)], G["bantu"], tutup=False, c=W["pucat"])
        if kompor: v.kotak(kompor - 330, z1, kompor + 330, z1 + 35, G["bantu"], **_pc())


def toren_depan(v, x0, z0, x1, z1, isi="#f6f6f3", c="#9a9a9a"):
    """tangki air bulat dari samping: badan berusuk, bahu miring, tutup"""
    w, h = x1 - x0, z1 - z0; zb = z0 + h * .84
    with v.K.lapis("PERABOT"), v.K.tag("perabot"):
        v.poli([(x0, z0), (x1, z0), (x1, zb), (x0 + w * .66, z0 + h * .95), (x0 + w * .34, z0 + h * .95), (x0, zb)], G["bantu"], c=c, isi=isi); v.kotak(x0 + w * .34, z0 + h * .95, x0 + w * .66, z1, G["bantu"], c=c, isi=isi)
        for k in range(1, 7): v.garis(x0, z0 + (zb - z0) * k / 6, x1, z0 + (zb - z0) * k / 6, G["arsir"], c=c)


def ac_luar(v, x0, z0, x1, z1, nama="perabot"):
    """unit AC luar dari depan"""
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        r = min(x1 - x0, z1 - z0) * .38; v.kotak(x0, z0, x1, z1, G["bantu"], **_pc()); cx = x0 + (x1 - x0) * .4; m = (z0 + z1) / 2; v.bulat(cx, m, r, G["bantu"], c=W["pucat"]); v.bulat(cx, m, r * .3, G["arsir"], c=W["pucat"])
        v.banyak([(x1 - (x1 - x0) * .16, z0 + 60 + i * 40, x1 - 40, z0 + 60 + i * 40) for i in range(int((z1 - z0 - 100) / 40))], G["arsir"], c=W["pucat"])


def mobil_depan(v, x, z, l=1750, t=1640, nama="perabot"):
    """mobil dari depan. x = tengah"""
    a = l / 2; P = lambda q: [(x + s * a, z + h) for s, h in q + [(-s, h) for s, h in q[::-1]]]; o = dict(c=W["pucat"])
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        for s in (-1, 1): v.kbulat(x + s * a * .64, z, x + s * a * .95, z + 420, 60, G["bantu"], isi="#e4e4e4", **o); v.kbulat(x + s * a * .98, z + 980, x + s * a * 1.12, z + 1110, 40, G["bantu"], isi="#f1f1f1", **o)
        v.kurva(P([(.0, 210), (.75, 210), (.98, 330), (1.0, 640), (.96, 930), (.86, 1130), (.7, 1540), (.4, t)]), G["bantu"], **_pc()); v.kurva(P([(.0, 1110), (.76, 1120), (.63, 1490), (.3, 1545)]), G["arsir"], isi="#eef3f6", **o)
        v.kurva(P([(.0, 1000), (.6, 990), (.93, 900)]), G["arsir"], tutup=False, **o)
        for s in (-1, 1): v.poli([(x + s * a * .55, z + 790), (x + s * a * .93, z + 850), (x + s * a * .9, z + 730), (x + s * a * .58, z + 710)], G["arsir"], isi="#fbf7e6", **o)
        v.kbulat(x - a * .5, z + 640, x + a * .5, z + 800, 40, G["arsir"], isi="#eaeaea", **o); v.banyak([(x - a * .46, z + h, x + a * .46, z + h) for h in (690, 740)], G["arsir"], **o); v.kotak(x - 240, z + 440, x + 240, z + 550, G["arsir"], isi="#fff", **o); v.garis(x - a * .98, z + 400, x + a * .98, z + 400, G["arsir"], **o)


def mobil_samping(v, x0, x1, z, ke=1, miring=0.0, nama="perabot"):
    """mobil dari samping, moncongnya ke arah ke (1 kanan). miring = naik per mm ke kanan, buat carport yang landai"""
    L = x1 - x0; f = lambda s, h: ((x0 + s * L) if ke > 0 else (x1 - s * L), z + h + miring * ((s if ke > 0 else 1 - s) * L)); P = lambda q: [f(a, b) for a, b in q]
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        v.kurva(P([(.012, 300), (.0, 620), (.012, 960), (.055, 1240), (.105, 1530), (.2, 1625), (.4, 1650), (.54, 1610), (.62, 1420), (.71, 1120), (.86, 1010), (.965, 860), (.995, 620), (.985, 320), (.86, 250), (.5, 235), (.14, 250)]), G["bantu"], **_pc())
        for q in ([(.1, 1120), (.135, 1480), (.24, 1545), (.335, 1555), (.335, 1120)], [(.355, 1120), (.355, 1555), (.5, 1535), (.575, 1390), (.665, 1120)]): v.kurva(P(q), G["arsir"], c=W["pucat"], isi="#eef3f6")
        v.poli(P([(.345, 1120), (.345, 330)]), G["arsir"], c=W["pucat"], tutup=False); v.poli(P([(.6, 1120), (.62, 330)]), G["arsir"], c=W["pucat"], tutup=False)
        for s in (.185, .82):
            for r, i in ((335, "#e9e9e9"), (190, "#fff")): v.bulat(*f(s, 335), r, G["bantu"], c=W["pucat"], isi=i)


def mobil_belakang(v, x, z, l=1750, t=1640, nama="perabot"):
    """mobil dari belakang. x = tengah"""
    a = l / 2; P = lambda q: [(x + s * a, z + h) for s, h in q + [(-s, h) for s, h in q[::-1]]]
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        for s in (-1, 1): v.kbulat(x + s * a * .62, z, x + s * a * .94, z + 420, 60, G["bantu"], c=W["pucat"], isi="#e4e4e4")
        v.kurva(P([(.0, 230), (.7, 230), (.97, 330), (1.0, 700), (.97, 980), (.86, 1240), (.72, 1560), (.4, t)]), G["bantu"], **_pc()); v.kurva(P([(.0, 1080), (.7, 1090), (.64, 1480), (.3, 1530)]), G["arsir"], c=W["pucat"], isi="#eef3f6")
        for s in (-1, 1): v.kbulat(x + s * a * .7, z + 760, x + s * a * .95, z + 980, 40, G["arsir"], c=W["pucat"], isi="#f3dcd8")
        v.kotak(x - 260, z + 620, x + 260, z + 740, G["arsir"], c=W["pucat"], isi="#fff"); v.garis(x - a * .97, z + 480, x + a * .97, z + 480, G["arsir"], c=W["pucat"])


def orang(v, x, z, t=1700, ke=1, isi="#d9d9d9", nama="perabot"):
    """bayangan orang buat ukuran, tanpa garis"""
    k = t / 1700; P = lambda q: [(x + ke * a * k, z + b * k) for a, b in q]
    with v.K.lapis("PERABOT"), v.K.tag(nama):
        v.kurva(P([(-75, 1640), (-20, 1705), (55, 1685), (80, 1600), (55, 1510), (-10, 1480), (-65, 1540)]), None, isi=isi)
        v.kurva(P([(-20, 1475), (95, 1440), (150, 1330), (175, 1050), (190, 800), (160, 790), (125, 1010), (115, 1130), (105, 900), (115, 640), (100, 330), (150, 60), (120, 5), (25, 5), (30, 340), (5, 700), (-30, 340), (-85, 60), (-60, 5), (-165, 5), (-150, 90), (-120, 350), (-125, 700), (-120, 900), (-125, 1130), (-160, 1000), (-185, 790), (-215, 800), (-190, 1080), (-160, 1340), (-110, 1440)]), None, isi=isi)


def pot_tanaman(v, x0, z0, x1, z1, k=0, tinggi=330, nama="pot tanaman"):
    """bak tanaman dari depan dengan tanamannya"""
    n = max(2, round((x1 - x0) / 330)); r = (x1 - x0) / n * .62
    for i in range(n): S.semak_samping(v, x0 + (i + .5) * (x1 - x0) / n, z1 - 20, r, tinggi * (.8 + .35 * ((i * 7 + k * 3) % 5) / 4), i + k)
    with v.K.lapis("PERABOT"), v.K.tag(nama): v.kotak(x0, z0, x1, z1, G["bantu"], **_pc())


# ================================================================== keterangan bernomor dan level kanan
def level_kanan(v, z, x, nama, ffl=None, sfl=None, geser_=0, ke=None):
    """level di pinggir kanan: garis dari benda ke lingkaran, tulisannya di kanan lingkaran. Pasangan S.level_potong"""
    K = v.K; y = v.Y(z); yt = y + geser_; r = 2.0; ke = ke if ke is not None else x - 14; A = S.level
    with K.lapis("NOTASI"), K.tag("level"):
        K.poli([(ke, y), (x - r - 4, yt), (x - r, yt)] if abs(geser_) > .1 else [(ke, y), (x - r, y)], G["bantu"], tutup=False); K.bulat(x, yt, r, G["sedang"], isi="#fff"); K.garis(x + r, yt, x + 19, yt, G["bantu"])
        for a in (-90, 90): K.poli([(x, yt)] + [(x + r * math.cos(math.radians(a + i * 15)), yt + r * math.sin(math.radians(a + i * 15))) for i in range(7)], None, isi="#000")
    with K.lapis("TEKS"), K.tag("level"):
        K.teks(nama, x + 3.2, yt - .8, H["label"], "bl", b=True); t = [("FFL " if sfl is not None else "") + A(ffl)] if ffl is not None else []; t += ["SFL " + A(sfl)] if sfl is not None else []
        for i, q in enumerate(t): K.teks(q, x + 3.2, yt + 1 + i * 2.7, H["ukuran"], "tl", c="#000" if i == 0 else "#555")
    K.catat("level", nama=nama, ffl=ffl, sfl=sfl)


def bola(K, x, y, no, r=1.95):
    """nomor keterangan di lingkaran"""
    with K.lapis("NOTASI"), K.tag("nomor"): K.bulat(x, y, r, G["sedang"], isi="#fff"); K.teks(str(no), x, y, H["kecil"], "cc", b=True)


def kolom_nomor(K, tx, isi, mulai=1, sisi="kanan", atas=10, bawah=280, tepi=None, h=None, jarak=1.7):
    """kolom keterangan bernomor: titik di benda, garis tunjuk, nomor di lingkaran, terus tulisannya. Urut dari atas, garisnya nggak saling silang.
    isi: (x, y, [baris, ...]) atau (x, y, [baris, ...], (bx, by)) kalau bendanya jauh: nomornya ditaruh di lingkaran bx, by dekat bendanya, tanpa garis ke kolom"""
    h = h or H["label"]; s = 1 if sisi == "kanan" else -1; r = 1.95; I = sorted(isi, key=lambda q: q[1]); T_ = [max(h * 1.45 * len(q[2]), 2 * r) + jarak for q in I]; P = []
    for q, g in zip(I, T_): P.append((max(q[1] - g / 2, P[-1][0] + P[-1][1] if P else atas), g))
    b = bawah
    for i in range(len(P) - 1, -1, -1):
        y = min(P[i][0], b - P[i][1]); P[i] = (y, P[i][1]); b = y
    for n, (q, (y0, g)) in enumerate(zip(I, P)):
        x, y, t = q[:3]; ym = y0 + g / 2; e = tepi if tepi is not None else tx - s * 12
        if len(q) > 3: nomor(K, x, y, *q[3], mulai + n)
        else:
            with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli([(x, y)] + ([(e, y)] if (e - x) * s > .5 else []) + [(tx - s * 3.6, ym), (tx, ym)], G["bantu"], "#333", tutup=False); K.bulat(x, y, .45, None, isi="#000")
        bola(K, tx + s * r, ym, mulai + n, r)
        with K.lapis("TEKS"), K.tag("tunjuk"):
            for i, k in enumerate(t): K.teks(k, tx + s * (2 * r + 1.2), ym + (i - (len(t) - 1) / 2) * h * 1.45, h, "cl" if s > 0 else "cr")
        K.catat("keterangan", teks=" ".join(t))
    return mulai + len(I)


def nomor(K, x, y, tx, ty, no, belok=None, r=1.95):
    """satu nomor keterangan: titik di benda, garis, lingkaran nomor. Tulisannya di daftar_nomor"""
    p = [(x, y)] + ([belok] if belok else []); a, b = p[-1]; d = math.hypot(tx - a, ty - b) or 1
    with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli(p + [(tx - (tx - a) / d * r, ty - (ty - b) / d * r)], G["bantu"], "#333", tutup=False); K.bulat(x, y, .45, None, isi="#000")
    bola(K, tx, ty, no, r)


def daftar_nomor(K, x, y, isi, w=90, mulai=1, judul_="KETERANGAN", h=None, jarak=1.5):
    """daftar keterangan buat nomor di gambar. isi: teks atau daftar baris. Kembali: letak bawahnya"""
    h = h or H["label"]; r = 1.95
    if judul_:
        with K.lapis("TEKS"), K.tag("daftar"): K.teks(judul_, x, y, H["sub"], "tl", b=True); y += H["sub"] + 2.6
    for n, t in enumerate(isi):
        t = t if isinstance(t, (list, tuple)) else bungkus(t, w - 2 * r - 1.4, h); g = max(2 * r, h * 1.45 * len(t)); m = y + g / 2; bola(K, x + r, m, mulai + n, r)
        with K.lapis("TEKS"), K.tag("daftar"):
            for i, q in enumerate(t): K.teks(q, x + 2 * r + 1.4, m + (i - (len(t) - 1) / 2) * h * 1.45, h, "cl")
        K.catat("keterangan", teks=" ".join(t)); y += g + jarak
    return y


def bungkus(t, w, h):
    """kalimat -> baris yang lebarnya nggak lewat w mm"""
    o = [""]
    for k in str(t).split():
        if o[-1] and lebar(o[-1] + " " + k, h) > w: o.append(k)
        else: o[-1] = (o[-1] + " " + k).strip()
    return o


def judul_lantai(K, x, y0, y1, nama, h=None):
    """nama lantai ditulis tegak di pinggir, dari level bawah ke level atasnya"""
    h = h or H["ruang"]
    with K.lapis("TEKS"), K.tag("judul lantai"): K.teks(nama, x, (y0 + y1) / 2, h, "cc", b=True, rot=90)


# ================================================================== potongan
def beton_bentuk(v, g, w=None):
    """beton dari bentuk shapely yang udah disatukan. Satu bentuk = satu garis tepi, lubangnya ikut"""
    w = w or (S.tebal_potong(v) if v.skala > 12 else .5); K = v.K; o = []
    with K.lapis("GARIS POTONG"), K.tag("beton"):
        for p in bagian(g): l = loops(p); v.bidang(l, W["beton"], w); o += l
    K.catat("beton", loops=[v.P(l) for l in o], skala=v.skala, klip=K._klip); return o


def latar_garis(v, garis, w=None, c="#a6a6a6", nama="latar"):
    """garis benda di belakang irisan: tipis dan abu"""
    with v.K.lapis("MODEL"), v.K.tag(nama): v.banyak([(*p, *q) for l in garis for p, q in zip(l, l[1:])], w or G["bantu"], c=c)


def pintu_potong(v, x0, x1, z0, z1, muka, daun=40, panel=None, f=100, h=45, isi=KAYU):
    """pintu kepotong tegak: ambang atas, daun, dan panel di atasnya. x0, x1 = muka dinding, muka = sumbu daunnya, panel = tinggi atas panel.
    Di 1:20 panelnya lengkap: dua ambang aluminium 50 selebar dinding, papan di dua muka"""
    a = z1 if panel is None else panel
    with v.K.lapis("GARIS POTONG"), v.K.tag("kusen"):
        for x in (x0, x1): v.garis(x, z0, x, a, G["bantu"])
        v.kotak(muka - daun / 2, z0 + 8, muka + daun / 2, z1 - 5, G["lihat"], isi=isi)
        if panel is not None and v.skala <= 20:
            for c in (z1, a - 50): v.kotak(x0 + 6, c, x1 - 6, c + 50, G["kusen"], isi="#fff")
            for x in (x0, x1 - 6): v.kotak(x, z1, x + 6, a, G["bantu"], isi=isi)
        elif panel is not None: v.kotak(muka - daun / 2, z1 + 5, muka + daun / 2, a, G["lihat"], isi=isi)
        else: v.kotak((x0 + x1) / 2 - f / 2, z1 - h, (x0 + x1) / 2 + f / 2, z1, G["kusen"], isi="#fff")


def geser_potong(v, x, z0, z1, f=100, h=50, rel=(-22, 22), kaca=6, turun=0):
    """pintu atau jendela geser kepotong: ambang atas bawah, daun di dua rel, rel bawah ditanam di lantai (turun)"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("kusen"):
        for a, b in ((z0 - turun, z0 - turun + h), (z1 - h, z1)): v.kotak(x - f / 2, a, x + f / 2, b, G["kusen"], isi="#fff")
        for r in rel:
            for a, b in ((z0 - turun + h, z0 - turun + h + 55), (z1 - h - 55, z1 - h)): v.kotak(x + r - 14, a, x + r + 14, b, G["lihat"], isi=BESI_ISI)
            v.kotak(x + r - kaca / 2, z0 - turun + h + 55, x + r + kaca / 2, z1 - h - 55, G["sedang"], isi=KACA_ISI)


def gerbang_potong(v, x, z0, z1, rel=200, daun=40, tinggi_rel=50, tengah=.545):
    """gerbang geser plat berlubang kepotong: rel atas selebar rel, daun rangka hollow dengan palang tengah, plat berlubang di sisi luarnya"""
    a, b = x - daun / 2, x + daun / 2; m = z0 + (z1 - z0) * tengah
    with v.K.lapis("GARIS POTONG"), v.K.tag("kusen"):
        v.kotak(x - rel / 2, z1 - tinggi_rel, x + rel / 2, z1, G["kusen"], isi="#fff"); v.kotak(x - rel / 2 + 8, z1 - tinggi_rel, x + rel / 2 - 8, z1 - 8, G["arsir"], isi=BESI_ISI)
        for c in (z0 + 12, m, z1 - tinggi_rel - 34): v.kotak(a, c, b, c + 28, G["lihat"], isi="#fff"); v.garis(a, c, b, c + 28, G["arsir"]); v.garis(a, c + 28, b, c, G["arsir"])
        v.garis(b, z0 + 12, b, z1 - tinggi_rel - 6, G["bantu"]); v.poli([(a, z0 + 12), (a, z1 - tinggi_rel - 6)], G["kusen"], pola="halus", tutup=False); v.kotak(x - 14, z0 - 14, x + 14, z0 + 12, G["sedang"], isi=BESI_ISI)


def kisi_potong(v, x0, x1, z0, z1, jarak=75, h=45, f=100, daun=8, ke=1):
    """krepyak kepotong: rangka dobel, sirip miring 45 derajat turun ke luar, jadi air hujan nggak masuk. ke = arah luar, 1 kanan, -1 kiri"""
    x = (x0 + x1) / 2; n = max(2, round((z1 - z0 - 2 * h) / jarak)); j = (z1 - z0 - 2 * h) / n
    with v.K.lapis("GARIS POTONG"), v.K.tag("kusen"):
        for s in (x0, x1): v.garis(s, z0, s, z1, G["bantu"])
        for a, b in ((z0, z0 + h), (z1 - h, z1)): v.kotak(x - f / 2, a, x + f / 2, b, G["kusen"], isi="#fff")
        for i in range(n):
            z = z0 + h + (i + .5) * j; d = min(f / 2 - 6, j * .62)
            v.poli([(x - ke * d, z + d * .8 - daun / 2), (x - ke * d, z + d * .8 + daun / 2), (x + ke * d, z - d * .8 + daun / 2), (x + ke * d, z - d * .8 - daun / 2)], G["sedang"], isi=BESI_ISI)


def kisi_depan(v, x0, z0, x1, z1, jarak=75, h=45, tiang=()):
    """krepyak dilihat dari depan: rangka dan garis sirip"""
    with v.K.lapis("SANITAIR"), v.K.tag("kusen"):
        v.kotak(x0, z0, x1, z1, G["lihat"], isi="#fff"); v.kotak(x0 + h, z0 + h, x1 - h, z1 - h, G["bantu"]); n = max(2, round((z1 - z0 - 2 * h) / jarak))
        v.banyak([(x0 + h, z0 + h + i * (z1 - z0 - 2 * h) / n, x1 - h, z0 + h + i * (z1 - z0 - 2 * h) / n) for i in range(1, n)], G["arsir"], c="#555")
        for t in tiang: v.kotak(t - h / 2, z0, t + h / 2, z1, G["bantu"], isi="#fff")


def railing_potong(v, x, z0, z1, rangka=(50, 10), kaca=8, kayu=False):
    """railing kaca kepotong: plat rangka atas bawah dan kacanya"""
    l, t = rangka
    with v.K.lapis("GARIS POTONG"), v.K.tag("railing"):
        v.kotak(x - kaca / 2, z0 + t, x + kaca / 2, z1 - t, G["sedang"], isi=KACA_ISI)
        for a in (z0, z1 - t): v.kotak(x - l / 2, a, x + l / 2, a + t, G["lihat"], isi="#444")
        if kayu: v.kotak(x - l / 2, z1, x + l / 2, z1 + 40, G["lihat"], isi=KAYU)


def railing_depan(v, x0, z0, x1, z1, tiang=(), lantai=None, t=10):
    """railing kaca dari depan: kaca diarsir, rangka atas bawah, tiang sampai lantai"""
    S.kaca_depan(v, x0, z0, x1, z1)
    with v.K.lapis("SANITAIR"), v.K.tag("railing"):
        for a in (z0, z1 - t): v.kotak(x0, a, x1, a + t, G["sedang"], isi="#777")
        for x in tiang: v.kotak(x - 5, z0 if lantai is None else lantai, x + 5, z1, G["sedang"], isi="#777")


def deck_potong(v, x0, x1, z, dudukan, papan=20, reng=40, sela=None, melintang=False, lebar_=90, nat=5, isi=KAYU):
    """decking kayu: papan di atas dudukan beton menerus, reng kayu di antaranya. dudukan = [(x0, x1, z bawah, z atas)] beton yang kepotong. sela = letak reng. melintang = papannya kepotong satu-satu"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("decking"):
        D = sorted(dudukan)
        for a, b, c, d in D: v.kotak(a, c, b, d, G["potong_kecil"], isi=W["beton"])
        for x in sela if sela is not None else [(p[1] + q[0]) / 2 for p, q in zip(D, D[1:])]: v.kotak(x - reng / 2, z - papan - reng, x + reng / 2, z - papan, G["sedang"], isi="#f7efe0")
        if melintang:
            x = x0
            while x + lebar_ <= x1 + 1: v.kotak(x, z - papan, x + lebar_, z, G["sedang"], isi=isi); x += lebar_ + nat
        else: v.kotak(x0, z - papan, x1, z, G["lihat"], isi=isi)


def dinding_serong(v, loop, bahan="hebel", plester=25):
    """dinding kepotong yang ujung atasnya miring mengikuti kasau. loop = bentuk utuhnya, sisi tegaknya diplester"""
    x0, x1 = min(q[0] for q in loop), max(q[0] for q in loop); w = S.tebal_potong(v)
    with v.K.lapis("GARIS POTONG"), v.K.tag("dinding"):
        v.poli(loop, w, isi="#fff")
        for g in bagian(Polygon(loop).intersection(box(x0 + plester, -1e5, x1 - plester, 1e5))): S.arsir_bahan(v, loops(g), bahan); v.poli(loops(g)[0], G["bantu"])


# ------------------------------------------------------------------ atap
def c_potong(v, x, z, t=75, l=35, tebal=6, balik=False, w=None):
    """profil C baja ringan kepotong melintang, x = tengah, z = sisi bawahnya"""
    s = -1 if balik else 1; a, b = x - s * l / 2, x + s * l / 2; p = [(b, z + 14), (b, z), (a, z), (a, z + t), (b, z + t), (b, z + t - 14)]
    v.poli(p, w or G["lihat"], tutup=False, c="#222")


def kuda_sejajar(v, p, q, n, tinggi=300, c=75, isi_=34, w=None, lebih=None):
    """kuda-kuda sejajar dari samping. p, q = titik di sumbu batang atas, tepat di dua tumpuannya. n ruas: batang tegak di tiap buhul, batang miring ke tengah. tinggi = antar sumbu batang atas dan bawah.
    Batang atasnya digambar atap_lipat. lebih = batang bawah lewat dari sumbu batang tegak ujung. Keluarannya fungsi tinggi sisi bawah batang bawah, buat gantungan plafon"""
    (x0, z0), (x1, z1) = p, q; L = math.hypot(x1 - x0, z1 - z0); u = ((x1 - x0) / L, (z1 - z0) / L); m = (-u[1], u[0]) if u[0] > 0 else (u[1], -u[0]); w = w or G["sedang"]
    t = lambda s, d: (x0 + u[0] * s + m[0] * d, z0 + u[1] * s + m[1] * d)
    with v.K.lapis("GARIS POTONG"), v.K.tag("struktur atap"):
        for i in range(n):
            a, b = i * L / n, (i + 1) * L / n; r, s = (t(a, 0), t(b, -tinggi)) if i < n / 2 else (t(a, -tinggi), t(b, 0)); S.batang(v, r, s, isi_, w)
        for i in range(n + 1): S.batang(v, t(i * L / n, 0), t(i * L / n, -tinggi), isi_, w)
        k = c / 2 if lebih is None else lebih; S.batang(v, t(-k, -tinggi), t(L + k, -tinggi), c, w)
    return lambda x: z0 + (x - x0) * u[1] / u[0] - (tinggi + c / 2) / abs(u[0])


def atap_lipat(v, atas, lapisan, c=75, jarak=311, awal=189, reng_=40, potong_=None, w_atas=None):
    """atap kepotong melintang nok, dilipat di tiap titik garisnya. atas = garis muka atas penutup, kiri ke kanan. lapisan dari bawah [(tebal, nama, isi)], yang pertama reng.
    Jarak reng dihitung dari titik tertinggi ke dua arah. Kasau C di bawahnya ada di balik irisan, jadi putih, dan berhenti di muka beton (potong_). Keluarannya garis atas dan garis bawah kasau"""
    K = v.K; at = [tuple(q) for q in atas]; t = sum(q[0] for q in lapisan); A0, A1 = geser(at, -t), geser(at, -t - c)
    with K.lapis("GARIS POTONG"), K.tag("struktur atap"):
        for i in range(len(at) - 1):
            g = Polygon([A0[i], A0[i + 1], A1[i + 1], A1[i]])
            for b in bagian(g if potong_ is None else g.difference(potong_)):
                if b.area > 2000: v.bidang(loops(b), "#fff", G["lihat"])
    with K.lapis("GARIS POTONG"), K.tag("atap"):
        d, bw = -t, A0
        for tb, nama, isi in lapisan: d += tb; g = geser(at, d) if abs(d) > .01 else at; v.poli(list(bw) + list(g)[::-1], G["sedang"], isi=isi); bw = g
    nok = max(range(len(at)), key=lambda i: at[i][1]); tr = lapisan[0][0]
    with K.lapis("GARIS POTONG"), K.tag("struktur atap"):
        for jalur in (A0[nok:], A0[nok::-1]):
            s, d = 0.0, awal
            for (x0, z0), (x1, z1) in zip(jalur, jalur[1:]):
                l = math.hypot(x1 - x0, z1 - z0); ux, uz = (x1 - x0) / l, (z1 - z0) / l; nx, nz = (-uz, ux) if ux > 0 else (uz, -ux)
                while d + reng_ / 2 <= s + l:
                    a = d - s - reng_ / 2; p = (x0 + ux * a, z0 + uz * a); q = (p[0] + ux * reng_, p[1] + uz * reng_); d += jarak
                    if a >= 0: v.poli([p, q, (q[0] + nx * tr, q[1] + nz * tr), (p[0] + nx * tr, p[1] + nz * tr)], G["arsir"], isi="#333")
                s += l
        v.poli(at, w_atas or G["potong"], tutup=False)
    return A0, A1


def tutup_lipatan(v, atas, i, l=170, naik=14, c="#37474f"):
    """lembar penutup di nok atau di lipatan atap: flashing ditekuk di atas genteng, selebar l ke tiap sisi"""
    g = geser([tuple(q) for q in atas], naik); p = g[i]; r = lambda q: (p[0] + (q[0] - p[0]) * l / math.dist(p, q), p[1] + (q[1] - p[1]) * l / math.dist(p, q))
    with v.K.lapis("GARIS POTONG"), v.K.tag("flashing"): v.poli([r(g[i - 1]), p, r(g[i + 1])], G["kusen"], c=c, tutup=False)


def lisplang(v, atas, ujung=0, l=200, t=30, turun=22, masuk=15):
    """papan lisplang di ujung atap, tegak lurus penutupnya. ujung = 0 kiri, -1 kanan"""
    p, q = (atas[0], atas[1]) if ujung == 0 else (atas[-1], atas[-2]); L = math.dist(p, q); u = ((p[0] - q[0]) / L, (p[1] - q[1]) / L); n = (-u[1], u[0]) if u[0] > 0 else (u[1], -u[0])
    r = lambda s, d: (p[0] + u[0] * s + n[0] * d, p[1] + u[1] * s + n[1] * d)
    with v.K.lapis("GARIS POTONG"), v.K.tag("lisplang"): v.poli([r(-masuk, -turun), r(-masuk - t, -turun), r(-masuk - t, -turun - l), r(-masuk, -turun - l)], G["lihat"], isi="#fff")


def plafon_miring(v, p, q, t=9, rangka=20, X=(), lebar_=40):
    """langit-langit miring: papan di bawah, hollow rebah di atasnya. p, q = muka bawah papan. X = letak hollow, mm mendatar"""
    L = math.dist(p, q); u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); n = (-u[1], u[0]) if u[0] > 0 else (u[1], -u[0]); r = lambda s, d: (p[0] + u[0] * s + n[0] * d, p[1] + u[1] * s + n[1] * d); kecil = v.skala >= 20
    with v.K.lapis("HATCH" if kecil else "SANITAIR"), v.K.tag("isi plafon"):
        for x in X:
            s = (x - p[0]) / u[0]; k = [r(s - lebar_ / 2, t), r(s + lebar_ / 2, t), r(s + lebar_ / 2, t + rangka), r(s - lebar_ / 2, t + rangka)]
            v.poli(k, None if kecil else G["sedang"], isi="#cfcfcf" if kecil else "#fff")
    with v.K.lapis("GARIS POTONG"), v.K.tag("papan plafon"): v.poli([p, q, r(L, t), r(0, t)], G["lihat"] if kecil else G["kusen"], isi="#fff")


def atap_searah(v, x0, x1, z, lapisan, rangka=600, mulai=None, c=75, tinggi=300, w_atas=None, X=None, isi_=34):
    """atap kepotong sejajar nok: lapisannya mendatar, rangkanya kepotong melintang tiap jarak rangka. z = garis atas rangka. lapisan dari bawah [(tebal, nama, isi)].
    tinggi = jarak sumbu batang atas ke batang bawah kuda-kuda, None buat kasau tunggal. X = [(letak, tinggi)] kalau jenisnya beda-beda di satu irisan"""
    a = z; G_ = [a]
    if X is None: n = max(1, int((x1 - x0 - 2 * (mulai or 100)) // rangka)); m = mulai if mulai is not None else (x1 - x0 - n * rangka) / 2; X = [(x0 + m + i * rangka, tinggi) for i in range(int((x1 - x0 - m) // rangka) + 1)]
    with v.K.lapis("GARIS POTONG"), v.K.tag("struktur atap"):
        for x, h in X:
            if h: v.kotak(x - isi_ / 2, z - c / 2 - h, x + isi_ / 2, z - c, G["bantu"], c="#777", isi="#fff"); c_potong(v, x, z - c - h, c)
            c_potong(v, x, z - c, c)
    with v.K.lapis("GARIS POTONG"), v.K.tag("atap"):
        for t, nama, isi in lapisan: v.kotak(x0, a, x1, a + t, G["sedang"], isi=isi); a += t; G_.append(a)
        v.garis(x0, a, x1, a, w_atas or G["potong"])
    return G_, [x for x, _ in X]


def bak_tanam(v, x0, x1, z0, z1, t=50, tanah=40, k=0, tinggi=260):
    """bak tanam kepotong: dinding tipis berplester, tanah sampai tanah mm di bawah bibirnya, tanamannya pucat"""
    n = max(1, round((x1 - x0 - 2 * t) / 420)); j = (x1 - x0 - 2 * t) / n
    for i in range(n): S.semak_samping(v, x0 + t + (i + .5) * j, z1 - tanah, j * .46, tinggi * (1 if (i + k) % 2 else .72), k + i)
    urugan(v, [S.kotak4(x0 + t, z0, x1 - t, z1 - tanah)])
    with v.K.lapis("GARIS POTONG"), v.K.tag("bak tanam"):
        for a in (x0, x1 - t): v.kotak(a, z0, a + t, z1, G["potong_kecil"], isi="#fff"); S.arsir_bahan(v, [S.kotak4(a + 8, z0, a + t - 8, z1 - 8)], "hebel")


def peluap_potong(v, x0, x1, z, d=50, ke=1, kode=None, geser_=(0, 0), lebih=60):
    """lubang peluap nembus dinding: pipa pendek dan panah ke arah luar. x0, x1 = muka dinding, z = bawah pipa"""
    c = W["air_hujan"]; a, b = (x0 - 10, x1 + lebih) if ke > 0 else (x0 - lebih, x1 + 10); K = v.K
    with K.lapis("PIPA"), K.tag("luapan"): v.kotak(a, z, b, z + d, G["lihat"], c=c, isi="#fff")
    p, q = v.T(b if ke > 0 else a, z + d / 2); s = 1 if (v.X(1) > v.X(0)) == (ke > 0) else -1
    with K.lapis("NOTASI"), K.tag("luapan"): K.garis(p, q, p + s * 3.2, q, G["lihat"], c); S.kepala_panah(K, p + s * 4.4, q, 0 if s > 0 else math.pi, 1.7, c)
    if kode:
        with K.lapis("TEKS"), K.tag("luapan"): K.teks(kode, p + s * 2 + geser_[0], q + geser_[1], H["kecil"], "cc", b=True, c=c, latar=True)


def takikan(v, x0, x1, z, za, ke=1):
    """peluap berupa takikan di muka atas balok, di balik irisan: garis putus dan panah ke arah luar"""
    c = W["air_hujan"]; K = v.K; a = x1 if ke > 0 else x0; p, q = v.T(a, (z + za) / 2); s = 1 if (v.X(1) > v.X(0)) == (ke > 0) else -1
    with K.lapis("PIPA"), K.tag("luapan"): v.poli([(x0, za), (x0, z), (x1, z), (x1, za)], G["lihat"], c=c, tutup=False, pola="halus")
    with K.lapis("NOTASI"), K.tag("luapan"): K.garis(p, q, p + s * 3.0, q, G["lihat"], c); S.kepala_panah(K, p + s * 4.2, q, 0 if s > 0 else math.pi, 1.7, c)


def panel_surya(v, p, q, t=35, naik=60, kaki=None):
    """panel surya dari samping: rangka, sel, dan kaki ke atap"""
    (x0, z0), (x1, z1) = p, q; L = math.hypot(x1 - x0, z1 - z0); u = ((x1 - x0) / L, (z1 - z0) / L); n = (-u[1], u[0]); r = lambda s, d: (x0 + u[0] * s + n[0] * d, z0 + u[1] * s + n[1] * d)
    with v.K.lapis("SANITAIR"), v.K.tag("panel surya"):
        for s in kaki or (L * .2, L * .8): v.poli([r(s - 15, 0), r(s + 15, 0), r(s + 15, naik), r(s - 15, naik)], G["bantu"], isi="#fff")
        v.poli([r(0, naik), r(L, naik), r(L, naik + t), r(0, naik + t)], G["sedang"], isi="#cfd8dc"); v.poli([r(0, naik + t * .7), r(L, naik + t * .7)], G["arsir"], tutup=False)


def flashing(v, x, z, ke=1, naik=150, datar=100):
    """flashing galvalum di sudut atap dan dinding: naik di dinding, nempel di atas atap"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("flashing"): v.poli([(x + ke * 4, z + naik), (x + ke * 4, z + 8), (x + ke * datar, z + 8)], G["kusen"], c="#37474f", tutup=False); v.poli([(x, z + naik), (x + ke * 16, z + naik - 4), (x, z + naik - 22)], None, isi="#37474f")


def skylight_potong(v, x0, x1, z, hollow_=50, lembar=3, X=None, miring=0, kaki=50):
    """atap tembus cahaya kepotong: hollow di atas dinding, lembar polycarbonate, sealant di dua tepinya. miring = beda tinggi kiri ke kanan"""
    X = X or (x0 + kaki, x1 - kaki); f = lambda x: z + miring * (x - x0) / (x1 - x0)
    with v.K.lapis("GARIS POTONG"), v.K.tag("skylight"):
        for x in X: v.kotak(x - hollow_ / 2, f(x), x + hollow_ / 2, f(x) + hollow_, G["lihat"], isi="#fff"); v.kotak(x - hollow_ / 2 + 6, f(x) + 6, x + hollow_ / 2 - 6, f(x) + hollow_ - 6, G["arsir"])
        v.poli([(x0, f(x0) + hollow_), (x1, f(x1) + hollow_)], G["potong"], c="#2f7ea8", tutup=False)
    return f


# ------------------------------------------------------------------ tanda
def beda_tinggi(v, x, z0, z1, d=2.2, sisi="kanan"):
    """beda tinggi lantai di potongan: garis ukur pendek dengan angkanya"""
    K = v.K; a = v.X(x); y0, y1 = sorted((v.Y(z0), v.Y(z1))); s = 1 if sisi == "kanan" else -1
    with K.lapis("DIMENSI"), K.tag("beda tinggi"):
        K.garis(a, y0 - 1.2, a, y1 + 1.2, G["bantu"])
        for y in (y0, y1): K.garis(a - .7, y + .7, a + .7, y - .7, G["sedang"])
    with K.lapis("TEKS"), K.tag("beda tinggi"):
        if sisi == "atas": K.teks("%d" % round(abs(z1 - z0)), a, y0 - 1.5 - H["kecil"] / 2, H["kecil"], "cc", latar=True)
        else: K.teks("%d" % round(abs(z1 - z0)), a + s * 1.0, (y0 + y1) / 2, H["kecil"], "cl" if s > 0 else "cr", latar=True)


def batas_tanah(v, x0, x1, z0, z1, sisi):
    """tepi tanah yang diterusin ke luar gambar"""
    S.garis_putus(v.K, v.X(x0 if sisi == "kiri" else x1), v.Y(z1) - 1, v.X(x0 if sisi == "kiri" else x1), v.Y(z0) + 1)


def rumput(v, P, t=55, jarak=70):
    """rumput di atas garis tanah: helai pendek, P = garis mukanya kiri ke kanan"""
    g = []; n = 0
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        x = x0 + jarak / 2
        while x < x1: z = z0 + (z1 - z0) * (x - x0) / (x1 - x0); g += [(x + d, z, x + d * 2.2, z + t * (1.15 if d == 0 else .8) * (.8 + .4 * ((n * 7) % 5) / 4)) for d in (-14, 0, 14)]; x += jarak * (.8 + .5 * ((n * 3) % 4) / 3); n += 1
    with v.K.lapis("LANSKAP"), v.K.tag("rumput"): v.banyak(g, G["arsir"], c="#8fb07a")


# ================================================================== arsir bahan di tampak. g = bentuk bidang yang keliatan (mm). Garisnya .09 dan pucat, soalnya yang harus kebaca duluan itu tepi bidangnya
def garis_isi(v, g, L, c, w=None):
    """garis L = [(x0, z0, x1, z1)] dipotong bentuk g"""
    q = MultiLineString([[(a, b), (d, e)] for a, b, d, e in L]).intersection(g) if L else None; v.banyak([(*s, *t) for l in garisan(q) for s, t in zip(l, l[1:])], w or G["arsir"], c=c)


def kotak_isi(v, g, K_, isi):
    """kotak kecil K_ = [(x0, z0, x1, z1)] dipotong bentuk g, tanpa garis"""
    p = prep(g)
    for k in K_:
        b = box(*k)
        if p.contains(b): v.kotak(*k, None, isi=isi)
        elif p.intersects(b):
            for q in bagian(b.intersection(g)): v.bidang(loops(q), isi)


def pola_bata(v, g, z0=0, baris=70, lebar_=230, c="#bd9583"):
    """bata tempel: nat datar tiap baris, nat tegak selang-seling setengah bata"""
    x0, a, x1, b = g.bounds; i0, i1 = math.floor((a - z0) / baris), math.ceil((b - z0) / baris); L = [(x0, z0 + i * baris, x1, z0 + i * baris) for i in range(i0, i1 + 1)]
    for i in range(i0, i1): L += [((j + .5 * (i % 2)) * lebar_, z0 + i * baris, (j + .5 * (i % 2)) * lebar_, z0 + (i + 1) * baris) for j in range(math.floor(x0 / lebar_) - 1, math.ceil(x1 / lebar_) + 1)]
    garis_isi(v, g, L, c)


def pola_genteng(v, g, z0=0, baris=113, lebar_=333, c="#9ba0a6", tua="#c9ccd1", x0_=0):
    """genteng bitumen: baris datar, sambungan tegak digeser tiap baris, sebagian lembar lebih tua. baris = jarak antar baris di gambar (udah dikali sinus kemiringan)"""
    x0, a, x1, b = g.bounds; i0, i1 = math.floor((a - z0) / baris), math.ceil((b - z0) / baris); L = [(x0, z0 + i * baris, x1, z0 + i * baris) for i in range(i0, i1 + 1)]; K_ = []
    for i in range(i0, i1):
        s = (.5 * (i % 2) + .3 * S.acak(i, 5)) * lebar_
        for j in range(math.floor((x0 - x0_) / lebar_) - 2, math.ceil((x1 - x0_) / lebar_) + 1):
            x = x0_ + j * lebar_ + s; L.append((x, z0 + i * baris, x, z0 + (i + 1) * baris))
            if S.acak(i, j, 3) > .78: K_.append((x, z0 + i * baris, x + lebar_, z0 + (i + 1) * baris))
    if tua: kotak_isi(v, g, K_, tua)
    garis_isi(v, g, L, c)


def pola_roster(v, g, x0=0, z0=0, modul=200, tepi=20, c="#a9714f", tua="#b9835f"):
    """roster nako dari depan: kotak per modul, bingkai dalamnya, dan bagian atas lubang yang gelap"""
    a, b, d, e = g.bounds; I = range(math.floor((a - x0) / modul), math.ceil((d - x0) / modul)); J = range(math.floor((b - z0) / modul), math.ceil((e - z0) / modul)); k = tepi
    kotak_isi(v, g, [(x0 + i * modul + k, z0 + (j + 1) * modul - k - .2 * modul, x0 + (i + 1) * modul - k, z0 + (j + 1) * modul - k) for i in I for j in J], tua)
    garis_isi(v, g, [q for i in I for j in J for p in [(x0 + i * modul + k, z0 + j * modul + k, x0 + (i + 1) * modul - k, z0 + (j + 1) * modul - k)] for q in ((p[0], p[1], p[2], p[1]), (p[2], p[1], p[2], p[3]), (p[2], p[3], p[0], p[3]), (p[0], p[3], p[0], p[1]))], c)
    garis_isi(v, g, [(x0 + i * modul, b, x0 + i * modul, e) for i in I] + [(a, z0 + j * modul, d, z0 + j * modul) for j in J], c, G["bantu"])


def pola_aci(v, g, jarak=2.1, c="#a4a4a0"):
    """aci ekspos: bintik jarang"""
    for q in bagian(g): v.K.titik(S.tebar([v.P(l) for l in loops(q)], jarak), .09, c)


def pola_papan(v, g, lebar_=120, tegak=True, c="#b59b73", mulai=0):
    a, b, d, e = g.bounds; n0, n1 = (a, d) if tegak else (b, e); N_ = [mulai + i * lebar_ for i in range(math.ceil((n0 - mulai) / lebar_), math.floor((n1 - mulai) / lebar_) + 1)]
    garis_isi(v, g, [(x, b, x, e) if tegak else (a, x, d, x) for x in N_], c)


def pola_lubang(v, g, jarak=1.15, c="#8d9093"):
    """plat berlubang: titik berbaris selang-seling, jarak mm kertas"""
    s = jarak * v.skala; a, b, d, e = g.bounds; p = prep(g.buffer(-s * .35)); P = [(a + (i + .5 * (j % 2)) * s, b + (j + .5) * s * .87) for j in range(int((e - b) / s / .87) + 1) for i in range(int((d - a) / s) + 1)]
    v.K.titik([v.T(*q) for q in P if p.contains(Point(*q))], .13, c)


def pola_kasa(v, g, jarak=.75, c="#8f979b"):
    """kasa nyamuk: silang rapat"""
    for q in bagian(g): v.arsir(loops(q), 45, jarak, c=c); v.arsir(loops(q), -45, jarak, c=c)


def kode_bidang(K, x, y, kode, r=1.0):
    """kode finishing di atas bidang tampak: segitiga tegak dengan kodenya di dalam. (x, y) = tengahnya di kertas. Kode selain W ikut S.kode_bahan"""
    if kode[0] != "W": return S.kode_bahan(K, x, y, kode)
    a, b, h = 4.0 * r, 2.8 * r, 6.7 * r
    with K.lapis("NOTASI"), K.tag("kode bahan:" + kode): K.poli([(x, y + b - h), (x + a, y + b), (x - a, y + b)], G["sedang"], isi="#fff"); K.teks(kode, x, y + b - 1.5, H["kecil"], "cc", b=True)


def pohon_muka(v, x, z, tinggi, lebar_, k=0, c="#7d9f5c", muda="#b4cb9b", batang="#9c8a68"):
    """pohon di depan muka bangunan: garisnya aja, tajuknya satu bentuk, jadi bidang di baliknya tetap kebaca"""
    t, l = tinggi, lebar_; q = S.acak
    def gumpal(cx, cz, rx, rz, n, s): return unary_union([affine_transform(Point(0, 0).buffer(1, 24), [rx * .86, 0, 0, rz * .86, cx, cz])] + [Point(cx + rx * .8 * math.cos(2 * math.pi * (i + .3 * q(i, k, s)) / n), cz + rz * .8 * math.sin(2 * math.pi * (i + .3 * q(i, k, s)) / n)).buffer(min(rx, rz) * (.3 + .12 * q(i, s, k)), 8) for i in range(n)])
    B = [gumpal(x - l * .2, z + t * .66, l * .3, t * .12, 9, 1), gumpal(x + l * .22, z + t * .7, l * .28, t * .12, 9, 2), gumpal(x, z + t * .85, l * .34, t * .14, 10, 3)]; U = unary_union(B)
    with v.K.lapis("LANSKAP"), v.K.tag("pohon"):
        for a in (-1, 1): v.poli([(x + a * 34, z), (x + a * 20, z + t * .5), (x + a * l * .16, z + t * .64)], G["bantu"], c=batang, tutup=False)
        v.poli([(x - l * .09, z + t * .62), (x, z + t * .53), (x + l * .09, z + t * .62)], G["bantu"], c=batang, tutup=False)
        for b in B:
            for r in garisan(b.exterior.intersection(U.buffer(-4))): v.poli(list(r.coords) if hasattr(r, "coords") else r, G["arsir"], c=muda, tutup=False)
        for p in bagian(U): v.poli(list(p.exterior.coords), G["bantu"], c=c)


# ================================================================== tanah di bawah lantai
def urugan(v, loops_):
    """tanah urug dipadatkan: isian muda, garis tegak pendek. Beda dari tanah asli yang dianyam"""
    K = v.K; P = [v.P(l) for l in loops_]
    with K.lapis("HATCH"), K.tag("urugan"):
        v.bidang(loops_, "#faf5ea"); x0, y0, x1, y1 = batas(P); g = []; D = [Polygon(p) for p in P]; n = 0; y = y0 + .5
        while y < y1:
            x = x0 + .5 + (n % 2) * .8
            while x < x1:
                s = LineString([(x, y), (x, min(y + 1.3, y1))])
                for d in D: g += [(*a, *b) for l in garisan(s.intersection(d)) for a, b in zip(l, l[1:])]
                x += 1.6
            y += 1.75; n += 1
        K.banyak(g, G["arsir"], W["garis_tanah"])


def tiang_bor(v, x, z0, z1, d=300, balik=True, putus=None):
    """tiang bor atau strauss dari samping. balik = di balik irisan, jadi garis putus. putus = tinggi garis patah kalau diterusin ke bawah"""
    with v.K.lapis("HATCH"), v.K.tag("pondasi"):
        for s in (-d / 2, d / 2): v.garis(x + s, z0, x + s, z1, G["bantu"], c="#333", pola="halus" if balik else None)
    if putus is not None: S.garis_putus(v.K, v.X(x - d / 2) - .8, v.Y(putus), v.X(x + d / 2) + .8, v.Y(putus), 1.0)


def pile_cap(v, x0, x1, z0, z1, kerja=50, balik=True):
    """pile cap di balik irisan: garis putus, lantai kerja di bawahnya"""
    with v.K.lapis("HATCH"), v.K.tag("pondasi"):
        v.kotak(x0 - 50, z0 - kerja, x1 + 50, z0, G["bantu"], c="#555", isi=W["lantai_kerja"], pola="halus" if balik else None); v.kotak(x0, z0, x1, z1, G["bantu"], c="#333", pola="halus" if balik else None)


def kaca_belakang(v, bentuk_, arsir_=True):
    """kaca di belakang irisan atau di tampak: isian biru pucat, arsir miring tipis, tepinya tipis juga"""
    for p in bagian(bentuk_):
        l = loops(p)
        with v.K.lapis("LANTAI"), v.K.tag("kaca"):
            v.bidang(l, W["kaca"], G["arsir"], c="#9db4bf")
            if arsir_: S.arsir_bahan(v, l, "kaca")


def panggung_potong(v, x0, x1, z0, z1, jarak=600, papan=23, hollow_=40):
    """lantai panggung di dalam ruang: papan, rangka hollow, kaki. Interior, jadi semua garisnya paling tipis dan abu, tapi rangkanya kebaca"""
    c = "#6f6f6f"; n = max(1, round((x1 - x0) / jarak)); X = [x0 + hollow_ / 2 + i * (x1 - x0 - hollow_) / n for i in range(n + 1)]
    with v.K.lapis("PERABOT"), v.K.tag("panggung"):
        v.kotak(x0, z0, x1, z1, G["bantu"], c=c, isi=W["isi_pucat"]); v.garis(x0, z1 - papan, x1, z1 - papan, G["bantu"], c=c)
        for a, b in ((z1 - papan - hollow_, z1 - papan), (z0, z0 + hollow_)): v.garis(x0, a if a > z0 else b, x1, a if a > z0 else b, G["arsir"], c=c)
        for x in X: v.kotak(x - hollow_ / 2, z0, x + hollow_ / 2, z1 - papan, G["arsir"], c=c, isi="#fff")
