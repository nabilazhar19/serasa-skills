#!/usr/bin/env python3
"""simbol_struktur_detail.py: simbol lembar jadwal dan detail struktur. Potongan beton lengkap dengan besinya, tekukan dan kait yang ukurannya bener, beton lama,
tiang bor, baja ringan, sekrup, baut tanam, garis putus potongan, tabel bergambar, dan tabel bentuk besi.

Nggak ada data proyek di sini. Semua ukuran mm asli lewat Pandang, kecuali yang ditulis mm kertas. Besi: (nomor, x, z, diameter), dihitung dari pojok kiri bawah beton.
"""
import math
import simbol as S
from kertas import G, H, W, arsir, batas, gabung, geser, lebar, terdekat
K4 = S.kotak4
ARSIR_LAMA = "#8c8c8c"
TANDA = lambda d: ("D%d" if d >= 10 else "Ø%d") % d
FY = lambda d: 400 if d >= 10 else 240


# ================================================================== panjang masuk dan sambungan, SNI 2847:2019. Rumusnya sama dengan tulangan.cjs
def lewatan(d, fc=25, fy=None, atas=False):
    """sambungan lewatan tarik kelas B (25.4.2.2, 25.5.2.1). atas = besi atas dengan beton segar lebih dari 300 di bawahnya"""
    fy = fy or FY(d); return int(math.ceil(max(300, 1.3 * fy * (1.3 if atas else 1) * d / ((2.1 if d <= 19 else 1.7) * math.sqrt(fc))) / 50) * 50)


def salur(d, fc=25, fy=None, atas=False):
    """panjang besi lurus yang harus masuk ke beton sebelah (25.4.2.2)"""
    fy = fy or FY(d); return int(math.ceil(max(300, fy * (1.3 if atas else 1) * d / ((2.1 if d <= 19 else 1.7) * math.sqrt(fc))) / 50) * 50)


def kait(d, fc=25, fy=None):
    """panjang masuk besi yang ujungnya ditekuk 90 derajat, diukur dari muka beton sampai sisi luar tekukan (25.4.3.1)"""
    fy = fy or FY(d); return int(math.ceil(max(.24 * fy * d / math.sqrt(fc), 8 * d, 150) / 10) * 10)


ekor90 = lambda d: 12 * d                                                       # ekor kait 90 derajat besi utama
ekor135 = lambda d: max(6 * d, 75)                                              # ekor kait 135 derajat sengkang
R_UTAMA = lambda d: 3.5 * d                                                     # jari-jari tekukan di pusat besi: diameter dalam 6d
R_SENGKANG = lambda d: 2.5 * d                                                  # diameter dalam 4d


# ================================================================== batang besi
def tekuk(p, r, tutup=False, n=6):
    """garis patah jadi batang yang ditekuk mesin: tiap sudutnya melengkung jari-jari r"""
    P = list(p); o = []
    if tutup and P[0] == P[-1]: P = P[:-1]
    N = len(P)
    for i in range(N):
        b = P[i]
        if not tutup and i in (0, N - 1): o.append(b); continue
        a, c = P[i - 1], P[(i + 1) % N]; lu, lw = math.dist(a, b), math.dist(c, b)
        if lu < 1e-6 or lw < 1e-6: continue
        u = ((a[0] - b[0]) / lu, (a[1] - b[1]) / lu); w = ((c[0] - b[0]) / lw, (c[1] - b[1]) / lw); cs = max(-1, min(1, u[0] * w[0] + u[1] * w[1]))
        if cs < -.9998 or cs > .9998: o.append(b); continue
        h = math.acos(cs) / 2; ujung_a = not tutup and i == 1; ujung_c = not tutup and i == N - 2
        t = min(r / math.tan(h), lu * (.98 if ujung_a else .5), lw * (.98 if ujung_c else .5)); R = t * math.tan(h); m = (u[0] + w[0], u[1] + w[1]); lm = math.hypot(*m); q = R / math.sin(h); cx, cy = b[0] + m[0] / lm * q, b[1] + m[1] / lm * q
        a0 = math.atan2(b[1] + u[1] * t - cy, b[0] + u[0] * t - cx); a1 = math.atan2(b[1] + w[1] * t - cy, b[0] + w[0] * t - cx); da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        o += [(cx + R * math.cos(a0 + da * k / n), cy + R * math.sin(a0 + da * k / n)) for k in range(n + 1)]
    return o + [o[0]] if tutup else o


