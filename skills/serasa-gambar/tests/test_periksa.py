"""Uji gerbang lembar: tiap kesalahan yang pernah ditandai Nabil diulang sengaja di lembar contoh, dan gerbangnya harus nangkep.
Aturan mesin baru di periksa.py wajib punya kasus di SALAH, kalau tidak uji ini gagal.
python3 skills/serasa-gambar/tests/test_periksa.py"""
import contextlib, copy, hashlib, io, json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

SINI = os.path.dirname(os.path.abspath(__file__)); SK = os.path.dirname(SINI); CONTOH = os.path.join(SK, "contoh"); sys.path[:0] = [os.path.join(SK, "scripts"), CONTOH]
import periksa as P, rumah_contoh as R, simbol as S, umum as U
from kertas import G, Pandang, batas, lebar
from lembar import Lembar, kirim

K = S.kotak4; info = P.info; tag = P.tag


def lupa(*fungsi):
    """gambar lembarnya, tapi fungsi ini lupa dipanggil"""
    def f(n):
        with mock.patch.multiple(S, **{q: mock.DEFAULT for q in fungsi}): return R.SEMUA[n]()
    return f


def ganti(fungsi, cara):
    """gambar lembarnya, tapi fungsi ini dipanggil dengan cara yang salah. cara(asli, *a, **k)"""
    def f(n):
        asli = getattr(S, fungsi)
        with mock.patch.object(S, fungsi, lambda *a, **k: cara(asli, *a, **k)): return R.SEMUA[n]()
    return f


def rusak(cara):
    """lembar yang sudah bener, terus dirusak"""
    def f(n): l = R.SEMUA[n](); cara(l); return l
    return f


def kecil(jenis, cara, skala=10):
    """lembar kecil yang isinya cuma kesalahannya"""
    def f(_): l = Lembar("AR-9999", "UJI", "1:%d" % skala, jenis, {}); cara(l, Pandang(l, 60, 160, skala, naik=True)); return l
    return f


def simpan(o, *f):
    with open(os.path.join(*f), "w", encoding="utf-8") as h: json.dump(o, h, ensure_ascii=False)


def buang(l, syarat): l.B[:] = [o for o in l.B if not syarat(o)]
def bukaan(l, kode): return next(i for i in info(l, "bukaan") if i["kode"] == kode)


def garis_di_pintu(l):
    a, b, c, d = batas([bukaan(l, "P1")["lubang"]])
    with l.lapis("SANITAIR"): l.garis(a, b, c, b, G["lihat"])


def label_di_atas_pipa(l):
    with l.lapis("PIPA"), l.tag("pipa:air_kotor"): l.garis(300, 200, 340, 200, G["lihat"], c="#8a4b14")
    with l.lapis("TEKS"): l.teks("PIPA 4 INCI", 320, 200, 2, "cc", latar=True)


def lingkaran_kena_angka(l):
    with l.lapis("TEKS"): l.teks("975", 300, 200, 1.8, "cc")
    with l.lapis("NOTASI"), l.tag("detail"): l.bulat(305.5, 200, 4, G["sedang"], isi="#fff")


def garis_nyoret_angka(l):
    with l.lapis("TEKS"): l.teks("350", 300, 200, 1.8, "cc")
    with l.lapis("DIMENSI"): l.garis(290, 200, 310, 200, G["bantu"])


def tulisan_tumpuk(l):
    with l.lapis("TEKS"): l.teks("KAMAR UTAMA", 300, 200, 2.5, "cc"); l.teks("FFL +3.300", 302, 200.5, 2, "cc")


def angka_kena_potongan(l): l.ukur("v", 300, [180, 220], 50); l.garis(290, 200, 310, 200, G["potong"])
def angka_nempel(l): L_ = lebar("150", 2); l.teks("150", 300, 250, 2, "cl"); l.teks("200", 300 + L_ + .2, 250, 2, "cl")
def tulisan_nyerempet(l):
    with l.lapis("TEKS"): l.teks("DINDING HEBEL 100", 300, 200, 1.8, "cl"); l.teks("PLESTER 25", 302, 201.6, 1.8, "cl")


def tulisan_ketutup(l):
    with l.lapis("SANITAIR"): l.teks("SHAFT", 300, 200, 2, "cc")
    with l.lapis("NOTASI"): l.kotak(290, 190, 310, 210, G["sedang"], isi="#fff")


def rantai_kerapetan(l): v = Pandang(l, 300, 200, 50); v.ukur_v([0, 150, 1500], 330, 336); v.ukur_v([75, 1500], 324)


def kotak_putih_nutup(l):
    with l.lapis("TEKS"): l.teks("FD1", 300, 200, 1.8, "cc"); l.teks("KAMAR UTAMA", 300, 202.3, 2.5, "cc", latar=True)


def huruf_kecil(l):
    with l.lapis("TEKS"): l.teks("LIHAT DETAIL", 300, 200, 1.2, "cc")


