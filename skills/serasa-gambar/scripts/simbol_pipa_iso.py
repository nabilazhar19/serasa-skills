"""simbol_pipa_iso.py: benda tanam di potongan (tangki pendam, sumur resapan, tabung air hujan pertama, nampan tutup) dan isometri pipa.

Semua ukuran datang dari pemanggil. Tidak ada data proyek di sini.
"""
import math
import numpy as np
import simbol as S, simbol_pipa as X, simbol_pondasi as F
from shapely.geometry import LineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union
from kertas import G, H, W, lebar

BT, SD, LH, KS = G["bantu"], G["sedang"], G["lihat"], G["kusen"]
AIR, PLASTIK, TUTUP, LOGAM = "#d8e9f7", "#dfe5ea", "#4a5057", "#c9ced3"


def loops(g):
    """bentuk shapely jadi daftar loop, lubangnya ikut"""
    o = []
    for p in getattr(g, "geoms", [g]):
        if isinstance(p, Polygon) and p.area > 1: o += [list(p.exterior.coords)[:-1]] + [list(i.coords)[:-1] for i in p.interiors]
        elif isinstance(p, MultiPolygon): o += loops(p)
    return o


# ================================================================== tanah dan galian
def pita_tanah(v, area, kosong, muka, tebal=150, bersih=()):
    """tanah asli: arsirnya cuma selebar `tebal` di bawah muka tanah dan di sekeliling galian, supaya gambarnya tidak penuh. area, kosong = bentuk shapely, muka = titik muka tanah. bersih = bagian yang tidak diarsir karena ada angka ukuran di situ"""
    k = kosong if not isinstance(kosong, (list, tuple)) else unary_union(kosong)
    p = area.difference(k).intersection(unary_union([k.buffer(tebal, join_style=2), LineString(muka).buffer(tebal, cap_style=2)])); b = unary_union(list(bersih)) if bersih else Polygon(); S.tanah(v, loops(p.difference(b))); isian(v, p.intersection(b), W["tanah"])


def isian(v, g, isi, bahan=None, w=None, lapis="HATCH"):
    """bidang bahan lepas (pasir, koral, air) dari bentuk shapely"""
    L = loops(g)
    if not L: return
    with v.K.lapis(lapis), v.K.tag("isian"): v.bidang(L, isi, w)
    if bahan: S.arsir_bahan(v, L, bahan)


def rumput_atas(v, x0, x1, fz, jarak=1.5):
    """helai rumput pendek di atas satu muka miring"""
    n = int((x1 - x0) * v.k / jarak); g = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / max(n, 1); a, b = v.T(x, fz(x)); g += [(a, b, a - .5, b - 1.0), (a, b, a + .05, b - 1.35), (a, b, a + .55, b - .95)]
    with v.K.lapis("LANSKAP"), v.K.tag("rumput"): v.K.banyak(g, BT, W["garis_daun"])


# ================================================================== tangki pendam
def tangki_pendam(v, x, z, u, air=None, sela=()):
    """tangki plastik pendam dipotong lewat sumbunya. x = sumbu, z = alas kakinya. u: R, tinggi, r_leher, r_tutup, cincin (atas, bawah), dudukan (jari-jari muka luar, tinggi), bahu, sabuk (bawah, atas), lengkung (tinggi mulai dasar cekung), kaki (r dalam, r luar). Semua tinggi dari alas.
    air = level muka air. Kembaliannya bentuk badan luar (shapely)"""
    R, d = u["R"], u["dudukan"]; e = 1.7; dasar = [(R * (1 - i / 24), 9 + (u["lengkung"] - 9) * (1 - i / 24) ** e) for i in range(25)]
    kn = [(u["r_leher"], u["cincin"][1]), (u["r_leher"], d[1]), (d[0], d[1]), (d[0] + 3, u["bahu"] + 45), (R - 22, u["bahu"] + 22), (R - 4, u["bahu"]), (R, u["bahu"] - 25), (R, u["sabuk"][1]), (R + 10, u["sabuk"][1] - 6), (R + 10, u["sabuk"][0] + 6), (R, u["sabuk"][0])] + dasar
    q = [(x + a, z + b) for a, b in kn] + [(x - a, z + b) for a, b in kn[::-1][1:]]; badan = Polygon(q).buffer(0); dalam = badan.buffer(-8)
    f = lambda r: 9 + (u["lengkung"] - 9) * (r / R) ** e; a, b = u["kaki"]
    with v.K.lapis("SANITAIR"), v.K.tag("tangki pendam"):
        for s in (-1, 1): v.poli([(x + s * a, z), (x + s * b, z), (x + s * b, z + f(b)), (x + s * (a + b) / 2, z + f((a + b) / 2)), (x + s * (a + 35), z + f(a + 35))], SD, isi=PLASTIK)
        v.bidang(loops(badan), PLASTIK, KS); v.bidang(loops(dalam), "#fff", BT)
        if air is not None:
            m = dalam.intersection(box(x - 2 * R, z - 10, x + 2 * R, air)); v.bidang(loops(m), AIR); xs = [p[0] for p in LineString([(x - 2 * R, air), (x + 2 * R, air)]).intersection(dalam).coords]; v.garis(xs[0], air, xs[-1], air, SD, c=W["air_bersih"])
        rt, (c1, c0) = u["r_tutup"], u["cincin"]; v.poli([(x - rt, z + c0), (x + rt, z + c0), (x + rt, z + c1), (x - rt, z + c1)], SD, isi=TUTUP)
        v.poli([(x + rt * .95 * math.cos(math.pi * i / 20), z + c1 + (u["tinggi"] - c1) * math.sin(math.pi * i / 20) ** .8) for i in range(21)], SD, isi=TUTUP)
    return badan


def muka_air(v, x, z, c=None):
    """tanda muka air: segitiga terbalik dan dua garis pendek"""
    a, b = v.T(x, z); c = c or W["air_bersih"]
    with v.K.lapis("NOTASI"), v.K.tag("muka air"): v.K.poli([(a, b), (a - 1.1, b - 1.7), (a + 1.1, b - 1.7)], SD, c, isi="#fff"); v.K.garis(a - 1.5, b + .8, a + 1.5, b + .8, BT, c); v.K.garis(a - .8, b + 1.5, a + .8, b + 1.5, BT, c)


# ================================================================== sumur resapan
def buis(v, x, z0, z1, D, t, tinggi=500, rapat=2, lubang=3, d=25, arah_=True):
    """buis beton pracetak bertumpuk dipotong tengah, dari z0 (atas) ke z1 (dasar). D = garis tengah dalam, rapat = jumlah buis teratas yang dindingnya rapat, sisanya berlubang. Buis paling atas boleh dipotong. Kembaliannya level sambungan"""
    n = math.ceil((z0 - z1) / tinggi - 1e-6); Z = [z0] + [z1 + tinggi * (n - 1 - i) for i in range(n)]
    for i, (a, b) in enumerate(zip(Z, Z[1:])):
        for s in (-1, 1):
            p, q = sorted((x + s * D / 2, x + s * (D / 2 + t))); F.beton_polos(v, [S.kotak4(p, b, q, a)], KS)
            if i < rapat: continue
            for j in range(lubang):
                h = b + (a - b) * (j + .5) / lubang
                with v.K.lapis("GARIS POTONG"), v.K.tag("lubang resapan"): v.kotak(p, h - d / 2, q, h + d / 2, BT, isi="#fff")
                if arah_:
                    o = x + s * (D / 2 + t); A_, B_ = v.T(o + s * 10, h), v.T(o + s * 75, h - 18)
                    with v.K.lapis("NOTASI"), v.K.tag("arah air"): v.K.garis(*A_, *B_, SD, W["arah_air"]); X.kepala(v.K, *B_, X.arah(A_, B_), W["arah_air"], 1.3, .5)
    return Z


