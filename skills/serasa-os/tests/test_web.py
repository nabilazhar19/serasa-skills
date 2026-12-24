"""Uji data yang keluar ke web: hasil Env, isi halaman klien, dan catatan bertitik.
python3 skills/serasa-os/tests/test_web.py"""
import base64, http.server, importlib.util, json, os, shutil, struct, sys, tempfile, threading, unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest import mock

SINI = os.path.dirname(os.path.abspath(__file__)); AKAR = os.path.join(SINI, "..", "..", "..")
sys.path[:0] = [os.path.join(SINI, "..", "scripts"), os.path.join(AKAR, "serasa-core", "scripts")]
import catatan, env_web, terbit


class Folder(unittest.TestCase):
    def setUp(s): s.d = tempfile.mkdtemp(); s.addCleanup(shutil.rmtree, s.d); os.makedirs(os.path.join(s.d, "results"))
    def w(s, n, o): json.dump(o, open(os.path.join(s.d, n), "w"))


class Env(Folder):
    def test_tab_yang_belum_dihitung_tidak_ditulis(s):
        s.w("env_project.json", dict(lat=-6.3, lon=106.8, north=90, north_ok=False))
        s.w("results/rooms.json", dict(rooms=[dict(id="a", name="Dapur", lantai=1, ffl_m=0, luas_m2=9, pusat_mm=[1500, 2000])]))
        s.w("results/thermal.json", dict(limit_c=31, rooms=[dict(id=i, ruang=i, per_jam=[28] * 24, maks=30, jam_maks=15, jam_tidak_nyaman=[]) for i in ("a", "hilang")]))
        j, asing = env_web.susun(s.d)
        s.assertEqual((j["ruang"][0]["c"], j["batas"], asing), ([150, 200], 31, ["hilang"]))
        for k in ("target_lux", "angin", "energi", "baris"): s.assertNotIn(k, j)
        s.assertTrue(j["meta"]["sementara"])   # utara belum dikonfirmasi

    def test_tanpa_lokasi_berhenti(s):
        s.w("env_project.json", {})
        with s.assertRaises(SystemExit): env_web.susun(s.d)


class Klien(Folder):
    def test_isi_klien_tanpa_struktur_mep_spek_dan_harga(s):
        """tiga elemen, satu segitiga masing-masing; yang tersisa cuma dinding dengan geometri yang tetap miliknya"""
        kls = ("kolom", "plumbing", "dinding"); pos = b"".join(struct.pack("<9h", *[i * 100 + k for k in range(9)]) for i in range(3)); idx = struct.pack("<9H", *[0, 1, 2] * 3)
        s.w("elemen-rumah.json", [dict(i=i, c=c, k=f"KODE-{i}", t="TIPE", n="nama", b=[0] * 6, lv="L+000", vol=1, h=5000000) for i, c in enumerate(kls)])
        s.w("model-rumah.json", dict(np=len(pos), ch=[[i, 0, 3, 3] for i in range(3)], b=base64.b64encode(pos + idx).decode()))
        s.w("env.json", dict(ruang=[])); k = os.path.join(s.d, "klien")
        s.assertEqual(terbit.susun_klien(s.d, k, "rumah"), ["elemen-rumah.json", "env.json", "model-rumah.json"])
        E = json.load(open(k + "/elemen-rumah.json")); m = json.load(open(k + "/model-rumah.json"))
        s.assertEqual([e["c"] for e in E], ["dinding"]); s.assertFalse({"k", "vol", "h"} & set(E[0]))
        s.assertEqual((m["ch"], base64.b64decode(m["b"])), ([[0, 0, 3, 3]], pos[36:] + idx[12:]))

    def test_tanpa_hasil_env_tidak_ada_yang_dikirim(s): s.assertEqual(terbit.susun_klien(s.d, os.path.join(s.d, "klien"), "rumah"), [])


class Catatan(unittest.TestCase):
    def setUp(s):
        s.kirim = kirim = []
        c = lambda i, st: dict(id=i, status=st, jenis="revisi", penulis="Rani", dibuat="2026-12-23 08:00", isi=f"isi {i}", elemen="W-1", titik=[1, 2, 3], gedung="rumah", foto=None, hasil=None)
        data = dict(catatan=[c(3, "masuk"), c(2, "baru"), c(1, "ai")], perubahan=[])

        class H(http.server.BaseHTTPRequestHandler):
            def balas(q, o): b = json.dumps(o).encode(); q.send_response(200); q.send_header("content-length", str(len(b))); q.end_headers(); q.wfile.write(b)
            def do_GET(q): q.balas(data)
            def do_POST(q): kirim.append((q.path, json.loads(q.rfile.read(int(q.headers["content-length"]))))); q.balas({})
            def log_message(q, *a): pass
        sv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=sv.serve_forever, daemon=True).start(); s.addCleanup(sv.server_close); s.addCleanup(sv.shutdown)
        p = mock.patch.object(catatan, "alamat", lambda: (f"http://127.0.0.1:{sv.server_port}/_kerja", "x")); p.start(); s.addCleanup(p.stop)

    def j(s, *a):
        o = StringIO()
        with mock.patch.object(sys, "argv", ["catatan.py", *a]), redirect_stdout(o): catatan.main()
        return o.getvalue()

    def test_catatan_lapangan_tidak_ikut_sebelum_diteruskan(s):
        t = s.j("rumah"); s.assertIn("isi 2", t); s.assertNotIn("isi 3", t); s.assertNotIn("isi 1", t); s.assertIn("1 catatan lapangan nunggu diteruskan PA", t)

    def test_beres_butuh_hasil_dan_tidak_pernah_menutup(s):
        with s.assertRaises(SystemExit): s.j("rumah", "--beres", "2")
        s.j("rumah", "--beres", "2", "--hasil", "Digeser 20 cm"); s.assertEqual(s.kirim, [("/_kerja/rumah/catatan/2", {"status": "ai", "hasil": "Digeser 20 cm"})])


if __name__ == "__main__": unittest.main()
