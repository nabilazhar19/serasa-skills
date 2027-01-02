"""Uji daftar potong besi: panjang potong dihitung tangan, rumus sambungan dibandingin ke tulangan.cjs, dan daftar potong 12 m dicek potongan demi potongan.
Semua angkanya rumah buatan. python3 skills/serasa-gambar/tests/test_bbs.py"""
import collections, itertools, json, math, os, random, shutil, subprocess, sys, unittest

SINI = os.path.dirname(os.path.abspath(__file__)); SK = os.path.dirname(SINI); sys.path[:0] = [os.path.join(SK, "scripts")]
import bbs as B, periksa as P
from lembar import Lembar

TULANGAN = os.path.join(os.path.dirname(SK), "serasa-os", "scripts", "tulangan.cjs")
# rumah buatan: tiga tahap cor, satu diameter
TAHAP = [("1", {3400: 14, 3100: 10, 2750: 6, 1150: 9}), ("2", {7600: 4, 1850: 8, 1450: 11}), ("3", {3650: 12, 1250: 5, 480: 31, 290: 40})]


def bfd(C, stok=B.STOK):
    """pembanding yang ditulis terpisah: best fit decreasing biasa. Jumlah batangnya nggak boleh lebih sedikit dari hasil potong_batang"""
    sisa = []
    for L in sorted(C, reverse=True):
        for _ in range(C[L]):
            muat = [i for i, s in enumerate(sisa) if s >= L]
            if muat: sisa[min(muat, key=lambda i: sisa[i])] -= L
            else: sisa.append(stok - L)
    return len(sisa)


def acak(benih, macam=9, paling=14): r = random.Random(benih); return {r.randrange(26, 1100) * 10: r.randrange(1, paling) for _ in range(macam)}
def isi(P_): h = collections.Counter(); [h.update({L: k * p["n"]}) for p in P_ for L, k in p["isi"].items()]; return dict(h)


class Bentuk(unittest.TestCase):
    def test_lurus(self): self.assertEqual(B.potong(B.lurus(13, 3000)), 3000)

    def test_kaki_90(self):
        # D13: jari-jari dalam 39, luar 52. Busur sumbu 45,5 x pi/2 = 71,5. 2000 + 210 - 2 x 52 + 71,5 = 2177,5, dibulatkan ke atas 2180
        b = B.berkaki(13, 2000, kanan=True); self.assertEqual(b["sisi"], [2000, 210]); self.assertAlmostEqual(B.panjang(b), 2177.47, 1); self.assertEqual(B.potong(b), 2180)

    def test_sengkang(self):
        # Ø8 70x170: keliling 480, tiga tekukan 3 x (31,4 - 48), dua kait 2 x (47,1 + 75 - 24) = 626,5, dibulatkan ke atas kelipatan 5
        b = B.bentuk(8, [70, 170], None, [[135, B.ekor(8)]] * 2, tutup=True, sengkang=True); self.assertAlmostEqual(B.panjang(b), 626.5, 1); self.assertEqual(B.potong(b), 630)

    def test_kait_180(self):
        # D13: busur 45,5 x pi = 142,9, ekor 65, dikurangi 52. 1000 + 155,9 = 1155,9
        b = B.bentuk(13, [1000], None, [None, [180, B.ekor(13, 180)]]); self.assertAlmostEqual(B.panjang(b), 1155.94, 1); self.assertEqual(B.potong(b), 1160)

    def test_potong_tidak_kurang(self):
        """panjang potong nggak pernah lebih pendek dari panjang sumbunya, dan nggak pernah lebih dari jumlah sisi luarnya ditambah kait"""
        for d in (8, 10, 13, 16, 19):
            for s in ([600, 900], [300, 1200, 300], [210, 4000, 210]):
                b = B.bentuk(d, s); self.assertGreaterEqual(B.potong(b), B.panjang(b)); self.assertLess(B.panjang(b), sum(s))

    def test_besi_u_rebah(self):
        """besi U panjang yang dipasang rebah: panjang potongnya dihitung tangan, gambarnya dari atas (dua kaki dan lengkung), dan dua ukurannya ketulis di dalam selnya"""
        # D10: luar 40, sumbu 35. 735 + 80 + 735 - 2 x (80 - 55,0) = 1500
        for u in ("kanan", "kiri"):
            b = B.bentuk(10, [735, 80, 735], u=u); self.assertAlmostEqual(B.panjang(b), 1499.96, 1); self.assertEqual(B.potong(b), 1500); self.assertEqual(B.cek_bentuk(b), [])
            l = Lembar("ST-9999", "UJI", "-", "str_bbs", {}); B.gambar_besi(l, (20, 20, 80, 26), b); g = [o for o in l.B if o["j"] == "poli" and o.get("tag") == "bentuk besi"]; self.assertEqual(len(g), 1); P_ = g[0]["p"]; self.assertAlmostEqual(P_[0][0], P_[-1][0], 6); self.assertGreater(abs(P_[0][1] - P_[-1][1]), 1); far = max if u == "kanan" else min
            self.assertEqual(far(range(len(P_)), key=lambda i: P_[i][0]) not in (0, len(P_) - 1), True); T = self.__class__.kotak(l); self.assertEqual(sorted(t for t, _ in T), ["735", "U 80"]); self.assertTrue(all(20 <= k[0] and k[2] <= 80 and 20 <= k[1] and k[3] <= 26 for _, k in T), T)

    @staticmethod
    def kotak(l): return [(o["s"], (x, o["y"] - h / 2, x + w, o["y"] + h / 2)) for o in l.B if o["j"] == "teks" and o.get("tag") == "bbs" for h in [o.get("h") or B.H["kecil"]] for w in [B.lebar(o["s"], h)] for x in [o["x"] - {"l": 0, "c": w / 2, "r": w}[o["a"][1]]]]

    def test_tekukan_yang_tidak_muat(self):
        self.assertEqual(B.cek_bentuk(B.bentuk(10, [300, 400, 300])), []); self.assertTrue(any("lebih pendek" in q for q in B.cek_bentuk(B.bentuk(10, [300, 60, 300]))))
        self.assertTrue(any("lebih dari batang" in q for q in B.cek_bentuk(B.lurus(13, 12500))))

    def test_kait_balok_ikut_tinggi(self): self.assertEqual((B.sudut_kait(13, 300), B.sudut_kait(13, 250)), (90, 180))

    def test_rumus_sama_dengan_tulangan(self):
        if not shutil.which("node"): self.skipTest("node tidak ada")
        A = [(d, fc, fy, atas) for d in (10, 13, 16, 19, 22, 25) for fc in (20, 25, 30, 35) for fy in (280, 400, 420) for atas in (False, True)]
        js = "const t=require(%s);console.log(JSON.stringify(%s.map(([d,c,y,a])=>[t.lewatan(d,c,y,a),t.kait(d,c,y,false)])))" % (json.dumps(TULANGAN), json.dumps(A)); r = subprocess.run(["node", "-e", js], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr)
        for (d, fc, fy, atas), (lap, kait) in zip(A, json.loads(r.stdout)): self.assertEqual(B.lewatan(d, fc, fy, atas), lap, (d, fc, fy, atas)); self.assertAlmostEqual(B.kait_masuk(d, fc, fy), kait, 6)


