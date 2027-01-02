#!/usr/bin/env python3
"""periksa.py: gerbang lembar gambar kerja. Asalnya review Nabil 29 Des 2026 (rev0 dapat 4 dari 10) dan komentarnya 30 Des.
Lembar yang gagal di satu aturan tidak boleh dikirim. Tiga pintu, tiga-tiganya harus lewat:

  1. aturan mesin   fungsi di ATURAN. Namanya sama dengan "otomatis" di sgk/checklist.json
  2. nilai manusia  nilai.json: dua nilai per lembar, dua-duanya minimal 8 dan tidak boleh ada yang nol. Diisi SESUDAH
                    gambarnya dilihat. Gambarnya berubah sedikit pun, nilainya hangus dan harus dilihat lagi
  3. centang        centang.json: semua butir checklist yang kepakai di set ini sudah dijawab. Set penuh (lengkap=True):
                    tiap kelompok checklist harus punya lembar, atau alasan kenapa tidak ada

  from periksa import periksa, gerbang
  periksa([L, ...])                                 daftar pelanggaran: (nomor lembar, aturan, pesan)
  gerbang([L, ...], "folder", ada=[...], lengkap=True)   lulus = kembali laporan, gagal = BelumLulus
  python3 periksa.py                                perintah: ceklis, pertanyaan, kosong
"""
import hashlib, itertools, json, math, os, re, sys
from collections import Counter
SINI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SINI)
from kertas import G, H, LAPIS, _titik_dalam, batas, dalam, gelap, kena_kotak, latar_teks, lebar
_gelap = gelap


def _baca(*f):
    """isi file JSON, kosong kalau filenya tidak ada"""
    f = os.path.join(*f)
    if not os.path.exists(f): return {}
    with open(f, encoding="utf-8") as h: return json.load(h)


CEKLIS = _baca(SINI, "..", "sgk", "checklist.json")
ISTILAH = [(re.compile(r"\b(?:%s)\b" % a), b) for a, b in _baca(SINI, "..", "sgk", "standar.json").get("istilah", ())]      # satu benda satu nama: kiri tidak dipakai, kanan gantinya
RUANG = (14.0, 10.5, 366.0, 286.5)                         # daerah gambar, sama dengan lembar.py
CATATAN_KOP = (371.0, 12.4, 412.5, 89.5)                   # kotak CATATAN di kop. Cuma buat Lembar.catatan_kop
FD_SUDUT, FD_DEKAT = 250, 900                              # mm asli: dari sudut ruang, dari tengah sanitairnya
BESI_MULAI = 25                                            # skala 1:25 dan lebih besar, besi di dalam beton wajib kelihatan
UTUH = ("pipa", "bahan jadi", "naik", "talang", "bidang atap", "tangga", "miring", "kaca", "parapet", "dinding", "beton", "kusen")    # setipis apa pun garisnya, tidak boleh keputus label
MEP = ("mep", "listrik", "ac", "air", "kotor", "hujan")


class BelumLulus(Exception): pass


# ------------------------------------------------------------------ alat ukur
jenis = lambda l: str(l.jenis).split("+")                  # "detail+talang" = lembar detail, ikut kelompok talang juga
utama = lambda l: set() if "detail" in jenis(l) else set(jenis(l))      # lembar induk: denah, potongan, denah tangga. Lembar detail tidak punya aturan ini
info = lambda l, n: [i for i in l.info if i["jenis"] == n]
tag = lambda o: o.get("tag") or ""
cm = lambda b: "(%.0f, %.0f)" % ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)


def kotak_teks(t, x, y, h, a="cc", rot=0, b=False, latar=False):
    """kotak tulisan di kertas, ikut jangkar dan putarannya. latar=True: kotak putih di belakangnya"""
    w = lebar(t, h) * (1.05 if b else 1); y0 = {"t": 0, "c": -h / 2, "b": -h}[a[0]]; x0 = {"l": 0, "c": -w / 2, "r": -w}[a[1]]; r = math.radians(-rot); c, s = math.cos(r), math.sin(r)
    k = latar_teks(t, 0, 0, h, a) if latar else (x0, y0, x0 + w, y0 + h); P = [(x + u * c - v * s, y + u * s + v * c) for u in (k[0], k[2]) for v in (k[1], k[3])]
    return batas([P])


def semua_teks(l):
    """(kotak, tulisan, letak di tumpukan, tag, kotak putih di belakangnya atau None) untuk tiap tulisan, termasuk angka ukuran"""
    R = []
    for i, o in enumerate(l.urut()):
        if o["lp"] == "KOP": continue
        if o["j"] == "teks": q = (o["s"], o["x"], o["y"], o["h"], o["a"], o["rot"], o["b"]); R.append((kotak_teks(*q), o["s"], i, tag(o), kotak_teks(*q, latar=True) if o["latar"] else None))
        elif o["j"] == "ukur": R += [(kotak_teks(t, x, y, h, "cc", rot), t, i, "ukur", kotak_teks(t, x, y, h, "cc", rot, latar=True) if k else None) for t, x, y, h, rot, k in l._angka(o, True)]
    return R


def ruas(o):
    """semua garis lurus satu benda"""
    j = o["j"]
    if j == "poli":
        p = o["p"]; return list(zip(p, p[1:] + p[:1])) if o["tutup"] else list(zip(p, p[1:]))
    if j == "banyak": return [((a, b), (c, d)) for a, b, c, d in o["g"]]
    if j == "bulat": p = [(o["x"] + o["r"] * math.cos(k * math.pi / 8), o["y"] + o["r"] * math.sin(k * math.pi / 8)) for k in range(16)]; return list(zip(p, p[1:] + p[:1]))
    if j == "ukur":                                                       # garis ukuran, garis miring di tiap titik (dilebihin 0,5 mm biar angka tidak nempel), dan garis bantunya
        P, q, e, m = o["ps"], o["pos"], o.get("ext"), 1.4 if o["arah"] == "h" else -1.4; R = [((P[0], q), (P[-1], q))] + [((x - 1.4, q + m), (x + 1.4, q - m)) for x in P] + ([((x, e), (x, q)) for x in P] if e is not None else []); return R if o["arah"] == "h" else [((a[1], a[0]), (b[1], b[0])) for a, b in R]
    return []


def silang(a, b, c, d):
    """dua ruas beneran saling motong, ujung ketemu ujung tidak dihitung"""
    k = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return k(a, b, c) * k(a, b, d) < -1e-6 and k(c, d, a) * k(c, d, b) < -1e-6


def nempel(z, x0, x1, loops, tol=.06):
    """tepi datar di tinggi z antara x0 dan x1 nyentuh bidang loops (kertas)"""
    m = (x0 + x1) / 2
    for l in loops:
        for (a, b), (c, d) in zip(l, l[1:] + l[:1]):
            if abs(b - z) < tol and abs(d - z) < tol and min(a, c) - tol <= m <= max(a, c) + tol: return True
    return dalam(loops, m, z + .05) or dalam(loops, m, z - .05)


terang = lambda c: sum(int((c if len(c) > 4 else "#" + "".join(q * 2 for q in c[1:]))[i:i + 2], 16) for i in (1, 3, 5)) / 765


