"""simbol_denah.py: simbol tambahan buat denah rooftop, denah atap, dan rencana tapak. Umum, tanpa data proyek.

Yang sudah ada di simbol.py (dinding, void, talang, roof drain, taman, mobil) dipakai dari sana. Di sini cuma yang belum ada:
bak tanaman, toren dan menaranya, tabung, pompa, panel surya, lubang peluap, green house, batas tanah, jalan, dan bak air di dalam tanah.
"""
import math
import simbol as S
from kertas import G, H, W, gabung, lebar, muda, tebar
K4 = S.kotak4
PUCAT = "#868686"                                                               # garis benda yang dilihat dari atas, bukan yang kepotong
ALAT = "#3a3a3a"


# ================================================================== pintu geser dan lipat
def panah_geser(v, x0, y0, x1, y1):
    """arah buka daun geser atau lipat: panah tipis di samping daunnya, jadi garis daun dan relnya tetap utuh"""
    K = v.K; (a, b), (e, f) = v.T(x0, y0), v.T(x1, y1); q = math.atan2(f - b, e - a)
    with K.lapis("NOTASI"), K.tag("arah geser"): K.garis(a, b, e, f, G["bantu"]); S.kepala_panah(K, e, f, q, 1.7)
    K.catat("panah geser", x=a, y=b)


def kantong_geser(v, b, ujung):
    """rel pintu geser yang terus masuk ke kantong dinding, dan letak daunnya waktu kebuka (garis putus). b = data bukaan yang sama dengan S.bukaan_denah, ujung = ujung kantongnya di sumbu pintu"""
    K = v.K; n = b.get("daun", 2); rel = b.get("rel", range(n)); m = max(rel); ks = b.get("kusen", 40); f = b.get("lebar_kusen", b["t"]); g = min(36, (f - 20) / (m + 1)); d = (b["sampai"] - b["dari"] - 2 * ks + (n - 1) * 50) / n
    s = 1 if ujung > b["sampai"] else -1; mulai = b["sampai"] if s > 0 else b["dari"]; h = b["sumbu"] == "h"; t = m * g / 2 + 11; q = lambda u, w: (u, b["c"] + w) if h else (b["c"] + w, u)
    with K.lapis("NOTASI"), K.tag("kantong geser"):
        for i in range(m + 1): w = (i - m / 2) * g; v.garis(*q(mulai, w), *q(ujung - s * d, w), G["bantu"], c="#777777")
        v.poli([q(ujung - s * d, -t), q(ujung, -t), q(ujung, t), q(ujung - s * d, t)], G["lihat"], c="#333333", pola="putus")


def undakan_pintu(v, x, y, mm, turun="atas", angka=(2.9, -2.2)):
    """tanda beda tinggi tepat di ambang pintu geser. Bentuknya sama dengan S.undakan (dicermin, bukan diputar: lantai rendah selalu lebih ke bawah atau ke kanan di kertas, arsirnya di bawah garis) tapi tanpa alas putih, jadi garis daunnya tidak keputus. angka = geseran tulisannya dari titik (x, y), mm kertas"""
    K = v.K; X, Y = v.T(x, y); a, k = {"atas": (0, 1), "kanan": (90, 1), "bawah": (0, -1), "kiri": (90, -1)}[turun]; q = (lambda u, w: (X + u, Y + w * k)) if a == 0 else (lambda u, w: (X - w * k, Y + u))
    with K.lapis("NOTASI"), K.tag("undakan"):
        K.poli([q(-1, 3.4), q(-1, 0), q(.8, 0), q(.8, -3.4)], G["kusen"], tutup=False)
        K.banyak([(*q(-1, 3.2 - i * .85), *q(-.2, 3.6 - i * .85)) for i in range(4)] + [(*q(.8, -.4 - i * .85), *q(1.6, 0 - i * .85)) for i in range(4)], G["bantu"])
    with K.lapis("TEKS"), K.tag("undakan"): K.teks("-%d" % mm, X + angka[0], Y + angka[1], H["ukuran"], "cc", b=True, latar=True)
    K.catat("undakan", mm=mm, x=X, y=Y)


