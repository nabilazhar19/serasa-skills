"""simbol_pipa.py: simbol lembar pipa. Garis pipa berwarna per sistem, label ruas, panah alir, pipa naik dan turun, belokan 2x45, lubang pembersih, leher angsa, katup, kran, pompa, floor drain, roof drain, selongsong, dan penempat label.
Dipakai denah, isometri, skema, dan detail. Tidak ada data proyek di sini.

Ukuran simbol dalam mm kertas. K = Lembar. P = jalur pipa, daftar titik (x, y) KERTAS urut arah alir, jadi denah (v.T) dan isometri (Isometri.T) memakai fungsi yang sama. a = arah derajat di kertas: 0 kanan, 90 bawah, 180 kiri, 270 atas.

Satu warna satu arti (standar.json), sistem ditulis "air-bersih", "air-panas", "air-bekas", "air-kotor", "vent", "air-hujan", "ac", "freon". Pipa bertekanan yang isinya air hujan ikut ungu: warna("air-bersih", "AIR HUJAN").
Tebal garis ikut garis tengah: 4 inci 0,70, 3 inci 0,60, 1 1/2 sampai 2 inci 0,50, 1 sampai 1 1/4 inci 0,35, 1/2 sampai 3/4 inci 0,25.
Pipa yang sudah terpasang di lapangan digambar kosong di tengah (dua garis).

Cara baca satu label: [KODE JALUR | Ø INCI | BAHAN | KEMIRINGAN | TINGGI AS DARI LANTAI]
  label(K, x, y, ["AK-01", 'Ø4"', "PVC AW", "1%", "+2881 KE +2874"], warna("air-kotor"))            satu baris, kepalanya berwarna
  label(K, x, y, ["AK-01", ['Ø4"', "PVC AW"], ["1%", "+2881 KE +2874"]], warna("air-kotor"))        dua baris, kepalanya di kiri

Urutan gambar satu lembar: jaringan() buat semua pipa (yang bawah duluan, yang atas mutusin yang bawah di persilangan), panah(), simbol alat, naik_turun(), selongsong(), baru label lewat Penempat supaya tidak ada yang tertindih.
"""
import math
from contextlib import contextmanager
from kertas import G, H, W, batas, geser, kena_kotak, lebar, muda
from periksa import RUANG, kotak_teks, ruas, semua_teks, tag
import simbol as S
from simbol_listrik import Letak

WARNA = {"air-bersih": W["air_bersih"], "air-panas": W["air_panas"], "air-bekas": W["air_bekas"], "air-kotor": W["air_kotor"], "vent": W["vent"], "air-hujan": W["air_hujan"], "ac": W.get("buangan_ac", W["air_bekas"]), "freon": W["freon"]}
NAMA = {"air-bersih": "AIR BERSIH", "air-panas": "AIR PANAS", "air-bekas": "AIR BEKAS", "air-kotor": "AIR KOTOR", "vent": "VENT", "air-hujan": "AIR HUJAN", "ac": "BUANGAN AC", "freon": "FREON AC"}
INCI = {114: '4"', 89: '3"', 76: '2 1/2"', 60: '2"', 48: '1 1/2"', 42: '1 1/4"', 32: '1"', 26: '3/4"', 25: '3/4"', 22: '1/2"', 20: '1/2"'}      # garis tengah luar PVC SNI (mm) ke sebutan toko
BUANG = ("air-bekas", "air-kotor", "air-hujan", "vent", "ac")
LAPIS_ = ["PIPA"]                                         # simbol alat satu lapis sama pipanya dan digambar sesudahnya, jadi selalu di atas garis pipa


@contextmanager
def di_tabel():
    """contoh simbol di dalam tabel: pindah ke lapis NOTASI supaya tidak ketutup isi selnya"""
    LAPIS_.append("NOTASI"); yield; LAPIS_.pop()


def warna(sistem, isi=None): return WARNA["air-hujan"] if isi == "AIR HUJAN" else WARNA[sistem.replace("_", "-")]


def inci(D): return "Ø" + INCI.get(int(round(D)), "%d" % round(D))


def tebal(D):
    """tebal garis di kertas dari garis tengah luar pipa (mm)"""
    return G["tanah"] if D >= 100 else G["besi_besar"] if D >= 75 else G["potong"] if D >= 45 else G["kusen"] if D >= 30 else G["lihat"]


def persen(m): return "TEGAK" if m is None else ("%.1f%%" % abs(m)).replace(".0%", "%").replace(".", ",")


def tinggi(mm): return "+%d" % round(mm) if round(mm) > 0 else "±0" if round(mm) == 0 else "%d" % round(mm)      # tinggi as pipa dari lantai jadi, mm


# ================================================================== garis pipa
def _putar(x, y, a): r = math.radians(a); c, s = math.cos(r), math.sin(r); return lambda u, w: (x + u * c - w * s, y + u * s + w * c)


def arah(p, q): return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def rapikan(P, eps=.02):
    """titik kembar dan titik di tengah garis lurus dibuang"""
    o = []
    for q in P:
        if o and math.dist(o[-1], q) < eps: continue
        if len(o) > 1 and abs((o[-1][0] - o[-2][0]) * (q[1] - o[-1][1]) - (o[-1][1] - o[-2][1]) * (q[0] - o[-1][0])) < 1e-6 and (o[-1][0] - o[-2][0]) * (q[0] - o[-1][0]) + (o[-1][1] - o[-2][1]) * (q[1] - o[-1][1]) > 0: o[-1] = q; continue
        o.append(q)
    return o


