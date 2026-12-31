"""Uji alur 7 tahap dari POV PA dengan titik mulai beda (references/studi-kasus.md), plus rantai model -> rangka -> tulangan tanpa DED.
python3 skills/serasa-os/tests/test_tahapan.py"""
import base64, importlib.util, json, os, shutil, struct, subprocess, sys, tempfile, unittest

SINI = os.path.dirname(os.path.abspath(__file__)); OS_ = os.path.dirname(SINI); SK = lambda n: os.path.join(OS_, "scripts", n)
spec = importlib.util.spec_from_file_location("tahapan", SK("tahapan.py")); T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
PY = lambda *a: subprocess.run([sys.executable, *a], capture_output=True, text=True)
SIS = list(T.SISTEM)


def el(kode, tipe, dis, **k): return dict(kode=kode, tipe=tipe, disiplin=dis, level=k.pop("level", "L+000"), bbox=k.pop("bbox", [0, 0, 0, 10, 10, 10]), vol=.1, **k)


class Alur(unittest.TestCase):
    def setUp(s): s.d = tempfile.mkdtemp(); os.mkdir(os.path.join(s.d, "viewport")); s.addCleanup(shutil.rmtree, s.d)
    def w(s, n, o): json.dump(o, open(os.path.join(s.d, n), "w"))
    def j(s, *a, ok=True):
        r = PY(SK("tahapan.py"), s.d, *a); s.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr); return r.stdout + r.stderr
    def model(s, ars=1, str_=False, mep=False, geser=0, **qa):
        """data proyek buatan; qa menimpa laporan QA"""
        s.n = getattr(s, "n", 0) + 1
        E = [el("W-1", "W-HB10", "ARS", bbox=[geser, 0, 0, 400 + geser, 10, 300])] * ars
        if str_: E += [el(k + "-1", k, "STR") for k in ("PD-P1", "SL-1520", "K-3535", "B-2540")]
        if mep: E += [el(f"M-{i}", "PB", "MEP", sys=x, D=10) for i, x in enumerate(SIS)]
        s.w("model_elements.json", dict(elements=E)); s.w("viewport/elemen.json", [dict(i=i, k=e["kode"], t=e["tipe"], b=e["bbox"], lv=e["level"]) for i, e in enumerate(E)])
        s.w("project.json", dict(elemen=E, tipe_tanpa_katalog=[], qa=dict(waktu=f"t{s.n}", tanpa_kode_n=0, kode_ganda=[], bentrok=[], **{"bentrok_cakupan": dict(diperiksa=dict(STR=4, ARS=1, MEP=8), pasangan=3, dicek=3), **qa}))); s.logika()
    def logika(s, *temuan): s.w("logika.json", dict(sidik=T.sidik_logika(s.d), temuan=[dict(ruang="", letak="1:0,0", **t) for t in temuan]))
    def gambar(s, **k): s.w("periksa_gambar.json", {**dict(sidik=T.sidik_model(s.d), lulus=True, lengkap=True, lembar=[dict(no="AR-0201", paham=9, teknis=8), dict(no="AR-0202", paham=10, teknis=9)]), **k})
    def struktur(s, lulus=True):
        E = json.load(open(os.path.join(s.d, "viewport/elemen.json"))); k = T.sidik_struktur(E)
        s.w("struktur_desain.json", dict(bahan=dict(fc=25, fy=420, fys=280, selimut=dict(kolom=40, balok=40, pelat=20)), lokasi=dict(Ss=.7, S1=.3, situs="SD")))
        s.w("struktur.json", dict(sidik=k, batang=[1], catatan=[])); s.w("tulangan.json", dict(sidik=k, lulus=lulus, sistem="khusus", bawah=dict(lulus=True, pondasi={}, tangga={}, tanya=[]), elemen={"B1": dict(lulus=lulus), "K1": dict(lulus=True)})); s.logika()
    def analisis(s, tahap):
        """isi lembar kerja analisis wajib satu tahap dengan jawaban yang sah"""
        import analisis as A; g = os.path.join(s.d, "potongan.png"); open(g, "w").close(); PY(SK("analisis.py"), s.d, "--tahap", str(tahap)); D, S, B = A.susun(s.d, tahap)
        J = {r["id"]: dict(jawab=f"Baris {r['id']} sudah dilihat: ukurannya 150 x 300 mm, dipikul balok di bawahnya, dan sisanya 40 mm. " * 2, hitung="0,15 x 0,3 x 2400 = 108", bukti="potongan.png", baru="sudah dicek sambungan, tinggi, arah air, dan urutan pasangnya, tidak ada yang baru") for r in B}
        k = next(iter(J), None); k and J[k].update(temuan="baloknya kurang 20 mm", tindak="balok diperbesar lalu disimpan di model", selesai="balok sekarang 150 x 320 mm, diukur lagi di model")
        s.w("jawab.json", J); PY(SK("analisis.py"), s.d, "--tahap", str(tahap), "--isi", os.path.join(s.d, "jawab.json"), "--oleh", "Rani"); s.w("baca.json", {i: "dihitung ulang dari awal, hasilnya sama" for i in J}); PY(SK("analisis.py"), s.d, "--tahap", str(tahap), "--dibaca", os.path.join(s.d, "baca.json"), "--oleh", "Doni")
        r, k = A.nilai(s.d, tahap); s.assertTrue(r or len(B) == 0, k)
    def isi(s, tahap, kecuali=()):
        """tandai semua butir tangan di satu tahap, sesudah lembar kerja analisisnya dijawab"""
        if tahap < 5: s.analisis(tahap)
        S, D, L, kini, _ = T.nilai(s.d); b = [x["id"] for x in L[tahap - 1]["butir"] if x["jenis"] != "otomatis" and x["id"] not in kecuali]
        return s.j("--lulus", ",".join(b), "--oleh", "Rani", "--bukti", "dicek di uji")

    # --- titik mulai
    def butir(s): return {x["id"] for t in T.nilai(s.d)[2] for x in t["butir"]}
    def test_belum_dicatat_bertanya(s): s.assertIn("Tanyakan ke PA", s.j())
    def test_A_dari_nol(s):
        o = s.j("--mulai", ""); s.assertIn("Tahap 1 dari 7", o); s.assertIn("Tanya PA: [1.1]", o); s.assertTrue({"1.2", "1.3"} <= s.butir())
    def test_B_denah_dan_3d(s):
        s.model(); o = s.j("--mulai", "denah,skp"); s.assertIn("Tahap 1", o); s.assertFalse({"1.2", "1.3", "1.5"} & s.butir()); s.assertTrue({"1.8", "1.9", "1.11"} <= s.butir())
        s.assertIn("belum lulus", s.j("--lulus", "2.6", "--oleh", "AI", "--bukti", "x", ok=False))
    def test_C_cuma_dwg(s): s.j("--mulai", "denah,dwg"); s.assertTrue({"1.2", "1.4"} <= s.butir())
    def test_D_ded_lengkap_minta_rab(s):
        s.model(str_=True, mep=True); s.struktur(); p = json.load(open(os.path.join(s.d, "project.json"))); p["rab"] = dict(total=5e8, bab=[]); s.w("project.json", p)
        o = s.j("--mulai", "denah,skp,ded,struktur,mep"); s.assertTrue({"1.5", "2.1", "3.2"} <= s.butir()); s.assertIn("Tahap 1", o); s.assertIn("belum sah: tahap 7", o)
    def test_E_struktur_ada_mep_belum(s):
        s.model(str_=True); s.struktur(); s.j("--mulai", "denah,skp,struktur"); s.isi(1); o = s.isi(2); s.assertIn("Tahap 3", o); s.assertIn("Tanya PA: [3.1]", o)
    def test_F_sedang_dibangun(s): s.model(str_=True, mep=True); o = s.j("--mulai", "denah,skp,ded,struktur,mep,rab,bangun"); s.assertTrue({"1.6", "7.1"} <= s.butir()); s.assertIn("belum sah: tahap 2", o)
    def test_G_renovasi(s): s.j("--mulai", "denah,skp,renovasi"); s.assertIn("1.7", s.butir())
    def test_bahan_salah_ditolak(s): s.assertIn("tidak dikenal", s.j("--mulai", "denah,sketsa", ok=False))

    # --- sampai selesai, dan yang tidak boleh lolos
    def test_sampai_rab(s):
        s.model(str_=True, mep=True); s.struktur(); s.j("--mulai", "denah,skp")
        for t in range(1, 5): s.isi(t)
        o = s.isi(5); s.assertIn("Tahap 5", o); s.assertIn("belum dikirim lewat pemeriksa", o); s.gambar(); s.isi(6)
        o = s.j(); s.assertIn("Tahap 7", o); p = json.load(open(os.path.join(s.d, "project.json"))); p["rab"] = dict(total=5e8, bab=[dict(items=[dict(asumsi=True)])]); s.w("project.json", p); s.assertIn("1 baris asumsi", s.isi(7))
        p["rab"]["bab"] = [dict(items=[dict(asumsi=False)])]; s.w("project.json", p); s.assertIn("Semua tahap perencanaan lulus", s.j())
    def test_logika_konstruksi_menahan_tahap(s):
        """dinding yang tidak sampai balok menahan tahap 2, pipa buntu menahan tahap 3, dan yang disengaja atas nama orang tidak menahan"""
        s.model(str_=True, mep=True); s.struktur(); s.j("--mulai", "denah,skp"); d = dict(jenis="dinding", ket="sekitar 30 m berhenti di +2.70, kurang 13 cm"); s.logika(d); s.isi(1); o = s.isi(2)
        s.assertIn("Tahap 2", o); s.assertIn("[2.12]", o); s.assertIn("1 dinding tidak sampai balok", o); s.assertIn("kurang 13 cm", o); s.assertIn("dinilai dari data", s.j("--lulus", "2.12", "--oleh", "Rani", "--bukti", "x", ok=False)); s.j("--tidak-perlu", "2.12", "--oleh", "Rani", "--bukti", "x", ok=False)
        s.logika(dict(d, boleh=1)); o = s.j(); s.assertIn("Tahap 3", o); s.logika(dict(jenis="pipa", ket="air kotor: PB-1 berakhir di -0.54 tanpa sambungan")); o = s.isi(3); s.assertIn("Tahap 3", o); s.assertIn("1 ujung pipa tanpa sambungan", o)
        s.logika(dict(jenis="besi", ket="kolom 150x300 punya 7 variasi besi, maksimal 3")); s.assertIn("[2.13]", s.j())
    def test_logika_basi_bukan_lulus(s):
        """model berubah dan pemeriksanya belum jalan lagi: butirnya balik ke belum, bukan tetap lulus"""
        s.model(str_=True); s.struktur(); s.assertTrue(T.a_logika("dinding")(T.Data(s.d))[0]); E = json.load(open(os.path.join(s.d, "viewport/elemen.json"))); E[0]["b"][5] = 200; s.w("viewport/elemen.json", E); s.assertIsNone(T.a_logika("dinding")(T.Data(s.d))[0])
    def test_gambar_wajib_lewat_pemeriksa(s):
        s.model(); a = lambda **k: (s.gambar(**k), T.a_gambar(T.Data(s.d)))[1]; s.assertIsNone(T.a_gambar(T.Data(s.d))[0]); r, k = a(); s.assertTrue(r, k); s.assertIn("terendah 8", k)
        for x, kata in ((dict(lulus=False), "draf"), (dict(lengkap=False), "belum satu set"), (dict(sidik="lama"), "model berubah")): r, k = a(**x); s.assertIs(r, False); s.assertIn(kata, k)
    def test_tahap_tidak_bisa_dilompati(s): s.model(str_=True, mep=True); s.struktur(); s.j("--mulai", "denah,skp"); s.j("--lulus", "3.1", "--oleh", "Rani", "--bukti", "x", ok=False); s.j("--tidak-perlu", "2.6", "--oleh", "Rani", "--bukti", "x", ok=False)
    def test_ai_tidak_memutuskan_untuk_pa(s): s.model(); s.j("--mulai", "denah,skp"); s.assertIn("keputusan PA", s.j("--lulus", "1.12", "--oleh", "AI", "--bukti", "x", ok=False)); s.assertIn("dinilai dari data", s.j("--lulus", "1.8", "--oleh", "Rani", "--bukti", "x", ok=False)); s.assertIn("wajib diisi", s.j("--lulus", "1.9", "--oleh", "AI", ok=False))
    def test_dinding_digeser_minta_cek_ulang(s):
        s.model(); s.j("--mulai", "denah,skp"); s.assertIn("Tahap 2", s.isi(1)); s.model(geser=20); o = s.j(); s.assertIn("Tahap 1", o); s.assertIn("model berubah sejak dicek", o)
    def test_struktur_berubah_tulangan_kedaluwarsa(s):
        s.model(str_=True); s.struktur(); s.j("--mulai", "denah,skp"); s.isi(1); s.isi(2); E = json.load(open(os.path.join(s.d, "viewport/elemen.json"))); E[3]["b"] = [0, 0, 0, 40, 40, 300]; s.w("viewport/elemen.json", E); s.logika(); o = s.j(); s.assertIn("Tahap 2", o); s.assertIn("bukan dari model yang sekarang", o)
    def test_balok_gagal_menahan_tahap(s): s.model(str_=True); s.struktur(lulus=False); s.j("--mulai", "denah,skp"); s.isi(1); o = s.isi(2); s.assertIn("Tahap 2", o); s.assertIn("B1", o); s.assertIn("[2.5]", o)
    def test_pondasi_belum_jelas_ditanyakan(s):
        s.model(str_=True); s.struktur(); s.j("--mulai", "denah,skp"); s.isi(1); t = json.load(open(os.path.join(s.d, "tulangan.json"))); t["bawah"] = dict(lulus=False, tanya=["PD-P1: daya dukung tanah berapa kPa?"]); s.w("tulangan.json", t); o = s.isi(2); s.assertIn("Tahap 2", o); s.assertIn("daya dukung tanah", o)
    def test_pengecualian_atas_nama_orang_tetap_tampil(s):
        s.model(str_=True, mep=True); s.struktur(lulus=False); s.j("--mulai", "denah,skp"); s.isi(1); s.j("--tidak-perlu", "2.5", "--oleh", "AI", "--bukti", "x", ok=False); s.j("--tidak-perlu", "2.5", "--oleh", "Rani", "--bukti", "batas biaya"); o = s.isi(2); s.assertIn("Tahap 3", o); s.assertIn("Pengecualian oleh Rani", o)
    def test_bentrok_tanpa_mep_atau_terpotong(s):
        for c, kata in ((dict(diperiksa=dict(STR=4, ARS=1), pasangan=3, dicek=3), "MEP"), (dict(diperiksa=dict(STR=4, ARS=1, MEP=8), pasangan=900, dicek=400), "400 dari 900"), (None, "plugin terbaru")):
            s.model(str_=True, mep=True, bentrok_cakupan=c); r, k = T.a_bentrok(T.Data(s.d)); s.assertFalse(r); s.assertIn(kata, k)
    # --- salah baca yang ketahuan di data Andara, 23 Des 2026
    def mep(s, *E): s.w("model_elements.json", dict(elements=[el(f"M-{i}", e.pop("tipe", "PB"), "MEP", **e) for i, e in enumerate(E)])); return T.Data(s.d)
    def test_kabel_umum_dianggap_ada(s):
        pipa = [dict(sys=x) for x in SIS if not x.startswith("kabel-")]
        r, k = T.a_sistem(s.mep(*pipa, dict(sys="kabel"))); s.assertTrue(r, k)
        r, k = T.a_sistem(s.mep(*pipa)); s.assertFalse(r); s.assertIn("kabel", k.lower())
    def test_alat_bukan_pipa(s):
        alat = [dict(sys="air-bersih", tipe="TO1"), dict(sys="air-kotor", tipe="BK1"), dict(sys="air-bersih", nama="Filter air")]
        r, k = T.a_diameter(s.mep(dict(sys="air-bersih", D=20), *[dict(x) for x in alat])); s.assertTrue(r, k); s.assertIn("3 alat", k)
        r, k = T.a_diameter(s.mep(dict(sys="air-bersih", D=20), dict(sys="air-kotor"), *[dict(x) for x in alat])); s.assertFalse(r); s.assertIn("1 dari 2", k); s.assertIn("M-1", k)
    def test_rab_dari_rab_json(s):
        s.assertIsNone(T.a_rab(T.Data(s.d))[0]); s.w("rab.json", dict(total=1e9, baris=[dict(t=1)] * 3, tunggu=[dict()] * 2)); r, k = T.a_rab(T.Data(s.d)); s.assertIs(r, False); s.assertIn("2 belum ada harga", k)
        s.w("rab.json", dict(total=1e9, baris=[dict(t=1)] * 3, tunggu=[])); s.assertTrue(T.a_rab(T.Data(s.d))[0])
    def test_env_opsional(s):
        s.model(); s.j("--mulai", "denah,skp"); o = s.isi(1, kecuali=("1.13",)); s.assertIn("Tahap 2", o); s.assertIn("Opsional, tawarkan sekali: [1.13]", o); s.assertTrue(T.nilai(s.d)[2][0]["lulus"]); n = T.papan_ringkas(T.papan(s.d))["per"][0]; s.assertEqual(n[0], n[1])
        s.j("--tidak-perlu", "1.13", "--oleh", "AI", "--bukti", "x", ok=False); s.j("--tunda", "1.13", "--oleh", "Rani", "--bukti", "x", ok=False); s.assertNotIn("Opsional", s.j("--tidak-perlu", "1.13", "--oleh", "Rani", "--bukti", "nggak dipakai"))
    def test_env_cuma_ikut_arsitektur(s):
        env = lambda: next(x for x in T.nilai(s.d)[2][0]["butir"] if x["id"] == "1.13")["status"]
        s.model(); s.j("--mulai", "denah,skp"); s.isi(1); s.model(str_=True, mep=True); s.assertEqual(env(), "lulus"); s.model(str_=True, mep=True, geser=20); s.assertEqual(env(), "cek_ulang")
    def test_tunda_membuka_tahap_tapi_jadi_utang(s):
        s.model(str_=True, mep=True); s.struktur(); s.j("--mulai", "denah,skp"); s.isi(1, kecuali=("1.10", "1.11")); s.j("--tunda", "1.10,1.11", "--oleh", "AI", "--bukti", "x", ok=False)
        o = s.j("--tunda", "1.10,1.11", "--oleh", "Rani", "--bukti", "nunggu ukuran lapangan"); s.assertIn("Tahap 2", o); s.assertIn("harus beres sebelum tahap 5: 1.10, 1.11", o)
        s.assertFalse(T.nilai(s.d)[2][1]["lulus"]); s.isi(2); s.assertFalse(T.nilai(s.d)[2][1]["lulus"], "tahap sesudah utang belum sah"); s.isi(3); o = s.isi(4)
        s.assertIn("Tahap 1", o); s.assertIn("[1.10]", o); s.j("--lulus", "5.1", "--oleh", "AI", "--bukti", "x", ok=False); o = s.j("--lulus", "1.10,1.11", "--oleh", "Rani", "--bukti", "sudah dicek"); s.assertIn("Tahap 5", o); s.j("--tunda", "5.1", "--oleh", "Rani", "--bukti", "x", ok=False)
    def test_papan_untuk_dashboard(s):
        P = T.papan(s.d); s.assertIsNone(P["punya"]); s.assertIsNone(P["berikut"]); s.assertEqual(len(P["tahap"]), 7); s.assertFalse(T.papan_ringkas(P)["dicatat"])
        s.model(); s.j("--mulai", "denah,skp"); s.j("--gagal", "1.9", "--oleh", "AI", "--bukti", "2 ruang beda"); P = T.papan(s.d); R = T.papan_ringkas(P); s.assertEqual((R["kini"], R["gagal"], R["berikut"]["id"]), (1, 1, "1.9")); s.assertNotIn("sidik", json.dumps(P))
        t = [x[k] for t in P["tahap"] for x in t["butir"] for k in ("syarat", "langkah", "ket")] + [t[k] for t in P["tahap"] for k in ("masukan", "keluaran")]; s.assertEqual([x for x in t if __import__("re").search(r"\.json|\.cjs|\.py|`", x)], [], "dashboard dibaca orang, jangan ada nama berkas atau perintah")
    def test_qa_basi(s):
        s.model(); s.j("--mulai", "denah,skp"); p = json.load(open(os.path.join(s.d, "project.json"))); s.model(geser=30); q = json.load(open(os.path.join(s.d, "project.json"))); q["qa"] = p["qa"]; s.w("project.json", q); s.assertIn("model berubah sejak QA", s.j())
    def test_kartu_menyebut_tahap(s): s.model(); s.j("--mulai", "denah,skp"); o = PY(SK("kartu.py"), s.d); s.assertIn("Tahap: 1 Validasi", o.stdout, o.stderr)
    def test_butir_dari_pelajaran_andara(s):
        """kondisi lapangan cuma ditanyakan kalau sudah dibangun; dua hitungan terpisah berlaku buat semua proyek"""
        for bahan, lapangan in (("denah,skp", False), ("denah,skp,ded,struktur,bangun", True)):
            with tempfile.TemporaryDirectory() as d:
                json.dump({}, open(os.path.join(d, "project.json"), "w")); subprocess.run([sys.executable, SK("tahapan.py"), d, "--mulai", bahan], capture_output=True, text=True)
                b = [x["id"] for t in T.papan(d)["tahap"] for x in t["butir"]]; s.assertEqual("2.10" in b, lapangan, bahan); s.assertIn("2.11", b)
    def test_dokumen_sama_dengan_skrip(s): s.assertEqual(open(os.path.join(OS_, "references", "tahapan.md"), encoding="utf-8").read(), T.dokumen(), "jalankan: tahapan.py --dokumen > references/tahapan.md")