# ================================================================== tabung dan sambungan
def tabung(v, x0, x1, z, d, sistem="air-hujan", isi=AIR, dop_=30):
    """tabung mendatar dari pipa besar, dua ujungnya ditutup dop"""
    c = X.warna(sistem)
    with v.K.lapis("PIPA"), v.K.tag("tabung"):
        v.kotak(x0, z - d / 2, x1, z + d / 2, KS, c=c, isi=isi)
        for a, b in ((x0 - 8, x0 + dop_), (x1 - dop_, x1 + 8)): v.kotak(a, z - d / 2 - 7, b, z + d / 2 + 7, LH, c=c, isi=X.muda(c, .75))


def lubang_dinding(v, x0, x1, z, d):
    """selongsong pipa menembus dinding yang dipotong: lubangnya putih, dua garis selongsong"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("selongsong"): v.kotak(x0 - 4, z - d / 2, x1 + 4, z + d / 2, None, isi="#fff"); [v.garis(x0 - 12, z + s * d / 2, x1 + 12, z + s * d / 2, KS) for s in (-1, 1)]
    v.K.catat("selongsong", x=v.X((x0 + x1) / 2), y=v.Y(z))


def nampan(v, x0, x1, fz, t=50, p=4, tanah=W["taman"]):
    """tutup nampan berisi tanah dan rumput, dipotong: siku di dua ujung, pelat di bawah. fz(x) = muka atasnya, boleh miring"""
    atas = [(x0, fz(x0)), (x1, fz(x1))]; bawah = [(x1, fz(x1) - t), (x0, fz(x0) - t)]
    with v.K.lapis("GARIS POTONG"), v.K.tag("nampan tutup"):
        v.poli(atas + bawah, None, isi="#d9cbb0"); v.poli([atas[0], bawah[1], bawah[0], atas[1]], G["potong"], c="#30363c", tutup=False)


def karet(v, x0, x1, z, d, sistem="air-hujan"):
    """sambungan lentur di pipa mendatar: selubung karet dengan dua klem"""
    with v.K.lapis("PIPA"), v.K.tag("sambungan lentur"):
        v.kotak(x0, z - d / 2 - 6, x1, z + d / 2 + 6, SD, c="#1f2429", isi="#5b636b")
        for x in (x0 + 14, x1 - 14): v.kotak(x - 5, z - d / 2 - 9, x + 5, z + d / 2 + 9, BT, c="#1f2429", isi="#e6e8ea")


def garis_potong_belok(v, P, no, lembar, lihat, r=4.0, siku=3.2):
    """tanda potongan yang jalurnya berbelok: dua ujung berpanah, dan tiap belokan cuma digambar sikunya. P = titik jalur mm asli"""
    K = v.K; Q = [v.T(*p) for p in P]; dx, dy = S.HADAP[lihat]
    with K.lapis("NOTASI"), K.tag("garis potong"):
        for (a, b), (c, d), s in ((Q[0], Q[1], -1), (Q[-1], Q[-2], 1)):
            n = math.hypot(c - a, d - b); u, w = (c - a) / n, (d - b) / n; K.garis(a, b, a + u * 6, b + w * 6, G["potong"]); K.garis(a, b, a + dx * 4, b + dy * 4, G["kusen"]); S.kepala_panah(K, a + dx * 5.6, b + dy * 5.6, math.atan2(dy, dx), 2.2)
        for p, q, t in zip(Q, Q[1:], Q[2:]):
            for a in (p, t): n = math.hypot(a[0] - q[0], a[1] - q[1]); K.garis(*q, q[0] + (a[0] - q[0]) / n * siku, q[1] + (a[1] - q[1]) / n * siku, G["potong"])
    for (a, b), (c, d) in ((Q[0], Q[1]), (Q[-1], Q[-2])):
        n = math.hypot(c - a, d - b); x, y = a - (c - a) / n * r, b - (d - b) / n * r
        with K.lapis("NOTASI"), K.tag("garis potong"): K.bulat(x, y, r, G["lihat"], isi="#fff"); K.garis(x - r, y, x + r, y, BT)
        with K.lapis("TEKS"), K.tag("garis potong"): K.teks(no, x, y - 1.5, 2.1, "cc", b=True); K.teks(lembar, x, y + 1.5, H["kecil"] if r > 4.4 else 1.6, "cc")
    K.catat("garis potong", no=no, lembar=lembar)


# ------------------------------------------------ septic tank fiberglass bentuk kapsul, dilihat dari tiga sisi. Letak bagiannya dari gambar pabrik Biotech seri RC
KAPSUL_SISI = [(.146, 0), (.10, .02), (.062, .10), (.035, .25), (.02, .45), (.0174, .60), (.03, .727), (.048, .82), (.08, .903), (.124, .936)]
KAPSUL_ATAS = [(0, 0), (0, .25), (.012, .36), (.05, .43), (.10, .462), (.25, .49), (.5, .5)]
KAPSUL_LINTANG = [(0, 0), (.30, 0), (.40, .03), (.455, .12), (.485, .30), (.497, .50), (.50, .60), (.49, .66), (.455, .76), (.39, .85), (.31, .91), (.22, .936), (0, .936)]
KAPSUL = dict(tutup=(.3007, .7015), r=.124, sekat=(.30, .70), pipa=(.335, .735), vent=.5, tabung=.92, bibir=.60)


def _tutup_kapsul(v, x, z, t, r):
    """tutup bundar septic: cincin dan kubah tipis"""
    v.kotak(x - r, z + .936 * t, x + r, z + .960 * t, G["lihat"], isi=TUTUP); v.poli([(x - r * .94, z + .960 * t), (x - r * .6, z + .985 * t), (x, z + t), (x + r * .6, z + .985 * t), (x + r * .94, z + .960 * t)], G["lihat"], isi=TUTUP)


def septik_sisi(v, x, z, l, t, ke=1, air=None, isi="#efe6d6"):
    """septic tank kapsul dipotong memanjang. x = ujung sisi masuk, ke = 1 atau -1 arah panjangnya, z = alas, t = tinggi sampai puncak tutup, air = level muka air. Kembaliannya bentuk luar badannya (shapely)"""
    q = lambda p, h: (x + ke * p * l, z + h * t); K = v.K; g = Polygon([q(*p) for p in KAPSUL_SISI] + [q(1 - a, b) for a, b in reversed(KAPSUL_SISI)]); d = g.buffer(-9); u = KAPSUL
    with K.lapis("SANITAIR"), K.tag("septic"):
        [v.poli(p, G["potong_kecil"], isi=PLASTIK) for p in loops(g)]; [v.poli(p, G["bantu"], isi="#ffffff") for p in loops(d)]
        if air is not None: [v.poli(p, None, isi=isi) for p in loops(d.intersection(box(g.bounds[0], z, g.bounds[2], air)))]; (a, _), (b, _) = [(d.intersection(LineString([(g.bounds[0], air), (g.bounds[2], air)])).bounds[i], 0) for i in (0, 2)]; v.garis(a, air, b, air, G["bantu"], c="#5b8fb9")
        for p in u["sekat"]: a, b = q(p - .004, .01), q(p + .004, .80); v.kotak(a[0], a[1], b[0], b[1], G["bantu"], isi=PLASTIK)
        for p in u["pipa"]: a, b = q(p - .029, .127), q(p + .029, .85); v.kotak(a[0], a[1], b[0], b[1], G["sedang"], isi="#f6f6f6")
        for (a, b), (c, e) in (((.37, .165), (.69, .66)), ((.775, .146), (.95, .60))): (a, b), (c, e) = q(a, b), q(c, e); v.kotak(a, b, c, e, G["bantu"], pola="halus"); v.garis(a, b, c, e, G["bantu"], pola="halus"); v.garis(a, e, c, b, G["bantu"], pola="halus")
        a, b = q(.0, u["bibir"]), q(1, u["bibir"]); v.kotak(a[0], a[1] - 11, b[0], b[1] + 11, G["lihat"], isi=PLASTIK)
        [_tutup_kapsul(v, q(p, 0)[0], z, t, u["r"] * l) for p in u["tutup"]]; a = q(u["tabung"], .90); v.kotak(a[0] - 25, a[1], a[0] + 25, a[1] + .085 * t, G["sedang"], isi="#f6f6f6")
    return g


def septik_lintang(v, y, z, w, t, r, air=None, isi="#efe6d6"):
    """septic tank kapsul dipotong melintang lewat tengah tutupnya. y = as, z = alas, w = lebar, r = jari-jari tutup. Kembaliannya bentuk luar badannya"""
    P = [(a * w, z + b * t) for a, b in KAPSUL_LINTANG]; g = Polygon([(y + a, b) for a, b in P] + [(y - a, b) for a, b in reversed(P)]).buffer(0); d = g.buffer(-9); K = v.K
    with K.lapis("SANITAIR"), K.tag("septic"):
        [v.poli(p, G["potong_kecil"], isi=PLASTIK) for p in loops(g)]; [v.poli(p, G["bantu"], isi="#ffffff") for p in loops(d)]
        if air is not None: e = d.intersection(box(y - w, z, y + w, air)); [v.poli(p, None, isi=isi) for p in loops(e)]; v.garis(e.bounds[0], air, e.bounds[2], air, G["bantu"], c="#5b8fb9")
        for e in (-1, 1): a, b = sorted((y + e * .497 * w, y + e * .53 * w)); v.kotak(a, z + .59 * t, b, z + .61 * t, G["lihat"], isi=PLASTIK)
        _tutup_kapsul(v, y, z, t, r)
    return g


def septik_atas(v, x, y, l, w, ke=1):
    """septic tank kapsul dari atas. x = ujung sisi masuk, y = as"""
    A = KAPSUL_ATAS + [(1 - a, b) for a, b in reversed(KAPSUL_ATAS[:-1])]; q = lambda p, h: (x + ke * p * l, y + h * w); g = Polygon([q(*p) for p in A] + [q(a, -b) for a, b in reversed(A)]).buffer(0); u = KAPSUL; K = v.K
    with K.lapis("SANITAIR"), K.tag("septic"):
        [v.poli(p, G["lihat"], isi=PLASTIK) for p in loops(g)]; [v.poli(p, G["bantu"]) for p in loops(g.buffer(-22))]
        for p in (.083, .917): a, b = q(p - .035, -.17), q(p + .035, .17); v.kotak(*a, *b, G["bantu"])
        for p in u["tutup"]: a = q(p, 0); v.bulat(*a, u["r"] * l, G["lihat"], isi=TUTUP); v.bulat(*a, u["r"] * l * .88, G["bantu"])
        v.bulat(*q(u["vent"], 0), 30, G["sedang"], isi="#ffffff"); v.bulat(*q(u["tabung"], 0), 25, G["sedang"], isi="#ffffff")
    return g


def sabuk_kapsul(v, y, z, w, t, angkur, geser=7, mata=0):
    """sabuk pengikat dilihat melintang: dari angkur kiri, naik lewat bibir, melingkari badan atas, turun ke angkur kanan. angkur = jarak angkur dari as, mata = tinggi mata angkur di atas dudukan: sabuknya berhenti di situ"""
    P = [(a * w + geser, z + b * t + (geser if b > .8 else 0)) for a, b in KAPSUL_LINTANG if b >= .60 and a > 0]; P[0] = (.53 * w + geser, P[0][1]); K = v.K
    with K.lapis("SANITAIR"), K.tag("sabuk"): v.poli([(y - angkur, z + mata)] + [(y - a, b) for a, b in P] + [(y + a, b) for a, b in reversed(P)] + [(y + angkur, z + mata)], G["potong_kecil"], c=LOGAM, tutup=False)


def bak_potong(v, x0, z0, x1, z1, t, alas, tutup, isi_air=None, jarak=150, miring=0, kuping=True, besi_tutup=100, air=AIR, sengkang=None, kaki=None, coakan=120):
    """bak kontrol beton dipotong tengah: dinding dan alas dicor jadi satu, tutupnya terpisah. z1 = muka tutup di tengah, miring = naiknya muka tutup per mm (tutup ikut miring lantai).
    sengkang = [tinggi tiap sengkang], kaki = [letak tiap besi U di alas]: dari daftar potong besinya, supaya jumlah titiknya sama"""
    f = lambda x, d=0: z1 + (x - (x0 + x1) / 2) * miring - d; K = v.K; a, b = x0 + t, x1 - t; m = t / 2
    if isi_air is not None:
        with K.lapis("HATCH"), K.tag("air"): v.kotak(a, z0 + alas, b, isi_air, None, isi=air)
        with K.lapis("SANITAIR"), K.tag("air"): v.garis(a, isi_air, b, isi_air, G["bantu"], c="#5b8fb9")
    S.beton(v, [[(x0, z0), (x1, z0), (x1, f(x1, tutup + 5)), (x0, f(x0, tutup + 5))]], [[(a, z0 + alas), (b, z0 + alas), (b, f(b, tutup) + 1), (a, f(a, tutup) + 1)]]); S.besi(v, [(x0 + m, f(x0, tutup) - 20), (x0 + m, z0 + alas / 2), (x1 - m, z0 + alas / 2), (x1 - m, f(x1, tutup) - 20)])
    n = int((z1 - tutup - z0 - alas) / jarak); Z = [z0 + alas + jarak * (i + .4) for i in range(n)] if sengkang is None else sengkang; U = [a + 40 + (b - a - 80) * i / 2 for i in range(3)] if kaki is None else kaki; S.besi_titik(v, [(x, z) for x in (x0 + m + 9, x1 - m - 9) for z in Z] + [(x, z0 + alas / 2 + 9) for x in U])
    tutup_beton(v, x0, x1, f, tutup, besi_tutup, kuping, coakan=coakan)
    with K.lapis("SANITAIR"), K.tag("alas tutup"): [v.garis(p, f(p, tutup + 2.5), q, f(q, tutup + 2.5), G["lihat"], c="#222") for p, q in ((x0, a), (b, x1))]


def ukuran_kuping(t):
    """(dalam coakan, garis tengah besi) kuping rata buat tutup setebal t. Dipakai gambar dan tulisannya, jadi angkanya tidak bisa beda"""
    return (30, 10) if t > 60 else (25, 8)


def kuping_rata(v, x, fz, t, panjang=120, dalam=None, d=None, isi="#ffffff"):
    """kuping angkat yang rata dengan muka tutup: besi bentuk U terbalik di coakan, puncaknya tidak lewat muka tutup, kakinya tertanam di beton di bawah coakan. Sisi coakan miring supaya air tidak diam. fz(x) = muka atas tutup, t = tebalnya. dalam dan d kosong: 30 dan besi 10 untuk tutup 80, 25 dan besi 8 untuk tutup 50"""
    K = v.K; q_ = ukuran_kuping(t); dalam = dalam or q_[0]; d = d or q_[1]; a, b = x - panjang / 2, x + panjang / 2; k = panjang * .32; z = lambda q, h: (q, fz(q) - h); u = min(dalam + 25, t - 16); f = 30
    with K.lapis("GARIS POTONG"), K.tag("coakan"): v.poli([z(a, -1.5), z(a + 14, dalam), z(b - 14, dalam), z(b, -1.5)], None, isi=isi); v.poli([z(a, 0), z(a + 14, dalam), z(b - 14, dalam), z(b, 0)], G["lihat"], tutup=False)
    with K.lapis("BESI"), K.tag("kuping"): v.poli([z(x - k - f, u), z(x - k, u), z(x - k, d / 2), z(x + k, d / 2), z(x + k, u), z(x + k + f, u)], G["lihat"], c="#1f2a33", tutup=False)
    K.catat("kuping", x=v.X(x), nongol=0)


def tutup_beton(v, x0, x1, fz, t, jarak=100, kuping=True, titik_saja=False, coakan=120):
    """tutup bak beton dipotong: besi di sisi bawah, dua kuping angkat. fz(x) = muka atasnya. kuping = True nongol 14, "rata" duduk di coakan sepanjang `coakan`, False tidak digambar"""
    S.beton(v, [[(x0, fz(x0) - t), (x1, fz(x1) - t), (x1, fz(x1)), (x0, fz(x0))]]); e = 22; S.besi(v, [(x0 + e, fz(x0) - t + e), (x1 - e, fz(x1) - t + e)]); n = max(2, round((x1 - x0 - 2 * e - 20) / jarak)); S.besi_titik(v, [(x0 + e + 10 + (x1 - x0 - 2 * e - 20) * i / n, fz(x0 + (x1 - x0) * i / n) - t + e + 9) for i in range(n + 1)])
    if kuping == "rata": [kuping_rata(v, x0 + (x1 - x0) * f, fz, t, coakan) for f in (.25, .75)]
    elif kuping:
        for x in (x0 + (x1 - x0) * .25, x0 + (x1 - x0) * .75):
            with v.K.lapis("BESI"), v.K.tag("kuping"): v.poli([(x - 28, fz(x) - t + 34), (x - 28, fz(x) + 14), (x + 28, fz(x) + 14), (x + 28, fz(x) - t + 34)], G["sedang"], c=LOGAM, tutup=False)


# ================================================================== isometri pipa
# ================================================================== pompa kecil, saklar otomatis, dan tutupnya
def pompa_samping(v, u0, u1, z0, z1, uk, zh, ke=1, c="#444", d=42):
    """pompa kecil dilihat dari samping: motor bersirip, rumah kipas, lubang hisap di samping, lubang keluar di atas. u0..u1 panjangnya dan z0..z1 tingginya, mm. uk = as lubang keluar, zh = as lubang hisap. ke = 1: lubang hisap di sisi u1, -1: di sisi u0"""
    w, t = u1 - u0, z1 - z0; U = (lambda a: u0 + a * w) if ke > 0 else (lambda a: u1 - a * w); Z = lambda b: z0 + b * t; ko = lambda a, b, a1, b1, isi="#eef1f4", g_=LH: v.kotak(U(a), Z(b), U(a1), Z(b1), g_, c=c, isi=isi)
    with v.K.lapis("SANITAIR"), v.K.tag("pompa"):
        ko(.08, 0, .88, .07, "#c9ced3"); v.kotak(uk - d / 2, Z(.78), uk + d / 2, z1, LH, c=c, isi="#dfe4e8"); v.kotak(U(.92), zh - d / 2, U(1), zh + d / 2, LH, c=c, isi="#dfe4e8")
        ko(.02, .12, .44, .68); [v.garis(U(.1), Z(.12 + .56 * i / 7), U(.42), Z(.12 + .56 * i / 7), BT, c="#8a939b") for i in range(1, 7)]; ko(0, .14, .09, .66, "#c9ced3"); ko(.14, .68, .36, .82, "#dfe4e8")
        r = .07; v.poli([(U(a), Z(b)) for a, b in ((.47, .07), (.87, .07), (.94, .07 + r), (.94, .76), (.87, .82), (.47, .82))], LH, c=c, isi="#f5f7f9"); ko(.43, .05, .48, .84, "#c9ced3"); ko(.76, .82, .84, .88, "#c9ced3")


def saklar_tampak(v, u, z0, z1, w=195, c="#444", warna=None, d=42):
    """saklar otomatis pompa (automatic pressure control) di pipa tegak dari z0 sampai z1, dilihat dari depan: leher ulir di bawah dan atas, badan, panah arah air, tombol, dan lubang kabel"""
    a, b = z0 + 20, z1 - 20; h = b - a; r = 18; x0, x1 = u - w / 2, u + w / 2
    with v.K.lapis("SANITAIR"), v.K.tag("saklar otomatis"):
        v.kotak(u - d / 2, z0, u + d / 2, z1, LH, c=c, isi="#dfe4e8"); v.poli([(x0 + r, a), (x1 - r, a), (x1, a + r), (x1, b - h * .34), (x1 - w * .2, b), (x0 + w * .2, b), (x0, b - h * .34), (x0, a + r)], G["sedang"], c=c, isi="#f7f9fb"); v.kotak(x0 + 12, a + 12, x1 - 12, a + h * .3, BT, c=c, isi="#e3e8ec")
        v.garis(u, a + h * .38, u, a + h * .62, G["kusen"], c=warna or c); v.poli([(u - 17, a + h * .6), (u + 17, a + h * .6), (u, a + h * .86)], None, isi=warna or c); v.bulat(x0 + 34, a + h * .15, 9, BT, c=c, isi="#d33"); v.bulat(x1 - 34, a + h * .15, 5, BT, c=c, isi="#3a3")


def tutup_sudut(K, x, y, p, l, t, k, kisi=(6, 120, 8, 16), atas_kisi=(40, 430), coak=(60, 540, 50), siku=20, kuping=(), sudut=22, c="#333", kisi_di="kiri"):
    """tutup lepasan dari pelat berangka siku, dilihat dari sudutnya, tanpa skala. (x, y) = sudut bawah yang paling dekat mata. p = sisi kanan (yang ada coakannya), l = sisi kiri (yang ada kisinya), t = tinggi, mm. k = mm asli tiap mm kertas.
    kisi = (jumlah tiap kelompok, panjang, lebar, jarak), atas_kisi = jarak tiap kelompok dari muka atas, coak = (lebar, tinggi, jarak dari sudut jauh), kuping = letak kuping duduk di sepanjang sisi yang ada kisinya. coak=None: tanpa coakan. kisi_di: "kiri" atau "kanan". Kembaliannya fungsi titik (a di sisi kanan, b di sisi kiri, z)"""
    co, si = math.cos(math.radians(sudut)), math.sin(math.radians(sudut)); P = lambda a, b, z: (x + (a - b) * co / k, y - (a + b) * si / k - z / k); w, h, j = coak or (0, 0, 0); a1 = p - j; a0 = a1 - w; kanan = [P(0, 0, 0), P(a0, 0, 0), P(a0, 0, h), P(a1, 0, h), P(a1, 0, 0), P(p, 0, 0), P(p, 0, t), P(0, 0, t)] if coak else [P(0, 0, 0), P(p, 0, 0), P(p, 0, t), P(0, 0, t)]; ki = kisi_di == "kiri"; sisi = (lambda a, z: P(0, a, z)) if ki else (lambda a, z: P(a, 0, z)); lk = l if ki else p
    with K.lapis("SANITAIR"), K.tag("tutup pompa"):
        K.poli([P(0, 0, 0), P(0, l, 0), P(0, l, t), P(0, 0, t)], None, isi="#dfe3e6"); K.poli([P(0, 0, t), P(p, 0, t), P(p, l, t), P(0, l, t)], None, isi="#f3f5f6"); K.poli(kanan, None, isi="#eaedef")
        if coak: K.poli([P(a0, 0, 0), P(a1, 0, 0), P(a1, 0, h), P(a0, 0, h)], None, isi="#8d959c")
        for q in ([P(siku, 0, 0), P(siku, 0, t - siku), P(p - siku, 0, t - siku), P(p - siku, 0, 0)], [P(0, siku, 0), P(0, siku, t - siku), P(0, l - siku, t - siku), P(0, l - siku, 0)], [P(0, siku, siku), P(0, l - siku, siku)]): K.poli(q, BT, "#777", tutup=False, pola="halus")
        n, pj, lb, jr = kisi
        for q in atas_kisi:
            for i in range(n): K.poli([sisi((lk - pj) / 2, t - q - i * jr), sisi((lk + pj) / 2, t - q - i * jr)], G["sedang"], "#222", tutup=False)
        for b in kuping: K.poli([P(0, b, 0), P(55, b, 0)] if ki else [P(b, 0, 0), P(b, 55, 0)], G["sedang"], "#555", tutup=False, pola="halus")
        for q in ([P(0, 0, 0), P(0, l, 0), P(0, l, t), P(0, 0, t)], [P(0, 0, t), P(p, 0, t), P(p, l, t), P(0, l, t)], kanan): K.poli(q, G["lihat"], c)
        for a in (p * .2, p * .8): K.poli([P(a, l / 2 - 60, t), P(a, l / 2 - 60, t + 32), P(a, l / 2 + 60, t + 32), P(a, l / 2 + 60, t)], G["kusen"], c, tutup=False)
    return P


def ukur_miring(K, p, q, teks, geser=(0, 2.6), c="#000", h=None):
    """ukuran sejajar tepi benda di gambar isometri. p, q = ujung tepinya di kertas, geser = (dx, dy) garis ukurnya"""
    h = h or H["ukuran"]; a, b = (p[0] + geser[0], p[1] + geser[1]), (q[0] + geser[0], q[1] + geser[1]); m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); d = math.hypot(*geser) or 1; u = geser[0] / d, geser[1] / d; w = lebar(teks, h)
    with K.lapis("DIMENSI"), K.tag("ukuran miring"): K.garis(*a, *b, BT, c); [K.garis(e[0] - .7, e[1] + .7, e[0] + .7, e[1] - .7, G["sedang"], c) for e in (a, b)]; [K.garis(e[0] + u[0] * .8, e[1] + u[1] * .8, f[0] + u[0] * .6, f[1] + u[1] * .6, BT, "#777") for e, f in ((p, a), (q, b))]
    with K.lapis("TEKS"), K.tag("ukuran miring"): K.teks(teks, m[0] + u[0] * (w / 2 + .9), m[1] + u[1] * (h / 2 + 1.1) + (abs(u[0]) < .3) * .6, h, "cc", latar=True)


class Penata:
    """penata tulisan di isometri: mencari tempat kosong paling dekat dari titik yang ditunjuk. Garis pipa disimpan jadi titik rapat, tulisan jadi kotak"""

    def __init__(s, area): s.area = area; s.K = []; s.B = []; s.T = np.zeros((0, 3)); s.G = np.zeros((0, 2)); s.garis_ = []

    def blok(s, x0, y0, x1, y1, m=.35): s.K.append((min(x0, x1) - m, min(y0, y1) - m, max(x0, x1) + m, max(y0, y1) + m))

    def jalur(s, P, w=.5, no=-1):
        """garis pipa: titik tiap 0,5 mm. no = nomor pipanya, supaya garis tunjuk ke pipa itu sendiri tidak dihitung motong"""
        Q = []
        for (a, b), (c, d) in zip(P, P[1:]): n = max(1, int(math.dist((a, b), (c, d)) / .5)); Q += [(a + (c - a) * i / n, b + (d - b) * i / n, no) for i in range(n + 1)]
        if Q: s.T = np.vstack([s.T, np.array(Q)])

    def garis(s, a, b): n = max(1, int(math.dist(a, b) / .5)); s.G = np.vstack([s.G, np.array([(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)])]); s.garis_.append((a, b))

    def bebas(s, k, m=.55):
        """kotak k tidak menyentuh tulisan, pipa, atau garis tunjuk"""
        x0, y0, x1, y1 = k; a = s.area
        if x0 < a[0] or y0 < a[1] or x1 > a[2] or y1 > a[3]: return False
        if any(x0 < q[2] and x1 > q[0] and y0 < q[3] and y1 > q[1] for q in s.K + s.B): return False
        for T in (s.T, s.G):
            if len(T) and ((T[:, 0] > x0 - m) & (T[:, 0] < x1 + m) & (T[:, 1] > y0 - m) & (T[:, 1] < y1 + m)).any(): return False
        return True

    def potong(s, a, b, no):
        """garis tunjuk a ke b: (motong tulisan atau garis tunjuk lain, jumlah pipa lain yang dilewati)"""
        for x0, y0, x1, y1 in s.K:
            if x0 <= a[0] <= x1 and y0 <= a[1] <= y1: continue
            if LineString([a, b]).intersects(box(x0, y0, x1, y1)): return True, 0
        if any(LineString([a, b]).distance(LineString(q)) < .25 for q in s.garis_): return True, 0
        lewat = sum(LineString([a, b]).intersects(box(*q)) and not (q[0] <= a[0] <= q[2] and q[1] <= a[1] <= q[3]) for q in s.B)      # badan benda boleh dilewati garis tunjuk, tapi mahal
        n = max(2, int(math.dist(a, b) / .4)); Q = np.array([(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(2, n + 1)]); T = s.T[s.T[:, 2] != no]
        if not len(T): return False, lewat
        near = np.abs(T[:, None, :2] - Q[None]).max(axis=2) < .45; return False, len(set(T[near.any(axis=1)][:, 2]) - {-2}) + lewat * 1.5

    def cari(s, w, h, titik, no=-1, jarak=(1.2, 2.2, 3.4, 5, 7, 9.5, 12.5, 16, 20, 25, 31, 38), tunjuk=True, arah=20, wajib=False):
        """tempat paling murah buat kotak w x h di sekitar salah satu titik. Kembaliannya (x tengah, y tengah, titik yang ditunjuk, ujung garis di tepi kotak) atau None"""
        B = None
        for i, (px, py) in enumerate(titik):
            for d in jarak:
                if B and d + i * .4 >= B[0]: break
                for j in range(arah):
                    t = 2 * math.pi * j / arah; c, e = math.cos(t), math.sin(t); r = d + min(w / 2 / max(abs(c), 1e-6), h / 2 / max(abs(e), 1e-6)); x, y = px + c * r, py + e * r
                    if not s.bebas((x - w / 2, y - h / 2, x + w / 2, y + h / 2)): continue
                    q = (min(max(px, x - w / 2), x + w / 2), min(max(py, y - h / 2), y + h / 2)); v = d + i * .4 + (0 if abs(c) < .2 or abs(e) < .2 else .3)
                    if tunjuk and d > 1.3:
                        silang, n = s.potong((px, py), q, no)
                        if silang: continue
                        v += n * 2.6
                    if B is None or v < B[0]: B = (v, x, y, (px, py), q)
        return B and B[1:]


class Iso:
    """isometri: X ke kanan agak turun, Y ke kiri bawah, Z ke atas. kz = tinggi diregangkan supaya lantai tidak saling tutup. Satuan mm asli, skala = mm asli per mm kertas"""

    def __init__(s, K, ox, oy, skala, a=12, b=38, f=.62, px=None, py=None, pz=None, area=None):
        """px, py: [(mm asli, mm digambar)], sisi yang padat bisa diregangkan. pz: [(mm asli, mm kertas)], jarak antar lantai diregangkan supaya tidak saling tutup"""
        s.K = K; s.o = ox, oy; s.s = skala; r = math.radians; s.u = math.cos(r(a)) / skala, math.sin(r(a)) / skala; s.w = -f * math.cos(r(b)) / skala, f * math.sin(r(b)) / skala; s.p = Penata(area or (14, 10.5, 366, 286.5)); s.no = 0; s.kepala = []
        g = lambda P, v, k=1: v * k if not P else float(np.interp(v, *zip(*P))) + (min(v - P[0][0], 0) * (P[1][1] - P[0][1]) / (P[1][0] - P[0][0]) + max(v - P[-1][0], 0) * (P[-1][1] - P[-2][1]) / (P[-1][0] - P[-2][0])); s.gx = lambda v: g(px, v); s.gy = lambda v: g(py, v); s.gz = lambda v: g(pz, v, 1.9 / skala)

    def T(s, x, y, z): x, y = s.gx(x), s.gy(y); return s.o[0] + x * s.u[0] + y * s.w[0], s.o[1] + x * s.u[1] + y * s.w[1] - s.gz(z)

    def dekat(s, p): return p[0] * .35 + p[1] + p[2] * .55                      # makin besar makin dekat ke mata

    def lantai(s, z, dinding, nama=None, tepi=(0, 0, 15000, 8000), isi="#ececec", tulis=()):
        """denah satu lantai sebagai alas pucat: dinding jadi bidang abu muda, tepinya garis tipis. tulis: (x, y, nama ruang)"""
        K = s.K; g = unary_union([box(*d) for d in dinding]).buffer(0).intersection(box(*tepi)); g = g if not g.is_empty else box(0, 0, 0, 0)
        with K.lapis("LANTAI"), K.tag("alas lantai"):
            K.poli([s.T(*q, z) for q in ((tepi[0], tepi[1]), (tepi[2], tepi[1]), (tepi[2], tepi[3]), (tepi[0], tepi[3]))], G["bantu"], "#bdbdbd", isi="#fbfbfa")
            for p in ([g] if g.geom_type == "Polygon" else [q for q in g.geoms if q.geom_type == "Polygon"]): K.bidang([[s.T(*q, z) for q in r.coords[:-1]] for r in (p.exterior, *p.interiors)], isi)

    def pipa(s, R):
        """R: daftar dict(P titik mm urut arah air, D, sistem, isi, terpasang). Digambar dari yang paling jauh"""
        for r in sorted(R, key=lambda r: sum(s.dekat(p) for p in r["P"]) / len(r["P"])):
            s.no += 1; r["no"] = s.no; r["Q"] = X.rapikan([s.T(*p) for p in r["P"]]); X.pipa(s.K, r["Q"], r["D"], r["sistem"], r.get("isi"), r.get("terpasang", False)); s.p.jalur(r["Q"], no=s.no)
        return R

    def panah(s, r, jarak=60, awal=5):
        """panah arah alir satu jalur, tidak menumpuk panah jalur lain di gambar yang sama. Kembaliannya kode jalur kalau ada ruas panjang yang tidak dapat panah"""
        if max(math.dist(a, b) for a, b in zip(r["Q"], r["Q"][1:])) < 2.8: return None      # ruas lebih pendek dari kepala panahnya
        if X.panah(s.K, r["Q"], X.warna(r["sistem"], r.get("isi")), r["D"], jarak, awal=awal, hindar=s.kepala): return r.get("kode")

    def tunjuk(s, a, b, c):
        if math.dist(a, b) < 1.5: return
        with s.K.lapis("NOTASI"), s.K.tag("tunjuk"): s.K.garis(*a, *b, BT, c); s.K.bulat(*a, .42, None, isi=c)
        s.p.garis(a, b)

    def label(s, titik, sel, c, no=-1, **k):
        """label jalur pipa, garis tunjuknya sewarna pipa"""
        w, h = X.ukuran_label(sel); q = s.p.cari(w, h, titik, no, **k)
        if not q: return False
        x, y, a, b = q; s.tunjuk(a, b, c); X.label(s.K, x, y, sel, c); s.p.blok(x - w / 2, y - h / 2, x + w / 2, y + h / 2); return True

    def tulis(s, titik, baris, c="#000", h=None, no=-1, b=False, garis="#333", **k):
        """tulisan biasa satu atau beberapa baris, dengan garis tunjuk kalau letaknya jauh"""
        h = h or H["kecil"]; w = max(lebar(t, h) for t in baris) * 1.05 + .6; t = h * 1.4 * len(baris); q = s.p.cari(w, t, titik, no, **k)
        if not q: return False
        x, y, p, e = q; s.tunjuk(p, e, garis) if k.get("tunjuk", True) else None; [s.K_teks(z, x, y + (i - (len(baris) - 1) / 2) * h * 1.4, h, c, b) for i, z in enumerate(baris)]; s.p.blok(x - w / 2, y - t / 2, x + w / 2, y + t / 2); return True

    def K_teks(s, t, x, y, h, c, b):
        with s.K.lapis("TEKS"), s.K.tag("isometri"): s.K.teks(t, x, y, h, "cc", c=c, b=b)

    def tegak(s, x, y, z0, z1, no, c, n=-1, ukuran=None):
        """nomor pipa tegak sama dengan denah, ukurannya di sebelahnya"""
        T = [s.T(x, y, z0 + (z1 - z0) * f) for f in (.5, .4, .6, .3, .7, .2, .8)]; h = H["kecil"]; R = max(lebar(no, h) * 1.05 / 2 + .45, 1.75); w = lebar(ukuran, h) * 1.05 + .9 if ukuran else 0; q = s.p.cari(2 * R + w, 2 * R, T, n, jarak=(1.2, 2, 3, 4.5, 6.5, 9, 12, 16, 21, 27))
        if not q: return False
        X_, Y_, p, _ = q; k = 1 if p[0] <= X_ else -1; x0, x1 = X_ - R - w / 2, X_ + R + w / 2; X_ -= k * w / 2; X.nomor_tegak(s.K, *p, no, c, (X_ - p[0], Y_ - p[1]), .3); s.p.blok(x0, Y_ - R, x1, Y_ + R); d = math.dist(p, (X_, Y_)); s.p.garis(p, (X_ + (p[0] - X_) * R / d, Y_ + (p[1] - Y_) * R / d)) if d > R + .8 else None
        if ukuran: s.K_teks(ukuran, X_ + k * (R + w / 2), Y_, h, c, False)
        return True

    def poligon(s, P3, w, c=None, isi=None, lapis="SANITAIR", nama="benda"):
        with s.K.lapis(lapis), s.K.tag(nama): s.K.poli([s.T(*p) for p in P3], w, c, isi=isi)

    def tertutup(s, P): x, y = [p[0] for p in P], [p[1] for p in P]; s.p.jalur(list(P) + [P[0]], no=-2); s.p.B.append((min(x), min(y), max(x), max(y))); return min(x), min(y), max(x), max(y)

    def kotak(s, k, isi=("#ffffff", "#e6e6e6", "#d4d4d4"), c="#777", w=None, nama="benda", tanam=False):
        """kotak benda: muka atas, muka depan (Y besar), muka kanan (X besar). tanam = di dalam tanah, badannya garis putus, tutupnya garis penuh"""
        x0, y0, z0, x1, y1, z1 = k; w = w or BT
        if tanam:
            F_ = [[(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]]; T_ = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
            for P, i in zip(F_, isi[1:]): s.poligon(P, None, None, i, nama=nama)
            with s.K.lapis("SANITAIR"), s.K.tag(nama):
                for a, b in (((x0, y1, z1), (x0, y1, z0)), ((x0, y1, z0), (x1, y1, z0)), ((x1, y1, z0), (x1, y1, z1)), ((x1, y1, z0), (x1, y0, z0)), ((x1, y0, z0), (x1, y0, z1))): s.K.poli([s.T(*a), s.T(*b)], w, c, tutup=False, pola="putus")
            s.poligon(T_, G["lihat"], "#444", isi[0], nama=nama); return s.tertutup([s.T(*p) for p in ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0, y1, z1))])
        for P, i in (([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], isi[1]), ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], isi[2]), ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], isi[0])): s.poligon(P, w, c, i, nama=nama)
        H_ = [s.T(*p) for p in ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0, y1, z1))]; return s.tertutup(H_)

    def tabung(s, x, y, z0, z1, r, isi=("#ffffff", "#e2e6ea"), c="#777", w=None, nama="benda"):
        """tabung tegak: badan dan muka atas"""
        L_ = lambda z: [s.T(x + r * math.cos(t), y + r * math.sin(t), z) for t in (i * math.pi / 18 for i in range(36))]; g = unary_union([Polygon(L_(z0)), Polygon(L_(z1))]).convex_hull; w = w or BT
        with s.K.lapis("SANITAIR"), s.K.tag(nama): s.K.poli(list(g.exterior.coords)[:-1], w, c, isi=isi[1]); s.K.poli(L_(z1), w, c, isi=isi[0])
        return s.tertutup(list(g.exterior.coords)[:-1])

    def as_(s, X_, Y_, z, r=1.9, jauh=(520, 900, 1300, 1800)):
        """huruf dan angka as di tepi denah, dipanggil sesudah pipanya digambar: letaknya dicari yang tidak ketiban pipa. X_, Y_ = [(mm, nama)], ujungnya di batas daftar"""
        x0, x1, y0, y1 = X_[0][0], X_[-1][0], Y_[0][0], Y_[-1][0]; K = s.K
        for C, n in [([((x, y1 + 60, z), (x, y1 + j, z)) for j in jauh] + [((x, y0 - 60, z), (x, y0 - j, z)) for j in jauh], n) for x, n in X_] + [([((x1 + 60, y, z), (x1 + j * .7, y, z)) for j in jauh], n) for y, n in Y_]:
            for a, b in C:
                p, q = s.T(*a), s.T(*b); d = math.dist(p, q); e = (q[0] + (q[0] - p[0]) / d * r, q[1] + (q[1] - p[1]) / d * r); silang, m = s.p.potong(p, q, -9)
                if s.p.bebas((e[0] - r, e[1] - r, e[0] + r, e[1] + r)) and not silang and not m: break
            else: continue
            with K.lapis("AS"), K.tag("as"): K.garis(*p, *q, G["bantu"], "#666"); K.bulat(*e, r, G["sedang"], isi="#fff")
            with K.lapis("TEKS"), K.tag("as"): K.teks(n, *e, H["kecil"], "cc", b=True)
            s.p.blok(e[0] - r, e[1] - r, e[0] + r, e[1] + r); s.p.garis(p, q)

    def kapsul(s, k, isi="#e9eef2", c="#667", w=None, nama="benda"):
        """tangki rebah, badannya bulat memanjang searah X"""
        x0, y0, z0, x1, y1, z1 = k; ym, zm, ry, rz = (y0 + y1) / 2, (z0 + z1) / 2, (y1 - y0) / 2, (z1 - z0) / 2; L_ = lambda x: [s.T(x, ym + ry * math.cos(t), zm + rz * math.sin(t)) for t in (i * math.pi / 18 for i in range(36))]; g = unary_union([Polygon(L_(x0)), Polygon(L_(x1))]).convex_hull; w = w or BT
        with s.K.lapis("SANITAIR"), s.K.tag(nama): s.K.poli(list(g.exterior.coords)[:-1], w, c, isi=isi); s.K.poli(L_(x1), w, c, isi="#f7fafc")
        return s.tertutup(list(g.exterior.coords)[:-1])

    def titik(s, p, c, r=.95):
        """titik sambung ke alat"""
        q = s.T(*p)
        with s.K.lapis("PIPA"), s.K.tag("alat"): s.K.bulat(*q, r, G["sedang"], c="#fff", isi=c)
        s.p.blok(q[0] - r, q[1] - r, q[0] + r, q[1] + r, 0); return q

    def bersihan(s, p, ke, c, tulisan=None, h=None):
        """lubang bersih di pipa tegak: pipa buntu pendek bertutup ulir. p = titik di as pipa, mm asli. ke = arah mukanya (dx, dy)"""
        a = s.T(*p); g = X.arah(a, s.T(p[0] + ke[0] * 300, p[1] + ke[1] * 300, p[2])); q = X.bersihan(s.K, *a, g, c, .9)
        s.p.blok(min(a[0], q[0]) - .5, min(a[1], q[1]) - .9, max(a[0], q[0]) + .5, max(a[1], q[1]) + .9, 0)
        return s.tulis([q, a], [tulisan], c, h, garis=c, jarak=(1.3, 2, 3, 4.2, 5.8, 7.5, 10, 13, 16, 20)) if tulisan else True

    def putus(s, p, q):
        """ujung pipa yang diteruskan di luar gambar: dua garis serong pendek. p = ujungnya, q = titik sebelumnya, mm asli"""
        a, b = s.T(*p), s.T(*q); d = math.dist(a, b) or 1; u, w = (a[0] - b[0]) / d, (a[1] - b[1]) / d
        with s.K.lapis("NOTASI"), s.K.tag("putus"): [s.K.garis(a[0] + u * m - w * 1.1 - u * .5, a[1] + w * m + u * 1.1 - w * .5, a[0] + u * m + w * 1.1 + u * .5, a[1] + w * m - u * 1.1 + w * .5, G["sedang"], "#444") for m in (0, .7)]


def potong3(P, k):
    """garis 3 dimensi dipotong kotak k = (x0, y0, z0, x1, y1, z1): daftar (titik, awalnya kepotong, akhirnya kepotong)"""
    o = []; u = None
    for a, b in zip(P, P[1:]):
        t0, t1 = 0.0, 1.0
        for i in range(3):
            d = b[i] - a[i]
            if abs(d) < 1e-9:
                if not k[i] - 1e-6 <= a[i] <= k[i + 3] + 1e-6: t0 = 2
                continue
            p, q = sorted(((k[i] - a[i]) / d, (k[i + 3] - a[i]) / d)); t0, t1 = max(t0, p), min(t1, q)
        if t0 >= t1 - 1e-9: u = None; continue
        f = lambda t: tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
        if u and t0 < 1e-9: u[0].append(f(t1)); u[2] = t1 < 1 - 1e-9
        else: u = [[f(t0), f(t1)], t0 > 1e-9, t1 < 1 - 1e-9]; o.append(u)
        if u[2]: u = None
    return o



def judul_iso(K, x, y, nama, sub="TANPA SKALA. SISI YANG PIPANYA RAPAT DIRENGGANGKAN", no=None, lembar=None):
    """judul gambar tanpa skala. no, lembar = nomor di lingkaran, bentuknya sama dengan simbol.judul"""
    with K.lapis("TEKS"), K.tag("judul"):
        if no: r = 4.8; K.bulat(x + r, y, r, G["lihat"], isi="#fff"); K.garis(x, y, x + 2 * r, y, G["bantu"]); K.teks(no, x + r, y - 1.8, 2.5, "cc", b=True); K.teks(lembar or "", x + r, y + 1.7, H["kecil"], "cc"); x += 2 * r + 2
        h = H["judul_detail"] if no else H["judul"]; K.teks(nama, x, y - 1.2, h, "bl", b=True); K.garis(x, y, x + max(lebar(nama, h) * 1.08, 30 if no else 40), y, G["kusen"]); K.teks(sub, x, y + 2.7, H["label"], "cl")


def arah_lihat(K, x, y, dx, dy, c="#000"):
    """panah arah lihat isometri di denah kecil"""
    d = math.hypot(dx, dy)
    with K.lapis("NOTASI"), K.tag("arah lihat"): K.garis(x, y, x + dx * .8, y + dy * .8, G["kusen"], c); X.kepala(K, x + dx, y + dy, math.degrees(math.atan2(dy, dx)), c, 2.6, 1.0)


# ================================================================== skema pompa dan tangki, tanpa skala
def skema_toren(K, x, y, w, h, isi="#dbeefa", air=.72, c="#445"):
    """toren tegak. (x, y) = tengah alasnya"""
    with K.lapis("SANITAIR"), K.tag("toren"):
        K.poli([(x - w / 2, y), (x - w / 2, y - h + 1.6), (x - w / 2 + 1.6, y - h), (x + w / 2 - 1.6, y - h), (x + w / 2, y - h + 1.6), (x + w / 2, y)], None, isi="#ffffff"); K.kotak(x - w / 2, y - h * air, x + w / 2, y, None, isi=isi); K.garis(x - w / 2, y - h * air, x + w / 2, y - h * air, BT, "#3b8fc2")
        K.poli([(x - w / 2, y), (x - w / 2, y - h + 1.6), (x - w / 2 + 1.6, y - h), (x + w / 2 - 1.6, y - h), (x + w / 2, y - h + 1.6), (x + w / 2, y)], G["kusen"], c); K.kotak(x - w * .18, y - h - .9, x + w * .18, y - h, LH, c, isi="#fff")


def skema_menara(K, x, y, w, h, c="#555"):
    """rangka kaki toren dari (x, y) = tengah atas, turun h"""
    with K.lapis("SANITAIR"), K.tag("rangka menara"): K.garis(x - w / 2 - 1, y, x + w / 2 + 1, y, G["kusen"], c); [K.garis(x + m * w * .42, y, x + m * w * .42, y + h, LH, c) for m in (-1, 1)]; K.garis(x - w * .42, y, x + w * .42, y + h, BT, c); K.garis(x + w * .42, y, x - w * .42, y + h, BT, c)


def skema_saringan(K, x, y, w, h, isi, c="#445"):
    """tabung saringan berdiri dengan katup 3 arah di puncaknya. (x, y) = tengah alas. isi = warna medianya"""
    r = w / 2; P = [(x - r, y - .8), (x - r, y - h + r)] + [(x - r * math.cos(t), y - h + r - r * math.sin(t)) for t in (math.pi * i / 10 for i in range(1, 10))] + [(x + r, y - h + r), (x + r, y - .8)]
    with K.lapis("SANITAIR"), K.tag("saringan"): K.poli(P, None, isi="#fff"); K.kotak(x - r, y - h * .55, x + r, y - .8, None, isi=isi); K.poli(P, G["lihat"], c); K.kotak(x - r * 1.1, y - .8, x + r * 1.1, y, LH, c, isi="#fff"); K.kotak(x - 1.3, y - h - 2.4, x + 1.3, y - h, LH, c, isi="#fff")


def skema_saklar(K, x, y, c, s=1.0):
    """saklar otomatis pompa (automatic pressure control) di pipa tegak: kotak berpanah ke atas, sama dengan tanda panah di badan alatnya. (x, y) = tengah"""
    a, b = 1.7 * s, 2.1 * s
    with K.lapis("PIPA"), K.tag("saklar otomatis"): K.kotak(x - a, y - b, x + a, y + b, G["lihat"], c, isi="#fff"); K.garis(x, y + b * .6, x, y - b * .1, G["lihat"], c); K.poli([(x - a * .5, y - b * .05), (x + a * .5, y - b * .05), (x, y - b * .68)], None, isi=c)


def skema_tanam(K, x, y, w, h, isi="#d9d3ec", air=.75, c="#445"):
    """tangki rebah di dalam tanah dengan leher di atasnya. (x, y) = tengah badannya"""
    r = h / 2; P = [(x - w / 2 + r * (1 - math.sin(t)), y - r * math.cos(t)) for t in (math.pi * i / 12 for i in range(13))] + [(x + w / 2 - r * (1 - math.sin(t)), y + r * math.cos(t)) for t in (math.pi * i / 12 for i in range(13))]; g = Polygon(P); q = g.intersection(box(x - w, y + r - h * air, x + w, y + h))
    with K.lapis("SANITAIR"), K.tag("tangki tanam"): K.poli(P, None, isi="#fff"); K.poli(list(q.exterior.coords)[:-1], None, isi=isi); K.poli(P, G["kusen"], c); K.kotak(x - 2, y - r - 2, x + 2, y - r + .15, LH, c, isi="#fff")


def skema_tanah(K, x0, x1, y, t=2.2, c="#8a7a63"):
    """garis tanah dengan arsir pendek di bawahnya"""
    with K.lapis("LANTAI"), K.tag("tanah"): K.garis(x0, y, x1, y, G["kusen"], "#555"); [K.garis(x0 + i * 2.2 + 1.4, y, x0 + i * 2.2, y + t, G["arsir"], c) for i in range(int((x1 - x0 - 1.4) / 2.2) + 1)]


def berimpit(R, sela=.9, panjang=4):
    """dua pipa sejajar yang jatuhnya bertumpuk di kertas padahal aslinya terpisah: [(kode a, kode b, jarak mm, panjang mm)]. Obatnya geser peta tinggi atau peta sisi"""
    S_ = [(r, a, b) for r in R for a, b in zip(r["Q"], r["Q"][1:]) if math.dist(a, b) > panjang]; o = []
    for i, (r, a, b) in enumerate(S_):
        d = math.dist(a, b); u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        for q, c, e in S_[i + 1:]:
            if q is r: continue
            n = math.dist(c, e)
            if abs(u[0] * (e[1] - c[1]) - u[1] * (e[0] - c[0])) / n > .05: continue
            t = sorted(((c[0] - a[0]) * u[0] + (c[1] - a[1]) * u[1], (e[0] - a[0]) * u[0] + (e[1] - a[1]) * u[1])); k = min(d, t[1]) - max(0, t[0]); m = abs((c[0] - a[0]) * u[1] - (c[1] - a[1]) * u[0])
            if k > panjang and m < sela: o.append((r["jalur"] + " " + r["kode"], q["jalur"] + " " + q["kode"], round(m, 2), round(k, 1)))
    return o