def besi(v, p, d=10, r=None, sengkang_=False, tutup=False):
    """batang besi memanjang, tekukannya melengkung. sengkang_ = tekukan dalam 4d dan garisnya satu tingkat lebih tipis"""
    q = tekuk(p, r or (R_SENGKANG if sengkang_ else R_UTAMA)(d), tutup); K = v.K; w = (G["kusen"] if v.skala <= 12 else G["lihat"]) if sengkang_ else (G["besi_besar"] if v.skala <= 12 else G["besi"])
    with K.lapis("BESI"), K.tag("besi"): v.poli(q, w, c=W["besi"], tutup=False)
    K.catat("besi", p=v.P(q)); return q


def titik_besi(v, P):
    """besi dilihat dari ujungnya. P: (x, z, d)"""
    with v.K.lapis("BESI"), v.K.tag("besi"):
        for x, z, d in P: v.K.bulat(*v.T(x, z), max(.36, d / 2 * v.k), None, isi=W["besi"])
    v.K.catat("besi", p=v.P([(x, z) for x, z, d in P]), titik=True)


def titik_lama(v, P):
    """besi di dalam beton yang udah dicor, dilihat dari ujungnya: lingkaran putih. P: (x, z, d)"""
    with v.K.lapis("BESI"), v.K.tag("besi lama"):
        for x, z, d in P: v.K.bulat(*v.T(x, z), max(.4, d / 2 * v.k), G["bantu"], c="#555", isi="#fff")


def sengkang(v, x0, z0, x1, z1, d=8, pojok=(0, 1), kait_=True):
    """sengkang tertutup. Kotaknya sisi luar. pojok = letak kait 135 derajat: (0 kiri 1 kanan, 0 bawah 1 atas). Dua ekornya ngapit besi pojok"""
    q = d / 2; a, b, c, e = x0 + q, z0 + q, x1 - q, z1 - q; r = R_SENGKANG(d); besi(v, [(a, b), (c, b), (c, e), (a, e), (a, b)], d, sengkang_=True, tutup=True)
    if not kait_: return
    sx, sz = (1 if pojok[0] == 0 else -1), (-1 if pojok[1] else 1); cx, cz = (a if sx > 0 else c) + sx * r, (e if sz < 0 else b) + sz * r; t = ekor135(d); s = math.sqrt(.5); K = v.K
    for m in (1, -1):
        A = [(cx - sx * r * math.cos(math.radians(k)) if m > 0 else cx - sx * r * math.sin(math.radians(k)), cz - sz * r * math.sin(math.radians(k)) if m > 0 else cz - sz * r * math.cos(math.radians(k))) for k in range(90, 136, 9)]
        x, z = A[-1]; u = max(0, min(t, ((c - x if sx > 0 else x - a) - 1.6 * d) / s, ((e - z if sz > 0 else z - b) - 1.6 * d) / s)); A.append((x + sx * s * u, z + sz * s * u))      # ekornya berhenti sebelum sisi seberang, di sengkang yang sempit digambar lebih pendek
        with K.lapis("BESI"), K.tag("besi"): v.poli(A, G["kusen"] if v.skala <= 12 else G["lihat"], c=W["besi"], tutup=False)


def ikat(v, x, z0, z1, d=8, sisi=1, datar=False, balik=False):
    """besi ikat satu batang: kait 135 derajat di atas, 90 derajat di bawah, dua-duanya nyangkut ke besi di sebelahnya. x = pusat batang, z0 dan z1 sisi luarnya.
    balik=True: kait 135-nya di bawah. datar=True: batangnya mendatar, x jadi tingginya"""
    r = R_SENGKANG(d); a, b, s, t = z0 + d * 1.2, z1 - d * 1.2, sisi, ekor135(d); k = math.sqrt(.5); C = lambda g: (math.cos(math.radians(g)), math.sin(math.radians(g)))      # digambar masuk sedikit supaya nggak ketimpa sengkangnya
    A = [(x + s * r * (1 - C(g)[0]), b - r + r * C(g)[1]) for g in range(0, 136, 9)]; B = [(x + s * r * (1 - C(g)[0]), a + r - r * C(g)[1]) for g in range(0, 91, 9)]
    lebih = max(0, min(t, (A[-1][1] - a - 1.6 * d) / k)); A.append((A[-1][0] + s * k * lebih, A[-1][1] - k * lebih)); B.append((B[-1][0] + s * t, B[-1][1]))
    P = B[::-1] + A; P = [(q[0], a + b - q[1]) for q in P] if balik else P; P = [(q[1], q[0]) for q in P] if datar else P; K = v.K
    with K.lapis("BESI"), K.tag("besi"): v.poli(P, G["kusen"] if v.skala <= 12 else G["lihat"], c=W["besi"], tutup=False)
    K.catat("besi", p=v.P(P)); return P