class Sengkang(unittest.TestCase):
    def test_jarak(self):
        for L in (600, 1450, 2150, 3300, 5025):
            for s1, s2 in ((50, 100), (75, 150), (150, 200), (150, 150)):
                q = B.posisi_sengkang(L, s1, s2); x = [v for v, _ in q]; self.assertEqual(x, sorted(x)); self.assertAlmostEqual(x[0], 50); self.assertAlmostEqual(x[-1], L - 50)
                for (a, i), (b, j) in zip(q, q[1:]): self.assertLessEqual(b - a, (s1 if i == j == 1 and b <= L / 4 + s1 else s2) + 1e-6, (L, s1, s2, a))
                self.assertEqual(B.sengkang_balok(L, s1, s2), (sum(j == 1 for _, j in q), sum(j == 2 for _, j in q)))

    def test_kantilever_rapat_semua(self): q = B.posisi_sengkang(1800, 75, 150, rapat=True); self.assertTrue(all(j == 1 for _, j in q)); self.assertLessEqual(max(b[0] - a[0] for a, b in zip(q, q[1:])), 75)

    def test_daerah_rapat_dua_kali_tinggi(self):
        """bentang 2400 balok setinggi 400: seperempat bentang cuma 600, daerah rapatnya harus 800. Bentang 4000: seperempatnya 1000, itu yang dipakai"""
        for L, u, rapat_ in ((2400, 800, 800), (4000, 800, 1000)):
            q = B.posisi_sengkang(L, 100, 150, tumpuan=u); x = [v for v, _ in q]; self.assertTrue(all(b - a <= 100 + 1e-6 for a, b in zip(x, x[1:]) if b <= rapat_)); self.assertTrue(all(b - a <= 150 + 1e-6 for a, b in zip(x, x[1:])))
        self.assertGreater(len(B.posisi_sengkang(2400, 100, 150, tumpuan=800)), len(B.posisi_sengkang(2400, 100, 150))); self.assertEqual(B.posisi_sengkang(2400, 150, 150, tumpuan=800), B.posisi_sengkang(2400, 150, 150))      # jarak yang sama semua nggak kena

    def test_kolom(self):
        """kolom 3000: daerah ujung 750. Hitungan tangan: 50 sampai 750 tujuh jarak 100, 750 sampai 2250 sepuluh jarak 150, tujuh lagi sampai 2950. Jadi 24 jarak, 25 sengkang"""
        Z = B.zona_kolom([(0, 3000)]); self.assertEqual(Z, [(0, 750, 1), (750, 2250, 2), (2250, 3000, 1)]); q = B.posisi_sengkang_kolom(Z, 100, 150); x = [v for v, _ in q]; self.assertEqual((x[0], x[-1], len(x)), (50, 2950, 25)); self.assertEqual(sum(B.sengkang_kolom(Z, 100, 150)), 25)
        for p, r, j in Z: self.assertTrue(all(b - a <= (100 if j == 1 else 150) + 1e-6 for a, b in zip(x, x[1:]) if a >= p - 1e-6 and b <= r + 1e-6))
        self.assertIn(750, x); self.assertIn(2250, x)                          # di batas dua daerah selalu ada satu
        self.assertEqual(B.zona_kolom([(0, 900)]), [(0, 900, 1)]); self.assertEqual(sum(B.sengkang_kolom([(0, 90, 1)], 100, 150)), 1); self.assertEqual(B.zona_kolom([(0, 2000), (2400, 5400)], [(2000, 2400)])[2:4], [(1500, 3150, 1), (3150, 4650, 2)])      # balok di tengah kolom ikut rapat


class Kait(unittest.TestCase):
    def test_faktor(self):
        # D13, fc 25, fy 400: 0,24 x 400 x 13 / 5 = 249,6. Selimut samping 65: x 0,7 = 174,7. Dikurung sengkang juga: x 0,8 = 139,8, tapi paling pendek tetap 150
        self.assertAlmostEqual(B.kait_masuk(13), 249.6); self.assertAlmostEqual(B.kait_masuk(13, selimut=.7), 174.72); self.assertEqual(B.kait_masuk(13, selimut=.7, ikat=.8), 150); self.assertAlmostEqual(B.kait_masuk(19), 364.8)

    def test_tegangan(self): self.assertAlmostEqual(B.tegangan_kait(100, 13), 400 * 100 / 249.6); self.assertEqual(B.tegangan_kait(300, 13), 400); self.assertAlmostEqual(B.tegangan_kait(100, 13, selimut=.7), 400 * 100 / 174.72)

    def test_kait_dua_lapis(self):
        """dua besi atas D13 di x yang sama, lapis kedua 38 lebih rendah. Dua-duanya berkait 180 tegak: kait lapis pertama nembus batang lapis kedua. Lapis pertama direbahkan ke luar: lega"""
        e = B.ekor(13, 180); dua = B.sumbu_kait(0, -38, 13, e); self.assertTrue(B.kait_bentrok([(B.sumbu_kait(0, 0, 13, e), 13), (dua, 13)])); self.assertEqual(B.kait_bentrok([(B.sumbu_kait(0, 0, 13, e, miring=90), 13), (B.sumbu_kait(0, -38, 13, e, miring=90), 13)]), [])
        self.assertEqual(B.kait_bentrok([([(0, 0, 0), (100, 0, 0)], 13), ([(0, 13, 0), (100, 13, 0)], 13)]), []); self.assertEqual(B.kait_bentrok([([(0, 0, 0), (100, 0, 0)], 13), ([(50, -50, 10), (50, 50, 10)], 13)]), [(0, 1, 3)])      # nempel bukan bentrok, silang yang jaraknya 10 tembus 3


