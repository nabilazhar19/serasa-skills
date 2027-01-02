#!/usr/bin/env python3
"""rumah_contoh.py: lembar contoh. Nabil nulis "cakep" empat kali di lembar AR (30 Des 2026) dan nggak ngoreksi gayanya, jadi gambar proyek harus keluar 1:1 dengan gaya ini.

  python3 rumah_contoh.py [folder keluar] [daftar notasi denah potongan atap detail tangga detail_tangga injakan sanitair]

Rumahnya karangan. Yang ditiru caranya: tebal garis, arsir, tanda, keterangan, dan isi wajib tiap lembar.
"""
import functools, math, os, sys
SINI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(SINI, "..", "scripts"))
from kertas import G, H, W, Pandang, gabung
from lembar import Lembar, kirim
import simbol as S, umum as U

KOP = {"proyek": "RUMAH CONTOH SERASA", "pemilik": "CONTOH", "konsultan": "SERASA ARCHITECT", "arsitek": "SERASA", "struktur": "SERASA", "tgl": "30/12/2026", "rev": "1", "untuk": "CONTOH"}
AS_X = [(0, "1"), (3150, "2"), (4800, "3"), (6150, "4")]
AS_Y = [(0, "A"), (3150, "B"), (4650, "C"), (8700, "D")]

# ---- data denah lantai 2. Proyek asli isinya sama bentuknya, angkanya dari model
DINDING = [dict(kotak=k) for k in (
    (-75, -75, 6225, 75), (-75, -75, 75, 8775), (6075, -75, 6225, 8775), (-75, 8625, 6225, 8775),      # keliling
    (3075, -75, 3225, 3225), (-75, 3075, 4875, 3225), (4725, -75, 4875, 4725), (4725, 4575, 6225, 4725),
    (3525, -75, 3675, 1125), (3075, 975, 3675, 1125))]
KOLOM = [dict(kotak=k, kode="K1") for k in (
    (-75, -75, 75, 225), (3000, -75, 3300, 75), (4650, -75, 4950, 75), (6075, -75, 6225, 225), (-75, 3000, 75, 3300), (3000, 3075, 3300, 3225), (4725, 3000, 4875, 3300), (6075, 3000, 6225, 3300),
    (4725, 4500, 4875, 4800), (6075, 4500, 6225, 4800), (-75, 8475, 75, 8775), (3000, 8625, 3300, 8775), (4650, 8625, 4950, 8775), (6075, 8475, 6225, 8775))]
BUKAAN = [
    dict(kode="P1", jenis="pintu", sumbu="h", c=3150, t=150, dari=2000, sampai=2900, engsel="akhir", buka="atas"),
    dict(kode="P2", jenis="pintu", sumbu="h", c=3150, t=150, dari=3925, sampai=4725, engsel="akhir", buka="atas"),
    dict(kode="J1", jenis="geser", sumbu="v", c=0, t=150, dari=1300, sampai=2900, daun=2, ambang=800),
    dict(kode="BV1", jenis="jungkit", sumbu="v", c=4800, t=150, dari=1300, sampai=1900, ambang=1750),
    dict(kode="J2", jenis="geser", sumbu="v", c=4800, t=150, dari=3300, sampai=4500, daun=2, ambang=400),
    dict(kode="J3", jenis="geser", sumbu="h", c=8700, t=150, dari=900, sampai=2700, daun=2, ambang=400)]
# as pipa air hujan dari as 1 dan as A. Satu angka buat denah, denah atap, potongan, dan detail. Roof drain pas di atas pipa turunnya, jadi tidak ada pipa mendatar di plafon
HUJAN = {"RD1": (262, 2985), "RD2": (190, 8510), "RD3": (5960, 4990), "PT1": (5210, 120)}
ribu = lambda n: "{:,}".format(round(n)).replace(",", ".")
def dari_as(x, y, ax="1", ay="A"): return "%s DARI AS %s, %s DARI AS %s" % (ribu(abs(x - {t: q for q, t in AS_X}[ax])), ax, ribu(abs(y - {t: q for q, t in AS_Y}[ay])), ay)
PELUAP = {"LP1": (0, 3930, 50), "LP2": (0, 8300, 75), "LP3": (5700, 4725, 75)}      # as lubang dan diameternya: talang ke as 1, dak ke as 1, dak ke taman
LETAK_PELUAP = {"LP1": "3.930 DARI AS A", "LP2": "400 DARI AS D", "LP3": "450 DARI AS 4"}
LETAK_HUJAN = {k: dari_as(*HUJAN[k], *a) for k, a in (("RD1", ("1", "A")), ("RD2", ("1", "D")), ("RD3", ("4", "A")), ("PT1", ("1", "A")))}


def wt1(v, x, y, hadap, di=None):
    """wastafel tanam 520 x 375 di meja dalam 525: badannya mulai 107 dari dinding, sisa 43 di depan. Sama dengan AR-0804"""
    def f(p): p.kotak(-440, 0, 440, 525, G["lihat"], isi="#fff"); p.kbulat(-260, 107, 260, 482, 60, G["lihat"], isi="#fff"); p.kbulat(-225, 142, 225, 437, 90, G["bantu"]); p.bulat(0, 222, 18, G["bantu"]); p.kotak(-12, 70, 12, 190, G["bantu"], isi="#fff"); p.bulat(0, 70, 22, G["bantu"], isi="#fff")
    return S._sanitair(v, x, y, hadap, "wastafel", "WT1", f, 525, di)


def sw1(v, x, y, hadap, di=None):
    """shower tiang: as tiang 82 dari dinding, kepala Ø250 di 502. Sama dengan AR-0804 dan AR-0401"""
    def f(p): p.kotak(-80, 0, 80, 62, G["lihat"], isi="#fff"); p.kotak(-11, 82, 11, 502, G["bantu"], isi="#fff"); p.bulat(0, 82, 14, G["lihat"], isi="#fff"); p.bulat(0, 502, 125, G["lihat"], isi="#fff"); p.bulat(0, 502, 90, G["bantu"], pola="halus"); p.bulat(0, 502, 14, G["bantu"])
    return S._sanitair(v, x, y, hadap, "shower", "SW1", f, 627, di)


def denah():
    L = Lembar("AR-0202", "DENAH LANTAI 2", "1:50", "denah", KOP); v = Pandang(L, 52, 48, 50)
    # 1. yang kelihatan di bawah lewat void: taman, pucat
    S.taman(v, [S.kotak4(4875, 75, 6075, 4575)]); S.koral(v, 4875, 75, 5105, 4575)
    with v.jendela(4875, 75, 6075, 4575):
        for i, y in enumerate(range(330, 4300, 560)): S.pijakan(v, 5190 + 40 * (i % 2), y, 5590 + 40 * (i % 2), y + 330)
        S.pohon(v, 5690, 820, 430); S.pohon(v, 5640, 3700, 470, 1)
        for i, (x, y, r) in enumerate(((5900, 1520, 150), (5930, 1800, 130), (5880, 2850, 150), (5930, 3080, 120), (5900, 2560, 110), (5930, 4330, 140), (5300, 4400, 120), (5890, 230, 130))): S.semak(v, x, y, r, i + 3)
    # 2. lantai
    S.lantai_denah(v, [S.kotak4(75, 75, 3075, 3075)], "papan", mulai=(75, 75)); S.lantai_denah(v, [S.kotak4(75, 3225, 4725, 4725), S.kotak4(75, 4725, 6075, 5625), S.kotak4(75, 5625, 4250, 8625)], "ubin", mulai=(75, 3225), modul=(600, 600))
    S.lantai_denah(v, [S.kotak4(3225, 1125, 4725, 3075)], "ubin", mulai=(3225, 3075), modul=(300, 300)); S.lantai_denah(v, [S.kotak4(3675, 75, 4725, 1125)], "ubin", mulai=(3675, 1125), modul=(300, 300))
    # 3. perabot
    S.ranjang(v, 75, 700, "kanan"); S.meja_kerja(v, 75, 2120, "kanan"); S.lemari(v, 3075, 775, "kiri", 1400); S.sofa(v, 75, 6600, "kanan"); S.meja_bulat(v, 1650, 6600); S.lemari(v, 4090, 6900, "kiri", 1800, 400)
    # 4. tangga, dilihat dari lantai 2
    tangga_denah(v, 4275, 5625)
    # 5. dinding, kolom, bukaan
    S.dinding_denah(v, DINDING, KOLOM, BUKAAN)
    for b in BUKAAN: S.bukaan_denah(v, b)
    # 6. kamar mandi: floor drain di sudut, nempel ke sanitairnya
    sw1(v, 3675, 560, "kanan", di=(-165, 140)); S.sekat_kaca(v, 3675, 1113, 4275, 1137); S.kloset(v, 3225, 1560, "kanan", "CL1", dalam_=672); S.semprotan(v, 3225, 1905, "kanan", "JW1"); wt1(v, 3225, 2520, "kanan", di=(-150, 298))
    S.fd(v, 3753, 153, (3675, 75), "FD1", dx=4.2); S.miring(v, 4620, 400, 3880, 265, "1,7%"); S.fd(v, 3303, 1203, (3225, 1125), "FD1", dx=3.6, dy=0); S.miring(v, 4200, 1222, 3600, 1206, pangkal=True)
    S.undakan(v, 4280, 3075, 50, "atas"); S.undakan(v, 4590, 1125, 30, "atas", (4275, 1125, 4725, 1125), angka="kiri")
    # 7. shaft, void
    S.shaft(v, 3225, 75, 3525, 975, ((3300, 250, 110, "air_kotor"), (3440, 300, 75, "air_bekas"), (3430, 800, 50, "vent"), (3300, 760, 32, "air_bersih")))
    for k, kotak, ke in (("RD1", (75, 2905, 377, 3075), (560, 2700)), ("RD2", (75, 8395, 305, 8625), (560, 8230)), ("RD3", (5845, 4725, 6075, 5105), (5560, 4890))):
        S.shaft(v, *kotak, ((*HUJAN[k], 75, "air_hujan"),), nama="BOKS PIPA " + k, tunjuk_ke=(v.X(ke[0]), v.Y(ke[1])), boks=True)
        with L.lapis("NOTASI"), L.tag("pipa"): v.bulat(*HUJAN[k], 38, G["lihat"], c=W["air_hujan"], isi="#fff")      # isi putih boksnya nutupin pipa di lapis bawah
    S.void(v, 4875, 75, 6075, 4575, "TAMAN")
    with L.lapis("PIPA"), L.tag("pipa"): v.bulat(*HUJAN["PT1"], 38, G["lihat"], c=W["air_hujan"], isi="#fff")
    with L.lapis("TEKS"): L.teks("PT1", v.X(HUJAN["PT1"][0]) + 3.6, v.Y(HUJAN["PT1"][1]) + .8, H["kecil"], "cc", b=True, c=W["air_hujan"], latar=True)
    # 8. nama ruang dan level
    S.ruang(v, 1650, 1880, "K. ANAK", 3.3, 3.25, "F55"); S.ruang(v, 4290, 1920, "TOILET", 3.25, 3.18, "F31", kecil=True, dx=-4.4); S.ruang(v, 1750, 4950, "R. KELUARGA", 3.3, 3.25, "F72")
    with L.lapis("TEKS"): [L.teks(t, v.X(4200), v.Y(790) + i * 2.5, 1.6, "cc", latar=True) for i, t in enumerate(("FFL +3.220", "SFL +3.150"))]
    # yang ada di atas garis potong dan perlu diketahui dari sini: garis putus tipis plus namanya
    with L.lapis("NOTASI"), L.tag("di atas"): v.poli([(4125, 8625), (4125, 5475), (6075, 5475)], G["bantu"], tutup=False, pola="putus"); v.kotak(3270, 1125, 3630, 1443, G["bantu"], pola="putus")
    S.tunjuk(L, v.X(3630), v.Y(1343), v.X(3960), v.Y(1343), "WH1, DI ATAS", h=H["kecil"])
    S.tunjuk(L, v.X(4125), v.Y(5740), v.X(4010), v.Y(5740), ["TEPI SKYLIGHT", "DI ATAS"], sisi="kiri", h=H["kecil"])
    # 9. kode kusen
    S.kode_kusen(v, 2450, 3400, "P1"); S.kode_kusen(v, 4325, 3400, "P2"); S.kode_kusen(v, -240, 2100, "J1"); S.kode_kusen(v, 5050, 1600, "BV1", "AMBANG 1750", dx=4.4); S.kode_kusen(v, 5050, 3900, "J2"); S.kode_kusen(v, 1800, 8960, "J3")
    # 10. as, ukuran tiga lapis, potongan, utara
    x0, y0, x1, y1 = v.X(-75), v.Y(-75), v.X(6225), v.Y(8775); S.as_grid(v, AS_X, AS_Y, ujung=(x0, y0, x1, y1)); S.kode_kolom(v, KOLOM)
    v.ukur_h([-75, 75, 3075, 3225, 4725, 4875, 6075, 6225], y0 - 6.5, y0 - 1); v.ukur_h([0, 3150, 4800, 6150], y0 - 13); v.ukur_h([0, 6150], y0 - 19.5)
    v.ukur_v([-75, 75, 1300, 2900, 3075, 3225, 8625, 8775], x0 - 9, x0 - 1); v.ukur_v([0, 3150, 4650, 8700], x0 - 16.5); v.ukur_v([0, 8700], x0 - 23)
    v.ukur_h([-75, 900, 2700, 4275, 6075, 6225], y1 + 11, y1 + 1); v.ukur_v([-75, 1300, 1900, 3300, 4500, 5625, 7785, 8625, 8775], x1 + 19.5, x1 + 1); v.ukur_h([75, 2000, 2900, 3925, 4725], v.Y(3225) + 14, v.Y(3225) + 1)
    S.garis_potong(v, x0 - 1.5, v.Y(1560), x1 + 1.5, v.Y(1560), "1", "AR-0401", "atas"); S.tanda_detail(v, 3835, 3050, 4735, 3245, "3", "AR-1201", titik=(v.X(3545), v.Y(3500)))
    S.judul(L, 24, 268, "DENAH LANTAI 2", 50); S.utara(L, 186, 266)
    kolom_denah(L, 214, 16)
    return L


def tangga_denah(v, x, y, turun=True, n=8, a=270, l=840, celah=120, bordes=840):
    """tangga dua jalur dilihat dari lantai atas. Tiap anak tangga bernomor, hitungannya dari lantai bawah. Bordes minimal selebar jalurnya"""
    K = v.K; T = n * a; x2 = x + 2 * l + celah
    with K.lapis("LANTAI"), K.tag("tangga"):
        for i in range(n + 1): v.garis(x, y + i * a, x + l, y + i * a, G["lihat"]); v.garis(x + l + celah, y + i * a, x2, y + i * a, G["lihat"])
        for q in (x, x + l, x + l + celah, x2): v.garis(q, y, q, y + T + (bordes if q == x else 0), G["lihat"])
        for q in (y, y + T): v.garis(x + l, q, x + l + celah, q, G["lihat"])      # tepi lantai 2 dan tepi bordes di celah
    # sisi luar railing rata tepi beton, jadi asnya 20 dari tepi: dua sisi jalur bawah, sisi dalam jalur atas, lalu keliling lubang di lantai 2
    q = x + l + celah + 20; S.railing(v, [(x + 20, y + 110, x + 20, y + T + bordes - 20), (x + l - 20, y + 110, x + l - 20, y + T + 110), (x + l - 20, y + T + 110, q, y + T + 110)], 40, G["bantu"])
    S.railing(v, [(q, y - 20, q, y + T + 110), (x - 20, y - 20, q, y - 20), (x - 20, y - 20, x - 20, y + T + bordes - 20)], 40)
    if turun: S.naik(v, [(x + l + celah + l / 2, y - 240), (x + l + celah + l / 2, y + T + bordes / 2), (x + l / 2 + 10, y + T + bordes / 2), (x + l / 2 + 10, y + 60)], "TURUN")
    for i in range(n): S.nomor_anak(v, x + 265, y + (i + .5) * a, i + 1); S.nomor_anak(v, x2 - 110, y + (i + .5) * a, 2 * n + 1 - i)
    S.nomor_anak(v, x + l + celah / 2, y + T + bordes / 2, n + 1)


def kolom_denah(L, x, y):
    """kolom kanan lembar denah: tabel kusen, bahan lantai, tanda, catatan"""
    y = S.tabel(L, x, y, [("KODE", 13), ("JENIS", 43), ("BUKAAN DINDING", 26), ("AMBANG", 17), ("JUMLAH", 15), ("LEMBAR", 20)], [
        ("P1", "PINTU KAMAR", "900x2200", "-", "1", "AR-1101"), ("P2", "PINTU TOILET", "800x2150", "-", "1", "AR-1101"), ("J1", "JENDELA GESER 2 DAUN", "1600x1200", "800", "1", "AR-1102"),
        ("J2", "JENDELA GESER 2 DAUN", "1200x1900", "400", "1", "AR-1102"), ("J3", "JENDELA GESER 2 DAUN", "1800x1900", "400", "1", "AR-1102"), ("BV1", "BOVEN JUNGKIT", "600x600", "1750", "1", "AR-1102")], judul_="KUSEN DI LANTAI INI") + 7
    y = S.tabel(L, x, y, [("KODE", 13), ("BAHAN LANTAI", 74), ("MODUL", 27), ("MULAI", 20)], [("F55", "VINYL SPC MOTIF KAYU", "180x1220", "SUDUT A-1"), ("F72", "KERAMIK 600X600", "600x600", "SUDUT B-1"), ("F31", "KERAMIK 300X300 KASAR", "300x300", "SUDUT B-2")], judul_="BAHAN LANTAI") + 7
    ya = y; k = lambda f: (lambda K, a, b: f(Pandang(K, a, b, 50)))
    def dd(v): S.dinding_denah(v, [dict(kotak=(-190, -75, 190, 75))], [], [])
    def kl(v): S.dinding_denah(v, [dict(kotak=(-190, -75, 190, 75))], [dict(kotak=(-75, -75, 75, 75))], [])
    def sil(v):
        with v.K.lapis("NOTASI"): v.kotak(-180, -90, 180, 90, G["bantu"]); v.garis(-180, -90, 180, 90, G["lihat"], pola="putus"); v.garis(-180, 90, 180, -90, G["lihat"], pola="putus")
    def sh(v):
        with v.K.lapis("NOTASI"): v.kotak(-180, -90, 180, 90, G["bantu"]); v.garis(-180, -90, 180, 90, G["lihat"]); v.garis(-180, 90, 180, -90, G["lihat"])
    def ud(v): S.undakan(v, 0, 0, 50, "atas")
    def fl(v): S.fd(v, 0, 0, (0, 0), tulis=False)
    def mr(v): S.miring(v, -170, 0, 170, 0, None)
    n = len(L.info); y1 = S.legenda(L, x, ya, "TANDA", [(k(dd), "HEBEL 100, PLESTER 25 DUA SISI"), (k(kl), "KOLOM BETON, K1 = 150X300"), (k(sil), "VOID, KOSONG SAMPAI LANTAI BAWAH"), (k(sh), "SHAFT PIPA"), (k(ud), "BEDA TINGGI LANTAI, MM"), (k(fl), "FD1: FLOOR DRAIN, SELALU DI SUDUT"), (k(mr), "ARAH MIRING LANTAI")], jarak=8.6); del L.info[n:]
    S.catatan(L, x + 72, ya, "CATATAN", ["UKURAN DALAM MM, LEVEL DALAM M DARI LANTAI 1.", "FFL: LEVEL JADI. SFL: LEVEL ATAS BETON.", "KOLOM, JENDELA, PINTU, DAN BOVEN DIGAMBAR SEMUA, TERMASUK YANG DI ATAS GARIS POTONG 1200 MM.", "LANTAI TOILET TURUN 50, SHOWER TURUN 30 LAGI. BETONNYA IKUT TURUN: TOILET 70, SHOWER 100 DARI SFL +3.250.", "UKURAN DALAM TOILET LIHAT AR-0801, TANGGA DAN RAILINGNYA LIHAT AR-1001 DAN AR-1003.",
        "CL, WT, SW, JW, FD, WH: PRODUK SANITAIR, LIHAT AR-0804. WH1 DI DINDING SHAFT, SISI BAWAHNYA 1900 DARI LANTAI.", "J2 DAN J3 MULAI 400 DARI LANTAI: KACANYA TEMPERED, DIBERI PEMBATAS BUKAAN 100.", "UKURAN KUSEN LIHAT LEMBAR DI KOLOM PALING KANAN TABEL KUSEN."], 62)
    S.tabel(L, x, y1 + 1, [("PIPA TEGAK", 25), ("UKURAN", 15), ("AS PIPA DARI AS BANGUNAN", 50), ("TURUN LEWAT", 44)], [("RD1, AIR HUJAN", "Ø75", LETAK_HUJAN["RD1"], "BOKS PIPA DI K. ANAK"), ("RD2, AIR HUJAN", "Ø75", LETAK_HUJAN["RD2"], "BOKS PIPA DI R. KELUARGA"), ("RD3, AIR HUJAN", "Ø75", LETAK_HUJAN["RD3"], "BOKS PIPA DI DEPAN TANGGA"), ("PT1, AIR HUJAN", "Ø75", LETAK_HUJAN["PT1"], "MUKA DINDING AS A, SISI TAMAN"),
        ("AIR KOTOR", "Ø110", dari_as(3300, 250, "2"), "SHAFT"), ("AIR BEKAS", "Ø75", dari_as(3440, 300, "2"), "SHAFT"), ("VENT", "Ø50", dari_as(3430, 800, "2"), "SHAFT, UJUNGNYA DI ATAS ATAP"), ("AIR BERSIH", "Ø32", dari_as(3300, 760, "2"), "SHAFT")], judul_="PIPA TEGAK DI LANTAI INI")


