"""simbol_tangga.py: tangga beton berbordes, railing kaca rangka plat, dan benda luar (roster, talang rangka hollow, kolam). Umum buat semua proyek, nggak ada data proyek di sini.

v = Pandang, satuan mm asli. u = arah mendatar potongan, z = ketinggian.
Jalur = satu jalur anak tangga lurus. Tangga berbelok = beberapa Jalur yang disatuin lewat bordesnya di satu panggilan S.beton.
"""
import math
from kertas import G, H, W, batas, geser, halus, lebar
import simbol as S

K4 = S.kotak4
KAYU, BESI_ISI, KACA_ISI = "#ead9bd", "#8a8a8a", "#d5e8f1"


# ================================================================== bentuk
class Jalur:
    """satu jalur anak tangga beton dilihat dari samping, naik ke arah u besar.
    muka = muka tanjakan pertama, n = jumlah injakan, t = tanjakan, i = injakan, bawah = level jadi sebelum tanjakan pertama.
    jadi = tebal bahan jadi (level cor = level jadi - jadi), plat = tebal plat miring diukur tegak lurus.
    Garis bawah plat ditarik sejajar garis pojok dalam anak tangga, jadi tebal di titik paling tipis selalu = plat"""
    def __init__(s, muka, n, t, i, bawah, jadi=50, plat=150):
        s.muka, s.n, s.t, s.i, s.bawah, s.jadi, s.plat = muka, n, t, i, bawah, jadi, plat
        s.atas = bawah + (n + 1) * t; s.ujung = muka + n * i; s.sudut = math.atan2(t, i); s.tegak = plat / math.cos(s.sudut); s.derajat = math.degrees(s.sudut)

    def ffl(s, k): return s.bawah + k * s.t                                     # k = 1..n, 0 = lantai atau bordes di bawahnya, n + 1 = bordes di atasnya
    def cor(s, k): return s.ffl(k) - s.jadi
    def u(s, k): return s.muka + (k - 1) * s.i                                  # muka tanjakan ke-k
    def alas(s, u, d=0): return s.cor(0) + (u - s.muka) / s.i * s.t - s.tegak + d / math.cos(s.sudut)       # garis sejauh d (tegak lurus) dari sisi bawah plat
    def di(s, z, d=0): return s.muka + (z - s.cor(0) + s.tegak - d / math.cos(s.sudut)) / s.t * s.i          # kebalikan alas
    def hidung(s, u, h=0): return s.ffl(1) + (u - s.muka) / s.i * s.t + h       # garis lewat semua ujung injakan, dinaikin h
    def pojok(s, u, h=0): return s.ffl(0) + (u - s.muka) / s.i * s.t + h        # garis lewat semua pojok dalam, dinaikin h
    def sejajar(s, u, d): return u - d * math.sin(s.sudut), s.alas(u) + d * math.cos(s.sudut)                # titik tegak lurus sejauh d dari sisi bawah di u

    def badan(s, bawah_atas):
        """beton jalur ini sampai sisi bawahnya ketemu bidang datar bawah_atas (sisi bawah bordes atau plat di ujung atas)"""
        u1 = s.di(bawah_atas); a = s.cor(s.n + 1); P = [(s.muka, s.cor(0)), (s.muka, s.alas(s.muka)), (u1, bawah_atas), (u1, a)]
        if u1 < s.ujung: P[-1:] = [(s.ujung, bawah_atas), (s.ujung, a)]
        else: P.append((s.ujung, a))
        for k in range(s.n, 0, -1): P += [(s.u(k + 1), s.cor(k)), (s.u(k), s.cor(k))]
        return P

    def besi(s, bawah, atas, pangkal, ujung, selimut=20, d=10, bagi=250, atas_pj=None, anak=None, lantai=None, tepi=None, silang=None):
        """besi satu jalur di dalam betonnya: {nama: [daftar titik, ...]}, titik mm. "pembagi", "silang pangkal", "silang ujung", dan "ujung anak" = titik ujung batang.
        bawah, atas = tebal plat di pangkal dan di ujung. pangkal, ujung = u paling luar besinya (di dalam balok penumpu).
        silang = jarak batang arah satunya di dalam bordes (besi pokok jalur sebelah), bawaannya sama dengan bagi.
        Di dua lipatan besinya nyilang: besi bawah lurus terus sampai sisi atas bordes, besi atas turun ke sisi bawahnya.
        Jangan pernah satu batang nikung ikut lipatan dalam: waktu ketarik dia nyongkel selimut beton di situ.
        lantai = (muka dalam balok, panjang masuk plat): ujung atasnya balok lantai, bukan bordes. Besi bawah masuk balok lalu ditekuk naik, besi atas plat lantai turun ke tangga.
        tepi = dict(d, sengkang=(d, jarak), pangkal=(u luar, u muka), ujung=(u muka, u luar)): balok tersembunyi di pinggir plat yang nggak ada baloknya, setebal plat"""
        c = selimut + d / 2; d1, d2 = c, s.plat - c; cs = math.cos(s.sudut); g = lambda u, q: (u, s.alas(u, q)); L = (atas_pj or (s.ujung - s.muka) / 4 + 200) * cs; silang = silang or bagi
        zb0, zt0, zb1, zt1 = s.cor(0) - bawah + c, s.cor(0) - c, s.cor(s.n + 1) - atas + c, s.cor(s.n + 1) - c
        ub0, us0, un0 = s.di(zb0, d1), s.di(zb0, d2), s.di(zt0, d1 + d); ut1, us1 = s.di(zt1, d1), s.di(zb1, d2)
        O = {"pokok": [[(pangkal, zb0 + min(80, bawah - 2 * c)), (pangkal, zb0), (ub0, zb0), (ut1, zt1), (ujung, zt1), (ujung, zt1 - 100)]],
             "atas pangkal": [[(max(pangkal + 15, us0 - 300), zb0 + d), (us0 + 10, zb0 + d), g(s.muka + L, d2)], [(pangkal, zt0 - 80), (pangkal, zt0), (un0, zt0)]],
             "atas ujung": [[(ujung - 14, zb1 + 80), (ujung - 14, zb1), (us1, zb1), g(us1 - L, d2)]]}
        akhir = us1
        if lantai:
            mb, pj = lantai; uf = s.di(zt1, d2); akhir = mb; ut1 = mb; O["pokok"][0][3:] = [g(ujung, d1), (ujung, zt1 - d)]; O["atas ujung"] = [[(ujung + pj, zt1), (uf, zt1), g(mb - L, d2)]]
        m = lambda a, b, z, j: [(a + (k + .5) * (b - a) / max(1, round((b - a) / j)), z) for k in range(max(1, round((b - a) / j)))] if b - a > 90 else []
        O["pembagi"] = [g(ub0 + 90 + k * bagi * cs, d1 + d) for k in range(int((ut1 - ub0 - 130) / cs / bagi) + 1)] + [g(s.muka + L - (60 + k * bagi) * cs, d2 - d) for k in range(int(L / cs / bagi) + 1)] + [g(akhir - (90 + k * bagi) * cs, d2 - d) for k in range(int(L / cs / bagi) + 1)]
        O["silang pangkal"] = m(pangkal + 60, s.muka - 40, zb0 + 2 * d, silang) + m(pangkal + 60, s.muka - 40, zt0 - d, silang); O["silang ujung"] = [] if lantai else m(us1 + 60, ujung - 60, zb1 + d, silang) + m(ut1 + 60, ujung - 60, zt1 - d, silang); O["anak"], O["ujung anak"] = [], []
        if anak:                                                                     # satu L tiap anak tangga, ekornya masuk ke plat miring
            r = selimut + anak[0] / 2
            for k in range(1, s.n + 1): z = s.cor(k) - r; O["anak"].append([(s.u(k) + r, s.alas(s.u(k) + r, d2 - 20)), (s.u(k) + r, z), (s.u(k + 1) + 40, z)]); O["ujung anak"].append((s.u(k) + r + anak[0], z - anak[0]))
        if tepi:
            ds, j = tepi["sengkang"]; r = selimut + ds + tepi["d"] / 2; (a0, a1), (b0, b1) = tepi["pangkal"], tepi["ujung"]; za = s.cor(0) - bawah + r; ua = max(s.di(za, r), a0 + 1)
            O["tepi bawah"] = [[(a0, za), (ua, za), g(b1, r), (b1, s.alas(b1, r) + 150)]]; O["tepi atas"] = [[(a0, s.alas(a0, s.plat - r) - 0), g(b1, s.plat - r)] if s.alas(a0, s.plat - r) > za + 40 else [(a0, za + 60), (s.di(za + 60, s.plat - r), za + 60), g(b1, s.plat - r)]]
            q = selimut + ds / 2; O["sengkang tepi"] = [[s.sejajar(u, q), s.sejajar(u, s.plat - q)] for u in [a1 + 50 + k * j * cs for k in range(int((b0 - a1 - 60) / cs / j) + 1)]]
        return O