class Pemeriksa(unittest.TestCase):
    """tiap pemeriksa punya contoh yang bener (diam) dan contoh yang sengaja salah (ketangkep)"""
    def test_sama(self):
        D = [("X.1", "+3.140", "L1"), ("X.1", "+3.140", "L2"), ("X.2", "+2.370", "L1")]; self.assertEqual(B.cek_sama(D), []); R = B.cek_sama(D + [("X.1", "+3.145", "L3")]); self.assertEqual(len(R), 1); self.assertTrue(all(q in R[0] for q in ("X.1", "+3.140 di L1/L2", "+3.145 di L3")))
        self.assertEqual(len(B.cek_sama([("1A", "D13", "L1"), ("1A", "D16", "L2")], "diameter nomor")), 1)

    def test_lingkaran_nomor(self):
        for r, h in ((1.65, 1.6), (1.75, 1.7), (1.8, 1.6)):                     # sudut tulisannya paling dekat 0,3 dari garis lingkarannya
            for n in ("1", "1A", "5B", "10"): self.assertEqual(B.lonjong(n, r, h), 0, n)
            for n in ("100", "11A", "23B"): p = B.lonjong(n, r, h); self.assertGreater(p, .2); self.assertAlmostEqual(p + math.sqrt(r * r - h * h / 4) - B.lebar(n, h) * 1.05 / 2, .3)
        l = Lembar("ST-9999", "UJI", "-", "str_bbs", {}); B.bulat_nomor(l, 50, 50, "11A", dari=(50, 60)); B.bulat_nomor(l, 80, 50, "11A", dari=(95, 50)); g = [o["p"] for o in l.urut() if o["j"] == "poli" and len(o["p"]) == 2 and o.get("c") == B.MERAH]; p = B.lonjong("11A")
        self.assertEqual(len(g), 2); self.assertAlmostEqual(g[0][1][1], 51.65); self.assertAlmostEqual(g[1][1][0], 80 + p + 1.65)      # garisnya berhenti di tepi, dari atas dan dari samping

    def test_nomor(self):
        D = [("K", "1", (13, 3000)), ("K", "2", (8, 640)), ("L", "1", (16, 900))]; self.assertEqual(B.cek_nomor(D), []); self.assertEqual(B.cek_nomor(D + D), [])      # sengkang yang sama di dua tahap cor
        S = D + [("K", "1", (13, 3200))]; R = B.cek_nomor(S); self.assertEqual(len(R), 1); self.assertIn("K nomor 1 dipakai 2", R[0]); self.assertEqual(B.cek_nomor(S, [("K", "1")]), []); self.assertEqual(len(B.cek_nomor(S, [("L", "1")])), 1)

    def test_batas_sengkang(self):
        # kolom 3000 yang sama dengan test_kolom: cuma 25 yang pas. Bentang 1000 jarak 150: 900 / 150 = 6 jarak, 7 sengkang
        self.assertEqual(B.batas_sengkang([(750, 100), (1500, 150), (750, 100)]), (25, 25)); self.assertEqual(B.batas_sengkang([(1000, 150)]), (7, 7)); self.assertEqual(B.batas_sengkang([(80, 100)]), (1, 1)); self.assertEqual(B.batas_sengkang([(75, 50)]), (1, 2))
        for L in range(600, 6000, 137):                                       # pembagi yang dipakai buat tabel selalu masuk batasnya
            u = max(L / 4, 500); D = [(L, 100)] if L <= 2 * u else [(u, 100), (L - 2 * u, 150), (u, 100)]; a, b = B.batas_sengkang(D); self.assertLessEqual(a, b); n = sum(B.sengkang_kolom(B.zona_kolom([(0, L)]), 100, 150)); self.assertTrue(a <= n <= b, (L, a, n, b)); n = sum(B.sengkang_balok(L, 100, 150, tumpuan=500)); self.assertTrue(a <= n <= b, (L, a, n, b))

    def test_jumlah_sengkang(self):
        D = [(750, 100), (1500, 150), (750, 100)]; self.assertEqual(B.cek_jumlah_sengkang([("K", 25, D)]), [])
        for n in (24, 27): R = B.cek_jumlah_sengkang([("K", n, D), ("L", 7, [(1000, 150)])]); self.assertEqual(len(R), 1); self.assertIn("K: %d sengkang" % n, R[0])      # 27: tiap daerah dibulatin sendiri

    def test_keluar_beton(self):
        """balok 200x400 panjang 3000, sengkang Ø8, selimut 40, besi D13: sumbunya 54,5 dari muka samping, ujungnya paling dekat 40 dari muka ujung"""
        K = [("BALOK", 1, (0, 0, 0, 3000, 200, 400))]; d, c, y, z = 13, (48, 40), 54.5, 54.5; cek = lambda x0, x1, y=y, z=z, K=K, c=c: B.cek_keluar_beton([("B", d, c, [(x0, y, z), (x1, y, z)])], K); self.assertEqual(cek(40, 2960), []); self.assertEqual(len(cek(40, 2960, c=48)), 1)
        R = cek(54.5, 2990); self.assertEqual(len(R), 1); self.assertIn("selimutnya", R[0]); self.assertIn("X+", R[0]); R = cek(54.5, 3050); self.assertIn("keluar dari beton", R[0])      # ujungnya kedekatan, ujungnya nembus
        self.assertIn("X+", B.cek_keluar_beton([("KAKI", d, c, [(500, y, z), (2975, y, z), (2975, y, 200)])], K)[0]); self.assertEqual(B.cek_keluar_beton([("KAKI", d, c, [(500, y, z), (2945.5, y, z), (2945.5, y, 200)])], K), [])      # kaki 90 derajat: selimutnya dari muka luar tekukan
        self.assertIn("Y-", cek(54.5, 2945.5, y=40)[0]); self.assertIn("Z-", cek(54.5, 2945.5, z=30)[0]); self.assertEqual(cek(54.5, 3200, K=K + [("KOLOM", 1, (3000, -50, -500, 3300, 250, 900))]), [])      # masuk ke kolom di sebelahnya: sambungannya bukan muka beton
        self.assertTrue(cek(54.5, 3200, K=K + [("KOLOM", 1, (3000, -50, 100, 3300, 250, 900))]))      # kolomnya baru mulai di atas besinya

    def test_keluar_beton_lubang(self):
        try: from shapely.geometry import box
        except ImportError: self.skipTest("shapely tidak ada")
        g = box(0, 0, 3000, 2000).difference(box(1000, 500, 2000, 1500)); K = [("PLAT", 1, B.bidang(g, 0, 120, 0))]; P = lambda y: [("P", 10, 20, [(30, y, 25), (2970, y, 25)])]; self.assertEqual(B.cek_keluar_beton(P(300), K), []); self.assertIn("keluar", B.cek_keluar_beton(P(1000), K)[0])      # lewat lubangnya

    def test_stek(self):
        self.assertEqual(B.cek_stek([("K1", 500, 2950, 500), ("PENDEK", 320, 320, 500)]), []); R = B.cek_stek([("PENDEK", 500, 320, 500), ("KURANG", 400, 2950, 500)]); self.assertEqual(len(R), 2); self.assertIn("nggak muat", R[0]); self.assertIn("harusnya 500", R[1])

    def test_tahap(self):
        """plat tahap 2 yang besinya masuk 300 ke balok tahap 1"""
        K = [("BALOK", 1, (0, 0, 0, 200, 3000, 400)), ("PLAT", 2, (200, 0, 280, 2000, 3000, 400))]; P = [(60, 500, 340), (1900, 500, 340)]; self.assertEqual(B.tahap_pasang(B.titik_besi(P), 2, K), (1, "BALOK")); self.assertEqual(B.cek_tahap([("A", 1, P)], K), []); R = B.cek_tahap([("A", 2, P)], K); self.assertEqual(len(R), 1); self.assertIn("BALOK", R[0])
        self.assertEqual(B.cek_tahap([("A", 2, [(203, 500, 340), (1900, 500, 340)])], K), [])      # cuma nyentuh mukanya

    def test_jumlah_tiap_panjang(self):
        P = [(890, 12), (880, 2)]; r = lambda **x: {**dict(no=["3"], n=14, panjang_=P, potong="880 S.D. 890", t=5), **x}; b = lambda r: [dict(nama=["BALOK A"], baris=[r])]; self.assertEqual(len(B.cek_panjang(b(r()))), 2)      # cuma terpendek sampai terpanjang
        self.assertEqual(B.cek_panjang(b(B.panjang_beda(r(), P, 60))), []); self.assertEqual(len(B.cek_panjang(b(B.panjang_beda(r(n=15), P, 60)))), 1); self.assertEqual(B.cek_panjang(b(r()), ("3",)), [])
        Q = [(900 - 10 * i, i + 1) for i in range(6)]; q = B.panjang_beda(r(n=21), Q, 60); self.assertEqual(q["potong"], "LIHAT BAWAH"); self.assertTrue(q["daftar"]); self.assertGreater(q["t"], 5); self.assertEqual(B.cek_panjang(b({**q, "panjang_": Q})), []); self.assertEqual(B.tulis_panjang([(890, 2), (880, 1), (890.0, 3)]), ["5X890", "1X880"])