def serong(P, c=1.8, tajam=(50, 130)):
    """belokan siku pipa buang jadi 2x45: sudutnya dipotong serong sepanjang c mm kertas. Belokan yang sudah 45 derajat dibiarkan. Ruas pendek: potongannya ikut mengecil"""
    P = rapikan(P); o = [P[0]] if P else []
    for a, b, d in zip(P, P[1:], P[2:]):
        g = abs((arah(b, d) - arah(a, b) + 180) % 360 - 180)
        if not tajam[0] < g < tajam[1]: o.append(b); continue
        u, w = math.dist(a, b), math.dist(b, d); k = min(c, u * .45, w * .45); o += [(b[0] + (a[0] - b[0]) * k / u, b[1] + (a[1] - b[1]) * k / u), (b[0] + (d[0] - b[0]) * k / w, b[1] + (d[1] - b[1]) * k / w)]
    return o + P[-1:] if len(P) > 1 else o


def _pangkas(P, g):
    """jalur dikurangi g mm di dua ujungnya"""
    P = [tuple(q) for q in P]
    for _ in range(2):
        s = g; P = P[::-1]
        while len(P) > 1 and s > 0:
            d = math.dist(P[-1], P[-2])
            if d <= s: P.pop(); s -= d
            else: f = s / d; P[-1] = (P[-1][0] + (P[-2][0] - P[-1][0]) * f, P[-1][1] + (P[-2][1] - P[-1][1]) * f); s = 0
    return P if len(P) > 1 else []


def pipa(K, P, D, sistem, isi=None, terpasang=False, putus_bawah=True, c=None, w=None, pola=None):
    """satu jalur pipa. terpasang = sudah ada di lapangan, digambar kosong di tengah. putus_bawah = garis lain yang sudah digambar terputus di persilangan, jadi kelihatan pipa ini lewat di atasnya"""
    c = c or warna(sistem, isi); w = w or tebal(D); P = rapikan(P)
    if len(P) < 2: return
    with K.lapis(LAPIS_[-1]), K.tag("pipa:" + sistem):
        if putus_bawah:
            q = _pangkas(P, 1.3 + w / 2)
            if q: K.poli(q, max(.85, (1.1 if terpasang else w) + .75), "#ffffff", tutup=False)
        if terpasang and LAPIS_[-1] != "PIPA": [K.poli(geser(P, m * .42), G["lihat"], c, tutup=False) for m in (-1, 1)]
        elif terpasang: a, b = (1.1, G["besi_besar"]) if D >= 75 else (.92, G["potong"]); K.poli(P, a, c, tutup=False); K.poli(P, b, "#ffffff", tutup=False)
        else: K.poli(P, w, c, tutup=False, pola=pola)


def jaringan(K, daftar, belok=1.8):
    """semua pipa satu lembar. daftar: dict(P, D, sistem, isi, terpasang, z, pola). Yang z-nya rendah digambar duluan. Pipa buang dan vent belokannya 2x45, pipa bertekanan siku. pola = "putus" buat pipa di bawah plat yang digambar"""
    for q in sorted(daftar, key=lambda q: q.get("z", 0)): pipa(K, serong(q["P"], belok) if q["sistem"] in BUANG else q["P"], q["D"], q["sistem"], q.get("isi"), q.get("terpasang", False), pola=q.get("pola"))


def badan(K, P, D, skala, sistem, isi=None, terpasang=False, belok=None, sumbu=True, c=None):
    """pipa ukuran asli buat detail 1:20 ke atas: dua garis tepi, isi putih, dan garis as. belok = panjang potongan 2x45 di kertas"""
    c = c or warna(sistem, isi); t = D / skala; P = serong(P, belok) if belok else rapikan(P)
    if len(P) < 2: return
    if t < 1.3: return pipa(K, P, D, sistem, isi, terpasang, c=c, w=G["potong"] if D >= 30 else G["kusen"])
    with K.lapis(LAPIS_[-1]), K.tag("pipa:" + sistem):
        q = _pangkas(P, t / 2)
        if q: K.poli(q, t + .7, "#ffffff", tutup=False)
        K.poli(P, t, c, tutup=False); K.poli(_pangkas(P, .25) or P, t - .6, muda(c, .55) if terpasang else muda(c, .9), tutup=False)
        if sumbu and t > 2: K.poli(P, G["bantu"], c, tutup=False, pola="as")


def kepala(K, x, y, a, c, h=2.0, t=.75):
    """segitiga isi, ujungnya di (x, y), a derajat, t = setengah lebarnya"""
    q = _putar(x, y, a); K.poli([q(0, 0), q(-h, -t), q(-h, t)], None, isi=c)


def ukuran_panah(D): h = 3.0 if D >= 75 else 2.6 if D >= 45 else 2.2; return h, h / 4      # (panjang, setengah lebar) kepala panah alir: lancip, lebar 1 banding panjang 2