# ---- atap: satu garis patah dipakai denah atap, potongan, dan detail, supaya angkanya nggak beda
T7, T52 = math.tan(math.radians(7)), math.tan(math.radians(52.5))
BAWAH_ATAP = [(400, 6000 - 125 * T7), (1900, 6000 + 1375 * T7)]; BAWAH_ATAP += [(3150, BAWAH_ATAP[1][1] + 1250 * T52)]; BAWAH_ATAP += [(5130, BAWAH_ATAP[2][1] - 1980 * T7)]
LAPIS_ATAP = [(75, "RANGKA C75", "#ffffff"), (30, "RENG", "#f6f6f6"), (12, "MULTIPLEKS", "#d9c7a3"), (8, "PENUTUP", "#555555")]      # penutup: membran dua lapis di bidang 7°, genteng bitumen di bidang 52,5°
ATAS_ATAP = S.geser(BAWAH_ATAP, sum(q[0] for q in LAPIS_ATAP))
# plafon: x0, x1, sisi bawah papan, as hollow (tiap 600), lalu gantungan (tiap 1200) dengan level tempat nempelnya. Hollow digeser kalau kena pipa
PLAFON = {"R. KELUARGA": (75, 3075, 2700, (225, 525, 1125, 1725, 2325, 2925), ((525, 3130), (1725, 3130), (2925, 3130))), "DAPUR": (3225, 4575, 2700, (3375, 3975, 4425), ((3975, 3060),)),
          "K. ANAK": (750, 3075, 5900, (770, 1125, 1725, 2325, 2925), ((770, S.z_di(BAWAH_ATAP, 770)), (1725, 6057), (2925, 6057))), "TOILET": (3225, 4725, 5650, (3375, 3975, 4575), ((3375, 6250), (4575, 6250)))}
DASAR_TALANG = lambda y: 5640 + abs(y - HUJAN["RD1"][1]) / 100      # muka adukan talang beton: miring 1% ke RD1 dari dua ujung
TALANG = [(-75, 5300), (75, 5300), (75, 5500), (600, 5500), (600, 5985), (450, 5985), (450, 5620), (75, 5620), (75, 6135), (-75, 6150)]


def rangka_plafon(v, x0, x1, z, hollow, gantungan, t=9, h=40):
    """plafon satu lapis: papan, hollow 40X40X0,4 tiap 600 di letak yang disebut, gantungan tiap 1200 sampai nempel ke (x, z atasnya). Satu daftar buat AR-0401 dan AR-1201"""
    K = v.K; kecil = v.skala >= 20; zr = z + t + h
    with K.lapis("HATCH" if kecil else "SANITAIR"), K.tag("isi plafon"):
        v.kotak(x0, z + t, x1, zr, **(dict(isi="#e6e6e6") if kecil else dict(w=G["sedang"], isi="#fff")))
        for x in hollow:
            if kecil: v.kotak(x - h / 2, z + t, x + h / 2, zr, isi="#bdbdbd")
            else: S.hollow(v, x, z + t + h / 2, h)
        for x, za in gantungan:
            if kecil: v.kotak(x - 7, zr, x + 7, za, isi="#bdbdbd")
            else: v.garis(x, zr, x, za, G["lihat"]); v.kotak(x - 14, za - 6, x + 14, za, None, isi="#000")
    with K.lapis("GARIS POTONG"), K.tag("papan plafon"): v.kotak(x0, z, x1, z + t, G["lihat"] if kecil else G["kusen"], isi="#fff")
    K.catat("plafon", z=z, rangka=True)


def talang_belakang(v, x, z, dinding):
    """talang galvalum 150 x 150 di ujung bidang 3. Hollow datarnya dari ring balok sampai lisplang, sisi atasnya pas di bawah dasar talang, lisplangnya disekrup ke ujung hollow itu"""
    a = z + 40; d = a - 150; l = a - 40; w = G["lihat"]; p = dict(isi="#fff")
    with v.K.lapis("GARIS POTONG"), v.K.tag("talang"):
        v.kotak(dinding, d - 45, x + 148, d - 5, w, **p); v.kotak(x - 60, d - 5, x - 20, z, w, **p); v.kotak(dinding, d - 51, x + 148, d - 45, None, isi="#333"); v.kotak(x + 148, d - 80, x + 160, l, w, **p)
    with v.jendela(x - 20, d - 13, x + 175, a + 13): S.talang_galvalum(v, x, z, dinding)      # dari pustaka cuma talangnya, hollow pustaka berhenti sebelum talang
    return d


def sw1_samping(v, x, z):
    """SW1 dari samping, x = muka dinding jadi, z = lantai jadinya. As tiang 82 dari dinding, as kepala 502, Ø250. Dipakai AR-0401 dan AR-0804"""
    lh, bt = G["lihat"], G["bantu"]; put = dict(isi="#fff"); K = lambda a, b, c, d, w: v.kotak(x + a, z + b, x + c, z + d, w, **put); q = lambda P: [(x + a, z + b) for a, b in P]
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:shower samping"):
        K(74, 1000, 90, 2095, lh); v.poli(q([(74, 2090), (80, 2130), (110, 2150), (460, 2150), (490, 2135), (502, 2100), (502, 2030), (490, 2030), (490, 2095), (478, 2125), (455, 2134), (112, 2134), (95, 2120), (90, 2090)]), lh, isi="#fff"); K(377, 2017, 627, 2030, lh); K(0, 1873, 78, 1889, bt); K(0, 1861, 14, 1901, bt)
        K(0, 966, 16, 1034, lh); K(16, 978, 96, 1022, lh); K(96, 985, 207, 1003, lh); v.poli(q([(60, 1400), (100, 1410), (128, 1620), (150, 1700), (118, 1706), (96, 1610)]), bt, isi="#fff")
        v.kurva(q([(82, 1400), (40, 1100), (110, 800), (150, 900), (90, 980)]), bt, tutup=False)


def sw1_depan(v, x, z):
    """SW1 dari depan, x = as tiang, z = lantai jadinya: kepala Ø250, kran campur lebar 260"""
    lh, bt = G["lihat"], G["bantu"]; put = dict(isi="#fff"); K = lambda a, b, c, d, w: v.kotak(x + a, z + b, x + c, z + d, w, **put)
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:shower depan"):
        K(-9, 1000, 9, 2017, bt); K(-125, 2017, 125, 2030, lh); v.kbulat(x - 130, z + 985, x + 130, z + 1035, 20, lh, **put); K(56, 1400, 78, 1610, bt); v.bulat(x + 67, z + 1650, 52, bt, **put)


def wh1_depan(v, x, z):
    """WH1 dari depan, x = tepi kiri, z = sisi bawahnya: 360 x 360"""
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:pemanas"): v.kbulat(x, z, x + 360, z + 360, 40, G["lihat"], isi="#fff"); v.kbulat(x + 18, z + 18, x + 342, z + 342, 30, G["bantu"]); v.bulat(x + 180, z + 70, 22, G["bantu"], isi="#fff")


def potongan():
    L = Lembar("AR-0401", "POTONGAN 1", "1:50", "potongan", KOP); v = Pandang(L, 64, 203, 50, naik=True); X, Y = v.X, v.Y; TB = -1300
    # 1. tanah, lapisan bawah, pondasi di balik irisan
    S.tanah(v, gabung([[(-600, -150), (-75, -150), (-75, -100), (6225, -100), (6225, -150), (6560, -150), (6560, TB), (-600, TB)]], [S.kotak4(4875, -330, 5115, -50)]))
    for x0, x1 in ((75, 3075), (3225, 4725)): S.lapis_bawah(v, x0, x1, -150, [(50, "lantai kerja"), (100, "pasir")])
    with L.lapis("HATCH"), L.tag("pondasi"):
        for g, _ in AS_X:
            v.kotak(g - 125, -400, g + 125, -350, G["bantu"], isi=W["lantai_kerja"]); v.kotak(g - 350, -750, g + 350, -400, G["bantu"], c="#333", pola="halus")
            for q in (-170, 170):
                for s in (-80, 80): v.garis(g + q + s, -750, g + q + s, TB, G["bantu"], c="#333", pola="halus")
    for a, b in ((-600, -75), (5115, 6075), (6225, 6560)): S.muka_tanah(v, a, b, -150)
    # 2. yang kelihatan di belakang irisan: pucat
    with v.jendela(4875, -150, 6075, 7000):
        S.pohon_samping(v, 5690, -150, 4100, 1000); [S.semak_samping(v, x, -150, r, t, i) for i, (x, r, t) in enumerate(((5220, 130, 330), (5430, 110, 260), (5930, 140, 400), (5800, 100, 250)))]
    P = dict(c=W["pucat"], isi=W["isi_pucat"]); h = G["bantu"]
    with L.lapis("PERABOT"), L.tag("perabot"):
        v.kotak(75, 3300, 2075, 3480, h, **P); v.kbulat(75, 3480, 2075, 3720, 40, h, **P); v.kbulat(120, 3720, 520, 3830, 50, h, **P); v.kurva([(800, 3720), (840, 3600), (810, 3480)], h, tutup=False, c=W["pucat"]); v.kotak(2475, 3300, 3075, 5700, h, **P); v.garis(2475, 3380, 3075, 3380, h, c=W["pucat"])
        for k in ((500, 210, 2500, 910, 60), (500, 210, 700, 710, 40), (2300, 210, 2500, 710, 40), (700, 270, 1500, 590, 40), (1500, 270, 2300, 590, 40)): v.kbulat(*k, h, **P)
        v.kotak(3225, 100, 3785, 830, h, **P); v.kotak(3225, 830, 3825, 860, h, **P); v.garis(3505, 100, 3505, 830, h, c=W["pucat"]); v.kotak(3225, 1450, 3575, 2150, h, **P)
    S.panggung(v, 75, 2700, 0, 150)
    # 3. toilet: ubin, kaca shower, kloset
    S.ubin_dinding(v, 3225, 3250, 4725, 5650, modul=(300, 600))
    with L.lapis("LANTAI"): v.garis(3675, 3250, 3675, 5650, G["lihat"])
    S.kaca_depan(v, 3675, 3250, 4275, 5250); sw1_samping(v, 3675, 3220); wh1_depan(v, 3270, 5150); S.kloset_samping(v, 3228, 3250)
    with L.lapis("TEKS"): L.teks("WH1", X(3450), Y(5350), H["kecil"], "cc", b=True); L.teks("SW1", X(4430), Y(5400), H["kecil"], "cc", b=True, latar=True)
    # 4. dinding hebel, naik sampai nempel balok
    for k, b in (((-75, -50, 75, 2900), ()), ((3075, -50, 3225, 2900), ()), ((4725, 2650, 4875, 2900), ()), ((-75, 3250, 75, 4100), ("atas",)), ((3075, 3450, 3225, 6050), ()), ((3075, 6250, 3225, 7490), ()), ((4725, 3450, 4875, 5000), ("atas",)), ((4725, 5750, 4875, 6050), ()), ((4725, 6250, 4875, 7375), ()), ((6075, -50, 6225, 3000), ()), ((6075, 3250, 6225, 5850), ())): S.dinding_potong(v, *k, bebas=b)
    # 5. beton yang dicor bareng = satu bentuk
    q = S.kotak4; S.beton(v, [q(-75, -150, 4875, -50), q(-75, -350, 75, -50), q(3075, -350, 3225, -50), q(4725, -350, 4875, -50)]); S.beton(v, [q(6075, -350, 6225, -50)])
    S.beton(v, [q(-75, 3130, 3225, 3250), q(-75, 2900, 75, 3250), q(3075, 2900, 3225, 3450), q(3225, 3060, 4875, 3180), q(4725, 2900, 4875, 3450)]); S.beton(v, [TALANG])
    for k in ((4725, 2500, 4875, 2650), (3075, 6050, 3225, 6250), (3075, 7490, 3225, 7690), (4725, 5600, 4875, 5750), (4725, 6050, 4875, 6250), (4725, 7375, 4875, 7575), (6075, 3000, 6225, 3250), (6075, 5850, 6225, 6050)): S.beton(v, [q(*k)])
    # 6. lapisan lantai, kedap air
    S.lantai_potong(v, 75, 3075, -50, 0); S.lantai_potong(v, 3225, 4725, -50, 0); S.lantai_potong(v, 75, 3075, 3250, 3300); S.lantai_potong(v, 3225, 4725, 3180, 3250)
    S.kedap_air(v, [(3233, 3550), (3233, 3188), (4717, 3188), (4717, 3550)]); S.kedap_air(v, [(83, 6120), (83, 5628), (442, 5628), (442, 5960)])
    # 7. plafon: papannya satu garis, isi dalamnya abu pucat tanpa garis
    zb = lambda x: S.z_di(BAWAH_ATAP, x)
    with L.lapis("HATCH"), L.tag("isi plafon"): v.kotak(3225, 6250, 4725, 6290, G["bantu"], c="#777", isi="#dcdcdc")      # hollow melintang di atas ring balok, tempat gantungan plafon toilet
    for k in (PLAFON["R. KELUARGA"], PLAFON["DAPUR"], PLAFON["K. ANAK"], PLAFON["TOILET"]): rangka_plafon(v, *k)
    with L.lapis("GARIS POTONG"), L.tag("papan plafon"):
        for k in ((4566, 2700, 4575, 2890), (741, 5400, 750, 5990), (225, 5400, 750, 5409), (225, 5400, 234, 5500)): v.kotak(*k, G["lihat"], isi="#fff")
        for k in ((4575, 2835, 4599, 2851), (201, 5440, 225, 5456)): v.kotak(*k, None, isi=W["led"])
    # 8. struktur atap utuh: kuda-kuda, reng, lalu penutupnya
    with L.lapis("GARIS POTONG"), L.tag("struktur atap"):
        S.batang(v, (1050, 6095), (3075, 6095)); [S.batang(v, a, b, 60) for a, b in (((2040, 6132), (2040, zb(2040))), ((2070, 6132), (2470, zb(2470) - 20)), ((2500, 6132), (2500, zb(2500))), ((2530, 6132), (2900, zb(2900) - 20)), ((2930, 6132), (2930, zb(2930))))]
        for x, z in ((3150, 7690), (4800, 7575)): v.kotak(x - 40, z, x + 40, zb(x), G["lihat"], isi="#8a8a8a")
        v.kotak(520, 5985, 604, 5993, None, isi="#333"); v.kotak(512, 5985, 522, 6062, None, isi="#333")
    G_ = S.atap_lapis(v, BAWAH_ATAP, LAPIS_ATAP); S.reng(v, G_[1]); atas = G_[-1]; nok = atas[2][1]
    # 9. talang galvalum di rangka hollow
    ez = zb(5130); talang_belakang(v, 5130, ez, 4875)
    # 10. kusen
    S.kusen_potong(v, 0, 4100, 5300); S.kusen_potong(v, 4800, 5000, 5600, daun=45); S.kusen_potong(v, 4800, -10, 2500, f=120, daun=70)
    with L.lapis("GARIS POTONG"), L.tag("kusen"): v.poli([(-75, 4062), (-118, 4056), (-118, 4078), (-50, 4104), (-50, 4085)], G["lihat"], isi="#fff")
    # 11. pipa
    S.pipa_tegak(v, 3695, 2985, 3250, 110, "air_kotor"); S.pipa_bulat(v, 3695, 2935, 114, "air_kotor"); 
    with L.lapis("PIPA"), L.tag("pipa:air_hujan"): [v.garis(HUJAN["RD1"][0] + s, 5635, HUJAN["RD1"][0] + s, -250, G["lihat"], c=W["air_hujan"], pola="putus") for s in (-38, 38)]      # RD1 ada di depan irisan, jadi putus-putus
    with L.lapis("LANSKAP"), L.tag("koral"): v.kotak(4875, -330, 5115, -150, h, c=W["pucat"], isi="#fbfaf6"); S.koral(v, 4875, -330, 5115, -150, 24)
    S.pipa_bulat(v, 4995, -285, 80, "air_hujan")
    # 12. arah air
    d = 190; n7, n5 = math.radians(7), math.radians(52.5); di = lambda x, g, a: (x - g * math.sin(a), S.z_di(atas, x) + g * math.cos(a)); S.arah_air(v, *di(1750, 150, n7), *di(820, 150, n7), "7°", samping=True); S.arah_air(v, *di(2950, 150, n5), *di(2150, 150, n5), "52,5°", samping=True); S.arah_air(v, *di(3700, 150, -n7), *di(4750, 150, -n7), "7°", samping=True)
    # 13. nama ruang
    for x, z, n, f, c, k in ((1250, 4700, "K. ANAK", 3.3, "2600", "F55 W11 C11"), (1180, 2250, "R. KELUARGA", 0.0, "2700", "F72 W11 C11"), (4170, 1250, "DAPUR", 0.0, "2700", "F72 W11 C11"), (5450, 1150, "TAMAN", -.15, None, None)): S.ruang_potong(v, x, z, n, f, c, k)
    with L.lapis("TEKS"), L.tag("ruang"): [L.teks(t, X(3450), Y(4960) + i * 2.6, H["ukuran"] if i == 0 else H["kecil"], "cc", b=i == 0, latar=True) for i, t in enumerate(("TOILET", "FFL", "+3.250", "CH 2400", "F31 W31", "C21"))]      # di kiri kaca, supaya tidak nutupin shower
    S.kode_kusen(v, 640, 4980, "J1")
    # 14. level, ukuran, as
    lx = 19; S.level_potong(v, nok, lx, "NOK", nok / 1000, ke=X(3000)); S.level_potong(v, 6150, lx, "BIBIR TALANG", 6.15, ke=X(-110)); S.level_potong(v, 3300, lx, "LANTAI 2", 3.3, 3.25, ke=X(-110)); S.level_potong(v, 0, lx, "LANTAI 1", 0.0, -0.05, geser_=-3.5, ke=X(-110)); S.level_potong(v, -150, lx, "HALAMAN", -0.15, geser_=5.5, ke=X(-600))
    S.as_grid(v, AS_X, [], atas=False, kiri=False, bawah=True, ujung=(X(-600), Y(nok), X(6560), Y(TB)), jarak=(20, 0)); v.ukur_h([0, 3150, 4800, 6150], Y(TB) + 6.5); v.ukur_h([0, 6150], Y(TB) + 13); v.ukur_v([-150, 0, 3300, 6150, nok], X(-330))
    # 15. lingkaran detail
    S.tanda_detail(v, -110, 5270, 1000, 6330, "1", "AR-1201", ke=(-20, -24)); S.tanda_detail(v, 2900, 2820, 3900, 3420, "2", "AR-1201", ke=(-14, 12))
    # 16. keterangan bahan
    S.kolom_tunjuk(L, 210, [(X(a), Y(b), t) for a, b, t in (
        (3300, S.z_di(atas, 3300) - 4, ["NOK: MEMBRAN MENERUS, TURUN 300", "KE BIDANG 52,5°"]), (3750, S.z_di(atas, 3750) - 4, ["MEMBRAN BITUMEN BAKAR 2 LAPIS, DI BIDANG 7°"]), (4020, zb(4020) + 111, ["MULTIPLEKS 12 MM"]), (4250, zb(4250) + 90, ["RENG U30 TIAP 600"]), (4500, zb(4500) + 38, ["KUDA-KUDA BAJA RINGAN C75,", "TIAP 1200"]),
        (5200, ez - 110, ["TALANG GALVALUM, LISPLANG DISEKRUP", "KE UJUNG HOLLOW 40X40X2"]), (4850, 7420, ["RING BALOK 150X200, SISI ATASNYA", "+7.690 DI AS 2 DAN +7.575 DI AS 3"]), (4800, 6900, ["HEBEL 100, PLESTER 25 DUA SISI"]), (4690, 6270, ["HOLLOW 40X40X2 MELINTANG TIAP 1200,", "DUDUK DI RING BALOK, TEMPAT GANTUNGAN"]), (4850, 6130, ["RING BALOK 150X200, SISI ATASNYA +6.250"]), (4660, 5655, ["GRC 6 MM, HOLLOW 40X40X0,4 TIAP 600,", "GANTUNGAN TIAP 1200"]), (4800, 5320, ["BV1: KUSEN ALUMINIUM, KACA 5 MM"]),
        (4850, 3390, ["TANGGULAN BETON 200"]), (4640, 3215, ["KERAMIK, ADUKAN MIRING 1%,", "KEDAP AIR NAIK 300"]), (4850, 3010, ["PLAT 120, BALOK B1 150X350, DICOR MENYATU"]), (4571, 2790, ["JANGGUTAN GORDEN, LED"]), (4800, 1650, ["JP1: PINTU GESER ALUMINIUM,", "KACA TEMPERED 8 MM"]), (4850, -120, ["PLAT 100, SLOOF 150X300"]), (5090, -240, ["KORAL, PIPA RESAPAN Ø75"]), (6420, -600, ["PILE CAP DAN TIANG", "DI BALIK IRISAN"]))], tepi=X(6225) + 6)
    S.tunjuk(L, X(1965), Y(S.z_di(atas, 1965) - 3), X(1690), Y(6960), ["GENTENG BITUMEN", "DI BIDANG 52,5°"], sisi="kiri"); S.tunjuk(L, X(3175), Y(7745), X(3460), Y(7200), ["DUDUKAN KUDA-KUDA:", "C75 GANDA, TINGGI 108"], h=H["ukuran"])
    S.tunjuk(L, X(300), Y(1500), X(560), Y(1560), ["PIPA RD1 Ø75, DI DEPAN IRISAN,", LETAK_HUJAN["RD1"]], h=H["kecil"])
    S.tunjuk(L, X(2620), Y(140), X(2560), Y(1100), "PANGGUNG KAYU 150", sisi="kiri", belok=X(2620), h=H["ukuran"])
    S.judul(L, 24, 272, "POTONGAN 1", 50)
    y = kolom_potongan(L, 279, 16); S.key_plan(L, 279, max(222, y + 3), DINDING, KOLOM, potong=[(-75, 1560, 6225, 1560, "1", "atas")])
    return L