def ubah(jenis, **o):
    def f(l):
        for i in info(l, jenis): i.update(o)
    return f


def tulis(t):
    def f(l):
        with l.lapis("TEKS"): l.teks(t, 300, 200, 2, "cc")
    return f


def garis(lapis_, w, c="#000"):
    def f(l):
        with l.lapis(lapis_): l.garis(300, 200, 320, 200, w, c=c)
    return f


def undakan_kebesaran(l):
    f = sorted({round(i["ffl"] * 1000) for i in info(l, "ruang") if isinstance(i.get("ffl"), (int, float))})
    for i, (a, b) in zip(info(l, "undakan"), zip(f, f[1:])): i.update(mm=b - a + 37, antara=[a, b])


def beton_terpisah(l, v): S.beton(v, [K(0, 0, 2000, 120)]); S.beton(v, [K(900, -230, 1050, 0)])
def dinding_ngambang(l, v): S.beton(v, [K(0, 0, 1000, 150)]); S.beton(v, [K(0, 900, 1000, 1050)]); S.dinding_potong(v, 300, 150, 450, 820)
def dinding_ganda(l, v): S.beton(v, [K(0, 0, 1000, 150)]); S.dinding_potong(v, 300, 190, 450, 900, bebas=("atas",))
def tunjuk_motong(l, v): S.tunjuk(l, 100, 100, 160, 140, ["SATU"], belok=140); S.tunjuk(l, 100, 140, 160, 100, ["DUA"], belok=140)


# simbol yang tidak perlu ada di lembar notasi
TANPA_NOTASI = {"ranjang", "lemari", "meja_kerja", "meja_bulat", "meja_makan", "sofa", "dapur", "mobil", "rumput", "panggung", "meja", "kulkas", "mesin_cuci", "kibor", "railing",                          # perabot dan benda, kebaca dari bentuknya
    "kloset_depan", "kloset_samping", "wastafel_depan", "shower_depan", "pohon_samping", "semak_samping", "ubin_dinding", "parapet",                    # benda yang sama dilihat dari depan atau samping
    "dinding_potong", "kusen_potong", "atap_lapis", "reng", "batang", "fd_potong", "talang_galvalum", "pipa_tegak", "pipa_bulat", "pipa_jalur", "saringan",      # di lembarnya selalu ada tulisan penunjuk
    "tunjuk", "kolom_tunjuk", "catatan", "judul", "key_plan", "tabel_besi", "nomor_anak", "as_grid", "sambungan_cor", "garis_putus", "ruang_potong", "panjang_besi", "z_di"}      # tulisan, tabel, dan alat bantu
