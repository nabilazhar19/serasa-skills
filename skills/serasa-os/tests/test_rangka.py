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


if __name__ == "__main__": unittest.main()