def gantung(v, x, z0, z1, d=10, ke=1, ekor=None):
    """batang tegak yang digantung ke besi di atasnya dengan kait 180 derajat. x = pusat batang, z0 = ujung bawahnya, z1 = sisi luar atas, ke = arah kaitnya di gambar"""
    r = R_SENGKANG(d); e = ekor or max(4 * d, 65); c = z1 - d / 2 - r; P = [(x, z0), (x, c)] + [(x + ke * r * (1 - math.cos(math.radians(k))), c + r * math.sin(math.radians(k))) for k in range(15, 181, 15)] + [(x + ke * 2 * r, c - e)]
    with v.K.lapis("BESI"), v.K.tag("besi"): v.poli(P, G["besi_besar"] if v.skala <= 12 else G["besi"], c=W["besi"], tutup=False)
    v.K.catat("besi", p=v.P(P)); return P


def besi_plat(v, x0, x1, z0, z1, d=8, jarak=200, mulai=60, selimut=20, utama=True, ujung=("", ""), kaki=None, sampai=None):
    """besi plat dua lapis di potongannya: batang yang memanjang di gambar, plus ujung batang arah satunya tiap `jarak` mulai dari x0 + mulai. utama=True: yang memanjang di gambar itu lapisan paling luar.
    ujung = akhiran di (x0, x1): "" diterusin ke luar gambar, "kait": batang atas kaki 90 derajat ke bawah, batang bawah kait 180 derajat ke atas, dua-duanya di dalam balok tepi. x0 dan x1 = sisi luar kaitnya. sampai = batas kanan ujung batang arah satunya.
    Keluarannya (z batang bawah, z batang atas)"""
    q, r = (0, d) if utama else (d, 0); a, b = z0 + selimut + d / 2, z1 - selimut - d / 2; k = kaki or ekor90(d); g = min(7 * d, b - a - 2 * d); e = max(4 * d, 65); P, Q = [], []
    for i, (x, s) in enumerate(((x0, 1), (x1, -1))):
        A, B = ([(x, b - q - k), (x, b - q)], [(x + s * (1.6 * d + e), a + q + g), (x + s * 1.6 * d, a + q + g), (x + s * 1.6 * d, a + q)]) if ujung[i] == "kait" else ([(x, b - q)], [(x, a + q)]); P += A[::s]; Q += B[::s]
    besi(v, P, d); besi(v, Q, d, r=g / 2 if "kait" in ujung else None)
    m = sampai if sampai is not None else x1; X = [x0 + mulai + i * jarak for i in range(max(0, int((m - x0 - mulai - 15) // jarak) + 1))]; titik_besi(v, [(x, z, d) for x in X for z in (a + r, b - r)]); return a + q, b - q


def kode(v, x, z, no, dx, dy, lagi=()):
    """nomor besi. Sama dengan S.kode_besi, tapi garisnya boleh dari banyak batang sejenis"""
    S.kode_besi(v, x, z, no, dx, dy, lagi)


def kode_ke(v, P, no, X, Y, lewat=()):
    """nomor besi di letak kertas (X, Y). P: satu titik besi atau daftar titik yang nomornya sama.
    lewat: titik belok garisnya di kertas. Kalau diisi, garisnya jadi sisir: satu garis utama mendatar setinggi belokan pertama, cabangnya ke tiap batang"""
    K = v.K; T = [v.T(*q) for q in ([P] if isinstance(P[0], (int, float)) else P)]; J = list(lewat); r = 1.75; garis = lambda *q: K.poli(list(q), G["bantu"], W["besi"], tutup=False)
    def tepi(a): g = math.atan2(Y - a[1], X - a[0]); return X - r * math.cos(g), Y - r * math.sin(g)
    with K.lapis("NOTASI"), K.tag("kode besi"):
        if J:
            s = 1 if J[0][0] >= T[0][0] else -1; kaki = [(a[0] + s * abs(J[0][1] - a[1]) * .8, J[0][1]) for a in T]
            for a, q in zip(T, kaki): garis(a, q)
            garis(min(kaki, key=lambda q: q[0] * s), *J, tepi(J[-1]))
        else: [garis(a, tepi(a)) for a in T]
        for a in T: K.bulat(*a, .32, None, isi=W["besi"])
        K.bulat(X, Y, r, G["sedang"], W["besi"], "#fff"); K.teks(str(no), X, Y, 1.7, "cc", b=True, c=W["besi"])
    K.catat("kode besi", no=str(no))


# ================================================================== potongan beton
def beton_lama(v, bagian, kurang=(), w=None, jarak=1.1):
    """beton yang udah dicor: putih, diarsir miring. Beda dari beton baru yang abu-abu penuh"""
    L = gabung(bagian, kurang); K = v.K; w = w or (S.tebal_potong(v) if v.skala > 12 else .5)
    with K.lapis("GARIS POTONG"), K.tag("beton lama"): v.bidang(L, "#ffffff", None); v.arsir(L, 45, jarak, G["bantu"], ARSIR_LAMA); v.bidang(L, None, w)
    K.catat("beton lama", loops=[v.P(l) for l in L]); return L


def sisi_kasar(v, p, tinggi=.55, langkah=1.1):
    """permukaan beton lama yang dikasarkan: garis bergerigi. tinggi dan langkah mm kertas"""
    K = v.K; o = []
    P = v.P(p)
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        l = math.dist((x0, y0), (x1, y1)); n = max(2, int(l / langkah) * 2); ux, uy = (x1 - x0) / l, (y1 - y0) / l
        o += [(x0 + ux * l * i / n - uy * tinggi * (i % 2), y0 + uy * l * i / n + ux * tinggi * (i % 2)) for i in range(n + 1)]
    with K.lapis("GARIS POTONG"), K.tag("sisi kasar"): K.poli(o, G["lihat"], tutup=False)


def penampang(v, x0, z0, B, T, isi, kotak_sengkang, d_sk=8, ikat_=(), sisi_ikat=1, lama=False, catat=True, pojok=(0, 1), kait_=True):
    """potongan melintang satu batang beton: badan, besi, sengkang, dan ikat. B lebar, T tinggi di gambar. isi: (nomor, x, z, d).
    ikat_: letak besi ikat sepanjang sisi yang lebih panjang"""
    k = K4(x0, z0, x0 + B, z0 + T); beton_lama(v, [k]) if lama else S.beton(v, [k])
    if kotak_sengkang: a, b, c, d = kotak_sengkang; sengkang(v, x0 + a, z0 + b, x0 + c, z0 + d, d_sk, pojok, kait_)
    for q in ikat_:
        if T >= B: ikat(v, z0 + q, x0 + kotak_sengkang[0], x0 + kotak_sengkang[2], d_sk, sisi_ikat, datar=True)
        else: ikat(v, x0 + q, z0 + kotak_sengkang[1], z0 + kotak_sengkang[3], d_sk, sisi_ikat)
    titik_besi(v, [(x0 + a, z0 + b, d) for _, a, b, d in isi])


def irisan(p, x0, z0, x1, z1):
    """bagian bentuk p yang ada di dalam kotak. Dipakai buat jendela detail, supaya yang di luar gambar nggak ikut kecatat"""
    for i, k, s in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        o = []
        for a, b in zip(p, p[1:] + p[:1]):
            da, db = (a[i] - k) * s, (b[i] - k) * s
            if da >= 0: o.append(a)
            if (da < 0) != (db < 0): t = da / (da - db); o.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        p = o
        if not p: return []
    return p


def patah(v, x0, z0, x1, z1, t=1.5, lebih=1.6):
    """garis potong gambar yang diteruskan: garis tipis dengan tanda patah di tengah, keluar sedikit dari tepi beton. t dan lebih mm kertas"""
    (a, b), (c, d) = v.T(x0, z0), v.T(x1, z1); l = math.dist((a, b), (c, d)) or 1; ux, uy = (c - a) / l, (d - b) / l
    with v.K.lapis("NOTASI"): S.garis_putus(v.K, a - ux * lebih, b - uy * lebih, c + ux * lebih, d + uy * lebih, t)


def tiang(v, x, z0, z1, D=300, masuk=75, n=5, d=13, spiral=8, jarak=200, selimut=50, sebar=0, lama=True, putus=True, panjang_stek=None):
    """tiang bor dipotong tengahnya. z1 = sisi atas kepala tiang, z0 = batas gambarnya. Besi tiang diteruskan ke pile cap, ujungnya disebar keluar"""
    k = [K4(x - D / 2, z0, x + D / 2, z1)]; beton_lama(v, k) if lama else S.beton(v, k); K = v.K; r = D / 2 - selimut - spiral - d / 2; m = panjang_stek or 300; X = [-r, -r * .45, r * .35, r]
    for q in X:
        u = q / r * sebar; besi(v, [(x + q, z0 + 12), (x + q, z1 - 20), (x + q + u, z1 + m - 40)] if sebar else [(x + q, z0 + 12), (x + q, z1 + m)], d)
    z = z1 - 60; R = r + d / 2 + spiral / 2
    with K.lapis("BESI"), K.tag("besi"):
        while z - jarak * .5 > z0 + 10: v.poli([(x - R, z), (x + R, z - jarak * .5)], G["lihat"], c=W["besi"], tutup=False); z -= jarak
    if putus: patah(v, x - D / 2, z0, x + D / 2, z0)


# ================================================================== rangka baja ringan dan hollow
def c75(v, p, q, t=75, bibir=10, w=None, isi="#ffffff", sisi=1, c="#000"):
    """batang C dilihat dari samping: dua tepi dan garis bibirnya. sisi = bibirnya kelihatan (1) atau di belakang (-1, putus)"""
    (x1, y1), (x2, y2) = p, q; l = math.dist(p, q); nx, ny = -(y2 - y1) / l, (x2 - x1) / l; f = lambda a, s: (a[0] + nx * s, a[1] + ny * s)
    v.poli([f(p, t / 2), f(q, t / 2), f(q, -t / 2), f(p, -t / 2)], w or G["lihat"], isi=isi, c=c)
    if t * v.k > 1.6:
        for s in (t / 2 - bibir, bibir - t / 2): v.poli([f(p, s), f(q, s)], G["arsir"] if v.skala > 12 else G["bantu"], c=c, tutup=False, pola=None if sisi > 0 else "halus")


def c75_ujung(v, x, z, t=75, b=35, bibir=10, tebal=.75, putar=0, c="#000"):
    """batang C dipotong melintang. x, z = tengah badannya"""
    a = math.radians(putar); f = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a))
    v.poli([f(b, t / 2 - bibir), f(b, t / 2), f(0, t / 2), f(0, -t / 2), f(b, -t / 2), f(b, bibir - t / 2)], G["besi_besar"] if v.skala <= 12 else G["kusen"], c=c, tutup=False)


def reng_ujung(v, x, z, t=30, b=60, putar=0, c="#000"):
    """reng topi baja ringan dipotong melintang. x, z = tengah kakinya"""
    a = math.radians(putar); f = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a))
    v.poli([f(*q) for q in ((-b / 2, 0), (-b * .3, 0), (-b * .17, t), (b * .17, t), (b * .3, 0), (b / 2, 0))], G["kusen"] if v.skala <= 12 else G["lihat"], c=c, tutup=False)