def judul_rinci(K, x, y, nama, skala, no, lembar, panjang=None):
    """judul detail skala 1:1 dan 1:2, batang skalanya 2 cm. Skala lain pakai S.judul"""
    r, a = 4.8, x + 11.6; h = H["judul_detail"]; L = panjang or max(lebar(nama, h) * 1.08, 40); s = 20 / skala; x0 = a + 18
    with K.lapis("TEKS"), K.tag("judul"):
        K.bulat(x + r, y, r, G["lihat"], isi="#fff"); K.garis(x, y, x + 2 * r, y, G["bantu"]); K.teks(no, x + r, y - 1.8, 2.5, "cc", b=True); K.teks(lembar, x + r, y + 1.7, H["kecil"], "cc")
        K.teks(nama, a, y - 1.2, h, "bl", b=True); K.garis(a, y, a + L, y, G["kusen"]); K.teks("SKALA 1:%d" % skala, a, y + 2.7, H["label"], "cl")
        for i in range(2): K.kotak(x0 + i * s / 2, y + 2.1, x0 + (i + 1) * s / 2, y + 3.2, G["bantu"], isi="#000" if i == 0 else "#fff")
        K.teks("0", x0 - 1.4, y + 2.7, H["kecil"], "cc"); K.teks("20 MM", x0 + s + 1, y + 2.7, H["kecil"], "cl")
    K.catat("judul", nama=nama, skala=skala, no=no)


# ================================================================== potongan tangga
def injakan_spc(v, J, sampai=None, tebal=5, hidung=(30, 20), dari=1, awal=None):
    """bahan jadi tiap injakan: adukan rata di atas beton, SPC, dan hidung profil L. sampai = ujung bahan jadi di bordes atas, awal = mulainya bahan jadi di bidang bawah"""
    K = v.K; T = [(J.u(k), J.u(k + 1), J.ffl(k)) for k in range(dari, J.n + 1)]
    if sampai: T.append((J.ujung, sampai, J.ffl(J.n + 1)))
    if awal is not None: T.insert(0, (awal, J.muka, J.ffl(0)))
    for a, b, z in T: S.lantai_potong(v, a, b, z - J.jadi, z, tebal)
    for a, b, z in T:
        if a != awal: hidung_l(v, a, z, hidung)


def hidung_l(v, a, z, hidung=(30, 20), balik=False):
    """profil L di ujung injakan. a = muka tanjakan, z = level jadi, hidung = (datar, turun). balik: injakannya di sisi a kecil (tepi samping)"""
    s = -1 if balik else 1
    with v.K.lapis("GARIS POTONG"), v.K.tag("hidung tangga"): v.poli([(a - 2 * s, z - hidung[1]), (a - 2 * s, z + 2), (a + hidung[0] * s, z + 2), (a + hidung[0] * s, z - 1), (a + 1 * s, z - 1), (a + 1 * s, z - hidung[1])], None, isi="#222")


