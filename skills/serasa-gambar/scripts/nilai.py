#!/usr/bin/env python3
"""nilai.py: pintu 2, nilai dari orang atau sesi yang TIDAK ikut menggambar lembarnya. Dijalankan dari folder gambar proyek, atau pakai --di <folder> paling depan.

  python3 nilai.py sidik AR-0201 AR-0202        sidik gambarnya sekarang, buat disalin ke berkas nilai
  python3 nilai.py catat keluar/nilai_denah.json  (boleh beberapa berkas) periksa berkasnya, gabung ke keluar/nilai.json, dan perbarui status di halaman progres
  python3 nilai.py rekap                        yang belum dinilai, yang gambarnya berubah sesudah dinilai, dan yang belum lolos. Status di halaman progres ikut disamakan
  python3 nilai.py beda AR-0201                 yang berubah sejak dinilai: tulisan yang hilang dan baru, dan keluar/beda/AR-0201.png (merah hilang, biru baru)
  python3 nilai.py kop                          yang berubah cuma isi kop (tanggal, revisi, ganti baris judul): nilainya tetap berlaku. Ada yang lain berubah, ditolak

Berkas nilai: {"AR-0201": {"sidik": "...", "oleh": "penilai denah", "paham": [2,2,1,2,2], "teknis": [2,2,2,2,1], "alasan": "...",
  "salah": [{"di": "kanan atas, dekat J10", "apa": "level lantai beda sama AR-0601", "harus": "samain ke -0.050", "wajib": true}]}}
Pertanyaannya: periksa.py pertanyaan. Tiap angka di bawah 2 harus punya sebabnya di "salah". Yang wajib = tukang bakal salah pasang atau harus nanya. Selama ada
yang wajib, lembarnya tidak lolos walau nilainya cukup. Lembar yang digambar ulang nilainya gugur sendiri karena sidiknya beda.
"""
import hashlib, html, json, os, re, shutil, sys
from collections import Counter
from kertas import ke_png
from periksa import TANYA
from lembar import BINGKAI, CATATAN_KOP, KX
if sys.argv[1:2] == ["--di"]: SINI = os.path.abspath(sys.argv[2]); del sys.argv[1:3]
else: SINI = os.getcwd()
KELUAR = os.path.join(SINI, "keluar"); j = lambda n: os.path.join(KELUAR, n)


def baca(f, bawaan=None):
    try: return json.load(open(f, encoding="utf-8"))
    except FileNotFoundError: return bawaan


def tulis(f, isi):
    with open(f + ".tmp", "w", encoding="utf-8") as h: json.dump(isi, h, ensure_ascii=False, indent=1)
    os.replace(f + ".tmp", f)


def sidik(no):
    """sama dengan sidik di periksa.py: SVG lembarnya"""
    try: return hashlib.sha1(open(j(no + ".svg"), "rb").read()).hexdigest()[:12]
    except FileNotFoundError: return None


def salah_isi(no, n):
    """yang bikin satu nilai tidak bisa dicatat"""
    R = []; s = sidik(no)
    if not s: return ["lembarnya belum ada"]
    if n.get("sidik") != s: R.append("sidiknya bukan gambar yang sekarang (%s)" % s)
    if not n.get("oleh") or "penggambar" in n["oleh"].lower(): R.append("\"oleh\" harus yang tidak ikut menggambar")
    for k in TANYA:
        if len(n.get(k) or []) != 5 or any(q not in (0, 1, 2) for q in n[k]): R.append("%s harus lima angka 0, 1, atau 2" % k)
    if len(n.get("alasan") or "") < 30: R.append("alasannya belum ditulis")
    if any(not q.get("di") or not q.get("apa") or not q.get("harus") for q in n.get("salah") or []): R.append("tiap salah butuh di, apa, dan harus")
    if not R and any(q < 2 for k in TANYA for q in n[k]) and not n.get("salah"): R.append("ada nilai di bawah 2 tapi sebabnya tidak ditulis di \"salah\"")
    return R


