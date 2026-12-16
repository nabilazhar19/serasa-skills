"""Uji gambar DXF: standar layer, editan manual bertahan, template bisa diganti. python3 skills/serasa-gambar/tests/test_gambar.py"""
import importlib.util, json, os, shutil, subprocess, sys, tempfile, unittest
import ezdxf

SINI = os.path.dirname(os.path.abspath(__file__)); SK = os.path.dirname(SINI); OS_ = os.path.join(os.path.dirname(SK), "serasa-os")
sp = importlib.util.spec_from_file_location("test_paket", os.path.join(OS_, "tests", "test_paket.py")); TP = importlib.util.module_from_spec(sp); sp.loader.exec_module(TP)
PY = lambda *a: subprocess.run([sys.executable, *a], capture_output=True, text=True)
G = {"L0": 0, "tanah": -20, "kop": {"PROYEK1": "RUMAH UJI", "UNTUK": "UJI"}, "as": {"x": [["1", 0], ["2", 400]], "y": [["A", 0], ["B", 300]]}, "ruang": [["KAMAR", 200, 150, 0]], "kode_tipe": {"K-1515": "K1", "SL-1520": "S1"},
     "lembar": [{"no": "ST-0201", "judul": "DENAH PONDASI DAN SLOOF", "jenis": "denah-struktur", "skala": 50}]}


class Gambar(unittest.TestCase):
    def test_editan_manual_bertahan(self):
        with tempfile.TemporaryDirectory() as d:
            TP.rumah(d); PY(os.path.join(OS_, "scripts", "paket.py"), d); v = os.path.join(d, "viewport"); json.dump(G, open(os.path.join(v, "gambar.json"), "w")); k = os.path.join(d, "g")
            bikin = lambda: PY(os.path.join(SK, "scripts", "gambar.py"), "bikin", v, "-o", k); r = bikin(); self.assertEqual(r.returncode, 0, r.stderr)
            f = os.path.join(k, os.listdir(k)[0]); x = ezdxf.readfile(f); m = x.modelspace(); T = [e for e in m if e.dxftype() == "TEXT"]; n0 = sum(e.dxf.text == "S1" for e in T)
            a = next(e for e in T if e.dxf.text == "K1"); p = a.dxf.align_point; a.set_placement((p.x + 700, p.y), align=a.get_align_enum()); m.delete_entity(next(e for e in T if e.dxf.text == "S1"))
            m.add_text("CATATAN LAPANGAN", height=125, dxfattribs={"layer": "N - Text"}); x.saveas(f)
            for _ in range(2):                                       # dibuat ulang dua kali: tidak hilang, tidak dobel
                r = bikin(); self.assertIn("editan dipertahankan", r.stdout); T = [e for e in ezdxf.readfile(f).modelspace() if e.dxftype() == "TEXT"]
                self.assertTrue(any(e.dxf.text == "K1" and abs(e.dxf.align_point.x - p.x - 700) < 1 for e in T)); self.assertEqual(sum(e.dxf.text == "S1" for e in T), n0 - 1); self.assertEqual(sum(e.dxf.text == "CATATAN LAPANGAN" for e in T), 1)

    def test_kop_dari_kartu(self):
        with tempfile.TemporaryDirectory() as d:
            TP.rumah(d); PY(os.path.join(OS_, "scripts", "paket.py"), d); PY(os.path.join(OS_, "scripts", "kartu.py"), d, "--isi", "pj.arsitek=Rani", "--isi", "pj.struktur=Budi"); v = os.path.join(d, "viewport"); json.dump(G, open(os.path.join(v, "gambar.json"), "w")); k = os.path.join(d, "g")
            r = PY(os.path.join(SK, "scripts", "gambar.py"), "bikin", v, "-o", k); self.assertEqual(r.returncode, 0, r.stderr); x = ezdxf.readfile(os.path.join(k, os.listdir(k)[0]))
            kop = next(e for e in x.layouts.get("Layout1") if e.dxftype() == "INSERT" and e.dxf.name == "SRS_KOP_A3"); a = {t.dxf.tag: t.dxf.text for t in kop.attribs}; self.assertEqual((a["ARSITEK"], a["STRUKTUR"], a["PROYEK1"]), ("RANI", "BUDI", "RUMAH UJI"))

    def test_template_diganti(self):
        with tempfile.TemporaryDirectory() as d:
            s = os.path.join(d, "serasa-gambar"); shutil.copytree(SK, s); t = os.path.join(s, "scripts", "templat.py"); tp = os.path.join(s, "templat", "serasa-a3.dxf"); versi = lambda: json.load(open(os.path.join(s, "templat", "standar.json")))["versi"]
            x = ezdxf.readfile(tp); x.layers.get("A - Wall").dxf.color = 3; baru = os.path.join(d, "baru.dxf"); x.saveas(baru); v0 = versi(); r = PY(t, "pasang", baru); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotEqual(versi(), v0); self.assertEqual(ezdxf.readfile(tp).layers.get("A - Wall").dxf.color, 3); self.assertTrue(os.listdir(os.path.join(s, "templat", "lama")))
            x = ezdxf.readfile(baru); x.blocks.delete_block("SRS_PEIL", safe=False); x.saveas(baru); r = PY(t, "pasang", baru); self.assertNotEqual(r.returncode, 0); self.assertIn("SRS_PEIL", r.stdout)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