# ------------------------------------------------------------------ aturan. Tiap fungsi: (lembar) -> daftar pesan
def skala(l):
    s = re.findall(r"1:(\d+)", l.skala); J = info(l, "judul"); R = []
    if not s: return [] if {"umum", "str_bbs", "produk"} & set(jenis(l)) or l.skala.strip().upper().startswith("TANPA SKALA") else ["skala di kop kosong"]      # daftar gambar, notasi, daftar besi, diagram, dan isometri memang tanpa skala, tapi harus ditulis
    if J:
        R += ["%s digambar 1:%d, tapi kop nulis %s" % (j["nama"], j["skala"], l.skala) for j in J if str(j["skala"]) not in s]; R += ["kop nulis 1:%s, gambarnya tidak ada" % q for q in s if int(q) not in [j["skala"] for j in J]]
    elif "produk" not in jenis(l): R.append("belum ada judul gambar dan skala batangnya")
    return R


def utara(l): return ["belum ada tanda utara"] if utama(l) & {"situasi", "denah", "atap", "lantai", "plafon", "toilet", "tangga", "str_denah", *MEP} and not any(tag(o) == "utara" for o in l.B) else []


def key_plan(l):
    if not set(jenis(l)) & {"potongan", "prinsip", "toilet", "tangga", "detail", "str_detail", "talang", "fasad", "luar"}: return []
    k = info(l, "key plan"); return ["belum ada key plan"] if not k else ["key plan belum nunjuk letaknya"] if not any(i["sorot"] or i["potong"] for i in k) else []


def huruf(l):
    """huruf paling kecil di kertas A3. Kop punya formulirnya sendiri"""
    return sorted({"tulisan %r tingginya %.1f mm, paling kecil %.1f mm" % (o.get("s") or "ukuran", o["h"], H["kecil"]) for o in l.B if o["j"] in ("teks", "ukur") and o["lp"] != "KOP" and o["h"] < H["kecil"] - 1e-6})


def tebal(l):
    boleh = {round(v, 3) for v in G.values()}; B = {"PERABOT": G["bantu"], "LANSKAP": G["bantu"], "HATCH": G["bantu"]}; R = {}
    for o in l.B:
        w = o.get("w")
        if o["lp"] == "KOP" or not w: continue
        if o["lp"] == "PIPA" and w > .8: continue                 # badan pipa digambar setebal pipanya
        if round(w, 3) not in boleh: R.setdefault("tebal %.2f di %s bukan tebal standar" % (w, tag(o) or o["lp"]), 0)
        if o["lp"] in B and w > B[o["lp"]] + 1e-6: R.setdefault("%s digambar %.2f, latar maksimal %.2f" % (tag(o) or o["lp"], w, B[o["lp"]]), 0)
        if o["lp"] in ("PERABOT", "LANSKAP") and terang(o["c"]) < .3: R.setdefault("%s masih hitam, latar harus pucat" % (tag(o) or o["lp"]), 0)
    return list(R)


def lubang(l):
    R = []
    for i in info(l, "void") + info(l, "shaft"):
        a, b, c, d = i["kotak"]; n = "VOID" if i["jenis"] == "void" else i.get("nama", "SHAFT"); G_ = [r for o in l.B if tag(o) == i["jenis"] for r in ruas(o)]
        ada = lambda p, q: any((math.dist(p, r) < .1 and math.dist(q, s) < .1) or (math.dist(p, s) < .1 and math.dist(q, r) < .1) for r, s in G_)
        if not (ada((a, b), (c, d)) and ada((a, d), (c, b))): R.append("%s di %s belum disilang dari sudut ke sudut" % (n, cm(i["kotak"])))
        t = [k for k, s, _, g, _ in semua_teks(l) if g == "void" and s == "VOID" and a - .1 <= (k[0] + k[2]) / 2 <= c + .1 and b - .1 <= (k[1] + k[3]) / 2 <= d + .1]
        if i["jenis"] == "void" and not any(math.dist(((k[0] + k[2]) / 2, (k[1] + k[3]) / 2), ((a + c) / 2, (b + d) / 2)) < .3 for k in t): R.append("tulisan VOID di %s tidak pas di titik silangnya" % cm(i["kotak"]))
        if i["jenis"] == "shaft" and not i["pipa"]: R.append("shaft di %s belum ada pipanya" % cm(i["kotak"]))
    return R


def beton_menyatu(l):
    """dua bidang beton yang nempel harus satu bentuk. Sambungan cor yang disengaja dicatat: L.catat("sambungan cor", ...)"""
    R = []; B = [(k, lp) for k, i in enumerate(info(l, "beton")) for lp in i["loops"]]
    for (a, p), (b, q) in itertools.combinations(B, 2):
        x, y = batas([p]), batas([q])
        if a == b or x[2] < y[0] - .05 or y[2] < x[0] - .05 or x[3] < y[1] - .05 or y[3] < x[1] - .05: continue
        for (s, t), (u, v) in itertools.product(zip(p, p[1:] + p[:1]), zip(q, q[1:] + q[:1])):
            L = math.dist(s, t)
            if L < .3: continue
            n = ((t[0] - s[0]) / L, (t[1] - s[1]) / L); j = lambda w: abs((w[0] - s[0]) * n[1] - (w[1] - s[1]) * n[0]); k = lambda w: (w[0] - s[0]) * n[0] + (w[1] - s[1]) * n[1]
            if j(u) < .05 and j(v) < .05 and min(L, max(k(u), k(v))) - max(0, min(k(u), k(v))) > .4: R.append("beton di %s kebelah dua, harusnya satu bentuk" % cm((*map(min, s, t), *map(max, s, t)))); break
    s = info(l, "sambungan cor")
    if s and not any("SAMBUNGAN COR" in t for _, t, _, _, _ in semua_teks(l)): R.append("sambungan cor digambar tapi tidak ada tulisannya")
    return R[len(s):] if s else R


def undakan(l):
    """semua level lantai di satu denah harus tersambung lewat tanda undakan. Anak tangga kecil boleh dihitung: dua atau tiga undakan yang sama nyambungin beda 300 dari 150.
    Lantai yang miring ke saringan: turunnya di garis undakan boleh lebih kecil dari selisih level ruangannya, asal tandanya nyebut dua level itu (antara). Lebih besar tetap salah"""
    if not utama(l) & {"denah", "toilet", "lantai"}: return []
    f = sorted({round(i["ffl"] * 1000) for i in info(l, "ruang") if isinstance(i.get("ffl"), (int, float))}); u = [abs(i["mm"]) for i in info(l, "undakan")]; K = {a: a for a in f}
    def akar(a):
        while K[a] != a: a = K[a]
        return a
    for i, a in enumerate(f):
        for b in f[i + 1:]:
            if b - a < 5 or any(abs(m * k - (b - a)) <= 1 for m in u for k in (1, 2, 3)) or any(i.get("antara") == [a, b] and 0 < abs(i["mm"]) <= b - a for i in info(l, "undakan")): K[akar(a)] = akar(b)
    return ["lantai beda %d mm (%+.3f dan %+.3f) belum ada tanda undakannya" % (b - a, a / 1000, b / 1000) for a, b in zip(f, f[1:]) if b - a <= 400 and akar(a) != akar(b)]


def level_ganda(l):
    return ["%s cuma punya satu level, harusnya level jadi dan level struktur" % i["nama"] for i in info(l, "ruang") if (i.get("ffl") is None) != (i.get("sfl") is None)] + ["level %s cuma satu" % i["nama"] for i in info(l, "level") if "LANTAI" in i["nama"].upper() and (i.get("ffl") is None or i.get("sfl") is None)]