ANTAR = {"rujukan", "kode_di_jadwal", "kode_tabel", "kode_ganda", "spek", "daftar_gambar"}      # aturan antar lembar, ujinya di test_antar_lembar, test_tabel_cocok_gambar, test_satu_bahan_satu_ukuran, dan test_daftar_gambar
# (kesalahannya, lembar contoh, aturan yang harus nangkep, cara bikin salahnya)
SALAH = [
    ("garis nutup bukaan pintu (hal 3 no 4)", "denah", "pintu_kosong", rusak(garis_di_pintu)),
    ("garis plester tidak kelihatan di 1:50 (hal 3 no 5)", "denah", "dinding_lapis", rusak(lambda l: buang(l, lambda o: tag(o) == "dinding" and o.get("w") == G["bantu"]))),
    ("inti dinding polos, tidak diarsir (hal 3 no 8)", "denah", "dinding_lapis", rusak(lambda l: buang(l, lambda o: tag(o) == "dinding" and o["j"] == "banyak"))),
    ("boven di atas garis potong tidak dikasih kode (hal 4 no 9)", "denah", "kode_bukaan", rusak(lambda l: bukaan(l, "BV1").update(kode_ada=False))),
    ("boven tidak ditulis tinggi ambangnya (hal 4 no 9)", "denah", "kode_bukaan", rusak(lambda l: bukaan(l, "BV1").update(ket=""))),
    ("kolom tidak ketahuan yang mana (hal 3 no 7, hal 4 no 9)", "denah", "kode_kolom", lupa("kode_kolom")),
    ("garis potong lewat kolom (hal 12 no 4)", "denah", "potongan_kolom", ganti("garis_potong", lambda f, v, a, b, c, d, *q, **k: f(v, a, v.Y(0), c, v.Y(0), *q, **k))),
    ("kloset tanpa kode produk (halaman MEP)", "denah", "kode_sanitair", ganti("kloset", lambda f, v, x, y, h, kode="", **k: f(v, x, y, h, "", **k))),
    ("tangga di denah tanpa nomor (hal 17)", "denah", "tangga_denah", lupa("nomor_anak")),
    ("tangga di denah tanpa NAIK atau TURUN", "denah", "tangga_denah", lupa("naik")),
    ("void tidak disilang (hal 4 no 4)", "denah", "lubang", rusak(lambda l: buang(l, lambda o: tag(o) == "void" and o["j"] != "teks"))),
    ("shaft tanpa pipa (hal 15 no 1)", "denah", "lubang", rusak(ubah("shaft", pipa=0))),
    ("lantai toilet turun tapi tidak ada tandanya (hal 4 no 6)", "denah", "undakan", lupa("undakan")),
    ("angka undakan lebih besar dari selisih level dua ruangan", "denah", "undakan", rusak(undakan_kebesaran)),
    ("cuma level jadi, level strukturnya hilang", "denah", "level_ganda", rusak(ubah("ruang", sfl=None))),
    ("denah tanpa utara", "denah", "utara", lupa("utara")),
    ("potongan tanpa key plan (hal 50)", "potongan", "key_plan", lupa("key_plan")),
    ("floor drain di tengah ruangan (contoh 1)", "denah", "fd_sudut", ganti("fd", lambda f, v, x, y, sudut, *a, **k: f(v, x + 420, y + 420, sudut, *a, **k))),
    ("kloset tanpa floor drain di dekatnya (contoh 1)", "denah", "fd_sudut", lupa("fd")),
    ("atap dan skylight tanpa panah air (hal 6 no 3)", "atap", "arah_air", lupa("arah_air")),
    ("talang penuh lubernya ke dinding", "potongan", "arah_air", ganti("talang_galvalum", lambda f, *a, **k: f(*a, **{**k, "turun": -10}))),
    ("kuda-kuda di bawah penutup atap tidak digambar (hal 10 no 1)", "atap", "struktur_atap", lupa("struktur_bawah")),
    ("beton 1:10 tanpa besi (contoh 3)", "detail", "besi_di_beton", lupa("besi", "besi_titik", "sengkang")),
    ("plat dan balok kepisah garis (hal 9, 10, 12)", None, "beton_menyatu", kecil("str_detail", beton_terpisah)),
    ("dinding tidak sampai bawah balok (hal 12 no 2)", None, "dinding_nempel", kecil("potongan", dinding_ngambang)),
    ("dinding ngambang di atas lantai (hal 9 no 7)", None, "dinding_nempel", kecil("potongan", dinding_ganda)),
    ("nomor anak tangga loncat (hal 17)", "tangga", "nomor_anak", rusak(lambda l: l.info.__setitem__(slice(None), [i for i in l.info if not (i["jenis"] == "anak tangga" and i["no"] == 5)]))),
    ("level cor tidak dibedain dari level jadi (hal 17)", "tangga", "level_cor", rusak(lambda l: buang(l, lambda o: o["j"] == "teks" and any(q in o["s"] for q in ("SFL", "COR"))))),
    ("label mutusin garis pipa (hal 15 no 2)", "denah", "numpuk", rusak(label_di_atas_pipa)),
    ("lingkaran kode nyenggol angka ukuran", "denah", "numpuk", rusak(lingkaran_kena_angka)),
    ("garis tipis nyoret angka", "denah", "numpuk", rusak(garis_nyoret_angka)),
    ("angka ukuran nempel ke garis miring rantai sebelahnya", "denah", "numpuk", rusak(rantai_kerapetan)),
    ("kotak putih satu tulisan nutup tulisan lain", "denah", "numpuk", rusak(kotak_putih_nutup)),
    ("huruf kekecilan di A3", "denah", "huruf", rusak(huruf_kecil)),
    ("tulisan numpuk tulisan (hal 7, 15)", "denah", "numpuk", rusak(tulisan_tumpuk)),
    ("dua baris tulisan nyerempet tipis", "denah", "numpuk", rusak(tulisan_nyerempet)),
    ("angka ukuran ketiban garis potongan yang tebal", "denah", "numpuk", rusak(angka_kena_potongan)),
    ("dua angka sebaris lebih rapat dari satu spasi, kebaca satu angka", "denah", "numpuk", rusak(angka_nempel)),
    ("tulisan ketutup benda", "denah", "numpuk", rusak(tulisan_ketutup)),
    ("garis tunjuk saling silang (hal 11 no 7)", None, "tunjuk_silang", kecil("detail+talang", tunjuk_motong)),
    ("harga nongol di gambar", "sanitair", "harga", rusak(tulis("RP 2.513.000"))),
    ("bahasa chat di gambar", "sanitair", "bahasa", rusak(tulis("KOLOM UDAH DICOR"))),
    ("satu benda dua nama", "sanitair", "istilah", rusak(tulis("DINDING BATA RINGAN 100"))),
    ("angkanya belum keisi, yang kecetak kode programnya", "sanitair", "peringatan", rusak(tulis("MINIMAL %d KG"))),
    ("arah pakai mata angin di detail", "sanitair", "letak_dari_as", rusak(tulis("SIKU DI SISI UTARA"))),
    ("letak pakai koordinat tanpa as", "sanitair", "letak_dari_as", rusak(tulis("POTONGAN DI Y 7.800"))),
    ("kode yang belum dapat tempat cuma dicetak, di lembarnya hilang", "denah", "peringatan", rusak(lambda l: l.catat("peringatan", nama="kode belum dapat tempat: ['PG1']"))),
    ("hollow tanpa tebal", "sanitair", "tebal_profil", rusak(tulis("RANGKA HOLLOW 40X40 TIAP 600"))),
    ("judul kepanjangan nabrak garis kop", None, "kop_muat", lambda _: Lembar("AR-9999", "DETAIL SAMBUNGAN TALANG BETON, KUSEN ALUMINIUM, DINDING BATA RINGAN, DAN PLAFON GYPSUM KAMAR TIDUR ANAK LANTAI DUA SISI DEPAN DAN BELAKANG RUMAH", "1:10", "detail", {})),
    ("tebal garis di luar standar (hal 3, 5, 6, 8)", "denah", "tebal", rusak(garis("GARIS POTONG", .42))),
    ("perabot setebal dinding (hal 9 no 10)", "denah", "tebal", rusak(garis("PERABOT", G["potong_kecil"]))),
    ("taman digambar hitam (hal 3 no 10)", "denah", "tebal", rusak(garis("LANSKAP", G["bantu"]))),
    ("skala di kop beda dari gambarnya (hal 46)", "potongan", "skala", rusak(lambda l: setattr(l, "skala", "1:100"))),
    ("produk tanpa sumber gambar pabrik (halaman MEP)", "sanitair", "produk", rusak(ubah("produk", sumber=""))),
]