# ================================================================== rooftop dan atap
def tudung_buang(v, x0, y0, x1, y1, c="#0b7f8c"):
    """tudung ujung saluran buang udara yang nongol di muka dinding, dilihat dari atas: kotak kecil bersirip"""
    K = v.K; t = x1 - x0 > y1 - y0
    with K.lapis("NOTASI"), K.tag("tudung buang"):
        v.kotak(x0, y0, x1, y1, G["kusen"], c=c, isi="#e0f3f5"); [v.garis(*((x0 + (x1 - x0) * i / 4, y0, x0 + (x1 - x0) * i / 4, y1) if t else (x0, y0 + (y1 - y0) * i / 4, x1, y0 + (y1 - y0) * i / 4)), G["bantu"], c=c) for i in (1, 2, 3)]


def bak_tanaman(v, x0, y0, x1, y1, tebal=100, k=0, r=None):
    """bak tanaman dari atas: dinding bak, tanah, semak. Semuanya di lapis lanskap, jadi dindingnya tidak nutupin tanamannya"""
    K = v.K
    with K.lapis("LANSKAP"), K.tag("bak tanaman"):
        v.kotak(x0, y0, x1, y1, G["bantu"], c=PUCAT, isi="#ffffff"); v.kotak(x0 + tebal, y0 + tebal, x1 - tebal, y1 - tebal, G["bantu"], c=PUCAT, isi=W["taman"])
    t = x1 - x0 > y1 - y0; a, b = min(x1 - x0, y1 - y0), max(x1 - x0, y1 - y0); r = r or (a - 2 * tebal) * .62; n = max(1, int((b - 2 * tebal) / (r * 2.05)))
    for j in range(n):
        u = -b / 2 + tebal + r + j * (b - 2 * tebal - 2 * r) / max(n - 1, 1) if n > 1 else 0; S.semak(v, (x0 + x1) / 2 + (u if t else 0), (y0 + y1) / 2 + (0 if t else u), r, k + j)


def rak_tanaman(v, x0, y0, x1, y1, tingkat=3, k=0):
    """rak tanaman bertingkat dari atas, dua sisi: tiap tingkat satu garis, pot kecil di tiap talamnya"""
    K = v.K; t = x1 - x0 > y1 - y0; a = min(x1 - x0, y1 - y0); s = a / 2 / (tingkat + .35)
    with K.lapis("LANSKAP"), K.tag("rak tanaman"):
        for i in range(tingkat + 1): u = (0, i * s) if t else (i * s, 0); v.kotak(x0 + u[0], y0 + u[1], x1 - u[0], y1 - u[1], G["bantu"], c=PUCAT, isi="#ffffff" if i == 0 else None)
    n = int((max(x1 - x0, y1 - y0) - 100) / 230)
    for j in range(n):
        for q in (s * .5, a - s * .5): p = (150 + j * (max(x1 - x0, y1 - y0) - 300) / max(n - 1, 1), q); S.semak(v, x0 + (p[0] if t else p[1]), y0 + (p[1] if t else p[0]), s * .46, k + j)


def toren(v, x, y, d, di_atas=False):
    """toren dilihat dari atas: badan, bahu, tutup. di_atas = letaknya di atas garis potong, jadi garisnya putus"""
    K = v.K; o = dict(pola="putus") if di_atas else {}
    with K.lapis("NOTASI" if di_atas else "SANITAIR"), K.tag("di atas" if di_atas else "toren"):
        v.bulat(x, y, d / 2, G["sedang"], c=ALAT, isi=None if di_atas else "#f4f8fb", **o); v.bulat(x, y, d * .39, G["bantu"], c=ALAT, **o); v.bulat(x, y, d * .14, G["bantu"], c=ALAT, isi=None if di_atas else "#ffffff")


