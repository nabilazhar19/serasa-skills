"""simbol_atap.py: detail atap, talang, dan skylight skala 1:20 sampai 1:5. Semua ukuran benda dalam mm asli, x mendatar dan z ke atas.

Miring = satu bidang atap yang miring. Titik di bidang itu ditulis (u, n): u sepanjang bidang, n tegak lurus ke atas. Benda yang duduk di bidang (hollow, reng, lembar, sekrup) tinggal nyebut u dan n.
Repo ini dipakai semua proyek, jadi nggak ada data proyek di sini.
"""
import math
import simbol as S, simbol_struktur_detail as SD
from kertas import G, H, Pandang, W

GALV, TALANG, BENING, KARET, SEAL, ALUM, GALAS = "#37474f", "#1f78a8", "#2f7ea8", "#222222", "#111111", "#d5d9dc", "#cfe4ef"


class Miring:
    """bidang miring lewat titik (x0, z0). derajat positif = naik ke arah x besar"""
    def __init__(m, x0, z0, derajat): a = math.radians(derajat); m.x0, m.z0, m.c, m.s, m.t, m.d = x0, z0, math.cos(a), math.sin(a), math.tan(a), derajat
    def p(m, u, n=0): return (m.x0 + u * m.c - n * m.s, m.z0 + u * m.s + n * m.c)
    def u(m, x, n=0): return (x - m.x0 + n * m.s) / m.c
    def z(m, x, n=0): return m.z0 + (x - m.x0) * m.t + n / m.c
    def di(m, x, n=0): return (x, m.z(x, n))
    def pita(m, v, a, b, n0, n1, w=None, **o): v.poli([m.p(a, n0), m.p(b, n0), m.p(b, n1), m.p(a, n1)], w, **o)


def _lapis(v, tag, lapis="GARIS POTONG"):
    class Dua:
        def __enter__(s): s.a, s.b = v.K.lapis(lapis), v.K.tag(tag); s.a.__enter__(); s.b.__enter__()
        def __exit__(s, *e): s.b.__exit__(*e); s.a.__exit__(*e)
    return Dua()


# ================================================================== rangka hollow
def hollow(v, m, u, n=0, s=50, t=3.5, w=None, tegak=False):
    """besi hollow terpotong, duduk di bidang m. u = tengahnya, n = sisi bawahnya. tegak = batangnya sejajar kemiringan, jadi sisinya tetap tegak"""
    h = s / 2; q = h - t
    if tegak: x, z = m.p(u, n); f = lambda a, b: (x + a, z + b / m.c)
    else: f = lambda a, b: m.p(u + a, n + b)
    with _lapis(v, "hollow"): v.poli([f(-h, 0), f(h, 0), f(h, s), f(-h, s)], w or G["kusen"], isi="#fff"); v.poli([f(-q, t), f(q, t), f(q, s - t), f(-q, s - t)], G["bantu"])


def hollow_samping(v, m, a, b, n=0, s=50, w=None, c="#000", isi="#fff"):
    """hollow dilihat dari sampingnya, dari u = a sampai b"""
    with _lapis(v, "hollow"): m.pita(v, a, b, n, n + s, w or G["sedang"], isi=isi, c=c)


def kotak_hollow(v, x0, z0, b=40, h=40, t=2.5, w=None, isi="#fff"):
    """hollow tegak lurus terpotong. x0, z0 = pojok bawah yang x-nya paling kecil"""
    with _lapis(v, "hollow"): v.kotak(x0, z0, x0 + b, z0 + h, w or G["kusen"], isi=isi); v.kotak(x0 + t, z0 + t, x0 + b - t, z0 + h - t, G["arsir"] if v.skala > 12 else G["bantu"])


def batang_hollow(v, *P, w=None, isi="#fff", c="#000"):
    """hollow dilihat dari samping, tiap P satu poligon. Dipakai buat tiang dan palang di belakang irisan"""
    with _lapis(v, "hollow"): [v.poli(p, w or G["lihat"], isi=isi, c=c) for p in P]


def las(v, x, z, putar=0, kaki=7):
    """las sudut: segitiga hitam di pertemuan dua besi. (x, z) = titik sudutnya, putar = arah kaki pertamanya, kaki kedua 90 derajat berlawanan jarum jam"""
    a = math.radians(putar); f = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a))
    with _lapis(v, "las"): v.poli([f(0, 0), f(kaki, 0), f(0, kaki)], None, isi="#000")