def atap():
    L = Lembar("AR-0205", "DENAH ATAP", "1:50", "atap", KOP); v = Pandang(L, 52, 48, 50); X, Y = v.X, v.Y
    # 1. halaman kelihatan dari atas lewat void
    S.taman(v, [S.kotak4(4875, 75, 6075, 4575)]); S.koral(v, 4875, 75, 5290, 4575)
    with v.jendela(4875, 75, 6075, 4575): S.pohon(v, 5690, 820, 430); S.pohon(v, 5640, 3700, 470, 1)
    # 2. bidang atap miring, tiga bidang
    S.bidang_atap(v, 400, -75, 1900, 4725, jenis="membran", jarak=900); S.bidang_atap(v, 1900, -75, 3150, 4725, jarak=143 * math.cos(math.radians(52.5))); S.bidang_atap(v, 3150, -75, 5130, 4725, jenis="membran", jarak=900, turun="kanan")
    S.lantai_denah(v, [S.kotak4(400, 25, 1900, 4625), S.kotak4(3150, 25, 5130, 4625)], "kedap air")      # butiran lapis atas membran
    # 3. struktur di bawahnya: kuda-kuda tiap 120 cm, ring balok
    S.struktur_bawah(v, [(420, y, 5110, y, 75) for y in (150, 1350, 2550, 3750, 4650)] + [(3150, -75, 3150, 4725, 150), (4800, -75, 4800, 4725, 150), (3150, 4875, 3150, 8625, 150), (75, 6600, 4125, 6600, 150)])
    with L.lapis("SANITAIR"), L.tag("bidang atap"):
        v.kotak(400, -75, 5130, 4725, G["kusen"]); v.garis(3150, -75, 3150, 4725, G["potong"]); v.garis(1900, -75, 1900, 4725, G["lihat"])
        for y in (-75, 4625): v.kotak(400, y, 5130, y + 100, G["bantu"], isi="#fff")
        v.kotak(400, -75, 5130, 4725, G["kusen"])
    # 4. talang beton depan, talang galvalum belakang
    S.talang(v, -75, -75, 400, 4725, (75, 75, 500, 4575))
    S.talang(v, 5130, -75, 5290, 4575)
    # 5. dak beton belakang, parapet, kaca atap di atas tangga
    with L.lapis("LANTAI"): v.kotak(-75, 4725, 6225, 8775, isi="#fff")
    S.lantai_denah(v, gabung([S.kotak4(75, 4875, 6075, 8625)], [S.kotak4(4125, 5475, 6075, 8625)]), "kedap air")
    S.parapet(v, S.kotak4(-75, 4725, 6225, 8775), S.kotak4(75, 4875, 6075, 8625))
    S.skylight(v, 4125, 5475, 6075, 8625, [(4125, y, 6075, y, 50) for y in (6250, 7050, 7850)])
    with L.lapis("SANITAIR"), L.tag("parapet"): v.kotak(6075, -75, 6225, 4725, G["lihat"], isi="#fff"); v.kotak(5290, -75, 6075, 75, G["lihat"], isi="#fff"); v.kotak(4875, 4575, 6075, 4725, G["lihat"], isi="#fff")
    # 6. buangan air
    for k, dx, dy in (("RD1", -.6, -3.4), ("RD2", 4.6, 0), ("RD3", -4.6, 0), ("PT1", 4.6, .6)): S.rd(v, *HUJAN[k], k, dx=dx, dy=dy)
    for k, kotak, tx, ty in (("LP1", (-130, 3905, 75, 3955), X(-130) - 3, Y(3930)), ("LP2", (-130, 8262, 75, 8338), X(-130) - 3, Y(8300)), ("LP3", (5662, 4520, 5738, 4875), X(5700), Y(4520) - 3.4)):
        with L.lapis("SANITAIR"), L.tag("peluap"): v.kotak(*kotak, G["lihat"], c=W["air_hujan"], isi="#fff")
        with L.lapis("TEKS"): [L.teks(t, tx, ty + (i - .5) * 2.3, H["kecil"], "cc", b=True, c=W["air_hujan"], latar=True) for i, t in enumerate((k, "Ø%d" % PELUAP[k][2]))]
        L.catat("rd", kode=k, x=tx, y=ty)
    # 7. arah air di tiap bidang
    for y in (900, 3720): S.arah_air(v, 1750, y, 560, y, "7°", samping=True); S.arah_air(v, 3020, y, 2060, y, "52,5°", samping=True); S.arah_air(v, 3300, y, 4600, y, "7°", samping=True)
    S.arah_air(v, 262, 560, 262, 2640, "1%"); S.arah_air(v, 262, 4420, 262, 3560); S.arah_air(v, 5210, 4300, 5210, 3100, "1%", samping=True); S.arah_air(v, 5210, 1700, 5210, 350)
    S.arah_air(v, 5850, 7150, 4350, 7150, "5°", samping=True); S.arah_air(v, 5850, 8200, 4350, 8200, "5°", samping=True); S.arah_air(v, 3300, 6300, 900, 8060, "1%"); S.arah_air(v, 4250, 5070, 5620, 5000, "2%")
    with L.lapis("SANITAIR"), L.tag("dak"): v.garis(4125, 5475, 3400, 4875, G["lihat"])      # garis tertinggi adukan dak: airnya kebagi ke RD2 dan RD3
    # 8. silang void, level, nama bidang
    S.void(v, 5290, 75, 6075, 4575, "TAMAN")
    S.level_denah(v, 3150, 2100, "NOK", ATAS_ATAP[2][1] / 1000); S.level_denah(v, 1900, 2100, "PATAHAN", ATAS_ATAP[1][1] / 1000); S.level_denah(v, 400, 2100, "UJUNG BAWAH", ATAS_ATAP[0][1] / 1000); S.level_denah(v, 262, 3290, "DASAR TALANG, DI RD1", DASAR_TALANG(2985) / 1000, dx=1.2); S.level_denah(v, 262, 240, "DASAR TALANG, UJUNG", DASAR_TALANG(75) / 1000, dx=1.2)
    S.level_denah(v, 0, 5700, "PARAPET", 6.9); S.level_denah(v, 900, 5800, "SFL DAK", 6.25); S.level_denah(v, 3900, 5289, "DAK, TITIK TERTINGGI", 6.35, dy=1.6, sisi="kiri"); S.level_denah(v, 620, 8440, "MUKA RD2", 6.3); S.level_denah(v, 5000, 5290, "MUKA RD3", 6.3); S.level_denah(v, 5100, 6650, "SKYLIGHT", 6.65, dx=0); S.level_denah(v, 5130, 2350, "BIBIR ATAP", ATAS_ATAP[3][1] / 1000, sisi="kiri"); S.level_denah(v, 5210, 2900, ("DASAR", "TALANG"), (BAWAH_ATAP[3][1] - 110) / 1000)
    for x, n in ((1150, "BIDANG 1"), (2520, "BIDANG 2"), (4080, "BIDANG 3")):
        with L.lapis("TEKS"): L.teks(n, X(x), Y(4250), H["label"], "cc", b=True, latar=True)
    S.tunjuk(L, X(3330), Y(-30), X(3560), Y(-75) - 3, "FLASHING GALVALUM", h=H["kecil"])
    # 9. as, ukuran, tanda
    x0, y0, x1, y1 = X(-75), Y(-75), X(6225), Y(8775); S.as_grid(v, AS_X, AS_Y, ujung=(x0, y0, x1, y1))
    v.ukur_h([-75, 400, 1900, 3150, 5130, 5290, 6225], y0 - 6.5, y0 - 1); v.ukur_h([0, 3150, 4800, 6150], y0 - 13); v.ukur_h([0, 6150], y0 - 19.5); v.ukur_v([-75, 4725, 8775], x0 - 9, x0 - 1); v.ukur_v([0, 3150, 4650, 8700], x0 - 16.5); v.ukur_v([0, 8700], x0 - 23)
    v.ukur_h([-75, 4125, 6075, 6225], y1 + 8, y1 + 1); v.ukur_v([4725, 5475, 8625, 8775], x1 + 9, x1 + 1)
    S.garis_potong(v, x0 - 1.5, v.Y(1560), x1 + 1.5, v.Y(1560), "1", "AR-0401", "atas")
    S.judul(L, 24, 268, "DENAH ATAP", 50); S.utara(L, 186, 266)
    kolom_atap(L, 214, 16)
    return L


def kolom_atap(L, x, y):
    luas = lambda a, b, d: ("%.1f" % ((b - a) / 1000 / math.cos(math.radians(d)) * 4.8)).replace(".", ",")
    y = S.tabel(L, x, y, [("BIDANG", 20), ("PENUTUP", 40), ("MIRING", 16), ("LUAS M2", 18), ("AIR JATUH KE", 40)], [("1", "MEMBRAN BITUMEN BAKAR 2 LAPIS", "7°", luas(400, 1900, 7), "TALANG BETON DEPAN"), ("2", "GENTENG BITUMEN", "52,5°", luas(1900, 3150, 52.5), "BIDANG 1"), ("3", "MEMBRAN BITUMEN BAKAR 2 LAPIS", "7°", luas(3150, 5130, 7), "TALANG GALVALUM BELAKANG"), ("DAK", "BETON, KEDAP AIR, ADUKAN", "1-2%", ("%.1f" % (6.0 * 3.75 - 1.95 * 3.15)).replace(".", ","), "RD2 DAN RD3"), ("SKYLIGHT", "TEMPERED LAMINASI 5+5", "5°", ("%.1f" % (1.95 * 3.15)).replace(".", ","), "DAK")], judul_="BIDANG ATAP") + 7
    y = S.tabel(L, x, y, [("KODE", 11), ("BUANGAN AIR HUJAN", 38), ("PIPA", 9), ("LETAK DARI AS", 43), ("TURUN LEWAT", 33)], [("RD1", "ROOF DRAIN TALANG BETON", "Ø75", LETAK_HUJAN["RD1"], "BOKS PIPA DI K. ANAK"), ("RD2", "ROOF DRAIN DAK", "Ø75", LETAK_HUJAN["RD2"], "BOKS DI R. KELUARGA"), ("RD3", "ROOF DRAIN DAK", "Ø75", LETAK_HUJAN["RD3"], "BOKS DI DEPAN TANGGA"), ("PT1", "PIPA TALANG GALVALUM", "Ø75", LETAK_HUJAN["PT1"], "MUKA DINDING AS A"),
        ("LP1", "PELUAP TALANG BETON", "Ø50", LETAK_PELUAP["LP1"] + ", DI AS 1", "KE DEPAN RUMAH"), ("LP2", "PELUAP DAK", "Ø75", LETAK_PELUAP["LP2"] + ", DI AS 1", "KE DEPAN RUMAH"), ("LP3", "PELUAP DAK", "Ø75", LETAK_PELUAP["LP3"] + ", DI AS C", "KE TAMAN")], judul_="BUANGAN AIR HUJAN") + 7
    y = S.tabel(L, x, y, [("STRUKTUR ATAP", 58), ("UKURAN", 38), ("JARAK", 38)], [("KUDA-KUDA BAJA RINGAN", "C75.75", "TIAP 1200"), ("RENG BAJA RINGAN", "U30", "TIAP 600"), ("RANGKA SKYLIGHT, HOLLOW BAJA", "50X100X2,3", "TIAP 800"), ("RING BALOK", "150X200", "DI ATAS DINDING")], judul_="STRUKTUR DI BAWAH PENUTUP") + 7
    k = lambda f: (lambda K, a, b: f(Pandang(K, a, b, 50))); n = len(L.info)
    def nok(v):
        with v.K.lapis("NOTASI"): v.garis(-190, 0, 190, 0, G["potong"])
    def pth(v):
        with v.K.lapis("NOTASI"): v.garis(-190, 0, 190, 0, G["lihat"])
    def st(v):
        with v.K.lapis("NOTASI"): [v.garis(-190, s, 190, s, G["bantu"], c="#8a8a8a", pola="halus") for s in (-37, 37)]
    def kc(v):
        with v.K.lapis("NOTASI"): v.kotak(-190, -75, 190, 75, G["bantu"], isi=W["kaca"]); S.arsir_bahan(v, [S.kotak4(-190, -75, 190, 75)], "kaca")
    def mb(v):                                                            # pola yang sama persis dengan bidang 1 dan 3 di denahnya
        S.bidang_atap(v, -190, -110, 190, 110, jenis="membran", jarak=190); S.lantai_denah(v, [S.kotak4(-190, -110, 190, 110)], "kedap air")
        with v.K.lapis("NOTASI"): v.kotak(-190, -110, 190, 110, G["bantu"])
    def gb(v):
        with v.jendela(-190, -110, 190, 110): S.bidang_atap(v, -190, -400, 190, 300, jarak=143 * math.cos(math.radians(52.5)))
        with v.K.lapis("NOTASI"): v.kotak(-190, -110, 190, 110, G["bantu"])
    S.legenda(L, x, y, "TANDA", [(k(lambda v: S.arah_air(v, -190, 0, 190, 0)), "ARAH AIR, WAJIB DI TIAP BIDANG ATAP, TALANG, DAN SKYLIGHT"), (k(nok), "NOK"), (k(pth), "PATAHAN BIDANG ATAP"), (k(mb), "MEMBRAN BITUMEN BERBUTIR DI BIDANG 1 DAN 3, GARISNYA SAMBUNGAN ROL TIAP 900. TITIK TANPA GARIS DI DAK = ADUKAN"), (k(gb), "GENTENG BITUMEN DI BIDANG 2"), (k(st), "KUDA-KUDA DAN BALOK DI BAWAH PENUTUP"), (k(kc), "SKYLIGHT"), (k(lambda v: S.rd(v, 0, 0, "")), "RD: ROOF DRAIN, SARINGAN KUBAH. PT: PIPA TURUN. LP: LUBANG PELUAP")], jarak=7); del L.info[n:]
    S.catatan(L, x, y + 64, "CATATAN", ["BIDANG 1 DAN 3 DITUTUP MEMBRAN DI ATAS MULTIPLEKS 12, LAPIS ATASNYA BERBUTIR, KARENA 7° TERLALU LANDAI UNTUK GENTENG BITUMEN.", "DI NOK, MEMBRAN BIDANG 3 TURUN 300 KE BIDANG 2. DI PATAHAN, MEMBRAN BIDANG 1 NAIK 300 DI BAWAH GENTENG.", "AS LP1 80 DI BAWAH BIBIR DALAM TALANG. DASAR LP2 DAN LP3 +6.350, 50 DI ATAS MUKA ROOF DRAIN.", "SELONGSONG RD, PT, DAN LP DIPASANG SEBELUM COR. LETAKNYA DI TABEL BUANGAN AIR HUJAN.", "BIBIR LUAR TALANG GALVALUM 40 LEBIH RENDAH DARI SISI DALAMNYA. KALAU PENUH, AIRNYA JATUH KE TAMAN.", "LAPISAN KEDAP AIR NAIK 200 DI PARAPET DAN DUDUKAN SKYLIGHT. UJUNG ATAP DI AS A DAN AS C DITUTUP FLASHING GALVALUM.", "DETAIL TALANG BETON LIHAT AR-1201."], 134)


def kolom_potongan(L, x, y):
    w = [("LAPISAN, DARI ATAS", 58), ("TEBAL", 25)]
    for jd, B in (("ATAP", (("BIDANG 7°: MEMBRAN BITUMEN BAKAR 2 LAPIS", "8"), ("BIDANG 52,5°: GENTENG BITUMEN, UNDERLAYMENT", "8"), ("MULTIPLEKS", "12"), ("RENG BAJA RINGAN TIAP 600", "30"), ("KUDA-KUDA C75 TIAP 1200", "75"))), ("F55 LANTAI KAMAR DI LANTAI 2", (("VINYL SPC", "5"), ("ADUKAN", "45"), ("PLAT BETON", "120"))), ("F31 LANTAI TOILET", (("KERAMIK 300X300", "10"), ("ADUKAN MIRING 1%, DI SHOWER 1,7%", "32-56"), ("KEDAP AIR, NAIK 300 DI DINDING", "2 LAPIS"), ("PLAT BETON: SFL +3.180, DI SHOWER +3.150", "120"))), ("F72 LANTAI 1 DI ATAS TANAH", (("KERAMIK 600X600", "10"), ("ADUKAN", "40"), ("PLAT BETON", "100"), ("LANTAI KERJA", "50"), ("PASIR PADAT", "100"), ("TANAH DIPADATKAN", "-"))), ("W11 DINDING, W31 DI TOILET", (("CAT, DI TOILET KERAMIK 300X600", "10"), ("PLESTER ACI", "25"), ("HEBEL", "100"), ("PLESTER ACI", "25"))), ("C11 PLAFON, C21 DI TOILET", (("GYPSUM, DI TOILET GRC 6 MM", "9"), ("HOLLOW 40X40X0,4 TIAP 600, SATU LAPIS", "40"), ("GANTUNGAN TIAP 1200: LANTAI 1 KE PLAT, LANTAI 2 KE KUDA-KUDA, TOILET KE HOLLOW MELINTANG", "-")))):
        y = S.tabel(L, x, y, [("LAPISAN, DARI " + {"W": "DALAM", "C": "BAWAH"}.get(jd[0], "ATAS"), 58), w[1]], B, judul_=jd) + 4.2
    return S.catatan(L, x, y + 1, "CATATAN", ["BETON YANG DICOR BERSAMA DIGAMBAR SATU BENTUK.", "KODE DI BAWAH NAMA RUANG: F LANTAI, W DINDING, C PLAFON.", "PERABOT, PANGGUNG, DAN ISI PLAFON SENGAJA PALING TIPIS.", "LETAK POTONGAN LIHAT DENAH AR-0202."], 83)


def judul_detail(L, x, y, nama, skala, no): S.judul(L, x, y, nama, skala, no, L.no)


def besi_balok(v, x0, z0, x1, z1, d=13, tiga=0):
    """sengkang Ø8 dan besi balok di dalam beton x0..x1, z0..z1: selimut 40 sampai sisi luar sengkang, besi d di empat sudutnya. tiga = -1 atau 1: besi bawah ketiga menempel di atas besi pojok kiri atau kanan, soalnya tiga D13 sebaris nggak muat di lebar 150"""
    a = 48 + d / 2; S.sengkang(v, x0 + 40, z0 + 40, x1 - 40, z1 - 40); S.besi_titik(v, [(x, z) for x in (x0 + a, x1 - a) for z in (z0 + a, z1 - a)] + ([(x0 + a if tiga < 0 else x1 - a, z0 + a + d)] if tiga else []), d)


def fd1_pipa(v, x, muka, plat, kiri, kanan, tebal=120):
    """FD1 di pipa 2 inci, dari atas ke bawah: leher FD1, sok 2 inci rata muka plat, kedap air dilipat 45 ke dalam sok, celah lubangnya grout. kiri, kanan = garis kedap air di dua sisinya sampai dekat pipa.
    Dipanggil sesudah pipa di bawahnya digambar. Satu gambar buat AR-1201 dan AR-0804"""
    c = W["air_bekas"]; k = G["kusen"] if v.skala > 5 else .5
    with v.K.lapis("PIPA"), v.K.tag("grout"):                # di lapis pipa supaya besi plat berhenti di tepi lubangnya
        for s in (-1, 1): q = [(x + s * a, plat + b) for a, b in ((52, 0), (34, 0), (34, -78), (30, -78), (30, -tebal), (52, -tebal))]; v.poli(q, G["bantu"], isi=W["lantai_kerja"]); S.arsir_bahan(v, [q], "plur")
    S.fd_potong(v, x, muka, saringan_=False)
    with v.K.lapis("PIPA"), v.K.tag("pipa:air_bekas"): v.kotak(x - 34, plat - 78, x + 34, plat, G["lihat"], c=c, isi="#fff"); [v.garis(x + s * 30.5, plat - 78, x + s * 30.5, plat, G["bantu"], c=c) for s in (-1, 1)]; v.garis(x - 30.5, plat - 40, x + 30.5, plat - 40, G["bantu"], c=c)
    with v.K.lapis("PIPA"), v.K.tag("fd"): v.poli([(x - 28.7, plat), (x - 28.7, muka - 53), (x + 28.7, muka - 53), (x + 28.7, plat)], G["lihat"], isi="#fff", tutup=False)
    S.kedap_air(v, kiri + [(x - 30, plat + 4)]); S.kedap_air(v, [(x + 30, plat + 4)] + kanan)
    with v.K.lapis("PIPA"), v.K.tag("kedap air"): [v.garis(x + s * 30, plat + 4, x + s * 30, plat - 45, k, c=W["kedap_air"]) for s in (-1, 1)]