def tabung(v, x, y, d, isi="#f4f8fb"):
    """filter atau tangki kecil dari atas"""
    K = v.K
    with K.lapis("SANITAIR"), K.tag("tabung"): v.bulat(x, y, d / 2, G["sedang"], c=ALAT, isi=isi); v.bulat(x, y, d * .2, G["bantu"], c=ALAT)


def pompa(v, x0, y0, x1, y1):
    """pompa dari atas: kaki, motor, rumah kipas"""
    K = v.K; t = x1 - x0 > y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; b = min(x1 - x0, y1 - y0)
    with K.lapis("SANITAIR"), K.tag("pompa"):
        v.kotak(x0, y0, x1, y1, G["bantu"], c=ALAT, isi="#ffffff"); (v.kotak(x0 + b * .1, cy - b * .28, x1 - b * .75, cy + b * .28, G["bantu"], c=ALAT) if t else v.kotak(cx - b * .28, y0 + b * .1, cx + b * .28, y1 - b * .75, G["bantu"], c=ALAT))
        a, c = (x1 - b * .42, cy) if t else (cx, y1 - b * .42); v.bulat(a, c, b * .34, G["sedang"], c=ALAT, isi="#ffffff"); v.bulat(a, c, b * .09, None, isi=ALAT)


def menara(v, x0, y0, x1, y1, kaki=100, rangka=100):
    """menara toren: kakinya kepotong (hitam), rangka atasnya di atas garis potong (putus)"""
    K = v.K
    with K.lapis("NOTASI"), K.tag("di atas"):
        for q in ((x0, y0, x1, y1), (x0 + rangka, y0 + rangka, x1 - rangka, y1 - rangka)): v.kotak(*q, G["bantu"], c="#333", pola="putus")
    with K.lapis("GARIS POTONG"), K.tag("kaki menara"):
        for a in (x0, x1 - kaki):
            for b in (y0, y1 - kaki): v.kotak(a, b, a + kaki, b + kaki, G["kusen"], isi="#ffffff"); v.kotak(a + 6, b + 6, a + kaki - 6, b + kaki - 6, G["bantu"])


def panel_surya(v, x0, y0, x1, y1, kolom, baris, sel=(6, 10)):
    """panel surya dari atas: bingkai tiap modul dan garis selnya"""
    K = v.K; w, h = (x1 - x0) / kolom, (y1 - y0) / baris; g = []
    with K.lapis("SANITAIR"), K.tag("panel surya"):
        for i in range(kolom):
            for j in range(baris):
                a, b = x0 + i * w, y0 + j * h; v.kotak(a + 10, b + 10, a + w - 10, b + h - 10, G["sedang"], c="#4a5a6a", isi="#eef3f8"); m, n = sel if w < h else sel[::-1]
                g += [(a + 10 + (w - 20) * q / m, b + 10, a + 10 + (w - 20) * q / m, b + h - 10) for q in range(1, m)] + [(a + 10, b + 10 + (h - 20) * q / n, a + w - 10, b + 10 + (h - 20) * q / n) for q in range(1, n)]
        v.banyak(g, G["arsir"], c="#b9c6d3")