def panah(K, P, c, D=60, jarak=34, h=None, mulai=.5, awal=7, hindar=None):
    """panah arah alir di badan pipa: di tengah tiap ruas lurus yang cukup panjang, diulang tiap `jarak` mm. Ruas lebih pendek dari `awal` mm dilewat, kecuali semua ruasnya pendek. Di ruas pendek kepalanya ikut mengecil, lancipnya tetap 1 banding 2.
    hindar = daftar kepala panah yang sudah digambar di lembar itu (diisi sendiri): kepala baru digeser di ruasnya supaya tidak menumpuk kepala lain, dan dilewat kalau tidak ada tempat. Kembaliannya jumlah panah yang dilewat"""
    from shapely.geometry import Polygon
    P = rapikan(P); R = [(a, b, math.dist(a, b)) for a, b in zip(P, P[1:])]; h = h or ukuran_panah(D)[0]; lewat = 0
    if not R: return 0
    J = [r for r in R if r[2] >= awal] or [max(R, key=lambda r: r[2])]
    with K.lapis(LAPIS_[-1]), K.tag("panah alir"):
        for a, b, d in J:
            n = max(1, int(round(d / jarak))); k = min(h, d * .8); u = (b[0] - a[0]) / (d or 1), (b[1] - a[1]) / (d or 1)
            if k < 1.7: lewat += 1; continue
            for i in range(n):
                for q_, g in [(1, g) for g in (0, .1, -.1, .2, -.2, .3, -.3, .4, -.4)] + [(.8, g) for g in (0, .15, -.15, .3, -.3, .45, -.45)] if hindar is not None else [(1, 0)]:      # tidak ada tempat: dicoba sekali lagi dengan kepala 0,8 kali
                    t = k * q_; m = min(max((i + mulai + g) / n * d, t * .5 + .1), d - t * .5 - .1) if d > t + .2 else d / 2; x, y = a[0] + u[0] * (m + t / 2), a[1] + u[1] * (m + t / 2); T = Polygon([(x, y), *((x - u[0] * t + e * u[1] * t / 4, y - u[1] * t - e * u[0] * t / 4) for e in (1, -1))])
                    if hindar is None or all(T.distance(q) > .45 for q in hindar): break
                else: lewat += 1; continue
                kepala(K, x, y, arah(a, b), c, t, t / 4)
                if hindar is not None: hindar.append(T)
    return lewat


def tanda_siku(K, P, c, t=.75):
    """garis kecil melintang di dua ujung belokan 2x45, tanda di situ ada sambungan"""
    with K.lapis(LAPIS_[-1]), K.tag("sambungan"):
        for a, b, d in zip(P, P[1:], P[2:]):
            g = abs((arah(b, d) - arah(a, b) + 180) % 360 - 180)
            if 30 < g < 60: q = _putar(*b, (arah(a, b) + arah(b, d)) / 2 if abs(arah(a, b) - arah(b, d)) < 180 else (arah(a, b) + arah(b, d)) / 2 + 180); K.poli([q(0, -t), q(0, t)], G["sedang"], c, tutup=False)


# ================================================================== pipa tegak
def naik_turun(K, x, y, ke, c, D=60, terpasang=False, r=None):
    """pipa tegak dilihat dari atas. ke: "naik" titik di tengah, menerus ke lantai atas. "turun" silang, menerus ke lantai bawah. "lewat" setengah terisi, dari lantai atas menerus ke lantai bawah. "ujung" kosong, mulai atau berhenti di lantai ini"""
    r = r or (1.45 if D >= 100 else 1.3 if D >= 75 else 1.1 if D >= 40 else .9)
    with K.lapis(LAPIS_[-1]), K.tag("pipa tegak"):
        K.bulat(x, y, r + .35, None, isi="#fff"); K.bulat(x, y, r, G["kusen"] if D >= 40 else G["lihat"], c=c, isi="#fff"); q = r * .7
        if ke == "naik": K.bulat(x, y, r * .38, None, isi=c)
        elif ke == "turun": K.garis(x - q, y - q, x + q, y + q, G["sedang"], c); K.garis(x - q, y + q, x + q, y - q, G["sedang"], c)
        elif ke == "lewat": K.poli([(x + r * math.cos(math.radians(t)), y + r * math.sin(math.radians(t))) for t in range(-90, 91, 15)], None, isi=c)
        if terpasang: K.bulat(x, y, r + .45, G["bantu"], c=c)
    K.catat("pipa tegak", ke=ke, x=x, y=y); return r


def nomor_tegak(K, x, y, no, c, di=None, r=1.3, h=None):
    """nomor pipa tegak di lingkaran, sama di semua lantai. di = (dx, dy) letak lingkarannya dari pipa. Kembaliannya kotak lingkarannya"""
    h = h or H["kecil"]; R = max(lebar(no, h) * 1.05 / 2 + .45, 1.75); dx, dy = di or (R + r + 1, 0); X, Y = x + dx, y + dy; d = math.hypot(dx, dy)
    if d > R + r + .3:
        with K.lapis("NOTASI"), K.tag("tunjuk nomor"): K.garis(x + dx / d * r, y + dy / d * r, X - dx / d * R, Y - dy / d * R, G["bantu"], c)
    with K.lapis("TEKS"), K.tag("nomor tegak"): K.bulat(X, Y, R, G["sedang"], c=c, isi="#fff"); K.teks(no, X, Y, h, "cc", b=True, c=c)
    K.catat("nomor tegak", no=no, x=X, y=Y); return X - R, Y - R, X + R, Y + R


# ================================================================== label ruas
def _baris(sel): return [list(q) if isinstance(q, (list, tuple)) else None for q in sel[1:]]


