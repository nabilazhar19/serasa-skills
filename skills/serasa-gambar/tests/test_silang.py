"""silang.py: dites pakai tiga lembar karangan. Yang salah harus keluar, yang benar tidak boleh ikut"""
import json, os, subprocess, sys, tempfile, unittest
S = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"); sys.path.insert(0, S)
import silang


def tulis(baris):
    """[(x, y, tulisan)] jadi SVG. Satu label = beberapa baris berjarak 2,3 di huruf 2"""
    return "<svg>%s</svg>" % "".join('<text x="%s" y="%s" font-size="2" text-anchor="start">%s</text>' % q for q in baris)


class Silang(unittest.TestCase):
    def setUp(s):
        s.d = tempfile.mkdtemp(); os.makedirs(s.d + "/keluar"); I = {
            "GN-0004": [(20, 20, "KRAN TOTO TX115LRS"), (20, 30, "FLOOR DRAIN 115X115")],
            "AR-0501": [(20, 20, "KOLOM K15-A, EMPAT"), (20, 22.3, "SUDUT, BESI: ST-0201"),                     # salah: besinya di ST-0301
                        (20, 26, "KOLOM K20-B: ST-0301"), (20, 40, "PEMBUNGKUS S45-A.6: ST-0301"),             # dua-duanya benar, yang kedua ditulis disingkat di ST-0301
                        (60, 20, "FLOOR DRAIN 100X100"), (60, 30, "KORIDOR FFL +0.000"), (60, 40, "BESI NO. 7 DAN 9 DI ST-0601"), (60, 50, "KRAN TOTO TX276CV1"), (60, 60, "PIPA AB-01 KE KRAN, IP65, SM-07"), (60, 70, "SM-07"), (380, 20, "KOP K99-Z: ST-0301")],
            "ST-0201": [(20, 20, "LETAK KOLOM K20-B"), (20, 30, "KORIDOR FFL +0.010")],
            "ST-0301": [(20, 20, "K15-A"), (20, 30, "K20-B"), (20, 40, "S45-A.4, A.6, DAN C.3")],
            "ST-0601": [(20, 20, "7"), (20, 30, "8")]}
        for n, isi in [("daftar.json", json.dumps([dict(no=n) for n in I]))] + [("keluar/%s.svg" % n, tulis(q)) for n, q in I.items()]:
            with open(os.path.join(s.d, n), "w", encoding="utf-8") as f: f.write(isi)
        s.q = silang.Set(s.d)

    def test_label_tidak_nyambung_ke_label_sebelah(s):
        L = [t for _, _, t in s.q.L["AR-0501"]]; s.assertIn("KOLOM K15-A, EMPAT SUDUT, BESI: ST-0201", L); s.assertIn("KOLOM K20-B: ST-0301", L); s.assertFalse(any("K99" in t for t in L))      # kop tidak ikut
    def test_rujuk(s):
        n, R = s.q.rujuk(); s.assertEqual(n, 3); s.assertEqual([(q[0], q[3], q[4]) for q in R], [("AR-0501", ["K15-A"], ["ST-0201"])])
    def test_kode_disingkat(s): s.assertEqual(silang.kode("S45-A.4, A.6, DAN C.3") >= {"S45-A.4", "S45-A.6"}, True); s.assertEqual(silang.kode("K20-B DAN B30-A.5"), {"K20-B", "B30-A.5"})
    def test_ukuran(s): s.assertEqual({k: sorted(v) for k, v in s.q.ukuran().items()}, {"FLOOR DRAIN": ["100X100", "115X115"]})
    def test_level(s): s.assertEqual({k: sorted(v) for k, v in s.q.level().items()}, {"KORIDOR FFL": ["+0.000", "+0.010"]})
    def test_besi(s): s.assertEqual([(q[0], q[3], q[4], q[5]) for q in s.q.besi()], [("AR-0501", ["7", "9"], "ST-0601", ["9"])])
    def test_merek(s):                                                       # AB-01 kode pipa, IP65 kelas tahan air, SM-07 kode yang punya label sendiri
        s.assertEqual(s.q.merek(), {"TX276CV1": {"AR-0501"}})
    def test_sisa_ikut_kop(s):                                               # kode lama harus ketemu di semua lembar, termasuk kotak catatan di kop
        with open(s.d + "/keluar/ST-0201.svg", "w", encoding="utf-8") as f: f.write(tulis([(20, 20, "TIANG PELAT 50X10"), (372, 20, "PASANG TIANG"), (372, 22.3, "50X10 DULU"), (60, 20, "TIANG PELAT 50X12")]))
        s.assertEqual([(q[0], q[3]) for q in silang.Set(s.d).sisa(r"TIANG.*50X10")], [("ST-0201", "TIANG PELAT 50X10"), ("ST-0201", "PASANG TIANG 50X10 DULU")])
    def test_ditunda(s):
        for n, T in (("ST-0201", [(20, 20, "PANEL SURYA")]), ("ST-0301", [(20, 20, "PANEL SURYA, DITUNDA")]), ("AR-0501", [(20, 20, "PANEL SURYA"), (372, 20, "DITUNDA, JANGAN DIPASANG"), (372, 30, "PANEL SURYA DI ATAP")]), ("ST-0601", [(20, 20, "PANEL SURYA"), (372, 20, "DITUNDA, JANGAN DIPASANG"), (372, 30, "TOREN")]), ("GN-0004", [(20, 20, "PANEL SURYA"), (60, 20, "DITUNDA. LETAKNYA DI ATAP")])):
            with open(s.d + "/keluar/%s.svg" % n, "w", encoding="utf-8") as f: f.write(tulis(T))
        s.assertEqual(sorted(q[0] for q in silang.Set(s.d).ditunda({"PANEL SURYA": "PANEL SURYA"})), ["ST-0201", "ST-0601"])      # kotak di kop yang menyebut barang lain tidak cukup
    def test_dari_luar_folder(s):
        with open(s.d + "/ditunda.json", "w", encoding="utf-8") as f: f.write('{"KRAN": "KRAN TOTO"}')
        for p in (["rujuk"], ["ukuran"], ["level"], ["besi"], ["merek"], ["tulisan", "AR-0501"], ["sisa", "K15"], ["ditunda"]): r = subprocess.run([sys.executable, os.path.join(S, "silang.py"), "--di", s.d, *p], capture_output=True, text=True); s.assertEqual(r.returncode, 0, r.stderr); s.assertTrue(r.stdout.strip())


if __name__ == "__main__": unittest.main()