class KakiBersusun(unittest.TestCase):
    def test_mundur_berurutan(self):
        """dua lapis atas dan satu lapis bawah D13: yang paling luar masuk penuh, tiap lapis berikutnya mundur satu diameter"""
        o = B.kaki_bersusun([(295.5, 13, 210), (282.5, 13, 210)], [(54.5, 13, 210)], 350, 100); self.assertEqual([o[k][1] for k in ((1, 1), (1, 2), (2, 1))], [100, 87, 74]); self.assertTrue(all(s >= 40 for s, _ in o.values())); self.assertEqual(o[1, 1][0], 92); self.assertEqual(o[2, 1][0], 92)

    def test_kaki_keluar_beton(self):
        """contoh yang salah: lapis ketiga di balok setinggi 300. Kaki 210 dari tinggi 192,5 nembus muka bawah 11, yang dari 107,5 nembus muka atas 11"""
        o = B.kaki_bersusun([(243.5, 13, 210), (230.5, 13, 210), (192.5, 13, 210)], [(56.5, 13, 210), (69.5, 13, 210), (107.5, 13, 210)], 300, 100); self.assertEqual({k for k, (s, _) in o.items() if s < 20}, {(1, 3), (2, 3)}); self.assertEqual(o[1, 3][0], -11); self.assertEqual(o[2, 3][0], -11); self.assertEqual(o[2, 3][1], 35)