def detail():
    L = Lembar("AR-1201", "DETAIL TALANG DAN LANTAI TOILET", "1:10", "detail+talang+str_detail", KOP); wp = W["kedap_air"]
    # =========================================================== 1. talang beton dan ujung atap
    v = Pandang(L, 60, 672, 10, naik=True); X, Y = v.X, v.Y; c7, s7 = math.cos(math.radians(7)), math.sin(math.radians(7)); R = lambda u, n: (400 + u * c7 - n * s7, BAWAH_ATAP[0][1] + u * s7 + n * c7)
    with v.jendela(-150, 5185, 1105, 6480):
        S.beton(v, [TALANG])
        with L.lapis("GARIS POTONG"), L.tag("screed"):
            for q in ([(75, 5620), (450, 5620), (450, 5655), (322, 5640), (202, 5640), (75, 5655)], [(75, 5655), (120, 5650), (75, 5702)], [(450, 5655), (405, 5650), (450, 5702)]): v.poli(q, G["bantu"], isi=W["screed"]); S.arsir_bahan(v, [q], "screed")
        S.kedap_air(v, [(-60, 6156), (82, 6141), (82, 5704), (124, 5657), (230, 5647)]); S.kedap_air(v, [(294, 5647), (402, 5657), (443, 5704), (443, 5992), (477, 5992)])
        with L.lapis("PIPA"), L.tag("pipa:peluap"): v.poli([(-130, 5868), (90, 5880), (90, 5935), (-130, 5923)], G["lihat"], c=W["air_hujan"], isi="#fff")
        xr = HUJAN["RD1"][0]; S.pipa_tegak(v, xr, 5500, 5640, 76, "air_hujan"); S.saringan(v, xr, 5650, 110)
        with L.lapis("PIPA"), L.tag("kedap air"): [v.garis(xr + s * 32, 5647, xr + s * 32, 5600, G["lihat"], c=wp) for s in (-1, 1)]      # dilipat masuk ke pipa
        with L.lapis("PIPA"), L.tag("pipa:air_hujan"): [v.garis(xr + s * 38, 5500, xr + s * 38, 5345, G["lihat"], c=W["air_hujan"], pola="putus") for s in (-1, 1)]      # boks pipanya di depan irisan
        # rangka C75, reng, multipleks, bitumen: satu urutan sama potongan
        pita = lambda a, b, n0, n1, w, isi: v.poli([R(a, n0), R(b, n0), R(b, n1), R(a, n1)], w, isi=isi)
        with L.lapis("GARIS POTONG"), L.tag("atap"):
            pita(0, 900, 0, 75, G["lihat"], "#fff"); [v.poli([R(0, n_), R(900, n_)], G["bantu"], tutup=False, pola="halus") for n_ in (8, 67)]; pita(0, 3, 0, 75, None, "#444")
            for u in (30, 630): pita(u, u + 42, 75, 77, None, "#333"); pita(u, u + 2, 75, 105, None, "#333"); pita(u + 40, u + 42, 75, 105, None, "#333"); pita(u - 9, u + 2, 103, 105, None, "#333"); pita(u + 40, u + 51, 103, 105, None, "#333")
            pita(-45, 900, 105, 117, G["lihat"], "#e4d3ae"); v.poli([R(-52, 56), R(-60, 64), R(-52, 72), R(-50, 121), R(140, 121)], G["kusen"], c="#555", tutup=False); pita(-48, 900, 122, 126, G["bantu"], "#9a9a9a"); pita(-48, 900, 126, 130, G["bantu"], "#4a4a4a")      # membran lapis bawah dan lapis atas
            # C75 dilihat dari sisi ratanya, sikunya di situ: di sisi terbukanya kehalang sayap. Satu siku tiap kuda-kuda, jadi jarak dynaboltnya 1200 (tabel Ramset: M10 minimal 150)
            v.kotak(485, 5985, 565, 6045, G["lihat"], isi="#dadada"); v.kotak(485, 5985, 565, 5990, G["bantu"], isi="#444"); [v.bulat(a, b, 4, None, isi="#333") for a in (499, 551) for b in (6019, 6036)]
            v.kotak(519, 5915, 531, 5985, G["bantu"], isi="#fff"); v.garis(525, 5998, 525, 5930, G["kusen"]); v.kotak(516, 5991.5, 534, 5998, None, isi="#000"); v.kotak(513, 5990, 537, 5991.5, None, isi="#000")      # M10X70: 57 di beton, 5 siku, 8 mur dan ring. Di tengah bibir: 75 ke dua tepinya, itu jarak tepi paling kecil M10 di tabel Ramset
        # turunan plafon, gorden, kusen
        with L.lapis("GARIS POTONG"), L.tag("papan plafon"):
            v.kotak(225, 5409, 234, 5500, G["lihat"], isi="#fff"); v.kotak(203, 5432, 225, 5446, G["bantu"], isi=W["led"])
        rangka_plafon(v, 225, 750, 5400, (254, 721), ((499, 5500),)); rangka_plafon(v, *PLAFON["K. ANAK"])
        with L.lapis("GARIS POTONG"), L.tag("papan plafon"): v.kotak(741, 5400, 750, 5949, G["kusen"], isi="#fff")      # papan tegak dari kotak ke plafon kamar
        with L.lapis("GARIS POTONG"), L.tag("kusen"): v.kotak(-50, 5255, 50, 5300, G["kusen"], isi="#fff"); v.kotak(-46, 5259, 46, 5296, G["bantu"]); v.kotak(-14, 5190, 14, 5255, G["lihat"], isi="#777"); v.kotak(-4, 5120, 4, 5190, G["lihat"], isi="#cfe4ef"); v.kotak(-75, 5285, -50, 5300, None, isi="#333"); v.kotak(50, 5285, 75, 5300, None, isi="#333"); v.garis(-75, 5120, -75, 5300); v.garis(75, 5120, 75, 5300)
        with L.lapis("PERABOT"), L.tag("gorden"): v.kotak(130, 5486, 170, 5500, G["bantu"], c=W["pucat"], isi="#fff"); v.bulat(150, 5478, 8, G["bantu"], c=W["pucat"]); v.garis(150, 5470, 150, 5170, G["bantu"], c=W["pucat"], pola="halus")
        # besi beton
        besi_balok(v, -75, 5300, 75, 6137); S.besi_titik(v, [(x, z) for x in (-22, 22) for z in (5606, 5850)], 10)      # 6137 = muka atas beton di sudut dalam sengkang, karena atas baloknya miring. Besi pinggang bawah duduk di atas besi no 4
        A1 = [(-22, 5420), (-22, 5590), (570, 5590), (570, 5955), (520, 5955)]; A2 = [(-22, 5530), (480, 5530), (480, 5955)]; S.besi(v, A1, 10); S.besi(v, A2, 10); S.besi_titik(v, [(x, 5580) for x in (110, 205, 320, 520)] + [(x, 5540) for x in (110, 205, 320)] + [(560, z) for z in (5680, 5800, 5920)] + [(490, z) for z in (5680, 5800, 5920)], 8)
    e = X(1105); S.garis_putus(L, e, Y(6200), e, Y(5370)); S.garis_putus(L, X(-140), Y(5185), X(190), Y(5185)); v.ukur_h([-75, 75, 450, 600], Y(6330)); v.ukur_h([0, 262, 525], Y(6330) - 6.5); v.ukur_v([5300, 5500, 5620, 5985, 6150], X(-75) - 22, X(-75) - 1); v.ukur_v([5300, 6150], X(-75) - 28.5, X(-75) - 1)
    S.as_grid(v, [(0, "1")], [], kiri=False, ujung=(X(-75), Y(6330) - 6.5, X(600), Y(5185)), jarak=(7, 0), r=3.2)
    with L.lapis("TEKS"), L.tag("level"): [L.teks(S.level(z / 1000), X(-75) - 21.3, Y(z) - 1.4, H["kecil"], "cl", latar=True) for z in (6150, 5985, 5620, 5500, 5300)]
    S.arah_air(v, *R(620, 205), *R(60, 205), "7°", samping=True)
    for no, a, b, dx, dy, lg in ((1, -20.5, 6082.5, -11.7, -12.4, [(20.5, 6082.5)]), (2, -35, 5700, -16, -4, ()), (3, -22, 5850, -16.2, -3, ()), (4, 145, 5590, 1, -11, ()), (5, 480, 5860, -9.4, -2, ()), (6, 560, 5800, 9.7, 0, ())): S.kode_besi(v, a, b, no, dx, dy, lg)
    S.kolom_tunjuk(L, e + 7, [(X(a), Y(b), t) for (a, b), t in ((R(690, 128), ["MEMBRAN BITUMEN BAKAR 2 LAPIS,", "LAPIS ATASNYA BERBUTIR"]), (R(660, 111), ["MULTIPLEKS 12 MM"]), (R(650, 90), ["RENG U30 TIAP 600"]), (R(700, 40), ["KUDA-KUDA C75"]), ((558, 6005), ["SIKU 60X60X5 PANJANG 80 DI SISI RATA C75,", "SATU TIAP KUDA-KUDA, 4 SEKRUP 12-14X20"]), ((528, 5950), ["1 DYNABOLT M10X70 TIAP SIKU, MASUK BETON 57,", "DI TENGAH BIBIR: AS 75 DARI DUA TEPINYA"]), ((1000, 5905), ["GYPSUM 9 MM, HOLLOW 40X40X0,4 TIAP 600,", "GANTUNGAN TIAP 1200 KE KUDA-KUDA"]), ((590, 5740), ["TALANG BETON, DASAR 120, BIBIR 150"]), ((746, 5660), ["KOTAK GYPSUM +5.400 SAMPAI 750 DARI AS 1,", "PAPAN TEGAKNYA NAIK KE PLAFON +5.900"]), ((400, 5636), ["ADUKAN MIRING 1% KE ROOF DRAIN"]), ((300, 5365), ["PIPA RD1 Ø75 TURUN LURUS DI BOKS PIPA,", "DI DEPAN IRISAN"]), ((40, 5278), ["KUSEN ALUMINIUM 4 INCI, SEALANT"]))], atas=24, bawah=153, tepi=e + 2, h=H["ukuran"])
    S.tunjuk(L, X(82), Y(6050), X(215), Y(6235), ["KEDAP AIR NAIK KE BIBIR"], belok=X(170)); S.tunjuk(L, X(-115), Y(5915), X(-115) - 2, Y(6058), ["PELUAP", "LP1 Ø50"], sisi="kiri", belok=X(-115)); S.tunjuk(L, X(R(-56, 66)[0]), Y(R(-56, 66)[1]), X(318), Y(6000), "FLASHING GALVALUM", sisi="kiri", h=H["kecil"])
    with L.lapis("NOTASI"), L.tag("tunjuk"): L.garis(X(262), Y(5698), X(262), Y(5752), G["bantu"], "#333"); L.bulat(X(262), Y(5698), .45, None, isi="#000")
    with L.lapis("TEKS"), L.tag("tunjuk"): [L.teks(t, X(262), Y(5782) - (1 - i) * 2.5, H["kecil"], "cc") for i, t in enumerate(("ROOF DRAIN RD1", LETAK_HUJAN["RD1"]))]; S.tunjuk(L, X(214), Y(5432), X(250), Y(5320), ["LED DAN REL GORDEN"], belok=X(214))
    judul_detail(L, 24, 163, "TALANG BETON DAN UJUNG ATAP", 10, "1")
    # =========================================================== 2. dinding toilet, lewat floor drain di sudut
    v = Pandang(L, 40 - 288, 176 + 362, 10, naik=True); X, Y = v.X, v.Y
    with v.jendela(2880, 2670, 3870, 3620):
        q = S.kotak4; S.beton(v, [q(2800, 3130, 3225, 3250), q(3075, 2900, 3225, 3450), q(3225, 3060, 3950, 3180)]); S.dinding_potong(v, 3075, 3450, 3225, 3700); S.dinding_potong(v, 3075, 2600, 3225, 2900)
        S.lantai_potong(v, 2800, 3075, 3250, 3300, 5); s1, s2 = [(3225, 3184), (3262, 3184), (3256, 3216), (3225, 3216)], [(3344, 3184), (3950, 3184), (3950, 3222), (3361, 3216), (3350, 3216)]
        with L.lapis("HATCH"), L.tag("screed"): [(v.poli(s, G["bantu"], isi=W["screed"]), S.arsir_bahan(v, [s], "screed")) for s in (s1, s2)]
        with L.lapis("GARIS POTONG"), L.tag("keramik"): v.poli([(3362, 3226), (3950, 3232), (3950, 3222), (3362, 3216)], G["kusen"], isi="#fff"); v.kotak(3236, 3216, 3244, 3700, G["lihat"], isi="#fff"); v.garis(3236, 3530, 3244, 3530); v.kotak(3063, 3300, 3075, 3400, G["lihat"], isi="#fff")
        # leher angsa 2 inci: jarak as 100, tinggi airnya 60 dari sisi atas lengkung bawah (2.896) sampai bibir buangannya (2.957)
        jl = [(3303, 3140), (3303, 3050), (3303, 2940), (3308, 2899), (3330, 2873), (3353, 2868), (3376, 2873), (3398, 2899), (3403, 2936), (3413, 2970), (3442, 2985), (3500, 2985), (3560, 2985)]; S.pipa_jalur(v, jl, 60, "air_bekas")
        with L.lapis("PIPA"), L.tag("pipa:air_bekas"): L.poli(v.P(S.halus([(3303, 2957)] + jl[2:9] + [(3406, 2957)], False)), 5.3, "#d3ecf3", tutup=False)
        S.pipa_bulat(v, 3582, 2985, 66, "air_bekas"); fd1_pipa(v, 3303, 3226, 3180, [(3231, 3550), (3231, 3184)], [(3950, 3184)])
        for k in ("R. KELUARGA", "DAPUR"): rangka_plafon(v, *PLAFON[k])
        # besi
        besi_balok(v, 3075, 2900, 3225, 3250, tiga=-1)
        B1 = [(2800, 3220), (3159, 3220), (3159, 3000)]; B2 = [(3128, 3000), (3128, 3150), (3950, 3150)]; S.besi(v, B1, 10); S.besi(v, B2, 10); S.besi(v, [(2800, 3160), (3170, 3160)], 10); S.besi(v, [(3130, 3090), (3950, 3090)], 10); S.besi_titik(v, [(x, 3210) for x in (2900, 3030)] + [(x, 3170) for x in (2900, 3030)] + [(x, 3140) for x in (3240, 3366, 3566, 3766)] + [(x, 3100) for x in (3240, 3366, 3566, 3766)], 8)
        B3 = [(3115, 3000), (3115, 3410), (3185, 3410), (3185, 3000)]; S.besi(v, B3, 8); S.besi_titik(v, [(3127, 3398), (3173, 3398), (3127, 3320), (3173, 3320)], 8)      # sebidang dengan sengkang balok di bawahnya
    S.garis_putus(L, X(2880), Y(3340), X(2880), Y(2680)); S.garis_putus(L, X(3870), Y(3300), X(3870), Y(2680)); S.garis_putus(L, X(3030), Y(3620), X(3290), Y(3620)); S.garis_putus(L, X(3030), Y(2670), X(3290), Y(2670))
    for x, n, f, s in ((2975, "K. ANAK", 3.3, 3.25), (3560, "TOILET", 3.25, 3.18)): S.ruang(v, x, 3520 if x < 3000 else 3500, n, f, s, kecil=True)
    for no, a, b, dx, dy, lg in ((7, 3129.5, 2954.5, -10.7, 5.6, [(3129.5, 2967.5), (3170.5, 2954.5)]), (8, 3115, 2985, -11, -1, ()), (9, 2935, 3220, -1, -12.7, ()), (10, 3700, 3150, 4, -14.9, ()), (11, 3810, 3090, 3, 7.2, ()), (12, 3115, 3380, -10.1, -3, ()), (13, 3127, 3320, -11.3, 1, [(3173, 3320)])): S.kode_besi(v, a, b, no, dx, dy, lg)
    S.kolom_tunjuk(L, X(3870) + 7, [(X(a), Y(b), t) for a, b, t in ((3240, 3575, ["KERAMIK DINDING 300X600"]), (3231, 3545, ["KEDAP AIR NAIK 300"]), (3210, 3435, ["TANGGULAN BETON 200"]), (3820, 3226, ["KERAMIK 300X300"]), (3835, 3205, ["ADUKAN MIRING 1% KE FD1"]), (3850, 3170, ["PLAT 120, TURUN 70"]), (3320, 3128, ["SOK 2 INCI RATA MUKA PLAT, KEDAP AIR", "DILIPAT MASUK 45, LEHER FD1 DI DALAMNYA"]), (3348, 3114, ["CELAH LUBANG DIISI GROUT TIDAK SUSUT"]), (3376, 2880, ["LEHER ANGSA 2 INCI, TINGGI AIR 60, KE SHAFT"]), (3780, 2704, ["GYPSUM 9 MM, HOLLOW 40X40X0,4 TIAP 600"]))], atas=176, bawah=272, tepi=X(3870) + 2, h=H["ukuran"])
    S.tunjuk(L, X(3326), Y(3224), X(3400), Y(3330), ["FD1 115X115 DI SUDUT,", "MUKANYA +3.226"], belok=X(3350), h=H["ukuran"])
    judul_detail(L, 24, 280, "TEPI TOILET, LEWAT FLOOR DRAIN", 10, "2")
    # =========================================================== 3. ambang pintu toilet
    v = Pandang(L, 240, 176 + 362, 10, naik=True); X, Y = v.X, v.Y
    with v.jendela(-270, 2870, 480, 3620):
        S.beton(v, [q(-400, 3130, 75, 3250), q(-75, 2900, 75, 3250), q(75, 3060, 600, 3180)]); S.dinding_potong(v, -75, 2600, 75, 2900); S.lantai_potong(v, -400, -75, 3250, 3300); s3 = [(75, 3184), (600, 3184), (600, 3236), (75, 3240)]
        with L.lapis("HATCH"), L.tag("screed"): v.poli(s3, G["bantu"], isi=W["screed"]); S.arsir_bahan(v, [s3], "screed"); v.kotak(-75, 3250, 75, 3280, G["bantu"], isi=W["screed"]); S.arsir_bahan(v, [q(-75, 3250, 75, 3280)], "screed")
        with L.lapis("GARIS POTONG"), L.tag("keramik"): v.poli([(87, 3250), (600, 3246), (600, 3236), (87, 3240)], G["kusen"], isi="#fff"); v.kotak(-75, 3280, 85, 3300, G["kusen"], isi="#d9d9d9")
        S.kedap_air(v, [(80, 3278), (80, 3185), (600, 3185)])
        with L.lapis("SANITAIR"), L.tag("kusen"): v.kotak(-75, 3300, 75, 3700, G["lihat"], isi="#fff"); v.garis(-30, 3300, -30, 3700); v.garis(35, 3300, 35, 3700); v.kotak(35, 3310, 75, 3700, G["kusen"], isi="#efe6d6")
        besi_balok(v, -75, 2900, 75, 3250, tiga=-1); S.besi(v, [(-400, 3220), (9, 3220), (9, 3000)], 10); S.besi(v, [(-22, 3000), (-22, 3150), (600, 3150)], 10); S.besi(v, [(-400, 3160), (20, 3160)], 10); S.besi(v, [(-20, 3090), (600, 3090)], 10); S.besi_titik(v, [(x, 3210) for x in (-250, -130)] + [(x, 3170) for x in (-250, -130)] + [(x, 3140) for x in (130, 290, 450)] + [(x, 3100) for x in (130, 290, 450)], 8)
    S.garis_putus(L, X(-270), Y(3340), X(-270), Y(3080)); S.garis_putus(L, X(480), Y(3300), X(480), Y(3010)); S.garis_putus(L, X(-120), Y(3620), X(120), Y(3620)); S.garis_putus(L, X(-120), Y(2870), X(120), Y(2870))
    S.ruang(v, -178, 3500, "R. KELUARGA", 3.3, 3.25, kecil=True); S.ruang(v, 300, 3500, "TOILET", 3.25, 3.18, kecil=True)
    with L.lapis("NOTASI"): v.garis(85, 3300, 190, 3300)
    L.ukur("v", X(165), [Y(3300), Y(3250)], 10, None)
    for no, a, b, dx, dy, lg in ((7, -20.5, 2954.5, -10.7, 4.6, [(-20.5, 2967.5), (20.5, 2954.5)]), (8, -35, 3040, -11, 0, ()), (9, -200, 3220, -1, -12.7, ()), (10, 210, 3150, 4, -19, ()), (11, 250, 3090, 5, 7.2, ())): S.kode_besi(v, a, b, no, dx, dy, lg)
    S.kolom_tunjuk(L, X(480) + 6, [(X(a), Y(b), t) for a, b, t in ((55, 3600, ["DAUN PINTU, KUSEN DI BELAKANG"]), (78, 3290, ["AMBANG GRANIT 160"]), (400, 3243, ["KERAMIK 300X300"]), (430, 3210, ["ADUKAN MIRING 1%"]), (450, 3186, ["KEDAP AIR SAMPAI BAWAH AMBANG"]), (465, 3120, ["PLAT 120, TURUN 70"]), (60, 2955, ["BALOK B1 150X350, SEKALI COR"]), (60, 2885, ["HEBEL RAPAT KE BALOK"]))], atas=176, bawah=268, tepi=X(480) + 1.5, h=H["ukuran"])
    judul_detail(L, 212, 280, "AMBANG PINTU TOILET, TURUN 50", 10, "3")
    # =========================================================== jadwal besi, bentuk dan panjangnya dari garis yang digambar
    kk = lambda x0, z0, x1, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    y = S.tabel_besi(L, 238, 16, [("1", None, "4 D13", "ATAS, BAWAH", "BALOK TALANG"), ("2", kk(-35, 5340, 35, 6097), "Ø8", "TIAP 150", "BALOK TALANG"), ("3", None, "4 D10", "PINGGANG", "BALOK TALANG"), ("4", A1, "D10", "TIAP 150", "TALANG, ATAS"), ("5", A2, "D10", "TIAP 150", "TALANG, BAWAH"), ("6", None, "Ø8", "TIAP 200", "PEMBAGI"), ("7", None, "5 D13", "2 ATAS, 3 BAWAH", "BALOK B1"), ("8", kk(3115, 2940, 3185, 3210), "Ø8", "TIAP 150", "BALOK B1"), ("9", [(2390, 3220), *B1[1:]], "D10", "TIAP 150", "PLAT KAMAR, ATAS"), ("10", [*B2[:2], (3910, 3150)], "D10", "TIAP 150", "PLAT TOILET, ATAS"), ("11", None, "D10", "TIAP 150", "PLAT, BAWAH"), ("12", B3, "Ø8", "TIAP 200", "TANGGULAN"), ("13", None, "4 Ø8", "ATAS, TENGAH", "TANGGULAN")], t=8.2)
    S.catatan(L, 238, y + 4, "CATATAN", ["BESI ATAS PLAT PUTUS DI BEDA TINGGI, UJUNGNYA DITEKUK MASUK BALOK.", "SELIMUT BETON 40 DI BALOK DAN SLOOF, 25 DI PLAT DAN TANGGA. ANGKA PROYEK IKUT LEMBAR STRUKTUR.", "KERIKIL PALING BESAR 20, CELAH BESI PALING SEMPIT 28.", "PANJANG SENGKANG SUDAH TERMASUK DUA KAIT 80 MM.", "B1 = BALOK 150X350 DENGAN 5 D13, BESI BAWAH KETIGA MENEMPEL DI ATAS BESI POJOK. DI AR-1002: B2 = BALOK LANTAI 2 DI TEPI TANGGA, B3 = BALOK BORDES.", "DYNABOLT M10 DIBOR 12 SEDALAM 70, DI ANTARA BESI NO 4, JARAK ANTARNYA 1200. BESI YANG KENA LUBANG PIPA DIGESER, TIDAK DIPOTONG.", "FD1 DI SHOWER SAMA DENGAN DETAIL 2: PLATNYA SFL +3.150, MUKA FD1 +3.196, 46 DI ATAS PLAT."], 124)
    S.key_plan(L, 334, 176, DINDING, KOLOM, sorot=[(-75, 2740, 1000, 3230), (2900, 980, 3900, 1430), (4075, 2700, 4575, 3600)], skala=275, nomor=("1", "2", "3"))
    return L