def ukur_miring(v, P, jarak, h=None, isi=None, garis=1.2):
    """rantai ukuran sejajar garis miring. P = titik-titik di satu garis lurus (mm asli), jarak = geser tegak lurus di kertas (minus = sisi satunya).
    isi = tulisan pengganti angka hitungannya, None = panjang aslinya"""
    K = v.K; h = h or H["ukuran"]; Q = [v.T(*p) for p in P]; (x0, y0), (x1, y1) = Q[0], Q[-1]
    if x1 < x0: P, Q = P[::-1], Q[::-1]; isi = isi and isi[::-1]; (x0, y0), (x1, y1) = Q[0], Q[-1]
    L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L; nx, ny = -uy * jarak, ux * jarak; s = 1 if jarak > 0 else -1; sudut = -math.degrees(math.atan2(uy, ux)); R = [(x + nx, y + ny) for x, y in Q]
    with K.lapis("DIMENSI"), K.tag("ukuran serong"):
        K.garis(R[0][0] - ux * garis, R[0][1] - uy * garis, R[-1][0] + ux * garis, R[-1][1] + uy * garis, G["bantu"])
        for (a, b), (c, d) in zip(Q, R):
            K.garis(a + nx / abs(jarak) * 1.0, b + ny / abs(jarak) * 1.0, c - uy * s * 1.0, d + ux * s * 1.0, G["arsir"], c="#777"); K.garis(c - (ux - uy) * .8, d - (uy + ux) * .8, c + (ux - uy) * .8, d + (uy + ux) * .8, G["lihat"])
        for i, ((p, q), (a, b)) in enumerate(zip(zip(P, P[1:]), zip(R, R[1:]))): K.teks(isi[i] if isi else "%d" % round(math.dist(p, q)), (a[0] + b[0]) / 2 + uy * h * .95, (a[1] + b[1]) / 2 - ux * h * .95, h, "cc", rot=sudut, latar=True)


def railing_samping(v, P, tiang, atas=1000, rel=285, kayu=30, plat=10, w=None, c="#444", kaca=True, ujung=(0, 0), t_tiang=None):
    """railing kaca dilihat dari samping. P = garis lantai (u, z) tempat tingginya diukur tegak, boleh patah. tiang = [(u, z kaki)].
    Isinya kaca diarsir, rel bawah plat besi, tiang plat besi, dan pegangan kayu di atas kacanya"""
    K = v.K; w = w or G["sedang"]; q = lambda h: [(u, z + h) for u, z in P]
    if kaca:
        l = q(rel) + q(atas - kayu)[::-1]
        with K.lapis("HATCH"), K.tag("kaca"): v.bidang([l], W["kaca"]); S.arsir_bahan(v, [l], "kaca")
    zt = lambda u: S.z_di([(a, b) for a, b in P], u)
    with K.lapis("SANITAIR"), K.tag("railing"):
        for a, b, isi in ((rel - plat, rel, BESI_ISI), (atas - kayu, atas, KAYU)): v.poli(q(a) + q(b)[::-1], w, c=c, isi=isi)
        for u, z in tiang: v.kotak(u - (t_tiang or plat) / 2, z, u + (t_tiang or plat) / 2, zt(min(max(u, P[0][0]), P[-1][0])) + atas - kayu, w, c=c, isi=BESI_ISI)


def pagar_samping(v, x0, z0, x1, z1, tengah=None, plat=10, w=None, c="#444", engsel=None):
    """daun pagar rangka plat besi isi kaca dari depan. tengah = tinggi rel tengah dari z0. engsel = 'kiri' atau 'kanan': garis bukaannya, ujung runcing di sisi engsel"""
    K = v.K; w = w or G["sedang"]; S.kaca_depan(v, x0 + plat, z0 + plat, x1 - plat, z1 - plat)
    with K.lapis("SANITAIR"), K.tag("railing"):
        for k in ((x0, z0, x1, z0 + plat), (x0, z1 - plat, x1, z1), (x0, z0, x0 + plat, z1), (x1 - plat, z0, x1, z1)): v.kotak(*k, w, c=c, isi=BESI_ISI)
        if tengah: v.kotak(x0 + plat, z0 + tengah - plat, x1 - plat, z0 + tengah, w, c=c, isi=BESI_ISI)
        if engsel: e, b = (x0, x1) if engsel == "kiri" else (x1, x0); v.poli([(b, z1 - plat), (e, (z0 + z1) / 2), (b, z0 + plat)], G["arsir"], c="#555", tutup=False, pola="halus")


def pegangan_potong(v, x, z, b=50, h=30, r=10, alur=(10, 10)):
    """pegangan kayu kepotong melintang. x = tengahnya, z = sisi atas, r = bulat sudut atas, alur (lebar, dalam) di sisi bawah buat ujung kaca"""
    q = lambda cx, a0: [(cx + r * math.cos(math.radians(a)), z - r + r * math.sin(math.radians(a))) for a in range(a0, a0 - 91, -15)]; a, d = alur
    P = [(x - b / 2, z - h)] + q(x - b / 2 + r, 180) + q(x + b / 2 - r, 90) + [(x + b / 2, z - h), (x + a / 2, z - h), (x + a / 2, z - h + d), (x - a / 2, z - h + d), (x - a / 2, z - h)]
    with v.K.lapis("GARIS POTONG"), v.K.tag("railing"): v.poli(P, G["potong_kecil"], isi=KAYU); S.arsir_bahan(v, [P], "kayu")


def kaca_potong(v, x, z0, z1, t=8):
    """lembar kaca kepotong, tegak"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("kaca"): v.kotak(x - t / 2, z0, x + t / 2, z1, G["sedang"], c=W["garis_kaca"], isi=KACA_ISI)


def rel_potong(v, x, z, b=50, t=10, kaca=8, siku=12, karet=3):
    """rel bawah plat besi kepotong melintang, kacanya berdiri di karet dan dijepit siku kecil dua sisi. z = sisi atas plat"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("railing"):
        v.kotak(x - b / 2, z - t, x + b / 2, z, G["potong_kecil"], isi=BESI_ISI); v.kotak(x - kaca / 2 - 1, z, x + kaca / 2 + 1, z + karet, None, isi="#222")
        for s in (-1, 1): a = x + s * (kaca / 2 + 2); v.poli([(a, z), (a + s * siku, z), (a + s * siku, z + 2), (a + s * 2, z + 2), (a + s * 2, z + siku), (a, z + siku)], G["bantu"], isi="#333")