def telinga(v, P, sekrup=(), isi="#d5dade"):
    """telinga pelat yang dilas ke hollow, tempat badan C disekrup dari samping. P = bentuknya, sekrup = letak sekrupnya"""
    with _lapis(v, "pelat"): v.poli(P, G["lihat"], isi=isi)
    with _lapis(v, "sekrup"): SD.titik_sekrup(v, sekrup, .5)


def lis_tekan(v, x, z, ke=1, tinggi=30, t=3, masuk=45):
    """lis penekan di ujung atas lembar talang: disekrup ke dinding atau beton, sealant di atasnya. x = muka dinding, ke = arah keluar dari dinding, z = sisi bawah lis"""
    t = max(t, .4 / v.k)
    with _lapis(v, "lis tekan"): v.kotak(x, z, x + ke * t, z + tinggi, None, isi="#222")
    with _lapis(v, "sekrup"): v.garis(x + ke * (t + 4), z + tinggi / 2, x - ke * masuk, z + tinggi / 2, G["kusen"]); v.kotak(x - ke * masuk * .35, z + tinggi / 2 - 4, x - ke * masuk, z + tinggi / 2 + 4, G["bantu"], isi="#fff"); v.garis(x + ke * t, z + tinggi / 2, x - ke * masuk * .9, z + tinggi / 2, G["bantu"])
    sealant(v, x, z + tinggi, ke * 9, 11)


def saringan_keranjang(v, x, z, lebar_=60, tinggi=110, ke=1, gagang=26, jala=9):
    """saringan keranjang di depan lubang samping talang, dilihat dari samping: kawat anyam dengan gagang, diangkat ke atas. x = muka lubangnya, z = dasar talang, ke = arah talangnya"""
    a, b = x, x + ke * lebar_
    with v.K.lapis("PIPA"), v.K.tag("saringan"):
        v.kotak(a, z, b, z + tinggi, G["kusen"], isi="#ffffff"); q = jala
        while q < lebar_ - 1: v.garis(a + ke * q, z, a + ke * q, z + tinggi, G["arsir"], c="#555"); q += jala
        q = jala
        while q < tinggi - 1: v.garis(a, z + q, b, z + q, G["arsir"], c="#555"); q += jala
        m = (a + b) / 2; v.poli([(m - lebar_ * .22, z + tinggi), (m - lebar_ * .22, z + tinggi + gagang), (m + lebar_ * .22, z + tinggi + gagang), (m + lebar_ * .22, z + tinggi)], G["kusen"], tutup=False)
    v.K.catat("saringan samping", x=v.X(m), z=z)


def pipa_mendatar(v, a, b, z, d, t=4, sistem="air_hujan", turun=0, isi="#e7dcf5"):
    """pipa terpotong memanjang: dua dinding pipanya, dalamnya kosong. turun = beda tinggi dari a ke b"""
    r = d / 2; g = lambda s, k: [(a, z + s), (b, z - turun + s), (b, z - turun + k), (a, z + k)]
    with v.K.lapis("PIPA"), v.K.tag("pipa:" + sistem): v.poli(g(-r, r), None, isi="#fff"); [v.poli(g(p, q), G["bantu"], c=W[sistem], isi=isi) for p, q in ((-r, -r + t), (r - t, r))]


# ================================================================== lembar tembus cahaya
def lembar_bening(v, m, a, b, n, t=3):
    """lembar polycarbonate atau kaca. Kalau di kertas lebih tipis dari setengah mm, digambar satu garis tebal"""
    with _lapis(v, "lembar bening"):
        if t * v.k < .5: v.poli([m.p(a, n + t / 2), m.p(b, n + t / 2)], G["potong"], c=BENING, tutup=False)
        else: m.pita(v, a, b, n, n + t, G["kusen"], isi=GALAS, c=BENING)


def karet(v, m, a, b, n, t=3):
    with _lapis(v, "karet"): m.pita(v, a, b, n, n + max(t, .35 / v.k), None, isi=KARET)


def sealant(v, x, z, dx, dz):
    """isian sealant di sudut (x, z): segitiga ke arah dx dan dz"""
    with _lapis(v, "sealant"): v.poli([(x, z), (x + dx, z), (x, z + dz)], None, isi=SEAL)


