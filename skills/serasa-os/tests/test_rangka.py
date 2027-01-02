"""Uji penjaga di rangka_beton.py. Jalankan dari akar repo: python3 -W ignore skills/serasa-os/tests/test_rangka.py"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import rangka_beton as R


def rangka(*xy):
    """satu tumpuan di tiap (x, y) cm, semuanya nunjuk pile cap elemen 7"""
    return dict(simpul=[[x, y, -50] for x, y in xy], batang=[], penampang={}, catatan=[], tumpuan=[[i, "jepit", x, y, "PD-P1", 7] for i, (x, y) in enumerate(xy)])


class PileCap(unittest.TestCase):
    def test_satu_cap_di_dua_tempat_ditolak(s):
        """nomor elemen pile cap yang dobel bikin beban sembilan tiang kejumlah jadi satu, kejadian di proyek nyata"""
        with s.assertRaises(SystemExit) as e: R.satukan_tiang(rangka((0, 0), (0, 600)), {7: dict(jenis="tiang", tiang=1, tiang_xy=[[0, 0]])})
        s.assertIn("6.0 m", str(e.exception))

    def test_dua_kolom_di_satu_cap_boleh(s):
        r = rangka((0, 0), (0, 40)); R.satukan_tiang(r, {7: dict(jenis="tiang", tiang=1, tiang_xy=[[0, 0]])})
        s.assertEqual((len(r["tumpuan"]), r["tumpuan"][0][1], len(r["batang"])), (1, "sendi", 1))


class PanelPelat(unittest.TestCase):
    """panel pelat diambil dari sel di antara balok, dan jalur tipis di tepi balok nggak boleh kebaca sebagai panel besar"""
    SEL = staticmethod(lambda x0, y0, x1, y1: [(x + 5, y + 5) for x in range(x0, x1, 10) for y in range(y0, y1, 10)])

    def test_satu_panel_persegi(s):
        B = [((0, 0, 330), (400, 0, 330), 15), ((0, 300, 330), (400, 300, 330), 15), ((0, 0, 330), (0, 300, 330), 15), ((400, 0, 330), (400, 300, 330), 15)]
        P = R.panel_pelat(s.SEL(0, 0, 400, 300), B, "L+330", 330)
        s.assertEqual(len(P), 1); s.assertAlmostEqual(P[0]["lx"], 3.0, delta=.15); s.assertAlmostEqual(P[0]["ly"], 4.0, delta=.15)

    def test_balok_di_tengah_jadi_dua_panel(s):
        P = R.panel_pelat(s.SEL(0, 0, 400, 300), [((200, 0, 330), (200, 300, 330), 15)], "L+330", 330)
        s.assertEqual([p["n"] for p in P], ["S-1 L+330 #1", "S-1 L+330 #2"]); s.assertTrue(all(p["lx"] < 2.2 for p in P))

    def test_jalur_tipis_bukan_panel_besar(s):
        """kejadian Andara: jalur 10 cm berbentuk L seluas 0,76 m2 tercatat sebagai panel 3,85 x 4,15 m, terbesar di rumah itu"""
        L = s.SEL(0, 0, 400, 10) + s.SEL(0, 10, 10, 380)
        P = R.panel_pelat(L, [], "L+630", 661)
        s.assertEqual(len(P), 1); s.assertLess(P[0]["lx"], .4)


if __name__ == "__main__": unittest.main()