class Mesin(unittest.TestCase):
    def test_kesalahan_nabil_ketangkep(self):
        for nama, lembar, aturan, bikin in SALAH:
            with self.subTest(nama): self.assertTrue(P.ATURAN[aturan](bikin(lembar)), "lolos: %s" % nama)

    def test_contoh_bersih(self): self.assertEqual(P.periksa([f() for f in R.SEMUA.values()], ada=R.ADA), [])

    def test_judul_layout_ikut_pratinjau(self):
        """baris judul di kop dihitung sekali di lembar.susun_kop lalu dikirim ke LayOut. Dulu LayOut membungkus sendiri per jumlah huruf, jadi STOP KONTAK LANTAI turun satu angka 2"""
        from lembar import susun_kop
        for t, B in (("STOP KONTAK LANTAI 2", ["STOP KONTAK LANTAI 2"]), ("DENAH KOLOM ROOFTOP", ["DENAH KOLOM", "ROOFTOP"]), ("DENAH\nATAP", ["DENAH", "ATAP"])):
            with self.subTest(t=t): self.assertEqual(susun_kop(t, 3.0, 11), (B, 3.0))
        B, h = susun_kop("SEPTIC TANK, BAK KONTROL, DAN PENANGKAP LEMAK", 3.0, 11); self.assertTrue(len(B) * h * 1.6 <= 11 and h < 3)
        rb = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sgk", "script", "sgk_simbol.rb"), encoding="utf-8").read(); self.assertIn("f[:susun_judul]", rb)

    def test_rujukan_nomor_gambar(self):
        """3 / AR-1115 harus mendarat di gambar nomor 3, bukan cuma di lembar yang ada"""
        d, s = R.SEMUA["denah"](), R.SEMUA["detail"](); n = lambda: [p for a, b, p in P.periksa([d, s], ada=R.ADA + ["AR-0401", "AR-1201"]) if b == "rujukan"]; self.assertEqual(n(), [])
        ada = sorted(P.nomor_gambar(s)); self.assertTrue(ada)
        for t, salah in (("LIHAT %s / %s" % (ada[0], s.no), 0), ("LIHAT DETAIL %s %s" % (ada[0], s.no), 0), ("LIHAT 88 / %s" % s.no, 1), ("DETAIL 88 DI LEMBAR %s" % s.no, 1), ("%s DETAIL 88" % s.no, 1)):
            with self.subTest(t=t): d = R.SEMUA["denah"](); d.teks(t, 300, 250, 2, "cl"); self.assertEqual(len(n()), salah)
        d = R.SEMUA["denah"](); [s.catat("judul", nama="POTONGAN Z, %s" % q, skala=20, no=None) for q in ("TANGGA BAWAH", "TANGGA ATAS")]; self.assertEqual([p for p in n() if "dipakai dua gambar" in p], ["nomor Z dipakai dua gambar: POTONGAN Z, TANGGA BAWAH dan POTONGAN Z, TANGGA ATAS"])

    def test_angka_ukuran_kotak_putih(self):
        """garis tipis benda lain di bawah angka ukuran: angkanya dikasih kotak putih sendiri. Garis tebal dan tempat kosong tidak"""
        for w, kotak in ((G["bantu"], True), (G["potong"], False), (None, False)):
            with self.subTest(w=w):
                L = R.SEMUA["denah"](); n = len(L.B)
                with L.lapis("PERABOT"): w and L.garis(285, 200, 310, 200, w)
                L.ukur("v", 300, [180, 220], 50); o = L.B[-1]; self.assertEqual(o["j"], "ukur"); self.assertEqual(L._angka(o, True)[0][5], kotak); self.assertEqual(L._angka(o)[0][5], False)

    def test_revisi_per_lembar(self):
        """lembar yang berubah sesudah setnya keluar punya nomor revisi sendiri dan sebabnya di tabel PERBAIKAN. Lembar lain tetap nomor setnya, daftar gambar menulis nomor tiap lembar"""
        import umum; from lembar import kop_lembar; k = {"rev": "1", "revisi": {"ST-0301": [["2", "BESI KOLOM", "02-01-27"], ["3", "SENGKANG", "05-01-27"]]}}
        a, b = (Lembar(n, "JADWAL KOLOM", "1:20", "str_denah", k) for n in ("ST-0301", "ST-0302"))
        self.assertEqual((a.kop["rev"], a.kop["perbaikan"], b.kop["rev"]), ("3", [["2. BESI KOLOM", "02-01-27"], ["3. SENGKANG", "05-01-27"]], "1")); self.assertNotIn("perbaikan", b.kop); self.assertNotIn("revisi", a.kop); self.assertEqual(a.kop_lewat, [])
        self.assertEqual(kop_lembar({"rev": "1", "revisi": {}}, "GN-0002"), {"rev": "1"}); self.assertTrue(Lembar("ST-0301", "J", "1:20", "str_denah", {"revisi": {"ST-0301": [["2", "SENGKANG BALOK DAN SLOOF SEMUA LANTAI", "02-01-27"]]}}).kop_lewat)
        T = umum.daftar_gambar(k, [a, b]).svg(); self.assertIn(">3<", T)
        if not shutil.which("ruby"): self.skipTest("ruby tidak ada")
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "l.json"); json.dump({"lembar": [{"no": q.no, "judul": q.judul, "kop": q.kop, "isi": []} for q in (a, b)]}, open(f, "w")); r = subprocess.run(["ruby", "-W0", os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout_tiruan.rb"), f], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr)

    def test_catatan_kop(self):
        """catatan di kotak CATATAN di kop: lolos gerbang, ikut ke LayOut, dan yang kepanjangan ketangkep. Tulisan biasa di kop tetap ditolak"""
        b = lambda *isi: (lambda L: (L.catatan_kop("DITUNDA, JANGAN DIPASANG DULU", list(isi)), L)[1])(R.SEMUA["denah"]()); L = b("TANGKI AIR HUJAN DAN GALIANNYA.", "PIPA DI DALAM DINDING TETAP DIPASANG, DUA UJUNGNYA DITUTUP DOP.")
        self.assertEqual(P.periksa([L], ada=R.ADA), P.periksa([R.SEMUA["denah"]()], ada=R.ADA)); self.assertIn("TANGKI AIR HUJAN DAN GALIANNYA.", json.dumps(L.layout(), default=str))
        self.assertTrue(P.kop_muat(b(*["TANGKI AIR HUJAN DAN GALIANNYA BELUM DIKERJAKAN."] * 20)))
        y = L.bawah_catatan; self.assertGreater(L.catatan_kop("PIPA 3 INCI", ["DI ATAS PLAFON PVC D."], "#111111"), y); self.assertEqual(P.periksa([L], ada=R.ADA), P.periksa([R.SEMUA["denah"]()], ada=R.ADA))
        with L.lapis("TEKS"): L.teks("NYASAR", 380, 60)
        self.assertTrue(any("NYASAR" in q for q in P.numpuk(L)))

    def test_yang_dicetak_penggambar_ikut_digerbang(self):
        lama = os.getcwd()
        with tempfile.TemporaryDirectory() as m:
            with open(os.path.join(m, "daftar.json"), "w") as h: h.write("[]")
            os.chdir(m)
            try: import jalan as JL
            finally: os.chdir(lama)
        def f(*t): L = R.SEMUA["denah"](); [print(q) for q in t]; return L
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(P.peringatan(JL.bangun(lambda: f("deret 3 gagal: []", "kode AR-0201 belum dapat tempat: []", "nama ruang yang nggak muat: []", "kolom 24"))), [])
            self.assertEqual(len(P.peringatan(JL.bangun(lambda: f("  ! tidak ada tempat buat tanda E5", "kode belum dapat tempat: ['PG1']", "nama ruang yang nggak muat: ['GUDANG BAWAH']", "gagal: ['AC4']")))), 4)

    def test_tiap_aturan_punya_kasus(self): self.assertEqual(set(P.ATURAN) - {a for _, _, a, _ in SALAH}, set())

    def test_aturan_cocok_dengan_checklist(self):
        C = {b["otomatis"] for g in P.CEKLIS["kelompok"] for b in g["butir"] if b.get("otomatis")}; self.assertEqual(C - ANTAR, set(P.ATURAN)); self.assertLessEqual(ANTAR, C)
        N = [b["id"] for g in P.CEKLIS["kelompok"] for b in g["butir"]]; self.assertEqual(len(N), len(set(N)))

    def test_antar_lembar(self):
        d = R.SEMUA["denah"](); n = lambda **o: {a for _, a, _ in P.periksa([d], **o)}
        self.assertIn("rujukan", n()); self.assertNotIn("rujukan", n(ada=R.ADA + ["AR-0401", "AR-1201"]))
        J = {i["kode"]: 1 for i in info(d, "bukaan")}; self.assertNotIn("kode_di_jadwal", n(kusen=J)); self.assertIn("kode_di_jadwal", n(kusen={**J, "J9": 2}))
        i = {k: v for k, v in next(iter(info(d, "bukaan"))).items() if k != "jenis"}; d.catat("bukaan", **{**i, "sisi": 2}); self.assertNotIn("kode_di_jadwal", n(kusen=J))      # jendela sudut: kaki keduanya nggak dihitung unit baru
        d.catat("bukaan", **i); self.assertIn("kode_di_jadwal", n(kusen=J))
        d.jenis = "gambar bebas"; self.assertIn("jenis_lembar", n())

    def test_satu_kode_satu_benda(self):
        """31 Des 2026: janggutan J1 sampai J18 dan pile cap P1 sempat sama dengan kode jendela dan pintunya"""
        d = R.SEMUA["denah"](); k = next(i["kode"] for i in info(d, "bukaan")); n = lambda *L: [t for _, a, t in P.periksa([d, *L]) if a == "kode_ganda"]
        def struktur(s): l = Lembar("ST-9999", "UJI", "1:10", "str_detail", {}); l.teks(s, 60, 60, 2.5); return l
        self.assertEqual(n(struktur("JG1"), struktur("LIHAT KUSEN " + k)), []); self.assertTrue(n(struktur(k)))
        l = struktur(k); l.catat("bukaan ditunjuk", kode=k); self.assertEqual(n(l), [])      # tabel latei yang memang nunjuk pintunya

    def test_satu_bahan_satu_ukuran(self):
        """tegakan ditulis 1 cm di satu lembar dan 8 mm di lembar lain: kejadian beneran waktu bikin contoh, 30 Des 2026"""
        def coba(a, b, **o):
            L = [Lembar("AR-900%d" % i, "UJI", "1:10", "detail+tangga", {}) for i in (1, 2)]; S.tunjuk(L[0], 100, 100, 160, 100, [a]); S.tabel(L[1], 60, 60, [("BAGIAN", 22), ("BAHAN", 52)], [b]); return [p for _, n, p in P.periksa(L, **o) if n == "spek"]
        self.assertTrue(coba("TEGAKAN KERAMIK 1 CM", ("TEGAKAN", "KERAMIK 8 MM, PEREKAT 7 MM"))); self.assertFalse(coba("TEGAKAN KERAMIK 0,8 CM", ("TEGAKAN", "KERAMIK 8 MM"))); self.assertFalse(coba("GRANIT 2 CM", ("TEGAKAN", "KERAMIK 8 MM")))
        self.assertFalse(coba("PLAT BETON 10 CM", ("PLAT", "BETON 12 CM"), beda={"PLAT BETON #": "lantai 1 di atas tanah, lantai 2 gantung"}))

    def test_tabel_cocok_gambar(self):
        """kloset duduk digambar di Lantai 2, tabel produknya nulis Lantai 1: kejadian beneran waktu bikin contoh, 30 Des 2026"""
        d, a, p = (R.SEMUA[n]() for n in ("denah", "atap", "sanitair")); n = lambda **o: [t for _, a_, t in P.periksa([d, a, p], **o) if a_ == "kode_tabel"]; self.assertEqual(n(), [])
        def isi(l, kode, kolom, nilai): i = next(i for i in info(l, "baris tabel") if i["isi"][0] == kode); i["isi"][i["kepala"].index(kolom)] = nilai
        for l, kode, kolom, salah, benar, pesan in ((p, "CL1", "RUANG", "TOILET LANTAI 1", "TOILET LANTAI 2", "lantai 2"), (p, "FD1", "JUMLAH", "1", "4", "di tabel produk 1"), (p, "SW1", "KODE", "SW9", "SW1", "tidak ada di tabel produk"), (d, "J1", "JUMLAH", "3", "1", "di tabel 3"), (d, "F55", "KODE", "F56", "F55", "tidak ada di tabelnya"), (a, "RD3", "KODE", "RD4", "RD3", "tidak digambar")):
            with self.subTest(pesan): isi(l, kode, kolom, salah); self.assertTrue([t for t in n() if pesan in t], n()); isi(l, salah if kolom == "KODE" else kode, kolom, benar)
        self.assertEqual(n(), []); self.assertTrue([t for t in n(lengkap=True) if "FD1" in t])
        q = Lembar("EL-9999", "PRODUK LAMPU", "TANPA SKALA", "produk", {}); S.tabel(q, 60, 60, [("KODE", 12), ("ALAT", 40)], [("E5", "DOWNLIGHT")]); self.assertEqual([x for _, a_, x in P.periksa([d, a, p, q]) if a_ == "kode_tabel"], [])      # tabel lampu nggak wajib muat kloset


    def test_daftar_gambar(self):
        LL = [f() for f in R.SEMUA.values()]; n = lambda L, **o: [t for _, a, t in P.periksa(L, ada=R.ADA, **o) if a == "daftar_gambar"]; self.assertEqual(n(LL), []); self.assertEqual(n(LL[1:]), []); self.assertIn("belum ada lembar daftar gambar", n(LL[1:], lengkap=True))
        self.assertTrue([t for t in n(LL[:-1]) if "AR-0804 ada di daftar" in t]); l = R.SEMUA["denah"](); l.no = "AR-0299"; self.assertTrue([t for t in n(LL + [l]) if "AR-0299 DENAH LANTAI 2 belum ada" in t])
        LL[-1].kop["rev"] = "2"; LL[-2].judul = "JUDUL LAIN"; self.assertEqual(len(n(LL)), 2)
        with self.assertRaises(ValueError): U.daftar_gambar(R.KOP, [("AR-%04d" % i, "UJI", "1:50", "0") for i in range(300)])
        self.assertEqual(P.periksa([U.daftar_gambar(R.KOP, D := [("%s-%04d" % (k, i), "JUDUL GAMBAR YANG LUMAYAN PANJANG", "1:20, 1:10, 1:5", "0") for k, b in (("GN", 4), ("AR", 60), ("ST", 30), ("EL", 8), ("ME", 6), ("PL", 14)) for i in range(5, 5 + b)])], ada=[q[0] for q in D]), [])

    def test_bbs(self):
        """daftar potong dan bengkok besi, permintaan Nabil 30 Des 2026. Isinya tabel, jadi kopnya memang tanpa skala"""
        B = next(g for g in P.CEKLIS["kelompok"] if g["id"] == "str_bbs"); self.assertEqual([b["id"] for b in B["butir"]], ["BB%02d" % i for i in range(1, 13)]); self.assertIn("BB09", P._utama(["ceklis", "str_bbs"]))
        l = Lembar("ST-0601", "BBS PONDASI DAN SLOOF", "-", "str_bbs", {}); self.assertEqual(P.periksa([l]), []); l.jenis = "str_denah"; self.assertIn("skala di kop kosong", [t for _, _, t in P.periksa([l])])

    def test_notasi_lengkap(self):
        """simbol baru harus ikut dijelasin di lembar notasi, atau ditulis di sini kenapa tidak perlu"""
        F = {k: f for k, f in vars(S).items() if callable(f) and getattr(f, "__module__", "") == "simbol" and not k.startswith("_") and not isinstance(f, type)}; dipakai = set()
        bungkus = lambda k, f: lambda *a, **o: (dipakai.add(k), f(*a, **o))[1]
        with mock.patch.multiple(S, **{k: bungkus(k, f) for k, f in F.items()}): R.notasi()
        self.assertEqual(sorted(set(F) - dipakai - TANPA_NOTASI), []); self.assertEqual(sorted(TANPA_NOTASI - set(F)), [])


class Gerbang(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.LL = [f() for f in R.SEMUA.values()]; c.N, c.C = (P._baca(CONTOH, f) for f in ("nilai.json", "centang.json"))

    def coba(self, nilai=None, centang=None, LL=None, **o):
        """isi yang belum lulus. nilai dan centang: perubahan dari yang benar"""
        N, C = copy.deepcopy(self.N), dict(self.C); (nilai or (lambda n: None))(N); C.update(centang or {})
        with tempfile.TemporaryDirectory() as d:
            simpan(N, d, "nilai.json"); simpan({k: v for k, v in C.items() if v is not None}, d, "centang.json")
            try: return P.gerbang(LL or self.LL, d, ada=R.ADA, **o)
            except P.BelumLulus as e: return "GAGAL " + str(e)

    def test_contoh_lulus(self): s = self.coba(); self.assertIn("10 lembar lulus", s); self.assertIn("Belum digambar: UM01", s)

    def test_nilai_wajib_jujur(self):
        a = "AR-0202"; U = lambda **k: lambda n: n[a].update(k)
        for nama, f, pesan in (("nol", U(paham=[2, 2, 2, 2, 0]), "ada yang nol"), ("kurang dari 8", U(teknis=[1, 1, 1, 2, 2]), "cuma 7 dari 10"), ("tanpa alasan", U(alasan="oke"), "alasannya belum ditulis"), ("angka ngasal", U(paham=[10]), "harus lima angka"), ("belum dinilai", lambda n: n.pop(a), "belum dilihat"), ("penilainya tidak ditulis", U(oleh=""), "siapa yang menilai")):
            with self.subTest(nama): self.assertIn(pesan, self.coba(f))

    def test_set_lapangan_dinilai_orang_lain(self):
        oleh = lambda siapa: lambda n: [v.update(oleh=siapa) for v in n.values()]; gambar, lain = oleh("penggambar"), oleh("sesi penilai 1 Jan"); sendiri = "dinilai penggambarnya sendiri"
        self.assertIn("10 lembar masih " + sendiri, self.coba(gambar)); self.assertNotIn(sendiri, self.coba(lain)); self.assertIn(sendiri, self.coba(gambar, lengkap=True)); self.assertNotIn(sendiri, self.coba(lain, lengkap=True))
        self.assertNotIn(sendiri, self.coba())                               # contohnya sendiri juga dinilai orang lain, sejak 2 Jan 2027

    def test_perintah(self):
        self.assertIn("DN11", P._utama(["ceklis", "denah"])); self.assertNotIn("PT03", P._utama(["ceklis", "denah"])); self.assertEqual(P._utama(["pertanyaan"]).count("\n"), 10); self.assertIn("tidak kenal: ngawur", P._utama(["ceklis", "ngawur"]))
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("harus dijawab", P._utama(["kosong", d, "denah"])); C = P._baca(d, "centang.json"); self.assertIn("DN06", C); self.assertNotIn("DN11", C); self.assertNotIn("PT04", C); self.assertIn("sudah ada", P._utama(["kosong", d, "denah"]))

    def test_gambar_berubah_nilainya_hangus(self):
        LL = [f() for f in R.SEMUA.values()]
        with LL[0].lapis("NOTASI"): LL[0].garis(300, 200, 301, 200, G["sedang"])
        self.assertIn("berubah sejak dinilai", self.coba(LL=LL))

    def test_centang_wajib_ada_buktinya(self):
        for nama, c, pesan in (("kosong", None, "DN06 belum dijawab"), ("cuma ya", "ya", "jawabannya harus"), ("lembar khayalan", "ya, AR-0299", "lembarnya tidak ada"), ("lembar salah kelompok", "ya, AR-1201", "bukan denah"), ("alasan pura-pura", "tidak ada: belum sempat digambar", "bukan tidak ada")):
            with self.subTest(nama): self.assertIn(pesan, self.coba(centang={"DN06": c}))

    def test_set_penuh_tidak_boleh_bolong(self):
        s = self.coba(lengkap=True); self.assertIn("belum ada lembar", s); self.assertIn("masih utang", s); self.assertIn("lembar induknya belum ada", self.coba(lengkap=True, LL=[l for l in self.LL if l.no != "AR-1001"]))

    def test_kirim_nolak_yang_belum_lulus(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "lembar.json")
            with self.assertRaises(P.BelumLulus): kirim(self.LL, f, ada=R.ADA)
            self.assertFalse(os.path.exists(f)); self.assertIn("belum dilihat", kirim(self.LL, f, draf=True, ada=R.ADA)); self.assertFalse(any("gerbang" in l for l in P._baca(f)["lembar"]))

    def test_hasilnya_dicatat_di_proyek(self):
        """checklist 7 tahap butir 5.5 cuma percaya catatan ini, jadi set yang ditolak tidak boleh kelihatan lulus"""
        with tempfile.TemporaryDirectory() as d:
            f, p = os.path.join(d, "lembar.json"), os.path.join(d, "_serasa"); m = os.path.join(p, "viewport", "elemen.json"); os.makedirs(os.path.dirname(m)); simpan([{"k": "W-1"}], m); sidik = hashlib.md5(open(m, "rb").read()).hexdigest()[:12]
            kirim(self.LL, f, folder=CONTOH, ada=R.ADA, proyek=p); j = P._baca(p, "periksa_gambar.json"); self.assertEqual((j["lulus"], j["lengkap"], j["sidik"]), (True, False, sidik)); self.assertEqual([q["no"] for q in j["lembar"]], [l.no for l in self.LL])
            for q in j["lembar"]: self.assertTrue(q["cap"] and q["oleh"]); self.assertGreaterEqual(min(q["paham"], q["teknis"]), 8)
            kirim(self.LL, f, draf=True, ada=R.ADA, proyek=p); j = P._baca(p, "periksa_gambar.json"); self.assertFalse(j["lulus"]); self.assertEqual({q["cap"] for q in j["lembar"]}, {None}); self.assertEqual({q["paham"] for q in j["lembar"]}, {0})

    def test_layout_tahu_mana_yang_lulus(self):
        if not shutil.which("ruby"): self.skipTest("ruby tidak ada")
        def jalan(D):
            simpan(D, f); r = subprocess.run(["ruby", "-W0", os.path.join(SINI, "layout_tiruan.rb"), f], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr); return json.loads(r.stdout)
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "lembar.json"); kirim(self.LL, f, folder=CONTOH, ada=R.ADA); D = P._baca(f); self.assertTrue(all(h["cap"] for h in jalan(D).values()))
            D["lembar"][0]["isi"].pop(); del D["lembar"][1]["gerbang"]; H = jalan(D); self.assertEqual([h["cap"] for h in H.values()], [False, False] + [True] * 8)


if __name__ == "__main__": unittest.main()