def ukuran_label(sel, h=None, t=None, rot=0):
    """(lebar, tinggi) label di kertas"""
    h = h or H["kecil"]; t = t or h + 1.3; k = lebar(sel[0], h) * 1.05 + 1.3; B = _baris(sel); B = B if B and B[0] is not None else [list(sel[1:])]
    w = k + max([sum(lebar(q, h) + 1.3 for q in b) for b in B] or [0]); t = t * len(B); return (t, w) if rot else (w, t)


def label(K, x, y, sel, c, rot=0, h=None, t=None, ke="tengah", nama="papan"):
    """label ruas pipa: kepala berwarna berisi kode jalur, lalu isinya. sel: [kode, isi, isi] satu baris, atau [kode, [isi, isi], [isi, isi]] beberapa baris. rot=90 dibaca dari bawah ke atas, buat pipa yang tegak di kertas.
    (x, y) = tengah label, atau tengah sisi kirinya kalau ke="kanan" dan sisi kanannya kalau ke="kiri". Kembaliannya kotak label"""
    h = h or H["kecil"]; t = t or h + 1.3; B = _baris(sel); B = B if B and B[0] is not None else [list(sel[1:])]; w, T = ukuran_label(sel, h, t); k = lebar(sel[0], h) * 1.05 + 1.3
    if not rot and ke != "tengah": x += w / 2 if ke == "kanan" else -w / 2
    q = (lambda u, v: (x + u, y + v)) if not rot else (lambda u, v: (x + v, y - u)); p = lambda a, b, d, e: [q(a, b), q(d, b), q(d, e), q(a, e)]
    with K.lapis("TEKS"), K.tag(nama):
        K.poli(p(-w / 2, -T / 2, w / 2, T / 2), G["sedang"], c, isi="#fff"); K.poli(p(-w / 2, -T / 2, -w / 2 + k, T / 2), None, isi=c); K.teks(sel[0], *q(-w / 2 + k / 2, 0), h, "cc", b=True, c="#fff", rot=rot)
        for i, b in enumerate(B):
            u = -w / 2 + k; v = -T / 2 + (i + .5) * t; g = [lebar(s, h) + 1.3 for s in b]; s = (w - k - sum(g)) / max(len(b), 1)
            if i: K.poli([q(u, v - t / 2), q(w / 2, v - t / 2)], G["arsir"], c, tutup=False)
            for j, (e, z) in enumerate(zip(b, g)):
                z += s
                if j: K.poli([q(u, v - t / 2), q(u, v + t / 2)], G["arsir"], c, tutup=False)
                K.teks(e, *q(u + z / 2, v), h, "cc", rot=rot); u += z
    a, b = (T, w) if rot else (w, T); K.catat("label pipa", kode=sel[0], isi=[s for b_ in B for s in b_], x=x, y=y); return x - a / 2, y - b / 2, x + a / 2, y + b / 2


def tanda_tinggi(K, x, y, t, c, a="cc", rot=0):
    """tinggi as pipa di satu titik, tulisan kecil sewarna pipanya. Kembaliannya kotak tulisannya"""
    with K.lapis("TEKS"), K.tag("tinggi pipa"): K.teks(t, x, y, H["kecil"], a, c=c, rot=rot, latar=True)
    return kotak_teks(t, x, y, H["kecil"], a, rot, latar=True)


# ================================================================== alat di pipa
def bersihan(K, x, y, a, c, s=1.0, p=2.2):
    """lubang pembersih (CO): pipa buntu pendek ke arah a, tutup ulirnya dua garis"""
    q = _putar(x, y, a); t = 1.05 * s; p *= s
    with K.lapis(LAPIS_[-1]), K.tag("lubang pembersih"): K.poli([q(0, 0), q(p, 0)], G["kusen"], c, tutup=False); K.poli([q(p, -t), q(p, t)], G["kusen"], c, tutup=False); K.poli([q(p + .6 * s, -t * .6), q(p + .6 * s, t * .6)], G["kusen"], c, tutup=False)
    K.catat("lubang pembersih", x=x, y=y); return q(p + .9 * s, 0)


def bersihan_lantai(K, x, y, c, r=1.25):
    """lubang pembersih rata lantai atau tanah, dilihat dari atas: lingkaran, kotak kecil di tengahnya"""
    with K.lapis(LAPIS_[-1]), K.tag("lubang pembersih"): K.bulat(x, y, r, G["lihat"], c=c, isi="#fff"); K.kotak(x - r * .38, y - r * .38, x + r * .38, y + r * .38, G["sedang"], c)
    K.catat("lubang pembersih", x=x, y=y); return r


def dop(K, x, y, a, c, s=1.0):
    """ujung pipa ditutup dop"""
    q = _putar(x, y, a); t = 1.15 * s
    with K.lapis(LAPIS_[-1]), K.tag("dop"): K.poli([q(-.7 * s, -t), q(0, -t), q(0, t), q(-.7 * s, t)], G["kusen"], c, tutup=False)


def leher_angsa(K, x, y, a, c, s=1.0):
    """leher angsa dilihat dari samping, (x, y) = keluarannya, a = arah keluar. Lengkungnya selalu ke bawah kertas"""
    m = 1 if math.cos(math.radians(a)) >= 0 else -1; r = .85 * s; L = [(x - m * (3 * r + r * math.cos(t)), y - .0 + r * .9 * math.sin(t)) for t in (math.pi * i / 10 for i in range(10, -1, -1))]; L = [(p, q + r * .9) for p, q in L]
    with K.lapis(LAPIS_[-1]), K.tag("leher angsa"): K.poli([(L[-1][0], y - 1.6 * s)] + L[::-1] + [(L[0][0], y), (x, y)], G["kusen"], c, tutup=False)
    return L[-1][0], y - 1.6 * s