def peluap(v, x, y, ke, tebal=150, d=50, kode=None, dx=0, dy=0, lebih=60):
    """lubang peluap: pipa pendek nembus dinding, panah ke luar. (x, y) = tengah dinding, ke = arah luar di kertas"""
    K = v.K; c = W["air_hujan"]; ux, uy = S.HADAP[ke]; a, b = tebal / 2 + lebih, d / 2; q = lambda s: (x + ux * s, y + uy * s)
    with K.lapis("PIPA"), K.tag("luapan"):
        (v.kotak(x - a, y - b, x + a, y + b, G["lihat"], c=c, isi="#fff") if ux else v.kotak(x - b, y - a, x + b, y + a, G["lihat"], c=c, isi="#fff"))
    with K.lapis("NOTASI"), K.tag("luapan"): (p, r), (s, t) = v.T(*q(a)), v.T(*q(a + 150)); K.garis(p, r, s, t, G["lihat"], c); S.kepala_panah(K, s + ux * .9, t + uy * .9, math.atan2(uy, ux), 1.7, c)
    if kode:
        X, Y = v.T(x, y)
        with K.lapis("TEKS"), K.tag("luapan"): K.teks(kode, X + dx, Y + dy, H["kecil"], "cc", b=True, c=c, latar=True)
    K.catat("peluap", kode=kode, x=v.X(x), y=v.Y(y))


def ambang_rangka(v, loops, tiang, kaca=()):
    """dinding rangka tembus cahaya di denah: pasangan rendah di bawahnya (dua garis), tiang kepotong (hitam), lembar tembus cahaya (dua garis tipis biru)"""
    K = v.K
    with K.lapis("SANITAIR"), K.tag("dinding rendah"): v.bidang(gabung(loops) if len(loops) > 1 else loops, "#ffffff", G["lihat"])
    with K.lapis("GARIS POTONG"), K.tag("dinding rangka"):
        for q in kaca: v.kotak(*q, G["bantu"], c="#5f7f92", isi=W["kaca"])
        for q in tiang: v.kotak(*q, G["kusen"], isi="#333333")


# ================================================================== situasi dan tapak
def jalan(v, x0, y0, x1, y1, patah=True):
    """badan jalan di depan tanah: abu pucat berbintik. patah = lebarnya tidak diukur, jadi sisi jauhnya ditutup garis patah"""
    K = v.K
    with K.lapis("LANSKAP"), K.tag("jalan"): v.kotak(x0, y0, x1, y1, None, isi="#eeeeee"); K.titik(tebar([v.P(K4(x0, y0, x1, y1))], 2.2), .12, "#b9b9b9")
    if patah: S.garis_putus(K, v.X(x0), v.Y(y0), v.X(x0), v.Y(y1))


def tetangga(v, x0, y0, x1, y1, nama=None, jarak=1.8):
    """tanah atau rumah sebelah: arsir miring pucat, tanpa garis tepi luar karena ukurannya bukan bagian pekerjaan"""
    K = v.K
    with K.lapis("HATCH"), K.tag("tetangga"): v.arsir([K4(x0, y0, x1, y1)], 45, jarak, G["arsir"], "#b5b5b5")
    if nama:
        t = abs(y1 - y0) > abs(x1 - x0); X, Y = v.T((x0 + x1) / 2, (y0 + y1) / 2)
        with K.lapis("TEKS"), K.tag("tetangga"): K.teks(nama, X, Y, H["ukuran"], "cc", rot=90 if t else 0, c="#555555", latar=True)


def batas_tanah(v, x0, y0, x1, y1):
    """batas tanah: garis strip titik merah dan patok di tiap sudutnya"""
    K = v.K; c = W["sorot"]
    with K.lapis("NOTASI"), K.tag("batas tanah"):
        v.poli(K4(x0, y0, x1, y1), G["besi_besar"], c=c, pola="potong")
        for x, y in K4(x0, y0, x1, y1): X, Y = v.T(x, y); K.kotak(X - .9, Y - .9, X + .9, Y + .9, G["sedang"], c=c, isi="#ffffff"); K.garis(X - .9, Y - .9, X + .9, Y + .9, G["bantu"], c); K.garis(X - .9, Y + .9, X + .9, Y - .9, G["bantu"], c)


