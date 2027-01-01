"""Simbol pondasi, beton sambungan, dan lembar standar beton. Isinya umum, data proyek selalu dikasih dari luar."""
import math
import simbol as S, simbol_struktur_detail as SD
from kertas import G, H, W, Pandang, batas, gabung, lebar
from periksa import semua_teks, tag

K4 = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
LEM, GROUT = "#f2c94c", "#e6dfcf"                                                # warna lem angkur dan grout di lubang bor
POLOS = "#c9c9c9"                                                               # beton polos (tanpa besi), sedikit lebih muda dari beton bertulang


def level_muka(v, x, z, t, sisi=1, h=None, garis=0, latar=False):
    """level satu permukaan di potongan: segitiga berdiri di permukaannya, angkanya di samping. sisi = angkanya di kanan (1) atau kiri (-1). garis = panjang garis bantu ke kanan kiri, mm kertas"""
    K = v.K; a, b = v.T(x, z); h = h or H["kecil"]; r = 1.15
    with K.lapis("NOTASI"), K.tag("level"):
        if garis: K.garis(a - garis, b, a + garis, b, G["bantu"])
        K.poli([(a, b), (a - r * .62, b - r), (a + r * .62, b - r)], None, isi="#000")
    with K.lapis("TEKS"), K.tag("level"): K.teks(t, a + sisi * (r * .62 + .7), b - h / 2 - .55, h, "cl" if sisi > 0 else "cr", latar=latar)


def beton_polos(v, bagian, w=None, isi=POLOS):
    """beton tanpa besi yang kepotong. Warnanya sedikit lebih muda, dan wajib ada tulisan BETON POLOS di gambarnya"""
    L = gabung(bagian); w = w or (S.tebal_potong(v) if v.skala > 12 else .5)
    with v.K.lapis("GARIS POTONG"), v.K.tag("beton polos"): v.bidang(L, isi, w)
    v.K.catat("beton polos", loops=[v.P(l) for l in L], skala=v.skala); return L


def urut(K, x, y, no, r=2.1):
    """nomor urutan kerja: bulatan hitam berangka putih. Beda dari nomor besi (merah) dan nomor detail (lingkaran besar)"""
    with K.lapis("NOTASI"), K.tag("urutan"): K.bulat(x, y, r, None, isi="#000"); K.teks(str(no), x, y, 2.0, "cc", b=True, c="#fff")


def besi_lama(v, p, d=10, r=None):
    """batang besi memanjang di dalam beton yang sudah dicor: garis abu-abu, lebih tipis dari besi baru"""
    with v.K.lapis("BESI"), v.K.tag("besi lama"): v.poli(SD.tekuk(p, r or SD.R_UTAMA(d)), G["lihat"], c="#555", tutup=False)


def lubang_bor(v, p, q, d, isi=None):
    """lubang bor berisi lem dari muka beton p sampai dasar lubang q. d = garis tengah lubang mm, isi = GROUT buat bagian lubang tembus yang ditutup grout. Digambar sesudah beton lama, sebelum besinya"""
    (x0, z0), (x1, z1) = p, q; n = math.hypot(x1 - x0, z1 - z0); a, b = -(z1 - z0) / n * d / 2, (x1 - x0) / n * d / 2
    with v.K.lapis("BESI"), v.K.tag("lubang bor"): v.poli([(x0 + a, z0 + b), (x1 + a, z1 + b), (x1 - a, z1 - b), (x0 - a, z0 - b)], G["bantu"], c="#6b5200", isi=isi or LEM)


# ================================================================== pondasi yang sudah dicor
def kode_lama(v, P, no, X, Y, lewat=()):
    """nomor besi di beton lama: sama dengan nomor besi baru, warnanya abu-abu"""
    a = W["besi"]; W["besi"] = "#555"
    try: SD.kode_ke(v, P, no, X, Y, lewat)
    finally: W["besi"] = a


