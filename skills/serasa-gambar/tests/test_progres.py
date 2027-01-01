"""halaman progres dan jalan.py buat proyek apa pun, dites pakai folder kosong dan lembar karangan"""
import glob, json, os, subprocess, sys, tempfile, unittest
S = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"); C = sorted(glob.glob(os.path.join(os.path.dirname(S), "contoh", "lembar", "*.png")))


class Progres(unittest.TestCase):
    def setUp(s):
        s.d = tempfile.mkdtemp(); os.makedirs(s.d + "/keluar"); json.dump([dict(no=n, judul="Lembar " + n, skala="1:50", kelompok="Denah", jalur=j) for n, j in (("AR-0001", "denah"), ("AR-0002", "denah"), ("ST-0001", "struktur"))], open(s.d + "/daftar.json", "w"))
    def lari(s, *a, alat="progres.py"): r = subprocess.run([sys.executable, os.path.join(S, alat), "--di", s.d, *a], capture_output=True, text=True); return r.returncode, r.stdout, r.stderr
    def taruh(s, no, i=0):
        with open(C[i], "rb") as a, open("%s/keluar/%s.png" % (s.d, no), "wb") as b: b.write(a.read())
    def status(s): return {q["no"]: q for q in json.load(open(s.d + "/progres/status.json"))["lembar"]}
    def terbit(s, *a): k, o, e = s.lari(*a); s.assertEqual(k, 0, e); L = [q["as"] for b in o.splitlines() for q in json.loads(b)]; s.lari("--sudah-terbit"); return L

    def test_pasang(s):
        s.assertEqual(s.lari("--pasang", "Rumah Contoh")[0], 0); h = open(s.d + "/progres/index.html").read(); s.assertIn("<title>Progres gambar kerja Rumah Contoh</title>", h); s.assertNotIn("{{", h)
        s.assertNotEqual(s.lari("--pasang", "Rumah Lain")[0], 0)                                       # yang sudah ada tidak ditimpa
    @unittest.skipUnless(len(C) > 1, "lembar contohnya belum ada")
    def test_cuma_yang_berubah(s):
        s.taruh("AR-0001"); L = s.terbit(); s.assertTrue(any(q.startswith("g/AR-0001-") for q in L)); q = s.status(); s.assertEqual((q["AR-0001"]["status"], q["AR-0002"]["status"]), (2, 0)); s.assertEqual(s.terbit(), [])
        s.taruh("AR-0001", 1); s.taruh("AR-0002"); lama = q["AR-0001"]["g"]; L = s.terbit("--baru-saja"); s.assertFalse(any("AR-0001" in q for q in L)); s.assertTrue(any("AR-0002" in q for q in L)); s.assertEqual(s.status()["AR-0001"]["g"], lama)
        L = s.terbit("--baru-saja", "AR-0001"); s.assertTrue(any("AR-0001" in q for q in L)); s.assertNotEqual(s.status()["AR-0001"]["g"], lama)
    @unittest.skipUnless(len(C) > 1, "lembar contohnya belum ada")
    def test_yang_belum_dilihat_nggak_ikut(s):
        s.taruh("AR-0001"); s.taruh("AR-0002", 1); s.lari()                                            # dua-duanya sudah pernah digarap, belum ada yang tampil
        L = s.terbit("--baru-saja", "AR-0001"); s.assertTrue(any("AR-0001" in q for q in L)); s.assertFalse(any("AR-0002" in q for q in L)); s.assertNotIn("g", s.status()["AR-0002"])
        json.dump(["AR-0001", "AR-0002"], open(s.d + "/keluar/tahan.json", "w")); s.lari(); q = s.status(); s.assertIn("g", q["AR-0001"]); s.assertNotIn("g", q["AR-0002"])      # yang sudah tampil nggak ikut ditarik
    @unittest.skipUnless(C, "lembar contohnya belum ada")
    def test_lolos_cek_butuh_nilai(s):
        s.taruh("ST-0001")
        for n, harus in ((None, 2), ({"paham": 9, "teknis": 7}, 2), ({"paham": 9, "teknis": 8}, 3)):
            json.dump(dict(status="Lolos cek", salah=[], nilai=n or {}), open(s.d + "/keluar/ST-0001.json", "w")); s.lari(); s.assertEqual(s.status()["ST-0001"]["status"], harus)
    def test_kiriman_besar_halamannya_tetap_utuh(s):
        """tiap kiriman muat di batasnya, dan gambar yang lagi ditunjuk halaman selalu ada di versi itu"""
        sys.path.insert(0, S); import progres as p
        nama = lambda v, n: ["%s/AR-%04d-%s.webp" % (k, i, v) for k in "gk" for i in range(n)]
        for n, besar in ((3, 1), (100, 1), (138, 300000), (150, 1)):
            lama, baru = nama("lama", n), nama("baru", n); ada = set(lama) | set(p.HALAMAN); tunjuk = set(lama)
            for isi, cabut in p.bagi(sorted(baru + ["status.json"]), sorted(lama), dict.fromkeys(ada, "x"), lambda q: besar):
                s.assertLessEqual(len(isi) + len(cabut), 256); s.assertLessEqual(len(isi) * besar, 64 << 20); ada = (ada | set(isi)) - set(cabut); s.assertLessEqual(len(ada), 512)
                if "status.json" in isi: tunjuk = set(baru)
                s.assertLessEqual(tunjuk, ada)
            s.assertEqual(ada, set(baru) | set(p.HALAMAN))
        s.assertEqual(len(p.bagi(nama("baru", 3) + ["status.json"], nama("lama", 3), dict.fromkeys(nama("lama", 3), "x"), lambda q: 1)), 1)      # yang kecil tetap sekali kirim
        s.assertIn("index.html", p.bagi(sorted(nama("baru", 138) + list(p.HALAMAN)), [], {}, lambda q: 1)[0][0])                              # halaman baru: index.html di kiriman pertama
        s.assertIsNone(p.bagi(nama("baru", 250) + ["status.json"], nama("lama", 250), dict.fromkeys(nama("lama", 250), "x"), lambda q: 1))     # kebesaran: bilang, bukan maksa
    def test_kabar_dan_nama_jalur(s):
        json.dump({"denah": "Denah dan situasi"}, open(s.d + "/jalur_nama.json", "w")); s.assertEqual(s.lari("--kabar", "denah", "Lagi denah lantai 1", alat="jalan.py")[0], 0); s.lari(); J = {q["id"]: q for q in json.load(open(s.d + "/progres/status.json"))["jalur"]}
        s.assertEqual((J["denah"]["nama"], J["denah"]["lagi"], J["struktur"]["nama"]), ("Denah dan situasi", "Lagi denah lantai 1", "Struktur"))

    def test_semua_dikeluarin_ulang(s):
        ubah = lambda x: open(s.d + "/a_uji.py", "w").write("from lembar import Lembar\ndef f(no, t):\n    L = Lembar(no, 'LEMBAR UJI ' + t, '1:50', 'denah'); return L\ndef rusak(): raise ValueError('data belum ada')\nLEMBAR = {'AR-0001': lambda: f('AR-0001', 'TETAP'), 'AR-0002': lambda: f('AR-0002', '%s')}\n" % x + ("LEMBAR['ST-0001'] = rusak\n" if x == "TIGA" else ""))
        ubah("SATU"); k, o, e = s.lari("--semua", "2", alat="jalan.py"); s.assertEqual(k, 0, o + e); s.assertIn("2 lembar keluar, 0 gagal, 2 berubah", o)
        ubah("DUA"); o = s.lari("--semua", "2", alat="jalan.py")[1]; s.assertIn("0 gagal, 1 berubah", o); s.assertIn("AR-0002 (2)", o); s.assertNotIn("AR-0001 (", o.split("berubah, ")[1])
        ubah("TIGA"); k, o, e = s.lari("--semua", "2", alat="jalan.py"); s.assertEqual(k, 1); s.assertIn("2 lembar keluar, 1 gagal", o); s.assertIn("gagal: ST-0001", o)

    @unittest.skipUnless(C, "lembar contohnya belum ada")
    def test_nilai_dari_yang_bukan_penggambar(s):
        s.taruh("AR-0001"); open(s.d + "/keluar/AR-0001.svg", "w").write("<svg>1</svg>"); json.dump(dict(status="Preview", salah=[]), open(s.d + "/keluar/AR-0001.json", "w")); sd = s.lari("sidik", "AR-0001", alat="nilai.py")[1].split()[1]
        baik = dict(sidik=sd, oleh="penilai denah", paham=[2] * 5, teknis=[2, 2, 2, 2, 1], alasan="Kelihatan denah lantai satu, dinding dan bukaannya jelas.", salah=[dict(di="kiri", apa="satu ukuran belum ada", harus="tulis 1200")])
        def catat(**o): json.dump({"AR-0001": {**baik, **o}}, open(s.d + "/n.json", "w")); return s.lari("catat", "n.json", alat="nilai.py")[1]
        for o in (dict(sidik="x"), dict(oleh="penggambar"), dict(paham=[2, 2]), dict(alasan="ok"), dict(salah=[])): s.assertIn("ditolak", catat(**o), o)
        s.assertIn("1 dinilai, 1 lolos", catat()); s.lari(); s.assertEqual(s.status()["AR-0001"]["status"], 3); s.assertIn("lolos: 1", s.lari("rekap", alat="nilai.py")[1])
        json.dump(dict(status="Preview", salah=[]), open(s.d + "/keluar/AR-0001.json", "w")); s.lari(); s.assertEqual(s.status()["AR-0001"]["status"], 2)      # render ulang menghapus nilainya dari status
        s.assertIn("disamakan: 1 lembar", s.lari("rekap", alat="nilai.py")[1]); s.lari(); s.assertEqual(s.status()["AR-0001"]["status"], 3); s.assertNotIn("disamakan", s.lari("rekap", alat="nilai.py")[1])
        s.assertIn("0 lolos", catat(salah=[dict(baik["salah"][0], wajib=True)])); s.lari(); s.assertEqual(s.status()["AR-0001"]["status"], 2)
        gambar = lambda x: '<svg xmlns="http://www.w3.org/2000/svg" width="1680" height="1680" viewBox="0 -61.5 420 420"><path d="M10 10L400 10" fill="none" stroke="#000" stroke-width=".5"/><text x="20" y="40" font-size="5" fill="#000">%s</text></svg>' % x
        def ubah(x): open(s.d + "/keluar/AR-0001.svg", "w").write(gambar(x))
        ubah("LEBAR 900"); baik["sidik"] = s.lari("sidik", "AR-0001", alat="nilai.py")[1].split()[1]; catat(); s.assertIn("sama persis", s.lari("beda", "AR-0001", alat="nilai.py")[1])
        ubah("LEBAR 800"); s.assertIn("berubah sesudah dinilai: 1", s.lari("rekap", alat="nilai.py")[1]); o = s.lari("beda", "AR-0001", alat="nilai.py")[1]
        for q in ("0 garis atau bidang hilang, 0 baru", "tulisan hilang: LEBAR 900", "tulisan baru: LEBAR 800"): s.assertIn(q, o)
        s.assertTrue(os.path.exists(s.d + "/keluar/beda/AR-0001.png"))

    @unittest.skipUnless(C, "lembar contohnya belum ada")
    def test_ganti_kop_nilainya_tetap(s):
        """tanggal dan revisi ditulis paling akhir. Nilainya pindah cuma kalau yang berubah di kop, kotak CATATAN dihitung isi gambar"""
        s.taruh("AR-0001"); json.dump(dict(status="Preview", salah=[]), open(s.d + "/keluar/AR-0001.json", "w")); T = lambda x, y, t: '<text x="%s" y="%s" font-size="3" fill="#000">%s</text>' % (x, y, t)
        def ubah(*q): open(s.d + "/keluar/AR-0001.svg", "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 297"><path d="M10 10L400 10" stroke="#000"/>%s</svg>' % "".join(T(*i) for i in q))
        ruang, tgl, tunda = (20, 40, "KAMAR"), (371, 289, "TGL 30-12"), (372, 20, "TANGKI DITUNDA"); ubah(ruang, tgl, tunda); sd = s.lari("sidik", "AR-0001", alat="nilai.py")[1].split()[1]
        json.dump({"AR-0001": dict(sidik=sd, oleh="penilai denah", paham=[2] * 5, teknis=[2] * 5, alasan="Kelihatan denah lantai satu, dinding dan bukaannya jelas.", salah=[])}, open(s.d + "/n.json", "w")); s.lari("catat", "n.json", alat="nilai.py")
        K = lambda: s.lari("kop", alat="nilai.py")[1]
        ubah(ruang, (371, 289, "TGL 05-01"), tunda); s.assertIn("dipindah: 1  AR-0001", K()); s.assertIn("lolos: 1", s.lari("rekap", alat="nilai.py")[1])
        for q in (((20, 40, "DAPUR"), tgl, tunda), (ruang, tgl, (372, 20, "TANGKI DIPASANG"))): ubah(*q); s.assertIn("dipindah: 0", K()); s.assertIn("berubah sesudah dinilai: 1", s.lari("rekap", alat="nilai.py")[1])

    def test_judul_kop_angkanya_tidak_lepas(s):
        sys.path.insert(0, S); from lembar import potong_judul
        for t, h in (("DENAH KOLOM LANTAI 1", "DENAH KOLOM\nLANTAI 1"), ("BESI TANGGA KE ROOFTOP", "BESI TANGGA\nKE ROOFTOP"), ("DENAH SLOOF", "DENAH SLOOF"), ("SUDAH\nDUA BARIS YANG DITULIS SENDIRI", "SUDAH\nDUA BARIS YANG DITULIS SENDIRI")): s.assertEqual(potong_judul(t), h)


if __name__ == "__main__": unittest.main()