def lolos(n): return all(sum(n[k]) >= 8 and 0 not in n[k] for k in TANYA) and not any(q.get("wajib") for q in n.get("salah") or [])


def _status(no, n):
    """status lembar di halaman progres, dari nilainya. Render ulang menghapusnya, jadi ditulis lagi tiap nilainya dicatat atau direkap. True kalau ada yang berubah"""
    f = j(no + ".json"); s = baca(f, {}); s = s if isinstance(s, dict) else {}; mesin = [q for q in s.get("salah") or [] if not q.startswith("penilai: ")]
    wajib = ["penilai: %s, %s" % (q["di"], q["apa"]) for q in n.get("salah") or [] if q.get("wajib")]
    b = dict(s, status="Lolos cek" if lolos(n) and not mesin else "Preview", salah=mesin + wajib, nilai={k: sum(n[k]) for k in TANYA}, md5=hashlib.md5(open(j(no + ".png"), "rb").read()).hexdigest())
    if b != s: tulis(f, b)
    return b != s


def catat(f):
    B = baca(f); G = {no: salah_isi(no, n) for no, n in B.items()}; N = baca(j("nilai.json"), {}); ok = [no for no in B if not G[no]]
    for no in ok:
        N[no] = B[no]; _status(no, B[no])
        os.makedirs(j("dinilai"), exist_ok=True); shutil.copyfile(j(no + ".svg"), j("dinilai/" + no + ".svg"))
    tulis(j("nilai.json"), N); baik = [no for no in ok if lolos(N[no])]
    return ["%d dinilai, %d lolos" % (len(ok), len(baik))] + ["  %s belum lolos: %s" % (no, "; ".join(q["apa"] for q in N[no].get("salah") or []) or "nilainya kurang") for no in ok if no not in baik] + ["! %s ditolak: %s" % (no, "; ".join(r)) for no, r in G.items() if r]


def rekap():
    N = baca(j("nilai.json"), {}); D = [d["no"] for d in baca(os.path.join(SINI, "daftar.json"), [])]; K = {"belum digambar": [], "belum dinilai": [], "berubah sesudah dinilai": [], "belum lolos": [], "lolos": []}
    for no in D: s = sidik(no); n = N.get(no); K["belum digambar" if not s else "belum dinilai" if not n else "berubah sesudah dinilai" if n["sidik"] != s else "lolos" if lolos(n) else "belum lolos"].append(no)
    b = sum(_status(no, N[no]) for no in K["lolos"] + K["belum lolos"] if os.path.exists(j(no + ".png")))
    return ["%s: %d%s" % (k, len(v), "" if k == "lolos" or not v else "  " + " ".join(v)) for k, v in K.items()] + (["status di halaman progres disamakan: %d lembar" % b] if b else [])