# ---- tangga: satu data buat denah, potongan, besi, dan tabel level
class TanggaContoh(S.Tangga):
    """beda dari pustaka: hidung granit 32 dari muka tegakan (granitnya 302), lengan miring stek no 1 500 supaya lewatannya 450 lebih, kait stek duduk di atas besi sloof yang selimutnya 40, kait no 3 dan 4 di dalam sengkang balok bordes yang selimutnya 40"""
    def bahan_jadi(s, v, granit=20, tegak=15, sampai=None, hidung=32):
        with v.K.lapis("GARIS POTONG"), v.K.tag("bahan jadi"):
            for k in range(1, s.n + 1): x0, z = (k - 1) * s.i, s.cor(k); v.kotak(x0 - tegak, s.cor(k - 1) + s.jadi - (granit if k > 1 else 0), x0, z + s.jadi - granit, G["sedang"], isi="#fff"); v.kotak(x0 - tegak - hidung, z + s.jadi - granit, k * s.i - tegak if k < s.n else (sampai or s.muka), z + s.jadi, G["lihat"], isi="#e6e6e6")
    def besi(s, selimut=25, sloof=(-60, -323, 340, -50)):
        O = super().besi(selimut, sloof); (a, b), (c, d) = O["stek bawah"][-2:]; O["stek bawah"][-1] = (a + (c - a) * 500 / 450, b + (d - b) * 500 / 450)
        xa, zs = O["stek atas"][1]; O["stek atas"][:2] = [(xa + 130, zs + 12), (xa, zs + 12)]
        for nama, i, x in (("tangga", -2, s.muka + 84), ("tangga", -1, s.muka + 84), ("bordes", 0, s.muka + 70), ("bordes", 1, s.muka + 70)): O[nama][i] = (x, O[nama][i][1])      # di antara dua besi D13 pojok
        return O


TG = TanggaContoh(9, 3300 / 18, 270)
# as tiang railing: w = jarak dari tepi beton di sisi R. KELUARGA, run = jarak dari tegakan pertama. As 4 = w 1875, as D = run 3075. Sisi luar tiang dan pelat tanamnya rata tepi beton, jadi asnya 20 dari tepi. Dipakai AR-1001, AR-1002, AR-1003
# dua railing yang ujungnya ketemu dinding as D ditutup tiang terakhir di 2935: pelat tanamnya pas sampai muka dinding, nggak ada yang dibor ke hebel
TIANG = [("JALUR 1, SISI LUAR", 20, (110, 650, 1190, 1730, 2270, 2935)), ("JALUR 1, SISI DALAM", 820, (110, 650, 1190, 1730, 2270)), ("JALUR 2, SISI DALAM", 980, (2270, 2050, 1510, 970, 430, -20)), ("LANTAI 2, SISI R. KELUARGA", -20, (-20, 680, 1455, 2230, 2935))]
REL_DATAR, REL_MIRING = 80, 118                                           # sisi bawah rel bawah di atas lantai jadi: di bordes dan lantai 2, lalu di tiang anak tangga
LETAK_TANGGA = (4125, 5475, 6075, 8625)
z_rel = lambda x, d: TG.t + d + (x - 110) / 270 * TG.t                    # garis sejajar tanjakan, d dari injakan di tiang


def besi_tangga(v, anak=True):
    """semua besi jalur bawah di dalam betonnya"""
    B = TG.besi(); [S.besi(v, B[k], 10) for k in ("stek bawah", "stek atas", "tangga", "bordes")]; S.besi_titik(v, B["pembagi"], 8)
    if anak: [S.besi(v, q, 8) for q in B["anak"]]; S.besi_titik(v, B["ujung anak"], 8)
    m, z = TG.muka, TG.cor(9); besi_balok(v, m, z - 300, m + 150, z)
    S.sengkang(v, -20, -310, 300, -90); S.besi_titik(v, [(a, c) for a in (-7, 140, 287) for c in (-297, -103)], 13); return B


def tangga():
    L = Lembar("AR-1001", "TANGGA KE LANTAI 2", "1:25", "tangga+potongan", KOP); r = TG.t; q = S.kotak4
    # =========================================================== denah, diputar supaya sejajar potongannya
    v = Pandang(L, 44, 116, 25, naik=True); X, Y = v.X, v.Y
    DD = [dict(kotak=(-350, 1800, 3150, 1950)), dict(kotak=(3000, -250, 3150, 1950))]; KK = [dict(kotak=(2850, 1800, 3150, 1950), kode="K1"), dict(kotak=(3000, 375, 3150, 675), kode="K1")]
    with v.jendela(-350, -250, 3150, 1950): S.dinding_denah(v, DD, KK, [])
    with L.lapis("LANTAI"), L.tag("tangga"):
        for i in range(9): v.garis(i * 270, 0, i * 270, 840, G["lihat"]); v.garis(i * 270, 960, i * 270, 1800, G["lihat"])
        for w in (840, 960): v.garis(0, w, 2160, w, G["lihat"])
        for i in range(9): v.garis(i * 270 - 47, 0, i * 270 - 47, 840, G["arsir"], c="#777", pola="halus"); v.garis(i * 270 + 47, 960, i * 270 + 47, 1800, G["arsir"], c="#777", pola="halus")
        v.garis(3000, 0, 3000, 1800, G["lihat"])
    S.railing(v, [(110, 20, 2970, 20)], 40, G["bantu"]); S.railing(v, [(110, 820, 2270, 820), (2270, 820, 2270, 980), (-20, 980, 2270, 980)], 40, G["bantu"])
    with L.lapis("GARIS POTONG"), L.tag("railing"):
        v.poli([(-40, 960), (-40, -40), (2990, -40), (2990, 0), (0, 0), (0, 960)], G["bantu"], pola="putus", tutup=False)
        for n, w, R in TIANG: [v.kotak(a - 20, w - 20, a + 20, w + 20, *((G["bantu"],) if w < 0 else (None,)), **({} if w < 0 else dict(isi="#333"))) for a in R]
    S.naik(v, [(-240, 425), (2850, 425), (2850, 1375), (60, 1375)], "NAIK")
    for i in range(1, 9): S.nomor_anak(v, (i - .5) * 270, 640, i, "%+.3f" % (i * r / 1000))
    for i in range(10, 18): S.nomor_anak(v, 2160 - (i - 9.5) * 270, 1620, i, "%+.3f" % (i * r / 1000))
    S.nomor_anak(v, 2500, 1080, 9); S.ruang(v, 2500, 850, "BORDES", 1.65, 1.62, kecil=True); S.nomor_anak(v, -200, 1620, 18, "+3.300")
    with L.lapis("TEKS"): L.teks("LANTAI 1", X(-275), Y(672), H["label"], "cc", b=True); L.teks("±0.000", X(-275), Y(602), H["kecil"], "cc"); L.teks("RAILING LANTAI 2 DI ATAS", X(1100), Y(-115), H["ukuran"], "cc"); L.teks("LANTAI 2", X(-200), Y(1370), H["label"], "cc", b=True, latar=True)
    x0, y0, x1, y1 = X(-350), Y(1950), X(3150), Y(-250); S.as_grid(v, [(3075, "D")], [], kiri=False, ujung=(x0, y0, x1, y1), jarak=(21, 0)); S.as_grid(v, [], [(1875, "4"), (525, "3")], atas=False, kiri=False, kanan=True, ujung=(x0, y0, x1, y1), jarak=(0, 7)); S.kode_kolom(v, KK)
    v.ukur_h([0, *TIANG[0][2], 3000, 3150], y0 - 6.5, y0 - 1); v.ukur_h([0, 2160, 3000, 3150], y0 - 13); v.ukur_v([0, 40, 800, 840, 960, 1000, 1800, 1950], x0 - 6.5, x0 - 1); v.ukur_v([0, 840, 960, 1800], x0 - 13)
    with L.lapis("DIMENSI"): L.teks("= 8 INJAKAN X 270", X(1080) + 3.6, y0 - 15.2, H["kecil"], "cl"); L.teks("AS TIANG", X(0) - 2, y0 - 6.5, H["kecil"], "cr")
    S.garis_potong(v, x0 + 2, Y(230), x1 - 2, Y(230), "A", "AR-1001", "atas", ujung=4, polos=(1, 1)); S.utara(L, 24, 134, r=4, putar=-90)
    S.tanda_detail(v, -45, 1180, 240, 1770, "3", "AR-1002", titik=(23, 27)); S.tanda_detail(v, 1830, 1120, 2420, 1770, "4", "AR-1002", titik=(152, 49))
    S.judul(L, 40, 133, "DENAH TANGGA", 25)
    # =========================================================== potongan A
    v = Pandang(L, 219, 200, 25, naik=True); X, Y = v.X, v.Y; TB = -520; m = TG.muka; a_, b_ = -540, 3230
    with v.jendela(a_, TB, b_, 4420):
        S.tanah(v, [[(a_, -150), (b_, -150), (b_, TB), (a_, TB)]]); S.lapis_bawah(v, a_, m, -150, [(50, "lantai kerja"), (100, "pasir")]); S.lapis_bawah(v, -110, 390, -350, [(50, "lantai kerja")]); S.lapis_bawah(v, m - 50, m + 200, -350, [(50, "lantai kerja")]); S.muka_tanah(v, m + 150, b_, -150)
        # jalur atas di belakang irisan, tipis
        with L.lapis("PERABOT"), L.tag("tangga belakang"):
            P = [(2160, 1650)]
            for i in range(1, 10): P += [(2160 - (i - 1) * 270, 1650 + i * r), (2160 - i * 270, 1650 + i * r)] if i < 9 else [(2160 - 8 * 270, 3300)]
            bw = lambda x: 1650 - TG.off - 30 + (2160 - x) / 270 * r; v.poli(P + [(0, bw(0)), (2160, bw(2160))], G["bantu"], c="#8d8d8d", isi="#fbfbfb")
            for i in (1, 3, 5, 7): x = 2160 - (i - 1) * 270 - 110; z = 1650 + i * r; v.kotak(x - 20, z, x + 20, z + 870, G["arsir"], c="#9a9a9a", isi="#fff")
            pg = lambda x, d: 1650 + r + d + (2050 - x) / 270 * r      # railing jalur 2 sejajar tanjakan, dari tiang di bordes sampai tiang di Lantai 2
            for a, b in ((REL_MIRING, REL_MIRING + 20), (870, 910)): v.poli([(2290, pg(2290, a)), (-20, pg(-20, a)), (-20, pg(-20, b)), (2290, pg(2290, b))], G["bantu"], c="#8d8d8d", isi="#fff")
        # beton satu bentuk dari sloof sampai balok bordes. Batas cor di kaki tangga baru digambar di lembar 1:10
        S.beton(v, [q(a_, -150, m + 150, -50), q(-60, -350, 340, -50), q(m, -350, m + 150, -50), TG.bentuk]); besi_tangga(v); besi_balok(v, m, -350, m + 150, -50)
        S.dinding_potong(v, m, -50, m + 150, TG.cor(9) - 300); S.dinding_potong(v, m, TG.cor(9), m + 150, 2900); S.beton(v, [q(m, 2900, m + 150, 3250)]); S.dinding_potong(v, m, 3250, m + 150, 4500)
        S.beton(v, [q(a_, 3130, 0, 3250), q(-150, 2900, 0, 3250)]); S.lantai_potong(v, a_, 0, 3250, 3300); rangka_plafon(v, a_, -150, 2700, (-440, -171), ((-440, 3130),))
        besi_balok(v, -150, 2900, 0, 3250); besi_balok(v, m, 2900, m + 150, 3250, tiga=-1)
        with L.lapis("GARIS POTONG"), L.tag("papan plafon"): v.kotak(-150, 2700, -141, 2900, G["lihat"], isi="#fff")
        S.lantai_potong(v, a_, 0, -50, 0); S.lantai_potong(v, TG.kaki + 20, m, -50, 0); TG.bahan_jadi(v)
        with L.lapis("SANITAIR"), L.tag("railing"):
            # railing sisi dalam jalur 1, di belakang irisan. Tiangnya masuk ke granit sampai pelat tanam di beton
            v.banyak([(x, z_rel(x, REL_MIRING + 20), x, z_rel(x, 870)) for x in range(200, 2230, 90)], G["arsir"], c="#8a8a8a")
            for a in TIANG[1][2]: z = z_rel(a, 0); v.kotak(a - 20, z, a + 20, z + 870, G["sedang"], c="#444", isi="#fff")
            for a, b in ((REL_MIRING, REL_MIRING + 20), (870, 910)): v.poli([(90, z_rel(90, a)), (2290, z_rel(2290, a)), (2290, z_rel(2290, b)), (90, z_rel(90, b))], G["lihat"], c="#444", isi="#fff")
            # railing sisi luar di depan irisan: cuma bagian bordesnya yang tidak berimpit, putus-putus
            for a, b, u in ((REL_DATAR, REL_DATAR + 20, m - 22), (870, 910, m - 10)): [v.garis(2290, 9 * r + k, u, 9 * r + k, G["bantu"], c="#444", pola="putus") for k in (a, b)]; v.garis(u, 9 * r + a, u, 9 * r + b, G["bantu"], c="#444")
            [v.garis(TIANG[0][2][-1] + s, 9 * r, TIANG[0][2][-1] + s, 9 * r + 870, G["bantu"], c="#444", pola="putus") for s in (-20, 20)]
        with L.lapis("GARIS POTONG"), L.tag("railing"): v.kotak(-40, 3300, 0, 4170, G["lihat"], isi="#fff"); v.kotak(-40, 4170, 0, 4210, G["kusen"], isi="#fff"); v.kotak(-40, 3300 + REL_DATAR, 0, 3320 + REL_DATAR, G["lihat"], isi="#fff")
    S.garis_putus(L, X(a_), Y(3420), X(a_), Y(2620)); S.garis_putus(L, X(a_), Y(100), X(a_), Y(TB)); S.garis_putus(L, X(m - 70), Y(4420), X(m + 220), Y(4420))
    for i in range(1, 9): S.nomor_anak(v, (i - 1) * 270 + 182, i * r, i, dy=-2.4)      # levelnya ada di denah dan tabel
    S.nomor_anak(v, 2700, 9 * r, 9, dy=-16.2)
    for i in range(10, 18): S.nomor_anak(v, 2160 - (i - 9.5) * 270, 1650 + (i - 9) * r, i, c="#8d8d8d", dy=-2.4)
    with L.lapis("TEKS"): L.teks("BORDES", X(2700), Y(1650) - 12.3, H["label"], "cc", b=True, latar=True); L.teks("FFL +1.650", X(2700), Y(1650) - 9.3, H["ukuran"], "cc", latar=True)
    lx = 179; S.level_potong(v, 3300, lx, "LANTAI 2", 3.3, 3.25, ke=X(a_)); S.level_potong(v, 1650, lx, "BORDES", 1.65, 1.62, ke=X(a_) - 1); S.level_potong(v, 0, lx, "LANTAI 1", 0.0, -0.05, ke=X(a_))
    S.as_grid(v, [(m + 75, "D")], [], atas=False, kiri=False, bawah=True, ujung=(X(a_), Y(4420), X(b_), Y(TB)), jarak=(19, 0)); v.ukur_h([0, 2160, 3000, 3150], Y(TB) + 6); v.ukur_v([0, 1650, 3300], X(b_) + 5)
    with L.lapis("DIMENSI"):
        L.teks("8 INJAKAN X 270", X(1080), Y(TB) + 8.6, H["kecil"], "cc")
        for z in (825, 2475): L.teks("9 X 183,3", X(b_) + 7.6, Y(z), H["kecil"], "cc", rot=90)
    v.ukur_v([0, 2700], X(-440)); L.teks("TINGGI KEPALA", X(-440) + 2, Y(1950), H["kecil"], "cc", rot=90)
    c = TG.sejajar(1215, 0), TG.sejajar(1215, 120)
    with L.lapis("DIMENSI"):
        L.garis(X(c[0][0]) + 1.1, Y(c[0][1]) + 1.6, X(c[1][0]) - 1.1, Y(c[1][1]) - 1.6, G["bantu"]); [L.garis(X(k[0]) - .8, Y(k[1]) + .2, X(k[0]) + .8, Y(k[1]) - .2, G["lihat"]) for k in c]; L.teks("120", X(c[0][0]) + 2.6, Y(c[0][1]) + 2.6, H["ukuran"], "cl")
    S.tunjuk(L, *v.T(*TG.sejajar(1560, 8)), X(1720), Y(620), ["PLAT TANGGA BETON 120"], belok=X(1640)); S.tunjuk(L, X(m + 20), Y(1420), X(2860), Y(1130), ["BALOK BORDES B3 150X300,", "SEKALI COR"], sisi="kiri", belok=X(2930)); S.tunjuk(L, X(m + 75), Y(300), X(2860), Y(300), ["DINDING HEBEL RAPAT", "KE BAWAH BALOK"], sisi="kiri", belok=X(2930))
    S.tunjuk(L, X(-20), Y(3900), X(250), Y(4290), ["TIANG RAILING HOLLOW 40X40X3,", "TINGGI RAILING 910"], belok=X(180)); S.tunjuk(L, X(2370), Y(9 * r + 890), X(2370) + 2.2, Y(2900), ["RAILING LUAR,", "DI DEPAN POTONGAN"], belok=X(2370), h=H["kecil"])
    S.tanda_detail(v, -150, -370, 330, 440, "1", "AR-1002", ke=(-6, -14)); S.tanda_detail(v, 1900, 1290, 3170, 1700, "2", "AR-1002", titik=(X(2060), Y(890)))
    S.judul(L, 193, 262, "POTONGAN A", 25)
    # =========================================================== tabel dan letak
    y = S.tabel(L, 18, 146, [("BAGIAN", 40), ("UKURAN, MM", 34)], [("LANTAI KE LANTAI", "3300"), ("TANJAKAN", "18 X 183,3"), ("INJAKAN", "270, HIDUNG 32"), ("LEBAR JALUR", "840"), ("LEBAR BERSIH DI RAILING", "760 JALUR 1, 800 JALUR 2"), ("BORDES", "840 X 1800"), ("TINGGI KEPALA PALING RENDAH", "2700, DI KAKI TANGGA"), ("2 TANJAKAN + INJAKAN", "%d, NYAMAN 600-640" % round(2 * r + 270)), ("TINGGI RAILING", "910 DARI INJAKAN")], judul_="UKURAN TANGGA") + 5
    y = S.tabel(L, 18, y, [("BAGIAN", 22), ("BAHAN", 52)], [("INJAKAN", "GRANIT 20, HIDUNG DIBULATKAN, DUA ALUR ANTI LICIN"), ("TEGAKAN", "KERAMIK 8 MM, PEREKAT 7 MM"), ("RAILING", "TIANG HOLLOW 40X40X3, PEGANGAN HOLLOW 40X40X1,8, JERUJI BESI Ø12 TIAP 90, CAT DUCO HITAM"), ("BETON", "FC 25, PLAT 120, SEKALI COR SAMPAI BALOK BORDES")], judul_="BAHAN") + 5
    S.key_plan(L, 18, y, DINDING, KOLOM, sorot=[LETAK_TANGGA])
    lv = lambda i: ("%d" % i, "%+.3f" % (i * r / 1000), "%+.3f" % ((i * r - 30 - (20 if i == 18 else 0)) / 1000)); y = S.tabel(L, 100, 146, [("NO", 9), ("LEVEL JADI", 21), ("LEVEL COR", 21)], [lv(i) for i in range(1, 19)], judul_="LEVEL ANAK TANGGA", tinggi=4)
    S.catatan(L, 68, y + 6, "CATATAN", ["BEKISTING IKUT LEVEL COR, BUKAN LEVEL JADI: SELISIHNYA 30.", "NO 18 = LANTAI 2, BAHAN JADINYA 50. TANJAKAN COR PERTAMA 203, TERAKHIR 163, YANG LAIN 183.", "TIANG RAILING DI INJAKAN 1, 3, 5, 7, 9, 10, 12, 14, 16: AS 110 DARI TEGAKAN BETON, SISI LUARNYA RATA TEPI BETON, DI ATAS PELAT TANAM 130X130X16 YANG DICOR BERSAMA TANGGA. TIANG TERAKHIR DI BORDES DAN LANTAI 2: AS 65 DARI MUKA DINDING AS D.", "BESI DAN LETAK PELAT TANAM LIHAT AR-1002, INJAKAN DAN RAILING LIHAT AR-1003."], 92)
    return L