def tiang_lama(v, x, zc, zb, D=300, masuk=75, naik=330, sebar=60, d=13, spiral=8, jarak=200, selimut=50, tepi=None, ekor=70, badan=True):
    """tiang bor lama dari dasar pile cap (zc) sampai batas gambar (zb). Kepalanya masuk ke pile cap, besinya disebar lalu ditekuk. tepi = (kiri, kanan) batas letak besi di pile cap: besi yang lewat batas digambar ditekuk ke dalam.
    badan=True menggambar betonnya. Kembaliannya dict(besi, spiral) titik buat dinomorin"""
    K = v.K; r = D / 2 - selimut - spiral - d / 2; R = r + d / 2 + spiral / 2; a, b = tepi or (-1e9, 1e9)
    if badan: SD.beton_lama(v, [K4(x - D / 2, zb, x + D / 2, zc)])
    with K.lapis("GARIS POTONG"), K.tag("kepala tiang"): v.poli([(x - D / 2, zc), (x - D / 2, zc + masuk), (x + D / 2, zc + masuk), (x + D / 2, zc)], G["sedang"], c="#555", tutup=False, pola="halus")
    for q in (-r, -r * .4, r * .4, r):
        u = max(a, min(b, x + q + q / r * sebar)); s = 1 if q > 0 else -1; s = -s if not a < u + s * ekor < b else s; besi_lama(v, [(x + q, zb), (x + q, zc + masuk), (u, zc + naik), (u + s * ekor, zc + naik)], d, r=2.5 * d)
    z = zc + masuk - 20; Z = []
    with K.lapis("BESI"), K.tag("besi lama"):
        while z - jarak * .5 > zb: v.poli([(x - R, z), (x + R, z - jarak * .5)], G["sedang"], c="#555", tutup=False); Z.append(z); z -= jarak
    return dict(besi=[(x + r, zb + 60)], spiral=(x + R * .4, Z[-1] - jarak * .35) if Z else None)


def besi_cap_lama(v, a, b, zb, za, bawah=(13, 250), atas=(10, 250), samping=10, tepi=50, alas=85, kaki=300):
    """besi pile cap lama di potongan: besi bawah ujungnya naik, besi atas ujungnya turun, arah lainnya kelihatan titik, dan besi samping di tengah tinggi. bawah dan atas = (diameter, jarak titik)"""
    d, s = bawah; e, t = atas; p, q = a + tepi + d / 2, b - tepi - d / 2; z = zb + alas; besi_lama(v, [(p, z + kaki), (p, z), (q, z), (q, z + kaki)], d); n = math.ceil((q - p - 2 * d) / s); B = [(p + d + (q - p - 2 * d) * i / n, z + d, d) for i in range(n + 1)]; SD.titik_lama(v, B)
    p2, q2 = p + d + e, q - d - e; y = za - tepi - e / 2; besi_lama(v, [(p2, y - kaki), (p2, y), (q2, y), (q2, y - kaki)], e); m = math.ceil((q2 - p2 - 2 * e) / t); T = [(p2 + e + (q2 - p2 - 2 * e) * i / m, y - e, e) for i in range(m + 1)]; SD.titik_lama(v, T)
    if samping: SD.titik_lama(v, [(p + d, (zb + za) / 2, samping), (q - d, (zb + za) / 2, samping)])
    return dict(bawah=(p + (q - p) * .3, z), bawah_kiri=B[0][:2], bawah_kanan=B[-1][:2], atas=(p2 + (q2 - p2) * .3, y), atas_kiri=T[0][:2], atas_kanan=T[-1][:2], samping_kiri=(p + d, (zb + za) / 2), samping_kanan=(q - d, (zb + za) / 2))


def beton_lama(v, bagian, kurang=(), kosong=(), w=None, jarak=1.1):
    """beton lama seperti SD.beton_lama, arsirannya dilubangi di kotak kosong supaya tulisan di dalamnya kebaca. kosong: daftar loop"""
    L = gabung(bagian, kurang); A_ = gabung(L, kosong) if kosong else L; K = v.K; w = w or (S.tebal_potong(v) if v.skala > 12 else .5)
    with K.lapis("GARIS POTONG"), K.tag("beton lama"): v.bidang(L, "#ffffff", None); v.arsir(A_, 45, jarak, G["bantu"], SD.ARSIR_LAMA); v.bidang(L, None, w)
    K.catat("beton lama", loops=[v.P(l) for l in L]); return L


def kotak_teks(v, x, z, t, h=None, tepi=.7):
    """kotak tulisan (satu baris atau lebih, rata tengah) di ukuran gambar, buat ngosongin arsiran di belakangnya"""
    t = t if isinstance(t, (list, tuple)) else [t]; h = h or H["ukuran"]; a = (max(lebar(q, h) for q in t) / 2 + tepi) / v.k; b = (len(t) * h * 1.5 / 2 + tepi * .5) / v.k; return K4(x - a, z - b, x + a, z + b)