def sekrup_ring(v, m, u, n, panjang=50, d=6, ring=30, karet_=3):
    """sekrup kepala segi enam dengan ring karet, tegak lurus bidang. n = muka lembar yang ditekan"""
    k = max(karet_, .35 / v.k)
    with _lapis(v, "sekrup"):
        m.pita(v, u - ring / 2, u + ring / 2, n, n + k, None, isi=KARET); m.pita(v, u - d, u + d, n + k, n + k + d, None, isi="#000"); v.poli([m.p(u, n), m.p(u, n - panjang)], G["kusen"], tutup=False)


# ================================================================== lembar logam
def lipat(v, p, c=GALV, w=None, tag="flashing", tebal=None):
    """lembar logam yang ditekuk, satu garis tebal mengikuti titik-titiknya. tebal = mm asli, digambar dua tepi kalau kelihatan"""
    with _lapis(v, tag): v.poli(p, w or G["potong"], c=c, tutup=False)


def alur(v, x, z, ke=1, dalam=15, t=10):
    """alur di muka dinding buat ujung atas flashing, diisi sealant. ke = arah keluar dari dinding"""
    with _lapis(v, "sealant"): v.kotak(x, z - t / 2, x - ke * dalam, z + t / 2, G["bantu"], isi=SEAL); v.poli([(x, z + t / 2 + 8), (x + ke * 9, z - t / 2), (x, z - t / 2)], None, isi=SEAL)


# ================================================================== angkur
def angkur_cor(v, x, z0, z1, d=10, kait=50, ke=1, jepit=0):
    """angkur yang ditanam waktu beton dicor: batang dengan kait di bawah, mur dan ring di atas. jepit = tinggi muka benda yang dijepit"""
    with _lapis(v, "baut", "BESI"):
        w = G["besi_besar"] if d * v.k >= .5 else G["kusen"]; v.poli([(x + ke * kait, z0), (x, z0), (x, z1)], w, c="#444", tutup=False); z = jepit or z1 - 12
        v.kotak(x - 1.3 * d, z, x + 1.3 * d, z + .3 * d, None, isi="#000"); v.kotak(x - .85 * d, z + .3 * d, x + .85 * d, z + 1.1 * d, None, isi="#000")


def fisher(v, x, z, putar=180, panjang=100, d=10):
    """sekrup dengan fisher nilon di dinding. x, z = muka benda yang dijepit, putar = arah masuknya"""
    a = math.radians(putar); f = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), z + u * math.sin(a) + w * math.cos(a))
    with _lapis(v, "sekrup"):
        v.poli([f(panjang * .45, -d / 2), f(panjang, -d / 2), f(panjang, d / 2), f(panjang * .45, d / 2)], G["bantu"], isi="#fff"); v.poli([f(0, 0), f(panjang * .92, 0)], G["kusen"], tutup=False); v.poli([f(-6, -d * .7), f(0, -d * .7), f(0, d * .7), f(-6, d * .7)], None, isi="#000")


# ================================================================== krepyak
def krepyak(v, rangka, sirip, w=None):
    """krepyak aluminium terpotong, digambar apa adanya supaya jarak siripnya benar. rangka = daftar poligon ambang atas dan bawah, sirip = daftar garis ((x, z), (x, z))"""
    with _lapis(v, "krepyak"):
        for q in rangka: v.poli(q, G["kusen"], isi=ALUM)
        for p, q in sirip: v.poli([p, q], w or G["kusen"], tutup=False)
    v.K.catat("krepyak", n=len(sirip))


# ================================================================== air
def tetes(v, x, z0, z1, c=None):
    """air jatuh bebas: garis putus dengan kepala panah ke bawah"""
    c = c or W["arah_air"]; (a, b), (_, d) = v.T(x, z0), v.T(x, z1)
    with v.K.lapis("NOTASI"), v.K.tag("arah air"): v.K.poli([(a, b), (a, d - 1.6)], G["lihat"], c, tutup=False, pola="halus"); S.kepala_panah(v.K, a, d, math.pi / 2, 2.0, c)
    v.K.catat("arah air", x=a, y=(b + d) / 2)


# ================================================================== denah
def denah_bening(v, x0, y0, x1, y1):
    """lembar tembus cahaya dari atas: isi biru muda dan arsir kaca. Wajib ada S.arah_air di dalamnya"""
    with _lapis(v, "skylight", "LANTAI"): v.kotak(x0, y0, x1, y1, isi=W["kaca"]); S.arsir_bahan(v, [S.kotak4(x0, y0, x1, y1)], "kaca")
    with _lapis(v, "skylight", "SANITAIR"): v.kotak(x0, y0, x1, y1, G["kusen"], c=BENING)
    v.K.catat("skylight", kotak=(*v.T(x0, y0), *v.T(x1, y1)))


