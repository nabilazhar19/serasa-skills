#!/usr/bin/env python3
"""simbol.py: pustaka simbol gambar kerja Serasa. Satu benda satu cara gambar, dipakai di semua proyek.

v selalu Pandang (denah y ke bawah, potongan z ke atas). Ukuran mm asli. Benda yang ditempel ke dinding pakai v.letak(x, y, hadap).
Jangan menggambar ulang pintu, jendela, sanitair, atau tanda di lembar proyek: tambah atau benerin di sini, supaya semua lembar ikut.
"""
import math
from kertas import G, H, W, Pandang, acak, anyam, arsir, batas, dalam, gabung, geser, halus, kena_kotak, lebar, luas, pinggir, potong_ruas, tebar, terdekat

HADAP = {"bawah": (0, 1), "atas": (0, -1), "kanan": (1, 0), "kiri": (-1, 0)}
kotak4 = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def tebal_potong(v): return G["potong"] if v.skala <= 50 else G["potong_kecil"]          # 1:75 ke atas dikecilin supaya garis plester tetap kebaca


def kepala_panah(K, x, y, a, h=1.6, c="#000", isi=True, w=.13):
    """ujung panah di kertas, a = arah radian"""
    p = [(x - h * math.cos(a - .3), y - h * math.sin(a - .3)), (x, y), (x - h * math.cos(a + .3), y - h * math.sin(a + .3))]
    K.poli(p, None if isi else w, c, c if isi else None, isi)


# ================================================================== DENAH: dinding, kolom, bukaan
def lubang(b):
    """kotak lubang satu bukaan. b: sumbu h/v, c garis tengah dinding, t tebal, dari, sampai"""
    t = b["t"] / 2 + 1
    return kotak4(b["dari"], b["c"] - t, b["sampai"], b["c"] + t) if b["sumbu"] == "h" else kotak4(b["c"] - t, b["dari"], b["c"] + t, b["sampai"])


def dinding_denah(v, dinding, kolom, bukaan, batas_gambar=None, polos=()):
    """garis luar tebal, garis plester kelihatan, inti diarsir per bahan, kolom abu penuh. Dinding yang ketemu nyambung tanpa garis di tengah.
    dinding: {kotak | poli, bahan, plester}. kolom: {kotak | poli, kode}. bukaan dibolongi dulu, jadi tidak ada garis dinding yang nyebrang pintu.
    polos: [(x0, y0, x1, y1)] jalur setebal plester yang tidak diplester, misalnya muka luar yang menempel rumah sebelah. Garis luarnya pindah ke muka bata."""
    bentuk = lambda d: kotak4(*d["kotak"]) if "kotak" in d else [tuple(p) for p in d["poli"]]; K = v.K; w = tebal_potong(v)
    kol = [bentuk(k) for k in kolom]; bol = [lubang(b) for b in bukaan]; D = gabung([bentuk(d) for d in dinding], bol); U = gabung([D] + kol) if kol else D
    with K.lapis("GARIS POTONG"), K.tag("dinding"):
        for bahan in dict.fromkeys(d.get("bahan", "hebel") for d in dinding):
            punya = [bentuk(d) for d in dinding if d.get("bahan", "hebel") == bahan]; ps = next((d.get("plester", 25) for d in dinding if d.get("bahan", "hebel") == bahan), 25); lain = [bentuk(d) for d in dinding if d.get("bahan", "hebel") != bahan]
            if bahan == "beton": v.bidang(gabung(punya, bol + kol), W["beton"]); continue
            inti = gabung(punya, bol + kol + lain + (pinggir(U, ps) if ps else []))
            if inti: arsir_bahan(v, inti, bahan); v.bidang(inti, None, G["bantu"])
        v.bidang(gabung([gabung([D], [kotak4(*p) for p in polos])] + kol) if polos else U, None, w)
    with K.lapis("GARIS POTONG"):
        for k, d in zip(kol, kolom):
            with K.tag("kolom:" + d.get("kode", "")): v.poli(k, w, isi=W["beton"])
            K.catat("kolom", kode=d.get("kode", ""), kotak=batas([v.P(k)]), kode_ada=False)
    return D


def kode_kolom(v, kolom):
    """kode tiap kolom ditulis di dalam kolomnya, di bagian yang paling jauh dari silang as. Dipanggil sesudah as_grid.
    Kolom yang kekecilan di kertas dikasih di=(dx, dy): letak tulisannya, mm kertas dari tengah kolom"""
    K = v.K; h = H["kecil"]
    for d in kolom:
        x0, y0, x1, y1 = batas([v.P(kotak4(*d["kotak"]) if "kotak" in d else d["poli"])]); mx, my = (x0 + x1) / 2, (y0 + y1) / 2; w = lebar(d["kode"], h); bx, by = (x1 - x0) / 2, (y1 - y0) / 2
        if "di" in d: a, b, isi = mx + d["di"][0], my + d["di"][1], "#fff"
        else:
            gx, gy = max(bx - w / 2 - .45, 0), max(by - h / 2 - .55, 0); sx = min(K.asx, key=lambda q: abs(q - mx)) if K.asx else mx; sy = min(K.asy, key=lambda q: abs(q - my)) if K.asy else my
            if bx < w / 2 or by < h / 2: raise ValueError("kolom %s kekecilan buat kodenya, kasih di=(dx, dy)" % d["kode"])
            a, b = max(((mx + p * gx, my + q * gy) for p in (0, -1, 1) for q in (0, -1, 1)), key=lambda q: math.hypot(q[0] - sx, q[1] - sy) - .01 * math.hypot(q[0] - mx, q[1] - my)); isi = W["beton"]
        with K.lapis("NOTASI"), K.tag("kode kolom"): K.kotak(a - w / 2 - .2, b - h / 2 - .3, a + w / 2 + .2, b + h / 2 + .3, None, isi=isi)
        with K.lapis("TEKS"), K.tag("kode kolom"): K.teks(d["kode"], a, b, h, "cc", b=True)
        for i in K.info:
            if i["jenis"] == "kolom" and i["kode"] == d["kode"] and math.dist(i["kotak"][:2], (x0, y0)) < .05: i["kode_ada"] = True


def arsir_bahan(v, loops, bahan):
    """arsir potongan per bahan, jaraknya mm kertas"""
    K = v.K
    if bahan in ("hebel", "bata ringan"): v.arsir(loops, 45, .85 if v.skala >= 40 else 1.5)
    elif bahan == "bata": v.arsir(loops, 45, .85); v.arsir(loops, 45, .85, mulai=.3)
    elif bahan == "batu kali":
        L = [v.P(l) for l in loops]; x0, y0, x1, y1 = batas(L); g = []
        for j in range(int(y0 / 1.9) - 1, int(y1 / 1.9) + 2):
            for i in range(int(x0 / 2.6) - 1, int(x1 / 2.6) + 2):
                cx, cy = (i + .5 * (j % 2)) * 2.6, j * 1.9; p = [(cx + 1.15 * math.cos(q * math.pi / 3.5) * (.8 + .3 * acak(i, j, q)), cy + .82 * math.sin(q * math.pi / 3.5) * (.8 + .3 * acak(i, j, q + 9))) for q in range(7)]
                for a, b in zip(p, p[1:] + p[:1]): g += [(*s, *t) for s, t in potong_ruas(L, a, b)]
        K.banyak(g, G["bantu"], "#444")
    elif bahan == "roster": v.arsir(loops, 90, 1.6); v.arsir(loops, 0, 1.6)
    elif bahan in ("grc", "gypsum", "papan"): pass
    elif bahan == "kayu": v.arsir(loops, 30, .55)
    elif bahan == "tanah": K.banyak(anyam([v.P(l) for l in loops]), G["arsir"], W["garis_tanah"])
    elif bahan == "pasir": K.titik(tebar([v.P(l) for l in loops], .62), .1, "#a08f62")
    elif bahan in ("screed", "plur"): K.titik(tebar([v.P(l) for l in loops], .8), .08, "#8a8a8a")
    elif bahan == "kaca": v.arsir(loops, 60, 1.3, c=W["garis_kaca"])
    else: raise ValueError("arsir bahan %s belum ada di pustaka" % bahan)


def lokal_bukaan(v, b, engsel="awal", buka=None):
    """papan setempat: x dari engsel ke arah kunci, y ke arah buka"""
    h = b["sumbu"] == "h"; L = b["sampai"] - b["dari"]; s = b["dari"] if engsel == "awal" else b["sampai"]; arah = 1 if engsel == "awal" else -1
    buka = buka or ("bawah" if h else "kanan"); x, y = (s, b["c"]) if h else (b["c"], s); d = (arah, 0) if h else (0, arah); a = math.radians({"bawah": 0, "kanan": 90, "atas": 180, "kiri": 270}[buka])
    return v.letak(x, y, buka, cermin=d[0] * math.cos(a) - d[1] * math.sin(a) < 0), L, b["t"]


def bukaan_denah(v, b):
    """pintu atau jendela sesuai jenisnya. Pintu: lubangnya kosong, tidak ada garis penutup"""
    K = v.K; j = b["jenis"]; p, L, t = lokal_bukaan(v, b, b.get("engsel", "awal"), b.get("buka")); ks = b.get("kusen", 40); wk = G["kusen"]; pintu = j.startswith("pintu"); f = b.get("lebar_kusen", min(t, 100 if not pintu else t))
    with K.lapis("GARIS POTONG"), K.tag(("pintu:" if pintu else "jendela:") + b.get("kode", "")):
        if not pintu:                                        # bibir ambang kelihatan di dua muka dinding
            for y in (-t / 2, t / 2): p.garis(0, y, L, y, G["lihat"])
        for x0 in (0, L - ks) if ks else (): p.kotak(x0, -f / 2, x0 + ks, f / 2, wk, isi="#fff")
        if j == "pintu": _daun(p, ks, t / 2, L - 2 * ks, b.get("tebal_daun", 40), b.get("sudut", 90))      # sudut = daun berhenti di penahannya
        elif j == "pintu ganda":
            m = (L - 2 * ks) / 2; _daun(p, ks, t / 2, m, 40); q, _, _ = lokal_bukaan(v, b, "akhir" if b.get("engsel", "awal") == "awal" else "awal", b.get("buka")); _daun(q, ks, t / 2, m, 40)
        elif j in ("geser", "pintu geser"):
            n = b.get("daun", 2); m = (L - 2 * ks); o = 50; d = (m + (n - 1) * o) / n; g = min(36, (f - 20) / n)
            rel = b.get("rel", range(n)); g = min(36, (f - 20) / (max(rel) + 1))      # rel = daun ke-i jalan di rel nomor berapa, bawaannya satu daun satu rel
            for i in range(n): x = ks + i * (d - o); y = (rel[i] - max(rel) / 2) * g; _panel(p, x, y, d, 22)
            if j == "pintu geser": p.K.catat("arah geser", kode=b.get("kode", ""))
        elif j in ("mati", "jungkit", "ayun"):
            n = b.get("daun", 1); d = (L - 2 * ks) / n
            for i in range(n):
                _panel(p, ks + i * d, 0, d, 24)
                if j == "ayun": p.busur(ks + i * d, 12, d, 0, 45, G["bantu"], pola="halus")
        elif j == "lipat":
            n = b.get("daun", 4); d = (L - 2 * ks) / n
            for i in range(n): a, e = ks + i * d, ks + (i + 1) * d; y0, y1 = (0, d * .5) if i % 2 == 0 else (d * .5, 0); p.garis(a, y0, e, y1, G["kusen"])
        elif j == "pintu lipat":                             # digambar kebuka: daunnya numpuk di sisi engsel, lubangnya kosong, relnya garis titik
            # pisah = jumlah daun yang kebuka ke ujung seberang engsel (bawaannya 0, semua ke satu sisi); kalau cuma satu, dia daun ayun. tiang = lebar tiang di sisi engsel yang ikut kehitung di lubang
            n = b.get("daun", 4); s = b.get("pisah", 0); m = b.get("tiang", 0); d = (L - 2 * ks - m) / n; g = b.get("jarak_lipat", 58); td = b.get("tebal_daun", 36)
            def tumpuk(p, x0, banyak):
                for i in range(banyak):
                    a, e = x0 + i * g, x0 + (i + 1) * g; y0, y1 = (0, d) if i % 2 == 0 else (d, 0); r = math.hypot(e - a, y1 - y0); nx, ny = -(y1 - y0) / r * td / 2, (e - a) / r * td / 2
                    p.poli([(a + nx, y0 + ny), (e + nx, y1 + ny), (e - nx, y1 - ny), (a - nx, y0 - ny)], G["sedang"], isi="#fff")
            if m: p.kotak(ks, -t / 2, ks + m, t / 2, wk, isi="#fff")
            tumpuk(p, ks + m + 12, n - s); p.garis(ks + m + 20 + (n - s) * g, 0, L - ks - s * d, 0, G["bantu"], pola="halus")
            if s:
                q = lokal_bukaan(v, b, "akhir" if b.get("engsel", "awal") == "awal" else "awal", b.get("buka"))[0]
                if s == 1: _daun(q, ks + 12, t / 2, d, td)
                else: tumpuk(q, ks + 12, s)
        elif j == "campur":                                  # satu kusen beberapa kaca. panel = [(jenis, lebar)] dari engsel ke kunci: geser, mati, kaca (tanpa rangka), tiang
            A_ = b["panel"]; kali = (L - 2 * ks) / sum(q for _, q in A_); x = ks
            for jj, q in A_:
                q *= kali
                if jj == "tiang": p.kotak(x, -f / 2, x + q, f / 2, wk, isi="#fff")
                elif jj == "kaca": p.kotak(x, -7, x + q, 7, G["lihat"], isi="#dcecf5")
                else: _panel(p, x, {"geser": 16, "mati": -16 if any(k == "geser" for k, _ in A_) else 0}[jj], q, 22)
                x += q
        elif j == "pintu pivot":
            r = L - 2 * ks; q = r * .15; p.kotak(ks + q - 20, -q, ks + q + 20, r - q, wk, isi="#fff"); p.busur(ks + q, 0, r - q, 90, 0, G["bantu"]); p.busur(ks + q, 0, q, 270, 180, G["bantu"])
        else: raise ValueError("jenis bukaan %s belum ada di pustaka" % j)
    K.catat("bukaan", kode=b.get("kode", ""), pintu=pintu, lubang=v.P(lubang(b)), boven=b.get("ambang", 0) > 1200, ambang=b.get("ambang"), kode_ada=False, sisi=b.get("sisi", 1))      # sisi 2 = kaki kedua jendela sudut, satu unit sama sisi 1


