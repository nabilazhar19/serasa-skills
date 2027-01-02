#!/usr/bin/env python3
"""umum.py: lembar yang isinya sama di semua proyek. Dipanggil langsung, tidak digambar ulang per proyek.

  notasi(KOP)                      GN-0003, semua garis, arsir, tanda, dan singkatan. Digambar pakai simbol.py, jadi contohnya pasti sama dengan yang dipakai di lembar lain
  daftar_gambar(KOP, [L, ...])     GN-0002, dari lembar yang beneran dikirim. Boleh juga daftar (nomor, judul, skala, rev)

Simbol baru di simbol.py ditambah juga ke sini. Uji test_notasi_lengkap gagal kalau ada yang kelewat."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simbol as S
from kertas import G, H, W, Pandang
from lembar import Lembar, kop_lembar

K4 = S.kotak4


def _garis(n, c="#000", pola=None, w=None):
    def f(v):
        with v.K.lapis("NOTASI"): v.K.garis(v.ox - 9.5, v.oy, v.ox + 9.5, v.oy, w or G[n], c, pola)
    return f


def _arsir(bahan, isi="#fff"):
    def f(v):
        k = K4(v.xx(-9.5), v.yy(-3), v.xx(9.5), v.yy(3))
        with v.K.lapis("HATCH"): v.bidang([k], isi); S.arsir_bahan(v, [k], bahan)
        with v.K.lapis("GARIS POTONG"): v.poli(k, G["lihat"])
    return f


def _isi(L, x, y, judul_, isi, w=21, jarak=8.2, awal=0):
    """satu kelompok: contohnya digambar simbol aslinya, artinya di kanan. isi: (gambar(v), skala, tulisan) dengan 0,0 di tengah contoh. Skala minus = dilihat dari samping. awal = tambahan jarak dari judul kalau contoh pertamanya tinggi"""
    def satu(f, s):
        def g(K, a, b):
            v = Pandang(K, a, b, abs(s), naik=s < 0); m = -1 if s < 0 else 1; v.xx, v.yy = (lambda mm: mm * abs(s)), (lambda mm: mm * abs(s) * m); f(v)
        return g
    n = len(L.info)
    with L.lapis("TEKS"): L.teks(judul_, x, y, H["sub"], "tl", b=True)
    y = S.legenda(L, x, y + awal, "", [(satu(f, s), t) for f, s, t in isi], w=w, jarak=jarak, h=H["kecil"]); del L.info[n:]; return y + 2


def notasi(kop, no="GN-0003", judul="NOTASI, ARSIR, DAN SINGKATAN", potongan=("1", "AR-0401"), detail=("3", "AR-1201")):
    """potongan, detail = (nomor, lembar) yang dipakai di contoh tandanya. Isi dengan lembar yang ada di set proyeknya, supaya contohnya nunjuk lembar yang beneran ada"""
    import simbol_kusen as SK, simbol_plafon as SP
    L = Lembar(no, judul, "-", "umum", kop); B = lambda **o: dict(dict(kode="", sumbu="h", c=0, t=150, dari=-450, sampai=450), **o); P = "#000"
    def dinding(v, *b, kolom=()): S.dinding_denah(v, [dict(kotak=(v.xx(-10), -75, v.xx(10), 75))], list(kolom), list(b)); [S.bukaan_denah(v, q) for q in b]
    buka = lambda **o: lambda v: dinding(v, B(**o)); lantai = lambda jenis, **o: lambda v: S.lantai_denah(v, [K4(v.xx(-9.5), v.yy(-3.4), v.xx(9.5), v.yy(3.4))], jenis, pucat=False, **o); kotak = lambda v, a=9.5, b=3.2: (v.xx(-a), v.yy(-b), v.xx(a), v.yy(b))
    def pipa(n): return _garis("lihat", W[n], w=G["besi_besar"])
    def ayun(v): u = Pandang(v.K, v.ox, v.oy + 4, 100); u.xx, u.yy = v.xx, v.yy; dinding(u, B(jenis="pintu", engsel="awal", buka="atas", dari=-400, sampai=400))
    def boven(v): dinding(v, B(jenis="jungkit", dari=-300, sampai=300, ambang=1750)); S.kode_kusen(v, 0, v.yy(-4.6), "BV1")
    def beton_besi(v):
        S.beton(v, [K4(*kotak(v))]); q = v.xx(1); S.besi(v, [(v.xx(-8.5), v.yy(1.9)), (v.xx(8.5), v.yy(1.9))], 10); S.besi_titik(v, [(v.xx(i * 2.6), v.yy(1.9) - 10) for i in range(-3, 4)], 10)
    def cor2(v): S.beton(v, [K4(v.xx(-9.5), v.yy(3.2), v.xx(9.5), 0)]); S.beton(v, [K4(v.xx(-5), 0, v.xx(5), v.yy(-3.2))])
    def lantai_kepotong(v): S.beton(v, [K4(v.xx(-9.5), -120, v.xx(9.5), 0)]); S.lantai_potong(v, v.xx(-9.5), v.xx(9.5), 0, 50)
    def bawah(v): S.lapis_bawah(v, v.xx(-9.5), v.xx(9.5), 65, [(50, "lantai kerja"), (80, "pasir")])
    def tanah_(v): S.tanah(v, [K4(*kotak(v, b=3))]); S.muka_tanah(v, v.xx(-9.5), v.xx(9.5), v.yy(3))
    def baja_c(v):
        with v.K.lapis("GARIS POTONG"): [v.poli([(x + 35, 26), (x + 35, 37.5), (x, 37.5), (x, -37.5), (x + 35, -37.5), (x + 35, -26)], G["kusen"], tutup=False) for x in (v.xx(-5.5), v.xx(2.2))]
    def papan_(v): m = SP.Papan((v.xx(-9.5), v.yy(2.4)), (v.xx(9.5), v.yy(2.4))); SP.gypsum(v, [m.p, m.q]); [SP.hollow_potong(v, m, s) for s in (45, 145)]
    def alu(v): SK.kusen_alu(SK.Sisi(v, (v.xx(-10), v.yy(3.1))))
    def perekat(v):
        with v.K.lapis("GARIS POTONG"): v.kotak(v.xx(-7), v.yy(1.6), v.xx(-3.8), v.yy(-1.6), None, isi=SK.KARET); v.kotak(v.xx(2.4), v.yy(1.6), v.xx(5.6), v.yy(-1.6), G["arsir"], isi=SK.SEALANT)
    def tangga_(v):
        with v.K.lapis("GARIS POTONG"): v.kotak(*kotak(v, 9.5, 3.4), G["bantu"], isi="#fff"); [v.garis(v.xx(-9.5 + i * 2.7), v.yy(-3.4), v.xx(-9.5 + i * 2.7), v.yy(3.4), G["lihat"]) for i in range(1, 7)]
        S.naik(v, [(v.xx(-8.2), 0), (v.xx(8.6), 0)], "")
    def as_(v): v.K.garis(v.ox - 9.5, v.oy, v.ox + 1.6, v.oy, G["bantu"], "#555", "as"); v.K.bulat(v.ox + 5.5, v.oy, 3.9, G["lihat"], isi="#fff"); v.K.teks("A", v.ox + 5.5, v.oy, H["as"], "cc")
    def ukuran(v): v.ukur_h([v.xx(-9), v.xx(1), v.xx(9)], v.oy + 1.4, v.oy + 3.6)
    def kode(v): [S.kode_bahan(v.K, v.ox + a, v.oy, k) for a, k in ((-7, "F55"), (-1, "C12"), (5.4, "R41"))]
    y = _isi(L, 17, 14, "GARIS", [(_garis("tanah"), 50, "MUKA TANAH, GARIS LUAR TAMPAK. 0,70 MM"), (_garis("potong"), 50, "BETON DAN DINDING YANG TERPOTONG. 0,50"), (_garis("potong_kecil"), 50, "BENDA KECIL TERPOTONG, KUSEN. 0,35"), (_garis("lihat"), 50, "BENDA YANG KELIHATAN. 0,25"),
        (_garis("sedang"), 50, "LEBIH JAUH, DAN TANDA. 0,18"), (_garis("bantu"), 50, "UKURAN, PERABOT, PLESTER. 0,13"), (_garis("arsir", "#777"), 50, "ARSIR BAHAN. 0,09"), (_garis("bantu", pola="putus"), 50, "ADA DI ATAS ATAU DI BALIKNYA"), (_garis("bantu", "#555", "as"), 50, "GARIS AS BANGUNAN")], jarak=5.4)
    y = _isi(L, 17, y, "AS DAN UKURAN", [(as_, 50, "AS BANGUNAN, PATOKAN SEMUA UKURAN"), (ukuran, 50, "UKURAN DALAM MM, SATUANNYA TIDAK DITULIS")], jarak=9.5, awal=2.5)
    y = _isi(L, 17, y, "BAHAN YANG TERPOTONG", [(lambda v: S.beton(v, [K4(*kotak(v))]), -20, "BETON. YANG DICOR BERSAMA SATU BENTUK"), (beton_besi, -20, ["BETON DENGAN BESINYA,", "MULAI SKALA 1:25"]), (lambda v: S.dinding_denah(v, [dict(kotak=(v.xx(-9.5), -75, v.xx(9.5), 75))], [], []), 25, "HEBEL 100, PLESTER 25 DUA SISI"), (_arsir("bata"), 20, "BATA MERAH"), (_arsir("batu kali"), 20, "BATU KALI"),
        (lantai_kepotong, -25, "ADUKAN DAN BAHAN JADI DI ATAS PLAT"), (bawah, -25, "LANTAI KERJA, LALU PASIR URUG"), (tanah_, -20, "TANAH"), (_arsir("kayu", "#f1e6cf"), 10, "KAYU DAN MULTIPLEKS"), (_arsir("roster"), 20, "ROSTER"), (lambda v: [S.hollow(v, v.xx(a), 0, 40) for a in (-5, 0, 5)], -10, "BESI HOLLOW"),
        (baja_c, -12, "BAJA RINGAN C75, TEBALNYA DI TABEL"), (papan_, -10, ["PAPAN GYPSUM ATAU GRC DI RANGKA HOLLOW,", "MULAI SKALA 1:20"]), (alu, -10, "KUSEN ALUMINIUM, TENGAHNYA BERONGGA"), (perekat, -5, "KARET HITAM, SEALANT ABU-ABU"),
        (lambda v: S.plafon(v, v.xx(-9.5), v.xx(9.5), v.yy(2.6), v.yy(-3)), -50, "ISI PLAFON DI 1:50. RANGKANYA DI DETAIL"), (lambda v: S.kaca_depan(v, *kotak(v)), -20, "KACA DILIHAT DARI DEPAN"), (lambda v: S.kedap_air(v, [(v.xx(-9.5), v.yy(-1.5)), (v.xx(-6), v.yy(-1.5)), (v.xx(-6), v.yy(1.5)), (v.xx(9.5), v.yy(1.5))]), -10, "LAPISAN KEDAP AIR")], jarak=8.6, awal=1.6)
    x = 104; y = _isi(L, x, 14, "DILIHAT DARI ATAS", [(lantai("ubin", modul=(300, 300)), 50, "KERAMIK, GARISNYA SESUAI UKURAN UBIN"), (lantai("papan"), 50, "VINYL SPC, IKUT ARAH PASANG"), (lantai("deck"), 50, "DECKING"), (lantai("aci"), 50, "SEMEN ACI, ATAU MEMBRAN BITUMEN BERBUTIR"), (lambda v: S.bidang_atap(v, *kotak(v, b=3.4)), 50, "GENTENG BITUMEN"), (lambda v: S.skylight(v, *kotak(v, b=3.4)), 50, "SKYLIGHT"), (lambda v: S.talang(v, *kotak(v, b=3), dalam_=(v.xx(-8), v.yy(-1.7), v.xx(8), v.yy(1.7))), 50, "TALANG BETON, DASARNYA BIRU"),
        (lambda v: S.struktur_bawah(v, [(v.xx(-9.5), 0, v.xx(9.5), 0, 75)]), 50, "RANGKA DI BAWAH PENUTUP ATAP"), (lambda v: (S.taman(v, [K4(*kotak(v, b=3.4))]), S.pohon(v, v.xx(-4), 0, 170), S.semak(v, v.xx(4.5), 0, 120)), 50, "TAMAN, POHON, SEMAK"), (lambda v: S.koral(v, *kotak(v, b=3)), 50, "BATU KORAL"), (lambda v: S.pijakan(v, *kotak(v, 5, 2.6)), 50, "BATU PIJAKAN")], jarak=8.4, awal=1.6)
    y = _isi(L, x, y, "TANDA", [(lambda v: S.void(v, *kotak(v, 9.5, 3.8)), 50, "KOSONG SAMPAI LANTAI BAWAH"), (lambda v: S.shaft(v, *kotak(v, 9.5, 3.8), pipa=((v.xx(-6.6), v.yy(1.2), 110, "air_kotor"), (v.xx(6.6), v.yy(-1.2), 75, "air_bekas"))), 50, "LUBANG PIPA, PIPANYA KELIHATAN"), (lambda v: S.undakan(v, v.xx(-3), 0, 50, "atas"), 50, "BEDA TINGGI LANTAI DALAM MM"),
        (lambda v: S.miring(v, v.xx(-9), 0, v.xx(9), 0, None), 50, "ARAH MIRING LANTAI"), (lambda v: S.arah_air(v, v.xx(-9), 0, v.xx(9), 0), 50, "ARAH AIR DI ATAP DAN TALANG"), (tangga_, 50, "ARAH NAIK TANGGA"), (lambda v: S.mulai_pasang(v, v.xx(-3), v.yy(-3)), 50, "TITIK MULAI PASANG UBIN"), (lambda v: S.level_denah(v, v.xx(-7), 0, "DAK", 8.125, dy=1.4), 50, "LEVEL DALAM METER"),
        (lambda v: S.garis_potong(v, v.ox - 7, v.oy, v.ox - .6, v.oy, *potongan, "atas", ujung=2), 50, "POTONGAN %s DI LEMBAR %s" % potongan), (lambda v: S.tanda_detail(v, v.xx(-9.5), v.yy(-3), v.xx(-2.5), v.yy(3), *detail, titik=(v.ox + 5, v.oy)), 50, "DETAIL %s DI LEMBAR %s" % detail), (lambda v: S.utara(v.K, v.ox, v.oy + .8, 3.2), 50, "ARAH UTARA"), (kode, 50, "KODE BAHAN: LANTAI, PLAFON, ATAP"), (lambda v: S.kode_bahan(v.K, v.ox + 4, v.oy, "W61"), 50, "KODE DINDING, UJUNGNYA DI MUKANYA")], jarak=10.4, awal=2.4)
    x = 191; y = _isi(L, x, 14, "KOLOM, PINTU, DAN JENDELA", [(lambda v: dinding(v, kolom=[dict(kotak=(-150, -75, 150, 75), kode="K1")]), 50, "KOLOM BETON, ABU-ABU PENUH"), (ayun, 100, ["PINTU AYUN, BUKAANNYA KOSONG.", "ENGSEL DI KIRI, MEMBUKA KE ARAH ATAS GAMBAR"]), (buka(jenis="pintu geser"), 50, "PINTU GESER"), (buka(jenis="lipat", dari=-460, sampai=460, daun=4), 50, "PINTU LIPAT"),
        (buka(jenis="pintu pivot", dari=-400, sampai=400), 100, "PINTU POROS"), (buka(jenis="geser"), 50, "JENDELA GESER"), (buka(jenis="ayun"), 100, "JENDELA AYUN"), (buka(jenis="mati"), 50, "KACA MATI"), (boven, 50, ["BOVEN DI ATAS GARIS POTONG, TETAP DIGAMBAR", "DENGAN TINGGI AMBANGNYA"])], jarak=12.6)
    t = lambda f, *q: lambda v: f(v, *q)
    y = _isi(L, x, y, "SANITAIR DAN DRAIN", [(t(S.kloset, -345, 0, "kanan"), 50, "KLOSET DUDUK (CL)"), (t(S.kloset_jongkok, -250, 0, "kanan"), 50, "KLOSET JONGKOK (CL)"), (t(S.wastafel, 0, -250, "bawah"), 50, "WASTAFEL (WT)"), (t(S.shower, -200, 0, "kanan"), 50, "SHOWER (SW)"), (t(S.semprotan, -60, 0, "kanan"), 50, "SEMPROTAN (JW)"), (lambda v: S.sekat_kaca(v, v.xx(-9), -12, v.xx(9), 12), 50, "SEKAT KACA SHOWER"), (lambda v: S.fd(v, 0, 0, (0, 0), tulis=False), 50, "FLOOR DRAIN (FD), SELALU DI SUDUT"), (lambda v: S.rd(v, 0, 0, ""), 50, "ROOF DRAIN (RD), DI TITIK TERENDAH")], jarak=13, awal=5)
    x = 279; y = _isi(L, x, 14, "WARNA PIPA DAN KABEL, SAMA DI SEMUA LEMBAR", [(pipa(n), 50, t_) for n, t_ in (("air_bersih", "AIR BERSIH"), ("air_panas", "AIR PANAS"), ("air_bekas", "AIR BEKAS: WASTAFEL, SHOWER, DAPUR"), ("air_kotor", "AIR KOTOR: KLOSET"), ("vent", "VENT"), ("air_hujan", "AIR HUJAN"), ("freon", "PIPA FREON AC"), ("led", "LAMPU LED"))], jarak=4.6)
    y = _isi(L, x, y, "BESI BETON", [(lambda v: S.besi(v, [(v.xx(-9), v.yy(1.5)), (v.xx(-9), v.yy(-1.5)), (v.xx(9), v.yy(-1.5))], 10), -10, "BATANG DILIHAT MEMANJANG"), (lambda v: S.besi_titik(v, [(v.xx(i * 3), 0) for i in (-2, -1, 0, 1, 2)], 13), -10, "BATANG DILIHAT DARI UJUNGNYA"), (lambda v: S.sengkang(v, v.xx(-6), v.yy(3.2), v.xx(6), v.yy(-3.2), kait=40), -20, "SENGKANG"),
        (lambda v: S.kode_besi(v, v.xx(-7), v.yy(2), "3", 9, -3), -10, "NOMOR BESI, BENTUKNYA DI TABEL"), (cor2, -20, ["DUA KALI COR, WAJIB ADA TULISAN", "SAMBUNGAN COR"])], jarak=8.6, awal=1)
    y = S.tabel(L, x, y + 1, [("SINGKATAN", 19), ("ARTINYA", 67)], [("FFL", "LEVEL LANTAI JADI"), ("SFL", "LEVEL ATAS BETON"), ("CH", "TINGGI PLAFON DARI LANTAI JADI"), ("AMBANG", "TINGGI SISI BAWAH JENDELA DARI LANTAI JADI"), ("K, KP", "KOLOM, KOLOM PRAKTIS"), ("B, SL, PL", "BALOK, SLOOF, PLAT"), ("PC, JG, LS", "PILE CAP, JANGGUTAN BETON, SELONGSONG PIPA"), ("P, JP", "PINTU, PINTU GESER ATAU LIPAT"), ("J, BV", "JENDELA, BOVEN"), ("F, W, C, R", "BAHAN LANTAI, DINDING, PLAFON, ATAP. NOMORNYA IKUT RAB"), ("CL, WT, SW", "KLOSET, WASTAFEL, SHOWER"), ("JW, KR, WH", "SEMPROTAN, KRAN, PEMANAS AIR"), ("FD, RD", "FLOOR DRAIN, ROOF DRAIN"), ("LP, LT, PT", "LUBANG PELUAP, LUBANG TALANG, PIPA TURUN"), ("D13-150", "BESI ULIR 13 MM TIAP 150 MM"), ("Ø8-150/200", "SENGKANG POLOS 8 MM, TIAP 150 DI TUMPUAN DAN 200 DI LAPANGAN"), ("4 D13", "EMPAT BATANG BESI ULIR 13 MM"), ("TYP", "SAMA DI SEMUA TEMPAT SEJENIS"), ("MENUNGGU PUTUSAN", "BARANGNYA BELUM DIPILIH PEMILIK, JANGAN DIBELI DULU"), ("USULAN", "PILIHAN ARSITEK, BELUM DISETUJUI PEMILIK. JANGAN DIBELI DULU"), ("DITUNDA", "JANGAN DIPASANG DULU, LIHAT KOTAK CATATAN DI KOP")], h=H["kecil"], judul_="SINGKATAN DAN KODE") + 7
    def kolom_(v): k = [dict(kotak=(-75, -150, 75, 150), kode="K1")]; S.dinding_denah(v, [dict(kotak=(v.xx(-9), -75, v.xx(9), 75))], k, []); S.kode_kolom(v, k)
    _isi(L, x, y, "NAMA RUANG DAN LEVEL", [(lambda v: S.ruang(v, v.xx(-2.6), v.yy(-1.4), "KAMAR", 3.3, 3.25, "F55"), 50, ["NAMA RUANG, LEVEL LANTAI JADI (FFL), LEVEL BETON (SFL),", "DAN KODE BAHAN LANTAINYA"]), (lambda v: S.level_potong(v, 0, v.ox - 8.5, "LANTAI 2", 3.3, 3.25, ke=v.ox + 10), -50, "LEVEL DI POTONGAN, GARISNYA MENEMPEL DI LANTAI ITU"), (kolom_, 50, "KODE KOLOM, UKURANNYA DI JADWAL KOLOM")], jarak=14, awal=4)
    return L


def daftar_gambar(kop, LL, no="GN-0002", judul="DAFTAR GAMBAR", baris=58):
    """LL: lembar yang dikirim, atau (nomor, judul, skala, rev). Lembar ini sendiri ikut ditulis kalau belum ada. Isinya dicocokin lagi sama gerbang (aturan daftar_gambar)"""
    D = [q if isinstance(q, tuple) else (q.no, q.judul, q.skala, q.kop["rev"]) for q in LL]; D += [] if any(q[0] == no for q in D) else [(no, judul, "-", kop_lembar(kop, no).get("rev", "0"))]
    N = {"GN": "UMUM", "AR": "ARSITEKTUR", "ST": "STRUKTUR", "EL": "LISTRIK", "ME": "AC", "PL": "PIPA"}; U = list(N); D.sort(key=lambda q: (U.index(q[0][:2]) if q[0][:2] in U else 99, q[0])); L = Lembar(no, judul, "-", "umum", kop); x, y, n = 18, 27, 0
    with L.lapis("TEKS"), L.tag("judul"): L.teks(judul, x, 19, H["judul"], "bl", b=True); L.garis(x, 20.2, x + 110, 20.2, G["kusen"])
    for g in dict.fromkeys(q[0][:2] for q in D):
        G_ = [q for q in D if q[0][:2] == g]
        while G_:
            if n and n + 4 > baris: x, y, n = x + 116, 27, 0
            if x > 260: raise ValueError("daftar gambarnya tidak muat satu lembar, bagi dua: panggil dua kali dengan nomor GN yang beda")
            m = max(baris - n - 2, 1); y = S.tabel(L, x, y, [("NOMOR", 17), ("JUDUL GAMBAR", 66), ("SKALA", 18), ("REV", 9)], [tuple(str(c) for c in q) for q in G_[:m]], judul_="%s, %d LEMBAR" % (N.get(g, g), sum(q[0][:2] == g for q in D)), tinggi=4.2) + 4.5; n += len(G_[:m]) + 3; G_ = G_[m:]
    return L