def denah_hollow(v, batang, s=50, c="#5f7f92"):
    """hollow di bawah lembar bening dilihat dari atas. batang: (x0, y0, x1, y1) sumbunya"""
    with _lapis(v, "hollow", "SANITAIR"):
        for x0, y0, x1, y1 in batang: h = s / 2; v.kotak(x0 - (h if x0 == x1 else 0), y0 - (h if y0 == y1 else 0), x1 + (h if x0 == x1 else 0), y1 + (h if y0 == y1 else 0), G["sedang"], c=c, isi="#ffffff")


def denah_lembar_logam(v, x0, y0, x1, y1, c=GALV, isi="#dfe4e7", w=None):
    with _lapis(v, "flashing", "SANITAIR"): v.kotak(x0, y0, x1, y1, w or G["lihat"], c=c, isi=isi)


def titik_angkur(v, P, r=.6):
    with _lapis(v, "baut", "BESI"):
        for x, y in P: a, b = v.T(x, y); v.K.bulat(a, b, r, None, isi=W["besi"])


# ================================================================== potongan panjang yang dipatah
class Patah(Pandang):
    """potongan yang bagian tengahnya dibuang supaya muat. a sampai b = bagian yang dibuang, sela = lebar celahnya di kertas (mm). Angka ukurannya tetap ukuran asli.
    Gambar tiap sisi di jendelanya sendiri, supaya garis yang lewat celah kepotong rapi"""
    def __init__(s, K, ox, oy, skala, a, b, sela=5, mirror=False):
        super().__init__(K, ox, oy, skala, naik=True, mirror=mirror); k = s.k; g = (b - a) * k - sela; s.a, s.b = a, b; q = -1 if mirror else 1
        s.T = lambda x, y: (ox + q * (x * k - (0 if x <= a else g if x >= b else g * (x - a) / (b - a))), oy - y * k)


# ================================================================== atap bitumen
KAYU, SIRAP, PAPAN = "#ead3a6", "#41464c", "#ece8df"


def sirap(v, m, a, b, n=0, tebal=7, buka=143, c=SIRAP, serong=(0, 0)):
    """genteng bitumen bertumpuk, dipotong searah air. a = ujung bawah, n = muka atasnya. Tiap lembar jadi satu anak tangga kecil, jadi kelihatan lembar atas menindih lembar bawah"""
    p, u, s = [], a, 1 if b > a else -1
    while (b - u) * s > 1: e = u + s * min(buka, abs(b - u)); p += [m.p(u, n), m.p(e, n - tebal * .5)]; u = e
    with _lapis(v, "genteng bitumen"): v.poli(p + [m.p(b - s * serong[1] * tebal, n - tebal), m.p(a + s * serong[0] * tebal, n - tebal)], G["bantu"], isi=c)


def atap_bitumen(v, m, a, b, reng, t=(7, 3, 12, 30), papan=13, kaki=62, sekrup_=True, bawah="membran", serong=(0, 0)):
    """lapisan atap dari atas ke bawah: genteng bitumen, membran roll, multipleks, reng topi. n = 0 di muka atas genteng, reng = letak u tiap reng, papan = multipleks mundur dari ujung genteng.
    a = ujung bawah, b = ujung atas, boleh ke dua arah. bawah = "membran" (biru, menahan air) di bidang landai, "underlayment" (hitam tipis) di bidang curam.
    serong = potongan miring di ujung a dan b, supaya dua bidang ketemu rapat di nok atau lipatan: tan setengah sudut beloknya, plus di nok (makin dalam makin pendek), minus di lipatan cekung.
    Keluarannya n sisi bawah reng, tempat kasau mulai"""
    ts, tm, tp, tr = t; n = -ts - tm; s = 1 if b > a else -1; A = lambda q, d=0: m.p(a + s * d - s * serong[0] * q, q); B = lambda q: m.p(b + s * serong[1] * q, q)
    with _lapis(v, "multipleks"):
        v.poli([A(n - tp, papan), B(n - tp), B(n), A(n, papan)], G["sedang"], isi=KAYU)
        if tp * v.k > 1.1: [v.poli([A(n - tp * i / 3, papan), B(n - tp * i / 3)], G["arsir"], c="#8a6d35", tutup=False) for i in (1, 2)]
    for u in reng:
        x, z = m.p(u, n - tp - tr)
        with _lapis(v, "reng"): SD.reng_ujung(v, x, z, tr, kaki, m.d)
        if sekrup_:
            with _lapis(v, "sekrup"): v.poli([m.p(u, n), m.p(u, n - tp - 9)], G["kusen"], tutup=False); [v.poli([m.p(u + q * kaki * .4, n - tp - tr + 5), m.p(u + q * kaki * .4, n - tp - tr - 12)], G["kusen"], tutup=False) for q in (-1, 1)]
    if bawah == "membran":
        with _lapis(v, "kedap air"): v.poli([A(n + tm / 2, 8), B(n + tm / 2)], .5 if v.skala <= 12 else G["kusen"], c=W["kedap_air"], tutup=False)
    else:
        with _lapis(v, "underlayment"): v.poli([A(n + tm / 2, 8), B(n + tm / 2)], G["kusen"] if v.skala <= 12 else G["lihat"], c="#8a6d35", tutup=False)
    sirap(v, m, a, b, 0, ts, serong=serong); return n - tp - tr