def kaki_tanam(v, x0, x1, z, t=10, stek=(), turun=150, sejajar=True, d=10, pengaku=None, las=None):
    """kaki tiang railing: pelat tanam rata muka beton, dua stek bentuk U dilas di bawah pelat dan ikut dicor. z = muka beton, stek = letak dua kakinya.
    sejajar = U-nya kelihatan utuh; kalau nggak, dua U itu kelihatan dari ujungnya. Bentuk U muat di balok 150, kait 90 derajat bisa keluar dari sisi bawah platnya.
    pengaku = (x0, x1, tinggi) pelat tegak di atas pelat tanam, ketutup lapis lantai. las = (x, arah) sudut yang dilas.
    Baut dua biji di pelat kecil nggak cukup buat orang yang nyender 0,89 kN di pegangan setinggi 1 m: satu baut ketarik belasan kN"""
    K = v.K
    if sejajar: S.besi(v, [(stek[0], z - t), (stek[0], z - turun), (stek[1], z - turun), (stek[1], z - t)], d)
    else: [S.besi(v, [(x, z - t), (x, z - turun)], d) for x in stek]; S.besi_titik(v, [(x, z - turun) for x in stek], d)
    with K.lapis("GARIS POTONG"), K.tag("railing"):
        v.kotak(x0, z - t, x1, z, G["potong_kecil"], isi="#9a9a9a")
        if pengaku: v.kotak(pengaku[0], z, pengaku[1], z + pengaku[2], G["sedang"], isi="#b5b5b5")
        for x, s in las or (): v.poli([(x, z), (x + s * 5, z), (x, z + 5)], None, isi="#222")


def dudukan_plat(v, x0, x1, z, t=8, baut=(), masuk=60, d=8, tiang=None, las=6):
    """plat kaki di atas beton: plat, dinabolt, dan lasnya ke tiang. z = muka beton, baut = letak x, tiang = (x0, x1) sisi tiang yang dilas"""
    K = v.K
    with K.lapis("BESI"), K.tag("baut"):
        for x in baut: v.kotak(x - d / 2, z - masuk, x + d / 2, z + t + 12, G["bantu"], isi="#555"); v.poli([(x - d * .8, z - masuk), (x + d * .8, z - masuk), (x + d / 2, z - masuk + 16), (x - d / 2, z - masuk + 16)], G["bantu"], isi="#222")
    with K.lapis("GARIS POTONG"), K.tag("railing"):
        v.kotak(x0, z, x1, z + t, G["potong_kecil"], isi="#bdbdbd")
        for x in baut: v.kotak(x - d, z + t, x + d, z + t + 2, None, isi="#222"); v.kotak(x - d * .8, z + t + 2, x + d * .8, z + t + 8, G["bantu"], isi="#fff")
        if tiang:
            for x, s in ((tiang[0], -1), (tiang[1], 1)):
                if x0 < x < x1: v.poli([(x, z + t), (x + s * las, z + t), (x, z + t + las)], None, isi="#222")


def lampu_tanam(v, x, z, tinggi=60, dalam=45, ke=1):
    """lampu tanam dinding kepotong. x = muka dinding, z = sisi bawah lampu, ke = 1 kalau ruangnya di sisi x besar"""
    K = v.K
    with K.lapis("PIPA"), K.tag("lampu"):                                          # lapis PIPA: kotaknya di dalam dinding yang kepotong
        v.kotak(x - ke * dalam, z, x, z + tinggi, G["lihat"], isi="#fff"); v.kotak(x - ke * dalam * .62, z + 8, x - ke * 4, z + tinggi - 8, G["bantu"], isi=W["led"]); v.kotak(x, z - 4, x + ke * 3, z + tinggi + 4, G["bantu"], isi="#444")


def lampu_tempel(v, x, z, sudut=0, d=120, t=40):
    """lampu tempel di bawah beton. x, z = titik tengahnya di muka beton, sudut = kemiringan muka itu (derajat)"""
    a = math.radians(sudut); f = lambda u, w: (x + u * math.cos(a) + w * math.sin(a), z + u * math.sin(a) - w * math.cos(a))
    with v.K.lapis("SANITAIR"), v.K.tag("lampu"): v.poli([f(-d / 2, 0), f(d / 2, 0), f(d / 2, t), f(-d / 2, t)], G["sedang"], isi="#fff"); v.poli([f(-d * .38, t * .55), f(d * .38, t * .55), f(d * .38, t), f(-d * .38, t)], None, isi=W["led"])