def leher_angsa_denah(K, x, y, a, c, s=1.0):
    """leher angsa dilihat dari atas: gelungan pendek sebelum pipa buangan, a = arah alir keluar"""
    q = _putar(x, y, a); r = .8 * s
    with K.lapis(LAPIS_[-1]), K.tag("leher angsa"): K.poli([q(-2.6 * s, 0), q(-1.6 * s, 0)] + [q(-.8 * s - r * math.cos(t), -r * math.sin(t)) for t in (math.pi * i / 10 for i in range(11))], G["kusen"], c, tutup=False)


KATUP = {"bola": "STOP KRAN", "sudut": "STOP KRAN SUDUT", "searah": "KATUP SEARAH", "pelampung": "KATUP PELAMPUNG", "otomatis": "KRAN OTOMATIS PAKAI PENGATUR WAKTU", "tiga": "KATUP 3 ARAH", "kuras": "KRAN KURAS", "aman": "KATUP AMAN"}


def katup(K, x, y, a, jenis, c, s=1.0):
    """katup di badan pipa, a = arah alir. bola: titik isi di tengah. sudut: satu segitiga dan tangkai. searah: segitiga isi menghadap arah alir. pelampung: bola di ujung tangkai. otomatis: kotak di atasnya. tiga: tiga segitiga. kuras: kosong. aman: tangkai berpegas"""
    q = _putar(x, y, a); l, t = 1.55 * s, .95 * s; w = G["lihat"]; up = 1 if math.cos(math.radians(a)) > .01 or abs(math.cos(math.radians(a))) <= .01 and math.sin(math.radians(a)) > 0 else -1; g = lambda u, v: q(u, -v * up)
    with K.lapis(LAPIS_[-1]), K.tag("katup"):
        if jenis == "sudut": K.poli([q(-l, -t), q(-l, t), q(0, 0)], w, c, isi="#fff"); K.poli([g(0, 0), g(0, 1.3 * s)], w, c, tutup=False); K.poli([g(-.7 * s, 1.3 * s), g(.7 * s, 1.3 * s)], w, c, tutup=False)
        elif jenis == "searah": K.poli([q(-l, -t), q(-l, t), q(l * .75, 0)], w, c, isi=c); K.poli([q(l * .85, -t), q(l * .85, t)], G["kusen"], c, tutup=False)
        else:
            K.poli([q(-l, -t), q(-l, t), q(0, 0)], w, c, isi="#fff"); K.poli([q(l, -t), q(l, t), q(0, 0)], w, c, isi="#fff")
            if jenis == "bola": K.bulat(x, y, .5 * s, None, isi=c)
            elif jenis == "pelampung": K.poli([g(0, 0), g(0, .9 * s), g(1.9 * s, .9 * s)], w, c, tutup=False); K.bulat(*g(2.6 * s, .9 * s), .7 * s, w, c=c, isi="#fff")
            elif jenis == "otomatis": K.poli([g(0, 0), g(0, 1.1 * s)], w, c, tutup=False); K.poli([g(-.95 * s, 1.1 * s), g(.95 * s, 1.1 * s), g(.95 * s, 2.5 * s), g(-.95 * s, 2.5 * s)], w, c, isi=c)
            elif jenis == "tiga": K.poli([g(-t, l), g(t, l), g(0, 0)], w, c, isi="#fff"); K.bulat(x, y, .45 * s, None, isi=c)
            elif jenis == "aman": K.poli([g(0, 0), g(0, .7 * s), g(-.5 * s, .95 * s), g(.5 * s, 1.35 * s), g(-.5 * s, 1.75 * s), g(0, 2 * s)], w, c, tutup=False)
    K.catat("katup", tipe=jenis, x=x, y=y)


def kran(K, x, y, ke, c, s=1.0):
    """kran di muka dinding (x, y), ke = arah ruangnya (atas, bawah, kiri, kanan, atau derajat)"""
    a = {"kanan": 0, "bawah": 90, "kiri": 180, "atas": 270}.get(ke, ke); q = _putar(x, y, a)
    with K.lapis(LAPIS_[-1]), K.tag("kran"):
        K.poli([q(0, 0), q(2.4 * s, 0)], G["kusen"], c, tutup=False); K.poli([q(1 * s, -1 * s), q(1 * s, 1 * s)], G["kusen"], c, tutup=False); K.bulat(*q(2.4 * s, 0), .6 * s, G["lihat"], c=c, isi="#fff")
    K.catat("kran", x=x, y=y); return q(3.1 * s, 0)


def nozel(K, x, y, c, s=1.0):
    """nozel siram dilihat dari atas: titik dengan enam pancaran"""
    with K.lapis(LAPIS_[-1]), K.tag("nozel"):
        for i in range(6): t = math.pi * i / 3 + .26; K.garis(x + .75 * s * math.cos(t), y + .75 * s * math.sin(t), x + 1.5 * s * math.cos(t), y + 1.5 * s * math.sin(t), G["sedang"], c)
        K.bulat(x, y, .5 * s, None, isi=c)