def _daun(p, ks, y, r, t, sudut=90):
    """daun pintu waktu terbuka, diputar di sudut engselnya. Bawaannya 90 derajat"""
    c, s = (0, 1) if sudut == 90 else (math.cos(math.radians(sudut)), math.sin(math.radians(sudut))); T = lambda a, b: (ks + a * c + b * s, y + a * s - b * c)
    p.busur(ks, y, r, sudut, 0, G["bantu"])
    if sudut == 90: p.kotak(ks, y, ks + t, y + r, G["kusen"], isi="#fff")
    else: p.poli([T(0, 0), T(r, 0), T(r, t), T(0, t)], G["kusen"], isi="#fff")
    for b in (-22, t + 22): p.bulat(*T(r - 75, b), 14, G["bantu"])


def _panel(p, x, y, d, t):
    p.kotak(x, y - t / 2, x + d, y + t / 2, G["lihat"], isi="#fff"); p.garis(x + 45, y, x + d - 45, y, G["bantu"])
    for a in (x, x + d - 45): p.kotak(a, y - t / 2, a + 45, y + t / 2, G["sedang"], isi="#777")


def kode_kusen(v, x, y, kode, ket=None, untuk=None, dx=0, dy=0):
    """lingkaran kode seragam. ket buat boven: tinggi ambangnya. Boleh dua baris: ("SISI", "SAMPING")"""
    K = v.K; a, b = v.T(x, y); a += dx; b += dy; r = 2.9 if len(kode) < 4 else 3.3
    with K.lapis("NOTASI"), K.tag("kode:" + kode):
        K.bulat(a, b, r, G["sedang"], isi="#fff"); K.teks(kode, a, b, 1.7 if len(kode) < 4 else H["kecil"], "cc", b=True)
        for i, q in enumerate([ket] if isinstance(ket, str) else ket or ()): K.teks(q, a, b + r + 1.5 + i * 2.5, H["kecil"], "cc", latar=True)
    for i in K.info:
        if i["jenis"] == "bukaan" and i["kode"] == kode: i["kode_ada"] = True; i["ket"] = (ket if isinstance(ket, str) else " ".join(ket or ())) or i.get("ket")


# ================================================================== DENAH: ruang, void, shaft, undakan
def ruang(v, x, y, nama, ffl=None, sfl=None, lantai=None, plafon=None, dx=0, dy=0, kecil=False):
    """nama ruang + dua level: jadi (FFL) dan beton (SFL), plus kode bahan lantai"""
    K = v.K; a, b = v.T(x, y); a += dx; b += dy; hn = H["ruang"] if not kecil else H["label"]; hl = H["ukuran"] if not kecil else H["kecil"]; w = max(lebar("FFL +0.000", hl) + 2.2, 15 if not kecil else 12); t = hl * 1.62; n = nama.split("\n")
    with K.lapis("TEKS"), K.tag("ruang:" + nama.replace("\n", " ")):
        for i, s in enumerate(n): K.teks(s, a, b - 1.1 - hn / 2 - (len(n) - 1 - i) * hn * 1.45, hn, "cc", b=True, latar=True)
        if ffl is not None:
            K.kotak(a - w / 2, b, a + w / 2, b + (2 if sfl is not None else 1) * t, G["bantu"], isi="#fff"); K.teks("FFL " + level(ffl), a, b + t / 2, hl, "cc")
            if sfl is not None: K.garis(a - w / 2, b + t, a + w / 2, b + t, G["bantu"]); K.teks("SFL " + level(sfl), a, b + 1.5 * t, hl, "cc", c="#555")
        if lantai:
            hx, hy, r = a + w / 2 + 3.1, b + t, 2.6
            K.poli([(hx + r * math.cos(math.radians(q)), hy + r * math.sin(math.radians(q))) for q in range(30, 390, 60)], G["sedang"], isi="#fff"); K.teks(lantai, hx, hy, 1.6, "cc")
        if plafon: K.teks("CH " + level(plafon), a, b + (2.6 if sfl is not None else 1.6) * t, hl, "cc", latar=True)
    K.catat("ruang", nama=nama.replace("\n", " "), ffl=ffl, sfl=sfl, kode=lantai, x=a, y=b)


def kode_bahan(K, x, y, kode, ke="kanan", r=2.6):
    """kode bahan finishing di kertas. Bentuknya ikut huruf depannya: F lantai segi enam, C plafon lingkaran, R atap kotak, W dan KD dinding segitiga.
    Dinding: (x, y) = titik di muka dinding yang dimaksud, segitiganya di luar dan ujungnya nempel ke situ. ke = arah nunjuknya di kertas"""
    j = kode[0] if kode[:2] != "KD" else "W"; q = lambda n, mulai, k=1.0: [(x + k * r * math.cos(math.radians(mulai + i * 360 / n)), y + k * r * math.sin(math.radians(mulai + i * 360 / n))) for i in range(n)]
    with K.lapis("NOTASI"), K.tag("kode bahan:" + kode):
        if j == "F": K.poli(q(6, 30), G["sedang"], isi="#fff")
        elif j == "C": K.bulat(x, y, r, G["sedang"], isi="#fff")
        elif j == "R": K.kotak(x - r, y - r * .8, x + r, y + r * .8, G["sedang"], isi="#fff")
        elif j == "W":
            dx, dy = HADAP[ke]; t = r * 2.1; n = (-dy, dx); K.poli([(x, y), (x - dx * t + n[0] * r * 1.15, y - dy * t + n[1] * r * 1.15), (x - dx * t - n[0] * r * 1.15, y - dy * t - n[1] * r * 1.15)], G["sedang"], isi="#fff"); x, y = x - dx * t * 1.02 - (abs(dx) and dx * 2.4), y - dy * t * 1.02 - dy * 1.6
        else: raise ValueError("kode bahan %s harus mulai dengan F, C, R, W, atau KD" % kode)
        K.teks(kode, x, y, H["kecil"], "cc", b=j == "W")


def level(m): return m if isinstance(m, str) else ("±0.000" if abs(m) < .0005 else "%+.3f" % m)


def void(v, x0, y0, x1, y1, ket=None):
    """silang putus-putus dari sudut ke sudut, tulisan VOID persis di tengah"""
    K = v.K; (a, b), (c, d) = v.T(x0, y0), v.T(x1, y1); cx, cy = (a + c) / 2, (b + d) / 2; h = H["ruang"] if min(abs(c - a), abs(d - b)) > 14 else H["label"]
    with K.lapis("NOTASI"), K.tag("void"):
        K.garis(a, b, c, d, G["lihat"], "#222", "putus"); K.garis(a, d, c, b, G["lihat"], "#222", "putus")
        t = abs(c - a) < lebar("VOID", h) + 2; K.kotak(*( (cx - h, cy - lebar("VOID", h) / 2 - 1, cx + h, cy + lebar("VOID", h) / 2 + 1) if t else (cx - max(lebar("VOID", h), lebar(ket or "", H["label"])) / 2 - 1, cy - h * .95, cx + max(lebar("VOID", h), lebar(ket or "", H["label"])) / 2 + 1, cy + (h * .95 if not ket else h * .6 + 3.6))), isi="#fff")
        K.teks("VOID", cx, cy, h, "cc", b=True, rot=90 if t else 0)
        if ket and not t: K.teks(ket, cx, cy + h / 2 + 2.2, H["label"], "cc")
    K.catat("void", kotak=(min(a, c), min(b, d), max(a, c), max(b, d)), teks=(cx, cy))


def shaft(v, x0, y0, x1, y1, pipa=(), nama="SHAFT", tunjuk_ke=None, boks=False):
    """silang penuh, nama, dan pipanya kelihatan sesuai warna sistem. pipa: (x, y, diameter, sistem). Kotak kecil: namanya ditunjuk ke tunjuk_ke (kertas)"""
    K = v.K; (a, b), (c, d) = v.T(x0, y0), v.T(x1, y1); cx, cy = (a + c) / 2, (b + d) / 2; h = H["kecil"]
    with K.lapis("NOTASI"), K.tag("shaft"):
        if boks: K.kotak(a, b, c, d, G["kusen"], isi="#fff")
        K.garis(a, b, c, d, G["lihat"]); K.garis(a, d, c, b, G["lihat"])
    with K.lapis("PIPA"), K.tag("shaft"):
        for x, y, dia, s in pipa: v.bulat(x, y, dia / 2, G["lihat"], c=W[s], isi="#fff")
    with K.lapis("TEKS"), K.tag("shaft"):
        if max(abs(c - a), abs(d - b)) < lebar(nama, h) + 3: tunjuk(K, cx, cy, *(tunjuk_ke or (cx + 6, cy - 4)), nama, sisi="kiri" if tunjuk_ke and tunjuk_ke[0] < cx else "kanan", h=h)
        elif abs(c - a) < lebar(nama, h) + 1.5: K.teks(nama, cx, cy, h, "cc", b=True, rot=90, latar=True)
        else: K.teks(nama, cx, cy, h, "cc", b=True, latar=True)
    K.catat("shaft", kotak=(min(a, c), min(b, d), max(a, c), max(b, d)), pipa=len(pipa), nama=nama)


def undakan(v, x, y, mm, turun="atas", garis=None, angka="kanan", antara=None):
    """tanda beda tinggi lantai: sisi tinggi, turunannya, sisi rendah, plus angkanya. turun = arah kertas yang lebih rendah.
    Lantai yang rendah selalu digambar lebih ke bawah (atau lebih ke kanan) di kertas dan arsir tanahnya di bawah garis, jadi kebaca seperti potongan, bukan terbalik.
    garis (x0, y0, x1, y1) = tepi undakan. Di bukaan pintu jangan dikasih garis, tandanya aja, supaya bukaannya kebaca kosong.
    antara = dua level ruang (m) yang disambung, dipakai kalau lantainya miring sehingga angka di titik itu beda dari selisih levelnya"""
    K = v.K
    if garis:
        with K.lapis("LANTAI"), K.tag("undakan"): v.garis(*garis, G["bantu"])
    X, Y = v.T(x, y); a, k = {"atas": (0, 1), "kanan": (90, 1), "bawah": (0, -1), "kiri": (90, -1)}[turun]; q = (lambda u, w: (X + u, Y + w * k)) if a == 0 else (lambda u, w: (X - w * k, Y + u))
    with K.lapis("NOTASI"), K.tag("undakan"):
        K.poli([q(-1.2, 3.7), q(1.8, 3.7), q(1.8, -3.7), q(-1.2, -3.7)], None, isi="#fff"); K.poli([q(-1, 3.4), q(-1, 0), q(.8, 0), q(.8, -3.4)], G["kusen"], tutup=False)
        K.banyak([(*q(-1, 3.2 - i * .85), *q(-.2, 3.6 - i * .85)) for i in range(4)] + [(*q(.8, -.4 - i * .85), *q(1.6, 0 - i * .85)) for i in range(4)], G["bantu"])
        t = "-%d" % mm; w = lebar(t, H["ukuran"]) / 2; u = (2.1 + w if angka == "kanan" else -2.2 - w); K.teks(t, X + u if a == 0 else X, Y + (-1.6 if turun == "atas" else 1.6) if a == 0 else Y + (u if angka else 0), H["ukuran"], "cc", b=True, latar=True)
    K.catat("undakan", mm=mm, x=X, y=Y, **({"antara": [round(q * 1000) for q in sorted(antara)]} if antara else {}))


def miring(v, x0, y0, x1, y1, t="1%", c="#000", pangkal=False):
    """arah miring lantai ke floor drain. Angkanya di samping tengah garis, atau di pangkalnya kalau sampingnya sempit"""
    K = v.K; (a, b), (e, f) = v.T(x0, y0), v.T(x1, y1); q = math.atan2(f - b, e - a)
    with K.lapis("NOTASI"), K.tag("miring"):
        K.garis(a, b, e, f, G["bantu"], c); kepala_panah(K, e, f, q, 1.7, c)
        if t:                                                             # cukup jauh supaya latarnya tidak mutusin garisnya sendiri
            w, h = lebar(t, H["kecil"]) / 2, H["kecil"] / 2; sn, cs = math.sin(q), math.cos(q); d = w * abs(cs) + h * abs(sn) + .8 if pangkal else w * abs(sn) + h * abs(cs) + .8; s = 1 if cs <= 0 else -1
            K.teks(t, *((a - d * cs, b - d * sn) if pangkal else ((a + e) / 2 - s * d * sn, (b + f) / 2 + s * d * cs)), H["kecil"], "cc", latar=True)