def kasau(v, m, a, b, n=-52, t=75, bibir=10, serong=(0, 0), w=None, isi="#fff", putus=False):
    """kasau C dilihat dari samping, sejajar bidang m dari a ke b. n = sisi atasnya, serong = sama dengan atap_bitumen, buat ujung yang dipotong pas di nok atau lipatan. putus = bibirnya di sisi belakang"""
    s = 1 if b > a else -1; A = lambda q: m.p(a - s * serong[0] * q, q); B = lambda q: m.p(b + s * serong[1] * q, q)
    with _lapis(v, "struktur atap"):
        v.poli([A(n), B(n), B(n - t), A(n - t)], w or G["lihat"], isi=isi)
        if t * v.k > 1.6: [v.poli([A(q), B(q)], G["arsir"] if v.skala > 12 else G["bantu"], tutup=False, pola="halus" if putus else None) for q in (n - bibir, n - t + bibir)]


def tutup_nok(v, m1, u1, k1, m2, u2, k2, lebar_=150, n=4, tekuk=8, sekrup_=True):
    """tutup nok dari lembar galvalum: menindih genteng di dua sisi, tepinya ditekuk turun. m = bidangnya, u = letak nok di bidang itu, k = arah turun (1 = u makin besar, -1 = makin kecil)"""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = m1.p(u1, n), m1.p(u1 + k1, n), m2.p(u2, n), m2.p(u2 + k2, n); d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4); p, q = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4; J = ((p * (x3 - x4) - (x1 - x2) * q) / d, (p * (y3 - y4) - (y1 - y2) * q) / d)
    lipat(v, [m1.p(u1 + k1 * (lebar_ + tekuk * .6), n - tekuk), m1.p(u1 + k1 * lebar_, n), J, m2.p(u2 + k2 * lebar_, n), m2.p(u2 + k2 * (lebar_ + tekuk * .6), n - tekuk)], tag="tutup nok")
    if sekrup_: [sekrup_ring(v, m, u + k * lebar_ * .8, n, 42, ring=22) for m, u, k in ((m1, u1, k1), (m2, u2, k2))]


def buhul(v, J, ujung, panjang=150, lebar_=66, sekrup=(72, 118), sela=15, isi="#dcdfe2", r=.5):
    """pelat buhul di pertemuan batang C, dua sisi. J = titik temu as batangnya, ujung = satu titik di as tiap batang. Empat sekrup tiap batang"""
    from shapely.geometry import LineString; from shapely.ops import unary_union
    def t(q, d, g=0): l = math.dist(J, q); a, b = (q[0] - J[0]) / l, (q[1] - J[1]) / l; return (J[0] + a * d - b * g, J[1] + b * d + a * g)
    with _lapis(v, "pelat buhul"): v.poli(list(unary_union([LineString([J, t(q, panjang)]).buffer(lebar_ / 2, cap_style=2) for q in ujung]).convex_hull.exterior.coords)[:-1], G["lihat"], isi=isi)
    with _lapis(v, "sekrup"): SD.titik_sekrup(v, [t(q, d, g) for q in ujung for d in sekrup for g in (-sela, sela)], r)


