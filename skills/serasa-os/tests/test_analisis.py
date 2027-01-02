"""Uji lembar kerja analisis wajib: benda yang harus kepilih, benda yang tidak boleh kepilih, dan jawaban ngasal yang harus ditolak.
python3 skills/serasa-os/tests/test_analisis.py"""
import json, os, shutil, subprocess, sys, tempfile, unittest

OS_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SK = os.path.join(OS_, "scripts", "analisis.py"); sys.path.insert(0, os.path.dirname(SK)); import analisis as A
e = lambda k, t, c, *b, **x: dict(k=k, t=t, c=c, b=list(b), v=x.pop("v", .5), n=x.pop("n", t), **x)
PLAT, BALOK = e("PL-S1-1", "PL-S1", "plat", 0, 0, 316, 800, 600, 328), e("B1-1", "B1", "balok", 0, 0, 280, 800, 15, 328)
K = [e("K1-%d" % i, "K1", "kolom", x, y, -5, x + 15, y + 30, 280) for i, (x, y) in enumerate([(0, 0), (785, 0), (0, 570), (785, 570)])]


class Analisis(unittest.TestCase):
    def setUp(s): s.d = tempfile.mkdtemp(); os.mkdir(os.path.join(s.d, "viewport")); s.addCleanup(shutil.rmtree, s.d)
    def isi(s, *E, **f):
        json.dump([dict(x, i=i) for i, x in enumerate(E)], open(os.path.join(s.d, "viewport/elemen.json"), "w"))
        for n, o in f.items(): json.dump(o, open(os.path.join(s.d, n + ".json"), "w"))
        return s
    def id(s, a): return [r["benda"] for r in A.PILIH[a](A.Data(s.d))]
    def pas(s, a, salah, benar, *lain):
        """a harus menagih yang salah dan diam di yang benar"""
        s.isi(*lain, *salah); s.assertTrue(s.id(a), a + " tidak menagih"); s.isi(*lain, *benar); s.assertEqual(s.id(a), [], a + " menagih yang wajar")
    def j(s, *a):
        r = subprocess.run([sys.executable, SK, s.d, *a], capture_output=True, text=True); return r.returncode, r.stdout + r.stderr

    # --- memilih benda
    def test_bukaan_tanpa_penahan(s): s.pas("A1", [e("J4-1", "J4", "kusen", 100, 0, 90, 400, 12, 220)], [e("J4-1", "J4", "kusen", 100, 0, 90, 400, 12, 278)], BALOK)
    def test_level_lantai_dari_plat(s):
        """grup lantai jadi yang kotaknya lebih tinggi dari platnya tidak menggeser level, tapi tetap dipakai kalau platnya tidak ada"""
        F = e("F-1", "F-DL", "lantai", 0, 0, 328, 800, 700, 403); s.isi(PLAT, F, e("F-2", "F-LL", "lantai", 0, 0, -20, 800, 700, -5)); s.assertEqual(A.Data(s.d).Z, [-5, 328]); s.isi(F); s.assertEqual(A.Data(s.d).Z, [403])
    def test_bukaan_sempit_tidak_ditagih(s): s.isi(BALOK, e("J1-1", "J1", "kusen", 100, 0, 90, 170, 12, 220)); s.assertEqual(s.id("A1"), [])
    def test_boven_dihitung_dari_atasnya(s):
        s.isi(BALOK, e("J4-1", "J4", "kusen", 100, 0, 90, 400, 12, 200), e("J4-1b", "J4", "kusen", 100, 0, 202, 300, 12, 250), e("J4-1c", "J4", "kusen", 302, 0, 202, 400, 12, 250)); r = list(A.c_a1(A.Data(s.d))); s.assertEqual([x["benda"] for x in r], ["J4-1"]); s.assertIn("30 cm di atas boven-nya", r[0]["tanya"])
    def test_ujung_menggantung(s): s.pas("A3", [dict(PLAT, b=[0, 0, 316, 1000, 600, 328])], [PLAT], *K, BALOK, e("B1-2", "B1", "balok", 0, 585, 280, 800, 600, 328))
    def test_atap_menjorok_tanpa_tumpuan(s):
        """bidang atap 7 derajat: tepi depannya 160 cm di depan dinding ditagih, yang nempel dinding tidak"""
        def M(y0):
            z = lambda y: 300 + (y - 160) * .12; t = [[0, y0, z(y0)], [400, y0, z(y0)], [400, 600, z(600)], [0, 600, z(600)]]; w = [[0, 160, 0], [400, 160, 0], [400, 160, 300], [0, 160, 300]]; b = [[0, 600, 0], [400, 600, 0], [400, 600, z(600)], [0, 600, z(600)]]
            s.isi(e("R-AT-1", "R-AT", "atap", 0, y0, z(y0), 400, 600, z(600)), e("W-1", "W-DL", "dinding", 0, 160, 0, 400, 162, 300), e("W-2", "W-DL", "dinding", 0, 598, 0, 400, 600, z(600)))
            D = A.Data(s.d); D._uji = {0: t, 1: w, 2: b}; asli = A.segitiga; A.segitiga = lambda D_, k: [[q[0], q[1], q[2]] for q in ([D._uji[k["i"]]] if 0 else [[D._uji[k["i"]][a] for a in f] for f in ((0, 1, 2), (0, 2, 3))])]
            try: return [r["tanya"] for r in A.c_a3(D)]
            finally: A.segitiga = asli
        s.assertIn("1,60 m", " ".join(M(0))); s.assertEqual(M(150), [])
    def test_jendela_rendah(s):
        """sisi bawah 50 cm dari lantai atas ditagih, 90 cm tidak. Pintu geser bukan jendela"""
        s.pas("A5", [e("J4-1", "J4", "kusen", 100, 0, 378, 440, 12, 508)], [e("J4-1", "J4", "kusen", 100, 0, 418, 440, 12, 548), e("JP3-1", "JP3", "kusen", 100, 200, 328, 500, 210, 598)], PLAT); s.isi(PLAT, e("J4-1", "J4", "kusen", 100, 0, 378, 440, 12, 508)); s.assertIn("sekitar 50 cm", list(A.c_a5(A.Data(s.d)))[0]["tanya"])
    def test_bahan_di_model_harus_punya_kode(s):
        """lapisan kayu 50 cm di kaki dinding ditagih terpisah dari catnya, cat di muka atas dinding tidak dihitung, bahan di bawah 1 m2 dilewati"""
        import array, base64
        def kotak(*F):   # F: (nomor elemen, nomor bahan, empat titik)
            p, x, ch = array.array("h"), array.array("H"), []
            for i, mt, T in F: p.extend(v for q in T for v in q); x.extend((0, 1, 2, 0, 2, 3)); ch.append([i, mt, 4, 6])
            json.dump(dict(b=base64.b64encode(p.tobytes() + x.tobytes()).decode(), np=len(p) * 2, o=[0, 0, 0], u=1, ch=ch, mats=[dict(n="cat"), dict(n="kayu"), dict(n="lis")]), open(os.path.join(s.d, "viewport/model.json"), "w"))
        tegak = lambda z0, z1, x1=400: [[0, 0, z0], [x1, 0, z0], [x1, 0, z1], [0, 0, z1]]
        s.isi(PLAT, e("W-1", "W-DL", "dinding", 0, 0, 328, 400, 15, 600), e("PB-1", "MD", "perabot", 0, 20, 328, 400, 60, 400)); kotak((1, 1, tegak(328, 378)), (1, 0, tegak(378, 600)), (1, 0, [[0, 0, 600], [400, 0, 600], [400, 15, 600], [0, 15, 600]]), (1, 2, tegak(328, 332)), (2, 1, tegak(328, 400)))
        r = {q["benda"]: q for q in A.PILIH["A7"](A.Data(s.d))}; s.assertEqual(sorted(r), ["dinding: cat", "dinding: kayu"]); s.assertIn("2,00 m2, 0 sampai 50 cm", r["dinding: kayu"]["letak"]); s.assertIn("8,88 m2", r["dinding: cat"]["letak"])
    def test_tandon_di_atap_ditagih_bebannya(s): s.isi(PLAT, e("PB-TO-1", "PB-TO", "plumbing", 100, 100, 330, 200, 200, 470, v=1.04)); r = list(A.c_s1(A.Data(s.d))); s.assertIn("1040 kg", r[0]["tanya"])
    def test_rangka_toren_dihitung_baja(s):
        D = lambda n, v: s.isi(PLAT, dict(e("PB-X-1", "PB-X", "plumbing", 100, 100, 330, 200, 200, 470, v=v), n=n)); r = lambda n, v: (D(n, v), list(A.c_s1(A.Data(s.d))))[1]
        s.assertIn("bajanya kira-kira 282 kg", r("Menara toren", .03594)[0]["tanya"]); s.assertIn("betonnya kira-kira 28 kg", r("Umpak kaki menara toren", .01197)[0]["tanya"]); s.assertEqual(r("Kasa ujung peluap toren", 6e-5), [])
    def test_kolom_di_atas_balok(s): s.pas("S1", [e("K2-9", "K2", "kolom", 400, 0, 328, 415, 15, 600)], [e("K2-9", "K2", "kolom", 0, 0, 328, 15, 30, 600)], *K, BALOK)
    def test_hitungan_tangan_selalu_ada(s): s.isi(PLAT, BALOK, *K); s.assertEqual([x.split()[0] for x in s.id("S2")], ["balok", "kolom"]); s.isi(); s.assertEqual(s.id("S2"), ["belum ada rangka"])
    def test_bentang_dari_kolom_ke_kolom(s):
        s.isi(PLAT, *K, e("B9-1", "B9", "balok", 0, 900, 280, 1200, 915, 328), *[e("K9-%d" % i, "K9", "kolom", x, 900, 0, x + 15, 915, 280) for i, x in enumerate((0, 500, 1185))]); r = list(A.c_s2(A.Data(s.d)))[0]; s.assertIn("6,70 m bersih", r["tanya"]); s.assertIn("12,00 m", r["tanya"])
        L = [PLAT, *K, e("B9-1", "B9", "balok", 0, 900, 280, 1200, 915, 328), *[e("B8-%d" % x, "B8", "balok", x, 500, z, x + 15, 1000, 328) for x, z in ((0, 280), (400, 300), (800, 270), (1185, 280))]]; s.isi(*L); s.assertEqual(A.bentang(A.Data(s.d), next(q for q in A.Data(s.d).E if q["k"] == "B9-1")), 785)   # yang di 400 lebih dangkal, jadi bukan tumpuan
    def test_beton_lama(s):
        L = (e("SL-1", "SL-TB1", "sloof", 0, 0, -35, 800, 15, -5), *K); s.isi(*L, tahapan=dict(punya=["skp"])); s.assertEqual(s.id("S3"), [])
        s.isi(*L, tahapan=dict(punya=["bangun"])); s.assertEqual(s.id("S3")[0], "tandai yang sudah jadi"); s.assertIn("kolom 150 x 200 sampai 400", s.id("S3"))
        s.isi(*L, model_elements=dict(elements=[dict(kode="SL-1", fase="eksisting")])); s.assertEqual(s.id("S3"), ["kolom 150 x 200 sampai 400"])
    def test_dua_balok_kerapetan(s): b = lambda y: e("B2-%d" % y, "B2", "balok", 0, y, 280, 400, y + 15, 328); s.isi(PLAT, b(100), b(130)); s.assertIn("B2-100 dan B2-130", s.id("S4")); s.isi(PLAT, b(100), b(200)); s.assertNotIn("B2-100 dan B2-200", s.id("S4"))
    def test_tangki_tanam(s): s.pas("M3", [e("PB-GWT-1", "PB-GWT", "plumbing", 100, 100, -250, 200, 200, -50, v=1.8)], [e("PB-GWT-1", "PB-GWT", "plumbing", 100, 100, 330, 200, 200, 470, v=1.8)], PLAT)
    def test_daun_besar_ditagih_jalan_bebannya(s):
        """pintu lipat 5 m ditagih jalan bebannya, pintu ayun 98 cm tidak"""
        s.pas("A6", [e("JP1-1", "JP1", "kusen", 100, 0, 0, 600, 15, 245)], [e("P1-1", "P1", "kusen", 100, 0, 0, 198, 15, 285)], PLAT); s.isi(PLAT, e("JP1-1", "JP1", "kusen", 100, 0, 0, 600, 15, 245)); s.assertIn("5000 mm", list(A.c_a6(A.Data(s.d)))[0]["tanya"])
    def test_kusen_di_kolom_ditagih_letak_sekrupnya(s):
        """kusen nempel kolom ditagih letak sekrupnya, yang 50 cm dari kolom tidak"""
        k = e("K25-1", "K25", "kolom", 85, 0, 0, 100, 25, 280); s.pas("B7", [e("J4-1", "J4", "kusen", 100, 5, 90, 300, 20, 220)], [e("J4-1", "J4", "kusen", 150, 5, 90, 350, 20, 220)], k); s.isi(k, e("J4-1", "J4", "kusen", 100, 5, 90, 300, 20, 220)); s.assertIn("K25 150 x 250", list(A.c_b7(A.Data(s.d)))[0]["tanya"])
    def test_tangki_diisi_sendiri(s):
        """tangki yang diisi ditagih cara berhentinya, septic tank tidak"""
        s.isi(PLAT, e("PB-TK-1", "PB-TK", "plumbing", 100, 100, 330, 160, 160, 415, n="Tangki campuran", v=.2), e("PB-PMP-1", "PB-PMP", "plumbing", 300, 100, 330, 330, 120, 360, n="Pompa", v=.01)); r = list(A.c_m6(A.Data(s.d))); s.assertEqual([x["benda"] for x in r], ["PB-TK-1"]); s.assertIn("PB-PMP-1", r[0]["tanya"])
        s.isi(PLAT, e("PB-BIO-1", "PB-BIO", "plumbing", 100, 100, -170, 300, 200, -60, n="Septic tank", v=2)); s.assertEqual(s.id("M6"), [])
    def test_pipa_kena_tebal_dinding_bak(s):
        """bak 50 x 50, dinding 75: pipa di tengah wajar, pipa 5 cm dari tepi masuk tebal dindingnya"""
        bak = e("PB-BK-1", "PB-BK", "plumbing", 100, 100, -90, 150, 150, -15, sys="air-bekas", n="Bak kontrol", v=.1); p = lambda y: e("PB-ABK3-1", "PB-ABK3", "plumbing", 0, y, -60, 105, y + 9, -51, sys="air-bekas", n="Pipa air bekas")
        s.pas("M7", [bak, p(105)], [bak, p(120)], PLAT); s.isi(PLAT, bak, p(105)); s.assertIn("masuk tebal dinding 25 mm", list(A.c_m7(A.Data(s.d)))[0]["tanya"]); s.isi(PLAT, bak); s.assertIn("tidak dilewati pipa", list(A.c_m7(A.Data(s.d)))[0]["tanya"])
    def test_ujung_vent_dekat_lantai_atap(s):
        """ujung vent 1 m di atas lantai atap: 2 m dari tepinya ditagih, 4 m tidak. Yang sudah 2,2 m di atas lantai juga tidak"""
        atap = e("PL-AT-1", "PL-AT", "plat", 0, 0, 650, 400, 600, 662, n="Plat atap"); v = lambda x, z: e("PB-VT-1", "PB-VT", "plumbing", x, 100, 600, x + 6, 106, z, sys="vent", n="Pipa vent")
        s.pas("M8", [v(600, 762)], [v(800, 762)], atap); s.isi(atap, v(600, 890)); s.assertEqual(s.id("M8"), [])
    def test_pipa_di_kolom_dan_balok(s):
        p = lambda *b: e("PB-AH3-1", "PB-AH3", "plumbing", *b, sys="air-hujan"); s.isi(*K, p(3, 5, 0, 11, 13, 250)); s.assertIn("di dalam kolom", list(A.c_b2(A.Data(s.d)))[0]["tanya"])
        s.isi(BALOK, p(400, -50, 283, 409, 60, 292)); s.assertIn("sepertiga tengah", list(A.c_b2(A.Data(s.d)))[0]["tanya"]); s.isi(BALOK, p(400, -50, 300, 409, 60, 309)); s.assertEqual(s.id("B2"), ["tembusan yang letaknya wajar"])
    def test_kode_kembar(s): P = e("P1-1", "P1", "kusen", 0, 0, 0, 98, 12, 285); s.isi(P, e("PD-P1-1", "PD-P1", "pondasi", 0, 0, -100, 80, 80, -50)); s.assertIn("P1", s.id("B4")); s.isi(P, e("PD-PC1-1", "PD-PC1", "pondasi", 0, 0, -100, 80, 80, -50)); s.assertNotIn("P1", s.id("B4"))

    # --- memeriksa jawaban
    def test_hitungan_dihitung_ulang(s):
        for t in ("3,2 x 2,8 x 165 = 1478", "1,038 x 1000 = 1038 kg; 1038 x 9,81 / 1000 = 10,2 kN", "12 kN/m2 x 4,2 m2 = 50,4", "(0,15 x 0,3^3) / 12 = 0,0003375"): s.assertIsNone(A.cek_hitung(t), t)
        for t, k in (("3,2 x 2,8 x 165 = 1278", "salah"), ("", "belum ada"), ("1478 = 1478", "menyalin"), ("kira-kira x = 12", "menyalin"), ("__import__('os') * 2 = 3", "tidak kebaca")): s.assertIn(k, A.cek_hitung(t) or "", t)
    def test_jawaban_ngasal_ditolak(s):
        s.isi(BALOK, e("J4-1", "J4", "kusen", 100, 0, 90, 400, 12, 220)); s.j("--tahap", "1"); r = "A1 J4-1"; ok = dict(jawab="Janggutan beton 80 x 600 mm digantung ke B1-1, besi D10-150, dicor bareng baloknya.", hitung="0,1 x 0,6 x 600 = 36", bukti="B1-1")
        def coba(oleh="AI", **x): json.dump({r: {**ok, **x}}, open(os.path.join(s.d, "q.json"), "w")); return s.j("--tahap", "1", "--isi", os.path.join(s.d, "q.json"), "--oleh", oleh)
        s.assertEqual(coba()[0], 0, coba()[1])
        for x, k in ((dict(jawab="aman"), "kependekan"), (dict(jawab="Dindingnya ditahan sama balok yang ada di atasnya jadi kuat"), "tidak menyebut satu angka"), (dict(hitung="0,1 x 0,6 x 600 = 50"), "salah"), (dict(bukti="pasti"), "buktinya belum jelas"), (dict(temuan="belum ada penahannya"), "belum dibereskan")): c, o = coba(**x); s.assertEqual(c, 1); s.assertIn(k, o)
        s.assertIn("siapa yang menjawab", s.j("--isi", os.path.join(s.d, "q.json"))[1])
    def test_rencana_bukan_beres(s):
        """model lain di effort medium menulis "BELUM DIKERJAKAN" di tindak dan barisnya kehitung beres (31 Des 2026)"""
        s.isi(PLAT, BALOK, e("J4-1", "J4", "kusen", 100, 0, 90, 400, 12, 220)); D = A.Data(s.d); r = next(A.PILIH["A1"](D)); j = dict(jawab="Dinding 60 cm di atas J4 tidak ada yang menahan, janggutan beton 80 x 600 mm.", hitung="0,1 x 0,6 x 600 = 36", bukti="B1-1", temuan="dinding 60 cm tanpa penahan", tindak="BELUM DIKERJAKAN: usul janggutan beton 80 x 600 mm")
        for x in ({}, dict(selesai="usul janggutan 80 x 600 mm"), dict(selesai="belum dimodel, menunggu 2 hari"), dict(selesai="kata Claude 31 Des dibiarkan saja")): s.assertIn("baru rencana", " ".join(A.cek(D, r, {**j, **x}, [j])))
        for x in ("janggutan 80 x 600 mm sudah di model, digantung ke B1-1", "kata Rani 31 Des: dibiarkan, dindingnya diganti kaca"): s.assertEqual(A.cek(D, r, dict(j, selesai=x), [j]), [])
    def test_potongan_ruang_basah_kena_klosetnya(s):
        s.isi(PLAT, BALOK, *K, e("K8-1", "K8", "kolom", 108, 90, 0, 128, 110, 300), e("SN-KD-1", "SN-KD", "sanitair", 100, 100, 0, 140, 170, 80)); v = [q[2] for q in A.titik(A.Data(s.d), 1) if q[0].startswith("ruang basah")]; s.assertTrue(v and 100 < v[0] < 140, v)
    def test_benda_berubah_kebuka_lagi(s):
        s.test_jawaban_ngasal_ditolak(); J = json.load(open(os.path.join(s.d, "analisis.json")))["jawab"]["A1 J4-1"]; s.isi(BALOK, e("J4-1", "J4", "kusen", 100, 0, 90, 460, 12, 220)); r = next(A.PILIH["A1"](A.Data(s.d))); s.assertIn("berubah sejak dijawab", A.cek(A.Data(s.d), r, J, [J])[0])
    def test_pembaca_kedua_orang_lain(s):
        s.isi(PLAT, BALOK, *K); D = A.Data(s.d); r = next(A.PILIH["S2"](D)); j = dict(jawab="Momen balok 12,4 kNm menurut hitungan tangan, mesin 11,9 kNm, beda 4 persen.", hitung="7,7 x 3,6^2 / 8 = 12,47", bukti="B1-1", oleh="sesi A", sidik=r["sidik"]); s.assertIn("kedua", A.cek(D, r, j, [j])[0])
        s.assertIn("orang yang sama", A.cek(D, r, dict(j, dibaca=dict(oleh="sesi A", hasil="dihitung ulang, sama hasilnya")), [j])[0]); s.assertEqual(A.cek(D, r, dict(j, dibaca=dict(oleh="sesi B", hasil="dihitung ulang, sama hasilnya")), [j]), [])
    def test_kabar_menagih_tiap_disiplin(s):
        s.isi(PLAT, BALOK, *K); s.j("--kabar", "kolom K1-0 sudah dicor", "--oleh", "Rani")
        for n in (1, 2, 3, 4): s.assertIn("KB 1.%d" % n, [r["id"] for r in A.susun(s.d, n)[2]])
    def test_belum_disusun_bukan_lulus(s): s.isi(PLAT, BALOK, *K); s.assertIsNone(A.nilai(s.d, 2)[0]); s.j("--tahap", "2"); s.assertIs(A.nilai(s.d, 2)[0], False)
    def test_keliling_selalu_ada(s): s.isi(PLAT, BALOK, *K, e("SN-KD-1", "SN-KD", "sanitair", 100, 100, 0, 140, 170, 80)); s.assertTrue(all(s.id("K%d" % n) for n in (1, 2, 3, 4)))
    def test_dokumen_sesuai_skrip(s): s.assertEqual(open(os.path.join(OS_, "references", "analisis-wajib.md"), encoding="utf-8").read(), A.dokumen(), "cetak ulang: analisis.py --dokumen > references/analisis-wajib.md")


if __name__ == "__main__": unittest.main()