def sekrup(v, x, z, putar=0, panjang=20, d=5, c="#000"):
    """sekrup baja ringan dari samping: kepala segi enam di x, z, batangnya ke arah putar (derajat, 0 = kanan)"""
    a = math.radians(putar); f = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a))
    v.poli([f(-5, -5), f(0, -5), f(0, 5), f(-5, 5)], G["bantu"], isi="#222", c=c); v.poli([f(0, 0), f(panjang, 0)], G["kusen"], c=c, tutup=False)


def titik_sekrup(v, P, r=.55):
    """sekrup dari muka: lingkaran kecil bersilang. r mm kertas"""
    for x, z in P: a, b = v.T(x, z); v.K.bulat(a, b, r, G["bantu"], isi="#fff"); v.K.garis(a - r * .6, b, a + r * .6, b, G["bantu"]); v.K.garis(a, b - r * .6, a, b + r * .6, G["bantu"])


def baut_tanam(v, x, z, panjang=100, d=12, putar=-90):
    """dinabolt: mur dan ring di muka benda, batangnya masuk ke beton. x, z = muka benda yang dijepit, putar arah masuknya"""
    a = math.radians(putar); f = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a)); q = d / 2
    with v.K.lapis("BESI"), v.K.tag("baut"):
        v.poli([f(0, -q), f(panjang, -q), f(panjang, q), f(0, q)], G["bantu"], isi="#555"); v.poli([f(-3, -d), f(0, -d), f(0, d), f(-3, d)], G["bantu"], isi="#fff"); v.poli([f(-3 - d * .8, -d * .85), f(-3, -d * .85), f(-3, d * .85), f(-3 - d * .8, d * .85)], G["bantu"], isi="#222"); v.poli([f(-3 - d * .8, 0), f(-3 - d * 1.5, 0)], G["kusen"], tutup=False)