class NamaRuang(unittest.TestCase):
    """ruang.cjs: nama dari denah dan nama usulan AI dicatat terpisah, dan yang salah tulis ditolak."""
    def setUp(s):
        s.d = tempfile.mkdtemp(); s.addCleanup(shutil.rmtree, s.d); os.makedirs(os.path.join(s.d, "viewport"))
        b = base64.b64encode(struct.pack("<9h", 0, 0, 0, 500, 0, 0, 0, 500, 0) + struct.pack("<3H", 0, 1, 2)).decode()
        for n, x in (("model", {"b": b, "np": 18, "o": [0, 0, 0], "u": 1, "ch": [[0, 0, 3, 3]]}), ("elemen", [{"i": 0, "c": "plat", "b": [0, 0, -12, 500, 500, 0]}])): json.dump(x, open(os.path.join(s.d, "viewport", n + ".json"), "w"))
        if not shutil.which("node"): s.skipTest("node tidak ada")
    def r(s, *a): return subprocess.run(["node", SK("ruang.cjs"), s.d, *a], capture_output=True, text=True)
    def isi(s): return json.load(open(os.path.join(s.d, "ruang.json"), encoding="utf-8"))
    def test_nama_denah_dan_usulan(s):
        s.assertEqual(s.r("--nama", "1:100,200=Dapur").returncode, 0); s.assertEqual(s.isi(), {"nama": [["Dapur", 100, 200, 0]]})
        r = s.r("--usulan", "1:300,200=Teras"); s.assertEqual(s.isi()["nama"][1], ["Teras", 300, 200, 0, "usulan"]); s.assertIn("Teras (usulan AI)", r.stdout); s.assertNotIn("Dapur (usulan AI)", r.stdout)
        s.r("--nama", "1:300,200=Teras"); s.assertEqual(s.isi()["nama"][1], ["Teras", 300, 200, 0])   # ternyata ada di denah
    def test_salah_tulis_ditolak(s):
        for x in ("Dapur", "9:1,1=Dapur", "0:1,1=Dapur"): s.assertEqual(s.r("--nama", x).returncode, 2, x)
        s.assertFalse(os.path.exists(os.path.join(s.d, "ruang.json")))


