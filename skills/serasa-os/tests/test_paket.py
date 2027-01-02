"""Uji rantai data tanpa SketchUp: rumah kecil buatan -> paket viewport -> isi lembar gambar -> kartu -> tanya.
python3 skills/serasa-os/tests/test_paket.py"""
import importlib.util, json, os, subprocess, sys, tempfile, unittest

SINI = os.path.dirname(os.path.abspath(__file__)); OS_ = os.path.dirname(SINI); GAMBAR = os.path.join(os.path.dirname(OS_), "serasa-gambar", "scripts", "susun.py")
PY = lambda *a: subprocess.run([sys.executable, *a], capture_output=True, text=True)


def kotak(b):
    """12 segitiga dari kotak [x0,y0,z0,x1,y1,z1] cm"""
    x, y, z = (b[0], b[3]), (b[1], b[4]), (b[2], b[5]); P = [(x[i], y[j], z[k]) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    F = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return [c for f in F for i in f for c in P[i]]


def rumah(d, lantai=1):
    """4x3 m per lantai: pondasi, sloof, kolom, dinding, ring, pintu, lantai, atap"""
    E, M = [], []
    def el(kode, tipe, b, nama, ruang="Kamar", level="L+000", mat="Beton", tag=""):
        E.append(dict(kode=kode, tipe=tipe, level=level, disiplin="STR", ruang=ruang, nama=nama, tag=tag, vol=round((b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2]) / 1e6, 4), dims=sorted([(b[3] - b[0]) / 100, (b[4] - b[1]) / 100, (b[5] - b[2]) / 100], reverse=True), bbox=b, pid=len(E)))
        M.append(dict(tag=tag, mat=mat, c=[200, 200, 200], a=1, p=kotak(b), e=[], k=kode))
    for i, (x0, y0, x1, y1) in enumerate(((-20, -20, 420, 20), (-20, 280, 420, 320), (-20, 20, 20, 280), (380, 20, 420, 280))): el(f"PD-BK40-{i}", "PD-BK40", [x0, y0, -70, x1, y1, -20], "Pondasi batu kali menerus", level="L-070", mat="Batu kali")
    for i, (x0, y0, x1, y1) in enumerate(((0, -7.5, 400, 7.5), (0, 292.5, 400, 307.5), (-7.5, 7.5, 7.5, 292.5), (392.5, 7.5, 407.5, 292.5))): el(f"SL-1520-{i}", "SL-1520", [x0, y0, -20, x1, y1, 0], "Sloof 15/20")
    for l in range(lantai):
        z = l * 300; lv = f"L+{z:03d}"
        for i, (x, y) in enumerate(((0, 0), (400, 0), (0, 300), (400, 300))): el(f"K-1515-{lv}-{i}", "K-1515", [x - 7.5, y - 7.5, z, x + 7.5, y + 7.5, z + 270], "Kolom praktis 15/15", level=lv)
        for i, b in enumerate(([7.5, -6, z, 150, 6, z + 270], [240, -6, z, 392.5, 6, z + 270], [150, -6, z + 210, 240, 6, z + 270], [7.5, 294, z, 392.5, 306, z + 270], [-6, 7.5, z, 6, 292.5, z + 270], [394, 7.5, z, 406, 292.5, z + 270])): el(f"W-HB12-{lv}-{i}", "W-HB12", b, "Dinding hebel 12,5 cm", level=lv, mat="Hebel")
        el(f"RB-1515-{lv}", "RB-1515", [-7.5, -7.5, z + 270, 407.5, 7.5, z + 285], "Ring balok 15/15", level=lv); el(f"P1-{lv}", "P1", [150, -4, z, 240, 4, z + 210], "Pintu 90x210", level=lv, mat="Kusen"); el(f"F-KR60-{lv}", "F-KR60", [7.5, 7.5, z - 5, 392.5, 292.5, z], "Keramik 60x60", level=lv, mat="Keramik")
    t = lantai * 300 + 60; el("R-AS-1", "R-AS", [-60, -60, t, 460, 360, t + 5], "Atap", level="ATAP", mat="Asbes")
    M.append(dict(tag="FURNITUR", mat="Kayu", c=[120, 90, 60], a=1, p=kotak([250, 150, 0, 380, 280, 45]), e=[]))
    w = lambda n, o: json.dump(o, open(os.path.join(d, n), "w"))
    w("model_elements.json", dict(meta=dict(file="uji.skp", tanpa_kode=1), elements=E)); w("model3d.json", dict(file="uji.skp", meshes=M)); w("katalog.json", dict(tipe={"K-1515": dict(kode="K-1515", kategori="struktur", nama="Kolom praktis 15/15", tulangan="4P8 S6-200")}, komponen=[]))
    w("project.json", dict(meta=dict(proyek="Rumah Uji", kode="0000_UJI", tier="S" if lantai == 1 else "M", gerbang="G3", rev=2, oleh="Rani", sync="2026-12-16T10:00:00Z", file="uji.skp", lengkap=False, peringatan=["1 objek di model belum berkode, jadi belum masuk RAB."]),
        level=[dict(kode="L+000", z=0)], elemen=[{k: e[k] for k in ("kode", "tipe", "level", "ruang", "vol", "dims", "nama")} for e in E], tipe_terpakai={}, rab=dict(total=90000000, per_m2=2500000, bab=[dict(bab="III", judul="Pekerjaan Struktur", subtotal=90000000, items=[dict(uraian="Kolom - Beton", ruang="Kamar", kode="K156", spec="Beton", vol=.24, sat="m3", harga=1500000, jumlah=360000, asumsi=False, catatan="")])],
        diff=dict(total_lama=88000000, total_baru=90000000, pekerjaan=[dict(uraian="Kolom - Beton", ruang="Kamar", sat="m3", vol_lama=.2, vol_baru=.24, selisih=60000)])), bbs=dict(total_kg=120.5, rab_kg=120.5, selisih_persen=0, rekap=[], tipe=[]), qa=dict(gate="G3", lolos=True), keputusan=["Dinding hebel 12,5 cm"], revisi=[]))
    return E