def kebaca_satu(a, s, b, t, sela=.45):
    """dua tulisan sebaris yang jaraknya lebih rapat dari satu spasi: 150 dan 200 kebaca 150200"""
    p, q = (len(u) > 1 and k[3] - k[1] > k[2] - k[0] for k, u in ((a, s), (b, t))); i = 1 if p or q else 0
    if (p and len(t) > 1 and not q) or (q and len(s) > 1 and not p): return False            # yang satu tegak, yang satu datar
    return min(a[3 - i], b[3 - i]) - max(a[1 - i], b[1 - i]) > .6 * min(a[3 - i] - a[1 - i], b[3 - i] - b[1 - i]) and max(a[i], b[i]) - min(a[2 + i], b[2 + i]) < sela


def numpuk(l):
    T = semua_teks(l); R = []; U = l.urut()
    for k, s, i, g, _ in T:
        D = CATATAN_KOP if g == "catatan kop" else RUANG
        if k[0] < D[0] - .3 or k[1] < D[1] - .3 or k[2] > D[2] + .3 or k[3] > D[3] + .3: R.append("tulisan %r di %s keluar dari daerah gambar" % (s, cm(k)))
    for (a, s, i, g, _), (b, t, j, h, z) in itertools.combinations(T, 2):
        if min(a[2], b[2]) - max(a[0], b[0]) > .15 and min(a[3], b[3]) - max(a[1], b[1]) > .12: R.append("tulisan %r numpuk sama %r di %s" % (s, t, cm(a)))
        elif z and h != "ukur" and min(a[2], z[2]) - max(a[0], z[0]) > .2 and min(a[3], z[3]) - max(a[1], z[1]) > .2: R.append("tulisan %r di %s ketutup kotak putihnya %r" % (s, cm(a), t))
        elif kebaca_satu(a, s, b, t): R.append("tulisan %r dan %r di %s nempel, kebaca satu" % (s, t, cm(a)))
    for o in U:                                                           # lingkaran kode, detail, dan nomor tidak boleh nyenggol tulisan lain
        if o["j"] != "bulat" or not o.get("isi") or o["r"] < 1.4 or o["lp"] == "KOP": continue
        k = next(((b, t) for b, t, _, _, _ in T if math.hypot((b[0] + b[2]) / 2 - o["x"], (b[1] + b[3]) / 2 - o["y"]) > o["r"] and math.hypot(max(b[0] - o["x"], 0, o["x"] - b[2]), max(b[1] - o["y"], 0, o["y"] - b[3])) < o["r"] + .3), None)
        if k: R.append("lingkaran %s di (%.0f, %.0f) nyenggol tulisan %r" % (tag(o) or o["lp"], o["x"], o["y"], k[1]))
    garis = [(n, o, ruas(o)) for n, o in enumerate(U) if o["lp"] != "KOP" and o["j"] in ("poli", "banyak", "ukur") and (o["j"] == "ukur" or (o.get("w") or 0) >= .25 or ((o.get("w") or 0) >= .13 and gelap(o.get("c"))))]
    tutup = [(n, o) for n, o in enumerate(U) if o.get("isi") and o["j"] in ("poli", "bulat")]
    for k, s, i, g, latar in T:
        q = (k[0] + .25, k[1] + .25, k[2] - .25, k[3] - .25); mulai = -1
        if latar: mulai = i
        else:
            for n, o in tutup:
                if n < i and (dalam([o["p"]], q[0], q[1]) and dalam([o["p"]], q[2], q[3]) if o["j"] == "poli" else math.hypot(max(abs(q[0] - o["x"]), abs(q[2] - o["x"])), max(abs(q[1] - o["y"]), abs(q[3] - o["y"]))) < o["r"]): mulai = n
        kena = next((o for n, o, r in garis if n > mulai and not (g == "ukur" and n == i) and any(kena_kotak(p, e, q) for p, e in r)), None)      # angka sempit boleh mepet garis ukurannya sendiri
        if kena: R.append("tulisan %r di %s ketiban garis %s" % (s, cm(k), tag(kena) or kena["lp"]))
        atas = next((o for n, o in tutup if n > i and (_nutup(o["p"], q) if o["j"] == "poli" else math.hypot(max(q[0] - o["x"], 0, o["x"] - q[2]), max(q[1] - o["y"], 0, o["y"] - q[3])) < o["r"])), None)
        if atas: R.append("tulisan %r di %s ketutup %s" % (s, cm(k), tag(atas) or atas["lp"]))
        if latar and g != "ukur":                                         # kotak putih di belakang tulisan mutusin garis penting. Silang void dan shaft memang lewat di bawah namanya
            u = lambda o: (lambda e: (latar[0] + e, latar[1] + e, latar[2] - e, latar[3] - e))(.15 - o["w"] / 2)      # tebal garisnya ikut dihitung
            p = next((o for n, o in enumerate(U) if n < i and o["lp"] != "KOP" and o["j"] in ("poli", "banyak") and o.get("w") and tag(o) not in ("void", "shaft") and (o["w"] >= .35 or o["w"] >= .13 and tag(o).startswith(UTUH)) and any(kena_kotak(a, b, u(o)) for a, b in ruas(o))), None)
            if p: R.append("tulisan %r di %s mutusin garis %s" % (s, cm(k), tag(p) or p["lp"]))
    for o in l.B:
        if o["lp"] == "KOP" or o["j"] not in ("poli", "bulat"): continue
        b = batas([o["p"]]) if o["j"] == "poli" else (o["x"] - o["r"], o["y"] - o["r"], o["x"] + o["r"], o["y"] + o["r"])
        if b[0] < RUANG[0] - .6 or b[1] < RUANG[1] - .6 or b[2] > RUANG[2] + .6 or b[3] > RUANG[3] + .6: R.append("%s di %s keluar dari daerah gambar" % (tag(o) or o["lp"], cm(b)))
    return R


def _nutup(p, q):
    """isian poligon p kena kotak tulisan q"""
    b = batas([p])
    if b[2] < q[0] or b[0] > q[2] or b[3] < q[1] or b[1] > q[3]: return False
    return any(dalam([p], x, y) for x, y in ((q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3]), ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2))) or any(kena_kotak(a, c, q) for a, c in zip(p, p[1:] + p[:1]))


def tunjuk_silang(l):
    P = [o["p"] for o in l.B if tag(o) == "tunjuk" and o["j"] == "poli" and not o["tutup"]]; T = [t for t in semua_teks(l) if t[3] != "tunjuk"]; R = []
    T += [((o["x"] - o["r"] * .9, o["y"] - o["r"] * .9, o["x"] + o["r"] * .9, o["y"] + o["r"] * .9), "lingkaran " + tag(o)) for o in l.B if o["j"] == "bulat" and o.get("isi") and o["r"] > 1.4 and tag(o).startswith(("kode", "detail", "as", "anak tangga", "garis potong", "level"))]
    for p, q in itertools.combinations(P, 2):
        if any(silang(a, b, c, d) for a, b in zip(p, p[1:]) for c, d in zip(q, q[1:])): R.append("garis tunjuk dari (%.0f, %.0f) motong yang dari (%.0f, %.0f)" % (*p[0], *q[0]))
    for p in P:
        k = next((t for t in T if any(kena_kotak(a, b, t[0]) for a, b in zip(p, p[1:]))), None)
        if k: R.append("garis tunjuk dari (%.0f, %.0f) nyoret tulisan %r" % (*p[0], k[1]))
    return R