def arah_air(v, x0, y0, x1, y1, t=None, c=None, samping=False):
    """panah arah air di bidang atap, talang, dan skylight: garis berombak dengan kepala panah. t = kemiringan, samping = angkanya di sisi atas tengah panah"""
    K = v.K; c = c or W["arah_air"]; (a, b), (e, f) = v.T(x0, y0), v.T(x1, y1); L = math.hypot(e - a, f - b); q = math.atan2(f - b, e - a); ux, uy = math.cos(q), math.sin(q); n = max(12, int(L * 3)); g = L - 2.4
    with K.lapis("NOTASI"), K.tag("arah air"):
        K.poli([(a + ux * g * i / n - uy * .55 * math.sin(i / n * g / 3.2 * 2 * math.pi), b + uy * g * i / n + ux * .55 * math.sin(i / n * g / 3.2 * 2 * math.pi)) for i in range(n + 1)] + [(a + ux * (L - .6), b + uy * (L - .6))], G["lihat"], c, tutup=False); kepala_panah(K, e, f, q, 2.3, c)
        if t and samping: s = 1 if ux <= 0 else -1; q = 2.4 + abs(uy) * lebar(t, H["ukuran"]) / 2; K.teks(t, (a + e) / 2 + uy * -s * q, (b + f) / 2 + ux * s * q, H["ukuran"], "cc", b=True, latar=True)
        elif t: q = 1.6 + abs(ux) * lebar(t, H["ukuran"]) / 2; K.teks(t, a - ux * q, b - uy * q, H["ukuran"], "cc", b=True, latar=True)
    K.catat("arah air", x=(a + e) / 2, y=(b + f) / 2)


def naik(v, pts, t="NAIK"):
    """garis jalan tangga dari anak tangga pertama"""
    K = v.K; P = v.P(pts); (a, b), (e, f) = P[-2], P[-1]
    with K.lapis("NOTASI"), K.tag("naik"): K.poli(P, G["sedang"], tutup=False); K.bulat(*P[0], .7, G["sedang"], isi="#fff"); kepala_panah(K, e, f, math.atan2(f - b, e - a), 2.2)
    with K.lapis("TEKS"): K.teks(t, P[0][0], P[0][1] + (3 if P[1][1] <= P[0][1] else -3), H["label"], "cc", b=True, latar=True)


# ================================================================== DENAH: arsir lantai
def lantai_denah(v, loops, jenis, mulai=None, modul=None, kurang=(), pucat=True):
    """arsir lantai ikut bahan dan arah pasang. mulai = titik mulai pasang, modul (lebar, tinggi)"""
    K = v.K; c = W["arsir_lantai"] if pucat else W["arsir"]; L = gabung(loops, kurang) if kurang or len(loops) > 1 else loops; x0, y0, x1, y1 = batas(L); mx, my = mulai or (x0, y0); g = []; w = G["arsir"]
    def ruas(a, b): g.extend((*p, *q) for p, q in potong_ruas(L, a, b))
    with K.lapis("LANTAI"), K.tag("lantai:" + jenis):
        if jenis == "ubin":
            m, n = modul or (600, 600)
            for i in range(math.ceil((x0 - mx) / m), math.floor((x1 - mx) / m) + 1): ruas((mx + i * m, y0 - 1), (mx + i * m, y1 + 1))
            for i in range(math.ceil((y0 - my) / n), math.floor((y1 - my) / n) + 1): ruas((x0 - 1, my + i * n), (x1 + 1, my + i * n))
        elif jenis in ("papan", "papan tegak"):
            l, t = modul or (1220, 180); tegak = jenis.endswith("tegak"); u0, u1, z0, z1 = (y0, y1, x0, x1) if tegak else (x0, x1, y0, y1); mu, mz = (my, mx) if tegak else (mx, my); f = (lambda u, z: (z, u)) if tegak else (lambda u, z: (u, z))
            for i in range(math.floor((z0 - mz) / t), math.ceil((z1 - mz) / t) + 1):
                z = mz + i * t; ruas(f(u0 - 1, z), f(u1 + 1, z)); s = (0, 410, 820)[i % 3]
                for k in range(math.floor((u0 - mu) / l) - 1, math.ceil((u1 - mu) / l) + 1): ruas(f(mu + k * l + s, z), f(mu + k * l + s, z + t))
        elif jenis in ("deck", "deck tegak"):                                   # papannya sepanjang x, atau tegak: sepanjang y
            t = (modul or (140, 0))[0]
            if jenis == "deck": [ruas((x0 - 1, my + i * t), (x1 + 1, my + i * t)) for i in range(math.ceil((y0 - my) / t), math.floor((y1 - my) / t) + 1)]
            else: [ruas((mx + i * t, y0 - 1), (mx + i * t, y1 + 1)) for i in range(math.ceil((x0 - mx) / t), math.floor((x1 - mx) / t) + 1)]
        elif jenis in ("beton", "aci", "kedap air"): K.titik(tebar([v.P(l) for l in L], 1.9), .09, c); return
        else: raise ValueError("arsir lantai %s belum ada di pustaka" % jenis)
        K.banyak([(*v.T(a, b), *v.T(d, e)) for a, b, d, e in g], w, c)


def mulai_pasang(v, x, y, dx=1, dy=1):
    """titik mulai pasang keramik (SP)"""
    K = v.K; a, b = v.T(x, y)
    with K.lapis("NOTASI"), K.tag("mulai pasang"):
        K.bulat(a, b, .7, None, isi="#000")
        for ux, uy in ((dx, 0), (0, dy)): K.garis(a, b, a + ux * 5.5, b + uy * 5.5, G["sedang"]); kepala_panah(K, a + ux * 5.5, b + uy * 5.5, math.atan2(uy, ux), 1.6)
        K.teks("SP", a + dx * 2.6, b + dy * 2.6, H["kecil"], "cc", b=True, latar=True)


# ================================================================== DENAH: sanitair. Titik 0,0 di muka dinding jadi, tengah benda, +y ke arah orang
def _sanitair(v, x, y, hadap, nama, kode, gambar, ujung, di=None, cermin=False, lp="SANITAIR"):
    """kode: kode produknya di jadwal sanitair, misalnya CL1. Ditulis di depan bendanya (ujung = jarak depan dari tembok), atau di=(u, v) di koordinat bendanya"""
    K = v.K; p = v.letak(x, y, hadap, cermin)
    with K.lapis(lp), K.tag("sanitair:" + nama): gambar(p)
    if kode:
        h = H["kecil"]; (a, b), (c, d) = p.T(0, 0), p.T(0, 100); L = math.hypot(c - a, d - b); ux, uy = (c - a) / L, (d - b) / L; g = lebar(kode, h) / 2 * abs(ux) + h / 2 * abs(uy) + .9; a, b = p.T(0, ujung); a, b = p.T(*di) if di else (a + ux * g, b + uy * g)
        with K.lapis("TEKS"), K.tag("kode sanitair"): K.teks(kode, a, b, h, "cc", b=True, latar=True)
    K.catat("sanitair", nama=nama, kode=kode, x=v.T(x, y)[0], y=v.T(x, y)[1], tengah=p.T(0, 350), butuh_fd=nama in ("kloset", "kloset jongkok", "shower", "bathtub"))
    return p


def kloset(v, x, y, hadap, kode="", dalam_=690, di=None):
    """kloset duduk tangki, kira-kira 360 x 690"""
    s = dalam_ / 705
    def f(p):
        k = dict(isi="#fff"); q = lambda P: [(a, b * s) for a, b in P]
        p.kbulat(-190, 12, 190, 200 * s, 45, G["lihat"], **k); p.bulat(0, 108 * s, 22, G["bantu"])
        p.kurva(q([(-155, 215), (-178, 375), (-160, 535), (-90, 660), (0, 705), (90, 660), (160, 535), (178, 375), (155, 215)]), G["lihat"], **k); p.kurva(q([(-115, 275), (-130, 405), (-110, 535), (-60, 615), (0, 643), (60, 615), (110, 535), (130, 405), (115, 275), (0, 253)]), G["bantu"])
    return _sanitair(v, x, y, hadap, "kloset", kode, f, dalam_, di)


# garis luar TOTO CE7 dari gambar teknis pabrik: 500 x 400, sumbu y dari ujung lubang ke ujung lain
CE7_LUAR = [(0, 0), (-121, 13), (-186, 126), (-201, 353), (-152, 371), (-57, 489), (0, 500)]
CE7_DALAM = [(0, 41), (-77, 64), (-113, 131), (-100, 338), (-31, 459), (0, 469)]
cermin_x = lambda P: list(P) + [(-a, b) for a, b in reversed(P) if abs(a) > .5]


def kloset_jongkok(v, x, y, hadap, kode="", jarak=0, di=None):
    """kloset jongkok 500 x 400. jarak = dari muka dinding ke ujung badannya"""
    def f(p):
        t = lambda P: [(a, b + jarak) for a, b in P]
        p.poli(t(cermin_x(CE7_LUAR)), G["lihat"], isi="#fff"); p.kurva(t(cermin_x(CE7_DALAM)), G["lihat"], isi="#fafafa"); p.bulat(0, 152 + jarak, 36, G["bantu"]); p.banyak([(s * 126, 142 + i * 16.2 + jarak, s * 178, 142 + i * 16.2 + jarak) for i in range(13) for s in (-1, 1)], G["bantu"])
    return _sanitair(v, x, y, hadap, "kloset jongkok", kode, f, jarak + 500, di)


def wastafel(v, x, y, hadap, lebar_meja=880, dalam_=500, kode="", meja=True, di=None, oval=None):
    """wastafel di meja, keran di belakang. meja=False buat wastafel gantung. oval = (lebar, dalam, jarak dari dinding) wastafel oval yang bibirnya duduk di atas meja"""
    def f(p):
        k = dict(isi="#fff"); b = min(290, lebar_meja / 2 - 60)
        if meja: p.kotak(-lebar_meja / 2, 0, lebar_meja / 2, dalam_, G["lihat"], **k)
        if oval: a, d, m = oval; p.poli([(a / 2 * math.cos(math.radians(q)), m + d / 2 + d / 2 * math.sin(math.radians(q))) for q in range(0, 360, 6)], G["lihat"], **k)
        else: p.kbulat(-b, 105 if meja else 0, b, dalam_ - 65, 110, G["lihat"], **k)
        p.bulat(0, oval[2] + oval[1] / 2 if oval else dalam_ * .51, 18, G["bantu"]); p.kotak(-15, 25, 15, 145, G["bantu"], **k); p.bulat(0, 38, 22, G["bantu"], isi="#fff")
    return _sanitair(v, x, y, hadap, "wastafel", kode, f, dalam_, di)


def shower(v, x, y, hadap, kode="", di=None):
    """pancuran tiang dari dinding, kepala bulat, keran campur di bawahnya"""
    def f(p): p.kotak(-12, 0, 12, 145, G["bantu"], isi="#fff"); p.bulat(0, 255, 110, G["lihat"], isi="#fff"); p.bulat(0, 255, 70, G["bantu"], pola="halus"); p.kotak(-80, 0, 80, 40, G["lihat"], isi="#fff")
    return _sanitair(v, x, y, hadap, "shower", kode, f, 365, di)


def semprotan(v, x, y, hadap, kode="", di=None):
    """jet washer, selalu di samping kanan orang duduk"""
    def f(p): p.bulat(0, 32, 17, G["lihat"], isi="#fff"); p.garis(0, 49, 0, 115, G["lihat"])
    return _sanitair(v, x, y, hadap, "semprotan", kode, f, 115, di)


def sekat_kaca(v, x0, y0, x1, y1):
    with v.K.lapis("SANITAIR"), v.K.tag("kaca"): v.kotak(x0, y0, x1, y1, G["lihat"], isi="#dcecf5")


def fd(v, x, y, sudut, kode="FD", tulis=True, dx=None, dy=None):
    """floor drain 100x100. Wajib di sudut dan dekat sanitairnya: sudut (x, y) = titik sudut ruang atau sudut ambang yang ditempelinya"""
    K = v.K; X, Y = v.T(x, y)
    with K.lapis("SANITAIR"), K.tag("fd"):
        v.kotak(x - 50, y - 50, x + 50, y + 50, G["lihat"], isi="#fff"); v.bulat(x, y, 34, G["bantu"]); v.garis(x - 34, y, x + 34, y); v.garis(x, y - 34, x, y + 34)
    if tulis:
        with K.lapis("TEKS"): K.teks(kode, X + (3.1 if dx is None else dx), Y + (0 if dy is None else dy), H["kecil"], "cc", b=True, latar=True)
    K.catat("fd", kode=kode if tulis else "", x=X, y=Y, mm=(x, y), sudut=sudut, jarak_sudut=math.hypot(x - sudut[0], y - sudut[1]))


def rd(v, x, y, kode="RD", dx=3.6, dy=0):
    """roof drain: bulat dengan saringan"""
    K = v.K; X, Y = v.T(x, y)
    with K.lapis("SANITAIR"), K.tag("rd"):
        v.bulat(x, y, 75, G["lihat"], c=W["air_hujan"], isi="#fff"); v.bulat(x, y, 38, G["bantu"], c=W["air_hujan"])
        for i in range(4): a = i * math.pi / 4; v.garis(x - 75 * math.cos(a), y - 75 * math.sin(a), x + 75 * math.cos(a), y + 75 * math.sin(a), G["bantu"], c=W["air_hujan"])
    with K.lapis("TEKS"): K.teks(kode, X + dx, Y + dy, H["kecil"], "cc", b=True, c=W["air_hujan"], latar=True)
    K.catat("rd", kode=kode, x=X, y=Y)