GAMBAR_UJI = {"L0": 0, "tanah": -20, "kop": {"proyek": "RUMAH UJI", "pemilik": "-", "untuk": "UJI"}, "as": {"x": [["1", 0], ["2", 400]], "y": [["A", 0], ["B", 300]]}, "ruang": [["KAMAR", 110, 200, 0, "F1"]], "daun": {"P1": {"engsel": "kiri", "sisi": -1}},
              "potongan": [["1", "x", 200, "AR-0401"]], "level": [[-.9, "DASAR GALIAN"], [-.2, "TANAH"], [0, "LANTAI"], [2.85, "ATAS RING BALOK"]], "kode_tipe": {"K-1515": "K1", "SL-1520": "S1"}, "catatan": ["UKURAN DALAM MM"],
              "tulangan": [{"kode": "K1", "nama": "KOLOM", "b": 150, "h": 150, "n": 4, "d": 8, "utama": "POKOK 4 BESI 8", "sengkang": "SENGKANG 6-200"}, {"kode": "B1", "nama": "BALOK", "b": 200, "h": 350, "n": 8, "d": 13, "ds": 8, "utama": "POKOK 8 D13", "sengkang": "SENGKANG 8-150"}],
              "lembar": [{"no": "AR-0201", "judul": "DENAH", "jenis": "denah", "skala": 50, "kolom": [[":lantai", "NOTASI LANTAI :", [["F1", "KERAMIK 60X60"]]], [":bahan", "", [":hebel", ":beton"]]]},
                         {"no": "AR-0301", "judul": "TAMPAK DEPAN", "jenis": "tampak", "skala": 50, "tampak": [{"judul": "TAMPAK DEPAN", "sumbu": "y", "arah": 1, "di": [90, 120], "keterangan": {"kanan": [[350, 1.2, "DINDING HEBEL"]]}}]},
                         {"no": "AR-0401", "judul": "POTONGAN 1", "jenis": "potongan", "skala": 50, "sumbu": "x", "pos": 200, "arah": 1, "di": [90, 130], "ruang": {"KAMAR": [150, 1.4, 0]}, "keterangan": {"kiri": [[300, 1.5, "HEBEL 12,5 CM"]], "bawah": [[150, -0.02, "KERAMIK"]], "bawah_di": 130}},
                         {"no": "ST-0201", "judul": "DENAH PONDASI DAN SLOOF", "jenis": "denah-pondasi", "skala": 50}, {"no": "ST-0301", "judul": "DETAIL PENULANGAN", "jenis": "penulangan", "skala": 10, "aset": [["detail_kolom", 60, 268, {}], ["detail_sudut", 170, 258, {}]]}]}