def ruas_tulis(K, x, y0, y1, t, sisi=1, h=None, b=False):
    """garis ukuran tegak yang tulisannya bukan angka, misalnya nama daerah sengkang. Semua mm kertas. sisi = tulisannya di kanan (1) atau kiri (-1)"""
    t = t if isinstance(t, (list, tuple)) else [t]; h = h or H["ukuran"]
    with K.lapis("DIMENSI"), K.tag("ukur"):
        K.garis(x, y0, x, y1, G["bantu"]); [K.garis(x - 1, y + 1, x + 1, y - 1, G["sedang"]) for y in (y0, y1)]
    with K.lapis("TEKS"), K.tag("ruas"):
        for i, q in enumerate(t): K.teks(q, x + sisi * 1.8, (y0 + y1) / 2 + (i - (len(t) - 1) / 2) * h * 1.5, h, "cl" if sisi > 0 else "cr", b=b and i == 0)


def ruas_datar(K, x0, x1, y, t, sisi=-1, h=None, b=False):
    """garis ukuran mendatar yang tulisannya bukan angka, misalnya TUMPUAN 1/4 BENTANG. sisi = tulisannya di atas (-1) atau bawah (1) garisnya"""
    t = t if isinstance(t, (list, tuple)) else [t]; h = h or H["ukuran"]; n = len(t)
    with K.lapis("DIMENSI"), K.tag("ukur"):
        K.garis(x0, y, x1, y, G["bantu"]); [K.garis(x - 1, y + 1, x + 1, y - 1, G["sedang"]) for x in (x0, x1)]
    with K.lapis("TEKS"), K.tag("ruas"):
        for i, q in enumerate(t): K.teks(q, (x0 + x1) / 2, y + (-(n - i) * h * 1.5 + h * .35 if sisi < 0 else (i + 1) * h * 1.5 - h * .35), h, "cc", b=b and i == 0)