class Loncat:
    """gambar panjang yang tengahnya dilewat. U, Z = daftar bagian (dari, sampai) yang digambar, disusun rapat dengan sela di kertas.
    x, y = pojok kiri atas di kertas. mirror: u besar di kiri. isi(v) dipanggil sekali tiap bagian, di dalam jendelanya"""
    def __init__(s, L, x, y, skala, U, Z, mirror=False, sela=2.6, w0=None):
        from kertas import Pandang
        s.L, s.bagian = L, []; a = x
        for u0, u1 in (U[::-1] if mirror else U):
            b = y
            for z0, z1 in Z[::-1]: s.bagian.append(((u0, z0, u1, z1), Pandang(L, a + (u1 if mirror else -u0) / skala, b + z1 / skala, skala, naik=True, mirror=mirror))); b += (z1 - z0) / skala + sela
            a += (u1 - u0) / skala + sela
        s.kanan, s.bawah = a - sela, b - sela

    def isi(s, f):
        for k, v in s.bagian:
            with v.jendela(*k): f(v)

    def ukur(s, arah, P, pos, ext=0):
        """rantai ukuran yang ngelewatin bagian terlewat: letaknya ikut gambar, angkanya ukuran asli. arah "h": P = u, pos = y kertas. arah "v": P = z, pos = x kertas"""
        K = s.L; hz = arah == "h"; (a0, b0, a1, b1), _ = s.bagian[0]; q = [s.T(p, b0)[0] if hz else s.T(a0, p)[1] for p in P]; h = H["ukuran"]; g = (lambda a, b: (a, b)) if hz else (lambda a, b: (b, a))
        with K.lapis("DIMENSI"), K.tag("ukuran"):
            K.garis(*g(min(q) - 1.2, pos), *g(max(q) + 1.2, pos), G["bantu"])
            for a in q: K.garis(*g(a, pos - ext), *g(a, pos + (1 if ext >= 0 else -1)), G["arsir"], c="#777"); K.garis(*g(a - .8, pos + (.8 if hz else .8)), *g(a + .8, pos - .8), G["lihat"])
            for (p, r), (a, b) in zip(zip(P, P[1:]), zip(q, q[1:])): K.teks("%d" % round(abs(r - p)), *g((a + b) / 2, pos - h * .95), h, "cc", rot=0 if hz else 90)

    def T(s, u, z): return next(v for (a, b, c, d), v in s.bagian if a - 1 <= u <= c + 1 and b - 1 <= z <= d + 1).T(u, z)


def tebal_plat(v, J, u, jauh=3.2):
    """ukuran tebal plat miring, diukur tegak lurus"""
    K = v.K; p, q = v.T(*J.sejajar(u, 0)), v.T(*J.sejajar(u, J.plat)); L = math.dist(p, q); ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    with K.lapis("DIMENSI"), K.tag("tebal plat"):
        K.garis(p[0] - ux * 1.6, p[1] - uy * 1.6, q[0], q[1], G["bantu"])
        for a, b in (p, q): K.garis(a - .75, b + .1, a + .75, b - .1, G["lihat"])
        K.teks("%d" % J.plat, p[0] - ux * jauh, p[1] - uy * jauh, H["ukuran"], "cc", latar=True)


def balok_potong(v, x0, z0, pot, lama=True):
    """besi balok kepotong melintang di dalam betonnya. pot = keluaran jadwal: besi [(no, x, y, d)], sengkang (x0, y0, x1, y1), mm dari kiri bawah beton"""
    s = pot["sengkang"]; S.sengkang(v, x0 + s[0], z0 + s[1], x0 + s[2], z0 + s[3])
    for no, x, y, d in list(pot["besi"]) + (list(pot.get("lama") or []) if lama else []): S.besi_titik(v, [(x0 + x, z0 + y)], d)


def plat_potong(v, x0, x1, z0, z1, d=8, jarak=(150, 200), selimut=20, mulai=60, atas=True):
    """besi plat dua lapis: batang memanjang di gambar plus ujung batang arah satunya. jarak = (memanjang, titik)"""
    c = selimut + d / 2; Z = [(z0 + c, 1)] + ([(z1 - c, -1)] if atas else [])
    for z, s in Z: S.besi(v, [(x0 + 25, z), (x1 - 25, z)], d); S.besi_titik(v, [(x0 + mulai + k * jarak[1], z + s * d) for k in range(int((x1 - x0 - mulai - 20) / jarak[1]) + 1)], d)


# ================================================================== denah tangga
def anak_denah(v, kotak, ke, lihat=True, hidung=30, c=None):
    """satu anak tangga di denah. kotak (x0, y0, x1, y1), ke = arah turunnya (atas, bawah, kiri, kanan di kertas): sisi hidungnya. lihat=False: di atas garis potong, garis putus"""
    x0, y0, x1, y1 = kotak; K = v.K; w = G["lihat"] if lihat else G["bantu"]; o = {} if lihat else dict(c="#555", pola="putus"); s = {"atas": (x0, y0, x1, y0), "bawah": (x0, y1, x1, y1), "kiri": (x0, y0, x0, y1), "kanan": (x1, y0, x1, y1)}[ke]
    with K.lapis("LANTAI"), K.tag("tangga"):
        v.garis(*s, w, **o); d = {"atas": (0, hidung), "bawah": (0, -hidung), "kiri": (hidung, 0), "kanan": (-hidung, 0)}[ke]
        v.garis(s[0] + d[0], s[1] + d[1], s[2] + d[0], s[3] + d[1], G["arsir"], c="#777" if lihat else "#999")


def patah_dua(v, x0, y0, x1, y1, jarak=75, lebih=25):
    """garis patah dua melintang tangga di denah: di atasnya tangga udah lewat garis potong"""
    K = v.K; L = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / L * jarak, (x1 - x0) / L * jarak; ux, uy = (x1 - x0) / L * lebih, (y1 - y0) / L * lebih
    with K.lapis("GARIS POTONG"), K.tag("tangga"): v.poli([(x0, y0), (x1, y1), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)], None, isi="#fff")
    for q in (0, 1): S.garis_putus(K, *v.T(x0 - ux + nx * q, y0 - uy + ny * q), *v.T(x1 + ux + nx * q, y1 + uy + ny * q))


def lampu_injak(v, x, y, ke="kanan", p=100, t=60):
    """lampu tanam dinding dekat injakan, dari atas. ke = arah sinarnya di denah"""
    K = v.K; a, b = v.T(x, y); s = {"kanan": (1, 0), "kiri": (-1, 0), "atas": (0, -1), "bawah": (0, 1)}[ke]; q = p * v.k / 2
    with K.lapis("SANITAIR"), K.tag("lampu"):
        k = (a - (0 if s[0] else q), b - (0 if s[1] else q), a + (0 if s[0] else q), b + (0 if s[1] else q)); tb = t * v.k * .5
        K.kotak(min(k[0], k[0] - s[0] * tb), min(k[1], k[1] - s[1] * tb), max(k[2], k[2] - s[0] * tb), max(k[3], k[3] - s[1] * tb), G["sedang"], isi=W["led"])