# ================================================================== DENAH: perabot pucat, cuma konteks
def _perabot(v, x, y, hadap, nama, gambar):
    p = v.letak(x, y, hadap)
    with v.K.lapis("PERABOT"), v.K.tag("perabot:" + nama): gambar(p, dict(c=W["pucat"], isi=W["isi_pucat"]), dict(c=W["pucat"]))


def ranjang(v, x, y, hadap, l=1200, p_=2000):
    """kepala di dinding"""
    def f(p, a, b):
        t = G["bantu"]; p.kbulat(-l / 2, 0, l / 2, p_, 40, t, **a); n = 2 if l > 1300 else 1
        for i in range(n): w = l / n - 160; m = -l / 2 + (i + .5) * l / n; p.kbulat(m - w / 2, 55, m + w / 2, 445, 90, t, **a)
        p.kurva([(-l / 2, 725), (-l * .23, 785), (l * .05, 745), (l * .3, 805), (l / 2, 755)], t, tutup=False, **b); p.garis(-l / 2, 905, l / 2, 905, t, **b)
    _perabot(v, x, y, hadap, "ranjang", f)


def lemari(v, x, y, hadap, l, d=600):
    def f(p, a, b):
        t = G["bantu"]; p.kotak(-l / 2, 0, l / 2, d, t, **a); p.garis(-l / 2, d / 2, l / 2, d / 2, t, **b)
        for i in range(int((l - 120) / 95)): q = -l / 2 + 75 + i * 95; p.garis(q, d * .21, q + 30, d * .79, G["arsir"], **b)
        for i in range(1, max(2, round(l / 700))): q = -l / 2 + i * l / max(2, round(l / 700)); p.garis(q, 0, q, d, t, **b)
    _perabot(v, x, y, hadap, "lemari", f)


def meja_kerja(v, x, y, hadap, l=1400, d=550):
    def f(p, a, b): t = G["bantu"]; p.kotak(-l / 2, 0, l / 2, d, t, **a); p.kbulat(-250, 75, 250, 325, 20, t, **a); p.kbulat(-230, d + 75, 230, d + 505, 90, t, **a); p.kurva([(-210, d + 505), (0, d + 575), (210, d + 505)], t, tutup=False, **b)
    _perabot(v, x, y, hadap, "meja kerja", f)


def sofa(v, x, y, hadap, l=2050, d=880, n=2):
    def f(p, a, b):
        t = G["bantu"]; p.kbulat(-l / 2, 0, l / 2, d, 60, t, **a); p.kbulat(-l / 2, 0, l / 2, 180, 50, t, **a)
        for q in (-l / 2, l / 2 - 150): p.kbulat(q, 0, q + 150, d, 50, t, **a)
        w = (l - 300) / n
        for i in range(n): q = -l / 2 + 150 + i * w; p.kbulat(q, 180, q + w, d - 20, 50, t, **a)
    _perabot(v, x, y, hadap, "sofa", f)


def meja_bulat(v, x, y, d=660):
    def f(p, a, b): p.bulat(0, 0, d / 2, G["bantu"], **a); p.bulat(0, 0, d * .36, G["arsir"], **b)
    _perabot(v, x, y, "bawah", "meja", f)


def meja_makan(v, x, y, hadap, l=1600, d=800, n=3):
    def f(p, a, b):
        t = G["bantu"]
        for s in (-1, 1):
            for i in range(n): q = -l / 2 + (i + .5) * l / n; p.kbulat(q - 210, s * (d / 2 - 90), q + 210, s * (d / 2 + 330), 80, t, **a)
        p.kbulat(-l / 2, -d / 2, l / 2, d / 2, 40, t, **a)
    _perabot(v, x, y, hadap, "meja makan", f)


def dapur(v, x, y, hadap, l, d=600, bak=None, kompor=None):
    """meja dapur dengan bak cuci dan kompor. bak, kompor = letak dari tengah"""
    def f(p, a, b):
        t = G["bantu"]; p.kotak(-l / 2, 0, l / 2, d, G["lihat"], c="#555", isi="#fff")
        if bak is not None: p.kbulat(bak - 280, 90, bak + 280, 500, 40, G["lihat"], c="#555", isi="#fff"); p.kbulat(bak - 250, 120, bak + 90, 470, 60, t, c="#555"); p.bulat(bak - 80, 300, 20, t, c="#555"); p.kotak(bak - 92, 50, bak - 68, 170, t, c="#555", isi="#fff")
        if kompor is not None:
            p.kbulat(kompor - 340, 80, kompor + 340, 500, 30, G["lihat"], c="#555", isi="#fff")
            for q in (-170, 170):
                for r in (105, 62, 24): p.bulat(kompor + q, 270, r, t, c="#555")
    _perabot(v, x, y, hadap, "dapur", f)


def mobil(v, x, y, hadap, l=1800, p_=4500):
    """tampak atas, hidung ke arah hadap"""
    def f(p, a, b):
        t = G["bantu"]; h = l / 2; p.kurva([(-h * .86, 60), (-h, 500), (-h, p_ * .5), (-h * .97, p_ - 600), (-h * .7, p_ - 90), (0, p_), (h * .7, p_ - 90), (h * .97, p_ - 600), (h, p_ * .5), (h, 500), (h * .86, 60), (0, 0)], t, **a)
        p.kurva([(-h * .8, p_ * .68), (0, p_ * .74), (h * .8, p_ * .68), (h * .7, p_ * .55), (0, p_ * .58), (-h * .7, p_ * .55)], t, **b); p.kurva([(-h * .74, p_ * .13), (0, p_ * .09), (h * .74, p_ * .13), (h * .66, p_ * .22), (0, p_ * .2), (-h * .66, p_ * .22)], t, **b)
        for s in (-1, 1): p.kurva([(s * h * .84, p_ * .25), (s * h * .8, p_ * .52), (s * h * .84, p_ * .64)], t, tutup=False, **b); p.kbulat(s * h, p_ * .62, s * (h + 130), p_ * .62 + 110, 40, t, **a)
    _perabot(v, x, y, hadap, "mobil", f)


def meja(v, loops, nama="meja", garis=(), w=None):
    """meja, rak, atau lemari tanam yang bentuknya khusus. loops = garis luarnya, garis = [(x0, y0, x1, y1)] pembagi di dalamnya"""
    with v.K.lapis("PERABOT"), v.K.tag("perabot:" + nama):
        v.bidang(gabung(loops) if len(loops) > 1 else loops, W["isi_pucat"], w or G["bantu"], c=W["pucat"])
        for q in garis: v.garis(*q, G["bantu"], c=W["pucat"])


def kulkas(v, x, y, hadap, l=900, d=720):
    def f(p, a, b): t = G["bantu"]; p.kbulat(-l / 2, 0, l / 2, d, 30, t, **a); p.garis(-l / 2, d - 90, l / 2, d - 90, t, **b); p.garis(0, d - 90, 0, d, t, **b); [p.kotak(q - 12, d, q + 12, d + 35, t, **a) for q in (-60, 60)]
    _perabot(v, x, y, hadap, "kulkas", f)


def mesin_cuci(v, x, y, hadap, l=600, d=490):
    def f(p, a, b): t = G["bantu"]; p.kbulat(-l / 2, 0, l / 2, d, 25, t, **a); p.garis(-l / 2, 90, l / 2, 90, t, **b); p.bulat(0, (d + 90) / 2, min(l, d) * .33, t, **b); p.bulat(0, (d + 90) / 2, min(l, d) * .22, G["arsir"], **b)
    _perabot(v, x, y, hadap, "mesin cuci", f)


def kibor(v, x, y, hadap, l=1400, d=350):
    def f(p, a, b): t = G["bantu"]; p.kbulat(-l / 2, 0, l / 2, d, 20, t, **a); p.garis(-l / 2 + 40, d * .5, l / 2 - 40, d * .5, t, **b); [p.garis(-l / 2 + 40 + i * (l - 80) / 20, d * .5, -l / 2 + 40 + i * (l - 80) / 20, d - 15, G["arsir"], **b) for i in range(21)]; p.kbulat(-170, d + 90, 170, d + 420, 60, t, **a)
    _perabot(v, x, y, hadap, "kibor", f)


def railing(v, ruas, t=50, w=None):
    """railing dan pagar tangga di denah: dua garis tipis berisi putih, sudutnya nyambung. ruas = [(x0, y0, x1, y1)] garis tengahnya"""
    B = [kotak4(min(a, c) - t / 2, min(b, d) - t / 2, max(a, c) + t / 2, max(b, d) + t / 2) for a, b, c, d in ruas]
    with v.K.lapis("GARIS POTONG"), v.K.tag("railing"): v.bidang(gabung(B) if len(B) > 1 else B, "#fff", w or G["lihat"])


# ================================================================== DENAH: lanskap pucat
def taman(v, loops, k=0):
    with v.K.lapis("LANSKAP"), v.K.tag("taman"): v.bidang(loops, W["taman"])


def pohon(v, x, y, r, k=0, muda=False):
    n = 26; isi, g = ("#e3efd3", "#b3c99a") if muda else (W["daun"], W["garis_daun"])
    with v.K.lapis("LANSKAP"), v.K.tag("pohon"):
        v.kurva([(x + r * (1 + (.09 if i % 2 else -.05) + .08 * (acak(i, k) - .5)) * math.cos(2 * math.pi * i / n), y + r * (1 + (.09 if i % 2 else -.05) + .08 * (acak(i, k) - .5)) * math.sin(2 * math.pi * i / n)) for i in range(n)], G["bantu"], c=g, isi=isi)
        v.banyak([(x, y, x + r * (.55 + .3 * acak(i, k, 3)) * math.cos(2 * math.pi * i / 13 + .2 * acak(i, k, 5)), y + r * (.55 + .3 * acak(i, k, 3)) * math.sin(2 * math.pi * i / 13 + .2 * acak(i, k, 5))) for i in range(13)], G["arsir"], c=g); v.bulat(x, y, r * .06, None, isi=g)


def semak(v, x, y, r, k=0): pohon(v, x, y, r, k, True)


def koral(v, x0, y0, x1, y1, r=26, k=0):
    """batu koral rapat"""
    s = r * 2.15
    with v.K.lapis("LANSKAP"), v.K.tag("koral"), v.jendela(x0, y0, x1, y1):
        for j in range(int((y1 - y0) / (s * .8)) + 2):
            for i in range(int((x1 - x0) / s) + 2):
                a, b, q = acak(i, j, k), acak(i, j, k + 1), .75 + .45 * acak(i, j, k + 2); cx, cy = x0 + (i + (j % 2) * .5 + (a - .5) * .4) * s, y0 + (j + (b - .5) * .4) * s * .8; t = a * math.pi; c, d = math.cos(t), math.sin(t)
                v.poli([(cx + r * q * (math.cos(u) * c - .7 * math.sin(u) * d), cy + r * q * (math.cos(u) * d + .7 * math.sin(u) * c)) for u in (m * math.pi / 5 for m in range(10))], .09, c="#c9c5b8", isi="#f6f4ee")


def pijakan(v, x0, y0, x1, y1):
    with v.K.lapis("LANSKAP"), v.K.tag("pijakan"): v.kbulat(x0, y0, x1, y1, 30, G["bantu"], c="#b9bdb0", isi="#f7f8f4")


def rumput(v, loops, jarak=2.6):
    P = tebar([v.P(l) for l in loops], jarak)
    with v.K.lapis("LANSKAP"), v.K.tag("rumput"): v.K.banyak([g for x, y in P for g in ((x, y, x - .45, y - .8), (x, y, x, y - 1), (x, y, x + .45, y - .8))], G["arsir"], W["garis_daun"])


# ================================================================== DENAH ATAP
def bidang_atap(v, x0, y0, x1, y1, jenis="bitumen", jarak=143, turun="kiri"):
    """satu bidang atap: arsir pucat sejajar nok, jaraknya ikut pasangan bahannya. turun = arah kertas yang lebih rendah"""
    with v.K.lapis("LANTAI"), v.K.tag("bidang atap"):
        v.kotak(x0, y0, x1, y1, isi="#ffffff"); g = []
        if turun in ("kiri", "kanan"):
            n = int(abs(x1 - x0) / jarak); g = [(x0 + i * jarak, y0, x0 + i * jarak, y1) for i in range(1, n + 1)]
            if jenis == "bitumen": g += [(x0 + i * jarak, y0 + (j + .5 * (i % 2)) * 333, x0 + (i + 1) * jarak if i < n else x1, y0 + (j + .5 * (i % 2)) * 333) for i in range(n + 1) for j in range(1, int((y1 - y0) / 333) + 1) if y0 + (j + .5 * (i % 2)) * 333 < y1]
        else:
            n = int(abs(y1 - y0) / jarak); g = [(x0, y0 + i * jarak, x1, y0 + i * jarak) for i in range(1, n + 1)]
        v.banyak(g, G["arsir"], c="#cfcfcf")
    v.K.catat("bidang atap", kotak=(*v.T(x0, y0), *v.T(x1, y1)), turun=turun)