def besi_di_beton(l):
    R = []; P = [q for i in info(l, "besi") for q in i["p"]] + [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for i in info(l, "besi") for a, b in zip(i["p"], i["p"][1:])]
    for i in info(l, "beton"):
        if i["skala"] > BESI_MULAI: continue
        for p in i["loops"]:
            if not dalam(i["loops"], *_titik_dalam(p)): continue
            if not any(dalam([p], *q) for q in P): R.append("beton di %s belum ada besinya, padahal skalanya 1:%d" % (cm(batas([p])), i["skala"]))
    return R


# tukang, pengawas, dan klien baca lembar yang sama: tulisannya bahasa baku, bukan bahasa chat
BAHASA = re.compile(r"\b(UDAH|CUMAN?|NGGAK|ENGGAK|GAK|NGGA|GUA|LU|BIAR|KAYAK|KALO|AJA|DOANG|PAKE|SAMPE|TETEP|BARENG\w*|BIKIN\w*|NYAMBUNG\w*|NAHAN|NEMPEL|NGIKUT\w*|LIAT|DIKASIH|SOALNYA|MAKANYA|NERUS|NURUN|KETUTUP|KEPOTONG|DITARUH|COCOKIN|PASANGIN)\b|\bDI(?!SALIN|JAMIN|PIMPIN|JALIN|IZIN|PILIN)\w{3,}IN\b")


def bahasa(l): return ["kata %r nggak baku di %r" % (m.group(0), s[:60]) for s in dict.fromkeys(t[1] for t in semua_teks(l)) for m in [BAHASA.search(s.upper())] if m]


def istilah(l):
    """satu benda satu nama di semua lembar dan semua proyek. Daftarnya di sgk/standar.json, bagian istilah"""
    return ["%s ditulis %s, di %r" % (m.group(0), b, s[:60]) for s in dict.fromkeys(t[1] for t in semua_teks(l)) for a, b in ISTILAH for m in [a.search(s.upper())] if m]


# tukang pegang meteran dan as, bukan kompas atau titik nol di komputer penggambar
ARAH = re.compile(r"\b(UTARA|SELATAN|TIMUR|TENGGARA|BARAT)\b"); TITIK = re.compile(r"(?:^[XY]\s?=?\s?\d{1,2}\.\d{3}\b|(?:[,(]\s*|\b(?:DI|KE|DAN|PADA|DARI|SAMPAI)\s+)[XY]\s?=?\s?\d{1,2}\.?\d{3}\b)")


def letak_dari_as(l):
    """arah ditulis KE ARAH AS 4, letak ditulis dari as. Mata angin cuma di lembar umum dan situasi"""
    if utama(l) & {"umum", "situasi"}: return []
    T = dict.fromkeys(t[1] for t in semua_teks(l))
    return ["arah pakai mata angin di %r, tulis KE ARAH AS" % s[:60] for s in T if ARAH.search(s.upper())] + ["letak pakai X atau Y di %r, tulis jaraknya dari as" % s[:60] for s in T if TITIK.search(s.upper())]


# hollow, siku, dan pelat dibeli pakai tebalnya. Pelat strip 50X10 sudah lengkap: lebar dan tebal
PROFIL = re.compile(r"\b(HOLLOW|SIKU|PELAT)\b[^,.;:()]*?\b(\d{2,3})X(\d{2,3})(?!\d|X|,\d)")


def tebal_profil(l):
    """tiap ukuran hollow, siku, dan pelat ketemu tebalnya di lembar yang sama: 40X40X2, atau catatan HOLLOW PLAFON GALVANIS 0,4"""
    T = [t.upper() for t in dict.fromkeys(q[1] for q in semua_teks(l))]; A = " | ".join(T); R = []
    for t in T:
        for j, a, b in PROFIL.findall(t):
            if "PVC" in t or j == "PELAT" and min(int(a), int(b)) <= 20 or j == "HOLLOW" and max(int(a), int(b)) > 150: continue
            if not re.search(r"\b%sX%sX\d" % (a, b), A) and not re.search(r"\b%s\b[^|]{0,60}?(\bTEBAL \d|\b\d,\d\b)" % j, A): R.append("tebal %s %sX%s belum ditulis di %r" % (j, a, b, t[:50]))
    return R


def kop_muat(l): return ["tulisan kop %r tidak muat di kotaknya, pendekin" % s[:60] for s in getattr(l, "kop_lewat", [])]


def harga(l): return ["ada harga di gambar: %r" % s for _, s, _, _, _ in semua_teks(l) if re.search(r"\bRP\.?\s*\d|\bHARGA\b|\bRUPIAH\b", s)]


def dinding_lapis(l):
    if "denah" not in utama(l) or min([j["skala"] for j in info(l, "judul")] or [50]) > 75: return []
    D = [o for o in l.B if tag(o) == "dinding"]
    return ["dinding belum digambar sebagai potongan"] if not D else (["garis plester belum kelihatan"] if not any(o["j"] == "poli" and o.get("w") == G["bantu"] for o in D) else []) + (["inti dinding belum diarsir"] if not any(o["j"] == "banyak" for o in D) else [])


def pintu_kosong(l):
    """tidak boleh ada garis yang nutup bukaan pintu, dari benda apa pun selain pintunya sendiri"""
    R = []; BOLEH = ("pintu:", "kode:", "as", "lantai", "miring", "undakan", "ukur", "ruang", "garis potong", "jendela:", "naik", "mulai pasang")
    for i in info(l, "bukaan"):
        if not i["pintu"]: continue
        a, b, c, d = batas([i["lubang"]]); h = c - a > d - b; L = max(c - a, d - b)
        for o in l.B:
            t = tag(o)
            if o["lp"] in ("KOP", "AS", "DIMENSI", "TEKS", "HATCH") or not o.get("w") or (t.startswith(BOLEH) and not (t == "undakan" and o["lp"] == "LANTAI") and not (t.startswith("lantai") and o["w"] > G["bantu"])): continue
            for (x0, y0), (x1, y1) in ruas(o):
                if h and abs(y0 - y1) < .05 and b - .02 <= y0 <= d + .02: k = min(max(x0, x1), c) - max(min(x0, x1), a)
                elif not h and abs(x0 - x1) < .05 and a - .02 <= x0 <= c + .02: k = min(max(y0, y1), d) - max(min(y0, y1), b)
                else: continue
                if k > L * .5: R.append("pintu %s ketutup garis %s" % (i["kode"], t or o["lp"])); break
            else: continue
            break
    return R


def kode_bukaan(l):
    R = []; T = " ".join(s for _, s, _, _, _ in semua_teks(l))
    for i in info(l, "bukaan"):
        if not i["kode_ada"]: R.append("%s di %s belum ada kodenya" % ("pintu" if i["pintu"] else "jendela", cm(batas([i["lubang"]]))))
        if not i["pintu"] and i.get("ambang") is not None and str(int(i["ambang"])) not in T: R.append("%s belum ditulis tinggi ambangnya (%d)" % (i["kode"], i["ambang"]))
        if i["boven"] and not re.search(r"\d", i.get("ket") or ""): R.append("boven %s wajib ditulis tinggi ambangnya di sebelah kodenya" % i["kode"])
    return R