def beda(no):
    """lembar yang digambar ulang tidak perlu dinilai dari nol: lihat yang berubah, pastikan tidak merusak yang lain, lalu catat lagi dengan sidik yang baru"""
    try: A, B = open(j("dinilai/" + no + ".svg"), encoding="utf-8").read(), open(j(no + ".svg"), encoding="utf-8").read()
    except FileNotFoundError: return ["%s: belum pernah dinilai, atau lembarnya belum ada" % no]
    isi = lambda s: Counter(re.findall(r"<text\b.*?</text>|<(?:path|rect|circle|image)\b[^>]*/>", s)); a, b = isi(A), isi(B); H, T = list((a - b).elements()), list((b - a).elements())
    if not H and not T: return ["%s: sama persis" % no]
    warna = lambda L, c: "<g opacity='.75'>%s</g>" % "".join(re.sub(r'(fill|stroke)="#(?!fff")[0-9a-fA-F]{3,6}"', r'\1="%s"' % c, q) for q in L if 'fill="#fff"' not in q); kata = lambda L: [html.unescape(re.sub("<[^>]+>", "", q)) for q in L if q.startswith("<text")]
    os.makedirs(j("beda"), exist_ok=True); n = j("beda/" + no); v = [float(q) for q in re.search(r'viewBox="([^"]+)"', B)[1].split()]
    with open(n + ".svg", "w", encoding="utf-8") as h: h.write(B[:B.rindex("</svg>")] + '<rect x="%s" y="%s" width="%s" height="%s" fill="#fff" opacity=".8"/>' % tuple(v) + warna(H, "#d11a1a") + warna(T, "#0a58ca") + "</svg>")
    ke_png(n); h, t = Counter(kata(H)), Counter(kata(T)); g_ = "%s: %d garis atau bidang hilang, %d baru. Lihat keluar/beda/%s.png" % (no, sum(not q.startswith("<text") for q in H), sum(not q.startswith("<text") for q in T), no)
    return [g_] + ["  %s: %s" % (k, " | ".join(L)[:700]) for k, L in (("tulisan hilang", (h - t).elements()), ("tulisan baru", (t - h).elements()), ("tulisan pindah tempat", (h & t).elements())) for L in [list(L)] if L]


def _di_kop(q):
    """satu tulisan di kolom kop, di bawah kotak CATATAN. Kotak CATATAN itu isi gambar: barang yang ditunda ditulis di situ"""
    x, y = (re.search(r'\b%s="([-0-9.]+)"' % k, q) for k in "xy"); return q.startswith("<text") and bool(x and y) and KX <= float(x[1]) <= BINGKAI[2] and float(y[1]) > CATATAN_KOP[3] + 1


def kop():
    """tanggal keluar dan revisi ditulis paling akhir, sesudah semua lembar dinilai. Kalau yang beda cuma tulisan di kop, nilainya dipindah ke gambar yang baru. Dasarnya gambar yang dinilai, disimpan di keluar/dinilai"""
    N = baca(j("nilai.json"), {}); R = {"dipindah": [], "harus dilihat lagi": []}; isi = lambda s: Counter(re.findall(r"<text\b.*?</text>|<(?:path|rect|circle|image)\b[^>]*/>", s))
    for no, n in sorted(N.items()):
        s = sidik(no); lama = j("dinilai/" + no + ".svg")
        if not s or n.get("sidik") == s: continue
        A = open(lama, "rb").read() if os.path.exists(lama) else b""
        if hashlib.sha1(A).hexdigest()[:12] != n.get("sidik"): R["harus dilihat lagi"].append(no + " (gambar yang dinilai tidak tersimpan)"); continue
        B = open(j(no + ".svg"), encoding="utf-8").read(); a, b = isi(A.decode("utf-8")), isi(B); L = [q for q in list((a - b).elements()) + list((b - a).elements()) if not _di_kop(q)]
        if L or re.sub(r"<text\b.*?</text>|<[^>]+/>", "", A.decode("utf-8")) != re.sub(r"<text\b.*?</text>|<[^>]+/>", "", B): R["harus dilihat lagi"].append("%s (%d di luar kop)" % (no, len(L))); continue
        n["sidik"] = s; shutil.copyfile(j(no + ".svg"), lama); _status(no, n)
        R["dipindah"].append(no)
    tulis(j("nilai.json"), N); return ["%s: %d%s" % (k, len(v), "  " + " ".join(v) if v else "") for k, v in R.items()]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["sidik"] and len(a) > 1: print("\n".join("%s %s" % (no, sidik(no)) for no in a[1:]))
    elif a[:1] == ["catat"] and len(a) > 1: [print("\n".join(catat(os.path.join(SINI, f)))) for f in a[1:]]
    elif a == ["rekap"]: print("\n".join(rekap()))
    elif a == ["kop"]: print("\n".join(kop()))
    elif a[:1] == ["beda"] and len(a) > 1: print("\n".join(q for no in a[1:] for q in beda(no)))
    else: raise SystemExit(__doc__)
