"""jalan.py: gambar lembar satu proyek dan cek gerbangnya. Dipakai semua jalur, semua proyek.

Dijalankan dari folder gambar proyeknya, atau pakai --di <folder> paling depan. Isi folder: daftar.json (semua lembar), a_<jalur>.py, dan modul data proyek.

  python jalan.py AR-0201 AR-0202          gambar lembar itu
  python jalan.py a_denah                  semua lembar satu modul
  python jalan.py --daftar                 lembar yang udah ada penggambarnya
  python jalan.py --set                    semua lembar sekaligus: aturan antar lembar, nilai, dan centang. Tambah "lengkap" buat set yang mau dikirim. kusen.json {"P3": 3} = jumlah tiap kode pintu dan jendela
  python jalan.py --semua                  semua lembar dikeluarin ulang barengan, terus disebut mana yang berubah. Buat habis ganti data bersama atau model. --set cuma meriksa, gambarnya nggak ditulis ulang
  python jalan.py --kabar mep "kalimat"    kabar jalur di halaman progres, nama jalurnya sama dengan di daftar.json

catatan_kop.json {"PL-0402": [{"judul": "DITUNDA, JANGAN DIPASANG DULU", "isi": ["..."]}]} = catatan di kotak CATATAN di kop. Satu berkas buat semua lembar, jadi barang yang ditunda ditandai serempak tanpa buka modulnya. Aturan biasa ditambah "warna": "#111111".
Modul jalur: a_<jalur>.py, isinya LEMBAR = {"AR-0201": fungsi} dan fungsi() ngembaliin Lembar.
Keluar: keluar/<NO>.png, keluar/<NO>.svg, dan keluar/<NO>.json (status Preview, daftar salah dari gerbang). Nilai dan "Lolos cek" cuma ditulis penilai, bukan penggambar.
"""
import glob, importlib, json, os, re, sys, time, traceback
from collections import Counter
if sys.argv[1:2] == ["--di"]: SINI = os.path.abspath(sys.argv[2]); del sys.argv[1:3]
else: SINI = os.getcwd()
sys.path[:0] = [SINI, os.path.dirname(os.path.abspath(__file__))]
import periksa as Q
sys.modules.setdefault("jalan", sys.modules[__name__])      # modul jalur yang "import jalan" dapat yang lagi jalan ini, bukan salinan lain di sys.path
KELUAR = os.path.join(SINI, "keluar"); os.makedirs(KELUAR, exist_ok=True)
SEMUA = [d["no"] for d in json.load(open(os.path.join(SINI, "daftar.json"), encoding="utf-8"))]
KUSEN = json.load(open(os.path.join(SINI, "kusen.json"), encoding="utf-8")) if os.path.exists(os.path.join(SINI, "kusen.json")) else None


def catatan_kop():
    """isi catatan_kop.json. Dibaca tiap dipanggil, jadi ganti isinya langsung kepakai"""
    f = os.path.join(SINI, "catatan_kop.json"); return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}


def berkop(no, f):
    """fungsi lembar yang catatan kopnya ikut ditulis"""
    def g():
        L = f(); q = catatan_kop().get(no, [])
        for b in (q if isinstance(q, list) else [q]): L.catatan_kop(**b)
        return L
    return g


def modul(): return sorted(os.path.basename(f)[:-3] for f in glob.glob(os.path.join(SINI, "a_*.py")))


def lembar(nama=None):
    """{no: (modul, fungsi)}. Modul yang masih rusak dilewat, jalur lain tetap jalan"""
    o = {}
    for m in ([nama] if nama else modul()):
        try: o.update({no: (m, berkop(no, f)) for no, f in getattr(importlib.import_module(m), "LEMBAR", {}).items()})
        except Exception as e:
            if nama: raise
            print("! %s belum bisa dibuka: %s" % (m, e), file=sys.stderr)
    return o


def bangun(f):
    """jalanin penggambarnya sambil nangkep yang dia cetak. Baris yang isinya protes ("! ...", "belum dapat tempat: ...", "nggak muat: [...]", "gagal: [...]") dicatat ke lembarnya, jadi ikut digerbang aturan peringatan"""
    import contextlib, io
    b = io.StringIO()
    try:
        with contextlib.redirect_stdout(b): L = f()
    finally: T = [q for q in b.getvalue().splitlines() if q.strip()]; [print(q) for q in T]
    for q in T:
        if re.match(r"\s*!", q) or re.search(r"belum dapat tempat|tidak ada tempat", q) and not re.search(r":\s*(\[\]|0)?\s*$", q) or re.search(r"(gagal|n?gg?ak muat|tidak muat):?\s*\[[^\]]", q): L.catat("peringatan", nama=q.strip(" !"))
    return L