class HargaKasar(unittest.TestCase):
    def test_yang_belum_dimodel_disebut(s):
        with tempfile.TemporaryDirectory() as d:
            I = [dict(uraian="Kolom beton", ruang="-", jumlah=5e6, vol=1, sat="m3", harga=5e6, src=dict(tipe="K1")), dict(uraian="Galian", ruang="-", jumlah=1e6, vol=1, sat="m3", harga=1e6, asumsi=True)]
            json.dump(dict(meta=dict(rev=3), elemen=[dict(kode="a", disiplin="STR")], tipe_tanpa_rab=["W-HB10"], rab=dict(bab=[dict(bab="III", judul="Struktur", items=I)])), open(os.path.join(d, "project.json"), "w"))
            o = PY(SK("tanya.py"), d, "harga").stdout; s.assertIn("Rp5.000.000, cuma", o); s.assertIn("arsitektur, MEP", o); s.assertIn("W-HB10", o); s.assertIn("Galian", o)


@unittest.skipUnless(shutil.which("node") and importlib.util.find_spec("numpy"), "butuh node dan numpy")
class ModelKeTulangan(unittest.TestCase):
    def test_tanpa_ded(s):
        """rumah 2 lantai buatan dengan kode standar, tanpa DED: model -> paket -> rangka -> tulangan"""
        sp = importlib.util.spec_from_file_location("tp", os.path.join(SINI, "test_paket.py")); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
        with tempfile.TemporaryDirectory() as d:
            P.rumah(d); E, M = [], []
            def tambah(kode, tipe, b, lv): E.append(dict(kode=kode, tipe=tipe, level=lv, disiplin="STR", ruang="-", nama=kode, tag="STR", vol=round((b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2]) / 1e6, 4), dims=sorted([(b[i + 3] - b[i]) / 100 for i in range(3)], reverse=True), bbox=b)); M.append(dict(tag="STR", mat="Beton", c=[200] * 3, a=1, p=P.kotak(b), e=[], k=kode))
            X, Y, z0 = (0, 350, 700), (0, 350), 320
            for i, x in enumerate(X):
                for j, y in enumerate(Y):
                    tambah(f"PD-{i}{j}", "PD-P2", [x - 70, y - 35, -110, x + 70, y + 35, -50], "L-110")
                    for q in (-1, 1): tambah(f"BP-{i}{j}{q}", "BP-30", [x + q * 40 - 15, y - 15, -710, x + q * 40 + 15, y + 15, -110], "L-710")
                    for l in (0, 1): tambah(f"K-{l}{i}{j}", "K-3535", [x - 17.5, y - 17.5, -50 if l == 0 else z0, x + 17.5, y + 17.5, z0 * (l + 1)], f"L+{l * z0:03d}")
            for z, t in ((0, "SL-2540"), (z0, "B-2540"), (2 * z0, "B-2540")):
                for j, y in enumerate(Y): tambah(f"{t}-x{z}{j}", t, [0, y - 12.5, z - 40, 700, y + 12.5, z], f"L+{z:03d}")
                for i, x in enumerate(X): tambah(f"{t}-y{z}{i}", t, [x - 12.5, 0, z - 40, x + 12.5, 350, z], f"L+{z:03d}")
                if z: tambah(f"PL-{z}", "PL-12", [0, 0, z - 12, 700, 350, z], f"L+{z:03d}")
            for n, o in (("model_elements.json", dict(meta=dict(file="uji.skp"), elements=E)), ("model3d.json", dict(file="uji.skp", meshes=M))): json.dump(o, open(os.path.join(d, n), "w"))
            r = PY(SK("paket.py"), d); s.assertEqual(r.returncode, 0, r.stderr); r = PY(SK("rangka_beton.py"), d); s.assertNotEqual(r.returncode, 0)
            json.dump(dict(bahan=dict(fc=25, fy=420, fys=280, selimut=dict(kolom=40, balok=40, pelat=20)), lokasi=dict(Ss=.75, S1=.35, situs="SD")), open(os.path.join(d, "struktur_desain.json"), "w"))
            r = PY(SK("rangka_beton.py"), d); s.assertEqual(r.returncode, 0, r.stderr); st = json.load(open(os.path.join(d, "struktur.json"))); s.assertEqual(len(st["tumpuan"]), 6); s.assertEqual(sum(m["g"] == "kolom" for m in st["batang"]), 18, r.stdout); s.assertEqual(st["pelat_tipe"]["S-1"]["t"], 120)
            r = subprocess.run(["node", SK("tulangan.cjs"), d, "--pakai"], capture_output=True, text=True); s.assertIn(r.returncode, (0, 1), r.stderr); t = json.load(open(os.path.join(d, "tulangan.json"))); print(r.stdout)
            s.assertEqual(t["sistem"], "khusus"); s.assertTrue(all(h["tipe"] for h in t["elemen"].values())); s.assertTrue(t["lulus"], r.stdout); D = T.Data(d); s.assertTrue(T.a_sambung(D)[0], T.a_sambung(D)); s.assertIsNotNone(D.lg, "cek_logika.cjs harus jalan sendiri kalau hasilnya belum ada"); s.assertEqual(T.a_logika("celah")(D), (True, "tidak ada temuan")); s.assertTrue(T.a_tulangan(D)[0]); s.assertTrue(T.a_bawah(D)[0], r.stdout); b = t["bawah"]["pondasi"]; s.assertEqual([v["tiang"]["jumlah"] for v in b.values()], [2]); s.assertTrue(t["bawah"]["asumsi"]); s.assertTrue(T.a_rangka(D)[0], T.a_rangka(D))

    def test_satu_tiang(s):
        """dua kolom di cap satu tiang, dan kolom yang bergeser dari tiangnya, berbagi satu titik tumpu di as tiang"""
        sp = importlib.util.spec_from_file_location("rb", SK("rangka_beton.py")); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
        R = dict(simpul=[[0, 0, -85], [0, 40, -35], [335, 0, -85], [700, 0, -85], [900, 0, -85]], batang=[], penampang={}, catatan=[], tumpuan=[[0, "jepit", 0, 0, "P1", 1], [1, "jepit", 0, 40, "P1", 1], [2, "jepit", 335, 0, "P1", 2], [3, "jepit", 700, 0, "P1", 3], [4, "jepit", 900, 0, "P2", 4]])
        B.satukan_tiang(R, {1: dict(jenis="tiang", tiang=1, tiang_xy=[[0, 0, 30, 500]]), 2: dict(jenis="tiang", tiang=1, tiang_xy=[[300, 0, 30, 500]]), 3: dict(jenis="tiang", tiang=1, tiang_xy=[[700, 0, 30, 500]]), 4: dict(jenis="tiang", tiang=2, tiang_xy=[[860, 0, 30, 500], [940, 0, 30, 500]])})
        s.assertEqual([t[:2] for t in R["tumpuan"]], [[0, "sendi"], [5, "sendi"], [3, "sendi"], [4, "jepit"]]); s.assertEqual(R["simpul"][5], [300, 0, -85]); s.assertEqual([(m["a"], m["b"], m["g"]) for m in R["batang"]], [(1, 0, "kaku"), (2, 5, "kaku")]); s.assertIn("KAKU", R["penampang"])


if __name__ == "__main__": unittest.main()