def kode_kolom(l): return ["kolom di %s belum ada kodenya" % cm(i["kotak"]) for i in info(l, "kolom") if not i["kode_ada"]] if utama(l) & {"denah", "str_denah"} else []


def potongan_kolom(l):
    """garis potong lewat kolom bikin potongannya cuma blok beton, dindingnya hilang. Geser garisnya (review hal 12, sama dengan aturan PUPR)"""
    kena = lambda k, x0, y0, x1, y1: min(k[2], max(x0, x1)) - max(k[0], min(x0, x1)) >= 0 and min(k[3], max(y0, y1)) - max(k[1], min(y0, y1)) >= 0
    return ["garis potong %s lewat kolom %s di %s, geser" % (g["no"], k["kode"], cm(k["kotak"])) for g in info(l, "garis potong") for k in info(l, "kolom") if kena(k["kotak"], *g["p"])]


def kode_sanitair(l): return ["%s di (%.0f, %.0f) belum ada kode produknya" % (i["nama"], i["x"], i["y"]) for i in info(l, "sanitair") if not re.search(r"\d", i.get("kode") or "")] if utama(l) & {"denah", "toilet"} else []


def tangga_denah(l):
    """tangga di denah: arah jalan, tulisan NAIK atau TURUN, dan nomor tiap anak tangganya"""
    if "denah" not in utama(l) or not any(tag(o) == "tangga" for o in l.B): return []
    T = {s for _, s, _, _, _ in semua_teks(l)}; n = {str(i["no"]) for i in info(l, "anak tangga")}
    return ([] if T & {"NAIK", "TURUN"} else ["tangga belum ditulis NAIK atau TURUN"]) + ([] if len(n) > 2 else ["anak tangga di denah belum dinomorin"])


def fd_sudut(l):
    R = []; F = info(l, "fd"); s = min([j["skala"] for j in info(l, "judul")] or [50])
    for i in F:
        dx, dy = abs(i["mm"][0] - i["sudut"][0]), abs(i["mm"][1] - i["sudut"][1])
        if max(dx, dy) > FD_SUDUT: R.append("floor drain di (%.0f, %.0f) %d mm dari sudut, harusnya nempel sudut" % (i["x"], i["y"], max(dx, dy)))
    for i in info(l, "sanitair"):
        if not i.get("butuh_fd") or "produk" in jenis(l): continue
        d = min([math.dist((f["x"], f["y"]), i["tengah"]) * s for f in F] or [1e9])
        if d > FD_DEKAT: R.append("%s belum punya floor drain di dekatnya%s" % (i["nama"], "" if d > 1e8 else ", yang paling dekat %d mm" % d))
    return R


def arah_air(l):
    """air selalu punya jalan: panah di tiap bidang, dan talang yang penuh lubernya ke luar"""
    A = info(l, "arah air"); R = ["bibir luar talang lebih tinggi dari sisi dalamnya, kalau penuh airnya masuk ke dinding" for i in info(l, "talang potong") if i["luar"] >= i["dalam"]]
    for n in ("bidang atap", "talang", "skylight"):
        for i in info(l, n):
            a, b, c, d = i["kotak"]; x0, x1, y0, y1 = min(a, c), max(a, c), min(b, d), max(b, d)
            if not any(x0 - .1 <= q["x"] <= x1 + .1 and y0 - .1 <= q["y"] <= y1 + .1 for q in A): R.append("%s di %s belum ada panah arah airnya" % (n, cm((x0, y0, x1, y1))))
    return R


def struktur_atap(l): return ["rangka di bawah penutup atap belum kelihatan"] if "atap" in utama(l) and info(l, "bidang atap") and not any(i["n"] for i in info(l, "struktur atap")) else []


def dinding_nempel(l):
    """dinding harus duduk di beton dan sampai di bawah balok atau plat"""
    R = []; B = [p for i in info(l, "beton") for p in i["loops"]]
    if not B: return R
    for i in info(l, "dinding potong"):
        x0, y0, x1, y1 = i["kotak"]; x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); k = i.get("klip")
        for y, n, b in ((y0, "atas", "atas"), (y1, "bawah", "bawah")):
            if b in i["bebas"] or (k and not (k[1] < y < k[3])) or (k and not (k[0] < (x0 + x1) / 2 < k[2])): continue
            if not nempel(y, x0, x1, B): R.append("dinding di %s ujung %snya ngambang, belum nempel beton" % (cm((x0, y0, x1, y1)), n))
    return R


def nomor_anak(l):
    if "tangga" not in utama(l): return []
    n = sorted({int(i["no"]) for i in info(l, "anak tangga") if str(i["no"]).isdigit()}); return ["anak tangga belum dinomorin"] if not n else ["nomor anak tangga loncat: %s" % sorted(set(range(1, n[-1] + 1)) - set(n))] if n != list(range(1, n[-1] + 1)) else []


def level_cor(l):
    if "tangga" not in utama(l): return []
    T = " ".join(s for _, s, _, _, _ in semua_teks(l)); return ["level cor dan level jadi belum dibedain"] if not (re.search(r"\bFFL|JADI", T) and re.search(r"\bSFL|\bCOR", T)) else []


def produk(l): return ["%s belum ada %s" % (i.get("kode") or i.get("nama") or "produk", k) for i in info(l, "produk") for k in ("kode", "nama", "sumber") if not i.get(k)] if "produk" in jenis(l) else []


# angka yang belum keisi: yang kecetak kode programnya, misalnya MINIMAL %d KG
KODE_PROGRAM = re.compile(r"%[-+ #.0-9]*[DSFGR]\b|\{\w*\}|\b(NONE|NAN)\b")


def peringatan(l):
    """yang dicetak penggambarnya sendiri waktu bikin lembar: kode belum dapat tempat, ukuran nyebut benda yang nggak ada. Ditangkap jalan.py, atau dicatat langsung: L.catat("peringatan", nama=...). Sama tulisan yang angkanya belum keisi"""
    return ["penggambarnya masih protes: %s" % str(i["nama"])[:110] for i in info(l, "peringatan")] + ["angkanya belum keisi di %r" % s[:60] for s in dict.fromkeys(t[1] for t in semua_teks(l)) if KODE_PROGRAM.search(s.upper())]


ATURAN = {f.__name__: f for f in (skala, bahasa, istilah, letak_dari_as, tebal_profil, kop_muat, utara, key_plan, huruf, tebal, lubang, beton_menyatu, undakan, level_ganda, numpuk, tunjuk_silang, besi_di_beton, harga, dinding_lapis, pintu_kosong, kode_bukaan, kode_kolom, potongan_kolom, kode_sanitair, tangga_denah, fd_sudut, arah_air, struktur_atap, dinding_nempel, nomor_anak, level_cor, produk, peringatan)}


def judul_bernomor(l):
    """(nomor atau huruf, nama) tiap gambar di satu lembar: dari bulatan judulnya, atau dari judul yang nyebut hurufnya (POTONGAN A, SISI B)"""
    return [(str(j.get("no") or m.group(1)), str(j.get("nama"))) for j in info(l, "judul") for m in [re.match(r"(?:[A-Z ]+: )?(?:POTONGAN|TAMPAK|SISI)\s+(\d{1,2}|[A-Z])\b", str(j.get("nama")))] if j.get("no") or m]