# ================================================================== kanopi rangka hollow dan atap lembaran
def atap_gelombang(v, P, arah="x", jarak=100, isi="#ffffff", c="#cfcfcf", mulai=None, lapis="LANTAI"):
    """satu bidang atap lembaran (spandek, trimdek) dari atas: garis gelombang sejajar aliran air. P = daftar titik, arah "x" = gelombang sejajar sumbu X gambar"""
    from shapely.geometry import LineString, Polygon
    g = Polygon(P); x0, y0, x1, y1 = g.bounds; o = []; a, b = (y0, y1) if arah == "x" else (x0, x1); q = (a if mulai is None else mulai) + jarak
    while q < b - 1:
        s = g.intersection(LineString([(x0 - 1, q), (x1 + 1, q)] if arah == "x" else [(q, y0 - 1), (q, y1 + 1)]))
        o += [(*r.coords[0], *r.coords[-1]) for r in getattr(s, "geoms", [s]) if r.length > 1]; q += jarak
    with v.K.lapis(lapis), v.K.tag("bidang atap"): v.poli(P, None, isi=isi); v.banyak(o, G["arsir"], c=c)


def batang_denah(v, B, isi="#e3e8ee", w=None, c="#222", tag="rangka"):
    """batang hollow dilihat dari atas. B = [(x0, y0, x1, y1)] atau daftar titik, urut dari yang menerus. Batang yang digambar belakangan kepotong di muka batang yang duluan"""
    from shapely import unary_union
    from shapely.geometry import Polygon
    ada = None
    with v.K.lapis("SANITAIR"), v.K.tag(tag):
        for b in B:
            p = Polygon(K4(*b) if len(b) == 4 and not isinstance(b[0], (tuple, list)) else b); q = p if ada is None else p.difference(ada.buffer(.5, join_style=2)); ada = p if ada is None else unary_union([ada, p])
            for r in getattr(q, "geoms", [q]):
                if r.area > 400: v.poli(list(r.exterior.coords)[:-1], w or G["lihat"], c=c, isi=isi)


def nama_batang(v, x, y, t, tegak=False, h=None, latar=True, c="#000"):
    """kode dan ukuran batang, ditulis searah batangnya"""
    with v.K.lapis("TEKS"), v.K.tag("kode batang"): v.K.teks(t, v.X(x), v.Y(y), h or H["ukuran"], "cc", rot=-90 if tegak else 0, latar=latar, c=c)


def baut_denah(v, P, c="#b3261e"):
    """letak angkur atau baut di denah rangka: silang di dalam lingkaran kecil"""
    with v.K.lapis("BESI"), v.K.tag("baut"):
        for x, y in P: a, b = v.T(x, y); v.K.bulat(a, b, .75, G["bantu"], c=c, isi="#fff"); v.K.garis(a - 1.15, b, a + 1.15, b, G["bantu"], c=c); v.K.garis(a, b - 1.15, a, b + 1.15, G["bantu"], c=c)


# ================================================================== rangka hollow, lembar atap, dan plat tekuk kepotong
def hollow_potong(v, b, t=2.3, isi="#ffffff", tag="rangka"):
    """hollow kepotong melintang: dinding pipanya hitam, tengahnya kosong. b = (x0, z0, x1, z1), atau daftar titik kalau batangnya miring. t = tebal dinding pipa"""
    from shapely.geometry import Polygon
    P = K4(*b) if isinstance(b[0], (int, float)) else list(b); q = Polygon(P).buffer(-max(t, .32 / v.k), join_style=2)
    with v.K.lapis("GARIS POTONG"), v.K.tag(tag): v.poli(P, G["arsir"], isi="#262626"); v.poli(list(q.exterior.coords)[:-1], None, isi=isi)


def hollow_belah(v, P, t=2.3, isi="#f3f5f7", ujung=(), tag="rangka"):
    """hollow kepotong memanjang di tengahnya: dua dinding pipa tebal, dalamnya kosong. P = empat titik: kiri bawah, kanan bawah, kanan atas, kiri atas.
    ujung = sisi yang ditutup plat: "kiri", "kanan" """
    a, b, c, d = P; m = max(t, .32 / v.k); r = lambda p, q, s: (p[0] + (q[0] - p[0]) * s / math.dist(p, q), p[1] + (q[1] - p[1]) * s / math.dist(p, q))
    with v.K.lapis("GARIS POTONG"), v.K.tag(tag):
        v.poli(P, None, isi=isi); v.poli([a, b, r(b, c, m), r(a, d, m)], None, isi="#262626"); v.poli([d, c, r(c, b, m), r(d, a, m)], None, isi="#262626")
        for s, (p, q, i, j) in (("kiri", (a, d, b, c)), ("kanan", (b, c, a, d))):
            if s in ujung: v.poli([p, q, r(q, j, m), r(p, i, m)], None, isi="#262626")


def lembar_searah(v, P, tinggi=25, isi="#e3e9ed", w=None, ujung=(0, 0)):
    """lembar atap gelombang kepotong searah gelombangnya: cekungan yang kepotong garis tebal, puncak di belakangnya garis tipis. P = sisi bawah lembar dari kiri ke kanan.
    ujung = tekukan di ujung kiri dan kanan, mm, plus = naik"""
    q = [(x, z + tinggi) for x, z in P]; g = list(P)
    if ujung[0]: g.insert(0, (P[0][0], P[0][1] + ujung[0]))
    if ujung[1]: g.append((P[-1][0], P[-1][1] + ujung[1]))
    with v.K.lapis("GARIS POTONG"), v.K.tag("lembar atap"): v.poli(list(P) + q[::-1], None, isi=isi); v.poli([P[0]] + q + [P[-1]], G["bantu"], tutup=False); v.poli(g, w or (.5 if v.skala <= 12 else G["potong_kecil"]), tutup=False)