def struktur_bawah(v, garis, w=None, c="#777777"):
    """struktur di bawah penutup atap: garis putus pucat. garis: (x0, y0, x1, y1, tebal benda mm)"""
    with v.K.lapis("LANTAI"), v.K.tag("struktur atap"):
        for x0, y0, x1, y1, t in garis:
            h = y0 == y1; d = (0, t / 2) if h else (t / 2, 0)
            for s in (-1, 1): v.garis(x0 + s * d[0], y0 + s * d[1], x1 + s * d[0], y1 + s * d[1], w or G["bantu"], c=c, pola="halus")
    v.K.catat("struktur atap", n=len(garis))


def skylight(v, x0, y0, x1, y1, balok=(), kusen=60):
    """kaca atap: bingkai, arsir kaca miring, balok di bawahnya putus-putus. balok: (x0, y0, x1, y1, tebal)"""
    K = v.K
    with K.lapis("LANTAI"), K.tag("skylight"): v.kotak(x0, y0, x1, y1, isi=W["kaca"]); arsir_bahan(v, [kotak4(x0 + kusen, y0 + kusen, x1 - kusen, y1 - kusen)], "kaca")
    struktur_bawah(v, balok, c="#5f7f92")
    with K.lapis("SANITAIR"), K.tag("skylight"): v.kotak(x0, y0, x1, y1, G["kusen"]); v.kotak(x0 + kusen, y0 + kusen, x1 - kusen, y1 - kusen, G["bantu"])
    K.catat("skylight", kotak=(*v.T(x0, y0), *v.T(x1, y1)))


def talang(v, x0, y0, x1, y1, dalam_=None, beton_=True):
    """talang dari atas, dasarnya biru pucat. dalam_ = kotak dasar talang, sisanya dinding talang. Sisi yang ketutup atap: dalam_ dilebihin lewat tepi"""
    with v.K.lapis("SANITAIR"), v.K.tag("talang"):
        if dalam_: v.kotak(x0, y0, x1, y1, isi="#e3f1fa"); v.bidang(gabung([kotak4(x0, y0, x1, y1)], [kotak4(*dalam_)]), W["beton"] if beton_ else "#fff", G["lihat"])
        else: v.kotak(x0, y0, x1, y1, G["lihat"], isi="#e3f1fa")
    v.K.catat("talang", kotak=(*v.T(x0, y0), *v.T(x1, y1)))


def talang_galvalum(v, x, z, dinding, lebar_=150, dalam_=150, turun=40):
    """potongan talang plat galvalum di ujung atap, duduk di rangka hollow yang nempel ke dinding, plus lisplang. (x, z) = ujung bawah penutup atap, dinding = x muka luar dinding.
    Bibir luarnya selalu lebih rendah dari sisi dalam: kalau talangnya penuh, airnya jatuh keluar, bukan ke dinding"""
    s = 1 if x > dinding else -1; a = z + 40; d = a - dalam_; l = a - turun; q = lambda *k: v.kotak(min(k[0], k[2]), k[1], max(k[0], k[2]), k[3], G["lihat"], isi="#fff")
    with v.K.lapis("GARIS POTONG"), v.K.tag("talang"):
        q(dinding, d - 30, x - s * 20, d + 10); q(x - s * 60, d + 10, x - s * 20, z); v.poli([(x - s * 8, a), (x - s * 8, d), (x + s * (lebar_ - 8), d), (x + s * (lebar_ - 8), l)], G["potong"], tutup=False); q(x + s * (lebar_ - 2), d - 80, x + s * (lebar_ + 10), l); v.garis(dinding, d - 40, x + s * (lebar_ + 10), d - 40, G["lihat"])
    v.K.catat("talang potong", dalam=a, luar=l); return d


def parapet(v, luar, dalam_, isi="#ffffff"):
    """dinding tepi atap dilihat dari atas: dua garis, bukan arsir potongan"""
    with v.K.lapis("SANITAIR"), v.K.tag("parapet"): v.bidang(gabung([luar], [dalam_]), isi, G["lihat"])


def level_denah(v, x, y, nama, z, dx=0, dy=0, sisi="kanan", c="#000"):
    """titik level di denah atap, dak, dan talang. nama boleh daftar, satu isi satu baris"""
    K = v.K; a, b = v.T(x, y); r = 1.5; s = 1 if sisi == "kanan" else -1
    with K.lapis("NOTASI"), K.tag("level"):
        K.bulat(a, b, r, G["sedang"], isi="#fff")
        for q in (-90, 90): K.poli([(a, b)] + [(a + r * math.cos(math.radians(q + i * 15)), b + r * math.sin(math.radians(q + i * 15))) for i in range(7)], None, isi="#000")
    with K.lapis("TEKS"), K.tag("level"):
        N = [nama] if isinstance(nama, str) else list(nama)
        for i, t in enumerate(N + [level(z)]): K.teks(t, a + s * 2.4 + dx, b - 1.3 + dy + (i - len(N) + 1) * 2.7, H["ukuran"], "cl" if s > 0 else "cr", b=i < len(N), latar=True, c=c)


# ================================================================== tanda umum
def as_grid(v, X, Y, atas=True, kiri=True, ujung=None, jarak=(27, 30.5), r=3.9, bawah=False, kanan=False):
    """as bangunan. X, Y daftar (nilai, kode). ujung (x0, y0, x1, y1) = tepi gambar di kertas; lingkaran duduk sejauh jarak (tegak, datar) dari tepi, di luar semua rantai ukuran"""
    K = v.K; x0, y0, x1, y1 = ujung; jt, jd = jarak if isinstance(jarak, tuple) else (jarak, jarak); K.asx += [v.X(x) for x, _ in X]; K.asy += [v.Y(y) for y, _ in Y]
    with K.lapis("AS"), K.tag("as"):
        for x, t in X:
            q = v.X(x); a, b = (y0 - jt if atas else y0 - 1.5), (y1 + jt if bawah else y1 + 1.5); K.garis(q, a + (r if atas else 0), q, b - (r if bawah else 0), G["bantu"], "#555", "as")
            for ada, u in ((atas, a), (bawah, b)):
                if ada: K.bulat(q, u, r, G["lihat"], isi="#fff"); K.teks(t, q, u, H["as"], "cc")
        for y, t in Y:
            q = v.Y(y); a, b = (x0 - jd if kiri else x0 - 1.5), (x1 + jd if kanan else x1 + 1.5); K.garis(a + (r if kiri else 0), q, b - (r if kanan else 0), q, G["bantu"], "#555", "as")
            for ada, u in ((kiri, a), (kanan, b)):
                if ada: K.bulat(u, q, r, G["lihat"], isi="#fff"); K.teks(t, u, q, H["as"], "cc")


def garis_potong(v, x0, y0, x1, y1, no, lembar, lihat, ujung=4, polos=(1, 0)):
    """tanda potongan: cuma dua ujungnya, panah ke arah lihat, nomor potongan dan nomor lembarnya. x, y di kertas.
    polos: ujung yang di sisi rantai ukuran cukup garis tebal, panah, dan nomor, supaya tidak nutupin angka"""
    K = v.K; h = abs(y1 - y0) < 1e-6; r = 4.7; dx, dy = HADAP[lihat]
    with K.lapis("NOTASI"), K.tag("garis potong"):
        for x, y, s, p in ((x0, y0, -1, polos[0]), (x1, y1, 1, polos[1])):
            ex, ey = (x + s * ujung, y) if h else (x, y + s * ujung); K.garis(x, y, ex, ey, G["potong"])
            if p: K.garis(ex, ey, ex + dx * 3, ey + dy * 3, G["kusen"]); kepala_panah(K, ex + dx * 4.4, ey + dy * 4.4, math.atan2(dy, dx), 2.2); K.teks(no, ex - dx * 2.2 + (s * .2 if h else 0), ey - dy * 2.2, 2.0, "cc", b=True, latar=True); continue
            cx, cy = (ex + s * r, ey) if h else (ex, ey + s * r); q = r * 1.42; n = (-dy, dx); K.poli([(cx + dx * q, cy + dy * q), (cx + n[0] * r, cy + n[1] * r), (cx - n[0] * r, cy - n[1] * r)], None, isi="#333")
            K.bulat(cx, cy, r, G["lihat"], isi="#fff"); K.garis(cx - r, cy, cx + r, cy, G["bantu"]); K.teks(no, cx, cy - 1.8, 2.0, "cc", b=True); K.teks(lembar, cx, cy + 1.6, H["kecil"], "cc")
    K.catat("garis potong", no=no, lembar=lembar, p=(x0, y0, x1, y1))


def tanda_detail(v, x0, y0, x1, y1, no, lembar, ke=(12, -10), titik=None):
    """kotak putus di bagian yang dibesarin, dengan nomor detail dan lembarnya. ke = letak lingkaran dari sudut kotak, atau titik = letaknya di kertas"""
    K = v.K; (a, b), (c, d) = v.T(x0, y0), v.T(x1, y1); a, c = sorted((a, c)); b, d = sorted((b, d)); r = 4.7; cx, cy = titik or ((c if ke[0] > 0 else a) + ke[0], (b if ke[1] < 0 else d) + ke[1])
    with K.lapis("NOTASI"), K.tag("detail"):
        q = 1.6; p = [(u + q * math.cos(math.radians(t)), w + q * math.sin(math.radians(t))) for u, w, t0 in ((c - q, b + q, -90), (c - q, d - q, 0), (a + q, d - q, 90), (a + q, b + q, 180)) for t in range(t0, t0 + 91, 30)]
        K.poli(p, G["lihat"], pola="halus"); sx, sy = terdekat(p, cx, cy); t = math.atan2(cy - sy, cx - sx); K.garis(sx, sy, cx - r * math.cos(t), cy - r * math.sin(t), G["bantu"])
        K.bulat(cx, cy, r, G["lihat"], isi="#fff"); K.garis(cx - r, cy, cx + r, cy, G["bantu"]); K.teks(no, cx, cy - 1.8, 2.0, "cc", b=True); K.teks(lembar, cx, cy + 1.6, H["kecil"], "cc")
    K.catat("tanda detail", no=no, lembar=lembar)


def utara(K, x, y, r=4.6, putar=0):
    with K.lapis("NOTASI"), K.tag("utara"):
        a = math.radians(putar); q = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), y + u * math.sin(a) + w * math.cos(a))
        K.bulat(x, y, r, G["sedang"]); K.poli([q(0, -r), q(-r * .42, r * .83), q(0, r * .47)], None, isi="#000"); K.poli([q(0, -r), q(r * .42, r * .83), q(0, r * .47)], G["bantu"]); K.teks("U", *q(0, -r - 2), H["sub"], "cc", b=True)


def key_plan(K, x, y, dinding, kolom=(), sorot=(), potong=(), skala=250, judul_="LETAK DI DENAH", nomor=()):
    """denah kecil penunjuk letak, wajib di lembar potongan, toilet, tangga, dan detail. x, y = pojok kiri atas.
    sorot: kotak mm bagian yang dibahas. potong: (x0, y0, x1, y1, nomor, arah lihat). Keluarannya letak bawahnya"""
    B = [d["kotak"] for d in dinding]; x0, y0 = min(b[0] for b in B), min(b[1] for b in B); x1, y1 = max(b[2] for b in B), max(b[3] for b in B); m = 5.0 if potong else 0
    with K.lapis("TEKS"), K.tag("key plan"): K.teks(judul_, x, y, H["sub"], "tl", b=True)
    y += H["sub"] + 2.6; v = Pandang(K, x + m - x0 / skala, y - y0 / skala, skala)
    with K.lapis("LANTAI"), K.tag("key plan"):
        for k in sorot: v.kotak(*k, None, isi="#f7cfca")
        v.bidang(gabung([kotak4(*b) for b in B]), "#8f8f8f")
        for k in kolom: v.kotak(*k["kotak"], None, isi="#333333")
    with K.lapis("NOTASI"), K.tag("key plan"):
        for k in sorot: v.kotak(*k, G["kusen"], c=W["sorot"])
        for k, n in zip(sorot, nomor): K.teks(n, v.X(k[2]) + 1.7, v.Y(k[1]) - .6, 1.8, "cc", b=True, c=W["sorot"], latar=True)
        for a, b, c, d, no, lihat in potong:
            (p, q), (r, t) = v.T(a, b), v.T(c, d); dx, dy = HADAP[lihat]; K.garis(p, q, r, t, G["lihat"], W["sorot"], "potong")
            for u, w in ((p, q), (r, t)): K.garis(u, w, u + dx * 2.6, w + dy * 2.6, G["kusen"], W["sorot"]); kepala_panah(K, u + dx * 3.6, w + dy * 3.6, math.atan2(dy, dx), 1.7, W["sorot"]); K.teks(no, u - dx * 2, w - dy * 2, 1.8, "cc", b=True, c=W["sorot"], latar=True)
    K.catat("key plan", sorot=len(sorot), potong=len(potong)); return v.Y(y1)