class Balok(unittest.TestCase):
    def balok(self, *bentang, atas=(2, 13), bawah=(2, 13), h=300, lebar=300):
        o = []; x = 0
        for i, L in enumerate(bentang): o.append(dict(nama="B%d" % (i + 1), x0=x, x1=x + L, y0=0, y1=h, atas=atas, bawah=bawah, ds=8, tumpuan=[(x, x + lebar, None), (x + L - lebar, x + L, None)], bebas=(False, False), muat=(4, 4), bentang=[(x + lebar, x + L - lebar)])); x += L - lebar
        return o

    def test_satu_bentang(self):
        R = B.deret_balok(self.balok(4300)); self.assertEqual(sorted((r["no"], r["n"], r["kiri"], r["kanan"]) for r in R), [(1, 2, "kait", "kait"), (2, 2, "kait", "kait")])
        for r in R: self.assertGreaterEqual(r["x0"], 50 - 5); self.assertLessEqual(r["x1"], 4300 - 50 + 5); self.assertEqual(r["bentuk"]["sudut"], [-90, -90])      # berhenti 50 dari tepi jauh kolom, kakinya 90 karena baloknya setinggi 300

    def test_menerus_lewat_kolom(self): R = B.deret_balok(self.balok(3300, 3600)); self.assertEqual({tuple(r["balok"]) for r in R}, {("B1", "B2")}); self.assertEqual(sum(r["n"] for r in R), 4)

    def test_batas_ujung(self):
        """penumpu kanannya lebih tipis dari baloknya: besi bawah berhenti 40 dari ujung baloknya sendiri (4000), besi atasnya tetap masuk penumpu. Di dua balok yang nyambung, besi yang dibatasi nggak diterusin ke sebelahnya"""
        D = self.balok(4300); D[0]["batas"] = {(2, True): (3960, "kait")}; R = {r["no"]: r for r in B.deret_balok(D)}; self.assertLessEqual(R[2]["x1"], 3960 + 1e-6); self.assertGreater(R[2]["x1"], 3949); self.assertEqual(R[2]["kanan"], "kait"); self.assertGreater(R[1]["x1"], 4200)
        D = self.balok(3300, 3600); D[0]["batas"] = {(2, True): (3250, "kait")}; D[1]["batas"] = {(2, False): (3050, "bebas")}; R = B.deret_balok(D); self.assertEqual({tuple(r["balok"]) for r in R if r["no"] == 1}, {("B1", "B2")}); self.assertEqual(sorted((tuple(r["balok"]), r["kiri"], r["kanan"]) for r in R if r["no"] == 2), [(("B1",), "kait", "kait"), (("B2",), "bebas", "kait")])
        self.assertEqual(next(r for r in R if r["balok"] == ["B2"] and r["no"] == 2)["bentuk"]["sudut"], [-90])      # ujung bebas besi bawah lurus, nggak berkait

    def test_lapis_dalam_lurus(self):
        """balok 150 x 250 isi empat besi: dua di pojok berkait 180, dua di lapis dalam lurus dan berhenti di belakang ekor kaitnya. Tanpa dalam_lurus keempatnya berkait. Jumlahnya nggak pernah berubah"""
        p = dict(atas=(4, 13), bawah=(2, 13), h=250); r = lambda D: sorted((q["n"], q["kiri"], q["kanan"]) for q in B.deret_balok(D) if q["no"] == 1)
        D = self.balok(4300, **p); self.assertEqual(r(D), [(4, "kait", "kait")]); D[0]["dalam_lurus"] = {(1, True): 2}; self.assertEqual(r(D), [(2, "kait", "dalam"), (2, "kait", "kait")])
        a, b = [next(q for q in B.deret_balok(D) if q["no"] == 1 and q["kanan"] == c) for c in ("kait", "dalam")]; self.assertEqual(B.belakang_ekor(13), 130); self.assertTrue(120 <= a["x1"] - b["x1"] <= 140); self.assertIsNone(b["bentuk"]["kait"][1]); self.assertGreater(a["x1"] - 7 * 13 / 2 - B.ekor(13, 180), b["x1"])
        D = self.balok(4300, 4300, **p); D[0]["atas"] = (2, 13); D[1]["dalam_lurus"] = {(1, True): 2, (1, False): 2}; R = [q for q in B.deret_balok(D) if q["no"] == 1]; self.assertEqual(sum(q["n"] for q in R if q["balok"] == ["B1", "B2"]), 2); self.assertEqual([(q["n"], q["kanan"]) for q in R if q["balok"] == ["B2"]], [(2, "dalam")])      # yang menerus dari balok sebelah = lapis luar, tetap berkait
        D = self.balok(2900, atas=(7, 13), bawah=(7, 13), h=300); D[0]["dalam_lurus"] = {(2, False): 5, (2, True): 5}; self.assertEqual(sorted((q["n"], q["kiri"], q["kanan"], len(q["bentuk"]["sisi"])) for q in B.deret_balok(D) if q["no"] == 2), [(2, "kait", "kait", 3), (5, "dalam", "dalam", 1)])      # balok 300 ke atas kakinya 90 derajat: aturannya sama

    def test_kaki_di_belakang_kaki(self):
        """balok 300, besi atas dan bawah berkaki di dua ujung. Kaki besi bawah berdiri di belakang kaki besi atas, jadi besi bawahnya lebih pendek sebanyak mundurnya di dua ujung. Tanpa mundur dua-duanya sama panjang: itu yang nggak bakal masuk"""
        D = self.balok(2900, atas=(4, 13), bawah=(4, 13), h=300, lebar=150); luar = lambda no: next(q["x1"] - q["x0"] for q in B.deret_balok(D) if q["no"] == no); self.assertEqual(luar(1), luar(2)); D[0]["mundur"] = {(2, False): 30, (2, True): 40}
        self.assertEqual(luar(1) - luar(2), 70); a, b = [next(q for q in B.deret_balok(D) if q["no"] == no) for no in (1, 2)]; self.assertEqual((a["n"], b["n"]), (4, 4)); self.assertTrue(b["x0"] - a["x0"] >= 28 and a["x1"] - b["x1"] >= 38); self.assertEqual(B.potong(a["bentuk"]) - B.potong(b["bentuk"]), 70)

    def test_sela_pasang(self):
        """batang yang dua ujungnya bengkok dipotong 10 lebih pendek, separuh di tiap ujung. Yang ujungnya lurus nggak ikut: ujung lurusnya bisa digeser"""
        D = self.balok(2900, atas=(4, 13), bawah=(4, 13), h=300, lebar=150); a = B.deret_balok(D)[0]; D[0]["sela"] = 10; b = B.deret_balok(D)[0]; self.assertEqual((a["x1"] - a["x0"]) - (b["x1"] - b["x0"]), 10); self.assertEqual(b["x0"] - a["x0"], 5)
        D = self.balok(4300, 4300); D[1]["atas"] = (4, 13); r = lambda: [(round(q["x0"], 1), round(q["x1"], 1)) for q in B.deret_balok(D) if "lurus" in (q["kiri"], q["kanan"])]; lama = r(); D[0]["sela"] = 10; self.assertTrue(lama); self.assertEqual(r(), lama)

    def test_lebih_panjang_dari_batang(self):
        """deretan 16 m: nggak ada potongan lebih dari 12 m, dan sambungannya menumpuk minimal sepanjang lewatan"""
        R = B.deret_balok(self.balok(4300, 4300, 4300, 4300)); self.assertTrue(all(B.potong(r["bentuk"]) <= B.STOK for r in R)); self.assertTrue(any(r["sambung"] for r in R))
        for no in (1, 2):
            for t in {t for r in R if r["no"] == no for t in r["sambung"]}: a, b = sorted((r for r in R if r["no"] == no and r["sambung"] == [t]), key=lambda r: r["x0"]); self.assertGreaterEqual(a["x1"] - b["x0"], B.lewatan(13, atas=no == 1) - 1e-6); self.assertEqual(a["n"], b["n"])