def nomor_gambar(l):
    """semua nomor dan huruf gambar yang ada di satu lembar"""
    return {n for n, _ in judul_bernomor(l)} | {str(t[1]) for t in semua_teks(l) if t[3] == "judul" and re.fullmatch(r"[1-9]\d?[A-Z]?|[A-Z]", str(t[1]))}


def rujuk(l):
    """(nomor gambar, lembar) yang dirujuk satu lembar, dari lingkarannya dan dari tulisannya: 3 / AR-1115, DETAIL 7 AR-0604, AR-0803 DETAIL 3"""
    Z = [(str(i["no"]), i["lembar"] or l.no) for n in ("garis potong", "tanda detail") for i in info(l, n) if i["no"]]; L_ = r"([A-Z]{2}-\d{3,4}[A-Z]?)\b"; A = r"(\d{1,2}[A-Z]?|[A-Z])"
    for t in dict.fromkeys(str(t[1]) for t in semua_teks(l)):
        Z += re.findall(r"(?<![\w.,/-])" + A + r"\s*/\s*" + L_, t) + re.findall(r"\b(?:DETAIL|GAMBAR)\s+" + A + r"\s+(?:DI\s+)?(?:LEMBAR\s+)?" + L_, t) + [(b, a) for a, b in re.findall(L_ + r"\s+(?:DETAIL|GAMBAR)\s+" + A + r"(?![\w/])", t)]
    return list(dict.fromkeys(Z))


def rujukan(LL, ada=None, lengkap=False):
    """tanda potongan dan detail harus nunjuk lembar yang ada, nomor gambarnya ada di lembar itu, dan tiap detail harus ada yang manggil"""
    N = {l.no for l in LL} | set(ada or ()); R = [(l.no, "rujukan", "%s %s nunjuk ke %s, lembarnya tidak ada" % (i["jenis"], i["no"], i["lembar"])) for l in LL for n in ("garis potong", "tanda detail") for i in info(l, n) if i["lembar"] and i["lembar"] not in N]
    G = {l.no: nomor_gambar(l) for l in LL}; R += [(l.no, "rujukan", "%s / %s: di %s tidak ada gambar nomor %s" % (n, k, k, n)) for l in LL for n, k in rujuk(l) if k in G and n not in G[k]]
    for l in LL:                                                          # satu nomor satu gambar, kalau tidak rujukannya punya dua alamat
        N_ = {}; [N_.setdefault(n, {}).setdefault(a) for n, a in judul_bernomor(l)]; R += [(l.no, "rujukan", "nomor %s dipakai dua gambar: %s" % (n, " dan ".join(a))) for n, a in N_.items() if len(a) > 1]
    if lengkap:
        P = {(i["lembar"], str(i["no"])) for l in LL for n in ("tanda detail", "garis potong") for i in info(l, n)}
        R += [(l.no, "rujukan", "detail %s tidak dipanggil dari lembar mana pun" % j["no"]) for l in LL if set(jenis(l)) & {"detail", "str_detail"} for j in info(l, "judul") if j["no"] and (l.no, str(j["no"])) not in P]
    return R


def kode_di_jadwal(LL, kusen):
    """kusen: {kode: jumlah} dari jadwal pintu jendela. Denahnya dihitung semua"""
    if kusen is None: return []
    n = {}
    for l in LL:
        if "denah" in jenis(l):
            for i in info(l, "bukaan"): n[i["kode"]] = n.get(i["kode"], 0) + (i.get("sisi", 1) == 1)
    return [("semua", "kode_di_jadwal", "%s: di denah %d, di jadwal %d" % (k, n.get(k, 0), kusen.get(k, 0))) for k in sorted(set(n) | set(kusen)) if n.get(k, 0) != kusen.get(k, 0)]


def kode_tabel(LL, lengkap=False):
    """kode, jumlah, dan lantai di tabel harus sama dengan yang digambar. Tabel di lembar denah dicocokin ke denahnya sendiri,
    tabel produk dicocokin ke semua denah lewat kolom RUANG ("TOILET LANTAI 1, 2")"""
    R = []; suku = lambda K: {re.match(r"[A-Z]*", k).group() for k in K}; angka = lambda s: int(s) if str(s).strip().isdigit() else None
    gambar = lambda l: {n: Counter(i["kode"] for i in info(l, n) if i.get("kode") and i.get("sisi", 1) == 1) for n in ("bukaan", "sanitair", "fd", "rd", "ruang")}
    def tabel(l):
        T = {}; [T.setdefault(tuple(i["kepala"]), {}).setdefault(i["isi"][i["kepala"].index("KODE")], dict(zip(i["kepala"], i["isi"]))) for i in info(l, "baris tabel") if "KODE" in i["kepala"]]; return T.values()
    for l in LL:
        if utama(l) & {"denah", "atap"}:
            for T in tabel(l):
                D = sum((c for c in gambar(l).values() if suku(c) & suku(T)), Counter())
                for k in sorted(set(T) | set(D)) if D else ():
                    b = angka(T[k]["JUMLAH"]) if k in T and "JUMLAH" in T[k] else None
                    if k not in T: R.append((l.no, "kode_tabel", "%s digambar, tapi tidak ada di tabelnya" % k))
                    elif not D[k]: R.append((l.no, "kode_tabel", "%s ada di tabel, tapi tidak digambar" % k))
                    elif b is not None and b != D[k]: R.append((l.no, "kode_tabel", "%s digambar %d, di tabel %d" % (k, D[k], b)))
        if "produk" in jenis(l):
            for T in tabel(l):
                n = Counter()
                if not any(k in T for d in LL if "denah" in utama(d) for q in ("sanitair", "fd") for k in gambar(d)[q]): continue      # tabel produk listrik, bukan tabel sanitair
                for d in LL:
                    m = re.search(r"LANTAI (\d)", d.judul.upper())
                    if "denah" not in utama(d) or not m: continue
                    for k, a in sum((gambar(d)[q] for q in ("sanitair", "fd")), Counter()).items():
                        n[k] += a; q = re.search(r"\b(?:LT\.?|LANTAI) ?([\d, ]+)", T.get(k, {}).get("RUANG", ""))
                        if k not in T: R.append((l.no, "kode_tabel", "%s digambar di %s, tapi tidak ada di tabel produk" % (k, d.no)))
                        elif q and m.group(1) not in q.group(1): R.append((l.no, "kode_tabel", "%s digambar di %s lantai %s, di tabel produk ruangnya %s" % (k, d.no, m.group(1), T[k]["RUANG"])))
                for k in n:
                    b = angka(T.get(k, {}).get("JUMLAH"))
                    if b is not None and (n[k] > b or lengkap and n[k] != b): R.append((l.no, "kode_tabel", "%s di semua denah %d, di tabel produk %d" % (k, n[k], b)))
    return R


def kode_ganda(LL):
    """satu kode satu benda. Kode pintu dan jendela tidak dipakai lagi buat pile cap, janggutan, pipa, atau benda lain di lembar struktur dan MEP.
    Boleh kalau yang dimaksud memang bukaannya: latei di atas P5 ditulis lewat catat("bukaan ditunjuk", kode="P5")"""
    K = {i["kode"] for l in LL if "denah" in jenis(l) for i in info(l, "bukaan") if i.get("kode")}; tunjuk = lambda l: {i["kode"] for i in info(l, "bukaan ditunjuk")}
    return [(l.no, "kode_ganda", "%s di lembar ini sama dengan kode pintu atau jendela di denah, ganti huruf depannya" % k)
            for l in LL if any(j.startswith("str_") or j in MEP for j in jenis(l)) for k in sorted((K - tunjuk(l)) & {str(t[1]).strip().upper() for t in semua_teks(l)})]