class RantaiData(unittest.TestCase):
    def test_paket_satu_lantai(self):
        with tempfile.TemporaryDirectory() as d:
            E = rumah(d); r = PY(os.path.join(OS_, "scripts", "paket.py"), d); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("belum berkode", r.stdout)
            e = json.load(open(os.path.join(d, "viewport", "elemen.json"))); self.assertEqual(len(e), len(E) + 1); th = {x["c"]: x["th"] for x in e}
            self.assertLess(th["pondasi"], th["sloof"]); self.assertLess(th["sloof"], th["dinding"]); self.assertEqual(th["dinding"], th["kolom"]); self.assertLess(th["ring"], th["atap"]); self.assertLess(th["atap"], th["lantai"]); self.assertEqual(e[-1]["c"], "perabot")

    def test_perabot_dari_tag_interior(self):
        with tempfile.TemporaryDirectory() as d:
            rumah(d); f = os.path.join(d, "model3d.json"); m = json.load(open(f)); m["meshes"] = m["meshes"][:-1]
            for tag, mat in (("INT/Lantai 1", "Material27"), ("INT/Lantai 1", "_"), ("ARS/Lt. 1", "wood3"), ("ARS/PRINT", "Keramik 60x60")): m["meshes"].append(dict(tag=tag, mat=mat, c=[9, 9, 9], a=1, p=kotak([250, 150, 0, 380, 280, 45]), e=[]))
            json.dump(m, open(f, "w")); PY(os.path.join(OS_, "scripts", "paket.py"), d); e = json.load(open(os.path.join(d, "viewport", "elemen.json")))
            self.assertEqual([x["c"] for x in e if not x["k"]], ["perabot", "perabot", "lain", "keramik"])   # kayu di tag arsitektur bukan perabot

    def test_ujung_pipa_dan_beton_tangga(self):
        """kode tambahan di logika-konstruksi.md: kalau kelasnya salah, cek_logika.cjs menganggap pipanya berakhir di udara dan tangganya tanpa beton"""
        s = importlib.util.spec_from_file_location("paket", os.path.join(OS_, "scripts", "paket.py")); p = importlib.util.module_from_spec(s); s.loader.exec_module(p)
        self.assertEqual([p.kelas(k, "", {}) for k in ("PB-FD", "PB-RD", "PB-SK", "PB-BK", "TG-B1")], ["plumbing"] * 4 + ["tangga"])

    def test_paket_dua_lantai_urut_per_level(self):
        with tempfile.TemporaryDirectory() as d:
            rumah(d, 2); PY(os.path.join(OS_, "scripts", "paket.py"), d); e = json.load(open(os.path.join(d, "viewport", "elemen.json"))); th = lambda c, lv: next(x["th"] for x in e if x["c"] == c and x["lv"] == lv)
            self.assertLess(th("kolom", "L+000"), th("ring", "L+000")); self.assertLess(th("ring", "L+000"), th("kolom", "L+300")); self.assertLess(th("kolom", "L+300"), th("dinding", "L+000")); self.assertLess(th("dinding", "L+000"), th("dinding", "L+300"))

    def test_gambar_dari_paket(self):
        with tempfile.TemporaryDirectory() as d:
            rumah(d); PY(os.path.join(OS_, "scripts", "paket.py"), d); v = os.path.join(d, "viewport"); json.dump(GAMBAR_UJI, open(os.path.join(v, "gambar.json"), "w")); f = os.path.join(d, "lembar.json"); r = PY(GAMBAR, "bikin", v, "-o", f); self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(json.load(open(f))["lembar"]), len(GAMBAR_UJI["lembar"]))