def pelat_tanam(v, x, z, atas, kaki=120, beton=0, baris=(35, 95)):
    """tiang railing 40X40X3 dilas ke pelat tanam 130X130X16 yang rata muka beton z. Di bawahnya 2 stek U D10 lebar 90 sejajar tepi beton, di baris (jarak dari tepinya), dalamnya kaki. atas = tinggi potongan tiangnya.
    beton 0: irisannya sejajar tepi, x = as tiang. beton 1 atau -1: irisannya tegak lurus tepi, x = tepi betonnya, betonnya ke kanan atau ke kiri, sisi luar tiang dan pelat rata tepi itu"""
    t, p = ((x, x + 40 * beton), (x, x + 130 * beton)) if beton else ((x - 20, x + 20), (x - 65, x + 65)); u = z - 16 - kaki + 5
    with v.K.lapis("GARIS POTONG"), v.K.tag("railing"): v.kotak(min(t), z, max(t), atas, G["lihat"], isi="#fff"); v.kotak(min(p), z - 16, max(p), z, G["bantu"], isi="#444")
    if not beton: return S.besi(v, [(x - 45, z - 16), (x - 45, u), (x + 45, u), (x + 45, z - 16)], 10)
    for s in baris: S.besi(v, [(x + s * beton, z - 16), (x + s * beton, u)], 10); S.besi_titik(v, [(x + s * beton, u)], 10)


def detail_tangga():
    L = Lembar("AR-1002", "BESI DAN SAMBUNGAN TANGGA", "1:10", "detail+tangga+str_detail", KOP); r = TG.t; q = S.kotak4; m = TG.muka; c9 = TG.cor(9)
    # =========================================================== 1. kaki tangga
    v = Pandang(L, 55, 70, 10, naik=True); X, Y = v.X, v.Y; a_, b_, za, zb = -330, 640, -480, 540
    with v.jendela(a_, za, b_, zb):
        S.tanah(v, [q(a_, za, b_, -300)]); S.lapis_bawah(v, a_, b_, -150, [(50, "lantai kerja"), (100, "pasir")]); S.lapis_bawah(v, -110, 390, -350, [(50, "lantai kerja")]); S.beton(v, [q(a_ - 50, -150, b_ + 50, -50), q(-60, -350, 340, -50)])
        S.beton(v, [TG.bentuk]); S.sambungan_cor(v, 0, -50, TG.kaki, -50); S.lantai_potong(v, a_, 0, -50, 0); S.lantai_potong(v, TG.kaki + 20, b_, -50, 0)
        TG.bahan_jadi(v); B = besi_tangga(v); S.besi(v, [(a_, -80), (b_, -80)], 8); S.besi(v, [(a_, -122), (b_, -122)], 8); S.besi_titik(v, [(x, z) for x in (-280, -120, 420, 580) for z in (-90, -112)], 8); pelat_tanam(v, 110, TG.cor(1), zb + 20)
    S.garis_putus(L, X(a_), Y(80), X(a_), Y(za)); S.garis_putus(L, X(b_), Y(zb), X(b_), Y(150)); S.garis_putus(L, X(b_), Y(60), X(b_), Y(za))
    for no, a, b, dx, dy, lg in ((1, 131, -200, -20, -3, ()), (2, 24, -170, -14, 7, ()), (3, *TG.sejajar(520, 42), 9, 7, ()), (5, *B["pembagi"][1], 13, 5, ()), (6, 300, 200, -9, -13, ()), (9, 287, -297, 13, 3, ()), (10, 300, -230, 15, 1, ())): S.kode_besi(v, a, b, no, dx, dy, lg)
    S.nomor_anak(v, 192, r, 1, "+0.183", dy=-7); S.nomor_anak(v, 455, 2 * r, 2, "+0.367", dy=-7); v.ukur_v([-50, TG.cor(1), TG.cor(2)], X(-160)); v.ukur_h([-60, 340], Y(-445)); v.ukur_v([-350, -50, 0], X(a_) - 4)
    S.kolom_tunjuk(L, X(b_) + 9, [(X(a), Y(b), t) for a, b, t in ((400, 2 * r - 8, ["GRANIT 20, PEREKAT 10"]), (262, 250, ["TEGAKAN KERAMIK 8 MM"]), (600, 330, ["BETON TANGGA, SEKALI COR"]), (*TG.sejajar(620, 2), ["SISI BAWAH DIACI"]), (560, -100, ["PLAT 100, SUDAH DICOR DULUAN"]), (500, -240, ["PASIR PADAT"]), (330, -375, ["LANTAI KERJA 50"]))], atas=16, bawah=122, tepi=X(b_) + 3, h=H["ukuran"])
    S.tunjuk(L, X(560), Y(-4), X(b_) + 9, Y(18), ["LANTAI JADI ±0.000"], belok=X(b_) + 3, h=H["ukuran"]); S.tunjuk(L, X(155), Y(-50), X(b_) + 9, Y(-26), ["SAMBUNGAN COR, DIKASARKAN"], belok=X(270), h=H["ukuran"])
    S.tunjuk(L, X(55), Y(TG.cor(1) - 5), X(38), Y(425), ["PELAT TANAM", "130X130X16,", "2 STEK U D10"], sisi="kiri", belok=X(55), h=H["ukuran"])
    judul_detail(L, 20, 134, "KAKI TANGGA", 10, "1")
    # =========================================================== 2. bordes dan baloknya
    v = Pandang(L, 2, 224, 10, naik=True); X, Y = v.X, v.Y; a_, b_, za, zb = 1850, 3230, 1062, 2060
    with v.jendela(a_, za, b_, zb):
        S.dinding_potong(v, m, 900, m + 150, c9 - 300); S.beton(v, [TG.bentuk]); S.dinding_potong(v, m, c9, m + 150, 2300); TG.bahan_jadi(v); B = besi_tangga(v)
        with L.lapis("GARIS POTONG"), L.tag("bahan jadi"): v.kotak(m - 12, 1650, m, 1750, G["lihat"], isi="#fff")
        pelat_tanam(v, 2270, c9, zb + 20)
    S.garis_putus(L, X(a_), Y(1470), X(a_), Y(za)); S.garis_putus(L, X(m - 60), Y(zb), X(m + 210), Y(zb)); S.garis_putus(L, X(m - 60), Y(za), X(m + 210), Y(za))
    for no, a, b, dx, dy, lg in ((3, 2700, c9 - 30, 3, -14, ()), (3, *TG.sejajar(2200, 42), 6, 10, ()), (4, 2560, c9 - 90, 6, 14, ()), (5, *[p for p in B["pembagi"] if 2400 < p[0] < 2900 and p[1] < 1560][0], 7, 12, ()), (7, m + 54.5, c9 - 245.5, -12.7, 7.6, ()), (8, m + 40, c9 - 200, -14.5, 0, ())): S.kode_besi(v, a, b, no, dx, dy, lg)
    S.nomor_anak(v, 2075, 8 * r, 8, "+1.467", dy=-7); S.ruang(v, 2620, 1900, "BORDES", 1.65, 1.62, kecil=True)
    v.ukur_h([2160, m, m + 150], Y(za) + 5.4); v.ukur_v([c9 - 300, c9 - 120, c9, 1650], X(m + 150) + 8, X(m + 150) + 1)
    tk, bl = X(m + 150) + 17, X(m + 150) + 5
    for a, b, dy, t in ((m + 90, 1960, 0, ["HEBEL 100, PLESTER 25"]), (m - 6, 1715, -2.2, ["PLINT GRANIT 100"]), (2900, 1645, -4.6, ["GRANIT 20, PEREKAT 10"]), (2820, c9 - 118, -.6, ["PLAT BORDES 120"]), (m + 135, c9 - 155, 2.4, ["BALOK BORDES B3 150X300,", "DICOR BERSAMA TANGGA"]), (m + 90, 1250, 0, ["HEBEL RAPAT", "KE BAWAH BALOK"])):
        S.tunjuk(L, X(a), Y(b), tk, Y(b) + dy, t, belok=bl, h=H["ukuran"])
    judul_detail(L, 190, 134, "BORDES DAN BALOKNYA", 10, "2")
    # =========================================================== 3. ujung atas jalur 2 ke lantai 2. x = jarak dari tepi Lantai 2, turun ke kanan. Irisannya lewat as tiang railing
    v = Pandang(L, 54, 496, 10, naik=True); X, Y = v.X, v.Y; a_, b_, za, zb = -330, 560, 2660, 3460; cs, sn = math.cos(TG.sudut), math.sin(TG.sudut); alas = lambda x, d=0: 1650 - 30 - TG.off + (2160 - x) / 270 * r + d / cs
    P = [(1000, alas(1000)), (0, alas(0)), (0, 3250)]
    for i in range(17, 13, -1): P += [((18 - i) * 270 - 270, i * r - 30), ((18 - i) * 270, i * r - 30)]
    with v.jendela(a_, za, b_, zb):
        S.beton(v, [P, q(a_ - 60, 3130, 0, 3250), q(-150, 2900, 0, 3250)]); S.lantai_potong(v, a_, 12, 3250, 3300)
        with L.lapis("GARIS POTONG"), L.tag("bahan jadi"):
            v.kotak(-120, 3280, 47, 3300, G["sedang"], isi="#e6e6e6")
            for i in range(17, 14, -1): x = (17 - i) * 270; z = i * r - 30; v.kotak(x, z + 10, x + 15, (z + r + 10) if i < 17 else 3280, G["sedang"], isi="#fff"); v.kotak(x + 15, z + 10, x + 270 + 47, z + 30, G["lihat"], isi="#e6e6e6")
        rangka_plafon(v, a_, -150, 2700, (-171,), ())
        with L.lapis("GARIS POTONG"), L.tag("papan plafon"): v.kotak(-150, 2700, -141, 2900, G["lihat"], isi="#fff")
        A = [(-460, 3220), (-66, 3220), (-66, alas(-66, 90)), (480, alas(480, 90))]; xb = 2160 - (1530 - alas(2160, 30)) / r * 270; D = [(-96, 3180), (-96, alas(-96, 30)), (xb, 1530), (m + 70, 1530), (m + 70, 1390)]; E = [(m + 84, 1400), (m + 84, 1590), (2080, 1590)]; S.besi(v, A, 10); S.besi(v, D, 10); S.besi(v, [(a_, 3160), (-60, 3160)], 10); S.besi_titik(v, [(-240, z) for z in (3210, 3170)] + [(x, alas(x, 39)) for x in (90, 256, 422, 588)] + [(x, alas(x, 81)) for x in (90, 256, 422)], 8)
        for i in (17, 16, 15): x = (17 - i) * 270; S.besi(v, [(x + 240, i * r - r - 85), (x + 240, i * r - 60), (x - 25 if i < 17 else x + 10, i * r - 60)], 8); S.besi_titik(v, [(x + 231, i * r - 69)], 8)
        besi_balok(v, -150, 2900, 0, 3250)      # tiap tekukan sengkang melingkari besi, jadi yang pindah steknya: baris 75 lewat di tengah dua besi atas, bersih 9 kiri kanan. Kakinya 200 supaya kuat cabutnya 22 kN, tariknya 19 kN
        pelat_tanam(v, 0, 3250, zb + 20, kaki=200, beton=-1, baris=(35, 75)); pelat_tanam(v, 430, 16 * r - 30, zb + 20)
    S.garis_putus(L, X(a_), Y(3360), X(a_), Y(2640)); S.garis_putus(L, X(b_), Y(2990), X(b_), Y(za)); S.garis_putus(L, X(392), Y(za), X(b_ + 20), Y(za))
    for no, a, b, dx, dy, lg in ((11, -200, 3220, 6, -13.2, ()), (12, 330, alas(330, 30), -5, 12, ()), (5, 256, alas(256, 39), -9, 7.4, ()), (6, 510, 16 * r - 100, 9, -12, ()), (13, -95.5, 2954.5, -10.6, 4.6, ()), (14, -110, 3040, -11.5, -1, ())): S.kode_besi(v, a, b, no, dx, dy, lg)
    S.nomor_anak(v, 150, 17 * r, 17, "+3.117", dy=-6.4); S.nomor_anak(v, 335, 16 * r, 16, "+2.933", dy=-7); S.ruang(v, -232, 3410, "LANTAI 2", 3.3, 3.25, kecil=True); v.ukur_v([2900, 3250, 3300], X(a_) - 4)
    S.kolom_tunjuk(L, X(b_) + 9, [(X(a), Y(b), t) for a, b, t in ((20, 3290, ["GRANIT HIDUNG DI TEPI LANTAI 2"]), (-8, 3242, ["PELAT TANAM, STEK 35 DAN 75", "DARI TEPI, KAKI 200"]), (-4, 3205, ["TANJAKAN COR TERAKHIR 163"]), (250, 17 * r - 14, ["GRANIT 20, PEREKAT 10"]), (425, 15.4 * r, ["BETON TANGGA, SEKALI COR"]), (300, alas(300, 1), ["SISI BAWAH DIACI"]), (-10, 2915, ["BALOK LANTAI 2, B2 150X350"]), (-300, 2704, ["PLAFON GYPSUM, TEPI DI BALOK"]))], atas=150, bawah=234, tepi=X(b_) + 3, h=H["ukuran"])
    judul_detail(L, 20, 242, "UJUNG ATAS KE LANTAI 2", 10, "3")
    # =========================================================== 4. pangkal jalur 2 di bordes, sama-sama lewat as tiang railing. Tengah bordesnya dipotong supaya baloknya ikut kelihatan
    R4 = [(1500, alas(1500)), (2160 - (1500 - alas(2160)) / r * 270, 1500), (m, 1500), (m, c9 - 300), (m + 150, c9 - 300), (m + 150, c9), (2160, c9), (2160, 10 * r - 30), (1890, 10 * r - 30), (1890, 11 * r - 30), (1620, 11 * r - 30), (1620, 12 * r - 30), (1500, 12 * r - 30)]; za, zb = 1290, 2060
    for xo, a_, b_ in ((-25, 1830, 2350), (-82.5, 2960, 3170)):
        v = Pandang(L, xo, 356, 10, naik=True); X, Y = v.X, v.Y
        with v.jendela(a_, za, b_, zb):
            S.dinding_potong(v, m, 900, m + 150, c9 - 300); S.beton(v, [R4], [q(0, 0, a_ - 10, 9000), q(b_ + 10, 0, 9000, 9000)]); S.dinding_potong(v, m, c9, m + 150, 2300)
            with L.lapis("GARIS POTONG"), L.tag("bahan jadi"):
                v.kotak(2175, 1630, m, 1650, G["lihat"], isi="#e6e6e6"); v.kotak(m - 12, 1650, m, 1750, G["lihat"], isi="#fff")
                for i in (9, 10, 11): x = (17 - i) * 270; z = i * r - 30; v.kotak(x, z + 10, x + 15, z + r + 10, G["sedang"], isi="#fff"); i > 9 and v.kotak(x + 15, z + 10, x + 317, z + 30, G["lihat"], isi="#e6e6e6")
            S.besi(v, D, 10); S.besi(v, E, 10); S.besi_titik(v, [(x, alas(x, 39)) for x in (1916, 2082)] + [(2200, z) for z in (1539, 1581)], 8)
            for i in (11, 10): x = (17 - i) * 270; S.besi(v, [(x + 240, i * r - r - 85), (x + 240, i * r - 60), (x - 25, i * r - 60)], 8); S.besi_titik(v, [(x + 231, i * r - 69)], 8)
            besi_balok(v, m, c9 - 300, m + 150, c9); pelat_tanam(v, 2050, 10 * r - 30, zb + 20); pelat_tanam(v, 2270, c9, zb + 20, kaki=75)
        if b_ == 2350:
            S.garis_putus(L, X(a_), Y(zb), X(a_), Y(1660)); S.garis_putus(L, X(b_), Y(1680), X(b_), Y(1470))
            for no, a, b, dx, dy, lg in ((12, 2230, 1530, 3, 9, ()), (5, 2082, alas(2082, 39), -12, 5, ()), (6, 1960, 10 * r - 60, -11, 12, ()), (15, 2325, 1590, 2, -12, ())): S.kode_besi(v, a, b, no, dx, dy, lg)
            S.nomor_anak(v, 1966, 10 * r, 10, "+1.833", dy=-7); S.ruang(v, 2358, 1900, "BORDES", 1.65, 1.62, kecil=True)
        else:
            S.garis_putus(L, X(a_), Y(1680), X(a_), Y(1470)); S.garis_putus(L, X(a_) + 1, Y(zb), X(b_), Y(zb)); S.garis_putus(L, X(a_) + 1, Y(za), X(b_), Y(za))
            for no, a, b, dx, dy, lg in ((7, m + 54.5, c9 - 245.5, -9.7, 6.6, ()), (8, m + 40, c9 - 200, -10.5, -2, ())): S.kode_besi(v, a, b, no, dx, dy, lg)
    with L.lapis("TEKS"): [L.teks(t, 159, 212 + i * 2.7, H["ukuran"], "cl") for i, t in enumerate(("BESI NO 12 MENERUS", "SAMPAI BALOK BORDES B3,", "LALU KAIT 140"))]
    judul_detail(L, 158, 242, "PANGKAL JALUR 2 DI BORDES", 10, "4")
    # =========================================================== jadwal besi
    kk = lambda x0, z0, x1, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)]; B = TG.besi()
    n = "7, TIAP 130"      # selebar jalur 840: 6 jarak x 130 + selimut 30 di kiri dan kanan
    S.tabel_besi(L, 238, 146, [("1", B["stek bawah"], "D10", n, "STEK BAWAH KAKI TANGGA"), ("2", B["stek atas"], "D10", n, "STEK ATAS KAKI TANGGA"), ("3", B["tangga"], "D10", n, "BAWAH JALUR 1,\nLANJUT KE ATAS BORDES"), ("4", B["bordes"], "D10", n, "BAWAH BORDES,\nTURUN KE ATAS JALUR 1"), ("5", None, "Ø8", "TIAP 200", "PEMBAGI, SELEBAR TANGGA"), ("6", B["anak"][0], "Ø8", "5 TIAP INJAKAN", "ANAK TANGGA"), ("7", None, "4 D13", "2 ATAS, 2 BAWAH", "BALOK BORDES B3"), ("8", kk(m + 40, c9 - 260, m + 110, c9 - 40), "Ø8", "TIAP 150", "SENGKANG BALOK B3"), ("9", None, "6 D13", "3 ATAS, 3 BAWAH", "SLOOF KAKI TANGGA"), ("10", kk(-20, -310, 300, -90), "Ø8", "TIAP 150", "SENGKANG SLOOF KAKI"), ("11", A, "D10", n, "ATAS PLAT LANTAI 2,\nTURUN KE JALUR 2"), ("12", D, "D10", n, "BAWAH JALUR 2, MENERUS\nSAMPAI BALOK BORDES B3"), ("13", None, "4 D13", "2 ATAS, 2 BAWAH", "BALOK LANTAI 2, B2"), ("14", kk(-110, 2940, -40, 3210), "Ø8", "TIAP 150", "SENGKANG BALOK B2"), ("15", E, "D10", n, "ATAS BORDES DI JALUR 2")], w=(7, 37, 12, 21, 15, 36), t=7.9)
    S.key_plan(L, 18, 250, DINDING, KOLOM, sorot=[LETAK_TANGGA], skala=290)
    as4, asd = lambda *W: ", ".join(ribu(1875 - w) for w in W) + " DARI AS 4", lambda *R: ", ".join(ribu(3075 - a) for a in R) + " DARI AS D"; (n1, w1, R1), (n2, w2, R2), (n3, w3, R3), (n4, w4, R4_) = TIANG
    S.tabel(L, 45, 250, [("DERET TIANG RAILING", 30.5), ("SISI LUAR PELAT", 19), ("TENGAH PELAT = AS TIANG", 46.5), ("JUMLAH", 10)], [(n1, as4(w1 - 20), asd(*R1), str(len(R1))), (n2, as4(w2 + 20), asd(*R2), str(len(R2))), (n3, as4(w3 - 20), asd(*R3[:-1]), str(len(R3) - 1)), ("LANTAI 2, UJUNG LUBANG", asd(R3[-1] + 20), as4(w4, w3), "2"), (n4, as4(w4 + 20), asd(*R4_[1:]), str(len(R4_) - 1))], judul_="LETAK PELAT TANAM, SISI LUARNYA RATA TEPI BETON")
    S.catatan(L, 154, 250, "CATATAN", ["NO 3 NAIK TERUS KE SISI ATAS BORDES. KALAU MENEKUK DI SISI BAWAH, BETONNYA LEPAS. NO 12 BOLEH, SUDUTNYA KE LUAR.", "STEK DIPASANG WAKTU COR SLOOF. LEWATAN MINIMAL 450.", "SELIMUT BETON 40 DI BALOK DAN SLOOF, 25 DI PLAT DAN TANGGA. ANGKA PROYEK IKUT LEMBAR STRUKTUR.", "KERIKIL PALING BESAR 20, CELAH BESI PALING SEMPIT 28.", "PELAT TANAM LIHAT AR-1003. KAKI STEK 120, DI PLAT BORDES 75.", "BESI PLAT DAN TANGGA YANG KENA STEK DIGESER, TIDAK DIPOTONG. DI ATAS BALOK B2 BESINYA TETAP, STEKNYA YANG PINDAH: BARIS 35 DAN 75 DARI TEPI, KAKI 200. DI SUDUT LUBANG GESER 5 LAGI."], 82); return L