def kait180(q, arah, d, turun=1, miring=1.0):
    """titik tambahan di ujung batang mendatar supaya jadi kait 180 derajat. q = ujung batangnya, arah = ke mana batangnya jalan (1 kanan, -1 kiri), turun = kaitnya ke bawah (1) atau ke atas (-1).
    miring = berapa bagian kaitnya yang kelihatan dari samping, kurang dari 1 kalau kaitnya dimiringkan"""
    g = 7 * d * miring; e = max(4 * d, 65); return [(q[0], q[1] - turun * g), (q[0] - arah * e, q[1] - turun * g)]


def busur_kait(x, z, r, a0, a1, ekor=0, n=8):
    """titik lengkung kait di ujung batang: pusat (x, z), jari-jari r, dari sudut a0 ke a1 (derajat, 0 = kanan, 90 = atas), diteruskan ekor lurus"""
    s = 1 if a1 > a0 else -1; P = [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), z + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]; g = math.radians(a1)
    return P + ([(P[-1][0] - s * math.sin(g) * ekor, P[-1][1] + s * math.cos(g) * ekor)] if ekor else [])


def sengkang_lama(v, x0, z0, x1, z1, d=8):
    """sengkang di dalam beton yang sudah dicor: garis abu-abu tipis"""
    q = d / 2
    with v.K.lapis("BESI"), v.K.tag("besi lama"): v.poli(tekuk(K4(x0 + q, z0 + q, x1 - q, z1 - q), R_SENGKANG(d), True), G["sedang"], c="#555", tutup=False)


CONTOH = {                                                                      # contoh kecil buat legenda, K di (x, y) = pojok kiri tengah, lebar 6 mm
    "beton baru": lambda K, x, y: K.kotak(x, y - 1.3, x + 6, y + 1.3, G["lihat"], isi=W["beton"]),
    "beton lama": lambda K, x, y: (K.kotak(x, y - 1.3, x + 6, y + 1.3, None, isi="#ffffff"), K.banyak(arsir([K4(x, y - 1.3, x + 6, y + 1.3)], 45, 1.1), G["bantu"], ARSIR_LAMA), K.kotak(x, y - 1.3, x + 6, y + 1.3, G["lihat"])),
    "besi": lambda K, x, y: (K.bulat(x + 1.4, y, .8, None, isi=W["besi"]), K.garis(x + 3, y, x + 6, y, G["kusen"], W["besi"])),
    "besi lama": lambda K, x, y: K.bulat(x + 3, y, .65, G["bantu"], "#555", "#fff"),
    "besi di bawah": lambda K, x, y: K.garis(x, y, x + 6, y, G["lihat"], W["besi"], pola="halus"),
    "di atas": lambda K, x, y: K.garis(x, y, x + 6, y, G["sedang"], pola="putus")}


def legenda_baris(K, x, y, isi, jarak=4.5, h=None):
    """legenda satu baris mendatar. isi: (nama di CONTOH, tulisan). y = tengah barisnya"""
    h = h or H["ukuran"]
    for n, t in isi:
        with K.lapis("NOTASI"), K.tag("legenda"): CONTOH[n](K, x, y)
        with K.lapis("TEKS"), K.tag("legenda"): K.teks(t, x + 7.2, y, h, "cl")
        x += 7.2 + lebar(t, h) + jarak
    return x