class TahapPipa(unittest.TestCase):
    """pipa bawah lantai, pipa kolam, toren, dan umpak alat di atap masuk tahap yang benar walaupun lantai dasarnya +0,000 dan ambang levelnya minus"""
    def test_pipa_ikut_letaknya(self):
        sys.path.insert(0, os.path.join(OS_, "scripts")); import paket as P
        LV = [("L+000", -100.0), ("L+330", 250.0), ("L+630", 560.0)]; T = P.urutan("M", [k for k, _ in LV]); nama = {t["id"]: t["n"] for t in T}
        def n(c, z0, z1, lv="L+000", sys_=None): return nama[P.tahap_el(dict(c=c, b=[0, 0, z0, 10, 10, z1], lv=lv, sys=sys_), T, 0.0, LV)]
        bawah = n("plumbing", -60, -49); self.assertIn("bawah lantai", bawah.lower())
        self.assertNotEqual(n("plumbing", -60, 200), bawah)                                         # pipa tegak yang nembus lantai dipasang bareng dindingnya
        self.assertEqual(n("plumbing", -60, -49, sys_="kolam"), nama[T[-1]["id"]])                  # pipa kolam ikut pekerjaan halaman
        self.assertEqual(n("plumbing", 600, 700, lv=None), n("plumbing", 600, 700, lv="L+630"))     # toren tanpa level ikut tingginya
        self.assertEqual(n("pondasi", 656, 664, lv="L+630"), n("plumbing", 656, 664, lv="L+630"))   # umpak alat di atap bukan pekerjaan pondasi


class Kartu(unittest.TestCase):
    def test_kartu_kecil_dan_bertanya(self):
        with tempfile.TemporaryDirectory() as d:
            rumah(d); k = os.path.join(OS_, "scripts", "kartu.py"); r = PY(k, d, "--isi", "pj.arsitek=Rani", "--isi", "proyek.target=100000000", "--isi", "keputusan=Atap asbes"); self.assertEqual(r.returncode, 0, r.stderr); self.assertLess(os.path.getsize(os.path.join(d, "kartu.json")), 4096)
            self.assertIn("penanggung jawab struktur", r.stdout); self.assertNotIn("Siapa arsitek", r.stdout); self.assertIn("AWAS", r.stdout); self.assertIn("Rp90.000.000", r.stdout)
            r = PY(k, d, "--isi", "pj.struktur=Budi"); self.assertIn("arsitek Rani", r.stdout); self.assertNotIn("penanggung jawab struktur", r.stdout); self.assertIn("Atap asbes", r.stdout)
            for i in range(60): PY(k, d, "--isi", "keputusan=" + "x" * 300) if i < 12 else None
            self.assertLess(os.path.getsize(os.path.join(d, "kartu.json")), 4096)

    def test_tanya(self):
        with tempfile.TemporaryDirectory() as d:
            rumah(d); q = lambda *a: PY(os.path.join(OS_, "scripts", "tanya.py"), d, *a).stdout
            self.assertIn("2.7x0.15x0.15".replace(".", ","), q("kode", "K-1515-L+000-0")); self.assertIn("4 elemen", q("tipe", "K-1515")); self.assertIn("Rp90.000.000", q("rab")); self.assertIn("Rp2.000.000", q("beda")); self.assertIn("belum berkode", q("bolong")); self.assertIn("baris lagi", q("cari", "K", "--maks", "2"))

    def test_audit_folder_tanpa_membuka_skp(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "0999_RUMAH UJI"); os.makedirs(os.path.join(f, "01 Model")); open(os.path.join(f, "01 Model", "uji.skp"), "wb").write(b"\xff\xfe\xff\x0eS\x00k\x00e\x00t\x00c\x00h\x00U\x00p\x00 \x00M\x00o\x00d\x00e\x00l\x00" + "\xff\xfe\xff\x08{26.0.0}".encode("latin1")); open(os.path.join(f, "denah.dwg"), "wb").write(b"AC1009" + b"\0" * 64)
            r = PY(os.path.join(OS_, "scripts", "audit_masuk.py"), f); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("R12", r.stdout)


if __name__ == "__main__":
    unittest.main(warnings="ignore")