def titik_tetap(v, x, y, r=2.3):
    """titik ikat ukuran di lapangan: lingkaran silang di sudut yang tidak berubah"""
    K = v.K; X, Y = v.T(x, y); c = W["sorot"]
    with K.lapis("NOTASI"), K.tag("titik tetap"): K.bulat(X, Y, r, G["lihat"], c=c); [K.garis(X - a, Y - b, X + a, Y + b, G["bantu"], c) for a, b in ((r + 1, 0), (0, r + 1))]


def selokan(v, x0, y0, x1, y1, t=100):
    """saluran bertutup di depan tanah dari atas: dinding luar dan dalamnya garis putus karena ketutup"""
    K = v.K; c = "#4a6a80"
    with K.lapis("SANITAIR"), K.tag("selokan"):
        v.kotak(x0 + t, y0, x1 - t, y1, None, isi="#e3eef5")
        for x, w in ((x0, "lihat"), (x0 + t, "bantu"), (x1 - t, "bantu"), (x1, "lihat")): v.garis(x, y0, x, y1, G[w], c=c, pola="putus")


def dalam_tanah(v, x0, y0, x1, y1, sistem, bulat=None, tutup=250):
    """tangki atau sumur di dalam tanah dari atas: garis putus, isi pucat warna sistemnya, tutup orangnya di tengah. bulat = garis tengah kalau bentuknya sumur"""
    K = v.K; c = W[sistem]; x, y = (x0 + x1) / 2, (y0 + y1) / 2
    with K.lapis("SANITAIR"), K.tag("dalam tanah"):
        if bulat: v.bulat(x, y, bulat / 2, G["kusen"], c=c, isi=muda(c, .86), pola="putus")
        else: v.kotak(x0, y0, x1, y1, G["kusen"], c=c, isi=muda(c, .86), pola="putus")
        v.bulat(x, y, tutup, G["bantu"], c=c, isi="#ffffff")


def bak_kontrol(v, x0, y0, x1, y1, sistem):
    """bak kontrol dari atas: bibir, tutup beton bersilang"""
    K = v.K; c = W[sistem]; t = (x1 - x0) * .14
    with K.lapis("SANITAIR"), K.tag("bak kontrol"):
        v.kotak(x0, y0, x1, y1, G["lihat"], c=c, isi="#ffffff"); v.kotak(x0 + t, y0 + t, x1 - t, y1 - t, G["bantu"], c=c, isi=muda(c, .8)); v.garis(x0 + t, y0 + t, x1 - t, y1 - t, G["bantu"], c=c); v.garis(x0 + t, y1 - t, x1 - t, y0 + t, G["bantu"], c=c)


def pipa_tapak(v, ruas, sistem, w="kusen", arah=900, beda=4):
    """jalur pipa di dalam tanah: satu garis warna sistemnya. ruas = [(x0, y0, z0, x1, y1, z1)] mm. Ruas yang lebih panjang dari arah dapat panah ke ujung yang lebih rendah"""
    K = v.K; c = W[sistem]
    with K.lapis("PIPA"), K.tag("pipa tapak:" + sistem):
        for a, b, z0, d, e, z1 in ruas: v.garis(a, b, d, e, G[w], c=c)
    with K.lapis("NOTASI"), K.tag("arah pipa"):
        for a, b, z0, d, e, z1 in ruas:
            if math.hypot(d - a, e - b) < arah or abs(z1 - z0) < beda: continue
            if z1 > z0: a, b, d, e = d, e, a, b
            t = math.atan2(e - b, d - a); X, Y = v.T(a + (d - a) * .55, b + (e - b) * .55); S.kepala_panah(K, X, Y, t, 1.9, c)