def pompa(K, x, y, a, c, r=2.2):
    """pompa: lingkaran dengan segitiga menghadap arah tekan"""
    q = _putar(x, y, a)
    with K.lapis(LAPIS_[-1]), K.tag("pompa"): K.bulat(x, y, r, G["kusen"], c=c, isi="#fff"); K.poli([q(-r * .5, -r * .85), q(-r * .5, r * .85), q(r, 0)], None, isi=c)
    K.catat("pompa", x=x, y=y)


def drain(K, x, y, c, jenis="fd", s=1.0):
    """floor drain (kotak) dan roof drain (bulat) berwarna sistemnya. Buat isometri, skema, dan tabel. Di denah pakai S.fd dan S.rd"""
    r = 1.35 * s
    with K.lapis(LAPIS_[-1]), K.tag(jenis + " pipa"):
        if jenis == "fd": K.kotak(x - r, y - r, x + r, y + r, G["lihat"], c, isi="#fff"); K.bulat(x, y, r * .62, G["sedang"], c=c); K.garis(x - r * .62, y, x + r * .62, y, G["bantu"], c); K.garis(x, y - r * .62, x, y + r * .62, G["bantu"], c)
        else:
            K.bulat(x, y, r * 1.1, G["lihat"], c=c, isi="#fff"); K.bulat(x, y, r * .5, G["sedang"], c=c)
            for i in range(4): t = math.pi * i / 4; K.garis(x - r * 1.1 * math.cos(t), y - r * 1.1 * math.sin(t), x + r * 1.1 * math.cos(t), y + r * 1.1 * math.sin(t), G["bantu"], c)


def topi_vent(K, x, y, c, s=1.0):
    """ujung vent di atas atap, dilihat dari atas: dua lingkaran"""
    with K.lapis(LAPIS_[-1]), K.tag("topi vent"): K.bulat(x, y, 1.9 * s, G["lihat"], c=c, isi="#fff"); K.bulat(x, y, 1.05 * s, G["lihat"], c=c)


def sambung(K, x, y, c, r=.62):
    """titik sambungan TY atau tee, supaya beda dari dua pipa yang cuma bersilangan"""
    with K.lapis(LAPIS_[-1]), K.tag("titik sambung"): K.bulat(x, y, r, None, isi=c)


def titik_alat(K, x, y, c, r=1.0):
    """ujung pipa di alat: kotak miring terisi, di sini pipanya keluar dari dinding atau lantai"""
    with K.lapis(LAPIS_[-1]), K.tag("titik alat"): K.poli([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], G["sedang"], c, isi=c)


def selongsong(K, x, y, a, D, skala=50, p=None, w=None, c="#000"):
    """selongsong di balok atau dinding: dua garis tebal di kiri kanan pipa sepanjang tembusannya. a = arah pipa, D = garis tengah selongsong (mm), p = panjang tembusan (mm asli)"""
    q = _putar(x, y, a); t = max(D / skala / 2, .85); l = max((p or 200) / skala / 2, 1.3)
    with K.lapis(LAPIS_[-1]), K.tag("selongsong"):
        for m in (-1, 1): K.poli([q(-l, m * t), q(l, m * t)], w or G["kusen"], c, tutup=False); [K.poli([q(u, m * t), q(u, m * (t + .45))], G["sedang"], c, tutup=False) for u in (-l, l)]
    K.catat("selongsong", x=x, y=y)