def pecah(t, h, w):
    """tulisan dipecah jadi baris yang muat di lebar w mm kertas"""
    o = [""]
    for k in str(t).split():
        if o[-1] and lebar(o[-1] + " " + k, h) > w: o.append(k)
        else: o[-1] = (o[-1] + " " + k).strip()
    return o


def catatan_kolom(K, x, y, isi, w, kol=2, sela=4, judul_="CATATAN", bawah=285.5, h=None):
    """catatan bernomor yang dibagi ke beberapa kolom sejajar, nomornya nerus. Dibagi supaya tinggi kolomnya rata. w = lebar satu kolom"""
    h = h or H["ukuran"]; P = [pecah(t, h, w - 5) for t in isi]; T = [len(q) * h * 1.55 + .8 for q in P]; y0 = y + (H["sub"] + 2.2 if judul_ else 0); muat = sum(T) / kol
    while True:                                                                 # naikin batas tingginya sampai semua catatan muat di jumlah kolomnya
        R = [[]]; t = 0
        for i, q in enumerate(T):
            if R[-1] and t + q > muat + 1e-6: R.append([]); t = 0
            R[-1].append(i); t += q
        if len(R) <= kol: break
        muat += .5
    akhir = y0 + muat - .8 - h * .55                                            # kaki huruf baris terakhir, tanpa jarak ke catatan berikutnya
    if akhir > bawah + 1: print("! catatan lewat bawah: %.1f" % akhir)
    with K.lapis("TEKS"), K.tag("catatan"):
        if judul_: K.teks(judul_, x, y, H["sub"], "tl", b=True)
        for c, I in enumerate(R):
            v = y0; a = x + c * (w + sela)
            for i in I:
                K.teks("%d." % (i + 1), a, v, h, "tl")
                for q in P[i]: K.teks(q, a + 4, v, h, "tl"); v += h * 1.55
                v += .8
    return y0 + muat


# ================================================================== tabel
def jadwal(K, x, y, kolom, baris, h=None, kepala=6.2, judul_=None, tag="tabel"):
    """tabel yang selnya boleh berisi gambar. kolom: (judul, lebar). baris: (tinggi mm, [isian]). isian: tulisan, (tulisan, dict gaya), fungsi f(x0, y0, x1, y1), atau daftar isian (selnya dibagi rata). kepala=0: tanpa baris judul. Keluarannya letak bawah"""
    h = h or H["ukuran"]; L = sum(w for _, w in kolom); X = [x]
    if judul_:
        with K.lapis("TEKS"): K.teks(judul_, x, y, H["sub"], "tl", b=True); y += H["sub"] + 2
    for _, w in kolom: X.append(X[-1] + w)
    def tulis(t, a, b, y0, y1, h_=None, b_=False, j="cc", c="#000"):
        h_ = h_ or h; o = []
        for q in str(t).split("\n"):
            k = ""
            for w in q.split():
                if k and lebar(k + " " + w, h_) > b - a - 1.8: o.append(k); k = w
                else: k = (k + " " + w).strip()
            o.append(k)
        with K.lapis("TEKS"), K.tag(tag):
            for i, q in enumerate(o): K.teks(q, (a + b) / 2 if j == "cc" else a + 1, (y0 + y1) / 2 + (i - (len(o) - 1) / 2) * h_ * 1.5, h_, j, b=b_, c=c)
    def sel(q, a, b, y0, y1, tebal):
        if callable(q): q(a, y0, b, y1)
        elif isinstance(q, list):
            n = len(q)
            for i, z in enumerate(q):
                p, r = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                if i:
                    with K.lapis("NOTASI"), K.tag(tag): K.garis(p, y0, p, y1, G["arsir"])
                sel(z, p, r, y0, y1, tebal)
        elif isinstance(q, tuple): tulis(q[0], a, b, y0, y1, **q[1])
        elif q not in (None, ""): tulis(q, a, b, y0, y1, b_=tebal)
    for i, (t, isi) in enumerate(([(kepala, [k for k, _ in kolom])] if kepala else []) + list(baris), 0 if kepala else 1):
        with K.lapis("LANTAI"), K.tag(tag): K.kotak(x, y, x + L, y + t, None, isi="#ececec" if i == 0 else "#ffffff")
        with K.lapis("NOTASI"), K.tag(tag):
            K.kotak(x, y, x + L, y + t, G["bantu"])
            for q in X[1:-1]: K.garis(q, y, q, y + t, G["bantu"])
        for a, b, q in zip(X, X[1:], isi): sel(q, a, b, y, y + t, i == 0)
        y += t
    return y