class Batang12(unittest.TestCase):
    def test_isi_terbaik_sama_dengan_coba_semua(self):
        for benih in range(25):
            r = random.Random(benih); C = {r.randrange(20, 400) * 10: r.randrange(1, 4) for _ in range(5)}; muat = r.randrange(200, 900) * 10
            semua = max(t for k in itertools.product(*[range(c + 1) for c in C.values()]) for t in [sum(L * n for L, n in zip(C, k))] if t <= muat); t, q = B.isi_terbaik(muat, C)
            self.assertEqual(t, semua, (benih, C, muat)); self.assertEqual(sum(L * k for L, k in q.items()), t); self.assertTrue(all(k <= C[L] for L, k in q.items()))

    def test_tiap_potongan_sekali(self):
        for benih in range(30):
            C = acak(benih); R = B.potong_batang(C); h = collections.Counter(); [h.update({L: n * k}) for n, q in R for L, k in q.items()]; self.assertEqual(dict(h), C); self.assertTrue(all(sum(L * k for L, k in q.items()) <= B.STOK for _, q in R))
            n = sum(n for n, _ in R); self.assertGreaterEqual(n, math.ceil(sum(L * c for L, c in C.items()) / B.STOK)); self.assertLessEqual(n, bfd(C) + 1); self.assertEqual(R, B.potong_batang(C))      # boleh lebih satu batang, imbalannya pola lebih sedikit. Hasilnya selalu sama

    def test_kasus_yang_pasti(self):
        self.assertEqual(B.potong_batang({4000: 9}), [(3, {4000: 3})]); self.assertEqual(B.potong_batang({}), []); self.assertEqual(sum(n for n, _ in B.potong_batang({7000: 3, 5000: 3})), 3)
        with self.assertRaises(ValueError): B.potong_batang({12010: 1})

    def test_rencana_tiga_tahap(self):
        R = B.rencana_potong(TAHAP); urut = [t for t, _ in TAHAP]; sumber = collections.Counter(); pakai = collections.Counter()
        for t, C in TAHAP: self.assertEqual(isi([p for p in R["pola"] if p["tahap"] == t]), C, t)
        for p in R["pola"]:
            self.assertEqual(sum(L * k for L, k in p["isi"].items()) + p["sisa"], p["stok"]); self.assertGreaterEqual(p["sisa"], 0); self.assertLessEqual(p["lanjut"], p["n"])
            if p["dari"] is None: self.assertEqual(p["stok"], B.STOK)
            else: self.assertLess(urut.index(p["dari"]), urut.index(p["tahap"])); self.assertGreaterEqual(p["stok"], B.SISA_PAKAI); pakai[p["dari"], p["stok"]] += p["n"]      # sisa cuma dari tahap yang lebih dulu
            sumber[p["tahap"], p["sisa"]] += p["n"]
        self.assertTrue(pakai, "contohnya harus ada sisa yang kepakai lagi")
        for k, n in pakai.items(): self.assertLessEqual(n, sumber[k], k)                                      # nggak ada sisa yang dipakai lebih dari yang ada
        baru = sum(p["n"] for p in R["pola"] if p["dari"] is None); self.assertEqual(baru, sum(R["batang"].values())); self.assertLessEqual(baru, sum(n for _, C in TAHAP for n, _ in B.potong_batang(C)))
        bersih = sum(L * c for _, C in TAHAP for L, c in C.items()); akhir = sum(p["sisa"] * (p["n"] - p["lanjut"]) for p in R["pola"]); self.assertEqual(baru * B.STOK, bersih + akhir)      # yang dibeli = yang terpasang + semua sisa
        self.assertEqual(sum(n for _, n, _ in R["sisa"]), sum(p["n"] - p["lanjut"] for p in R["pola"] if p["sisa"] >= B.SISA_PAKAI))

    def test_ragam_dan_sela(self):
        """paling banyak sekian ukuran yang beda di satu batang, dan tiap batang masih punya sisa buat tebal mata potong. Isinya tetap sepenuh yang bisa (dibandingin dengan coba semua), dan tiap potongan tetap kepotong sekali"""
        for benih in range(25):
            r = random.Random(100 + benih); C = {r.randrange(20, 400) * 10: r.randrange(1, 4) for _ in range(5)}; muat = r.randrange(200, 900) * 10; g = 1 + benih % 3
            semua = max(t for k in itertools.product(*[range(c + 1) for c in C.values()]) if sum(n > 0 for n in k) <= g for t in [sum(L * n for L, n in zip(C, k))] if t <= muat); t, q = B.isi_terbaik(muat, C, ragam=g)
            self.assertEqual(t, semua, (benih, C, muat, g)); self.assertLessEqual(len(q), g); self.assertEqual(sum(L * k for L, k in q.items()), t); self.assertTrue(all(k <= C[L] for L, k in q.items()))
        R = B.rencana_potong(TAHAP, ragam=2, sela=20)
        for t, C in TAHAP: self.assertEqual(isi([p for p in R["pola"] if p["tahap"] == t]), C, t)
        for p in R["pola"]: self.assertLessEqual(len(p["isi"]), 2); self.assertGreaterEqual(p["sisa"], 20)
        self.assertTrue(any(p["sisa"] < 20 or len(p["isi"]) > 2 for p in B.rencana_potong(TAHAP)["pola"]), "contohnya harus melanggar kalau ragam dan sela nggak dipakai")

    def test_batang_tidak_dibeli_kalau_sisanya_muat(self): R = B.rencana_potong([("1", {7000: 1}), ("2", {1200: 1})]); self.assertEqual(R["batang"], {"1": 1, "2": 0}); self.assertEqual(R["pola"][-1]["dari"], "1")