def nomor_benda(v, x, y, no, X=None, Y=None, r=1.9):
    """nomor benda di lingkaran hitam, garis tipis ke bendanya. (x, y) = benda, (X, Y) = letak lingkarannya di kertas; kosong = tepat di bendanya"""
    K = v.K; a, b = v.T(x, y); X, Y = (a if X is None else X), (b if Y is None else Y); L = math.hypot(X - a, Y - b)
    with K.lapis("NOTASI"), K.tag("kode benda"):
        if L > r: K.garis(a, b, X - (X - a) / L * r, Y - (Y - b) / L * r, G["bantu"], "#222222"); K.bulat(a, b, .45, None, isi="#222222")
        K.bulat(X, Y, r, G["bantu"], c="#222222", isi="#222222")
    with K.lapis("TEKS"), K.tag("kode benda"): K.teks(no, X, Y, H["ukuran"], "cc", b=True, c="#ffffff")
    K.catat("benda", no=str(no), x=X, y=Y)


# ================================================================== sampul
def arah_tampak(K, x, y, arah, nama, lembar):
    """arah orang melihat waktu tampaknya digambar: segitiga hitam, namanya dan nomor lembarnya di pangkalnya. arah = kiri, kanan, atas, bawah"""
    dx, dy = {"kiri": (-1, 0), "kanan": (1, 0), "atas": (0, -1), "bawah": (0, 1)}[arah]; a, b = 2.6, 1.9
    with K.lapis("NOTASI"), K.tag("arah tampak"): K.poli([(x + dx * a, y + dy * a), (x - dy * b, y + dx * b), (x + dy * b, y - dx * b)], None, isi="#000000")
    with K.lapis("TEKS"), K.tag("arah tampak"):
        if dx: [K.teks(t, x - dx * 1.3, y + (i - .5) * 3, H["ukuran"], "cr" if dx > 0 else "cl", b=i == 0) for i, t in enumerate((nama, lembar))]
        else: K.teks("%s, %s" % (nama, lembar), x, y - dy * 2.2, H["ukuran"], "cc", b=True)


def foto_kecil(berkas, ke, px, mutu=88):
    """salinan JPEG selebar px. Foto PNG besar bikin SVG-nya belasan MB dan qlmanage macet, jadi yang ditanam salinan ini. Dibuat ulang kalau aslinya lebih baru"""
    import os, subprocess
    if not os.path.exists(ke) or os.path.getmtime(ke) < os.path.getmtime(berkas): subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", str(mutu), "-Z", str(px), berkas, "--out", ke], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return ke if os.path.exists(ke) else berkas


def foto_3d(K, x0, y0, x1, y1, judul_, berkas=None, salinan=None):
    """gambar 3D dengan bingkai dan judulnya di bawah. Berkasnya belum ada = kotak abu bertulisan judul, jadi lembarnya tetap bisa dicek. salinan = letak salinan JPEG kecilnya, 9 piksel tiap mm kertas"""
    import os
    f = next((q for q in ([berkas] if isinstance(berkas, str) else berkas or []) if os.path.exists(q)), None); f = foto_kecil(f, salinan, round(9 * max(x1 - x0, y1 - y0))) if f and salinan else f
    with K.lapis("MODEL"), K.tag("foto 3d"):
        K.kotak(x0, y0, x1, y1, None, isi="#ffffff" if f else "#ededed")
        if f: K.foto(f, x0, y0, x1, y1)
        K.kotak(x0, y0, x1, y1, G["bantu"])
        if not f: K.garis(x0, y0, x1, y1, G["arsir"], "#c4c4c4"); K.garis(x0, y1, x1, y0, G["arsir"], "#c4c4c4")
    with K.lapis("TEKS"), K.tag("foto 3d"):
        if not f: K.teks(judul_, (x0 + x1) / 2, (y0 + y1) / 2 - 1.8, H["sub"], "cc", b=True, c="#444444", latar="#ededed"); K.teks("GAMBAR 3D MENYUSUL", (x0 + x1) / 2, (y0 + y1) / 2 + 2, H["ukuran"], "cc", c="#444444", latar="#ededed")
        K.teks(judul_, x0, y1 + 3, H["label"], "cl", b=True)
    K.catat("foto 3d", judul=judul_, ada=bool(f))
