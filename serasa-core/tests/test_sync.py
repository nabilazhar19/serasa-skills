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


if __name__ == "__main__":
    unittest.main()