# ================================================================== tempat kosong buat label
class Penempat(Letak):
    """nyari tempat label di samping pipanya. Yang sudah digambar dibaca semua, jadi dibuat SESUDAH pipa, simbol, dan ukuran selesai. Letak dari simbol_listrik: jaga(), biaya(), cari()"""
    def __init__(s, K, area=None, jaga=()):
        super().__init__(K, area or RUANG, jaga); s.tunjuk = [o["p"] for o in K.B if tag(o) == "tunjuk" and o["j"] == "poli"]
        s.tebal = [(a, b, o["w"] / 2 + .12) for o in K.B if o["j"] == "poli" and tag(o).startswith("pipa:") and (o.get("w") or 0) >= .5 for a, b in ruas(o)]
        for o in K.B:                                                            # simbol alat juga tidak boleh ketutup label
            if tag(o) in ("pipa tegak", "katup", "kran", "pompa", "fd", "rd", "fd pipa", "rd pipa", "selongsong", "lubang pembersih", "titik alat", "nozel", "topi vent", "nomor tegak", "leher angsa", "dop", "panah alir"):
                if o["j"] == "bulat": s.kotak.append((o["x"] - o["r"], o["y"] - o["r"], o["x"] + o["r"], o["y"] + o["r"]))
                elif o["j"] == "poli": s.kotak.append(batas([o["p"]]))

    def biaya(s, k):
        """sama dengan Letak.biaya, tapi tebal garis pipanya ikut dihitung"""
        n = super().biaya(k)
        return None if n is None or any(min(a[0], b[0]) - e < k[2] and max(a[0], b[0]) + e > k[0] and min(a[1], b[1]) - e < k[3] and max(a[1], b[1]) + e > k[1] and kena_kotak(a, b, (k[0] - e, k[1] - e, k[2] + e, k[3] + e)) for a, b, e in s.tebal) else n

    def _garis(s, a, b, k):
        """biaya garis tunjuk a ke b. None = kena tulisan atau garis tunjuk lain"""
        if any(kena_kotak(a, b, t) for t in s.teks if t != k): return None
        if any(_silang(a, b, p, q) for l in s.tunjuk for p, q in zip(l, l[1:])): return None
        return sum(1.2 for p, q in s.berat if _silang(a, b, p, q))

    def label(s, P, sel, c, h=None, di=None, rot=None, jauh=(4, 6, 8.5, 11, 14, 18, 23, 29), titik=None, sela=.55, dekat=True, sisi=None):
        """label satu ruas. P = jalur kertas. Dicoba dulu mepet di samping ruas lurusnya, mendatar atau tegak ikut pipanya. Tidak muat: dijauhkan dengan garis tunjuk. di = (x, y) tengah label kalau mau ditentukan sendiri, titik = ujung garis tunjuknya di pipa. sisi = "atas", "bawah", "kiri", "kanan" yang didahulukan.
        Kembaliannya kotak label, atau None kalau tidak ada tempat"""
        K = s.K; P = rapikan(P); R = sorted([(a, b, math.dist(a, b)) for a, b in zip(P, P[1:])], key=lambda r: -r[2]); C = []; tb = 1.1
        if di: w, t = ukuran_label(sel, h, rot=rot or 0); return s._pasang(di, sel, c, h, rot or 0, titik or _dekat_ruas(P, di), (w, t), di[0] - w / 2, di[1] - t / 2)
        if dekat:
            for a, b, d in R:
                g = 90 if abs(b[0] - a[0]) < .3 * abs(b[1] - a[1]) else 0 if abs(b[1] - a[1]) < .3 * abs(b[0] - a[0]) else None
                if g is None or (rot is not None and rot != g): continue
                w, t = ukuran_label(sel, h, rot=g); L = t if g else w
                if d < L * .55: continue
                for m, nm in ((-1, "kiri" if g else "atas"), (1, "kanan" if g else "bawah")):
                    for i in range(0, 13):
                        f = .5 + (i + 1) // 2 * (1 if i % 2 else -1) * .075
                        if not L * .3 / d <= f <= 1 - L * .3 / d and i: continue
                        for e in (sela, sela + .8, sela + 1.7):
                            u = m * (tb / 2 + e + (w if g else t) / 2); x, y = a[0] + (b[0] - a[0]) * f + (u if g else 0), a[1] + (b[1] - a[1]) * f + (0 if g else u); n = s.biaya((x - w / 2, y - t / 2, x + w / 2, y + t / 2))
                            if n is not None: C.append((n + abs(f - .5) * 3 + (e - sela) * 1.3 + (0 if sisi in (None, nm) else 4) + R.index((a, b, d)) * .4, x, y, g, None, w, t))
            if C: n, x, y, g, _, w, t = min(C); return s._pasang((x, y), sel, c, h, g, None, (w, t), x - w / 2, y - t / 2)
        w, t = ukuran_label(sel, h, rot=0)
        for a, b, d in R[:3]:
            for f in (.5, .3, .7, .15, .85):
                p = titik or (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                for r in jauh:
                    for i in range(16):
                        q = 2 * math.pi * i / 16; x, y = p[0] + math.cos(q) * (r + w / 2 * abs(math.cos(q))), p[1] + math.sin(q) * (r + t / 2 * abs(math.sin(q))); k = (x - w / 2, y - t / 2, x + w / 2, y + t / 2); n = s.biaya(k)
                        if n is None: continue
                        e = _tepi(k, p); g = s._garis(p, e, k)
                        if g is not None: C.append((n + g + math.dist(p, e) * .35 + abs(f - .5) * 2, x, y, 0, p, w, t))
                if C and min(C)[0] < 5: break
            if C and min(C)[0] < 5: break
        if not C: return None
        n, x, y, g, p, w, t = min(C); return s._pasang((x, y), sel, c, h, 0, p, (w, t), x - w / 2, y - t / 2)

    def _pasang(s, di, sel, c, h, rot, titik, wt, x0, y0):
        k = (x0, y0, x0 + wt[0], y0 + wt[1])
        if titik:
            e = _tepi(k, titik)
            if math.dist(e, titik) > .4:
                with s.K.lapis("NOTASI"), s.K.tag("tunjuk"): s.K.poli([titik, e], G["bantu"], c, tutup=False); s.K.bulat(*titik, .45, None, isi=c)
                s.tunjuk.append([titik, e])
        label(s.K, di[0], di[1], sel, c, rot, h); s.jaga(k); return k

    def tulis(s, x, y, t, c, h=None, r=1.2, jauh=(0, .5, 1.2, 2.2, 3.4, 5, 7), suka=None, b=False, latar=True, garis=True):
        """tulisan kecil di dekat titik (x, y): tinggi as, nama titik, nomor selongsong. Lebih jauh dari 1,2 mm dapat garis tunjuk"""
        h = h or H["kecil"]; q = kotak_teks(t, 0, 0, h, "cc", 0, latar=latar); w, g = max(lebar(t, h) * (1.05 if b else 1), q[2] - q[0]) + .3, max(h, q[3] - q[1]) + .3; p = s.cari(x, y, w, g, r, jauh, suka)
        if not p: return None
        k = (p[0] - w / 2, p[1] - g / 2, p[0] + w / 2, p[1] + g / 2); e = _tepi(k, (x, y))
        if garis and math.dist(e, (x, y)) > r + 1.2:
            d = math.dist(e, (x, y)); m = (x + (e[0] - x) * r / d, y + (e[1] - y) * r / d)
            if s._garis(m, e, k) is not None:
                with s.K.lapis("NOTASI"), s.K.tag("tunjuk"): s.K.poli([m, e], G["bantu"], c, tutup=False)
                s.tunjuk.append([m, e])
        with s.K.lapis("TEKS"), s.K.tag("tinggi pipa"): s.K.teks(t, *p, h, "cc", b=b, c=c, latar=latar)
        s.jaga(k); return k

    def nomor(s, x, y, no, c, r=1.3, suka=None, jauh=(.4, 1.2, 2.4, 4, 6, 8)):
        """nomor pipa tegak di tempat kosong terdekat"""
        R = max(lebar(no, H["kecil"]) * 1.05 / 2 + .45, 1.75); p = s.cari(x, y, 2 * R, 2 * R, r, jauh, suka)
        if not p: return None
        k = nomor_tegak(s.K, x, y, no, c, (p[0] - x, p[1] - y), r); s.jaga(k); return k


def _silang(a, b, c, d):
    k = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); return k(a, b, c) * k(a, b, d) < -1e-6 and k(c, d, a) * k(c, d, b) < -1e-6