def spek(LL, beda=None):
    """satu bahan satu ukuran di semua lembar: "TEGAKAN KERAMIK 1 CM" di sini dan "TEGAKAN KERAMIK 8 MM" di sana = salah satu bohong.
    beda: {"PLAT BETON #": "alasan"} buat yang memang beda, ditulis di centang.json bagian "beda\""""
    D = {}; R = []; U = r"(\d+(?:[.,]\d+)?)\s*(MM|CM)\b"
    for l in LL:
        for t in [i["teks"] for i in info(l, "keterangan")] + [" ".join(i["isi"][:2]) for i in info(l, "baris tabel")]:
            p = t.upper().split(", ")[0]; m = re.findall(U, p); k = " ".join(re.sub(U + r"|\d+(?:[.,]\d+)?", "#", p).split())
            if m and re.search(r"[A-Z]{3}", k): D.setdefault(k, {}).setdefault(tuple(round(float(a.replace(",", ".")) * (10 if u == "CM" else 1), 1) for a, u in m), []).append((l.no, t))
    for k, V in D.items():
        if len(V) > 1 and len((beda or {}).get(k, "")) < 6: R.append(("semua", "spek", "%s beda-beda: %s. Samain, atau tulis alasannya di centang.json {\"beda\": {\"%s\": \"...\"}}" % (k, " / ".join("%s (%s)" % (v[0][1], ", ".join(sorted({n for n, _ in v}))) for v in V.values()), k)))
    return R


def daftar_gambar(LL, ada=None, lengkap=False):
    """GN-0002 harus sama dengan lembar yang beneran dikirim. Lembar di luar kiriman ini boleh ada di daftar kalau nomornya ada di ada"""
    D = {}; R = []; punya = {l.no: l for l in LL}
    for l in LL:
        for i in info(l, "baris tabel"):
            if {"NOMOR", "JUDUL GAMBAR"} <= set(i["kepala"]): b = dict(zip(i["kepala"], i["isi"])); D[b["NOMOR"]] = (l.no, b)
    if not D: return [("semua", "daftar_gambar", "belum ada lembar daftar gambar")] if lengkap else []
    di = next(iter(D.values()))[0]; R += [(di, "daftar_gambar", "%s %s belum ada di daftar" % (n, l.judul)) for n, l in punya.items() if n not in D]
    for n, (q, b) in D.items():
        l = punya.get(n)
        if not l: R += [] if n in (ada or ()) else [(q, "daftar_gambar", "%s ada di daftar, lembarnya tidak ada" % n)]; continue
        for k, v in (("JUDUL GAMBAR", l.judul), ("SKALA", l.skala), ("REV", l.kop["rev"])):
            if k in b and b[k] != " ".join(str(v).split()): R.append((q, "daftar_gambar", "%s: %s di daftar %s, di lembarnya %s" % (n, k.lower(), b[k], v)))
    return R


def jenis_lembar(LL, lengkap=False):
    """tiap lembar harus masuk kelompok checklist. "detail" doang tidak cukup buat set penuh, nanti checklistnya kelewat"""
    B = {g["id"] for g in CEKLIS["kelompok"]} - {"semua", "silang"}; R = []
    for l in LL:
        J = set(jenis(l)); asing = J - B - {"detail"}
        if asing: R.append((l.no, "jenis_lembar", "jenis %s tidak ada di checklist" % ", ".join(sorted(asing))))
        elif lengkap and not J & B: R.append((l.no, "jenis_lembar", "jenisnya cuma \"detail\", tulis juga kelompoknya, misalnya detail+talang"))
    if lengkap: R += [("semua", "jenis_lembar", "%s cuma punya lembar detail, lembar induknya belum ada" % k) for k in ("denah", "atap", "potongan", "toilet", "tangga", "str_denah") if any(k in jenis(l) for l in LL) and not any(k in utama(l) for l in LL)]
    return R


def periksa(LL, ada=None, kusen=None, lengkap=False, beda=None):
    """pintu 1. Keluarannya daftar pelanggaran. Kosong = lulus"""
    return [(l.no, n, p) for l in LL for n, f in ATURAN.items() for p in f(l)] + jenis_lembar(LL, lengkap) + rujukan(LL, ada, lengkap) + kode_di_jadwal(LL, kusen) + kode_tabel(LL, lengkap) + kode_ganda(LL) + spek(LL, beda) + daftar_gambar(LL, ada, lengkap)


# ------------------------------------------------------------------ pintu 2: nilai manusia
TANYA = {"paham": ["Dilihat 5 detik dari jarak 1 meter, langsung kebaca ini gambar apa dan bagian mana yang penting?", "Yang dijelasin paling tebal, latarnya pucat, dan tidak ada yang numpuk?", "Tidak ada benda atau garis yang bikin nanya \"ini apa?\"", "Ukuran, level, dan bahan yang dibutuhin tukang ada di sini, tanpa ngitung dan tanpa nyari?", "Ketahuan letaknya di rumah dan lembar mana sambungannya?"],
         "teknis": ["Bisa dibangun persis begini, urutan kerjanya masuk akal, dan tiap benda nempel ke sesuatu?", "Beton, besi, dinding, dan lapisannya nyambung bener?", "Air selalu punya jalan keluar, yang basah ada kedap airnya?", "Ukuran produk dan bahannya sesuai yang dijual?", "Angkanya sama dengan lembar lain, model, dan RAB?"]}
sidik = lambda l: hashlib.sha1(l.svg().encode("utf-8")).hexdigest()[:12]


def cek_nilai(LL, folder, lengkap=False):
    """nilai.json: {nomor: {"sidik": ..., "oleh": "...", "paham": [5 angka 0-2], "teknis": [5 angka 0-2], "alasan": "..."}}. 0 tidak, 1 sebagian, 2 ya.
    alasan: apa yang kelihatan di gambarnya, termasuk kenapa ada yang tidak penuh. Wajib di semua lembar, biar tidak ada nilai asal kasih.
    oleh: "penggambar", atau siapa yang menilai. Set penuh harus dinilai yang tidak ikut menggambar, karena penggambar tidak bisa lihat apa yang tidak jelas"""
    N = _baca(folder, "nilai.json"); R = []
    for l in LL:
        n = N.get(l.no)
        if not n: R.append((l.no, "nilai", "belum dilihat dan dinilai. Sidiknya %s" % sidik(l))); continue
        if n.get("sidik") != sidik(l): R.append((l.no, "nilai", "gambarnya berubah sejak dinilai, lihat dan nilai lagi. Sidiknya %s" % sidik(l))); continue
        for k in TANYA:
            v = n.get(k, [])
            if len(v) != 5 or any(q not in (0, 1, 2) for q in v): R.append((l.no, "nilai", "nilai %s harus lima angka 0, 1, atau 2" % k))
            elif sum(v) < 8: R.append((l.no, "nilai", "%s cuma %d dari 10: %s" % (k, sum(v), " ".join(TANYA[k][i] for i, q in enumerate(v) if q < 2))))
            elif 0 in v: R.append((l.no, "nilai", "%s ada yang nol: %s" % (k, " ".join(TANYA[k][i] for i, q in enumerate(v) if q == 0))))
        if not n.get("oleh"): R.append((l.no, "nilai", "belum ditulis siapa yang menilai, isi \"oleh\""))
        elif lengkap and re.search("penggambar", n["oleh"], re.I): R.append((l.no, "nilai", "dinilai penggambarnya sendiri. Set buat lapangan dinilai orang atau sesi lain yang cuma dikasih gambarnya"))
        if len(n.get("alasan") or "") < 30: R.append((l.no, "nilai", "alasannya belum ditulis: apa yang kelihatan, dan kenapa ada yang tidak penuh"))
    return R