def gambar(no, f, px=4200):
    t = time.time(); L = bangun(f); L.simpan(os.path.join(KELUAR, no), px=px); R = Q.periksa([L], ada=SEMUA); s = ["%s: %s" % (b, c) for a, b, c in R]
    json.dump({"status": "Preview", "salah": s}, open(os.path.join(KELUAR, no + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%s  %.1f dtk, %d salah" % (no, time.time() - t, len(s))); [print("    ", q) for q in s[:40]]; return L, s


def kabar(jalur, teks):
    """kalimat pendek per jalur di halaman progres. Dikunci, soalnya jalur lain nulis ke file yang sama"""
    import fcntl
    with open(os.path.join(KELUAR, ".kunci"), "w") as k:
        fcntl.flock(k, fcntl.LOCK_EX); f = os.path.join(KELUAR, "jalur.json"); d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
        d[jalur] = teks; json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def gabung_centang():
    """centang_<jalur>.json semua jalur jadi satu centang.json. Butir yang dijawab dua jalur: "ya" digabung lembarnya, "nanti" kalah sama "ya", dan "tidak ada" lawan "ya" dilaporin"""
    C = {}; B = {}; R = []; nomor = lambda s: re.findall(r"[A-Z]{2}-\d{3,4}[A-Z]?", s)
    for f in sorted(glob.glob(os.path.join(KELUAR, "centang_*.json"))):
        for k, v in json.load(open(f, encoding="utf-8")).items():
            if k == "beda": B.update(v); continue
            v = str(v).strip(); l = C.get(k, "")
            if not v or v == l: continue
            if not l or l.startswith("nanti") and not v.startswith("nanti"): C[k] = v
            elif v.startswith("nanti"): pass
            elif l.startswith("ya") and v.startswith("ya"): b = [n for n in nomor(v) if n not in nomor(l)]; C[k] = l if "semua lembar" in l or not b else v if "semua lembar" in v else l + ". Juga " + ", ".join(b)
            else: R.append("%s dijawab beda: \"%s\" lawan \"%s\" (%s)" % (k, l[:70], v[:70], os.path.basename(f))); C[k] = l if l.startswith("ya") else v
    if B: C["beda"] = B
    with open(os.path.join(KELUAR, "centang.json"), "w", encoding="utf-8") as h: json.dump(C, h, ensure_ascii=False, indent=1)
    return C, R


def satu_set(lengkap=False, kusen=None, simpan=False):
    """semua lembar yang ada diperiksa sekaligus: aturan antar lembar, nilai, dan centang. Rinciannya ke keluar/set.txt. Kembali (daftar lembar, daftar salah)"""
    L = lembar(); LL = []; mati = []
    for no in SEMUA:
        if no not in L: continue
        try: LL.append(bangun(L[no][1]))
        except Exception as e: mati.append((no, "gagal", "%s: %s" % (type(e).__name__, e)))
    C, beda = gabung_centang(); R = mati + [("semua", "centang", b) for b in beda] + Q.periksa(LL, SEMUA, kusen, lengkap, C.get("beda")) + Q.cek_nilai(LL, KELUAR, lengkap) + Q.cek_centang(LL, KELUAR, lengkap, SEMUA)
    with open(os.path.join(KELUAR, "set.txt"), "w", encoding="utf-8") as h: h.write("\n".join("%-9s %-15s %s" % r for r in R))
    n = Counter(r[1] for r in R); print("%d dari %d lembar diperiksa, %d hal. Rinciannya di keluar/set.txt" % (len(LL), len(SEMUA), len(R))); print("  " + ", ".join("%s %d" % q for q in n.most_common())); return LL, R


def isi_svg(no):
    f = os.path.join(KELUAR, no + ".svg"); s = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
    return Counter(re.findall(r"<text\b.*?</text>|<(?:path|rect|circle|image)\b[^>]*/>", s))


def semua(n=6, nomor=None):
    """semua lembar dikeluarin ulang, dibagi ke n proses. Kembali ({no: garis dan tulisan yang beda dari sebelumnya}, [no yang gagal]). Sekali jalan buat 138 lembar sekitar 1,5 menit"""
    import subprocess
    L = lembar(); P = [no for no in (nomor or SEMUA) if no in L]; lama = {no: isi_svg(no) for no in P}; n = max(1, min(n, len(P)))
    J = [subprocess.Popen([sys.executable, "-W", "ignore", os.path.abspath(__file__), "--di", SINI] + P[i::n], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(n)]
    teks = "\n".join(j.communicate()[0] for j in J); gagal = re.findall(r"^! (\S+) gagal", teks, re.M); jadi = dict(re.findall(r"^(\S+)  [\d.]+ dtk, (\d+) salah", teks, re.M))
    gagal += [no for no in P if no not in jadi and no not in gagal]; baru = {no: isi_svg(no) for no in jadi}
    beda = {no: sum(((baru[no] - lama[no]) + (lama[no] - baru[no])).values()) for no in jadi}; beda = {no: q for no, q in sorted(beda.items(), key=lambda q: -q[1]) if q}
    print("%d lembar keluar, %d gagal, %d berubah" % (len(jadi), len(gagal), len(beda)))
    for j, q in (("gagal", gagal), ("masih ada salah", ["%s (%s)" % q for q in jadi.items() if q[1] != "0"]), ("berubah, yang paling banyak duluan", ["%s (%d)" % q for q in beda.items()])):
        if q: print("  %s: %s" % (j, ", ".join(q)))
    if gagal: print(teks[-3000:])
    return beda, gagal


if __name__ == "__main__":
    A = sys.argv[1:]
    if A and A[0] == "--kabar": kabar(A[1], " ".join(A[2:])); print("tercatat"); sys.exit()
    if A and A[0] == "--set": satu_set("lengkap" in A, KUSEN); sys.exit()
    if A and A[0] == "--semua": sys.exit(bool(semua(int(A[1]) if A[1:2] and A[1].isdigit() else 6)[1]))
    if not A or A == ["--daftar"]: [print(n, m) for n, (m, _) in sorted(lembar().items())]; sys.exit()
    P = {}
    for a in A: P.update(lembar(a) if a.startswith("a_") else {a: lembar()[a]})
    for no, (m, f) in P.items():
        try: gambar(no, f)
        except Exception: print("! %s gagal" % no); traceback.print_exc()
