"""Regresi FRS tanpa koneksi Google Sheets atau model live."""
import json
import unittest
from pathlib import Path

from build_rab import Builder, DS, build_audit, material_requests, plan_patch
from frs import concrete, power, review, well
import test_builder


class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).resolve().parents[1]/"examples/frs.json").read_text())

    def test_well(self):
        rows = self.data["wells"]
        self.assertEqual(well(rows)["minimum_m"], 10.5)
        rows[1]["feasible"] = False
        self.assertIn("verifikasi", well(rows)["status"])
        self.assertEqual(well(rows)["minimum_m"], 7)
        rows[1]["feasible"] = True
        del rows[1]["distances_m"]["septic"]
        with self.assertRaises(ValueError):
            well(rows)
        self.assertIsNone(well([])["candidate"])

    def test_power(self):
        rows = self.data["loads"]
        rows.append(dict(rows[0], id="lampu", house="B", qty=1, va=100))
        result = power(rows)
        self.assertEqual(result["Rumah"]["known_va"], 1800)
        self.assertEqual(result["Rumah"]["demand_va"], 1170)
        self.assertTrue(result["Rumah"]["estimated"])
        self.assertEqual(result["B"]["demand_va"], 65)
        del rows[1]["pf"]
        self.assertIsNone(power(rows)["Rumah"]["demand_va"])
        with self.assertRaises(ValueError):
            power(rows + rows[:1])

    def test_ground_and_access(self):
        result = review(self.data)
        self.assertIn("±0,00", result["ask"])
        self.assertEqual(result["uncovered"], ["tangga-monyet"])
        self.data["earth"]["datum"] = "patok A setinggi lantai"
        self.data["functional"][1]["included_in"] = "Paket toren"
        self.assertNotIn("ask", review(self.data))
        self.assertFalse(review(self.data)["uncovered"])

    def test_ded(self):
        row, = self.data["structure"]
        parts = concrete([row])[0]["parts"]
        self.assertEqual([r["vol"] for r in parts], [2.8, 28.288, 7.347, 0.17])
        self.assertEqual([r["sat"] for r in parts], ["m²","kg","kg","m³"])
        row.update(polos=[], ulir=None)
        with self.assertRaises(ValueError):
            concrete([row])
        row["none"] = {"polos":"Tidak ada pada BBS"}
        parts = concrete([row])[0]["parts"]
        self.assertEqual(parts[1]["status"], "pending")
        self.assertEqual(parts[2]["vol"], 0)

    def test_strfast(self):
        report = {"placement":[dict(id="B", supports=["K1","K2"], clear_mm=3000,
                 xy=[[0,0],[0,3000],[150,3000],[150,0]], z=[2600,3000])]}
        row = dict(id="B", basis="StrFast", source="portal", overlap_m3=0,
                   excluded_m2=0.3, ulir=dict(kg_m3=100, source="contoh"))
        parts = concrete([row], report)[0]["parts"]
        self.assertEqual([r["vol"] for r in parts], [2.55,18,None,0.18])
        self.assertTrue(parts[0]["estimated"])
        with self.assertRaises(ValueError):
            concrete([], report)
        with self.assertRaises(ValueError):
            concrete([dict(row, gross_m3=1)], report)
        report["placement"][0]["clear_mm"] = 3010
        with self.assertRaises(ValueError):
            concrete([row], report)


class MaterialTests(unittest.TestCase):
    def setUp(self):
        fixture = test_builder.QuantityProvenanceTests()
        fixture.setUp()
        self.spec, self.ahs = fixture.spec, fixture.ahs
        self.rows = self.spec["bab"][0]["rows"]

    def build(self):
        b = Builder(self.spec, self.ahs).build()
        self.assertFalse(b.errors)
        audit, prices = build_audit(self.spec, b, "RAB")
        return b, audit, prices

    def test_confirm_unchanged_spec(self):
        self.rows.append(dict(type="ahs", spec="Cat", vol=6, material_proposal="Cat akrilik"))
        b, audit, prices = self.build()
        self.assertIn("Cat akrilik", str(audit))
        rule = material_requests(2,b)[0]["addConditionalFormatRule"]["rule"]
        self.assertEqual(material_requests(2,b,[rule]), [])
        del self.rows[0]["material_proposal"]
        updated, audit, prices = self.build()
        self.assertNotIn("Cat akrilik", str(audit))
        self.assertEqual(plan_patch(updated,[r["c"] for r in b.rows],"Audit",prices)[1], [])
        self.assertEqual(material_requests(2,updated,[{},rule]),
                         [{"deleteConditionalFormatRule":{"sheetId":2,"index":1}}])

    def test_proposal_preserves_status(self):
        self.rows.extend([dict(type="ahs", spec="Cat", vol=4, estimated=True, material_proposal="Cat"),
                          dict(type="pending", uraian="Akses", material_proposal="Baja")])
        b, _, _ = self.build()
        ranges = material_requests(1,b)[0]["addConditionalFormatRule"]["rule"]["ranges"]
        for r in ranges:
            self.assertTrue(r["endColumnIndex"] <= 7 or r["startColumnIndex"] >= 9)
            self.assertTrue(b.rows[r["startRowIndex"]-DS+1].get("material_proposal"))
        self.assertEqual(len(ranges), 3)

    def test_partial_confirmation(self):
        self.spec["walls"] = [dict(room="WC", lantai="L1", parts={"putih":8},
                                   material_proposals={"finish":{"putih":"Cat akrilik"}})]
        self.spec["openings"] = [dict(code="P1", jenis="Pintu", ruang="WC", lantai="L1",
                                      spec="Pintu", material_proposal="Aluminium")]
        self.rows.extend([dict(type=t) for t in ("wall_plaster","wall_finish","openings")])
        def proposals():
            return [r["material_proposal"] for r in self.build()[0].rows if r.get("material_proposal")]
        self.assertEqual(proposals(), ["Cat akrilik","Aluminium"])
        del self.spec["walls"][0]["material_proposals"]["finish"]["putih"]
        self.assertEqual(proposals(), ["Aluminium"])


if __name__ == "__main__":
    unittest.main()