def judul(K, x, y, nama, skala, no=None, lembar=None, panjang=None):
    """judul gambar: nomor dan lembar di lingkaran, nama, garis bawah, skala angka, skala batang"""
    a = x
    with K.lapis("TEKS"), K.tag("judul"):
        if no: r = 4.8; K.bulat(x + r, y, r, G["lihat"], isi="#fff"); K.garis(x, y, x + 2 * r, y, G["bantu"]); K.teks(no, x + r, y - 1.8, 2.5, "cc", b=True); K.teks(lembar or "", x + r, y + 1.7, H["kecil"], "cc"); a = x + 2 * r + 2
        h = H["judul"] if not no else H["judul_detail"]; L = panjang or max(lebar(nama, h) * 1.08, 40); K.teks(nama, a, y - 1.2, h, "bl", b=True); K.garis(a, y, a + L, y, G["kusen"]); K.teks("SKALA 1:%d" % skala, a, y + 2.7, H["label"], "cl")
        m = {5: 100, 10: 200, 20: 500, 25: 500, 50: 1000, 75: 2000, 100: 2000}.get(skala, 1000); s = m / skala; x0 = a + 20
        for i in range(2): K.kotak(x0 + i * s / 2, y + 2.1, x0 + (i + 1) * s / 2, y + 3.2, G["bantu"], isi="#000" if i == 0 else "#fff")
        K.teks("0", x0 - 1.4, y + 2.7, H["kecil"], "cc"); K.teks("%g M" % (m / 1000), x0 + s + 1, y + 2.7, H["kecil"], "cl")
    K.catat("judul", nama=nama, skala=skala, no=no)


def tunjuk(K, x, y, tx, ty, t, sisi="kanan", belok=None, h=None, c="#000", nama=None):
    """satu garis tunjuk: titik di benda, satu belokan, tulisan rata. sisi = letak tulisan terhadap benda"""
    t = t if isinstance(t, (list, tuple)) else [t]; h = h or H["label"]; s = 1 if sisi == "kanan" else -1; b = belok if belok is not None else tx - s * 4
    with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli([(x, y), (b, ty), (tx - s, ty)], G["bantu"], "#333", tutup=False); K.bulat(x, y, .45, None, isi="#000")
    with K.lapis("TEKS"), K.tag("tunjuk"):
        for i, q in enumerate(t): K.teks(q, tx, ty + (i - (len(t) - 1) / 2) * h * 1.45, h, "cl" if s > 0 else "cr", c=c)
    K.catat("keterangan", teks=" ".join(t))


def kolom_tunjuk(K, tx, isi, sisi="kanan", atas=10, bawah=280, tepi=None, h=None, jarak=1.6):
    """satu kolom keterangan, tulisannya rata, garis tunjuk tidak saling silang. isi: (x, y, [baris, ...]) di kertas"""
    h = h or H["label"]; s = 1 if sisi == "kanan" else -1; I = sorted(isi, key=lambda q: q[1]); T = [h * 1.45 * len(q[2]) + jarak for q in I]; P = []
    for (x, y, t), g in zip(I, T): P.append(max(y - g / 2, P[-1][0] + P[-1][1] if P else atas)); P[-1] = (P[-1], g)
    over = P[-1][0] + P[-1][1] - bawah if P else 0
    if over > 0:
        b = bawah
        for i in range(len(P) - 1, -1, -1):
            y = min(P[i][0], b - P[i][1]); P[i] = (y, P[i][1]); b = y
    for (x, y, t), (y0, g) in zip(I, P):
        ym = y0 + g / 2; e = min(s * (tepi if tepi is not None else tx - s * 12), s * tx - 4.6) * s      # titik belok berhenti 1 mm sebelum garis label, supaya garisnya nggak balik arah
        with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli([(x, y)] + ([(e, y)] if (e - x) * s > .5 else []) + [(tx - s * 3.6, ym), (tx - s, ym)], G["bantu"], "#333", tutup=False); K.bulat(x, y, .45, None, isi="#000")
        with K.lapis("TEKS"), K.tag("tunjuk"):
            for i, q in enumerate(t): K.teks(q, tx, ym + (i - (len(t) - 1) / 2) * h * 1.45, h, "cl" if s > 0 else "cr")
        K.catat("keterangan", teks=" ".join(t))


# ================================================================== POTONGAN: tanah, beton, dinding, lapisan
def tanah(v, loops):
    with v.K.lapis("HATCH"), v.K.tag("tanah"): v.bidang(loops, W["tanah"]); arsir_bahan(v, loops, "tanah")


def muka_tanah(v, x0, x1, z):
    with v.K.lapis("GARIS POTONG"), v.K.tag("muka tanah"): v.garis(x0, z, x1, z, G["tanah"])


def lapis_bawah(v, x0, x1, z, lapisan):
    """lapisan di bawah plat, dari atas ke bawah: (tebal, bahan). bahan: lantai kerja, pasir"""
    with v.K.lapis("HATCH"), v.K.tag("lapis bawah"):
        for t, b in lapisan:
            k = [kotak4(x0, z - t, x1, z)]; v.kotak(x0, z - t, x1, z, G["bantu"], isi=W["pasir"] if b == "pasir" else W["lantai_kerja"]); arsir_bahan(v, k, "pasir" if b == "pasir" else "plur"); z -= t


def beton(v, bagian, kurang=(), w=None):
    """semua yang dicor bareng masuk satu panggilan, keluarnya satu bentuk abu-abu tanpa garis di tengah"""
    L = gabung(bagian, kurang); w = w or (tebal_potong(v) if v.skala > 12 else .5)
    with v.K.lapis("GARIS POTONG"), v.K.tag("beton"): v.bidang(L, W["beton"], w)
    v.K.catat("beton", loops=[v.P(l) for l in L], skala=v.skala, klip=v.K._klip); return L


def sambungan_cor(v, x0, z0, x1, z1):
    """batas dua cor yang disengaja, misalnya kaki tangga di atas plat yang udah jadi. Cuma di lembar 1:10 ke atas, dan wajib ada tulisan SAMBUNGAN COR"""
    v.K.catat("sambungan cor", p=v.P([(x0, z0), (x1, z1)]))


def dinding_potong(v, x0, z0, x1, z1, bahan="hebel", plester=25, bebas=(), w=None, polos=()):
    """dinding terpotong. bebas = sisi yang ujungnya diplester juga: atas, bawah. Sisanya nempel ke beton. polos = muka yang tidak diplester (menempel rumah sebelah): kiri, kanan, atau (muka, z) kalau cuma sampai tinggi z"""
    w = w or tebal_potong(v); q = {k if isinstance(k, str) else k[0]: z1 if isinstance(k, str) else min(z1, max(z0, k[1])) for k in polos}
    sisi = lambda m, luar, dalam: [(luar, z0), (luar, z1)] if q.get(m, z0) <= z0 else [(dalam, z0), (dalam, z1)] if q[m] >= z1 else [(dalam, z0), (dalam, q[m]), (luar, q[m]), (luar, z1)]
    with v.K.lapis("GARIS POTONG"), v.K.tag("dinding"):
        ki = sisi("kiri", x0, x0 + plester); v.poli(ki[:1] + sisi("kanan", x1, x1 - plester) + ki[:0:-1], w, isi="#fff"); i = kotak4(x0 + plester, z0 + (plester if "bawah" in bebas else 0), x1 - plester, z1 - (plester if "atas" in bebas else 0)); arsir_bahan(v, [i], bahan); v.poli(i, G["bantu"])
    v.K.catat("dinding potong", x=(v.X(x0), v.X(x1)), z=(z0, z1), kotak=(*v.T(x0, z1), *v.T(x1, z0)), bebas=list(bebas), klip=v.K._klip)


def lantai_potong(v, x0, x1, z0, z1, jadi=10, bahan="screed"):
    """screed dan bahan jadi di atas plat"""
    with v.K.lapis("HATCH"), v.K.tag("lantai"): v.kotak(x0, z0, x1, z1, isi=W["screed"]); arsir_bahan(v, [kotak4(x0, z0, x1, z1 - jadi)], bahan)
    with v.K.lapis("GARIS POTONG"), v.K.tag("lantai"): v.garis(x0, z1 - jadi, x1, z1 - jadi, G["bantu"]); v.garis(x0, z1, x1, z1, G["lihat"])


def panggung(v, x0, x1, z0, z1):
    """lantai panggung kayu di dalam ruang = interior, jadi paling tipis"""
    with v.K.lapis("PERABOT"), v.K.tag("panggung"): v.kotak(x0, z0, x1, z1, G["arsir"], c="#777", isi=W["isi_pucat"]); v.garis(x0, z1 - 18, x1, z1 - 18, G["arsir"], c="#777")


def kedap_air(v, p, tutup=False):
    with v.K.lapis("GARIS POTONG"), v.K.tag("kedap air"): v.poli(p, G["kusen"] if v.skala > 12 else .5, c=W["kedap_air"], tutup=tutup)


def plafon(v, x0, x1, z, atas, t=9, jarak=600, mulai=150, lapis=1, h=40):
    """langit-langit terpotong. Skala 1:20 ke atas: papannya satu garis, isi dalamnya cuma abu pucat tanpa garis. Skala besar: rangka digambar lengkap.
    atas = ketinggian gantungannya, angka atau fungsi x. lapis=1: hollow utama dan pembagi sama tinggi (paling hemat rongga, pipa lebih gampang lewat), lapis=2: utama di atas pembagi"""
    K = v.K; at = atas if callable(atas) else (lambda x: atas); kecil = v.skala >= 20; zr = z + t + h * lapis
    with K.lapis("HATCH" if kecil else "SANITAIR"), K.tag("isi plafon"):
        A = dict(isi="#e3e3e3") if kecil else dict(w=G["sedang"], isi="#fff"); v.kotak(x0, zr - h, x1, zr, **A); x = x0 + mulai
        while x < x1 - 30:
            if kecil: v.kotak(x - h / 2, z + t, x + h / 2, z + t + h, isi="#cfcfcf")
            else: hollow(v, x, z + t + h / 2, h)
            x += jarak
        x = x0 + mulai + jarak / 2
        while x < x1 - 30:
            if kecil: v.kotak(x - 6, zr, x + 6, at(x), isi="#e3e3e3")
            else: v.garis(x, zr, x, at(x), G["lihat"]); v.kotak(x - 14, at(x) - 6, x + 14, at(x), None, isi="#000")
            x += jarak
    with K.lapis("GARIS POTONG"), K.tag("papan plafon"): v.kotak(x0, z, x1, z + t, G["lihat"] if kecil else G["kusen"], isi="#fff")
    K.catat("plafon", z=z, rangka=True)


def hollow(v, x, z, s=38, w=None):
    """besi hollow terpotong, dinding pipanya kelihatan"""
    v.kotak(x - s / 2, z - s / 2, x + s / 2, z + s / 2, w or G["lihat"], isi="#fff"); q = s / 2 - max(2, s * .09); v.kotak(x - q, z - q, x + q, z + q, G["arsir"])