def titik_gelombang(x0, x1, z, tinggi=25, jarak=100, puncak=34, kaki=14, mulai=0):
    """titik lembar gelombang trapesium yang kepotong melintang. mulai = tengah satu puncak, z = level cekungannya"""
    o = []; n0 = math.floor((x0 - mulai) / jarak) - 1; n1 = math.ceil((x1 - mulai) / jarak) + 1
    for n in range(n0, n1 + 1): c = mulai + n * jarak; o += [(c - puncak / 2 - kaki, z), (c - puncak / 2, z + tinggi), (c + puncak / 2, z + tinggi), (c + puncak / 2 + kaki, z)]
    p = [(x0, S.z_di(o, x0))] + [q for q in o if x0 < q[0] < x1] + [(x1, S.z_di(o, x1))]; return p


def lembar_melintang(v, x0, x1, z, w=None, **o):
    """lembar atap gelombang kepotong melintang gelombangnya, bentuknya dari titik_gelombang"""
    p = titik_gelombang(x0, x1, z, **o)
    with v.K.lapis("GARIS POTONG"), v.K.tag("lembar atap"): v.poli(p, w or (.5 if v.skala <= 12 else G["potong_kecil"]), tutup=False)
    return p


def plat_tekuk(v, P, w=None, c="#000", tag="plat tekuk"):
    """plat tipis ditekuk (flashing, talang, bibir): satu garis tebal ikut tekukannya"""
    with v.K.lapis("GARIS POTONG"), v.K.tag(tag): v.poli(P, w or (.5 if v.skala <= 6 else G["potong_kecil"]), c=c, tutup=False)


def las(v, x, z, kx=1, kz=1, s=5):
    """las sudut: segitiga hitam di pertemuan dua batang. kx, kz = arah kakinya"""
    s = max(s, .8 / v.k)
    with v.K.lapis("BESI"), v.K.tag("las"): v.poli([(x, z), (x + kx * s, z), (x, z + kz * s)], None, isi="#000")


def silikon(v, x, z, r=4):
    """sealant: gumpalan kecil di celah"""
    with v.K.lapis("BESI"), v.K.tag("sealant"): v.bulat(x, z, max(r, .5 / v.k), G["arsir"], isi="#7a7a7a")


def sekrup_atap(v, x, z, panjang=50, putar=-90, d=5):
    """sekrup atap dengan ring karet, kepalanya di puncak gelombang (x, z)"""
    a = math.radians(putar); f = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a)); t = max(d / 2, .16 / v.k)
    with v.K.lapis("BESI"), v.K.tag("sekrup"):
        v.poli([f(0, -t), f(panjang - 6, -t), f(panjang, 0), f(panjang - 6, t), f(0, t)], None, isi="#333"); v.poli([f(-3, -8), f(0, -8), f(0, 8), f(-3, 8)], None, isi="#777"); v.poli([f(-8, -5), f(-3, -5), f(-3, 5), f(-8, 5)], None, isi="#000")


def siku_dudukan(v, x, z0, z1, ke=-1, b=40, t=3, sekrup=(), alas=None):
    """siku kecil tegak di atas rangka, tempat reng disekrup. x = muka yang nempel reng, ke = arah kaki datarnya, alas(x) = sisi atas rangka kalau miring, sekrup = letak z"""
    m = max(t, .3 / v.k); q = alas or (lambda x: z0)
    with v.K.lapis("SANITAIR"), v.K.tag("siku"): v.poli([(x, q(x)), (x, z1), (x + ke * m, z1), (x + ke * m, q(x + ke * m) + m), (x + ke * b, q(x + ke * b) + m), (x + ke * b, q(x + ke * b))], None, isi="#4a4a4a")
    las(v, x + ke * b, q(x + ke * b), ke, 1, 4)
    for z in sekrup: sekrup_kecil(v, x + ke * m, z, 0 if ke < 0 else 180)


def sekrup_kecil(v, x, z, putar=0, panjang=16):
    """sekrup baja ringan 12x20 dari samping"""
    a = math.radians(putar); f = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a)); t = max(2, .14 / v.k)
    with v.K.lapis("BESI"), v.K.tag("sekrup"): v.poli([f(0, -t), f(panjang, 0), f(0, t)], None, isi="#222"); v.poli([f(-4, -4.5), f(0, -4.5), f(0, 4.5), f(-4, 4.5)], None, isi="#000")


def pot_potong(v, x0, z0, x1, z1, t=4, tanah=25, kerikil=35, k=0):
    """pot tanaman kepotong: dinding pot, media tanam, lapisan kerikil, dan lubang buang di dasarnya"""
    K = v.K; i = K4(x0 + t, z0 + t, x1 - t, z1 - tanah)
    with K.lapis("HATCH"), K.tag("tanah"): v.bidang([i], W["tanah"]); S.arsir_bahan(v, [K4(x0 + t, z0 + t + kerikil, x1 - t, z1 - tanah)], "tanah")
    with K.lapis("GARIS POTONG"), K.tag("pot"):
        v.kotak(x0 + t, z0 + t, x1 - t, z0 + t + kerikil, G["bantu"], isi="#e9e6df"); n = max(3, int((x1 - x0 - 2 * t) / 17))
        for a in range(n):
            for b in range(2): v.bulat(x0 + t + 9 + a * (x1 - x0 - 2 * t - 18) / (n - 1), z0 + t + 9 + b * 16, 6.5, G["arsir"], c="#777")
        v.poli([(x0, z1), (x0, z0), (x1, z0), (x1, z1), (x1 - t, z1), (x1 - t, z0 + t), (x0 + t, z0 + t), (x0 + t, z1)], G["bantu"], isi="#6b5a45")
        for x in (x0 + (x1 - x0) * .33, x0 + (x1 - x0) * .67): v.kotak(x - 5, z0 - .5, x + 5, z0 + t + .5, None, isi="#ffffff")


# ================================================================== roster beton, siku, dan bata tempel
ROSTER_ISI, ROSTER_SISI, BATA_ISI, PEREKAT_ISI = "#d8a48c", "#f4e2d8", "#c88b70", "#cfc8bb"