def _tepi(k, p): return min(max(p[0], k[0]), k[2]), min(max(p[1], k[1]), k[3])


def _dekat_ruas(P, p):
    """titik di jalur P yang paling dekat ke p"""
    o = []
    for a, b in zip(P, P[1:]):
        m = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2; t = max(.08, min(.92, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / max(m, 1e-9))); o.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return min(o, key=lambda q: math.dist(q, p))


# ================================================================== contoh buat tabel legenda
def contoh(nama, sistem="air-bersih", isi=None, D=60):
    """fungsi(K, x, y) yang menggambar satu simbol di tengah sel tabel. Pasangannya simbol_listrik.tabel"""
    f = _contoh(nama, sistem, isi, D)
    def g(K, x, y):
        with di_tabel(): f(K, x, y)
    return g


def _contoh(nama, sistem, isi, D):
    c = warna(sistem, isi); L = 4.6
    F = {"pipa": lambda K, x, y: pipa(K, [(x - L, y), (x + L, y)], D, sistem, isi, putus_bawah=False), "bawah": lambda K, x, y: pipa(K, [(x - L, y), (x + L, y)], D, sistem, isi, putus_bawah=False, pola="putus"), "terpasang": lambda K, x, y: pipa(K, [(x - L, y), (x + L, y)], max(D, 89), sistem, isi, True, False),
         "alir": lambda K, x, y: (pipa(K, [(x - L, y), (x + L, y)], D, sistem, isi, putus_bawah=False), panah(K, [(x - L, y), (x + L, y)], c, D)), "siku": lambda K, x, y: pipa(K, serong([(x - 3, y + 1.3), (x + 1, y + 1.3), (x + 1, y - 1.6)], 1.4), D, sistem, isi, putus_bawah=False),
         "naik": lambda K, x, y: naik_turun(K, x, y, "naik", c, D), "turun": lambda K, x, y: naik_turun(K, x, y, "turun", c, D), "lewat": lambda K, x, y: naik_turun(K, x, y, "lewat", c, D), "ujung": lambda K, x, y: naik_turun(K, x, y, "ujung", c, D), "nomor": lambda K, x, y: nomor_tegak(K, x - 4, y, "T1", c, (4, 0), r=3),
         "co": lambda K, x, y: bersihan(K, x - 1.4, y, 0, c), "co lantai": lambda K, x, y: bersihan_lantai(K, x, y, c), "dop": lambda K, x, y: (pipa(K, [(x - 3, y), (x + 1, y)], D, sistem, isi, putus_bawah=False), dop(K, x + 1, y, 0, c)), "leher": lambda K, x, y: leher_angsa(K, x + 1.6, y - .2, 0, c), "leher denah": lambda K, x, y: leher_angsa_denah(K, x + 1.3, y + .4, 0, c),
         "kran": lambda K, x, y: kran(K, x - 1.4, y, "kanan", c), "nozel": lambda K, x, y: nozel(K, x, y, c), "pompa": lambda K, x, y: pompa(K, x, y, 0, c, 1.6), "fd": lambda K, x, y: drain(K, x, y, c, "fd"), "rd": lambda K, x, y: drain(K, x, y, c, "rd"), "topi": lambda K, x, y: topi_vent(K, x, y, c, .85), "titik": lambda K, x, y: titik_alat(K, x, y, c), "sambung": lambda K, x, y: (pipa(K, [(x - 3, y + .6), (x + 3, y + .6)], D, sistem, isi, putus_bawah=False), pipa(K, [(x, y + .6), (x, y - 1.6)], D, sistem, isi, putus_bawah=False), sambung(K, x, y + .6, c)),
         "selongsong": lambda K, x, y: (pipa(K, [(x - 3.6, y), (x + 3.6, y)], D, sistem, isi, putus_bawah=False), selongsong(K, x, y, 0, 89))}
    if nama in KATUP: return lambda K, x, y: (pipa(K, [(x - 3.4, y), (x + 3.4, y)], min(D, 32), sistem, isi, putus_bawah=False), katup(K, x, y, 0, nama, c, .9))
    return F[nama]