def kusen_potong(v, x, z0, z1, t=150, f=100, h=45, daun=60, kaca=5):
    """kusen kepotong tegak: ambang atas dan bawah, daun, kaca satu garis tipis"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("kusen"):
        for s in (-t / 2, t / 2): v.garis(x + s, z0, x + s, z1, G["bantu"])
        for a, b in ((z0, z0 + h), (z1 - h, z1)): v.kotak(x - f / 2, a, x + f / 2, b, G["kusen"], isi="#fff")
        for a, b in ((z0 + h, z0 + h + daun), (z1 - h - daun, z1 - h)): v.kotak(x - 14, a, x + 14, b, G["lihat"], isi="#8a8a8a")
        v.kotak(x - kaca, z0 + h + daun, x + kaca, z1 - h - daun, G["sedang"], isi="#d5e8f1")


def kaca_depan(v, x0, z0, x1, z1):
    """kaca yang kelihatan dari depan: biru pucat dan arsir miring"""
    with v.K.lapis("HATCH"), v.K.tag("kaca"): v.kotak(x0, z0, x1, z1, isi=W["kaca"]); arsir_bahan(v, [kotak4(x0, z0, x1, z1)], "kaca")
    with v.K.lapis("SANITAIR"), v.K.tag("kaca"): v.kotak(x0, z0, x1, z1, G["lihat"])


def batang(v, p, q, t=75, w=None, isi="#fff"):
    """batang rangka terlihat dari samping"""
    (x1, y1), (x2, y2) = p, q; l = math.hypot(x2 - x1, y2 - y1); nx, ny = -(y2 - y1) / l * t / 2, (x2 - x1) / l * t / 2; v.poli([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], w or G["sedang"], isi=isi)


def atap_lapis(v, garis_bawah, lapisan, w_atas=None):
    """atap kepotong. garis_bawah = garis bawah rangka dari kiri ke kanan. lapisan dari bawah: (tebal, nama, warna isi). Tiap patahan ikut nyambung.
    Keluarannya garis patah batas tiap lapisan, buat ditunjuk keterangan"""
    d = 0; G_ = [garis_bawah]
    with v.K.lapis("GARIS POTONG"), v.K.tag("atap"):
        for t, n, isi in lapisan:
            d += t; a = geser(garis_bawah, d); v.poli(G_[-1] + a[::-1], G["lihat"] if t > 30 else G["sedang"], isi=isi)
            if t > 30:
                for p, q in zip(G_[-1][1:-1], a[1:-1]): v.garis(*p, *q, G["lihat"])
            G_.append(a)
        v.poli(G_[-1], w_atas or G["potong"], tutup=False)
    return G_


def reng(v, garis, jarak=600, t=30, l=40, mulai=100):
    """reng atau gording yang kepotong, di sepanjang garis atas rangka"""
    d = mulai; s = 0.0
    with v.K.lapis("GARIS POTONG"), v.K.tag("struktur atap"):
        for (x1, y1), (x2, y2) in zip(garis, garis[1:]):
            L = math.hypot(x2 - x1, y2 - y1); ux, uy = (x2 - x1) / L, (y2 - y1) / L
            while d <= s + L - l:
                a = d - s; p = (x1 + ux * a, y1 + uy * a); v.poli([p, (p[0] + ux * l, p[1] + uy * l), (p[0] + ux * l - uy * t, p[1] + uy * l + ux * t), (p[0] - uy * t, p[1] + ux * t)], G["bantu"], isi="#333"); d += jarak
            s += L


def z_di(p, x):
    for (x1, y1), (x2, y2) in zip(p, p[1:]):
        if min(x1, x2) <= x <= max(x1, x2) and x1 != x2: return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    raise ValueError("x di luar garis")


def ruang_potong(v, x, z, nama, ffl=None, ch=None, kode=None):
    """nama ruang di potongan: level lantai jadi, tinggi plafon, dan kode bahan lantai, dinding, plafonnya. kode boleh daftar, satu baris per isi, buat ruang yang sempit"""
    K = v.K; a, b = v.T(x, z)
    with K.lapis("TEKS"), K.tag("ruang"):
        K.teks(nama, a, b, H["ruang"], "cc", b=True, latar=True); y = b + 3.4
        for t, h in ((ffl is not None and "FFL " + level(ffl), H["ukuran"]), (ch is not None and "CH " + level(ch), H["ukuran"]), *((k, H["kecil"]) for k in ([kode] if isinstance(kode, str) else kode or []))):
            if t: K.teks(t, a, y, h, "cc", latar=True); y += 2.7


def level_potong(v, z, x_kertas, nama, ffl=None, sfl=None, geser_=0, ke=None):
    """level di pinggir potongan: lingkaran seperempat, nama, level jadi dan level beton"""
    K = v.K; y = v.Y(z); yt = y + geser_; x = x_kertas; r = 2.0; ke = ke if ke is not None else x + 30
    with K.lapis("NOTASI"), K.tag("level"):
        K.poli([(ke, y), (x + 19, yt), (x + r, yt)] if abs(geser_) > .1 else [(ke, y), (x + r, y)], G["bantu"], tutup=False); K.bulat(x, yt, r, G["sedang"], isi="#fff")
        for a in (-90, 90): K.poli([(x, yt)] + [(x + r * math.cos(math.radians(a + i * 15)), yt + r * math.sin(math.radians(a + i * 15))) for i in range(7)], None, isi="#000")
    with K.lapis("TEKS"), K.tag("level"):
        K.teks(nama, x + 3.2, yt - .8, H["label"], "bl", b=True); t = [("FFL " if sfl is not None else "") + level(ffl)] if ffl is not None else []; t += ["SFL " + level(sfl)] if sfl is not None else []
        for i, q in enumerate(t): K.teks(q, x + 3.2, yt + 1 + i * 2.7, H["ukuran"], "tl", c="#000" if i == 0 else "#555")
    K.catat("level", nama=nama, ffl=ffl, sfl=sfl)


def garis_putus(K, x0, y0, x1, y1, t=1.6):
    """garis batas gambar yang diteruskan (tanda patah di tengah)"""
    L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L; q = lambda s, n: (x0 + ux * (L / 2 + s) - uy * n, y0 + uy * (L / 2 + s) + ux * n)
    with K.lapis("NOTASI"), K.tag("batas gambar"): K.poli([(x0, y0), q(-1.6, 0), q(-.8, -t), q(.8, t), q(1.6, 0), (x1, y1)], G["sedang"], tutup=False)


# ================================================================== POTONGAN: benda yang kelihatan di belakang irisan
def kloset_samping(v, x, z, ke="kanan", w=None):
    """kloset duduk dilihat dari samping, punggungnya di x. Bentuk dan ukurannya TOTO CW422J: dalam 672, bibir 390, tinggi 733"""
    s = 1 if ke == "kanan" else -1; w = w or G["lihat"]; q = lambda P: [(x + s * a, z + b) for a, b in P]; k = dict(isi="#fff")
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:kloset samping"):
        v.poli(q([(38, 404), (38, 330)] + halus([(38, 330), (110, 285), (180, 246), (174, 120), (169, 0)], False)[1:] + [(619, 0)] + halus([(619, 0), (606, 120), (593, 234), (640, 290), (672, 345), (672, 389)], False)[1:] + [(195, 389), (195, 404)]), w, **k)
        v.kbulat(x + s * 15, z + 404, x + s * 195, z + 733, 16, w, **k); v.garis(x + s * 15, z + 697, x + s * 195, z + 697); v.kbulat(x + s * 210, z + 389, x + s * 672, z + 419, 12, w, **k)


def kloset_depan(v, x, z, w=None):
    """kloset duduk dilihat dari depan, x = tengah. Tangki 369, bibir 360, kaki 220"""
    w = w or G["lihat"]; k = dict(isi="#fff"); ki = halus([(-180, 389), (-180, 345), (-122, 234), (-116, 120), (-110, 0)], False)
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:kloset depan"):
        v.kbulat(x - 184.5, z + 404, x + 184.5, z + 733, 16, w, **k); v.garis(x - 184.5, z + 697, x + 184.5, z + 697)
        v.poli([(x + a, z + b) for a, b in ki] + [(x - a, z + b) for a, b in reversed(ki)], w, **k); v.kbulat(x - 182, z + 389, x + 182, z + 419, 12, w, **k)


def wastafel_depan(v, x, z, lebar_meja=880, tinggi=850, tebal=120):
    k = dict(isi="#fff"); w = G["lihat"]
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:wastafel depan"):
        v.kotak(x - lebar_meja / 2, z + tinggi - tebal, x + lebar_meja / 2, z + tinggi, w, **k); v.kbulat(x - 260, z + tinggi, x + 260, z + tinggi + 110, 30, w, **k); v.kotak(x - 14, z + tinggi + 110, x + 14, z + tinggi + 270, G["bantu"], **k); v.kotak(x - 14, z + tinggi + 245, x + 60, z + tinggi + 270, G["bantu"], **k)


def shower_depan(v, x, z, tinggi=2050):
    """pancuran tiang dilihat dari depan: keran campur, tiang, kepala bulat"""
    k = dict(isi="#fff")
    with v.K.lapis("SANITAIR"), v.K.tag("sanitair:shower depan"):
        v.kotak(x - 9, z + 1000, x + 9, z + tinggi, G["bantu"], **k); v.kotak(x - 110, z + tinggi, x + 110, z + tinggi + 18, G["lihat"], **k); v.kbulat(x - 130, z + 985, x + 130, z + 1035, 20, G["lihat"], **k); v.kotak(x + 56, z + 1400, x + 78, z + 1610, G["bantu"], **k); v.bulat(x + 67, z + 1650, 52, G["bantu"], **k)


def ubin_dinding(v, x0, z0, x1, z1, modul=(300, 300), mulai=None):
    m, n = modul; a, b = mulai or (x0, z0); g = []
    with v.K.lapis("LANTAI"), v.K.tag("ubin dinding"):
        g += [(a + i * m, z0, a + i * m, z1) for i in range(math.ceil((x0 - a) / m), math.floor((x1 - a) / m) + 1)] + [(x0, b + i * n, x1, b + i * n) for i in range(math.ceil((z0 - b) / n), math.floor((z1 - b) / n) + 1)]; v.banyak(g, G["arsir"], c="#d3d3d3")


def pohon_samping(v, x, z, tinggi, lebar_, k=0):
    """pohon dilihat dari samping, pucat"""
    def tajuk(cx, cz, rx, rz, isi, g, n=22):
        v.kurva([(cx + rx * (1 + (.08 if i % 2 else -.05) + .1 * (acak(i, k, n) - .5)) * math.cos(2 * math.pi * i / n), cz + rz * (1 + (.08 if i % 2 else -.05) + .1 * (acak(i, k, n + 1) - .5)) * math.sin(2 * math.pi * i / n)) for i in range(n)], G["bantu"], c=g, isi=isi)
    t, l = tinggi, lebar_
    with v.K.lapis("LANSKAP"), v.K.tag("pohon"):
        v.poli([(x - 25, z), (x - 14, z + t * .6), (x + 14, z + t * .6), (x + 25, z)], G["bantu"], c="#b9ad95", isi="#efe9dc")
        for a, b, c, d in ((-4, .5, -.2, .7), (4, .55, .22, .73), (0, .6, .02, .8)): v.garis(x + a, z + t * b, x + l * c, z + t * d, G["bantu"], c="#c9bfa9")
        tajuk(x - l * .24, z + t * .76, l * .3, t * .11, "#e3efd3", "#b3c99a"); tajuk(x + l * .24, z + t * .78, l * .28, t * .11, "#e3efd3", "#b3c99a"); tajuk(x, z + t * .89, l * .37, t * .125, W["daun"], W["garis_daun"]); tajuk(x - l * .04, z + t * .72, l * .22, t * .07, "#e9f3dc", "#b9cda3")


def semak_samping(v, x, z, r, t, k=0):
    with v.K.lapis("LANSKAP"), v.K.tag("pohon"): v.kurva([(x + r * (1 + (.08 if i % 2 else -.05) + .1 * (acak(i, k) - .5)) * math.cos(math.pi * i / 12), z + t * (1 + (.08 if i % 2 else -.05)) * math.sin(math.pi * i / 12)) for i in range(13)], G["bantu"], c="#b3c99a", isi="#e6f1d8")


def pipa_tegak(v, x, z0, z1, d, sistem):
    with v.K.lapis("PIPA"), v.K.tag("pipa:" + sistem): v.kotak(x - d / 2, z0, x + d / 2, z1, G["lihat"], c=W[sistem], isi="#fff")


def pipa_bulat(v, x, z, d, sistem):
    with v.K.lapis("PIPA"), v.K.tag("pipa:" + sistem): v.bulat(x, z, d / 2, G["kusen"], c=W[sistem], isi="#fff")


def saringan(v, x, z, d=110):
    """roof drain dari samping: kubah saringan"""
    with v.K.lapis("PIPA"), v.K.tag("roof drain"):
        r = d / 2; v.poli([(x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a))) for a in range(0, 181, 12)], G["lihat"], isi="#fff"); v.garis(x - r * 1.25, z, x + r * 1.25, z, G["kusen"])
        for a in (36, 72, 108, 144): v.garis(x, z, x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a)))


# ================================================================== TANGGA
class Tangga:
    """satu jalur tangga beton sampai bordes. Titik 0,0 = muka tanjakan pertama di lantai jadi.
    n tanjakan, t tinggi tanjakan, i injakan, jadi = tebal bahan jadi, plat = tebal plat miring, bordes = panjang bordes sampai muka dinding, balok (lebar, tinggi) di dalam dinding"""
    def __init__(s, n, t, i, jadi=30, plat=120, bordes=840, balok=(150, 300), lantai=-50):
        s.n, s.t, s.i, s.jadi, s.plat, s.lantai = n, t, i, jadi, plat, lantai; s.sudut = math.atan(t / i); s.off = plat / math.cos(s.sudut); s.L = (n - 1) * i; s.muka = s.L + bordes; s.balok = balok
        s.lipat = s.x_di(s.cor(n) - plat, 0); s.kaki = s.x_di(lantai, 0)
        b, h = balok; s.bentuk = [(0, lantai)]
        for k in range(1, n + 1): s.bentuk += [((k - 1) * i, s.cor(k)), (k * i if k < n else s.muka + b, s.cor(k))]
        s.bentuk += [(s.muka + b, s.cor(n) - h), (s.muka, s.cor(n) - h), (s.muka, s.cor(n) - plat), (s.lipat, s.cor(n) - plat), (s.kaki, lantai)]
    def cor(s, k): return k * s.t - s.jadi                               # level beton anak tangga ke-k
    def sejajar(s, x, d): return x - d * math.sin(s.sudut), s.cor(0) - s.off + x / s.i * s.t + d * math.cos(s.sudut)      # titik sejauh d dari sisi bawah plat
    def x_di(s, z, d): return (z - d * math.cos(s.sudut) - (s.cor(0) - s.off)) / s.t * s.i
    def besi(s, selimut=25, sloof=(-60, -350, 340, -50)):
        """garis besi satu jalur, siap digambar dan diukur buat tabel. Besi bawah tangga lurus terus sampai sisi atas bordes, besi bawah bordes turun ke sisi atas tangga.
        Jangan pernah satu batang nikung ikut sisi bawah: waktu ketarik dia nyongkel selimut beton di lipatannya"""
        c = selimut + 5; b, h = s.balok; d1, d2 = c, s.plat - c; sn, cs = math.sin(s.sudut), math.cos(s.sudut); g = lambda d, x: s.sejajar(x + d * sn, d); xz = lambda z, d: s.x_di(z, d) - d * sn
        xb, xa = xz(s.lantai, d1), xz(s.lantai, d2); zs = sloof[1] + c + 8; zt, zb = s.cor(s.n) - c, s.cor(s.n) - s.plat + c; m = s.muka + b; xd = xz(zb, d2); u = s.muka - 60; mulai = 2 if s.lantai < 0 else 1
        O = {"stek bawah": [(xb + 130, zs), (xb, zs), (xb, s.lantai), g(d1, xb + 450 * cs)], "stek atas": [(max(xa - 90, sloof[0] + c), zs), (xa, zs), (xa, s.lantai), g(d2, xa + 650 * cs)],
             "tangga": [g(d1 + 12, xb + 25), g(d1 + 12, xz(zt, d1 + 12)), (m - 42, zt), (m - 42, zt - 200)], "bordes": [(m - 56, zb - 140), (m - 56, zb), (xd, zb), g(d2, xd - 500 * cs)]}
        O["pembagi"] = [g(d1 + 23, xb + 90 + i * 200 * cs) for i in range(int((xz(zb, d1) - xb) / cs / 200))] + [g(d2 - 10, xa + 80 + i * 200 * cs) for i in range(3)] + [g(d2 - 10, xd - (60 + i * 200) * cs) for i in range(3)] + [(u - i * 200, zb + 10) for i in range(int((u - xd) / 200) + 1)] + [(u - i * 200, zt - 10) for i in range(int((u - xz(zt, d1)) / 200) + 1)]
        O["anak"] = [[((k - 1) * s.i + c, s.cor(k - 1) - 55), ((k - 1) * s.i + c, s.cor(k) - c), (k * s.i + 25, s.cor(k) - c)] for k in range(mulai, s.n)]; O["ujung anak"] = [((k - 1) * s.i + c + 9, s.cor(k) - c - 9) for k in range(mulai, s.n)]
        return O
    def bahan_jadi(s, v, granit=20, tegak=15, sampai=None):
        """injakan dan tegakan tiap anak tangga. Tegakan dipasang duluan sampai ke belakang tepi granit di bawahnya, tegakan pertama berdiri di lantai jadi"""
        with v.K.lapis("GARIS POTONG"), v.K.tag("bahan jadi"):
            for k in range(1, s.n + 1):
                x0, z = (k - 1) * s.i, s.cor(k); v.kotak(x0 - tegak, s.cor(k - 1) + s.jadi - (granit if k > 1 else 0), x0, z + s.jadi - granit, G["sedang"], isi="#fff"); v.kotak(x0 - tegak - 17, z + s.jadi - granit, k * s.i - tegak if k < s.n else (sampai or s.muka), z + s.jadi, G["lihat"], isi="#e6e6e6")


def nomor_anak(v, x, z, no, level_=None, c="#000", dx=0, dy=0, h=1.6):
    """nomor anak tangga di lingkaran plus level jadinya"""
    K = v.K; a, b = v.T(x, z); a += dx; b += dy
    with K.lapis("NOTASI"), K.tag("anak tangga"): K.bulat(a, b, 1.6, G["sedang"], c, "#fff"); K.teks(str(no), a, b, H["kecil"], "cc", b=True, c=c)
    if level_ is not None:
        with K.lapis("TEKS"), K.tag("anak tangga"): K.teks(level_, a, b + 3.1, h, "cc", c=c, latar=True)
    K.catat("anak tangga", no=no)


# ================================================================== besi beton
def besi(v, p, d=10):
    """batang besi dilihat memanjang, warna besi"""
    with v.K.lapis("BESI"), v.K.tag("besi"): v.poli(p, G["besi"] if v.skala > 12 else G["besi_besar"], c=W["besi"], tutup=False)
    v.K.catat("besi", p=v.P(p))


def besi_titik(v, P, d=10):
    """besi dilihat dari ujungnya"""
    with v.K.lapis("BESI"), v.K.tag("besi"):
        for x, z in P: v.K.bulat(*v.T(x, z), max(.38, d / 2 * v.k), None, isi=W["besi"])
    v.K.catat("besi", p=v.P(P), titik=True)


def sengkang(v, x0, z0, x1, z1, kait=60):
    """sengkang tertutup dengan kait 135 derajat"""
    with v.K.lapis("BESI"), v.K.tag("besi"):
        v.kbulat(x0, z0, x1, z1, 16, G["lihat"], c=W["besi"]); q = kait * .7
        for a, b in ((x0 + 6, z1 - 20), (x0 + 20, z1 - 6)): v.garis(a, b, a + q * .7, b - q * .7, G["lihat"], c=W["besi"])
    v.K.catat("besi", p=v.P(kotak4(x0, z0, x1, z1)))


def kode_besi(v, x, z, no, dx, dy, lagi=()):
    """nomor besi: lingkaran merah kecil ditunjuk ke batangnya. dx, dy mm kertas. lagi = titik lain yang besinya sama"""
    K = v.K; a, b = v.T(x, z); cx, cy = a + dx, b + dy; r = 1.75
    with K.lapis("NOTASI"), K.tag("kode besi"):
        for p, q in [(a, b)] + [v.T(*t) for t in lagi]: g = math.atan2(cy - q, cx - p); K.garis(p, q, cx - r * math.cos(g), cy - r * math.sin(g), G["bantu"], W["besi"]); K.bulat(p, q, .32, None, isi=W["besi"])
        K.bulat(cx, cy, r, G["sedang"], W["besi"], "#fff"); K.teks(str(no), cx, cy, 1.7, "cc", b=True, c=W["besi"])
    K.catat("kode besi", no=str(no))


def panjang_besi(p): return int(math.ceil((sum(math.dist(a, b) for a, b in zip(p, p[1:])) + (160 if p[0] == p[-1] else 0)) / 10.0) * 10)      # sengkang: dua kait 80


def tabel_besi(K, x, y, baris, judul_="BESI DI LEMBAR INI", w=(9, 42, 15, 22, 17, 21), t=9.5):
    """jadwal besi dengan bentuk bengkokannya. baris: (nomor, titik bentuk mm atau None kalau lurus menerus, besi, jumlah atau jarak, letak). Panjang dihitung dari bentuknya"""
    h = H["ukuran"]; L = sum(w)
    with K.lapis("TEKS"): K.teks(judul_, x, y, H["sub"], "tl", b=True)
    y += H["sub"] + 2; X = [x]
    for q in w: X.append(X[-1] + q)
    def baris_(isi, tt, kepala=False):
        with K.lapis("NOTASI"), K.tag("tabel"):
            K.kotak(x, y, x + L, y + tt, G["bantu"], isi="#ececec" if kepala else None); [K.garis(q, y, q, y + tt, G["bantu"]) for q in X[1:-1]]
        with K.lapis("TEKS"), K.tag("tabel"):
            for i, s in enumerate(isi):
                if s is None: continue
                for m, q in enumerate(str(s).split("\n")): K.teks(q, X[i] + .9 if i else (X[0] + X[1]) / 2, y + tt / 2 + (m - (len(str(s).split("\n")) - 1) / 2) * h * 1.5, h, "cl" if i else "cc", b=kepala or not i)
    baris_(("NO", "BENTUK, MM", "BESI", "JUMLAH, JARAK", "PANJANG", "LETAK"), 4.2, True); y += 4.2
    for no, p, besi_, jml, letak_ in baris:
        lurus = p is None; baris_((no, None, besi_, jml, "MENERUS" if lurus else str(panjang_besi(p)), letak_), t); cx, cy = (X[1] + X[2]) / 2, y + t / 2
        with K.lapis("BESI"), K.tag("besi"):
            if lurus: K.garis(X[1] + 5, cy, X[2] - 5, cy, G["besi"], W["besi"])
            else:
                tutup = p[0] == p[-1]; x0, y0, x1, y1 = batas([p])
                if tutup and y1 - y0 > x1 - x0: p = [(b_, a_) for a_, b_ in p]; x0, y0, x1, y1 = y0, x0, y1, x1      # sengkang tinggi direbahin biar kebaca
                sy = (t - 5.4) / max(1, y1 - y0); sx = min((w[1] - 18) / max(1, x1 - x0), (1.6 if tutup else 4) * sy); f = lambda q: (cx + (q[0] - (x0 + x1) / 2) * sx, cy - (q[1] - (y0 + y1) / 2) * sy); P = [f(q) for q in p]; K.poli(P, G["besi"], W["besi"], tutup=False)
        if not lurus:
            with K.lapis("TEKS"), K.tag("tabel"):
                dipakai = set()
                for (a, b), (c, d), (e, g), (m, n) in zip(P, P[1:], p, p[1:]):
                    l = round(math.dist((e, g), (m, n))); kunci = (round(a + c), l) if tutup else None
                    if tutup and len(dipakai) >= 2: break
                    dipakai.add((round(a), l)); tegak = abs(c - a) < abs(d - b); ux = (a + c) / 2; uy = (b + d) / 2; h_ = H["kecil"]; wl = lebar(str(l), h_)
                    if tegak: s_ = 1 if ux >= cx else -1; C = [(ux + q * (1 + wl / 2), uy + g) for g in (0, -1.1, 1.1) for q in (s_, -s_)]
                    else: s_ = -1 if uy <= cy else 1; C = [(ux + g, uy + q * 1.5) for g in (0, -2, 2) for q in (s_, -s_)]
                    kena = lambda u, w: sum(kena_kotak(i, j, (u - wl / 2 - .25, w - h_ / 2 - .25, u + wl / 2 + .25, w + h_ / 2 + .25)) for i, j in zip(P, P[1:]))
                    K.teks(str(l), *min(C, key=lambda q: kena(*q)), h_, "cc")                 # di sisi yang tidak ketiban besinya sendiri
        y += t
    return y


def fd_potong(v, x, z, saringan_=True):
    """floor drain dipotong tengahnya, permukaannya di z. Bentuk dan ukurannya TOTO TX1EBV1: 115x115, leher 57,5, tinggi 53"""
    q = lambda P: [(x + a, z + b) for a, b in P]
    with v.K.lapis("SANITAIR"), v.K.tag("fd"):
        v.poli(q([(-45, -4), (-43, -30), (-34, -43), (-28.7, -43), (-28.7, -53), (28.7, -53), (28.7, -43), (34, -43), (43, -30), (45, -4)]), G["lihat"], isi="#fff"); v.kotak(x - 57.5, z - 4, x + 57.5, z, G["lihat"], isi="#ccc")
        if saringan_: v.banyak([(x + i, z - 4, x + i, z) for i in range(-50, 51, 10)], G["bantu"])


def pipa_jalur(v, pts, d, sistem, halus_=True):
    """pipa dilihat memanjang, belokannya halus"""
    p = v.P(halus(pts, False) if halus_ else pts)
    with v.K.lapis("PIPA"), v.K.tag("pipa:" + sistem): v.K.poli(p, d * v.k, W[sistem], tutup=False); v.K.poli(p, d * v.k - .7, "#ffffff", tutup=False)


# ================================================================== tabel dan keterangan
def tabel(K, x, y, kolom, baris, h=None, judul_=None, warna_kepala="#ececec", tinggi=None):
    """kolom: (judul, lebar mm). baris: daftar isian, tiap isian boleh beberapa baris pakai \\n. Keluarannya letak bawah tabel"""
    h = h or H["ukuran"]; L = sum(w for _, w in kolom)
    if judul_:
        with K.lapis("TEKS"): K.teks(judul_, x, y, H["sub"], "tl", b=True); y += H["sub"] + 2
    def bungkus(t, w):
        o = []
        for q in str(t).split("\n"):
            b = ""
            for k in q.split():
                if b and lebar(b + " " + k, h) > w - 1.8: o.append(b); b = k
                else: b = (b + " " + k).strip()
            o.append(b)
        return o
    R = [[c for c, _ in kolom]] + [list(r) for r in baris]
    for i, r in enumerate(R):
        if i: K.catat("baris tabel", isi=[" ".join(str(c).split()) for c in r], kepala=[c for c, _ in kolom])
        S = [bungkus(c, w) for c, (_, w) in zip(r, kolom)]; t = max(tinggi or 0, max(len(q) for q in S) * h * 1.5 + 1.5); a = x
        with K.lapis("NOTASI"), K.tag("tabel"): K.kotak(x, y, x + L, y + t, G["bantu"], isi=warna_kepala if i == 0 else "#fff")
        for q, (_, w) in zip(S, kolom):
            if a > x:
                with K.lapis("NOTASI"), K.tag("tabel"): K.garis(a, y, a, y + t, G["bantu"])
            with K.lapis("TEKS"), K.tag("tabel"):
                for m, s in enumerate(q): K.teks(s, a + .9, y + t / 2 + (m - (len(q) - 1) / 2) * h * 1.5, h, "cl", b=i == 0)
            a += w
        y += t
    return y


def catatan(K, x, y, judul_, isi, w=80, h=None, mulai=1):
    """catatan bernomor. mulai = nomor pertamanya, buat catatan yang disambung di kolom lain (judul_ kosong = langsung isinya)"""
    h = h or H["ukuran"]
    with K.lapis("TEKS"), K.tag("catatan"):
        if judul_: K.teks(judul_, x, y, H["sub"], "tl", b=True); y += H["sub"] + 2.2
        for i, t in enumerate(isi):
            b = ""; o = []
            for k in t.split():
                if b and lebar(b + " " + k, h) > w - 5: o.append(b); b = k
                else: b = (b + " " + k).strip()
            K.teks("%d." % (i + mulai), x, y, h, "tl")
            for q in o + [b]: K.teks(q, x + 4, y, h, "tl"); y += h * 1.55
            y += .8
    return y


def legenda(K, x, y, judul_, isi, w=8, jarak=5.2, h=None):
    """isi: (fungsi gambar(K, x, y), tulisan). Contoh kecilnya digambar dengan simbol yang sama"""
    h = h or H["ukuran"]
    with K.lapis("TEKS"): K.teks(judul_, x, y, H["sub"], "tl", b=True)
    y += H["sub"] + 3.6
    for f, t in isi:
        t = t if isinstance(t, (list, tuple)) else [t]; f(K, x + w / 2, y + (len(t) - 1) * h * .75)
        with K.lapis("TEKS"), K.tag("legenda"):
            for i, q in enumerate(t): K.teks(q, x + w + 2.2, y + i * h * 1.5, h, "cl")
        y += max(jarak, len(t) * h * 1.5 + 1.6)
    return y
