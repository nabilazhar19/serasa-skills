"""Uji offline Serasa.sync bagian Python: elemen palsu + katalog + AHS cache -> project.json, snapshot.json, BBS, diff.
Tanpa kredensial, tanpa Sheet.  python3 serasa-core/tests/test_sync.py"""
import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYNC = os.path.join(ROOT, "scripts", "serasa_sync.py")

KAT = {
    "tipe": [{"kode": "K15", "kategori": "struktur", "nama": "Kolom praktis 15/15", "tulangan": "4P8 S6-200"},
             {"kode": "W-HB12", "kategori": "dinding", "nama": "Hebel 12,5 cm aci langsung"}],
    "komponen": [
        {"tipe": "K15", "slug": "bek", "bab": "III", "urut": 1, "pekerjaan": "Kolom - Bekisting", "sumber": "AUDIT", "analisa": "BP2", "ukur": "bek_kolom", "sat": "m2"},
        {"tipe": "K15", "slug": "besi", "bab": "III", "urut": 2, "pekerjaan": "Kolom - Besi Polos", "uraian_ahs": "Besi", "ukur": "kg", "sat": "kg"},
        {"tipe": "K15", "slug": "beton", "bab": "III", "urut": 3, "pekerjaan": "Kolom - Beton", "uraian_ahs": "Beton", "ukur": "m3", "sat": "m3"},
        {"tipe": "W-HB12", "slug": "pas", "bab": "IV", "pekerjaan": "Pasangan bata ringan", "uraian_ahs": "Hebel", "ukur": "m2"}],
    "analisa": [{"code": "BP2", "name": "Bekisting kolom", "sat": "m2", "components": [{"name": "Papan", "sat": "m2", "koef": 1, "price": 100000}]}]}
AHS = [{"u": "Besi", "s": "kg", "h": 15000, "c": "L18"}, {"u": "Beton", "s": "m3", "h": 1500000, "c": "K156"},
       {"u": "Hebel", "s": "m2", "h": 130000, "c": "PW1"}]
INPUT = {"project": {"title": "Uji", "tab": "RAB"}, "walls": [], "openings": [], "audit": [], "wall_specs": {},
         "bab": [{"no": "III", "title": "Pekerjaan Struktur", "rows": [{"type": "tipe_bab"}]},
                 {"no": "IV", "title": "Pekerjaan Dinding", "rows": [{"type": "tipe", "komp": "W-HB12/pas", "ruang": "Dinding rumah"}]}]}


def el(kode, tipe, vol, dims, ruang="Rumah"):
    return {"kode": kode, "tipe": tipe, "level": "L+000", "disiplin": "STR" if tipe == "K15" else "ARS", "ruang": ruang,
            "n": 1, "vol": vol, "dims": dims, "hz": dims[0] if tipe == "K15" else 2.5, "up": 0, "side": 0, "dn": 0}