def garis_potong_miring(v, m, u, n0, n1, no, lembar, ke=1, ujung=4):
    """tanda potong tegak lurus bidang miring m di letak u: dua ujung garis tebal di luar lapisan atap, panahnya sejajar kemiringan. n0, n1 = tempat kedua ujung mulai, ke = 1 melihat ke u besar, -1 ke u kecil"""
    K = v.K; (a, b), (c, d) = v.T(*m.p(u, 0)), v.T(*m.p(u + 1000, 0)); l = math.hypot(c - a, d - b); ux, uy = (c - a) / l * ke, (d - b) / l * ke
    with _lapis(v, "garis potong", "NOTASI"):
        for n, s in ((n0, -1), (n1, 1)):
            (x, y), (p, q) = v.T(*m.p(u, n)), v.T(*m.p(u, n + s * ujung * v.skala)); K.garis(x, y, p, q, G["potong"]); K.garis(p, q, p + ux * 3, q + uy * 3, G["kusen"]); S.kepala_panah(K, p + ux * 4.4, q + uy * 4.4, math.atan2(uy, ux), 2.2); K.teks(no, p - ux * 2.4, q - uy * 2.4, 2.0, "cc", b=True, latar=True)
    K.catat("garis potong", no=no, lembar=lembar, p=(*v.T(*m.p(u, n0)), *v.T(*m.p(u, n1))))


def lis_tetes(v, m, u, n, masuk=100, turun=36, tekuk=9):
    """lembar galvalum di tepi bawah atap: masuk di bawah membran, turun di depan lisplang, ujungnya ditekuk keluar supaya air lepas"""
    s = 1 if masuk > 0 else -1; lipat(v, [m.p(u + masuk, n), m.p(u, n), m.p(u, n - turun), m.p(u - s * tekuk, n - turun - tekuk)], tag="lis tetes")


def lisplang(v, m, u, n, tinggi=150, papan=9, rangka=(20, 40), s=1):
    """papan lisplang tegak lurus atap, disekrup ke dua hollow di belakangnya. u = muka luarnya, n = sisi atasnya, s = arah ke dalam atap"""
    a, b = rangka
    for q in (n - 5, n - tinggi + b + 5):
        with _lapis(v, "hollow"): m.pita(v, u + s * papan, u + s * (papan + a), q - b, q, G["kusen"], isi="#fff"); m.pita(v, u + s * (papan + 3), u + s * (papan + a - 3), q - b + 3, q - 3, G["arsir"])
    with _lapis(v, "lisplang"): m.pita(v, u, u + s * papan, n - tinggi, n, G["kusen"], isi=PAPAN)


# ================================================================== siku, kasa, dan flashing dinding
def siku(v, x, z, keluar=(0, 1), kaki=50, t=5, panjang=60, tanam=80, d=10, isi="#dfe3e6"):
    """siku baja di muka beton, dilihat dari samping: satu kaki diangkur ke beton, satu kaki disekrup ke badan kasau (4 sekrup). x, z = muka betonnya, keluar = arah menjauh dari beton"""
    e, g = keluar; f = lambda a, b: (x + e * a + g * b, z + g * a - e * b); h = panjang / 2
    with _lapis(v, "siku"): v.poli([f(t, -h), f(t, h), f(kaki, h), f(kaki, -h)], G["lihat"], isi=isi); v.poli([f(0, -h), f(0, h), f(t, h), f(t, -h)], G["bantu"], isi="#333")
    with _lapis(v, "sekrup"): SD.titik_sekrup(v, [f(a, b) for a in (kaki * .45, kaki * .8) for b in (-h * .55, h * .55)], .5)
    SD.baut_tanam(v, *f(t, 0), tanam + t, d, math.degrees(math.atan2(-g, -e)))


def kasa(v, *p, c="#555"):
    with _lapis(v, "kasa"): v.K.poli(v.P(p), G["lihat"], c, tutup=False, pola="halus")


def flashing_dinding(v, x, z, ke=1, naik=150, datar=100, alur_=15, m=None):
    """flashing di pertemuan atap dan dinding: datar di atas genteng, naik di dinding, ujung atasnya masuk alur dan ditutup sealant"""
    zt = z + naik; lipat(v, [(x - ke * (alur_ - 4), zt), (x + ke * 3, zt), (x + ke * 3, z + 5), (x + ke * datar, z + 5)], tag="flashing"); alur(v, x, zt, ke, alur_)
    with _lapis(v, "sealant"): v.poli([(x + ke * (datar - 12), z + 1), (x + ke * (datar + 5), z + 1), (x + ke * datar, z + 9)], None, isi=SEAL)


