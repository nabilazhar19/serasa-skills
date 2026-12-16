"""Uji penyusun lembar LayOut tanpa SketchUp: rumah kecil buatan -> paket viewport -> susun.py -> skrip SGK asli dengan LayOut tiruan.
python3 skills/serasa-gambar/tests/test_gambar.py"""
import importlib.util, json, math, os, shutil, subprocess, sys, tempfile, unittest

SINI = os.path.dirname(os.path.abspath(__file__)); SK = os.path.dirname(SINI); OS_ = os.path.join(os.path.dirname(SK), "serasa-os")
sp = importlib.util.spec_from_file_location("test_paket", os.path.join(OS_, "tests", "test_paket.py")); TP = importlib.util.module_from_spec(sp); sp.loader.exec_module(TP)
PY = lambda *a: subprocess.run([sys.executable, *a], capture_output=True, text=True); SUSUN = os.path.join(SK, "scripts", "susun.py")


def angka(v): return [x for q in v for x in angka(q)] if isinstance(v, list) else [v] if isinstance(v, (int, float)) and not isinstance(v, bool) else []


class Gambar(unittest.TestCase):
    def siap(self, d, **tambah):
        TP.rumah(d); r = PY(os.path.join(OS_, "scripts", "paket.py"), d); self.assertEqual(r.returncode, 0, r.stderr); v = os.path.join(d, "viewport"); json.dump({**TP.GAMBAR_UJI, **tambah}, open(os.path.join(v, "gambar.json"), "w")); return v

    def susun(self, v, *a):
        f = os.path.join(v, "lembar.json"); r = PY(SUSUN, "bikin", v, "-o", f, *a); self.assertEqual(r.returncode, 0, r.stderr); return json.load(open(f, encoding="utf-8")), f

    def test_semua_jenis_lembar(self):
        with tempfile.TemporaryDirectory() as d:
            D, f = self.susun(self.siap(d)); self.assertEqual([l["no"] for l in D["lembar"]], [l["no"] for l in TP.GAMBAR_UJI["lembar"]])
            for l in D["lembar"]:
                self.assertGreater(len(l["isi"]), 3 if l["no"] == "ST-0301" else 12, l["no"])
                for o in l["isi"]: self.assertTrue(all(math.isfinite(x) for x in angka(o[2])), o)
            self.assertEqual({s["arah"] for s in D["scene"]}, {"atas", "timur", "utara"}); self.assertEqual(len({s["nama"] for s in D["scene"]}), len(D["scene"]))      # scene yang belum ada dibuat sendiri
            bahan = {o[2][0] for l in D["lembar"] for o in l["isi"] if o[0] == "bidang"}; self.assertLessEqual({":hebel", ":beton", ":batukali", ":tanah"}, bahan)
            if not shutil.which("ruby"): self.skipTest("ruby tidak ada")
            r = subprocess.run(["ruby", "-W0", os.path.join(SINI, "layout_tiruan.rb"), f], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr); H = json.loads(r.stdout)
            for no, h in H.items(): self.assertEqual((h["silang"], h["tumpuk"]), ([], []), no)

    def test_ukuran_bulat_dan_benar(self):
        with tempfile.TemporaryDirectory() as d:
            D, _ = self.susun(self.siap(d), "--lembar", "AR-0201"); self.assertEqual(len(D["lembar"]), 1); R = [[round((b - a) * 50) for a, b in zip(o[2][2], o[2][2][1:])] for o in D["lembar"][0]["isi"] if o[0] == "dim"]
            self.assertIn([4000], R); self.assertIn([3000], R); self.assertTrue(any(900 in r for r in R), R)      # as 4000 x 3000, pintu 900

    def test_kop_dari_kartu(self):
        with tempfile.TemporaryDirectory() as d:
            v = self.siap(d); PY(os.path.join(OS_, "scripts", "kartu.py"), d, "--isi", "pj.arsitek=Rani", "--isi", "pj.struktur=Budi"); D, _ = self.susun(v, "--lembar", "ST-0201"); k = D["lembar"][0]["kop"]; self.assertEqual((k["arsitek"], k["struktur"], k["proyek"], k["kode"]), ("RANI", "BUDI", "RUMAH UJI", "ST"))

    def test_irisan_dinding_bolong(self):
        """dinding tanpa muka atas, dan dinding yang dua ujungnya terbuka, tetap terbaca utuh"""
        sys.path.insert(0, os.path.join(SK, "scripts")); import numpy as np, proyeksi as Y; M = Y.Model.__new__(Y.Model)
        def kotak(b, buang): T = np.array(TP.kotak(b), float).reshape(-1, 3, 3); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); c = T.mean(1); return T[[not any(abs(n[i][a]) > 1e-6 and abs(c[i][a] - v) < 1e-6 for a, v in buang) for i in range(len(T))]]
        M.T = {0: np.concatenate([kotak([0, 0, 0, 40, 15, 270], [(2, 270)]), kotak([40, 0, 220, 130, 15, 270], [(2, 270)]), kotak([130, 0, 0, 170, 15, 270], [(2, 270)])]), 1: kotak([0, 0, 0, 300, 15, 270], [(0, 0), (0, 300)])}
        self.assertAlmostEqual(M.iris(0, 1, 7).area, 40 * 270 + 90 * 50 + 40 * 270, delta=5); self.assertAlmostEqual(M.iris(1, 2, 100).area, 4500, delta=5)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