def injakan():
    L = Lembar("AR-1003", "INJAKAN DAN RAILING TANGGA", "1:5, 1:20", "detail+tangga", KOP); r = TG.t; q = S.kotak4; ts = TG.jadi
    # =========================================================== 1. injakan 1:5
    v = Pandang(L, 40, 50, 5, naik=True); X, Y = v.X, v.Y
    with v.jendela(-100, -262, 400, 125):
        S.beton(v, [[(-160, -500), (-160, -r - ts), (0, -r - ts), (0, -ts), (270, -ts), (270, r - ts), (500, r - ts), (500, -500)]])
        with L.lapis("HATCH"), L.tag("perekat"):
            for k in (q(-7, -ts, 255, -20), q(-160, -r - ts, -7, -r - 20), q(-7, -r - 20, 0, -ts), q(263, -20, 270, r - ts)): v.kotak(*k[0], *k[2], G["arsir"], isi=W["screed"]); S.arsir_bahan(v, [k], "screed")
        g = lambda x0, x1, z: [(x1, z - 20), (x1, z), (x0 + 10, z), (x0 + 4, z - 3), (x0, z - 10), (x0 + 4, z - 17), (x0 + 10, z - 20)]
        with L.lapis("GARIS POTONG"), L.tag("bahan jadi"):
            v.poli(g(-47, 255, 0), G["kusen"], isi="#e2e2e2"); v.poli(g(-317, -15, -r), G["kusen"], isi="#e2e2e2"); v.kotak(-15, -r, -7, -20, G["lihat"], isi="#fff"); v.kotak(255, 0, 263, r - 20, G["lihat"], isi="#fff")
            for x in (-32, -22): v.kotak(x, -3, x + 4, .6, None, isi="#222")
            for x, z in ((-15, -r), (255, 0)): v.poli([(x, z), (x - 5, z), (x, z + 5)], None, isi="#555")
            v.kotak(-41, -29, -19, -20, G["bantu"], isi="#fff"); v.kotak(-39, -29, -21, -25, None, isi=W["led"])
        S.besi(v, [(30, -400), (30, -62), (330, -62)], 8); S.besi_titik(v, [(39, -71)], 8); S.besi(v, [(300, -90), (300, r - 62), (500, r - 62)], 8); S.besi_titik(v, [(309, r - 71)], 8)
    S.garis_putus(L, X(-100), Y(-120), X(-100), Y(-262)); S.garis_putus(L, X(400), Y(125), X(400), Y(-262)); S.garis_putus(L, X(-60), Y(-262), X(360), Y(-262))
    v.ukur_h([-47, -15, 255], Y(0) - 8, Y(0) - 1); v.ukur_v([-r, 0], X(-100) - 2.6, X(-100) + 2); S.nomor_anak(v, 130, 0, "4", "+0.733", dy=-4.7)
    S.kolom_tunjuk(L, X(400) + 8, [(X(a), Y(b), t) for a, b, t in ((259, 95, ["TEGAKAN KERAMIK 8 MM"]), (190, -8, ["GRANIT 20, HIDUNG BULAT"]), (-28, -1, ["DUA ALUR ANTI LICIN 4X3"]), (150, -25, ["PEREKAT 10, PENUH"]), (-30, -27, ["LED DI PROFIL ALUMINIUM, MASUK KE BALIK HIDUNG"]), (330, -62, ["BESI ANAK TANGGA Ø8"]), (200, -170, ["BETON TANGGA"]), (-12, -r + 3, ["SEALANT DI SUDUT"]))], atas=22, bawah=106, tepi=X(400) + 2, h=H["ukuran"])
    judul_detail(L, 20, 116, "INJAKAN", 5, "1")
    # =========================================================== 2. dudukan tiang 1:5, dipotong melintang tangga. x = jarak dari tepi beton, sisi luar tiang dan pelat rata tepi itu
    v = Pandang(L, 40, 186, 5, naik=True); X, Y = v.X, v.Y; zs = -ts - 16 - 120
    with v.jendela(-60, -215, 250, 265):
        S.beton(v, [q(0, -400, 400, -ts)])
        with L.lapis("HATCH"), L.tag("perekat"): v.kotak(42, -ts, 400, -20, G["arsir"], isi=W["screed"]); S.arsir_bahan(v, [q(42, -ts, 400, -20)], "screed")
        with L.lapis("GARIS POTONG"), L.tag("bahan jadi"): v.kotak(42, -20, 400, 0, G["kusen"], isi="#e2e2e2")
        S.besi(v, [(30, -69), (400, -69)], 8); S.besi_titik(v, [(65, -60), (225, -60)], 8); pelat_tanam(v, 0, -ts, 400, beton=1)
        with L.lapis("GARIS POTONG"), L.tag("railing"):
            v.kotak(3, -ts, 37, 400, G["arsir"]); v.poli([(40, -ts), (46, -ts), (40, -ts + 6)], None, isi="#222"); v.poli([(0, -ts + 5), (-3, -ts), (0, -ts - 5)], None, isi="#222")
            [v.garis(0, z, 40, z, G["bantu"], pola="putus") for z in (REL_DATAR, REL_DATAR + 20)]      # rel bawah di belakang tiang
    S.garis_putus(L, X(250), Y(20), X(250), Y(-215)); S.garis_putus(L, X(-25), Y(265), X(65), Y(265)); S.garis_putus(L, X(-25), Y(-215), X(240), Y(-215)); v.ukur_v([zs, -ts - 16, -ts, 0, REL_DATAR], X(0) - 7, X(0) - 1)
    S.kolom_tunjuk(L, X(250) + 6, [(X(a), Y(b), t) for a, b, t in ((38.5, 215, ["TIANG HOLLOW 40X40X3,", "SISI LUARNYA RATA TEPI BETON"]), (30, REL_DATAR + 10, ["REL BAWAH HOLLOW 20X40X1,8,", "CELAH %d DI BORDES DAN LANTAI 2" % REL_DATAR]), (150, -8, ["GRANIT DICOAK PAS TIANG,", "TERBUKA KE TEPI, SEALANT"]), (42, -ts + 2, ["LAS KELILING 5, SISI LUAR LAS RATA"]), (122, -ts - 8, ["PELAT TANAM 130X130X16, RATA MUKA", "BETON, DICOR BERSAMA TANGGA"]), (95, -125, ["2 STEK U D10, LAS PENUH. KAKI 120,", "DI PLAT BORDES 75, DI BALOK B2 200"]), (200, -190, ["BETON TANGGA"]))], atas=142, bawah=231, tepi=X(250) + 1.5, h=H["ukuran"])
    judul_detail(L, 20, 242, "DUDUKAN TIANG", 5, "2")
    v = Pandang(L, 147, 213, 5); X, Y = v.X, v.Y
    with L.lapis("GARIS POTONG"), L.tag("railing"):
        v.kotak(0, -65, 130, 65, G["kusen"], isi="#e6e6e6"); v.kotak(0, -20, 40, 20, G["kusen"], isi="#fff"); v.kotak(3, -17, 37, 17, G["arsir"]); v.garis(0, -85, 0, 85, G["potong"])
    with L.lapis("BESI"), L.tag("besi"): [v.garis(a, -45, a, 45, G["lihat"], c=W["besi"], pola="putus") for a in (35, 95)]; [v.bulat(a, b, 5, None, isi=W["besi"]) for a in (35, 95) for b in (-45, 45)]
    v.ukur_h([0, 40, 130], Y(-85) - 2.4, Y(-65) - 1); v.ukur_h([0, 35, 95, 130], Y(85) + 2.4, Y(65) + 1); v.ukur_v([-65, -45, 45, 65], X(130) + 4, X(130) + 1)
    with L.lapis("TEKS"): L.teks("PELAT TANAM DARI ATAS", X(65), Y(85) + 6, H["ukuran"], "cc", b=True); L.teks("DI BALOK B2 BARISNYA 35 DAN 75", X(65), Y(85) + 9, H["ukuran"], "cc"); L.teks("TEPI BETON", X(0) - 1.8, Y(0), H["ukuran"], "cc", rot=90)
    # =========================================================== 3. tiang terakhir 1:5, dipotong sejajar railing lewat as tiangnya. x = 0 di muka dinding as D, z = 0 di lantai jadi bordes. Badan railingnya dilompati, jadi dua pandang: v bawah, u atas
    v, u = Pandang(L, 237, 224, 5, naik=True), Pandang(L, 237, 364.4, 5, naik=True); X, Y, U = v.X, v.Y, u.Y; ak = TIANG[0][2][-1] - TG.muka; jr = ak - (TIANG[0][2][-1] - TIANG[0][2][-2]) / 8
    with v.jendela(-175, -205, 165, 112):
        S.beton(v, [[(-400, -ts), (150, -ts), (150, -ts - 300), (0, -ts - 300), (0, -ts - 120), (-400, -ts - 120)]]); S.dinding_potong(v, 0, -ts, 150, 400); besi_balok(v, 0, -ts - 300, 150, -ts)
        S.besi(v, [(-400, -60), (84, -60), (84, -260)], 10); S.besi(v, [(-400, -120), (70, -120), (70, -260)], 10); S.besi_titik(v, [(-135, z) for z in (-70, -110)], 8)
        for a, b in ((-400, ak - 22), (ak + 22, 0)):
            with L.lapis("HATCH"), L.tag("perekat"): v.kotak(a, -ts, b, -20, G["arsir"], isi=W["screed"]); S.arsir_bahan(v, [q(a, -ts, b, -20)], "screed")
            with L.lapis("GARIS POTONG"), L.tag("bahan jadi"): v.kotak(a, -20, b, 0, G["kusen"], isi="#e2e2e2")
        with L.lapis("GARIS POTONG"), L.tag("bahan jadi"): v.kotak(-12, 0, 0, 100, G["kusen"], isi="#e2e2e2")
        pelat_tanam(v, ak, -ts, 400, kaki=75)
        with L.lapis("GARIS POTONG"), L.tag("railing"):
            v.kotak(ak - 17, -ts, ak + 17, 400, G["arsir"]); [v.poli([(ak + s_ * 20, -ts), (ak + s_ * 26, -ts), (ak + s_ * 20, -ts + 6)], None, isi="#222") for s_ in (-1, 1)]
            for a, b in ((-400, ak - 20), (ak + 20, -22)): v.kotak(a, REL_DATAR, b, REL_DATAR + 20, G["lihat"], isi="#fff")
            v.kotak(jr - 6, REL_DATAR + 20, jr + 6, 400, G["lihat"], isi="#fff")
    with u.jendela(-175, 832, 165, 925):
        S.dinding_potong(u, 0, 600, 150, 1200)
        with L.lapis("GARIS POTONG"), L.tag("railing"):
            u.kotak(ak - 20, 600, ak + 20, 870, G["lihat"], isi="#fff"); u.kotak(ak - 17, 600, ak + 17, 870, G["arsir"]); u.kotak(jr - 6, 600, jr + 6, 870, G["lihat"], isi="#fff")
            u.kotak(-400, 870, -13, 910, G["kusen"], isi="#fff"); u.kotak(-400, 871.8, -13, 908.2, G["arsir"]); u.kotak(-13, 870, -10, 910, None, isi="#222")
    S.garis_putus(L, X(-175), Y(112), X(-175), Y(-160)); S.garis_putus(L, X(-12), Y(-205), X(165), Y(-205)); S.garis_putus(L, X(-168), Y(112), X(165), Y(112)); S.garis_putus(L, X(-168), U(832), X(165), U(832)); S.garis_putus(L, X(-175), U(920), X(-175), U(845)); S.garis_putus(L, X(-12), U(925), X(165), U(925))
    v.ukur_h([-130, ak, 0], Y(-150) + 6.5, Y(-150) + 1); v.ukur_h([-10, 0], U(841), U(868)); v.ukur_v([-150, -ts, 0, REL_DATAR], X(-175) - 4, X(-175) - 1)
    S.kolom_tunjuk(L, X(165) + 6, [(X(-11.5), U(900), ["UJUNG PEGANGAN DITUTUP PELAT 40X40X3, LAS RATA"]), (X(-120), U(880), ["PEGANGAN HOLLOW 40X40X1,8, BERHENTI 10 DARI MUKA DINDING"]), (X(90), U(852), ["DINDING HEBEL, TIDAK ADA YANG DIBOR"]), (X(-30), Y(90), ["REL BAWAH HOLLOW 20X40X1,8, BERHENTI 10 DARI PLINT"]), (X(-6), Y(62), ["PLINT GRANIT 100"]), (X(-62), Y(36), ["TIANG HOLLOW 40X40X3, AS 65 DARI MUKA DINDING"]), (X(-28), Y(-9), ["GRANIT DAN PEREKAT DICOAK PAS TIANG"]), (X(-8), Y(-38), ["PELAT TANAM 130X130X16, PAS SAMPAI MUKA DINDING"]), (X(-20), Y(-96), ["2 STEK U D10 LEBAR 90, KAKI 75"]), (X(135), Y(-140), ["BALOK BORDES B3 150X300, BESINYA DI AR-1002"])], atas=180, bawah=246, tepi=X(165) + 1.5, h=H["ukuran"])
    judul_detail(L, 190, 275, "TIANG TERAKHIR DI DINDING", 5, "3")
    # =========================================================== tampak railing 1:20
    v = Pandang(L, 206, 158, 20, naik=True); X, Y = v.X, v.Y; m = TG.muka
    with v.jendela(m - 10, 9 * r - 330, m + 160, 2660): S.dinding_potong(v, m, 0, m + 150, 3300)
    with v.jendela(-200, -50, m, 2660):
        with L.lapis("GARIS POTONG"), L.tag("tangga"):
            v.poli([(-400, 0), (-15, 0)] + [p for i in range(1, 9) for p in ((i * 270 - 285, i * r - 20), (i * 270 - 317, i * r - 20), (i * 270 - 317, i * r), (i * 270 - 15, i * r))] + [(2145, 9 * r - 20), (2113, 9 * r - 20), (2113, 9 * r), (m, 9 * r)], G["lihat"], tutup=False); v.garis(*TG.sejajar(TG.kaki, 0), TG.lipat, TG.cor(9) - 120, G["lihat"]); v.garis(TG.lipat, TG.cor(9) - 120, m, TG.cor(9) - 120, G["lihat"])
        with L.lapis("GARIS POTONG"), L.tag("railing"):
            for x in [x for x in range(200, 2230, 90)]:
                if min(abs(x - ((i - 1) * 270 + 110)) for i in (1, 3, 5, 7, 9)) > 30: v.kotak(x - 6, z_rel(x, REL_MIRING + 20), x + 6, z_rel(x, 870), G["bantu"], isi="#fff")
            e0, e1 = TIANG[0][2][-2:]
            for x in [e0 + (e1 - e0) / 8 * k for k in range(1, 8)]: v.kotak(x - 6, 9 * r + REL_DATAR + 20, x + 6, 9 * r + 870, G["bantu"], isi="#fff")
            v.poli([(90, z_rel(90, REL_MIRING)), (2250, z_rel(2250, REL_MIRING)), (2250, z_rel(2250, REL_MIRING + 20)), (90, z_rel(90, REL_MIRING + 20))], G["lihat"], isi="#fff"); v.kotak(2290, 9 * r + REL_DATAR, m - 22, 9 * r + REL_DATAR + 20, G["lihat"], isi="#fff")      # rel di antara tiang, jadi tiangnya digambar sesudahnya
            for a in TIANG[0][2]: z = min(z_rel(a, 0), 9 * r) - ts; v.kotak(a - 65, z - 16, a + 65, z, G["bantu"], isi="#999"); v.kotak(a - 20, z, a + 20, z + 915, G["lihat"], isi="#fff")      # sisi luar tiang dan pelat rata sisi tangga, jadi kelihatan
            v.poli([(90, z_rel(90, 870)), (2270, 9 * r + 870), (m - 10, 9 * r + 870), (m - 10, 9 * r + 910), (2260, 9 * r + 910), (90, z_rel(90, 910))], G["lihat"], isi="#fff")
        with L.lapis("GARIS POTONG"), L.tag("bahan jadi"): v.kotak(m - 12, 9 * r, m, 9 * r + 100, G["bantu"], isi="#fff")
    [S.garis_putus(L, X(m) - 2, Y(z), X(m + 150) + 2, Y(z)) for z in (2660, 9 * r - 330)]; v.ukur_h([*TIANG[0][2], m], Y(0) + 7); v.ukur_v([r, r + 910], X(-60), X(60)); S.as_grid(v, [(m + 75, "D")], [], kiri=False, ujung=(X(0), Y(2660), X(m), Y(9 * r - 330)), jarak=(6, 0), r=3.2)
    S.tunjuk(L, X(1460), Y(z_rel(1460, 500)), X(1050), Y(2350), ["JERUJI TIAP 90, CELAH 78", "SUPAYA KEPALA ANAK TIDAK MASUK"], sisi="kiri", belok=X(1300)); S.tunjuk(L, X(1000), Y(z_rel(1000, 890)), X(900), Y(1990), ["PEGANGAN MENERUS, SAMBUNGAN RATA"], sisi="kiri", belok=X(1000))
    S.tanda_detail(v, 1100, 4 * r + 130, 1290, 5 * r + 220, "2", "AR-1003", titik=(X(1750), Y(700))); S.tanda_detail(v, 700, 3 * r + 60, 930, 4 * r + 50, "1", "AR-1003", titik=(X(1370), Y(430)))
    S.tunjuk(L, X(2640), Y(9 * r + 40), X(2290), Y(1210), ["CELAH DI BAWAH REL %d DI BORDES" % REL_DATAR, "DAN LANTAI 2"], belok=X(2230), h=H["ukuran"]); S.tunjuk(L, X(2035), Y(8 * r + 62), X(2290), Y(1010), ["CELAH DI ANAK TANGGA %d DI AS TIANG," % REL_MIRING, "BOLA 150 TIDAK LEWAT"], belok=X(2200), h=H["ukuran"]); S.tanda_detail(v, e1 - 125, 9 * r - 215, m + 165, 9 * r + 950, "3", "AR-1003", titik=(X(2550), Y(2850)))
    S.judul(L, 196, 173, "TAMPAK RAILING", 20)
    # =========================================================== tabel
    y = S.tabel(L, 20, 251, [("BAGIAN", 22), ("BAHAN", 64), ("CATATAN", 64)], [("TIANG", "HOLLOW 40X40X3, TIAP DUA INJAKAN, TERAKHIR DI DINDING", "TEGAK LURUS, LAS KELILING 5 KE PELAT TANAM"), ("PELAT TANAM", "130X130X16, 2 STEK U D10 LEBAR 90", "%d BUAH, 6 DI BALOK B2. LETAKNYA DI AR-1002" % sum(len(R) for _, _, R in TIANG)), ("PEGANGAN", "HOLLOW 40X40X1,8, UJUNGNYA DITUTUP PELAT 40X40X3", "TINGGI 910 DARI INJAKAN, SAMA DI BORDES"), ("REL BAWAH", "HOLLOW 20X40X1,8", "UJUNGNYA BERHENTI 10 DARI PLINT"), ("JERUJI", "BESI Ø12 TIAP 90, DI BORDES TIAP 83", "TEGAK, TIDAK ADA YANG BISA DIPANJAT"), ("CAT", "MENI ZINC CHROMATE, DUCO HITAM DOFF", "2 LAPIS, LAS DIDEMPUL DULU")], judul_="BAHAN RAILING")
    S.catatan(L, 276, 251, "CATATAN", ["RAILING DIUKUR LAGI SESUDAH PELAT TANAM TERPASANG, BARU DIPOTONG. TIANG DILAS DULU, GRANIT BELAKANGAN.", "TAMPAK INI RAILING JALUR 1 SISI LUAR. JALUR 2 DAN LANTAI 2 UKURANNYA SAMA, LETAK TIANGNYA DARI AS DI AR-1002.", "UJUNG RAILING LANTAI 2 DI DINDING AS D SAMA DENGAN DETAIL 3, HANYA STEKNYA DI ATAS BALOK B2, LIHAT CATATAN 6 AR-1002.", "LED: 12 V, DRIVER DI KOTAK DI DINDING AS D DI BAWAH BORDES, 300 DARI LANTAI. KABEL LEWAT CELAH PEREKAT.", "BESI TANGGA LIHAT AR-1002."], 90); S.key_plan(L, 150, 128, DINDING, KOLOM, sorot=[LETAK_TANGGA], skala=275); return L