# ================================================================== roof drain dan peluap
def roof_drain(v, x, zp, zb, d=89, lubang=114, piring=150, kubah=104, leher=85, gelap="#9aa3a9", bawah=None):
    """roof drain terpotong di plat. zp = muka atas piringannya, zb = sisi bawah plat, bawah = ujung bawah pipa yang digambar. Celah di antara pipa dan beton diisi grout"""
    r, l, p = d / 2, lubang / 2, piring / 2; dd = 4; z0 = zb if bawah is None else bawah
    for s in (-1, 1):
        q = [(x + s * r, zb), (x + s * l, zb), (x + s * l, zp - 5), (x + s * r, zp - 5)]
        with _lapis(v, "grout"): v.poli(q, G["bantu"], isi="#e6dfcf"); S.arsir_bahan(v, [q], "screed")
    with v.K.lapis("PIPA"), v.K.tag("pipa:air_hujan"):
        v.kotak(x - r, z0, x + r, zp - 12, None, isi="#fff")
        for s in (-1, 1): v.poli([(x + s * r, z0), (x + s * (r - dd), z0), (x + s * (r - dd), zp - 12), (x + s * r, zp - 12)], G["bantu"], c=W["air_hujan"], isi="#e7dcf5")
    with _lapis(v, "roof drain"):
        for s in (-1, 1): i = r - dd - 1; v.poli([(x + s * i, zp - leher), (x + s * (i - 4), zp - leher), (x + s * (i - 4), zp), (x + s * p, zp), (x + s * p, zp - 5), (x + s * i, zp - 5)], G["bantu"], isi=gelap)
    S.saringan(v, x, zp + 5, kubah); v.K.catat("roof drain potong", x=v.X(x), z=zp)


def air_tahan(v, p, z, x0, x1, isi="#dcedf9"):
    """air yang tertahan waktu saringan mampet: isian biru pucat dan garis muka airnya. p = bidang airnya, z = muka air"""
    with _lapis(v, "muka air", "LANTAI"): v.poli(p, None, isi=isi)
    with _lapis(v, "muka air", "NOTASI"): v.K.poli(v.P([(x0, z), (x1, z)]), G["sedang"], W["arah_air"], tutup=False, pola="putus")


def belokan(v, x, z, ke=-1, d=100, naik=93, datar=103, r=50, sistem="air_hujan"):
    """elbow 90 derajat dari samping: dari atas turun lalu ke samping. (x, z) = pertemuan dua sumbunya, naik dan datar = panjang dua ujungnya dari situ, d = garis tengah luar soketnya"""
    q = [i * math.pi / 16 for i in range(9)]; S.pipa_jalur(v, [(x, z + naik)] + [(x + ke * r * (1 - math.cos(t)), z + r * (1 - math.sin(t))) for t in q] + [(x + ke * datar, z)], d, sistem, halus_=False)


def ujung_elbow(v, x, z, zt, d=100, sistem="air_hujan"):
    """elbow yang belok menjauhi mata: badannya turun, bawahnya bulat"""
    r = d / 2
    with v.K.lapis("PIPA"), v.K.tag("pipa:" + sistem): v.poli([(x - r, zt)] + [(x - r * math.cos(math.radians(a)), z - r * math.sin(math.radians(a))) for a in range(0, 181, 15)] + [(x + r, zt)], G["kusen"], c=W[sistem], isi="#fff")


# ================================================================== besi tipis buat detail arsitektur
def besi(v, p):
    """besi di detail yang bahasannya bukan besi: garis tipis, ukurannya dibaca di lembar struktur. Catatannya sama dengan S.besi"""
    with _lapis(v, "besi", "BESI"): v.poli(p, G["lihat"], c=W["besi"], tutup=False)
    v.K.catat("besi", p=v.P(p))


def besi_titik(v, P, r=.42):
    with _lapis(v, "besi", "BESI"): [v.K.bulat(*v.T(*q), r, None, isi=W["besi"]) for q in P]
    v.K.catat("besi", p=v.P(P), titik=True)


def ukur_patah(v, a, b, y, ext):
    """satu ruas ukuran mendatar yang lewat celah patah: angkanya tetap ukuran asli"""
    p, q = v.X(a), v.X(b); v.K.ukur("h", y, [p, q], abs((b - a) / (q - p)), ext)