# ------------------------------------------------------------------ pintu 3: centang
def kelompok(LL, lengkap=False):
    """kelompok checklist yang berlaku: yang punya lembar, ditambah semua, mep, dan silang"""
    return {"semua"} | {j for l in LL for j in jenis(l)} | ({"mep"} if any(set(jenis(l)) & set(MEP) for l in LL) else set()) | ({"silang"} if lengkap else set())


def butir(LL, lengkap=False):
    """butir checklist yang berlaku buat set ini"""
    K = kelompok(LL, lengkap); return [(g, b) for g in CEKLIS["kelompok"] if g["id"] in K for b in g["butir"]]


def cek_centang(LL, folder, lengkap=False, ada=None):
    """centang.json: {"DN04": "ya, AR-0201 dan AR-0202", "DN17": "tidak ada: rumahnya tanpa rooftop", "SR05": "nanti: ikut kiriman struktur"}. Yang dicek mesin tidak perlu ditulis.
    "tidak ada" = barangnya memang tidak ada di rumah ini. "nanti" = ada tapi belum digambar, cuma boleh di kiriman sebagian. Set penuh tidak boleh punya utang.
    Lembar yang disebut harus beneran ada, dan jenisnya harus kelompok butir itu. Set penuh: kelompok tanpa lembar ditulis {"luar": "tidak ada: ..."}"""
    C = _baca(folder, "centang.json"); R = []; N = {l.no: set(jenis(l)) for l in LL}; K = kelompok(LL, lengkap)
    if lengkap: R += [("semua", "centang", "belum ada lembar %s. Gambar, atau tulis di centang.json {\"%s\": \"tidak ada: <alasan>\"}" % (g["judul"], g["id"])) for g in CEKLIS["kelompok"] if g["id"] not in K and not re.match(r"tidak ada: .{6,}", str(C.get(g["id"], "")))]
    for g, b in butir(LL, lengkap):
        if b.get("otomatis"): continue
        c = str(C.get(b["id"], "")).strip(); L_ = re.findall(r"[A-Z]{2}-?\d{3,4}[A-Z]?", c)
        if not c: R.append(("semua", "centang", "%s belum dijawab: %s" % (b["id"], b["teks"])))
        elif re.match(r"nanti: .{6,}", c):
            if lengkap: R.append(("semua", "centang", "%s masih utang (%s): %s" % (b["id"], c, b["teks"])))
        elif re.match(r"tidak ada: *(belum|nanti|tidak sempat|kelewat)", c): R.append(("semua", "centang", "%s belum digambar, bukan tidak ada. Tulis \"nanti: <alasan>\"" % b["id"]))
        elif not re.match(r"ya, (semua lembar|.*[A-Z]{2}-?\d)|tidak ada: .{6,}", c): R.append(("semua", "centang", "%s jawabannya harus \"ya, <nomor lembar>\", \"tidak ada: <alasan>\", atau \"nanti: <alasan>\"" % b["id"]))
        elif c.startswith("ya"):
            hilang = [n for n in L_ if n not in N and n not in (ada or ())]; salah = [n for n in L_ if n in N and g["id"] not in ("semua", "mep", "silang") and g["id"] not in N[n]]
            if hilang: R.append(("semua", "centang", "%s nyebut %s, lembarnya tidak ada" % (b["id"], ", ".join(hilang))))
            if salah and len(salah) == len(L_): R.append(("semua", "centang", "%s nyebut %s, jenis lembarnya bukan %s" % (b["id"], ", ".join(salah), g["id"])))
    return R


def gerbang(LL, folder, ada=None, kusen=None, lengkap=False):
    """tiga pintu sekaligus. Lulus = kembali baris laporan. Gagal = BelumLulus dengan semua yang harus dibenerin"""
    R = periksa(LL, ada, kusen, lengkap, _baca(folder, "centang.json").get("beda")) + cek_nilai(LL, folder, lengkap) + cek_centang(LL, folder, lengkap, ada)
    if R: raise BelumLulus("\n".join(["%d hal belum lulus:" % len(R)] + ["  %-9s %-15s %s" % r for r in R]))
    n = butir(LL, lengkap); C, N = _baca(folder, "centang.json"), _baca(folder, "nilai.json"); s = sum("penggambar" in N[l.no]["oleh"].lower() for l in LL); u = [b["id"] for _, b in n if str(C.get(b["id"], "")).startswith("nanti")]
    return "%d lembar lulus: %d aturan mesin, %d butir checklist (%d dicek mesin), nilai minimal 8 dari 10%s%s" % (len(LL), len(ATURAN) + 6, len(n), sum(1 for _, b in n if b.get("otomatis")), ". %d lembar masih dinilai penggambarnya sendiri" % s if s else "", ". Belum digambar: " + ", ".join(u) if u else "")


# ------------------------------------------------------------------ perintah
def _utama(a):
    G_ = {g["id"]: g for g in CEKLIS["kelompok"]}; pilih = [q for q in a[1:] if q in G_]; asing = [q for q in a[1:] if q not in G_ and not os.path.isdir(q)]
    if asing or not a or a[0] not in ("ceklis", "pertanyaan", "kosong") or a[0] == "kosong" and not (len(a) > 1 and os.path.isdir(a[1])):
        return "periksa.py ceklis [kelompok ...]            isi wajib tiap jenis lembar\nperiksa.py pertanyaan                       sepuluh pertanyaan buat yang menilai\nperiksa.py kosong <folder> [kelompok ...]   centang.json kosong buat proyek baru\nkelompok: " + " ".join(G_) + ("\ntidak kenal: " + " ".join(asing) if asing else "")
    if a[0] == "pertanyaan": return "\n".join(["Nilai tiap pertanyaan: 0 tidak, 1 sebagian, 2 ya. Lihat gambarnya dulu, baru jawab."] + ["%s %d. %s" % (k, i + 1, t) for k, T in TANYA.items() for i, t in enumerate(T)])
    K = [G_[q] for q in dict.fromkeys(["semua"] + pilih)] if pilih else list(G_.values())
    if a[0] == "ceklis": return "\n".join(q for g in K for q in ["", "%s (%s)" % (g["judul"], g["id"])] + ["  %-5s %s%s" % (b["id"], b["teks"], "  [dicek mesin]" if b.get("otomatis") else "") for b in g["butir"]])
    f = os.path.join(a[1], "centang.json")
    if os.path.exists(f): return "%s sudah ada, tidak ditimpa" % f
    with open(f, "w", encoding="utf-8") as h: json.dump({b["id"]: "" for g in K for b in g["butir"] if not b.get("otomatis")}, h, ensure_ascii=False, indent=2)
    return "%s: %d butir harus dijawab" % (f, sum(1 for g in K for b in g["butir"] if not b.get("otomatis")))


if __name__ == "__main__": print(_utama(sys.argv[1:]))