def bentuk_besi(K, x0, y0, x1, y1, p, d=10, tulis=None, tutup=False, tepi=3.4, sengkang_=False):
    """satu bentuk bengkokan di dalam kotak x0..y1 kertas, tiap sisi ditulis panjang luarnya. tulis = panjang yang ditulis kalau bukan panjang gambarnya. Bentuk yang panjang dipendekin, nggak berskala"""
    P = [p[0]] + [q for a, q in zip(p, p[1:]) if math.dist(a, q) > 1e-6]; a0, b0, a1, b1 = batas([P]); L = [round(math.dist(a, b)) for a, b in zip(P, P[1:])]; N = tulis or L
    lw, lh = x1 - x0 - 2 * tepi - 5, y1 - y0 - 2 * tepi; sx = lw / max(1, a1 - a0); sz = lh / max(1, b1 - b0); s = min(sx, sz)
    sx, sz = min(sx, s * 5), min(sz, s * 5); f = lambda q: ((x0 + x1) / 2 + (q[0] - (a0 + a1) / 2) * sx, (y0 + y1) / 2 - (q[1] - (b0 + b1) / 2) * sz); Q = [f(q) for q in P]
    with K.lapis("BESI"), K.tag("besi"): K.poli(Q, G["besi"], W["besi"], tutup=False)
    h = H["kecil"]; T = []; hit = lambda k: sum(S.kena_kotak(a, b, k) for a, b in zip(Q, Q[1:])) + sum(min(k[2], t[2]) - max(k[0], t[0]) > -.2 and min(k[3], t[3]) - max(k[1], t[1]) > -.2 for t in T)
    with K.lapis("TEKS"), K.tag(tag_bentuk):
        for (a, b), (c, e), n in zip(Q, Q[1:], N):
            if n in (None, ""): continue
            t = str(n); w = lebar(t, h); mx, my = (a + c) / 2, (b + e) / 2; l = math.dist((a, b), (c, e)) or 1; nx, ny = -(e - b) / l, (c - a) / l; C = []
            for g in (0, .22, -.22, .4, -.4):
                for sisi in (1, -1):
                    for jauh in (0, .8, 1.8): u = abs(nx) * w / 2 + abs(ny) * h / 2 + .55 + jauh; C.append((mx + (c - a) * g + nx * sisi * u, my + (e - b) * g + ny * sisi * u))
            kotak = lambda q: (q[0] - w / 2 - .15, q[1] - h / 2 - .15, q[0] + w / 2 + .15, q[1] + h / 2 + .15)
            baik = min(C, key=lambda q: (hit(kotak(q)) + 3 * (q[0] - w / 2 < x0 + .3 or q[0] + w / 2 > x1 - .3 or q[1] - h / 2 < y0 + .3 or q[1] + h / 2 > y1 - .3), C.index(q))); T.append(kotak(baik)); K.teks(t, *baik, h, "cc")


tag_bentuk = "bentuk besi"


def tabel_bentuk(K, x, y, baris, judul_="BESI DI LEMBAR INI", w=(9, 44, 14, 24, 35), t=10.5, bawah=None):
    """tabel besi lembar detail. baris: (nomor, bentuk | (bentuk, tulisan sisi) | None, besi, jumlah atau jarak, dipasang di mana). None = lurus menerus. Panjang potongnya di BBS"""
    def gambar_(p):
        def f(a, b, c, e):
            if p is None:
                with K.lapis("BESI"), K.tag("besi"): K.garis(a + 5, (b + e) / 2, c - 5, (b + e) / 2, G["besi"], W["besi"])
                return
            q, n = p if isinstance(p, tuple) else (p, None); bentuk_besi(K, a, b, c, e, q, tulis=n)
        return f
    def nomor_(n):
        def f(a, b, c, e):
            with K.lapis("NOTASI"), K.tag("kode besi"): K.bulat((a + c) / 2, (b + e) / 2, 1.95, G["sedang"], W["besi"], "#fff"); K.teks(str(n), (a + c) / 2, (b + e) / 2, 1.8, "cc", b=True, c=W["besi"])
        return f
    kiri = dict(j="cl"); R = [(q[5] if len(q) > 5 else t, [nomor_(q[0]), gambar_(q[1]), q[2], q[3], (q[4], kiri)]) for q in baris]
    return jadwal(K, x, y, list(zip(("NO", "BENTUK, MM", "BESI", "JUMLAH, JARAK", "DIPASANG DI"), w)), R, judul_=judul_, kepala=5)