class Tabel(unittest.TestCase):
    def test_tabel_potong(self):
        R = B.rencana_potong(TAHAP); l = Lembar("ST-9999", "UJI DAFTAR POTONG", "-", "str_bbs", {}); n, y = B.tabel_potong(l, [20, 80], 20, [60, 250], 56, [dict(judul="TAHAP COR %s" % t, pola={13: [p for p in R["pola"] if p["tahap"] == t]}) for t, _ in TAHAP]); self.assertEqual(n, 1); self.assertLess(y, 250)
        q = [v for v in l.info if v["jenis"] == "pola potong"]; self.assertEqual(len(q), len(R["pola"])); self.assertEqual(sum(v["n"] for v in q if v["dari"] is None), sum(R["batang"].values())); teks = [o["s"] for o in l.B if o.get("s")]
        for p in R["pola"]: self.assertIn(str(p["sisa"]), teks)
        self.assertEqual([b for b in teks if b.startswith("+")], []); self.assertEqual([x for _, a, x in P.periksa([l]) if a in ("numpuk", "huruf")], [])

    def test_tabel_potong_lanjut(self):
        """tahap yang nyambung ke kolom sebelah judulnya ditulis lagi, jadi yang motong tau barisnya punya tahap mana"""
        l = Lembar("ST-9999", "UJI DAFTAR POTONG", "-", "str_bbs", {}); n, _ = B.tabel_potong(l, [20, 80], 20, [42, 250], 56, [dict(judul="TAHAP COR 1. CONTOH", pola={13: [dict(tahap="1", n=i + 1, stok=12000, isi={3000 + i * 10: 3}, sisa=3000 - i * 30, dari=None, lanjut=0) for i in range(9)]})])
        self.assertEqual(n, 1); self.assertEqual([o["s"] for o in l.B if str(o.get("s", "")).startswith("LANJUTAN")], ["LANJUTAN TAHAP COR 1"])

    def baris(self, n): return [dict(t=6, no=["%d" % (i + 1)], besi="D13", total="2", potong="1000", berat="2,1") for i in range(n)]
    def test_judul_bagian_diulang(self):
        blok = [dict(judul="PELAT CONTOH")] + [dict(nama=["A.%d" % i], baris=self.baris(3)) for i in range(4)]; s = lambda **o: [q["s"] for l in [Lembar("ST-9999", "UJI TABEL", "-", "str_bbs", {})] for _ in [B.tabel_bbs(l, [20, 190], 20, [60, 250], blok, **o)] for q in l.B if "LANJUTAN" in str(q.get("s", ""))]
        self.assertEqual(s(ulang=(1,)), ["PELAT CONTOH (LANJUTAN)"]); self.assertEqual(s(), [])
        with self.assertRaises(ValueError): B.tabel_bbs(Lembar("ST-9999", "UJI TABEL", "-", "str_bbs", {}), [20], 20, 60, blok)

    def test_panjang_beda(self):
        """tiga macam panjang muat di sel POTONG, lebih dari itu ditulis satu-satu di kaki barisnya. Nggak boleh cuma terpendek sampai terpanjang"""
        r = B.panjang_beda(self.baris(1)[0], [(900, 2), (700, 1)], 60); self.assertEqual(r["potong"], "2X900, 1X700"); self.assertNotIn("daftar", r)
        P_ = [(900, 2), (700, 1), (650, 4), (400, 3)]; r = B.panjang_beda(self.baris(1)[0], P_, 60); t = " ".join(r["daftar"]); self.assertEqual(r["potong"], "LIHAT BAWAH"); self.assertTrue(all("%dX%d" % (n, L) in t for L, n in P_)); self.assertGreater(r["t"], 6)

    def test_besi_lurus_satu_ukuran(self):
        """besi lurus 1876 yang kolom potongnya 1880 ketangkep. Yang berkait atau bertekuk memang beda, jadi nggak ikut dicek"""
        self.assertEqual(B.cek_lurus([("JG no 2", B.lurus(10, 1880), 1880), ("B no 1", B.bentuk(13, [1230], kait=[(180, 65), None]), 1390), ("B no 2", B.berkaki(13, 1310, kanan=True), 1460)]), [])
        self.assertEqual(B.cek_lurus([("JG no 2", B.lurus(10, 1876), B.potong(B.lurus(10, 1876)))]), ["JG no 2: di gambar 1876, potong 1880"])

    def kotak_teks(self, l, ada=lambda t: True): return [(o["s"], (o["x"] - w / 2, o["y"] - h / 2, o["x"] + w / 2, o["y"] + h / 2)) for o in l.B if o["j"] == "teks" and ada(o["s"]) for h in [o.get("h") or B.H["kecil"]] for w in [B.lebar(o["s"], h)]]
    def nempel(self, buat, ada=lambda t: True):
        """pasangan tulisan yang kebaca jadi satu di gambar buatan `buat`: (dengan aturannya, waktu aturannya dimatiin)"""
        asli, o = B.sebaris, []
        for f in (asli, lambda *a, **k: False):
            l = Lembar("ST-9999", "UJI", "-", "str_bbs", {}); B.sebaris = f
            try: buat(l)
            finally: B.sebaris = asli
            o.append([(a, b) for (a, p), (b, q) in itertools.combinations(self.kotak_teks(l, ada), 2) if asli(p, q, B.H["kecil"])])
        return o

    def test_dua_tulisan_sebaris(self):
        """80 di sebelah 1149 kebaca 801149, 34° di sebelah 400 kebaca 34°400. Yang beneran numpuk, beda baris, atau beda arah urusan aturan lain"""
        h = 2.0; a = (0, 0, 4, h); self.assertTrue(B.sebaris(a, (4.3, 0, 8, h), h)); self.assertTrue(B.sebaris((0, 0, h, 4), (0, 4.2, h, 8), h))
        for b in ((4.6, 0, 8, h), (4.3, 2.4, 8, 2.4 + h), (4.3, -2, 4.3 + h, 4)): self.assertFalse(B.sebaris(a, b, h), b)
        for b, w, t in ((dict(sisi=[80, 1149, 210], sudut=[90, 90], kait=[None, None], mulai=90), 30, 10), (dict(sisi=[650, 900, 400], sudut=[-34, 34], kait=[None, None]), 30, 8)):
            ada, tanpa = self.nempel(lambda l: B.gambar_bentuk(l, (20, 20, 20 + w, 20 + t), b)); self.assertEqual(ada, [], b["sisi"]); self.assertTrue(tanpa, "contohnya harus nempel kalau aturannya dimatiin")

    def test_kode_denah_sebaris(self):
        """kode dua kolom yang berjejer rapat ditaruh selang-seling, bukan K15-A.1K15-A.2"""
        D = [dict(k=(1000 + i * 1060, 3000, 1150 + i * 1060, 3150), arah="X", teks="K15-A.%d" % (i + 1)) for i in range(4)]
        ada, tanpa = self.nempel(lambda l: B.denah_letak(l, 20, 20, 150, [(0, "A"), (4000, "B"), (8000, "C")], [(0, "1"), (3000, "2"), (6000, "3")], D, longgar=1), lambda t: t.startswith("K15"))
        self.assertEqual(ada, []); self.assertTrue(tanpa, "contohnya harus nempel kalau aturannya dimatiin")

    def salah_tunjuk(self, D):
        """kode di denah_letak yang garis tunjuknya jatuh di benda lain, atau yang nggak di sebelah bendanya sendiri tapi nggak ditunjuk. D: [(arah, kotak)], yang belakangan digambar di atas yang duluan"""
        l = Lembar("ST-9999", "UJI", "-", "str_bbs", {}); nama = ["S%d-A.%d" % (i, i) for i in range(len(D))]; B.denah_letak(l, 20, 20, 150, [(0, "A"), (4000, "B")], [(0, "1"), (4000, "2")], [dict(arah=a, k=k, teks=n) for (a, k), n in zip(D, nama)], longgar=1)
        R = [(min(p[0] for p in o["p"]), min(p[1] for p in o["p"]), max(p[0] for p in o["p"]), max(p[1] for p in o["p"])) for o in l.B if o.get("tag") == "letak" and o["j"] == "poli" and o.get("isi")]; N, ada, o_ = {}, set(), []
        for s, q in self.kotak_teks(l, lambda t: t in nama): i = nama.index(s); x, y, a, b = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2, (q[2] - q[0]) / 2, (q[3] - q[1]) / 2; a, b = (a, b) if D[i][0] == "X" else (b, a); N[i] = (x - a, y - b, x + a, y + b)
        atas = lambda x, y: max((i for i, q in enumerate(R) if q[0] <= x <= q[2] and q[1] <= y <= q[3]), default=None)
        for a, b in [u["p"] for u in l.B if u.get("tag") == "tunjuk"]:
            i = min(N, key=lambda i: abs(max(N[i][0] - a[0], a[0] - N[i][2], N[i][1] - a[1], a[1] - N[i][3]))); ada.add(i); o_ += ["garis tunjuk %s jatuh di benda lain" % nama[i]] * (atas(*b) != i)
        for i, k in N.items():
            r, s = R[i], 0 if D[i][0] == "X" else 1; c = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
            if i not in ada and not k[1 - s] < c[1 - s] < k[3 - s] and not any(k[s] - .2 <= v <= k[s + 2] + .2 and atas(*((v, c[1]) if s == 0 else (c[0], v))) == i for v in [r[s] + (r[s + 2] - r[s]) * n / 40 for n in range(41)]): o_.append("%s nggak di sebelah bendanya" % nama[i])
        return o_
    def test_garis_tunjuk_kode_denah(self):
        """balok yang tengahnya ketutup balok lain: garis tunjuknya berhenti di bagian yang kelihatan. Kode yang kepaksa pindah dari sebelah bendanya ikut ditunjuk, biar nggak disangka kode benda sebelah. Dua susunan ini dulu salah"""
        for D in ([("Y", (1000, 0, 1250, 1000)), ("X", (500, 1250, 1500, 1500)), ("X", (250, 500, 1750, 750))], [("X", (1500, 500, 3000, 750)), ("X", (500, 2000, 1250, 2250)), ("Y", (1750, 250, 2000, 750))]): self.assertEqual(self.salah_tunjuk(D), [], D)

    def test_tulis_isi(self): self.assertEqual(B.tulis_isi({750: 1, 3400: 3}), "3X3400 + 750")

    def test_tidak_muat_bilang(self):
        with self.assertRaises(ValueError): B.tabel_potong(Lembar("ST-9999", "UJI", "-", "str_bbs", {}), [20], 20, 40, 56, [dict(judul="TAHAP COR 1", pola={13: B.rencana_potong(TAHAP)["pola"]})])


if __name__ == "__main__": unittest.main()