class SyncTest(unittest.TestCase):
    def run_sync(self, d, elements):
        json.dump({"meta": {"file": "uji.skp", "model_mtime": "2026-12-10T00:00:00Z"}, "elements": elements},
                  open(os.path.join(d, "model_elements.json"), "w"))
        r = subprocess.run([sys.executable, SYNC, "--config", os.path.join(d, "serasa.json"), "--no-push", "--ahs", os.path.join(d, "ahs.json")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout, json.load(open(os.path.join(d, "project.json"))), json.load(open(os.path.join(d, "snapshot.json")))

    def test_sync_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            json.dump(KAT, open(os.path.join(d, "katalog.json"), "w")); json.dump(AHS, open(os.path.join(d, "ahs.json"), "w"))
            json.dump(INPUT, open(os.path.join(d, "rab_proyek.json"), "w"))
            json.dump({"proyek": "Uji", "kode": "0000", "tier": "S", "gerbang": "G3", "rab": {"input": "rab_proyek.json", "tab": "RAB"},
                       "luasan": {"total_beratap": 10.0}, "acuan_total": 3000000}, open(os.path.join(d, "serasa.json"), "w"))
            els = [el("K15-L000-A1", "K15", 0.0675, [3, 0.15, 0.15]), el("K15-L000-A2", "K15", 0.0675, [3, 0.15, 0.15]),
                   el("W-HB12-L000-A", "W-HB12", 1.25, [4, 2.5, 0.125])]
            out, proj, snap = self.run_sync(d, els)
            items = {i["uraian"]: i for b in proj["rab"]["bab"] for i in b["items"]}
            self.assertEqual(items["Kolom - Beton"]["vol"], 0.14)
            self.assertEqual(items["Kolom - Bekisting"]["vol"], 3.6)
            self.assertEqual(items["Pasangan bata ringan"]["vol"], 10.0)
            self.assertAlmostEqual(items["Kolom - Besi Polos"]["vol"], proj["bbs"]["total_kg"], places=2)
            self.assertEqual(proj["bbs"]["selisih_persen"], 0)
            self.assertAlmostEqual(proj["rab"]["total"], round(0.14 * 1500000) + 360000 + round(items["Kolom - Besi Polos"]["vol"] * 15000) + 1300000, delta=2)
            self.assertIn("selisih vs acuan", out)
            self.assertEqual(snap["rab"]["total"], proj["rab"]["total"])
            self.assertEqual(snap["bbsFull"]["banding"][0]["selisih"], 0)
            self.assertEqual(len(snap["rabSummary"]["bab"]), 2)
            # sync kedua: satu kolom dihapus -> diff
            out2, proj2, snap2 = self.run_sync(d, els[1:])
            self.assertEqual(snap2["rab"]["diffTerakhir"]["elemen_hilang"], ["K15-L000-A1"])
            self.assertLess(snap2["rab"]["diffTerakhir"]["selisih_total"], 0)
            self.assertEqual(proj2["meta"]["rev"], 2)

    def test_cek_dimensi_di_project(self):
        kat = json.loads(json.dumps(KAT)); kat["tipe"][0]["dim"] = "15x15"
        with tempfile.TemporaryDirectory() as d:
            json.dump(kat, open(os.path.join(d, "katalog.json"), "w")); json.dump(AHS, open(os.path.join(d, "ahs.json"), "w"))
            json.dump(INPUT, open(os.path.join(d, "rab_proyek.json"), "w"))
            json.dump({"proyek": "Uji", "gerbang": "G2", "rab": {"input": "rab_proyek.json", "tab": "RAB"}}, open(os.path.join(d, "serasa.json"), "w"))
            out, proj, _ = self.run_sync(d, [el("K15-L000-A1", "K15", 0.0571, [3, 0.138, 0.138]), el("K15-L000-A2", "K15", 0.0675, [3, 0.15, 0.15])])
            self.assertEqual([x["kode"] for x in proj["qa"]["dimensi"]["beda"]], ["K15-L000-A1"])
            self.assertIn("DIMENSI beda dari tipe", out)

    def test_unknown_tipe_reported(self):
        with tempfile.TemporaryDirectory() as d:
            json.dump(KAT, open(os.path.join(d, "katalog.json"), "w")); json.dump(AHS, open(os.path.join(d, "ahs.json"), "w"))
            json.dump(INPUT, open(os.path.join(d, "rab_proyek.json"), "w"))
            json.dump({"rab": {"input": "rab_proyek.json"}}, open(os.path.join(d, "serasa.json"), "w"))
            out, proj, _ = self.run_sync(d, [el("K15-L000-A1", "K15", 0.0675, [3, 0.15, 0.15]), el("X1-L000", "X-ZZ", 1, [1, 1, 1])])
            self.assertEqual(proj["tipe_tanpa_katalog"], ["X-ZZ"])
            self.assertIn("X-ZZ", out)


class AnalisaTest(unittest.TestCase):
    def test_parse_audit_format(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import serasa_sync as S
        vals = [["A. PEKERJAAN YANG TIDAK ADA DI TAB AHS"], ["Di RAB: ..."], ["Kode", "Uraian / Komponen", "Satuan", "Koef"],
                ["BP1", "Bekisting sloof", "m2", "", "", "", "", 133904],
                ["", "   Papan", "m3", 0.009, 2500000, 22500, "Son Wood • 08-12-2026"],
                ["", "   Kaso C75 terpasang", "m1", 2, 45040, 90080, "AHS K118"], [],
                ["B. ANALISA HARGA KUSEN"], ["Kode"], ["P1", "Pintu uPVC 90x210", "unit", "", "", "", "", 1649000],
                ["", "   Pintu", "unit", 1, 1499000, 1499000, "hercudor.id"]]
        an = S.parse_analisa(vals)
        self.assertEqual([a["code"] for a in an], ["BP1", "P1"])
        self.assertEqual(an[0]["components"][0]["koef"], 0.009)
        self.assertEqual(an[0]["components"][1]["price"], "AHSKODE:K118")
        self.assertEqual(an[1].get("group"), "kusen")
        kat = {"analisa": an}
        S.resolve_ahs_codes(kat, [{"u": "Kaso C75", "c": "K118", "h": 45040}])
        self.assertEqual(an[0]["components"][1]["price"], "AHS:Kaso C75")


class KolaborasiTest(unittest.TestCase):
    """dua orang, elemen lepas kode, dan AHS wilayah lain"""
    def siapkan(self, d, ahs=AHS):
        json.dump(KAT, open(os.path.join(d, "katalog.json"), "w")); json.dump(ahs, open(os.path.join(d, "ahs.json"), "w")); json.dump(INPUT, open(os.path.join(d, "rab_proyek.json"), "w"))
        json.dump({"proyek": "Uji", "kode": "0000", "tier": "S", "gerbang": "G3", "rab": {"input": "rab_proyek.json", "tab": "RAB"}, "luasan": {"total_beratap": 10.0}}, open(os.path.join(d, "serasa.json"), "w"))

    def sync(self, d, els, *arg, **meta):
        json.dump({"meta": {"file": "uji.skp", "model_mtime": "2026-12-10T00:00:00Z", **meta}, "elements": els}, open(os.path.join(d, "model_elements.json"), "w"))
        r = subprocess.run([sys.executable, SYNC, "--config", os.path.join(d, "serasa.json"), "--no-push", "--ahs", os.path.join(d, "ahs.json"), *arg], capture_output=True, text=True)
        p = os.path.join(d, "project.json"); return r, json.load(open(p)) if os.path.exists(p) else None

    E = [el(f"K15-L000-{x}", "K15", 0.0675, [3, 0.15, 0.15]) for x in ("A1", "A2", "B1", "B2")] + [el("W-HB12-L000-A", "W-HB12", 1.25, [4, 2.5, 0.125])]

    def test_dua_orang_digabung(self):
        with tempfile.TemporaryDirectory() as d:
            self.siapkan(d); r, p = self.sync(d, self.E, oleh="Rani"); self.assertEqual(p["meta"]["rev"], 1)
            rani = [e for e in self.E if e["kode"] != "K15-L000-B2"]; r, p = self.sync(d, rani, oleh="Rani", basis_rev=1); self.assertEqual(p["meta"]["rev"], 2)
            budi = [dict(e, vol=0.09, dims=[4, 0.15, 0.15], hz=4) if e["kode"] == "K15-L000-A1" else e for e in self.E]
            r, p = self.sync(d, budi, oleh="Budi", basis_rev=1); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); k = {e["kode"]: e for e in p["elemen"]}
            self.assertNotIn("K15-L000-B2", k); self.assertEqual(k["K15-L000-A1"]["vol"], 0.09); self.assertIn("sudah dihapus Rani", r.stdout); self.assertEqual(p["meta"]["rev"], 3)

    def test_sync_lagi_setelah_digabung(self):
        """Budi sync dua kali tanpa menarik perubahan Rani: hapusan Rani tetap terhapus, perubahan kedua Budi tetap masuk"""
        with tempfile.TemporaryDirectory() as d:
            self.siapkan(d); self.sync(d, self.E, oleh="Rani"); self.sync(d, [e for e in self.E if e["kode"] != "K15-L000-B2"], oleh="Rani", basis_rev=1)
            budi = lambda v: [dict(e, vol=v) if e["kode"] == "K15-L000-A1" else e for e in self.E]
            r, p = self.sync(d, budi(0.09), oleh="Budi", basis_rev=1); self.assertEqual(p["meta"]["rev"], 3)
            r, p = self.sync(d, budi(0.12), oleh="Budi", basis_rev=3); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); k = {e["kode"]: e for e in p["elemen"]}
            self.assertNotIn("K15-L000-B2", k); self.assertEqual(k["K15-L000-A1"]["vol"], 0.12); self.assertEqual(p["meta"]["rev"], 4)
            # Rani sync lagi dari rev 2: angka Budi ikut, hapusannya sendiri tetap
            r, p = self.sync(d, [e for e in self.E if e["kode"] != "K15-L000-B2"], oleh="Rani", basis_rev=2); k = {e["kode"]: e for e in p["elemen"]}
            self.assertNotIn("K15-L000-B2", k); self.assertEqual(k["K15-L000-A1"]["vol"], 0.12)

    def test_tabrakan_berhenti(self):
        with tempfile.TemporaryDirectory() as d:
            self.siapkan(d); self.sync(d, self.E, oleh="Rani"); ubah = lambda v: [dict(e, vol=v) if e["kode"] == "K15-L000-A1" else e for e in self.E]
            self.sync(d, ubah(0.08), oleh="Rani", basis_rev=1); r, p = self.sync(d, ubah(0.11), oleh="Budi", basis_rev=1)
            self.assertEqual(r.returncode, 4); self.assertIn("K15-L000-A1", r.stdout); self.assertEqual(p["meta"]["rev"], 2); self.assertEqual({e["kode"]: e["vol"] for e in p["elemen"]}["K15-L000-A1"], 0.08)

    def test_kode_lepas_ketahuan(self):
        with tempfile.TemporaryDirectory() as d:
            self.siapkan(d); self.sync(d, self.E); r, p = self.sync(d, self.E[:1], tanpa_kode=4); self.assertFalse(p["meta"]["lengkap"]); self.assertIn("AWAS", r.stdout); self.assertIn("belum berkode", r.stdout)

    def test_renovasi_fase(self):
        with tempfile.TemporaryDirectory() as d:
            self.siapkan(d); r, p0 = self.sync(d, self.E); E = [dict(e, fase={"K15-L000-A1": "eksisting", "K15-L000-A2": "bongkar"}.get(e["kode"])) for e in self.E]
            r, p = self.sync(d, E); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertEqual(len(p["elemen"]), 5); self.assertEqual(p["bongkar"]["K15"]["n"], 1); self.assertIn("1 eksisting dan 1 bongkar", r.stdout)
            vol = lambda q: {i["uraian"]: i["vol"] for b in q["rab"]["bab"] for i in b["items"]}["Kolom - Beton"]; self.assertAlmostEqual(vol(p), vol(p0) / 2, delta=0.006); self.assertAlmostEqual(p["bbs"]["total_kg"], p0["bbs"]["total_kg"] / 2, places=1)

    def test_ahs_wilayah_lain_lewat_kode(self):
        with tempfile.TemporaryDirectory() as d:
            lain = [dict(a, u="Beton mutu setara K-225 (wilayah lain)") if a["c"] == "K156" else a for a in AHS]; self.siapkan(d, lain); json.dump(AHS, open(os.path.join(d, "acuan.json"), "w"))
            r, p = self.sync(d, self.E, "--ahs-acuan", os.path.join(d, "acuan.json")); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn("disamakan lewat kode", r.stdout)
            it = {i["uraian"]: i for b in p["rab"]["bab"] for i in b["items"]}; self.assertEqual(it["Kolom - Beton"]["harga"], 1500000)

    def test_ahs_kode_pengganti(self):
        """daftar harga wilayah yang tidak punya kode itu: berhenti sambil menyebut kodenya, jalan setelah ahs_ganti diisi"""
        with tempfile.TemporaryDirectory() as d:
            lain = [dict(a, u="Besi BjTP 280 (wilayah lain)", c="J92") if a["c"] == "L18" else a for a in AHS]; self.siapkan(d, lain); json.dump(AHS, open(os.path.join(d, "acuan.json"), "w"))
            r, p = self.sync(d, self.E, "--ahs-acuan", os.path.join(d, "acuan.json")); self.assertNotEqual(r.returncode, 0); self.assertIn("AHS L18 tidak ada", r.stdout); self.assertIn("ahs_ganti", r.stdout)
            f = os.path.join(d, "serasa.json"); c = json.load(open(f)); c["rab"]["ahs_ganti"] = {"L18": "J92"}; json.dump(c, open(f, "w"))
            r, p = self.sync(d, self.E, "--ahs-acuan", os.path.join(d, "acuan.json")); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual({i["uraian"]: i for b in p["rab"]["bab"] for i in b["items"]}["Kolom - Besi Polos"]["harga"], 15000)


if __name__ == "__main__":
    unittest.main()