def batang_lama(v, x, z0, z1, d, datar=False):
    """besi lama setebal aslinya di skala besar: batang putih bergaris tepi, jadi tetap kelihatan di atas beton baru yang abu-abu. datar=True: x jadi tingginya, z0 dan z1 letak mendatarnya"""
    q = d / 2; k = K4(z0, x - q, z1, x + q) if datar else K4(x - q, z0, x + q, z1)
    with v.K.lapis("BESI"), v.K.tag("besi lama"): v.poli(k, G["sedang"], c="#444", isi="#fff")


def stek_bor(v, x, z0, z1, d, datar=False):
    """stek yang dibor dan dilem, setebal aslinya: batang merah penuh. Besi kolom di sekitarnya digambar garis"""
    q = d / 2; k = K4(z0, x - q, z1, x + q) if datar else K4(x - q, z0, x + q, z1)
    with v.K.lapis("BESI"), v.K.tag("besi"): v.poli(k, G["bantu"], c="#7a1010", isi=W["besi"])
    v.K.catat("besi", p=v.P([(z0, x), (z1, x)] if datar else [(x, z0), (x, z1)]))


def lingkaran(x, z, r, n=48): return [(x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def penampang_tiang_lama(v, x, z, D=300, n=5, d=13, spiral=8, selimut=50):
    """penampang tiang bor yang sudah dicor. Kembaliannya letak besinya"""
    beton_lama(v, [lingkaran(x, z, D / 2)]); R = D / 2 - selimut - spiral / 2; r = D / 2 - selimut - spiral - d / 2
    with v.K.lapis("BESI"), v.K.tag("besi lama"): v.poli(lingkaran(x, z, R), G["lihat"], c="#555")
    P = [(x + r * math.sin(2 * math.pi * i / n), z + r * math.cos(2 * math.pi * i / n), d) for i in range(n)]; SD.titik_lama(v, P); return P


def kotak_penting(K, x, y, w, baris, h=None):
    """peringatan yang wajib dibaca: kotak bergaris merah. baris: daftar tulisan, dipecah sendiri selebar w. Kembaliannya letak bawahnya"""
    h = h or H["ukuran"]; B = [q for t in baris for q in SD.pecah(t, h, w - 5)]; t = len(B) * h * 1.55 + 3
    with K.lapis("NOTASI"), K.tag("peringatan"): K.kotak(x, y, x + w, y + t, G["potong_kecil"], c=W["sorot"], isi="#fff")
    with K.lapis("TEKS"), K.tag("peringatan"):
        for i, q in enumerate(B): K.teks(q, x + 2.5, y + 1.8 + (i + .5) * h * 1.55 - .2, h, "cl", b=True, c=W["sorot"])
    return y + t


def bulatkan(K, nama_tag, warna, r=1.75, h=1.8):
    """nomor yang letaknya sudah dicari SS.Tempat diganti jadi bulatan penuh berwarna, angkanya putih. warna: {tulisan: warna}. Nol di depan dibuang: tulis "01" waktu nyari tempat supaya kotaknya selebar bulatannya"""
    T = [(k, t) for k, t, _, g, _ in semua_teks(K) if g == nama_tag]; K.B[:] = [o for o in K.B if not (o["j"] == "teks" and tag(o) == nama_tag)]
    for (a, b, c, d), t in T:
        x, y = (a + c) / 2, (b + d) / 2
        with K.lapis("NOTASI"), K.tag(nama_tag): K.bulat(x, y, r, None, isi=warna[t]); K.teks(t.lstrip("0"), x, y, h, "cc", b=True, c="#fff")


# ================================================================== tahap kerja
def sumbat(v, x, z, d):
    """sumbat di mulut bawah lubang bor yang tembus, supaya lem yang diisi dari atas tidak turun. x = tengah lubang, z = muka bawah beton lama"""
    with v.K.lapis("BESI"), v.K.tag("sumbat"): v.poli([(x - d * 1.1, z), (x + d * 1.1, z), (x + d * .8, z - d * .6), (x - d * .8, z - d * .6)], G["bantu"], c="#000", isi="#6d6d6d")


def batako(v, x0, z0, x1, z1, tinggi=200):
    """batako yang dipakai sebagai bekisting dan ditinggal: warna, arsir bata, dan siar tiap tinggi satu batako dari bawah"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("batako"):
        v.kotak(x0, z0, x1, z1, G["lihat"], isi="#ecd9c6"); S.arsir_bahan(v, [K4(x0, z0, x1, z1)], "bata"); z = z0 + tinggi
        while z < z1 - 20: v.garis(x0, z, x1, z, G["sedang"]); z += tinggi


def panah(K, x0, y0, x1, y1, c="#000", w=None, r=1.5):
    """panah kerja (arah bor, arah tuang), semua mm kertas"""
    n = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / n, (y1 - y0) / n; bx, by = x1 - ux * r * 1.5, y1 - uy * r * 1.5
    with K.lapis("NOTASI"), K.tag("panah kerja"): K.garis(x0, y0, bx, by, w or G["kusen"], c); K.poli([(x1, y1), (bx - uy * r * .6, by + ux * r * .6), (bx + uy * r * .6, by - ux * r * .6)], None, isi=c)


def langkah(K, x, y, isi, w, h=None, r=1.75, sela=1.0):
    """langkah kerja bernomor bulatan hitam. isi: [(nomor, kalimat)]. x, y = pojok kiri atas, w = lebarnya. Kembaliannya letak bawahnya"""
    h = h or H["kecil"]; t = h * 1.5
    for no, k in isi:
        B = SD.pecah(k, h, w - 2 * r - 1.6); urut(K, x + r, y + r, no, r)
        with K.lapis("TEKS"), K.tag("langkah"):
            for i, q in enumerate(B): K.teks(q, x + 2 * r + 1.4, y + r + (i - (min(len(B), 2) - 1) / 2 * (len(B) <= 2)) * t - (t * .5 if len(B) > 2 else 0), h, "cl")
        y += max(2 * r, len(B) * t + (.2 if len(B) > 2 else 0)) + sela
    return y


# ================================================================== lembar standar beton
def batang(v, p, d, r=None, ujung=(True, True), mentah=False):
    """batang besi setebal aslinya, buat gambar kait skala 1:10 ke bawah: badan merah, garis tepi tipis. p = titik pusat besi, sudutnya dilengkungkan jari-jari r di pusat besi (mentah=True: titiknya sudah lengkung).
    ujung = (awal, akhir) ditutup garis. Kembaliannya titik pusat yang sudah lengkung"""
    q = list(p) if mentah else SD.tekuk(p, r or SD.R_UTAMA(d), n=14); N = len(q); A, B = [], []
    for i in range(N):
        a, b = q[max(0, i - 1)], q[min(N - 1, i + 1)]; l = math.dist(a, b) or 1; nx, ny = -(b[1] - a[1]) / l * d / 2, (b[0] - a[0]) / l * d / 2; A.append((q[i][0] + nx, q[i][1] + ny)); B.append((q[i][0] - nx, q[i][1] - ny))
    with v.K.lapis("BESI"), v.K.tag("besi"):
        v.poli(A + B[::-1], None, isi=W["besi"]); [v.poli(k, G["bantu"], c="#7a1010", tutup=False) for k in (A, B)]; [v.poli([A[i], B[i]], G["bantu"], c="#7a1010", tutup=False) for i, u in zip((0, -1), ujung) if u]
    v.K.catat("besi", p=v.P(q)); return q


def pasak(v, x, z, d, t):
    """diameter dalam tekukan: lingkaran putus di sisi dalam besi, tulisannya di tengah lingkaran"""
    with v.K.lapis("NOTASI"), v.K.tag("pasak tekuk"): v.poli(lingkaran(x, z, d / 2), G["bantu"], c="#000", pola="halus")
    with v.K.lapis("TEKS"), v.K.tag("pasak tekuk"): v.K.teks(t, *v.T(x, z), H["kecil"], "cc", b=True)


def pita(v, x0, z0, x1, z1, isi="#ffe9a8", c="#b07d00"):
    """daerah yang ditunjuk di atas beton (letak sambungan besi, daerah sengkang rapat): pita kuning bergaris tepi putus. Digambar sesudah beton, sebelum besinya"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("pita daerah"): v.poli(K4(x0, z0, x1, z1), G["bantu"], c=c, isi=isi, pola="halus")


def kawat(v, P, b=1.5, t=.45):
    """ikatan kawat bendrat: garis hitam pendek melintang di batang yang diikat. P: titik. b dan t mm kertas"""
    with v.K.lapis("BESI"), v.K.tag("kawat"): [v.K.garis(v.X(x) - b, v.Y(z) + t, v.X(x) + b, v.Y(z) - t, G["kusen"], "#000") for x, z in P]
