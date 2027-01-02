#!/usr/bin/env python3
"""simbol_basah.py: benda toilet dan dapur dengan ukuran asli gambar pabriknya, dilihat dari atas, depan, dan samping. Tanpa data proyek.

Semua fungsi menerima v (Pandang) dan mm asli. Di denah (x, y) = titik di muka dinding jadi pas as bendanya, hadap = arah ruangnya.
Di tampak dan potongan (x, z): x = as benda (dari depan) atau muka dinding (dari samping), z = lantai jadi atau tinggi titik airnya.
ke: "kanan" atau "kiri" = arah ruang dilihat dari samping, di koordinat data. Tampak yang dicermin ikut kebalik sendiri.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simbol as S
from kertas import G, H, W, halus, lebar
K4 = S.kotak4
LH, BT, SD, KS = G["lihat"], G["bantu"], G["sedang"], G["kusen"]
PUTIH = dict(isi="#fff")
_s = lambda ke: 1 if ke == "kanan" else -1


# ------------------------------------------------------------------ titik air, listrik, dan tingginya
def titik_pipa(v, x, z, sistem, r=1.05):
    """titik air atau buangan: lingkaran warna sistemnya, titik di tengah. Ukurannya tetap di kertas"""
    a, b = v.T(x, z)
    with v.K.lapis("PIPA"), v.K.tag("titik pipa"): v.K.bulat(a, b, r, KS, W[sistem], "#fff"); v.K.bulat(a, b, .36, None, isi=W[sistem])


def tulis(v, x, z, t, dx=0, dy=0, j="cc", c="#000", b=False, h=None, latar=True, tag_="nama benda", rot=0):
    """tulisan pendek di sebelah bendanya. t boleh daftar, satu isi satu baris"""
    a, d = v.T(x, z); h = h or H["kecil"]; t = t if isinstance(t, (list, tuple)) else [t]
    with v.K.lapis("TEKS"), v.K.tag(tag_):
        for i, q in enumerate(t): v.K.teks(q, a + dx, d + dy + (i - (len(t) - 1) / 2) * h * 1.5, h, j, b=b, c=c, latar=latar, rot=rot)


def kode(v, x, z, t, dx=0, dy=0, r=2.35):
    """kode produk di lingkaran kecil, warnanya hitam supaya beda dari nomor besi"""
    a, b = v.T(x, z); a += dx; b += dy
    with v.K.lapis("NOTASI"), v.K.tag("kode:" + t): v.K.bulat(a, b, r, SD, isi="#fff"); v.K.teks(t, a, b, H["kecil"], "cc", b=True)


def level_kecil(v, x, z, t, ke="atas", geser=0):
    """level di dalam potongan: segitiga kecil nempel di garisnya, angkanya di sebelahnya"""
    a, b = v.T(x, z); s = -1 if ke == "atas" else 1; h = H["kecil"]
    with v.K.lapis("NOTASI"), v.K.tag("level"): v.K.poli([(a, b), (a - .95, b + s * 1.5), (a + .95, b + s * 1.5)], None, isi="#000")
    with v.K.lapis("TEKS"), v.K.tag("level"): v.K.teks(t, a + 1.7 + geser, b + s * 1.55, h, "cl", b=True, latar=True)


def batas_kedap(v, p):
    """tinggi lapisan kedap air di balik keramik, dilihat dari depan"""
    with v.K.lapis("SANITAIR"), v.K.tag("batas kedap air"): v.poli(p, SD, c=W["kedap_air"], tutup=False, pola="as")


def kontak_depan(v, x, z, s=86):
    """stop kontak bertutup dilihat dari depan"""
    with v.K.lapis("SANITAIR"), v.K.tag("stop kontak"):
        v.kbulat(x - s / 2, z - s / 2, x + s / 2, z + s / 2, 10, LH, c=W["stop_kontak"], isi="#fff"); v.kbulat(x - s * .34, z - s * .34, x + s * .34, z + s * .34, 8, BT, c=W["stop_kontak"]); v.bulat(x, z, 7, None, isi=W["stop_kontak"])


def kontak_samping(v, x, z, ke="kanan", s=86, t=30):
    q = _s(ke)
    with v.K.lapis("SANITAIR"), v.K.tag("stop kontak"): v.kotak(x, z - s / 2, x + q * t, z + s / 2, LH, c=W["stop_kontak"], isi="#fff")


# ------------------------------------------------------------------ dilihat dari atas
def wastafel_denah(v, x, y, hadap, kiri, kanan, dalam_=522, kode="", di=None, lubang=(450, 295, 142), luar=(520, 375, 107), buang=222, kran=70, jangkau=100, oval=False):
    """wastafel di meja. kiri, kanan = tepi meja dari asnya. lubang, luar = lebar, dalam, jarak dari dinding: bibir yang kelihatan dan badan di bawah meja (putus). oval = wastafel oval yang bibirnya duduk di atas meja, jadi dua-duanya kelihatan"""
    def f(p):
        p.kotak(-kiri, 0, kanan, dalam_, LH, **PUTIH)
        if oval:
            for (a, d, m), w, c in ((luar, LH, "#ffffff"), (lubang, BT, "#fafafa")): p.poli([(a / 2 * math.cos(math.radians(q)), m + d / 2 + d / 2 * math.sin(math.radians(q))) for q in range(0, 360, 6)], w, isi=c)
        else: p.kbulat(-luar[0] / 2, luar[2], luar[0] / 2, luar[2] + luar[1], 25, BT, pola="halus"); p.kbulat(-lubang[0] / 2, lubang[2], lubang[0] / 2, lubang[2] + lubang[1], 45, LH, isi="#fafafa")
        p.bulat(0, buang, 22, BT, **PUTIH)
        p.kbulat(-11, kran, 11, kran + jangkau + 11, 5, BT, **PUTIH); p.bulat(0, kran, 21.5, LH, **PUTIH)
    return S._sanitair(v, x, y, hadap, "wastafel", kode, f, dalam_, di)


def shower_denah(v, x, y, hadap, kode="", di=None):
    """shower tiang keran campur: as tiang 82 dari dinding, lengan 420, kepala 250"""
    def f(p):
        for s in (-75, 75): p.kotak(s - 34, 0, s + 34, 14, BT, **PUTIH); p.kotak(s - 13, 14, s + 13, 60, BT, **PUTIH)
        p.kbulat(-90, 100, -52, 168, 10, BT, **PUTIH); p.kbulat(-98, 58, 98, 106, 20, LH, **PUTIH); p.kbulat(56, 96, 78, 214, 8, BT, **PUTIH); p.bulat(0, 502, 125, LH, **PUTIH); p.bulat(0, 502, 104, BT, pola="halus"); p.kbulat(-10, 72, 10, 512, 9, BT, **PUTIH)
    return S._sanitair(v, x, y, hadap, "shower", kode, f, 627, di)


def fd_denah(v, x, y, sudut, kode="FD1", s=115, tulis_=True, dx=None, dy=None, putus=False):
    """floor drain ukuran aslinya, saringan bulat. putus: letaknya di bawah meja atau lemari. Dicatat sama seperti S.fd"""
    K = v.K; X, Y = v.T(x, y)
    with K.lapis("SANITAIR"), K.tag("fd"):
        v.kbulat(x - s / 2, y - s / 2, x + s / 2, y + s / 2, 4, LH, **(dict(pola="halus") if putus else PUTIH)); v.bulat(x, y, s * .4, BT, **({} if putus else PUTIH))
        for r, n in () if putus else ((.14, 6), (.27, 12)): [v.bulat(x + s * r * math.cos(2 * math.pi * i / n), y + s * r * math.sin(2 * math.pi * i / n), s * .035, None, isi="#777") for i in range(n)]
    if tulis_:
        with K.lapis("TEKS"): K.teks(kode, X + (3.9 if dx is None else dx), Y + (0 if dy is None else dy), H["kecil"], "cc", b=True, latar=True)
    K.catat("fd", kode=kode if tulis_ else "", x=X, y=Y, mm=(x, y), sudut=sudut, jarak_sudut=math.hypot(x - sudut[0], y - sudut[1]))


def lihat_dua(v, x0, y0, x1, y1, a, b, lembar="", ujung=3.2):
    """satu garis potong dilihat ke dua arah, buat dinding yang berhadapan. (x0, y0) (x1, y1) di kertas, a dan b = (nomor, arah lihat). Cuma dua ujungnya yang digambar"""
    K = v.K; h = abs(y1 - y0) < 1e-6
    with K.lapis("NOTASI"), K.tag("garis potong"):
        for x, y, s in ((x0, y0, -1), (x1, y1, 1)):
            ex, ey = (x + s * ujung, y) if h else (x, y + s * ujung); K.garis(x, y, ex, ey, G["potong"])
            for no, arah in (a, b):
                dx, dy = S.HADAP[arah]; K.garis(ex, ey, ex + dx * 1.6, ey + dy * 1.6, KS); S.kepala_panah(K, ex + dx * 3.4, ey + dy * 3.4, math.atan2(dy, dx), 2.0); K.teks(no, ex + dx * 4.9, ey + dy * 4.9, 2.0, "cc", b=True, latar=True)
    for no, _ in (a, b): K.catat("garis potong", no=no, lembar=lembar, p=(x0, y0, x1, y1))


# ------------------------------------------------------------------ dilihat dari depan dan samping
def kran_depan(v, x, z):
    """kran meja lubang satu: badan 43, tinggi 149, mulut 88 dari meja"""
    v.kbulat(x - 21.5, z, x + 21.5, z + 125, 6, BT, **PUTIH); v.kbulat(x - 15, z + 125, x + 15, z + 149, 5, BT, **PUTIH); v.kbulat(x - 15, z + 88, x + 15, z + 110, 5, LH, **PUTIH)


def kran_samping(v, x, z, ke="kanan", jangkau=100):
    s = _s(ke); v.kbulat(x - 21.5, z, x + 21.5, z + 125, 6, BT, **PUTIH); v.poli([(x + s * a, z + b) for a, b in ((8, 90), (jangkau - 6, 88), (jangkau + 10, 88), (jangkau + 10, 108), (8, 118))], LH, **PUTIH); v.poli([(x + s * a, z + b) for a, b in ((-12, 125), (14, 125), (70, 143), (68, 150), (-12, 149))], BT, **PUTIH)


def _mangkuk_oval(v, u0, u1, z, dalam_, t, bibir):
    """mangkuk oval yang bibirnya duduk di atas meja (muka atas meja z): bibir kelihatan, badan di bawah meja putus. dalam_ dari puncak bibir"""
    m, r, d = (u0 + u1) / 2, (u1 - u0) / 2 - 22, dalam_ - bibir - t
    v.poli([(m + r * math.cos(math.radians(q)), z - t + d * math.sin(math.radians(q))) for q in range(180, 361, 9)], BT, tutup=False, pola="halus"); v.kbulat(u0, z, u1, z + bibir, bibir * .45, BT, **PUTIH)


def meja_wastafel_depan(v, x0, x1, xc, z, atas=850, bawah=150, t=30, laci=(), mangkuk=(520, 163), kran_=True, bibir=0):
    """lemari gantung, meja, dan wastafel di bawahnya (putus). atas, bawah dari lantai z. mangkuk = lebar dan dalam. bibir = tebal bibir di atas meja buat wastafel oval pasang dari atas"""
    c = dict(c=W["pucat"]); K = v.K
    with K.lapis("PERABOT"), K.tag("lemari wastafel"):
        v.kotak(x0, z + bawah, x1, z + atas - t, BT, isi=W["isi_pucat"], **c); m = (x0 + x1) / 2; v.garis(m, z + bawah, m, z + atas - t, BT, **c)
        for s in (-1, 1): v.kotak(m + s * 22 - 5, z + (bawah + atas) / 2, m + s * 22 + 5, z + (bawah + atas) / 2 + 110, BT, isi="#fff", **c)
        for q in laci: v.garis(x0, z + q, x1, z + q, BT, **c)
    with K.lapis("SANITAIR"), K.tag("sanitair:wastafel"):
        if mangkuk and not bibir: a, b = mangkuk; v.poli([(xc - a / 2, z + atas - t), (xc - a / 2 + 26, z + atas - t - (b - t) * .72), (xc - a / 2 + 62, z + atas - b), (xc + a / 2 - 62, z + atas - b), (xc + a / 2 - 26, z + atas - t - (b - t) * .72), (xc + a / 2, z + atas - t)], BT, tutup=False, pola="halus")
        v.kotak(x0, z + atas - t, x1, z + atas, LH, isi="#dedede")
        if mangkuk and bibir: _mangkuk_oval(v, xc - mangkuk[0] / 2, xc + mangkuk[0] / 2, z + atas, mangkuk[1], t, bibir)
        if kran_: kran_depan(v, xc, z + atas)


def meja_wastafel_samping(v, x, z, ke="kanan", dalam_=522, atas=850, bawah=150, t=30, badan=500, mangkuk=True, kran_=True, oval=None):
    """dari samping. oval = (jarak bibir dari dinding, dalam bibir ke depan, tinggi mangkuk, tebal bibir) buat wastafel oval pasang dari atas"""
    s = _s(ke); q = lambda P: [(x + s * a, z + b) for a, b in P]; K = v.K
    with K.lapis("PERABOT"), K.tag("lemari wastafel"): v.kotak(x, z + bawah, x + s * badan, z + atas - t, BT, c=W["pucat"], isi=W["isi_pucat"]); v.garis(x + s * (badan - 18), z + bawah, x + s * (badan - 18), z + atas - t, BT, c=W["pucat"])
    with K.lapis("SANITAIR"), K.tag("sanitair:wastafel"):
        if mangkuk and not oval: v.poli(q([(107, atas - t), (128, atas - 130), (160, atas - 163), (420, atas - 163), (462, atas - 130), (482, atas - t)]), BT, tutup=False, pola="halus")
        v.kotak(x, z + atas - t, x + s * dalam_, z + atas, LH, isi="#dedede")
        if oval: a, d, h, r = oval; _mangkuk_oval(v, *sorted((x + s * a, x + s * (a + d))), z + atas, h, t, r)
        if kran_: kran_samping(v, x + s * 70, z + atas, ke)


def cermin_depan(v, x0, z0, x1, z1):
    """cermin tempel: biru pucat, tiga garis pantulan"""
    w, h = x1 - x0, z1 - z0
    with v.K.lapis("SANITAIR"), v.K.tag("cermin"):
        v.kotak(x0, z0, x1, z1, LH, isi="#eef5f8")
        for a in (.30, .42, .50): v.garis(x0 + w * a - w * .12, z0 + h * .42, x0 + w * a + w * .16, z0 + h * .66, BT, c=W["garis_kaca"])


def shower_depan(v, x, z):
    """shower tiang dari depan, z = as keran campur. Angkur 881, puncak 1150, kepala 250 di 1017"""
    k = lambda x0, z0, x1, z1, r, w: v.kbulat(x + x0, z + z0, x + x1, z + z1, r, w, **PUTIH)
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:shower depan"):
        v.kurva([(x + a, z + b) for a, b in ((67, -70), (78, -190), (128, -262), (182, -170), (170, 60), (112, 260), (68, 352))], BT, tutup=False)
        for s in (-75, 75): v.bulat(x + s, z, 34, BT, **PUTIH)
        k(-10, 20, 10, 1150, 9, BT); k(-98, -24, 98, 24, 18, LH); k(-92, -84, -58, 12, 8, BT); k(56, -70, 78, -20, 4, BT); k(-72, 352, 84, 384, 8, BT); k(56, 392, 78, 560, 8, BT); v.bulat(x + 67, z + 600, 54, BT, **PUTIH); v.bulat(x + 67, z + 600, 40, BT, pola="halus"); v.bulat(x, z + 881, 20, BT, **PUTIH); k(-125, 1017, 125, 1031, 4, LH)


def shower_samping(v, x, z, ke="kanan"):
    """shower tiang dari samping, x = muka dinding, z = as keran campur"""
    s = _s(ke); q = lambda P: [(x + s * a, z + b) for a, b in P]; k = lambda a, b, c, d, w=BT: v.kotak(x + s * a, z + b, x + s * c, z + d, w, **PUTIH)
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:shower samping"):
        v.kurva(q([(84, 380), (44, 100), (108, -190), (150, -120), (92, -24)]), BT, tutup=False); k(74, 0, 90, 1095, LH)
        v.poli(q([(74, 1090), (80, 1130), (110, 1150), (460, 1150), (490, 1135), (502, 1100), (502, 1031), (490, 1031), (490, 1095), (478, 1125), (455, 1134), (112, 1134), (95, 1120), (90, 1090)]), LH, **PUTIH); k(377, 1017, 627, 1031, LH)
        k(0, 873, 78, 889); k(0, 861, 14, 901); k(0, -34, 16, 34, LH); k(16, -22, 106, 22, LH); k(96, -15, 207, 3, LH); v.poli(q([(66, 380), (98, 386), (124, 540), (150, 640), (118, 652), (92, 550)]), BT, **PUTIH)


def semprotan_depan(v, x, z, kran=450, gantung=620, dari=None):
    """semprotan kloset dari depan: stop kran di bawah, gantungannya di atas. dari = (x, z) stop kran cabang dua di titik air lain: selangnya ditarik dari situ, di belakang gantungan tidak ada pipa"""
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:semprotan"):
        if dari:
            a, b = dari; s = 1 if a > x else -1; v.kurva([(a - s * 12, b - 12), (a - s * 40, b - 78), (x + s * 40, z + 46), (x - s * 8, z + gantung * .45), (x, z + gantung - 26)], BT, tutup=False); v.kbulat(a - 12, b - 26, a + 12, b + 26, 4, LH, **PUTIH)
        else:
            v.kurva([(x, z + kran - 30), (x + 12, z + kran - 150), (x + 62, z + kran - 170), (x + 74, z + kran + 20), (x + 6, z + gantung - 26)], BT, tutup=False)
            v.bulat(x, z + kran, 23, LH, **PUTIH); v.kbulat(x - 10, z + kran - 40, x + 10, z + kran + 10, 4, BT, **PUTIH)
        v.kbulat(x - 24, z + gantung - 25, x + 24, z + gantung + 28, 6, LH, **PUTIH); v.kbulat(x - 15, z + gantung + 10, x + 15, z + gantung + 148, 8, LH, **PUTIH)


def semprotan_samping(v, x, z, ke="kanan", kran=450, gantung=620):
    s = _s(ke); q = lambda P: [(x + s * a, z + b) for a, b in P]
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:semprotan"):
        v.kurva(q([(36, kran - 45), (60, kran - 105), (150, kran - 100), (150, kran + 70), (38, gantung - 20)]), BT, tutup=False)
        v.kotak(x, z + kran - 23, x + s * 12, z + kran + 23, LH, **PUTIH); v.kotak(x + s * 12, z + kran - 12, x + s * 60, z + kran + 12, LH, **PUTIH); v.kbulat(x + s * 60, z + kran - 30, x + s * 82, z + kran + 30, 6, LH, **PUTIH); v.kotak(x + s * 27, z + kran - 45, x + s * 46, z + kran - 12, BT, **PUTIH)
        v.poli(q([(0, gantung - 25), (0, gantung + 28), (54, gantung + 28), (50, gantung - 10), (20, gantung - 22)]), LH, **PUTIH); v.poli(q([(26, gantung + 28), (24, gantung + 115), (4, gantung + 130), (12, gantung + 148), (62, gantung + 132), (54, gantung + 105), (50, gantung + 28)]), LH, **PUTIH)


def pemanas_depan(v, x, z, s=360):
    """pemanas air listrik kotak dari depan, z = sisi bawahnya"""
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:pemanas"): v.kbulat(x - s / 2, z, x + s / 2, z + s, 40, LH, **PUTIH); v.kbulat(x - s / 2 + 18, z + 18, x + s / 2 - 18, z + s - 18, 30, BT); v.bulat(x, z + 70, 22, BT, **PUTIH)


def pemanas_samping(v, x, z, ke="kanan", s=360, t=318):
    q = _s(ke)
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:pemanas"): v.kbulat(x, z, x + q * t, z + s, 30, LH, **PUTIH); v.garis(x + q * (t - 40), z, x + q * (t - 40), z + s, BT)


def pintu_akses_depan(v, x0, z0, x1, z1, engsel=0, sela=5, kode_=None):
    """pintu akses shaft yang daunnya dilapis keramik: nat keliling. engsel 0 = daun lepas dengan baut di empat sudut, 1 atau -1 = engsel dua di sisi x besar atau kecil, kunci putar di seberangnya"""
    with v.K.lapis("SANITAIR"), v.K.tag("pintu akses"):
        v.kotak(x0, z0, x1, z1, LH); v.kotak(x0 + sela * 2, z0 + sela * 2, x1 - sela * 2, z1 - sela * 2, BT)
        if not engsel:
            for a, b in (((x0, z0), (x1, z1)), ((x0, z1), (x1, z0))): v.garis(*a, *b, BT, c="#6b6b6b", pola="halus")
            for x in (x0 + 34, x1 - 34):
                for z in (z0 + 34, z1 - 34): v.bulat(x, z, 11, LH, **PUTIH); v.garis(x - 7, z, x + 7, z, BT)
            return
        m = (z0 + z1) / 2; e, k = (x1, x0) if engsel > 0 else (x0, x1); s = -1 if engsel > 0 else 1; v.poli([(k, z0), (e, m), (k, z1)], BT, c="#6b6b6b", tutup=False, pola="halus")
        for z in (z0 + 110, z1 - 110): v.kbulat(e + s * 3, z - 38, e + s * 19, z + 38, 4, BT, isi="#999")
        v.bulat(k - s * 42, m, 14, LH, **PUTIH); v.garis(k - s * 42 - 10, m, k - s * 42 + 10, m, BT)


def klem_kaca_depan(v, titik, s=50):
    """klem kaca shower dilihat dari depan. titik: (x, z) pusat tiap klem"""
    with v.K.lapis("SANITAIR"), v.K.tag("klem kaca"):
        for x, z in titik: v.kbulat(x - s / 2, z - s / 2, x + s / 2, z + s / 2, 4, BT, isi="#b9c1c6"); v.bulat(x, z, 7, BT, isi="#ffffff")


def kipas_potong(v, x, z, s=240, t=200, ke=None, d=100):
    """kipas buang di plafon: badannya di atas papan, kisinya di bawah. ke = arah pipa buangnya"""
    with v.K.lapis("SANITAIR"), v.K.tag("kipas buang"):
        v.kotak(x - s / 2 + 12, z, x + s / 2 - 12, z + t, LH, c=W["vent"], isi="#eef6f0"); v.kotak(x - s / 2, z - 10, x + s / 2, z, LH, c=W["vent"], isi="#fff")
        v.bulat(x, z + t * .52, t * .33, BT, c=W["vent"]); [v.busur(x + t * .16 * math.cos(math.radians(a)), z + t * .52 + t * .16 * math.sin(math.radians(a)), t * .16, a - 90, a + 90, BT, c=W["vent"]) for a in (90, 210, 330)]


def gantungan_depan(v, x, z, l=400):
    """gantungan handuk batang dari depan"""
    with v.K.lapis("SANITAIR"), v.K.tag("gantungan"):
        for s in (-1, 1): v.kbulat(x + s * l / 2 - 14, z - 22, x + s * l / 2 + 14, z + 22, 5, BT, **PUTIH)
        v.kbulat(x - l / 2, z - 8, x + l / 2, z + 8, 7, LH, **PUTIH)


def jongkok_samping(v, x0, z, ke="kanan", rim=42, w=None):
    """kloset jongkok 500 x 400 kepotong memanjang: x0 = ujung lebar (sisi lubang), z = lantai podium jadi. Bibir naik rim, badan masuk 198"""
    s = _s(ke); q = lambda P: [(x0 + s * a, z + b) for a, b in P]
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:kloset jongkok"):
        v.poli(halus(q([(40, 0), (60, -90), (120, -185), (190, -198), (262, -150), (272, -124), (232, -112), (205, -96), (220, -76), (330, -58), (430, -40), (466, 0)]), False), w or LH, **PUTIH); v.kbulat(x0, z, x0 + s * 500, z + rim, 10, w or LH, **PUTIH)


def jongkok_depan(v, x, z, rim=42, badan=True):
    """kloset jongkok dari ujungnya, x = as. badan = bagian di dalam podium, putus"""
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:kloset jongkok"):
        v.kbulat(x - 200, z, x + 200, z + rim, 10, LH, **PUTIH)
        if badan: v.poli([(x + a, z + b) for a, b in halus([(-124, 0), (-104, -80), (-60, -130), (-40, -180), (0, -198), (40, -180), (60, -130), (104, -80), (124, 0)], False)], BT, tutup=False, pola="halus")


# ------------------------------------------------------------------ besi plat dan sloof di potongan
def besi_plat(v, x0, x1, z, t=120, d=8, titik=150, mulai=70, selimut=20, bawah=True, atas=True):
    """dua lapis besi plat: batang memanjang di luar, titiknya di dalam. z = muka atas beton, titik = jarak batang yang kelihatan ujungnya"""
    P = [x0 + mulai + i * titik for i in range(int((x1 - x0 - mulai - 25) // titik) + 1)]
    if atas: S.besi(v, [(x0, z - selimut - d / 2), (x1, z - selimut - d / 2)], d); S.besi_titik(v, [(p, z - selimut - d * 1.5 - 4) for p in P], d)
    if bawah: S.besi(v, [(x0, z - t + selimut + d / 2), (x1, z - t + selimut + d / 2)], d); S.besi_titik(v, [(p, z - t + selimut + d * 1.5 + 4) for p in P], d)


def besi_balok(v, x0, z0, x1, z1, atas=2, bawah=2, d=13, ds=8, selimut=40):
    """sengkang dan batang utama balok atau sloof yang kepotong"""
    a, b, c, e = x0 + selimut, z0 + selimut, x1 - selimut, z1 - selimut; S.sengkang(v, a, b, c, e, kait=45); g = ds + d / 2; sebar = lambda n: [a + g + (c - a - 2 * g) * i / max(1, n - 1) for i in range(n)]
    S.besi_titik(v, [(p, e - g) for p in sebar(atas)] + [(p, b + g) for p in sebar(bawah)], d)


# ------------------------------------------------------------------ lantai miring di potongan
def lantai_miring(v, x0, x1, beton, za, zb, jadi=10, kedap=2, bahan="screed", ujung=None):
    """lapisan di atas beton yang permukaannya miring: kedap air, adukan atau perekat, keramik. za, zb = tinggi lantai jadi di x0 dan x1. Tebal yang berubah cuma adukannya"""
    K = v.K; b = beton + kedap; isi = {"screed": W["screed"], "perekat": "#d9d4c8"}[bahan]
    with K.lapis("HATCH"), K.tag("lantai:adukan"): v.poli([(x0, b), (x1, b), (x1, zb - jadi), (x0, za - jadi)], None, isi=isi)
    with K.lapis("GARIS POTONG"), K.tag("lantai:keramik"): v.poli([(x0, za - jadi), (x1, zb - jadi), (x1, zb), (x0, za)], BT, isi="#fff"); v.garis(x0, za, x1, zb, KS)


def petunjuk_tampak(K, x, y, arah, r=3.1):
    """lambang empat arah lihat di denah kecil: lingkaran kosong, huruf tiap arah di ujung panahnya. arah = {"atas": "A", ...}"""
    with K.lapis("NOTASI"), K.tag("garis potong"):
        for a, no in arah.items():
            dx, dy = S.HADAP[a]; K.garis(x + dx * .4, y + dy * .4, x + dx * (r - 1.2), y + dy * (r - 1.2), LH, W["sorot"]); S.kepala_panah(K, x + dx * r, y + dy * r, math.atan2(dy, dx), 1.5, W["sorot"]); K.teks(no, x + dx * (r + 1.3), y + dy * (r + 1.35), 1.7, "cc", b=True, c=W["sorot"], latar=True)


def pipa_cabang(v, ruas, tebal=None):
    """beberapa pipa yang nyambung, dilihat memanjang: percabangannya terbuka, garisnya tidak memotong di dalam. ruas: [(titik mm, diameter, sistem), ...]"""
    from shapely.geometry import LineString, Point
    t = tebal or .3 / v.k; R = [(LineString(P).buffer(d / 2, cap_style=2, join_style=1), P, d) for P, d, _ in ruas]

    def g(P, d):
        b = LineString(P).buffer(d / 2, cap_style=2, join_style=1)
        for q in (Point(P[0]), Point(P[-1])):
            if any(Q is not P and c.distance(q) < 1 for c, Q, _ in R): b = b.union(q.buffer(d / 2))      # ujung yang masuk ke pipa lain dibulatkan supaya sudutnya tertutup
        return list(b.exterior.coords)[:-1]
    for P, d, s in ruas:
        with v.K.lapis("PIPA"), v.K.tag("pipa:" + s): v.poli(g(P, d), None, isi=W[s])
    for P, d, s in ruas:
        with v.K.lapis("PIPA"), v.K.tag("pipa:" + s): v.poli(g(P, d - 2 * t), None, isi="#ffffff")


# ------------------------------------------------------------------ penahan bau floor drain, dipotong lewat asnya
KNEE_D = {2: dict(d=60.4, l=25, H=58, t=3.3, pipa=60, dalam=56.4), 3: dict(d=89.5, l=40, H=88, t=3.7, pipa=89, dalam=84)}      # knee 90 D (JIS K 6739) dan pipa PVC D: garis tengah mulut, dalam mulut, as ke mulut, tebal
INCREASER_D = {(3, 2): dict(d1=89.5, l1=40, d2=60.4, l2=25, L=90, t1=3.75, t2=3.3)}
PVC_ISI, PVC_TEPI, AIR_ISI = "#d5edf4", "#0b6e86", "#a9d8f0"


def fd_sekat(v, x, z, lonceng=True, sisipan=False):
    """isi TOTO TX1EBV1 menurut buku pasangnya: kerah leher naik 19, lonceng dari saringan turun 10 di bawah bibir kerah, airnya cuma setipis itu.
    sisipan = katup satu arah bibir 54 tinggi 35 yang duduk di kerah. x = as, z = muka atas, sama dengan S.fd_potong"""
    q = lambda P: [(x + a, z + b) for a, b in P]
    with v.K.lapis("SANITAIR"), v.K.tag("fd"):
        for s in (-1, 1):
            if lonceng: v.poli(q([(s * 28.7, -43), (s * 34, -43), (s * 42.4, -31), (s * 43.2, -24), (s * 28.7, -24)]), None, isi=AIR_ISI)
            v.poli(q([(s * 26.4, -53), (s * 28.7, -53), (s * 28.7, -24), (s * 26.4, -24)]), BT, isi="#ddd")
        if lonceng: v.poli(q([(-37, -34.5), (-37, -10), (-30, -5.5), (30, -5.5), (37, -10), (37, -34.5), (34.6, -34.5), (34.6, -11), (29.2, -7.9), (-29.2, -7.9), (-34.6, -11), (-34.6, -34.5)]), BT, isi="#8f979c")
        if sisipan:
            v.poli(q([(-18.5, -57), (-20.5, -57), (-24.5, -26), (-27, -24), (-27, -22), (-23.5, -22), (-21.5, -28)]), BT, isi="#f2b134"); v.poli(q([(18.5, -46), (20.5, -46), (24.5, -26), (27, -24), (27, -22), (23.5, -22), (21.5, -28)]), BT, isi="#f2b134")
            [v.kotak(x + s * 22.6, z + b, x + s * 26.2, z + b + 1.6, None, isi="#7a5200") for s in (-1, 1) for b in (-32, -38)]; v.poli(q([(-24, -61), (21, -45.6), (21.8, -47.8), (-23.2, -63.2)]), BT, isi="#c47f00")


def leher_angsa(v, x, z, atas, ke=1, inci=2, besar=None, lanjut=None, air=True):
    """leher angsa rakitan dari tiga knee 90 D yang mulut-mulutnya rapat, dipotong lewat asnya. x = as pipa turun, z = as pipa keluar, atas = ujung atas pipa turun, ke = 1 atau -1 arah keluarnya di koordinat data.
    besar = pipa sesudahnya lebih besar, pakai increaser. lanjut = pipa sesudahnya diteruskan sampai koordinat ini. Keluarannya letak dasar, muka air, bibir sekat, dan titik tunjuk"""
    from shapely.geometry import LineString, box
    from shapely.ops import unary_union
    q = KNEE_D[inci]; Q, l, ro, rd, r = q["H"], q["l"], q["d"] / 2 + q["t"], q["dalam"] / 2, q["pipa"] / 2; R = Q - l; z0 = z - 2 * Q; n = 12; P = lambda u, w: (x + ke * u, w)
    busur = lambda cu, cw, a, b: [(cu + R * math.cos(math.radians(a + (b - a) * i / n)), cw + R * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
    as_ = [(0, atas)] + busur(R, z0 + R, 180, 270) + busur(2 * Q - R, z0 + R, 270, 360) + busur(2 * Q + R, z - R, 180, 90) + [(3 * Q, z)]
    garis = lambda p, t: LineString([P(*k) for k in p]).buffer(t, cap_style=2, join_style=1, resolution=16)
    mulut = [garis(p, ro) for p in ([(0, z0 + R), (0, z0 + Q)], [(R, z0), (2 * Q - R, z0)], [(2 * Q, z0 + R), (2 * Q, z - R)], [(2 * Q + R, z), (3 * Q, z)])]; isi = garis(as_, rd); badan = garis(as_[1:], rd + q["t"]); luar = [garis([(0, atas), (0, z0 + R)], r), badan] + mulut; knee = P(2 * Q + R * .3, z - R * .3 + ro * .62)
    ujung = 3 * Q; tunjuk_ = None
    if besar:
        i = INCREASER_D[(besar, inci)]; a, b = i["d2"] / 2 + i["t2"], i["d1"] / 2 + i["t1"]; u1, u2, u3 = ujung + i["l2"], ujung + i["L"] - i["l1"], ujung + i["L"]; k = KNEE_D[besar]; rb = k["pipa"] / 2; rdb = k["dalam"] / 2
        from shapely.geometry import Polygon
        luar.append(Polygon([P(*p) for p in ((ujung, z - a), (u1, z - a), (u2, z - b), (u3, z - b), (u3, z + b), (u2, z + b), (u1, z + a), (ujung, z + a))])); isi = isi.union(Polygon([P(*p) for p in ((ujung - 1, z - rd), (u1, z - rd), (u2, z - rdb), (u3, z - rdb), (u3, z + rdb), (u2, z + rdb), (u1, z + rd), (ujung - 1, z + rd))])); tunjuk_ = P((u2 + u3) / 2, z - b + 1); ujung = u3
        if lanjut is not None: p = [(u2, z), (abs(lanjut - x), z)]; luar.append(garis(p, rb)); isi = isi.union(garis([(u2, z), (abs(lanjut - x) + 1, z)], rdb))
    elif lanjut is not None: p = [(3 * Q - l, z), (abs(lanjut - x), z)]; luar.append(garis(p, r)); isi = isi.union(garis([(3 * Q - l, z), (abs(lanjut - x) + 1, z)], rd))
    kulit = unary_union(luar).difference(isi.buffer(.01)); muka = z - rd; cincin = lambda g: [[list(p.exterior.coords)[:-1]] + [list(h.coords)[:-1] for h in p.interiors] for p in getattr(g, "geoms", [g]) if p.area > 1]
    with v.K.lapis("PIPA"), v.K.tag("pipa:air_bekas"):
        for p in cincin(isi): v.bidang(p, "#fff", None)
        if air:
            for p in cincin(isi.intersection(box(min(P(-ro, 0)[0], P(2 * Q + ro, 0)[0]), z0 - ro, max(P(-ro, 0)[0], P(2 * Q + ro, 0)[0]), muka))): v.bidang(p, AIR_ISI, None)
            for u in (0, 2 * Q): v.garis(*P(u - rd, muka), *P(u + rd, muka), BT, c="#1c7fa6")
        for p in cincin(kulit): v.bidang(p, PVC_ISI, BT, c=PVC_TEPI)
        for a, b in (((-ro, z0 + Q), (ro, z0 + Q)), ((Q, z0 - ro), (Q, z0 - rd)), ((Q, z0 + rd), (Q, z0 + ro)), ((2 * Q - ro, z0 + Q), (2 * Q - rd, z0 + Q)), ((2 * Q + rd, z0 + Q), (2 * Q + ro, z0 + Q))): v.garis(*P(*a), *P(*b), BT, c=PVC_TEPI) if abs(a[0] - b[0]) < 60 or abs(a[1] - b[1]) > 0 else None
    v.K.catat("leher angsa", inci=inci, tinggi_air=round(muka - (z0 + rd), 1), dasar=z0 - ro)
    return dict(dasar=z0 - ro, air=muka, sekat=z0 + rd, ujung=P(ujung, 0)[0], knee=knee, increaser=tunjuk_)


# ------------------------------------------------------------------ dapur: bak cuci, krannya, penangkap lemak, kran tembok
BAK_CUCI = dict(l=820, d=450, t=230, cekung=((27, 402), (416, 793)), y=(72, 423), buang=((241, 248), (574, 248)), lubang=((410, 38), (747, 38)))      # Valpra V-HE 8245: tepi kiri dan tepi belakang = 0. Resminya 820x450x230, letak lainnya diukur dari gambar pabriknya


def bak_cuci_denah(v, x, y, hadap, kode="", di=None, jarak=0, kran=True, putus=False):
    """bak cuci dua cekung yang bibirnya duduk di meja, lubang kran di tengah. x = tengah bak, y = muka dinding jadi, jarak = dinding ke tepi belakang bak"""
    b = BAK_CUCI; j = jarak; m = b["l"] / 2

    def f(p):
        p.kbulat(-m, j, m, j + b["d"], 15, LH, **PUTIH)
        for a, c in b["cekung"]: p.kbulat(a - m, j + b["y"][0], c - m, j + b["y"][1], 35, LH, isi="#f4f4f4")
        for a, c in b["buang"]: p.bulat(a - m, j + c, 47, BT, **PUTIH); p.bulat(a - m, j + c, 37, BT); p.bulat(a - m, j + c, 9, BT)
        for i, (a, c) in enumerate(b["lubang"]):
            if i or not kran: p.bulat(a - m, j + c, 16, BT, **PUTIH)
            else: p.kbulat(a - m - 11, j + c, a - m + 11, j + c + 196, 11, BT, **PUTIH); p.kbulat(a - m, j + c - 19, a - m + 86, j + c + 19, 6, BT, **PUTIH); p.bulat(a - m, j + c, 21, LH, **PUTIH)
    return S._sanitair(v, x, y, hadap, "bak cuci", kode, f, j + b["d"], di)


def bak_cuci_depan(v, x, z, putus=False):
    """bak cuci dilihat dari depan, x = tengah, z = muka meja. putus: di balik pintu lemari"""
    b = BAK_CUCI; q = lambda P: [(x + a - 410, z + c) for a, c in P]; o = dict(pola="halus") if putus else {}
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:bak cuci depan"):
        v.poli(q([(20, 0), (26, -204), (40, -214), (150, -222), (290, -223), (340, -218), (370, -200), (384, -168), (400, -154), (420, -154), (436, -168), (450, -200), (480, -218), (530, -223), (670, -222), (780, -214), (794, -204), (800, 0)]), BT if putus else LH, isi=None if putus else "#fff", tutup=not putus, **o)
        for a, _ in b["buang"]: v.kotak(x + a - 460, z - b["t"], x + a - 360, z - 223, BT, isi=None if putus else "#8f979c", **o)
        if not putus: v.kotak(x - 410, z, x + 410, z + 3, LH, isi="#ccc")


def bak_cuci_potong(v, x, z, ke="kanan", jarak=60):
    """bak cuci dipotong melintang lewat lubang buangnya. x = muka dinding jadi, z = muka meja jadi"""
    s = _s(ke); q = lambda P: [(x + s * (jarak + a), z + c) for a, c in P]
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:bak cuci potong"):
        v.poli(q([(72, 0), (72, -210), (78, -216), (201, -222), (295, -222), (417, -216), (423, -210), (423, 0)]), None, isi="#fff")
        for P in ([(0, 1.5), (72, 1.5), (72, -210), (78, -216), (201, -222)], [(295, -222), (417, -216), (423, -210), (423, 1.5), (450, 1.5)]): v.poli(q(P), KS, c="#111", tutup=False)
        v.poli(q([(199, -220), (211, -228), (285, -228), (297, -220)]), LH, isi="#8f979c"); v.poli(q([(214, -228), (214, -262), (228, -276), (268, -276), (282, -262), (282, -228)]), LH, **PUTIH); v.garis(*q([(228, -276)])[0], *q([(268, -276)])[0], BT)
    return q([(248, -276)])[0]


def _kran_bak(putar=25):
    """garis tepi leher kran bak cuci TOTO TX606KRS: jangkau 185, mulut 184 dari bibir, miring 25 derajat"""
    c = [math.radians(180 - i * (180 - putar) / 16) for i in range(17)]; dx, dz = math.sin(math.radians(putar)), -math.cos(math.radians(putar)); n = 35.6
    luar, dalam_ = ([(90 + r * math.cos(a), 179 + r * math.sin(a)) for a in c] for r in (101, 79)); return [(-11, 120)] + luar + [(luar[-1][0] + n * dx, luar[-1][1] + n * dz), (dalam_[-1][0] + n * dx, dalam_[-1][1] + n * dz)] + dalam_[::-1] + [(11, 120)]


def kran_dapur_samping(v, x, z, ke="kanan", bawah=True):
    """kran bak cuci dilihat dari samping leher: x = as badan, z = bibir bak, ke = arah mulutnya"""
    s = _s(ke); q = lambda P: [(x + s * a, z + c) for a, c in P]
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:kran bak cuci"):
        if bawah: v.kotak(x - 11, z - 50, x + 11, z, BT, **PUTIH); v.kotak(x - 24, z - 33, x + 24, z - 29, BT, isi="#8f979c")
        v.poli(q(_kran_bak()), LH, **PUTIH); v.kbulat(x - 21, z, x + 21, z + 127, 6, LH, **PUTIH); v.kbulat(x - 21, z + 22, x + 21, z + 127, 17, BT, **PUTIH)


def kran_dapur_depan(v, x, z, bawah=True, tuas=1):
    """kran bak cuci dilihat dari depan, tuasnya di sisi tuas (1 = x besar)"""
    q = lambda P: [(x + tuas * a, z + c) for a, c in P]
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:kran bak cuci"):
        if bawah: v.kotak(x - 11, z - 50, x + 11, z, BT, **PUTIH); v.kotak(x - 24, z - 33, x + 24, z - 29, BT, isi="#8f979c")
        v.poli(q([(21, 24), (42, 24), (45, 22), (62, 22), (67, 40), (86, 125), (82, 128), (76, 104), (62, 72), (42, 65), (21, 65)]), LH, **PUTIH); v.kbulat(x - 11, z + 90, x + 11, z + 281, 11, LH, **PUTIH); v.kotak(x - 21, z, x + 21, z + 92, LH, **PUTIH); v.garis(x - 21, z + 72, x + 21, z + 72, BT)


def penangkap_lemak_denah(v, x0, y0, buang="kanan", l=580, d=370, putus=False):
    """penangkap lemak fiberglass BIORICH GTR-52 dari atas: tutup lepas, lubang selang di sudut, sambungan buang di tengah sisi pendek. (x0, y0) = sudut koordinat terkecil"""
    o = dict(pola="halus") if putus else dict(PUTIH); s = _s(buang); e = x0 + l if s > 0 else x0; a = x0 + (l - 85 if s > 0 else 85)
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:penangkap lemak"):
        v.kotak(e, y0 + d / 2 - 30, e + s * 28, y0 + d / 2 + 30, BT, **o); v.kbulat(x0, y0, x0 + l, y0 + d, 14, LH, **o); v.kbulat(x0 + 22, y0 + 22, x0 + l - 22, y0 + d - 22, 10, BT, **({"pola": "halus"} if putus else {})); v.bulat(a, y0 + 85, 21, BT, **(o if putus else dict(isi="#555")))
        if not putus: [v.kotak(x0 + l / 2 - 45, y0 + d / 2 + q, x0 + l / 2 + 45, y0 + d / 2 + q + 14, BT, isi="#ddd") for q in (-22, 8)]


def penangkap_lemak(v, x, z, l=580, t=340, buang=None, isi="#fff", putus=False):
    """penangkap lemak dari depan (l 580) atau dari sisi pendek (l 370). x = tengah, z = alasnya. buang: "kiri" atau "kanan" = sambungan buang di sisi itu, "depan" = kelihatan dari depan"""
    h = l / 2; o = dict(pola="halus") if putus else dict(isi=isi)
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:penangkap lemak"):
        if buang in ("kiri", "kanan"): s = _s(buang); v.kotak(x + s * (h - 30), z + 188, x + s * (h + 6), z + 248, BT, **o); v.kotak(x + s * (h + 6), z + 196, x + s * (h + 28), z + 240, BT, **o)
        v.poli([(x - h + 40, z), (x + h - 40, z), (x + h - 16, z + t - 26), (x - h + 16, z + t - 26)], LH, **o)
        if not putus and l > 400: [v.garis(x + q * .93, z + 8, x + q, z + t - 34, BT) for q in (-h * .52, h * .52)]
        v.kbulat(x - h, z + t - 28, x + h, z + t - 4, 5, LH, **o); v.kotak(x - 45, z + t - 4, x + 45, z + t, BT, **o)
        if buang == "depan": v.bulat(x, z + 218, 30, BT, **PUTIH); v.bulat(x, z + 218, 21, LH, isi="#eee")
    return z + 218


def kran_tembok_samping(v, x, z, ke="kanan"):
    """kran tembok 1/2 inci Onda CLS 02: panjang 130 termasuk drat, tinggi 103. x = muka dinding jadi, z = as drat"""
    s = _s(ke); q = lambda P: [(x + s * a, z + c) for a, c in P]
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:kran tembok"):
        v.poli(q([(-14, -10), (0, -10), (0, 10), (-14, 10)]), BT, isi="#ddd"); v.poli(q([(0, -14), (13, -14), (13, 14), (0, 14)]), LH, **PUTIH)
        v.poli(q([(13, -10), (44, -11), (76, -11), (86, -14), (90, -22), (90, -30), (108, -30), (108, -16), (103, 0), (92, 9), (74, 12), (44, 12), (13, 10)]), LH, **PUTIH); v.poli(q([(91, -30), (107, -30), (106, -45), (92, -45)]), LH, isi="#ddd"); [v.garis(*q([(91.4, c)])[0], *q([(106.6, c)])[0], BT) for c in (-35, -40)]
        v.poli(q([(42, 12), (70, 12), (68, 34), (44, 34)]), LH, **PUTIH); v.poli(q([(40, 34), (70, 34), (84, 40), (114, 50), (116, 55), (112, 58), (84, 52), (62, 46), (42, 42)]), LH, **PUTIH)