def roster_potong(v, x0, z0, b=197, t=100, rangka=13, coak=None, rongga=False, takik=0, w=None, ke=1):
    """satu roster nako kepotong di tengahnya. x0 = muka luar, z0 = dasar, b = sisi, t = tebal. Siripnya rendah di luar, jadi hujan balik keluar.
    coak = (datar, turun, tebal): pojok dalam bawah yang digerinda buat siku. rongga = di bawah sirip diisi adukan (roster di depan beton). takik = sisi atas dipotong sedalam ini.
    ke = arah dari muka luar ke dalam: 1 ke kanan, -1 ke kiri"""
    from shapely import unary_union
    from shapely.geometry import Polygon, box
    s = b / 200; k = v.K; f = lambda u, q: (x0 + ke * u, z0 + q); g = unary_union([box(0, 0, t, rangka), box(0, b - rangka, t, b), Polygon([(0, rangka - .1), (21 * t / 100, rangka - .1), (t, 155 * s), (t * .85, 163 * s)])])
    if coak: g = g.difference(box(t - coak[0], -1, t + 1, coak[2])).difference(box(t - coak[2], -1, t + 1, coak[1]))
    if takik: g = g.difference(box(-1, b - takik, t + 1, b + 1))
    with k.lapis("SANITAIR"), k.tag("roster"): v.kotak(min(x0, x0 + ke * t), z0, max(x0, x0 + ke * t), z0 + b - takik, G["bantu"], c="#a9714f", isi=ROSTER_SISI)
    with k.lapis("GARIS POTONG"), k.tag("roster"):
        if rongga: p = [f(21 * t / 100, rangka), f(t, rangka), f(t, 155 * s)]; v.poli(p, None, isi=W["screed"]); S.arsir_bahan(v, [p], "plur")
        for q in getattr(g, "geoms", [g]): l = [[f(*c) for c in list(r.coords)[:-1]] for r in (q.exterior, *q.interiors)]; v.bidang(l, ROSTER_ISI, w or (G["potong_kecil"] if v.skala <= 12 else G["sedang"])); v.skala <= 12 and S.arsir_bahan(v, l, "plur")


def roster_denah(v, x0, y0, b=197, t=100, rangka=13, sirip=(6, 27), coak=0, w=None):
    """satu roster nako kepotong mendatar sedikit di atas dasarnya, dilihat dari atas. x0 = muka luar, sisi roster sejajar sumbu y. coak = tebal coakan di sisi dalam"""
    k = v.K
    with k.lapis("SANITAIR"), k.tag("roster"): v.kotak(x0, y0, x0 + t, y0 + b, G["bantu"], c="#a9714f", isi=ROSTER_SISI)
    with k.lapis("GARIS POTONG"), k.tag("roster"):
        P = [(x0, y0), (x0 + t - coak, y0), (x0 + t - coak, y0 + rangka), (x0 + sirip[1], y0 + rangka), (x0 + sirip[1], y0 + b - rangka), (x0 + t - coak, y0 + b - rangka), (x0 + t - coak, y0 + b), (x0, y0 + b), (x0, y0 + b - rangka), (x0 + sirip[0], y0 + b - rangka), (x0 + sirip[0], y0 + rangka), (x0, y0 + rangka)]
        v.poli(P, w or G["potong_kecil"], isi=ROSTER_ISI); S.arsir_bahan(v, [P], "plur")


def siku_potong(v, x, z, kx=-1, kz=1, b=50, t=5, isi="#2b2b2b", tag="siku"):
    """besi siku kepotong melintang. x, z = sudut luarnya, kx dan kz = arah kaki datar dan kaki tegak"""
    t = max(t, .3 / v.k)
    with v.K.lapis("GARIS POTONG"), v.K.tag(tag): v.poli([(x, z), (x + kx * b, z), (x + kx * b, z + kz * t), (x + kx * t, z + kz * t), (x + kx * t, z + kz * b), (x, z + kz * b)], None, isi=isi)


def bata_tempel(v, x, a0, a1, ke=-1, tebal=15, perekat=8, baris=70, nat=10, mulai=None, w=None):
    """bata tempel kepotong di muka plester yang tegak di gambar (dinding dipotong tegak, atau denah dinding yang sejajar sumbu tegak). x = muka plester, ke = arah keluarnya, a0 sampai a1 = panjangnya.
    baris = modul bata (tinggi atau panjang) termasuk nat, mulai = sisi awal satu bata"""
    k = v.K; q = x + ke * perekat; r = q + ke * tebal; m = a0 if mulai is None else mulai; n0, n1 = math.floor((a0 - m) / baris), math.ceil((a1 - m) / baris)
    with k.lapis("GARIS POTONG"), k.tag("bata tempel"):
        v.kotak(min(x, q), a0, max(x, q), a1, None, isi=PEREKAT_ISI); v.kotak(min(q, r - ke * 4), a0, max(q, r - ke * 4), a1, None, isi="#ddd6ca"); v.garis(q, a0, q, a1, G["arsir"], c="#777")
        for n in range(n0, n1):
            c, d = max(a0, m + n * baris), min(a1, m + (n + 1) * baris - nat)
            if d - c > 2: p = K4(min(q, r), c, max(q, r), d); v.poli(p, w or G["sedang"], isi=BATA_ISI); v.skala <= 12 and v.arsir([p], 45, .7, c="#8a5540")


def pola_kasa(v, x0, z0, x1, z1, jarak=1.1, c="#8c8c8c"):
    """bidang kasa serangga dilihat dari depan: kotak-kotak rapat, jaraknya mm kertas"""
    s = jarak / v.k; n, m = max(1, round((x1 - x0) / s)), max(1, round((z1 - z0) / s))
    with v.K.lapis("HATCH"), v.K.tag("kasa"):
        v.banyak([(x0 + (x1 - x0) * i / n, z0, x0 + (x1 - x0) * i / n, z1) for i in range(1, n)] + [(x0, z0 + (z1 - z0) * i / m, x1, z0 + (z1 - z0) * i / m) for i in range(1, m)], G["arsir"], c=c)