def sanitair():
    """produk yang dipasang: ukuran dari gambar teknis pabrik, titik pipa, dan cara pasangnya"""
    L = Lembar("AR-0804", "PRODUK SANITAIR", "1:20, 1:10, 1:5", "produk", KOP); lh = G["lihat"]; bt = G["bantu"]; put = dict(isi="#fff"); q = S.kotak4
    def titik(v, x, z, sistem, d=60):
        with L.lapis("PIPA"), L.tag("titik pipa"): v.bulat(x, z, d / 2, G["kusen"], c=W[sistem], isi="#fff"); v.bulat(x, z, d / 6, None, isi=W[sistem])
    def dinding(v, z1, x=0, z0=-60, x1=900):
        """dinding dan lantai jadi, dilihat dari samping"""
        with v.jendela(x - 75, z0, x1, z1): S.dinding_potong(v, x - 150, z0 - 300, x, z1 + 300)
        with L.lapis("GARIS POTONG"), L.tag("lantai jadi"): v.garis(x, 0, x1, 0, G["potong"])
    def nama(x, y, kode, t):
        with L.lapis("TEKS"), L.tag("judul produk"): L.bulat(x + 4.6, y, 4.6, lh, isi="#fff"); L.teks(kode, x + 4.6, y, 2.3, "cc", b=True); L.teks(t[0], x + 11, y - 1.9, H["sub"], "cl", b=True); L.teks(t[1], x + 11, y + 1.9, H["ukuran"], "cl")
        L.catat("produk", kode=kode, nama=t[0], sumber=t[2])
    # =========================================================== CL1 kloset duduk 1:20
    nama(18, 18, "CL1", ("KLOSET DUDUK", "TOTO CW422J / SW422JP, 1:20", "toto.co.id")); v = Pandang(L, 30, 42, 20); X, Y = v.X, v.Y
    with v.jendela(-75, -330, 760, 330): S.dinding_denah(v, [dict(kotak=(-150, -900, 0, 900))], [], [])
    S.kloset(v, 0, 0, "kanan", dalam_=672); titik(v, 470, 0, "air_kotor", 110); titik(v, 6, 110, "air_bersih", 36); v.ukur_h([0, 470, 672], Y(-180) - 5, Y(-180) - 1); v.ukur_v([-180, 180], X(672) + 5, X(672) + 1); v.ukur_v([0, 110], X(-75) - 3.4, X(-75))
    v = Pandang(L, 30, 101, 20, naik=True); X, Y = v.X, v.Y; dinding(v, 860, x1=760); S.kloset_samping(v, 0, 0)
    with L.lapis("PIPA"), L.tag("pipa:air_kotor"): v.kotak(470 - 55, -150, 470 + 55, 0, lh, c=W["air_kotor"], isi="#fff"); v.garis(470, -190, 470, 120, bt, c=W["air_kotor"], pola="as")
    titik(v, 6, 150, "air_bersih", 36); v.ukur_v([0, 390, 733], X(760) + 3, X(700) + 1); v.ukur_h([0, 470], Y(-150) + 5, Y(-150) + 1); v.ukur_v([0, 150], X(-75) - 3.4, X(-75))
    v = Pandang(L, 84, 101, 20, naik=True); X, Y = v.X, v.Y
    with L.lapis("GARIS POTONG"), L.tag("lantai jadi"): v.garis(-260, 0, 260, 0, G["potong"])
    S.kloset_depan(v, 0, 0); titik(v, -110, 150, "air_bersih", 36); v.ukur_h([-185, 185], Y(760) - 4, Y(760) - 1); v.ukur_h([-110, 0], Y(0) + 5, Y(0) + 1)
    with L.lapis("AS"): v.garis(0, -60, 0, 800, bt, pola="as")
    # =========================================================== CL2 kloset jongkok 1:20
    nama(110, 18, "CL2", ("KLOSET JONGKOK", "TOTO CE7, 1:20", "toto.co.id")); v = Pandang(L, 122, 42, 20); X, Y = v.X, v.Y
    S.kloset_jongkok(v, 0, 0, "kanan"); v.ukur_h([0, 500], Y(-200) - 5, Y(-200) - 1); v.ukur_v([-200, 200], X(500) + 5, X(500) + 1)
    v = Pandang(L, 122, 86, 20, naik=True); X, Y = v.X, v.Y
    with v.jendela(-160, -560, 740, 60):
        for g in ([(-40, -160), (-40, -60), (36, -60), (60, -90), (102, -160)], q(330, -160, 540, -60)):
            with L.lapis("HATCH"), L.tag("grout"): v.poli(g, bt, isi=W["lantai_kerja"]); S.arsir_bahan(v, [g], "plur")
        S.beton(v, [q(-300, -160, -40, -60), q(540, -160, 900, -60)]); [S.besi(v, [(a_, z), (b_, z)], 10) for a_, b_ in ((-300, -65), (565, 900)) for z in (-86, -134)]; S.kedap_air(v, [(-300, -57), (36, -57)]); S.kedap_air(v, [(337, -57), (900, -57)])
        with L.lapis("HATCH"), L.tag("screed"): S.arsir_bahan(v, [q(-300, -60, -10, -10), q(510, -60, 900, -10)], "screed")
        with L.lapis("GARIS POTONG"), L.tag("bahan jadi"): v.kotak(-300, -10, -4, 0, lh, **put); v.kotak(504, -10, 900, 0, lh, **put)
        with L.lapis("SANITAIR"), L.tag("sanitair:kloset jongkok"):
            v.kurva([(40, 0), (60, -90), (120, -185), (190, -198), (262, -150), (272, -124), (232, -112), (205, -96), (220, -76), (330, -58), (430, -40), (466, 0)], lh, isi="#fff"); v.kbulat(0, 0, 500, 42, 10, lh, **put)
        with L.lapis("PIPA"), L.tag("pipa:air_kotor"): S.pipa_jalur(v, [(268, -140), (330, -190), (330, -520)], 110, "air_kotor")
    S.garis_putus(L, X(-160), Y(30), X(-160), Y(-230)); S.garis_putus(L, X(740), Y(30), X(740), Y(-230)); v.ukur_v([-198, 0, 42], X(-160) - 4, X(-160) + 1)
    with L.lapis("TEKS"): [L.teks(t, 114, 119 + i * 3, H["ukuran"], "cl") for i, t in enumerate(("PLAT 100 DILUBANGI 580X480 WAKTU COR, BADAN MASUK 198.", "CELAHNYA DIISI GROUT TIDAK SUSUT, KEDAP AIR SAMPAI BADAN KLOSET.", "BIBIR 42 DI ATAS LANTAI. TITIK PIPA IKUT BARANG DATANG."))]
    # =========================================================== WT1 wastafel 1:20
    nama(196, 18, "WT1", ("WASTAFEL BAWAH MEJA", "TOTO LW592J, 1:20", "toto.co.id")); v = Pandang(L, 208, 51, 20); X, Y = v.X, v.Y
    with v.jendela(-75, -360, 600, 360): S.dinding_denah(v, [dict(kotak=(-150, -900, 0, 900))], [], [])
    with L.lapis("SANITAIR"), L.tag("sanitair:wastafel"):
        v.kotak(0, -320, 525, 320, lh, **put); v.kbulat(107, -260, 482, 260, 20, bt, pola="halus"); v.kbulat(142, -225, 437, 225, 20, lh, isi="#fafafa"); v.bulat(222, 0, 22, bt, **put); v.bulat(70, 0, 24, lh, **put); v.kotak(70, -12, 190, 12, lh, **put)
    L.catat("sanitair", kode="WT1", x=X(260), y=Y(0)); v.ukur_h([0, 107, 482, 525], Y(-320) - 4.4, Y(-320) - 1); v.ukur_v([-225, 225], X(525) + 5, X(525) + 1); v.ukur_v([-260, 260], X(525) + 11, X(525) + 6)
    v = Pandang(L, 208, 121, 20, naik=True); X, Y = v.X, v.Y; dinding(v, 1130, x1=640)
    with L.lapis("SANITAIR"), L.tag("sanitair:wastafel samping"):
        v.poli([(107, 820), (128, 720), (160, 687), (420, 687), (462, 720), (482, 820)], lh, isi="#fff"); v.kotak(0, 820, 525, 850, lh, isi="#e2e2e2"); v.kotak(60, 850, 82, 985, bt, **put); v.kotak(60, 962, 190, 985, bt, **put)
    S.pipa_jalur(v, [(222, 687), (222, 455), (150, 455), (150, 500), (0, 500)], 32, "air_bekas"); titik(v, 4, 500, "air_bekas", 44); titik(v, 4, 210, "air_bersih", 36)
    with L.lapis("PIPA"), L.tag("selang"): v.kurva([(8, 210), (50, 260), (40, 520), (70, 815)], bt, c=W["air_bersih"], tutup=False)
    v.ukur_v([0, 210, 500, 850], X(640) + 4, X(540) + 1); v.ukur_v([687, 850], X(640) + 10, X(640) + 5); v.ukur_h([0, 222], Y(0) + 5, Y(0) + 1)
    # =========================================================== SW1 shower 1:20
    nama(284, 18, "SW1", ("SHOWER TIANG, PANAS DINGIN", "TOTO TX493SRS, 1:20", "toto.co.id")); v = Pandang(L, 296, 146, 20, naik=True); X, Y = v.X, v.Y; dinding(v, 2300, x1=620)
    sw1_samping(v, 0, 0)
    v.ukur_v([0, 1000, 1881, 2150], X(627) + 5, X(520) + 1); v.ukur_h([0, 82, 502], Y(2300) - 1, Y(2160)); v.ukur_h([377, 627], Y(2017) + 4, Y(2017) + 1)
    v = Pandang(L, 346, 146, 20, naik=True); X, Y = v.X, v.Y
    with L.lapis("GARIS POTONG"), L.tag("lantai jadi"): v.garis(-240, 0, 240, 0, G["potong"])
    sw1_depan(v, 0, 0); titik(v, -75, 1000, "air_panas", 36); titik(v, 75, 1000, "air_bersih", 36); v.ukur_h([-75, 75], Y(960) + 4, Y(960) + 1)
    # =========================================================== JW1, FD1, WH1
    nama(18, 134, "JW1", ("SEMPROTAN KLOSET", "TOTO TX403SB, 1:10", "toto.co.id")); v = Pandang(L, 30, 222, 10, naik=True); X, Y = v.X, v.Y
    with v.jendela(-60, 330, 260, 790):
        S.dinding_potong(v, -150, 0, 0, 1200)
        with L.lapis("SANITAIR"), L.tag("sanitair:semprotan"):
            v.kotak(0, 427, 12, 473, lh, **put); v.kotak(12, 438, 60, 462, lh, **put); v.kbulat(60, 420, 82, 480, 6, lh, **put); v.kotak(27, 405, 46, 438, bt, **put); v.kurva([(36, 405), (60, 345), (150, 350), (150, 520), (38, 600)], bt, tutup=False)
            v.poli([(0, 595), (0, 648), (54, 648), (50, 610), (20, 598)], lh, isi="#fff"); v.poli([(26, 648), (24, 735), (4, 750), (12, 768), (62, 752), (54, 725), (50, 648)], lh, isi="#fff")
    titik(v, 0, 450, "air_bersih", 24); v.ukur_h([0, 82], Y(400) + 9); S.garis_putus(L, X(-60), Y(790), X(0), Y(790)); S.garis_putus(L, X(-60), Y(330), X(0), Y(330)); v.ukur_v([450, 620], X(82) + 14, X(82) + 1)
    with L.lapis("TEKS"): [L.teks(t, 60, 158 + i * 3.2, H["ukuran"], "cl") for i, t in enumerate(("STOP KRAN 450 DARI LANTAI,", "GANTUNGAN 620, DI SISI KANAN.", "SELANG 1200, DRAT G1/2."))]
    nama(110, 134, "FD1", ("FLOOR DRAIN", "TOTO TX1EBV1, 1:5", "toto.co.id")); v = Pandang(L, 136, 160, 5); X, Y = v.X, v.Y
    with L.lapis("SANITAIR"), L.tag("fd"):
        v.kbulat(-57.5, -57.5, 57.5, 57.5, 4, lh, **put); v.bulat(0, 0, 50, lh, **put); v.bulat(0, 0, 45, bt)
        for r, n in ((10, 6), (20, 12), (30, 18), (39, 24)): [v.bulat(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 3, bt, isi="#ddd") for i in range(n)]
    v.ukur_h([-57.5, 57.5], Y(-57.5) - 4, Y(-57.5) - 1); v.ukur_v([-57.5, 57.5], X(57.5) + 5, X(57.5) + 1)
    v = Pandang(L, 136, 184, 5, naik=True); X, Y = v.X, v.Y
    with v.jendela(-110, -200, 110, 20):
        S.beton(v, [q(-200, -166, -52, -46), q(52, -166, 200, -46)]); [S.besi(v, [(-200, z), (200, z)], 10) for z in (-72, -138)]; S.besi_titik(v, [(a_, z) for a_ in (-63, 63) for z in (-84, -126)], 8)
        for g in ([(-200, -42), (-41, -42), (-47, -10), (-200, -10)], [(200, -42), (41, -42), (47, -10), (200, -10)]):
            with L.lapis("HATCH"), L.tag("screed"): v.poli(g, None, isi=W["screed"]); S.arsir_bahan(v, [g], "screed")
        with L.lapis("GARIS POTONG"), L.tag("bahan jadi"): v.kotak(-200, -10, -58, 0, lh, **put); v.kotak(58, -10, 200, 0, lh, **put)
        with L.lapis("PIPA"), L.tag("pipa:air_bekas"): v.kotak(-30, -260, 30, -100, lh, c=W["air_bekas"], isi="#fff")
        fd1_pipa(v, 0, 0, -46, [(-200, -42)], [(200, -42)])
    v.ukur_v([-166, -46, 0], X(-110) - 4, X(-110) - 1); v.ukur_v([-53, 0], X(-110) - 10, X(-60) - 1)
    with L.lapis("TEKS"): [L.teks(t, X(-110) - 14.5, Y(-26) + (i - .5) * 2.7, H["ukuran"], "cr") for i, t in enumerate(("SAMPAI UJUNG", "LEHER FD1"))]
    S.kolom_tunjuk(L, 168, [(X(100), Y(-42), ["KEDAP AIR DILIPAT", "MASUK SOK 45"]), (X(20), Y(-98), ["SOK 2 INCI RATA", "MUKA PLAT"]), (X(43), Y(-112), ["CELAH DIISI GROUT", "TIDAK SUSUT"]), (X(20), Y(-184), ["PIPA 2 INCI KE", "LEHER ANGSA"])], atas=190, bawah=226, tepi=X(110) + 2, h=H["ukuran"])
    with L.lapis("TEKS"): [L.teks(t, 114, 232 - 2 + i * 3, H["ukuran"], "cl") for i, t in enumerate(("LEHER ANGSA 2 INCI, TINGGI AIR 60. LEHER FD1 Ø57,5 MASUK KE SOKNYA.", "SELALU DI SUDUT, DEKAT SANITAIRNYA. UBIN DI KELILINGNYA DIPOTONG PAS NAT."))]
    nama(196, 134, "WH1", ("PEMANAS AIR 15 L, 350 W", "ARISTON ANDRIS2 R, 1:10", "3 toko")); v = Pandang(L, 207, 193, 10, naik=True); X, Y = v.X, v.Y
    with L.lapis("SANITAIR"), L.tag("sanitair:pemanas"): v.kbulat(0, 0, 360, 360, 40, lh, **put); v.kbulat(18, 18, 342, 342, 30, bt); v.bulat(180, 70, 22, bt, **put)
    v.ukur_h([0, 360], Y(360) - 4, Y(360) - 1); v.ukur_v([0, 360], X(0) - 5, X(0) - 1)
    v = Pandang(L, 250, 193, 10, naik=True); X, Y = v.X, v.Y
    with v.jendela(-20, -60, 499, 420):
        S.dinding_potong(v, 337, -400, 487, 900); S.beton(v, [q(337, 215, 487, 365)]); S.besi_titik(v, [(a_, z) for a_ in (390, 434) for z in (268, 312)], 10)      # selimut 40. Lubang dynabolt 285 sampai 295, jadi bersih 12 ke besi
        with L.lapis("BESI"), L.tag("besi"): v.kbulat(377, 255, 447, 325, 16, G["lihat"], c=W["besi"]); [v.garis(a_, z, a_ - 17, z - 17, G["lihat"], c=W["besi"]) for a_, z in ((441, 305), (427, 319))]      # kaitnya di sudut kanan, S.sengkang selalu di kiri dan ketiban lubang
        L.catat("besi", p=v.P(q(377, 255, 447, 325)))
        with L.lapis("HATCH"), L.tag("perekat"): v.kotak(326, -400, 337, 900, bt, isi=W["screed"])
        with L.lapis("GARIS POTONG"), L.tag("keramik"): v.kotak(318, -400, 326, 900, lh, **put)
    with L.lapis("SANITAIR"), L.tag("sanitair:pemanas samping"): v.kbulat(0, 0, 318, 360, 30, lh, **put); v.garis(40, 0, 40, 360, bt)
    with L.lapis("PIPA"), L.tag("dynabolt"): v.kotak(318, 285, 402, 295, bt, isi="#fff"); v.garis(306, 290, 382, 290, G["kusen"]); v.kotak(313, 258, 318, 322, None, isi="#444"); v.kotak(306, 283, 313, 297, None, isi="#000")
    v.ukur_h([0, 318], Y(360) - 4, Y(360) - 1)
    with L.lapis("TEKS"): [L.teks(t, 200, 204 + i * 3, H["ukuran"], "cl") for i, t in enumerate(("DI DINDING SHAFT DI ATAS FD1, SISI BAWAHNYA 1900 DARI LANTAI TOILET.", "BRAKETNYA KE BALOK BETON 150X150 DI DINDING SHAFT: 4 D10, SENGKANG Ø8 TIAP 150, SELIMUT 40.", "2 DYNABOLT M8X75 LEWAT KERAMIK, MASUK BETON 45, DI ANTARA SENGKANG.", "DIBOR 10 SEDALAM 65 DI BETON. AS 75 DARI TEPI BALOK, JARAK ANTARNYA IKUT LUBANG BRAKET, MINIMAL 135.", "PIPA PANAS PPR PN20, KATUP PENGAMAN DIBUANG KE FD1."))]
    # =========================================================== tabel
    S.tabel(L, 18, 238.5, [("KODE", 11), ("PRODUK", 56), ("WARNA", 17), ("RUANG", 29), ("JUMLAH", 14), ("AIR BERSIH", 47), ("BUANGAN", 58), ("YANG IKUT DIBELI", 116)], [
        ("CL1", "KLOSET DUDUK TOTO CW422J / SW422JP", "PUTIH", "TOILET LANTAI 2", "1", "G1/2, TINGGI 150, 110 DARI AS", "Ø110, AS 470 DARI DINDING JADI", "TUTUP TC515SID, STOP KRAN TX277S, SELANG, BAUT LANTAI, FLANGE TX215C"),
        ("CL2", "KLOSET JONGKOK TOTO CE7", "PUTIH", "TOILET LANTAI 1", "1", "KRAN DINDING, TINGGI 450", "Ø110, IKUT BADAN KLOSET", "LEHER ANGSA SUDAH DI BADAN, KEDAP AIR DI KELILING LUBANG"),
        ("WT1", "WASTAFEL TOTO LW592J", "PUTIH", "TOILET LANTAI 1, 2", "2", "G1/2, TINGGI 210, 100 DARI AS", "Ø32, TINGGI 500", "KRAN LIHAT KR1, BRAKET TSP0225W, PEMBUANG T6JV6, LEHER ANGSA THX1A-3N, STOP KRAN"),
        ("SW1", "SHOWER TIANG TOTO TX493SRS", "KROM", "TOILET LANTAI 1, 2", "2", "2 X G1/2 JARAK 150, TINGGI 1000", "LEWAT FD1", "KEPALA Ø250, ASNYA 502 DARI DINDING SHAFT. SHOWER TANGAN, SELANG,\n4 FISCHER S8 + SEKRUP 5X90, BOR 85 DARI MUKA KERAMIK"),
        ("JW1", "SEMPROTAN TOTO TX403SB", "HITAM", "TOILET LANTAI 1, 2", "2", "G1/2, TINGGI 450", "-", "STOP KRAN, SELANG 1200, GANTUNGAN"),
        ("FD1", "FLOOR DRAIN TOTO TX1EBV1", "KROM", "TOILET LANTAI 1, 2", "4", "-", "2 INCI, LEHER ANGSA 2 INCI, TINGGI AIR 60", "SARINGAN, SOK 2 INCI. KEDAP AIR DILIPAT MASUK KE SOKNYA 45"),
        ("WH1", "PEMANAS ARISTON ANDRIS2 R 15 L", "PUTIH", "TOILET LANTAI 1, 2", "2", "2 X G1/2", "KATUP PENGAMAN KE FD1", "KATUP PENGAMAN, BRAKET, 2 DYNABOLT M8X75, STOP KONTAK SENDIRI"),
        ("KR1", "KRAN WASTAFEL TOTO TX115LRS", "KROM", "TOILET LANTAI 1, 2", "2", "G1/2", "-", "USULAN, JANGAN DIBELI DULU. BELUM ADA DI RAB")], tinggi=4.4)
    with L.lapis("TEKS"): L.teks("UKURAN DARI GAMBAR TEKNIS TOTO INDONESIA (TOTO.CO.ID), PEMANAS DARI TIGA TOKO, DIBACA 30/12/2026. SEBELUM PASANG PIPA, COCOKKAN LAGI DENGAN BARANG YANG DATANG.", 18, 283.4, H["ukuran"], "cl")
    return L


ADA = ["AR-0801", "AR-1101", "AR-1102"]                    # lembar yang disebut di sini tapi memang tidak ikut digambar
isi_set = functools.lru_cache(None)(lambda: [(l.no, l.judul, l.skala, l.kop["rev"]) for n, f in SEMUA.items() if n != "daftar" for l in [f()]])
notasi, daftar = lambda: U.notasi(KOP), lambda: U.daftar_gambar(KOP, isi_set())      # dua lembar ini sama di semua proyek, tinggal panggil
SEMUA = {"daftar": daftar, "notasi": notasi, "denah": denah, "potongan": potongan, "atap": atap, "detail": detail, "tangga": tangga, "detail_tangga": detail_tangga, "injakan": injakan, "sanitair": sanitair}
if __name__ == "__main__":
    keluar = sys.argv[1] if len(sys.argv) > 1 else "."; pilih = sys.argv[2:] or list(SEMUA); LL = []
    for n in pilih: l = SEMUA[n](); print(l.simpan(os.path.join(keluar, l.no))); LL.append(l)
    print(kirim(LL, os.path.join(keluar, "lembar.json"), folder=SINI, draf=True, ada=ADA))
