#!/usr/bin/env python3
"""simbol_kusen.py: kusen, daun, kaca, dan perangkatnya. Dipakai buat tampak, denah irisan, dan potongan 1:25, dan buat detail 1:5. Nggak ada data proyek di sini.

Dua cara nyebut letak:
  Sisi(v, asal, arah_a, arah_b)   papan setempat satu sisi bukaan. a = dalamnya dinding (0 = muka luar), b = jarak dari tepi bukaan jadi ke dalam bukaan (negatif = ke dinding).
                                  Ambang bawah arah_b (0, 1), ambang atas (0, -1), sisi kiri (1, 0), sisi kanan (-1, 0). Jadi satu gambar profil dipakai di empat sisi.
  u, z                            tampak dilihat dari luar: u dari sisi kiri bukaan, z dari sisi bawah bukaan.
"""
import math
from shapely.geometry import Polygon
from shapely.ops import unary_union
import simbol as S
from kertas import G, H, W, Pandang, batas, gabung, lebar
K4 = S.kotak4
ALU, DAUN, GELAP, KARET, SEALANT = "#5f656b", "#a3aab1", "#4a4f55", "#1c1c1c", "#7d858c"        # isi dinding profil kusen, profil daun, perangkat, karet, sealant
KAYU, HPL, PAPAN, ULIN = "#ead9bf", "#8a5a33", "#f3ead9", "#dcc09a"


# ================================================================== UKURAN BENGKEL
# Satu tempat buat semua hitungan potong, mm. Lembar tinggal manggil, jangan ngetik ulang angkanya.
MUKA, SEAL = 45, 5                                       # muka profil kusen 4 inci (dijual 44,5 x 101,6) dan celah sealant keliling
BATANG, GIGIT = 50, 12                                   # muka batang daun aluminium, dan kaca yang masuk ke batang tiap sisi
CELAH_AYUN = 4                                           # daun ayun dan jungkit ke kusen, tiap sisi
MASUK, ALUR = (12, 10), (22, 26)                         # daun geser masuk alur bawah dan atas, dan dalamnya dua alur itu
CELAH_SISI, TUMPANG = 3, 30                              # karet daun geser ke kusen sisi dan di pertemuan dua daun, dan tumpang dua daun
LIS, LONGGAR_LIS = 12, 5                                 # tinggi lis penjepit kaca mati, dan sela kacanya tiap sisi
U_BAWAH, U_ATAS, LONGGAR_U = 20, 32, 25                  # kaca tanpa rangka: dalamnya kanal U bawah dan atas, dan kaca = lubang - 25
GANJAL = 4                                               # ganjal karet di bawah kaca
KG_KACA, KG_BATANG = 2.5, .9                             # kg per m2 tiap mm tebal kaca, dan kg per m batang daun
# plug nilon fischer S (katalog fischer hal. 384-386): garis tengah bor, panjang plug, dalam lubang minimal, jarak minimal ke tepi beton, lalu sekrup yang dipakai buat kusen dan dalam lubangnya di sini. Ujung sekrup = panjang sekrup dikurangi dinding profil kusen
PLUG = {"S4": dict(bor=4, plug=20, minimal=25, tepi=20, sekrup="3X25", panjang=25, lubang=25), "S5": dict(bor=5, plug=25, minimal=35, tepi=25, sekrup="4X35", panjang=35, lubang=35), "S6": dict(bor=6, plug=30, minimal=40, tepi=30, sekrup="5X45", panjang=45, lubang=40), "S8": dict(bor=8, plug=40, minimal=55, tepi=40, sekrup="6X75", panjang=75, lubang=70)}
SELA_BESI, TEPI_HEBEL = 10, 47                           # jarak bersih lubang bor ke muka besi beton, dan jarak as sekrup ke tepi hebel
PANGKAL = SEAL + 2.4                                     # kepala sekrup kusen duduk di dinding profil yang menghadap tembok, bukan di muka kusennya
HAK, HAK_DAUN, HAK_KUSEN = 200, (110, 29), (130, 20)     # hak angin jungkit: panjang batangnya, as pin di daun dan di kusen waktu tertutup, (dari muka luar dinding, dari tepi bawah lubang kusen)
ENGSEL_ATAS = 47, 2                                      # as engsel jungkit: dari muka luar dinding, dari tepi atas lubang kusen
assert ALUR[1] - MASUK[1] > MASUK[0], "daun geser nggak bisa dimasukin: sisa alur atas harus lebih dari masuknya alur bawah"
assert LONGGAR_U - 2 - GANJAL - 2 > U_BAWAH - 2 - GANJAL, "kaca tanpa rangka nggak bisa diangkat lewat bibir kanal U bawah"


def luar_daun(c):
    """kotak luar daun (u0, z0, u1, z1) dari lubang kusennya c["k"]. Daun di rel: kiri kanannya memang tepi daun, bawah atasnya masuk alur. Kaca mati: lubangnya sendiri"""
    a, b, e, f = c["k"]; j = c["j"]
    if not c.get("s", BATANG): return a, b, e, f
    if j in ("ayun", "jungkit"): q = CELAH_AYUN; r = (e - a - c["lebar"]) / 2 if "lebar" in c else q; return a + r, b + q, e - r, f - q          # lebar = daunnya disamain sama daun sebelah, sisanya masuk celah
    if j in ("geser", "mati") and c.get("rel", True): return a, b - MASUK[0], e, f + MASUK[1]
    return a, b, e, f


def ukur(c):
    """(ukuran daun, ukuran kaca) satu isi kusen. Daun None kalau kacanya mati, dijepit lis"""
    a, b, e, f = luar_daun(c); w, h = e - a, f - b
    if c.get("s", BATANG): return (w, h), (w - 2 * (BATANG - GIGIT), h - 2 * (BATANG - GIGIT))
    return None, (w - 2 * LONGGAR_LIS, h - 2 * LONGGAR_LIS)


def putar_jungkit(lubang, sudut, titik):
    """titik (a, b) di daun jungkit yang tertutup pindah ke mana kalau daunnya dibuka ke luar sebesar sudut (derajat). b dari tepi bawah lubang kusen"""
    x, y = ENGSEL_ATAS[0], lubang - ENGSEL_ATAS[1]; t = math.radians(sudut); p, q = titik[0] - x, titik[1] - y; return x + p * math.cos(t) + q * math.sin(t), y - p * math.sin(t) + q * math.cos(t)


def jarak_hak(lubang, sudut): a, b = putar_jungkit(lubang, sudut, HAK_DAUN); return math.hypot(a - HAK_KUSEN[0], b - HAK_KUSEN[1])          # jarak dua pin hak angin di bidang potongan


def sudut_hak(lubang, batang=HAK):
    """sudut buka daun jungkit waktu hak anginnya lurus dan terkunci: jarak dua pinnya jadi sepanjang batang. lubang = tinggi lubang kusennya"""
    a, b = 1.0, 89.0
    for _ in range(40): m = (a + b) / 2; a, b = (m, b) if jarak_hak(lubang, m) < batang else (a, m)
    return a


def buka_jungkit(lubang, sudut): p = lubang - ENGSEL_ATAS[1] - CELAH_AYUN; return 2 * p * math.sin(math.radians(sudut) / 2)          # lebar celah di tepi bawah daun
def sudut_buka(lubang, buka): return 2 * math.degrees(math.asin(buka / 2 / (lubang - ENGSEL_ATAS[1] - CELAH_AYUN)))          # kebalikannya: sudut dari celah


def kaca_u(lubang): return lubang - LONGGAR_U            # tinggi kaca tanpa rangka di kanal U: diangkat ke U atas dulu, baru diturunin ke U bawah


def sikat(daun, tumpangan=0, sisi=0):
    """panjang sikat bulu semua daun geser, meter: atas dan bawah di dua muka tiap daun, dua lajur tiap tumpangan, satu tiap ujung daun yang masuk kusen sisi. daun = [(lebar, tinggi), ...]"""
    return math.ceil((sum(4 * w for w, _ in daun) + daun[0][1] * (2 * tumpangan + sisi)) / 100) / 10


def berat(daun, kaca, tebal): return kaca[0] * kaca[1] * tebal * KG_KACA / 1e6 + 2 * (daun[0] + daun[1]) * KG_BATANG / 1e3


def daun_rel(lubang, sambung):
    """letak daun di rel satu lubang: [(u0, u1), ...] dari tepi kiri lubang, semua daun selebar. sambung = hubungan daun ke-i dan berikutnya: tumpang (bawaannya 30) atau 0 (ketemu di satu alur).
    Lebar daun = (lubang + jumlah tumpang - jumlah celah) : jumlah daun, dibulatin ke bawah. Sisanya masuk celah di kusen sisi, diisi karet, supaya tumpangnya tetap"""
    n = len(sambung) + 1; tot = lubang + sum(sambung) - CELAH_SISI * (2 + sambung.count(0)); w = int(tot // n); sisa = tot - n * w; O, x = [], CELAH_SISI + sisa - sisa // 2
    for q in list(sambung) + [0]: O.append((x, x + w)); x += w + (-q if q else CELAH_SISI)
    assert abs(O[-1][1] + CELAH_SISI + sisa // 2 - lubang) < .01, (lubang, O); return O


def daun_satu(lubang, tumpang=TUMPANG): return lubang + tumpang - CELAH_SISI      # satu daun geser yang nutup lubang lalu numpang ke tiang di sebelahnya


def susun(w, h, baris, d=(50, 150), tepi=None, asal=(0, 0), **lain):
    """satu kusen dari bawah ke atas. baris = [(tinggi lubang, [(jenis, lebar lubang, pilihan), ...]), ...], None = bagi sisa ruangnya. Tepi kusen = celah sealant + profil, palang dan tiang selebar profil.
    Jenis geser: satu lubang dibagi beberapa daun, pilihan = dict(daun=[...], sambung=[...]). tepi = (kiri, bawah, kanan, atas) kalau ada sisi yang ketemu kaca, bukan dinding, jadi nggak pakai celah sealant. asal = geser semuanya, buat kusen kedua di satu bukaan.
    Kembali dict tipe yang dipakai tampak, denah, dan potongan"""
    p = MUKA; t, tb, tk, ta = tepi or (SEAL + MUKA,) * 4; O = []; B = [(0, 0, w, tb), (0, h - ta, w, h), (0, tb, t, h - ta), (w - tk, tb, w, h - ta)]; Z = bagi(h - tb - ta - p * (len(baris) - 1), [q[0] for q in baris]); z = tb
    for i, (_, isi) in enumerate(baris):
        z1 = z + Z[i]; U = bagi(w - t - tk - p * (len(isi) - 1), [q[1] for q in isi]); x = t
        for n, (j, _, o) in enumerate(isi):
            x1 = x + U[n]
            if j == "geser": O += [dict(dict(j="geser", k=(x + a, z, x + b, z1)), **q) for (a, b), q in zip(daun_rel(U[n], o["sambung"]), o["daun"])]
            else: O.append(dict(dict(j=j, k=(x, z, x1, z1)), **o))
            if n < len(isi) - 1: B.append((x1, z, x1 + p, z1))
            x = x1 + p
        if i < len(baris) - 1: B.append((t, z1, w - tk, z1 + p))
        z = z1 + p
    r = lambda k: (k[0] + asal[0], k[1] + asal[1], k[2] + asal[0], k[3] + asal[1]); return dict(dict(w=w, h=h, d=d, batang=[r(k) for k in B], isi=[dict(c, k=r(c["k"])) for c in O]), **lain)


def bagi(total, isi):
    """isi yang None dapat sisa total dibagi rata. Kalau nggak habis dibagi, lebihnya di tengah"""
    k = [i for i, q in enumerate(isi) if q is None]; s = total - sum(q for q in isi if q is not None); o = list(isi)
    if not k: assert abs(s) < .01, "jumlah lubang dan profil meleset %g mm" % s; return o
    a, r = divmod(s, len(k)); assert a > 0
    for i in k: o[i] = a
    o[k[len(k) // 2]] += r; return [int(q) if q == int(q) else q for q in o]


def periksa(T, nama=""):
    """jumlah kusen, celah, daun, dan sealant harus pas sama bukaannya. Meleset sedikit aja: gagal, lembarnya nggak keluar"""
    B, w = T["batang"], T["w"]; h = max([k[3] for k in B] or [T["h"]]); X = {0, w} | {q for k in B for q in (k[0], k[2])}; Y = {0, T["h"], h} | {q for k in B for q in (k[1], k[3])}; pas = lambda a, b: abs(a - b) < .01; di = lambda q, D: any(pas(q, a) for a in D)
    for k in B if T.get("alu", True) else ():
        a, b, e, f = k[:4]; r = min(e - a, f - b); tepi = (a <= 0 or e >= w) if e - a < f - b else (b <= 0 or f >= h); harus = MUKA + (SEAL if tepi else 0)
        assert pas(r, harus) or r in T.get("muka", ()), "%s: batang %s mukanya %g, harusnya %g" % (nama, k[:4], r, harus)
    for c in T["isi"]:
        a, b, e, f = c["k"]; j = c["j"]
        if c.get("lepas") or j not in ("ayun", "jungkit", "mati", "geser"): continue
        d, q = ukur(c); assert min(q) > 0, nama
        if j in ("ayun", "jungkit") or not c.get("s", BATANG): assert all((di(a, X), di(e, X), di(b, Y), di(f, Y))), "%s: lubang %s %s nggak nempel ke kusen" % (nama, j, c["k"])
        else: assert di(b, Y) and di(f, Y), "%s: daun geser %s nggak pas di relnya" % (nama, c["k"])
    G_ = sorted((c["k"] + (c.get("d", (0, 0))[0],) for c in T["isi"] if j_rel(c)), key=lambda k: k[0]); tegak = [k for k in B if k[3] - k[1] > k[2] - k[0]]
    for p, q in zip(G_, G_[1:]):
        if p[4] == q[4]: assert pas(q[0] - p[2], CELAH_SISI), "%s: dua daun satu alur celahnya %g" % (nama, q[0] - p[2])
        else: assert p[2] - q[0] >= TUMPANG - .01, "%s: tumpang daun cuma %g" % (nama, p[2] - q[0])
    for x in (G_[0][0], G_[-1][2]) if G_ else (): assert any(k[0] - CELAH_SISI - 2 <= x <= k[2] + CELAH_SISI + 2 for k in tegak), "%s: ujung daun geser di %g nggak sampai kusen atau tiang" % (nama, x)
    return T


def j_rel(c): return c["j"] in ("geser", "mati") and bool(c.get("s", BATANG)) and c.get("rel", True)          # daun yang jalan atau berdiri di rel


class Sisi:
    """papan setempat satu sisi bukaan, lihat keterangan di atas"""
    def __init__(s, v, asal=(0, 0), arah_a=(1, 0), arah_b=(0, 1)): s.v, s.o, s.a, s.b = v, asal, arah_a, arah_b
    def q(s, a, b): return s.o[0] + a * s.a[0] + b * s.b[0], s.o[1] + a * s.a[1] + b * s.b[1]
    def poli(s, p, w=None, **k): s.v.poli([s.q(*t) for t in p], w, **k)
    def kotak(s, a0, b0, a1, b1, w=None, **k): s.poli(K4(a0, b0, a1, b1), w, **k)
    def garis(s, a0, b0, a1, b1, w, **k): s.v.garis(*s.q(a0, b0), *s.q(a1, b1), w, **k)
    def bulat(s, a, b, r, w=None, **k): s.v.bulat(*s.q(a, b), r, w, **k)
    def bidang(s, loops, isi=None, w=None, **k): s.v.bidang([[s.q(*t) for t in l] for l in loops], isi, w, **k)
    def arsir(s, loops, bahan): S.arsir_bahan(s.v, [[s.q(*t) for t in l] for l in loops], bahan)
    def T(s, a, b): return s.v.T(*s.q(a, b))


# ================================================================== DETAIL 1:5
def cincin(loops, t):
    """dinding profil setebal t mengelilingi gabungan loops, bagian tengahnya rongga"""
    U = unary_union([Polygon(l) for l in loops]); D = U.difference(U.buffer(-t, join_style=2)); o = []
    for p in getattr(D, "geoms", [D]): o += [list(p.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in p.interiors]
    return o


def profil(s, loops, isi=ALU, w=None, t=None):
    """aluminium kepotong. t = tebal dinding profil: tengahnya putih (rongga). Tanpa t: loops-nya sendiri yang jadi dinding"""
    if not t: s.bidang(gabung(loops), isi, w or G["kusen"]); return
    s.bidang(gabung(loops), "#fff", None); s.bidang(cincin(loops, t), isi, w or G["sedang"])


def karet(s, a0, b0, a1, b1): s.kotak(a0, b0, a1, b1, None, isi=KARET)


def sealant(s, a0, b0, a1, b1): s.kotak(a0, b0, a1, b1, G["arsir"], isi=SEALANT)


def kusen_alu(s, d0=50, d1=150, muka=None, celah=SEAL, henti=104, tebal_henti=12, sealant_=True, dua=False, tinggi_henti=12):
    """satu batang kusen aluminium. muka = letak muka dalamnya dari tepi bukaan, bawaannya celah sealant + lebar profil (celah=0: batang tengah, selebar profilnya aja). henti = letak bibir penahan daun (None = tanpa), karetnya di sisi daun. dua = bibirnya di dua sisi (batang tengah)"""
    muka = celah + MUKA if muka is None else muka
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kusen"):
        L = [K4(d0, celah, d1, muka)]
        if henti is not None: L.append(K4(henti, muka - 1, henti + tebal_henti, muka + tinggi_henti))
        if henti is not None and dua: L.append(K4(henti, celah - tinggi_henti, henti + tebal_henti, celah + 1))
        profil(s, L, t=2.4)
        if henti is not None and henti > d0 + 4:
            karet(s, henti - 4, muka + 5, henti, muka + tinggi_henti)
            if dua: karet(s, henti - 4, celah - tinggi_henti, henti, celah - 5)
        if sealant_ and celah:
            for a, b in ((d0, d0 + 9), (d1 - 9, d1)): sealant(s, a, 0, b, celah)


def daun_alu(s, d0=54, d1=100, b0=SEAL + MUKA + CELAH_AYUN, muka=None, kaca=5, sampai=None, bibir=16, tag="daun"):
    """satu batang daun: kotak profil, dua bibir penjepit kaca, karet, dan kacanya sampai b = sampai. d0-d1 tebal daun, b0 = tepi luar daun, muka = tepi dalam batangnya (bawaannya b0 + lebar batang)"""
    m = (d0 + d1) / 2; k = kaca / 2; muka = b0 + BATANG if muka is None else muka
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag(tag):
        if sampai is not None: kaca_iris(s, m - k, muka - GIGIT, m + k, sampai)
        profil(s, [K4(d0, b0, d1, muka - bibir)], DAUN, t=2.4); [s.kotak(p, muka - bibir, q, muka, G["sedang"], isi=DAUN) for p, q in ((d0, m - k - 4), (m + k + 4, d1))]
        karet(s, m - k - 4, muka - 7, m - k, muka); karet(s, m + k, muka - 7, m + k + 4, muka)
        if sampai is not None: karet(s, m - k, muka - bibir, m + k, muka - GIGIT)


def kaca_iris(s, a0, b0, a1, b1):
    """kaca kepotong"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kaca"): s.kotak(a0, b0, a1, b1, G["lihat"], isi="#cfe6f1")


def angkur(s, a, b_kepala=44, dalam=75, d=6, fisher=40):
    """sekrup dan fischer dari dalam profil ke dinding. a = letaknya di tebal dinding, dalam = panjang yang masuk dari tepi bukaan. a di tengah bahan yang dibor: minimal 40 dari tepi hebel atau beton, dan lepas dari bibir penahan daun"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("angkur"):
        s.kotak(a - 5, -dalam + 6, a + 5, -dalam + 6 + fisher, G["bantu"], isi="#dcdcdc")
        for i in range(1, 5): q = -dalam + 6 + fisher * i / 5; s.garis(a - 5, q, a + 5, q, G["arsir"])
        s.garis(a, -dalam, a, b_kepala - 34, G["kusen"], c="#222"); s.kotak(a - 7, b_kepala - 36, a + 7, b_kepala - 32, None, isi="#222")


def sekrup_kusen(s, a, plug="S8", panjang=None, lubang=None, pangkal=PANGKAL, tutup=None):
    """sekrup kusen aluminium ke dinding, ukuran sebenarnya. Kepalanya di dalam profil, di dinding yang menghadap tembok. Lubang bornya kelihatan, plugnya didorong sampai dasar lubang. tutup = letak muka kusen: lubang Ø12 tempat obeng masuk dan tutupnya ikut digambar"""
    P = PLUG[plug]; p, l, r = panjang or P["panjang"], lubang or P["lubang"], P["bor"] / 2; u = pangkal - p; n = P["plug"]
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("angkur"):
        s.kotak(a - r, -l, a + r, 0, G["arsir"], isi="#fff"); s.kotak(a - r - .7, -l + .5, a + r + .7, -l + .5 + n, G["bantu"], isi="#dcdcdc")
        for i in range(1, 5): q = -l + .5 + n * i / 5; s.garis(a - r - .7, q, a + r + .7, q, G["arsir"])
        s.garis(a, u, a, pangkal + .5, G["kusen"], c="#222"); s.kotak(a - 5.5, pangkal, a + 5.5, pangkal + 3.6, None, isi="#222")
        if tutup: s.kotak(a - 6, tutup - 3, a + 6, tutup + .6, G["arsir"], isi="#fff")


def angkur_tanam(s, a, t=6, dalam=43, bor=10, baut=8, kepala=5.5):
    """baut ke beton lewat angkur tanam (drop-in): selongsongnya dipukul masuk lubang bor, bautnya dari luar lewat pelat setebal t. b = 0 muka beton, betonnya di b negatif"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("angkur"):
        s.kotak(a - bor / 2 - .6, -dalam, a + bor / 2 + .6, 0, G["bantu"], isi="#fff"); s.kotak(a - bor / 2, -dalam + 1, a + bor / 2, -1, None, isi="#c3c8cd"); s.garis(a - bor / 2, -dalam * .42, a + bor / 2, -dalam * .42, G["arsir"])
        s.kotak(a - baut / 2, -dalam * .42, a + baut / 2, t, None, isi="#222"); s.kotak(a - baut * .85, t, a + baut * .85, t + 1.6, None, isi="#555"); s.kotak(a - baut * .8, t + 1.6, a + baut * .8, t + 1.6 + kepala, None, isi="#222")


def las(s, a, b, ka=1, kb=1, l=4):
    """las sudut kepotong: segitiga hitam di pojok (a, b), ka dan kb = arah dua kakinya"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("las"): s.poli([(a, b), (a + ka * l, b), (a, b + kb * l)], None, isi="#111")


def busa(s, a0, a1, b0, b1):
    """pengisi celah antara kusen dan dinding: mortar atau PU foam"""
    with s.v.K.lapis("HATCH"), s.v.K.tag("isian"): s.kotak(a0, b0, a1, b1, isi=W["screed"]); s.arsir([K4(a0, b0, a1, b1)], "screed")


def dinding_sisi(s, panjang, tebal=150, plester=25, bahan="hebel", ujung=True, w=.5):
    """dinding di balik tepi bukaan, ujungnya ikut diplester (ujung=True). b dari -panjang sampai 0"""
    K = s.v.K; e = -plester if ujung else 0
    with K.lapis("GARIS POTONG"), K.tag("dinding"):
        s.kotak(0, -panjang, tebal, 0, None, isi="#fff"); s.arsir([K4(plester, -panjang, tebal - plester, e)], bahan); s.poli([(plester, -panjang), (plester, e), (tebal - plester, e), (tebal - plester, -panjang)], G["bantu"], tutup=False)
        s.poli([(0, -panjang), (0, 0), (tebal, 0), (tebal, -panjang)], w, tutup=False)


def engsel_iris(s, a, b, lebar_=40, t=1.7, r=5.5):
    """engsel kupu kepotong melintang as: bulatan as di luar, dua daunnya masuk ke celah antara kusen dan daun. (a, b) = as engsel"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("engsel"):
        s.kotak(a, b - t - .2, a + lebar_, b - .2, None, isi="#111"); s.kotak(a, b + .2, a + lebar_, b + .2 + t, None, isi="#111"); s.bulat(a, b, r, G["lihat"], isi="#fff"); s.bulat(a, b, r * .4, None, isi="#000")


def engsel_tanam(s, a, b_kusen, b_daun, dalam=30, lebar_=22):
    """engsel tanam (concealed): satu kotak di dalam kusen, satu di dalam tepi daun, disambung lengan"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("engsel"):
        s.kotak(a, b_kusen - dalam, a + lebar_, b_kusen, G["sedang"], isi="#9aa1a8"); s.kotak(a, b_daun, a + lebar_, b_daun + dalam, G["sedang"], isi="#9aa1a8")
        m = a + lebar_ / 2; s.poli([(m - 6, b_kusen - 16), (m + 5, b_kusen - 16), (m + 6, b_daun + 16), (m - 5, b_daun + 16)], None, isi="#111")


def kunci_iris(s, a0, a1, b, dalam=85, tebal=15, kusen=None):
    """bodi kunci tanam di tengah tebal daun, pelat muka di tepi daun (b), lidah masuk ke kusen"""
    m = (a0 + a1) / 2; t = tebal / 2
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kunci"):
        s.kotak(m - t, b, m + t, b + dalam, G["sedang"], isi="#b9bec4"); s.kotak(m - t - 3, b, m + t + 3, b + 3, None, isi="#222"); s.kotak(m - 5, b - 14, m + 5, b, None, isi="#222")
        if kusen is not None: s.kotak(m - t - 3, kusen - 2, m + t + 3, kusen, None, isi="#222")


def gagang_tuas(s, a, b, arah=1, muka=1, panjang=120, tonjol=52):
    """gagang tuas dari atas: roset, leher, tuas. a = muka daun, muka = 1 kalau keluarnya ke a positif. arah = arah tuas terhadap b (menjauhi tepi daun = 1)"""
    q = lambda x: a + muka * x
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("gagang"):
        s.kotak(q(0), b - 26, q(9), b + 26, G["sedang"], isi="#d4d7da"); s.kotak(q(9), b - 9, q(tonjol - 16), b + 9, G["sedang"], isi="#d4d7da")
        x0, x1 = sorted((b - arah * 10, b + arah * panjang)); s.kotak(q(tonjol - 18), x0, q(tonjol), x1, G["sedang"], isi="#d4d7da")


def knip(s, a, b):
    """kunci kait pegas buat jungkit tinggi: badan di muka dalam daun, lidahnya nyantol di belakang bibir kusen"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kunci"): s.kotak(a, b - 11, a + 19, b + 13, G["sedang"], isi="#d4d7da"); s.kotak(a + 16.5, b - 27, a + 20, b - 8, None, isi="#111"); s.kotak(a + 19, b - 3, a + 25, b + 5, G["sedang"], isi=GELAP)


def hak_angin(s, b, sisi="tutup"):
    """hak angin jungkit kepotong waktu daunnya tertutup: dudukan di batang bawah daun, batang 200 yang rebah di atasnya, dan pin di kusen sisi. b = tepi bawah lubang kusen"""
    (p, q), (k, l) = HAK_DAUN, HAK_KUSEN
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("hak angin"):
        s.kotak(100, b + q - 9, 103, b + q + 9, None, isi="#333"); s.kotak(103, b + q - 2, p + 5, b + q + 2, G["arsir"], c="#333", isi="#e6c9c9"); s.kotak(p - 5, b + q + 2, p + 5, b + q + 5, G["arsir"], c="#333", isi="#333"); s.bulat(p, b + q + 3.5, 2.2, None, isi="#fff")
        s.bulat(k, b + l, 3.2, G["bantu"], c="#333", isi="#fff"); s.bulat(k, b + l, 1, None, isi="#333")


def gagang_ayun(s, a, b):
    """gagang jendela ayun (rambuncis) di muka dalam daun: dudukan, leher, tuas, dan lidah yang nyantol di bibir kusen. a muka dalam daun, b tengah batang daun"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("gagang"):
        s.kotak(a, b - 11, a + 8, b + 11, G["sedang"], isi=GELAP); s.kotak(a + 8, b - 5, a + 30, b + 5, G["sedang"], isi="#fff"); s.kotak(a + 30, b - 8, a + 42, b + 8, G["sedang"], isi=GELAP); s.kotak(a + 16, b - 30, a + 21, b - 5, None, isi="#000")


def roda(s, a, b, r=11):
    """roda daun geser di dalam rongga bawah daun, jalan di rel"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("roda"): s.bulat(a, b, r, G["lihat"], isi="#fff"); s.bulat(a, b, 3, None, isi="#000")


def dynabolt(s, a, b, dalam=70, kepala=8, d=5):
    """baut angkur ke beton. (a, b) di muka beton, batangnya ke arah b negatif"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("angkur"):
        s.kotak(a - d / 2, b - dalam, a + d / 2, b + kepala, None, isi="#222"); s.kotak(a - d, b - dalam, a + d, b - dalam + 16, None, isi="#222"); s.kotak(a - 8, b, a + 8, b + kepala - 2, G["arsir"], isi="#222")


def papan(s, a0, b0, a1, b1, isi=PAPAN, w=None):
    """papan, multipleks, GRC, atau gypsum kepotong"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("papan"): s.kotak(a0, b0, a1, b1, w or G["sedang"], isi=isi)


def hollow(s, a0, b0, a1, b1, t=2.5, w=None, isi="#fff"):
    """hollow baja atau aluminium kepotong, tebal pipanya kelihatan"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("hollow"): s.kotak(a0, b0, a1, b1, w or G["kusen"], isi=isi); s.kotak(a0 + t, b0 + t, a1 - t, b1 - t, G["arsir"])


def tumpuk(L, x, y, skala, x0, x1, ruas, celah=3.2):
    """satu benda panjang digambar beberapa ruas, di antaranya dipotong. ruas: [(bawah, atas), ...] mm dari ruas paling atas. Kembali [(Pandang, (x0, bawah, x1, atas)), ...] dan y paling bawah"""
    o = []
    for z0, z1 in ruas:
        v = Pandang(L, x - x0 / skala, y + z1 / skala, skala, naik=True); o.append((v, (x0, z0, x1, z1))); y += (z1 - z0) / skala + celah
    return o, y - celah


def jajar(L, x, y, skala, y0, y1, ruas, celah=3.2):
    """sama dengan tumpuk, tapi ruasnya ke samping: ruas [(kiri, kanan), ...]. y0 bawah, y1 atas"""
    o = []
    for u0, u1 in ruas:
        v = Pandang(L, x - u0 / skala, y + y1 / skala, skala, naik=True); o.append((v, (u0, y0, u1, y1))); x += (u1 - u0) / skala + celah
    return o, x - celah


def patah(L, v, kotak, sisi, lebih=1.5):
    """garis batas gambar yang diteruskan di sisi jendela ruas: atas, bawah, kiri, kanan"""
    x0, y0, x1, y1 = v.X(kotak[0]), v.Y(kotak[3]), v.X(kotak[2]), v.Y(kotak[1])
    for q in sisi:
        if q == "atas": S.garis_putus(L, x0 - lebih, y0, x1 + lebih, y0)
        elif q == "bawah": S.garis_putus(L, x0 - lebih, y1, x1 + lebih, y1)
        elif q == "kiri": S.garis_putus(L, x0, y0 - lebih, x0, y1 + lebih)
        else: S.garis_putus(L, x1, y0 - lebih, x1, y1 + lebih)


def luar_dalam(L, x, y, xd, yd, luar="LUAR", dalam_="DALAM", latar=True):
    """tanda sisi luar dan dalam, wajib di denah irisan dan potongan"""
    with L.lapis("TEKS"), L.tag("luar dalam"): L.teks(luar, x, y, H["ukuran"], "cc", b=True, latar=latar); L.teks(dalam_, xd, yd, H["ukuran"], "cc", b=True, latar=latar)


def ambang_miring(s, panjang, tebal=150, plester=25, kusen=50, turun=5, bahan="hebel", w=.5):
    """puncak dinding di bawah jendela: bagian luar di depan kusen turun ke luar, plesternya ikut"""
    K = s.v.K
    with K.lapis("GARIS POTONG"), K.tag("dinding"):
        P = [(0, -panjang), (0, -turun), (kusen, 0), (tebal, 0), (tebal, -panjang)]; i = [(plester, -panjang), (plester, -plester - turun * .5), (kusen, -plester), (tebal - plester, -plester), (tebal - plester, -panjang)]
        s.poli(P, None, isi="#fff"); s.arsir([i], bahan); s.poli(i, G["bantu"], tutup=False); s.poli(P, w, tutup=False)


def pelat_ambang(s, kusen=50, lewat=20, turun=5, bibir=14, masuk=18):
    """pelat aluminium di ambang luar: diselipin ke bawah kusen, miring ke luar, lewat muka dinding, bibirnya turun supaya air netes bebas"""
    k = turun / kusen; z = lambda a: 2.2 - (kusen - a) * k
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kusen"):
        s.poli([(kusen + masuk, 2.2), (kusen, 2.2), (-lewat, z(-lewat)), (-lewat, z(-lewat) - bibir), (-lewat + 5, z(-lewat) - bibir)], G["kusen"], tutup=False)
        sealant(s, kusen - 1, 2.8, kusen + 8, 5.5)


def rel(s, jalur, lebar_=150, tinggi=50, dalam=ALUR[0], rusuk=14, t=3, celah=SEAL, a0=0, air=False):
    """profil rel daun geser: kotak aluminium dengan alur. jalur: [(kiri, kanan), ...]. b = 0 di dudukannya, alur kebuka di b = tinggi. rusuk = tinggi jalan roda di tengah alur (None = tanpa, buat rel atas).
    air = lubang Ø8 dua tingkat: di dasar tiap alur, lalu di dinding luar ruang bawahnya. Aslinya nggak segaris (geser 250), di potongan digambar dua-duanya bareng panah jalan airnya"""
    h = tinggi; L = [K4(a0, celah, a0 + lebar_, celah + t), K4(a0, celah, a0 + t, h), K4(a0 + lebar_ - t, celah, a0 + lebar_, h)]; a = a0
    for i, (p, q) in enumerate(jalur):
        k, l = p - min(t, p - jalur[i - 1][1] if i else t), q + min(t, jalur[i + 1][0] - q if i + 1 < len(jalur) else t); L += [K4(a, h - t, p, h), K4(k, h - dalam - t, p, h), K4(q, h - dalam - t, l, h), K4(k, h - dalam - t, l, h - dalam)]; a = q          # dinding di antara dua alur setebal sela alurnya
        if rusuk: m = (p + q) / 2; L.append(K4(m - 1.5, h - dalam - 1, m + 1.5, h - dalam + rusuk))
    L.append(K4(a, h - t, a0 + lebar_, h))
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kusen"):
        profil(s, L, ALU, G["bantu"])
        for a, b in (((a0, a0 + 9), (a0 + lebar_ - 9, a0 + lebar_)) if celah else ()): sealant(s, a, 0, b, celah)
    if air: lubang_air(s, [p for p, _ in jalur], h - dalam, t, a0, celah + t)


def lubang_air(s, alur, dasar, t=3, a0=0, b0=8, d=8, warna="#1f78c1"):
    """lubang buang air rel: Ø8 di dasar tiap alur (b = dasar) dan Ø8 di dinding luar (a = a0, dari b0 ke atas), plus panah jalan airnya"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("lubang air"):
        for p in alur:
            s.kotak(p + 2, dasar - t - .4, p + 2 + d, dasar + .4, None, isi="#fff"); [s.garis(x, dasar - t, x, dasar, G["lihat"]) for x in (p + 2, p + 2 + d)]
        s.kotak(a0 - .4, b0, a0 + t + .4, b0 + d, None, isi="#fff"); [s.garis(a0, y, a0 + t, y, G["lihat"]) for y in (b0, b0 + d)]
    with s.v.K.lapis("NOTASI"), s.v.K.tag("jalan air"):
        m = b0 + d / 2
        for p in alur: x = p + 2 + d / 2; s.garis(x, dasar + 5, x, m, G["sedang"], c=warna)
        (x0, y0), (x1, y1) = s.T(a0, m), s.T(a0 - 14, m); s.garis(max(alur) + 2 + d / 2, m, a0 - 9, m, G["sedang"], c=warna); S.kepala_panah(s.v.K, x1, y1, math.atan2(y1 - y0, x1 - x0), c=warna)


def kusen_geser(s, jalur, d0=50, d1=150, sirip=12, t=2.4, karet_=()):
    """kusen sisi daun geser: kotak 45 dengan sirip segaris bibir alur, ujung daun masuk di antara sirip. jalur sama dengan rel. karet_ = [(kiri, kanan), ...] daun yang ketemu kusen: celahnya diisi karet"""
    m = SEAL + MUKA; r = [q for p in jalur for q in p]; L = [K4(d0, SEAL, d1, m), K4(max(d0, r[0] - t), m, r[0], m + sirip), K4(r[-1], m, min(d1, r[-1] + t), m + sirip)] + [K4(a, m, b, m + sirip) for a, b in zip(r[1:-1:2], r[2:-1:2])]
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kusen"):
        profil(s, gabung(L), t=t); [sealant(s, a, 0, b, SEAL) for a, b in ((d0, d0 + 9), (d1 - 9, d1))]
        for a, b in karet_: q = (a + b) / 2; karet(s, q - 7, m, q + 7, m + CELAH_SISI)


def daun_geser(s, a0, a1, b0, muka=None, kaca=8, sampai=None, roda_=None, sikat=None, r=8.5):
    """batang daun geser kepotong: rongga bawahnya kebuka buat roda. b0 = ujung batang di dalam alur, muka = tepi kaca (bawaannya b0 + lebar batang). roda_ = letak pusat roda, r = jari-jarinya. sikat = letak sikat debu"""
    m = (a0 + a1) / 2; k = kaca / 2; t = 2.6; muka = b0 + BATANG if muka is None else muka
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("daun"):
        if sampai is not None: kaca_iris(s, m - k, muka - 12, m + k, sampai)
        profil(s, [K4(a0, b0, a0 + t, muka), K4(a1 - t, b0, a1, muka), K4(a0, muka - 18, a1, muka - 18 + t), K4(a0, muka - t, m - k - 2.5, muka), K4(m + k + 2.5, muka - t, a1, muka)], DAUN, G["bantu"])
        karet(s, m - k - 2.5, muka - 10, m - k, muka + 1); karet(s, m + k, muka - 10, m + k + 2.5, muka + 1)
        if roda_ is not None: roda(s, m, roda_, r)
        if sikat is not None:
            for a, d in ((a0, -1), (a1, 1)): s.kotak(a, sikat - 3, a + d * 4, sikat + 3, None, isi="#555")


def kasa(s, a, b0, b1, arah=1, siku=None):
    """kasa nyamuk magnet kepotong: bingkai di dua ujung, strip magnet di belakangnya, jaring di tengah. siku = (bawah, atas): dudukan siku besi 20x20x2 penerimanya, kaki tegaknya nempel magnet, kaki satunya disekrup ke dudukan"""
    if siku:
        with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("penerima kasa"):
            for y, l in zip(siku, (1, -1)):
                p = lambda *q: [(a + arah * x, y + l * z) for x, z in q]; s.poli(p((10, 0), (30, 0), (30, 2), (12, 2), (12, 20), (10, 20)), G["bantu"], isi="#fff")
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kasa"):
        for p, q in ((b0, b0 + 18), (b1 - 18, b1)): s.kotak(a, p, a + arah * 7, q, G["sedang"], isi=DAUN); s.kotak(a + arah * 7, p, a + arah * 10, q, None, isi="#111")
        s.garis(a + arah * 3.5, b0 + 18, a + arah * 3.5, b1 - 18, G["bantu"], pola="halus")


def daun_panel(s, a0, a1, b0, b1, rangka=40, kulit=6, lapis_=HPL, takik=None, papan_=None, busa_=False):
    """daun pintu rata: rangka aluminium di tepi, isi honeycomb (busa_ = isi papan busa), papan dan lapisannya di dua muka. takik = (tebal, dalam) takikan di muka luar buat pintu yang rata di sisi dorong"""
    K = s.v.K; P = K4(a0, b0, a1, b1)
    if takik: P = [(a0, b0 + takik[1]), (a0 + takik[0], b0 + takik[1]), (a0 + takik[0], b0), (a1, b0), (a1, b1), (a0, b1)]
    with K.lapis("GARIS POTONG"), K.tag("daun"):
        s.poli(P, None, isi="#fff"); q = b0 + (takik[1] if takik else 0)
        if busa_: s.kotak(a0 + kulit, b0 + rangka, a1 - kulit, b1, None, isi="#f6f2e6"); s.arsir([K4(a0 + kulit, b0 + rangka, a1 - kulit, b1)], "plur")
        for i in range(0 if busa_ else int((b1 - b0 - rangka) / 14) + 2): c = b0 + rangka + i * 14; s.poli([(a0 + kulit, c), (a0 + kulit + (a1 - a0 - 2 * kulit) / 2, c + 7), (a1 - kulit, c)], G["arsir"], c="#9a9a9a", tutup=False)
        s.kotak(a0 + kulit, b0 + (takik[1] if takik else 2), a1 - kulit, b0 + rangka, G["sedang"], isi=DAUN); s.kotak(a0 + kulit + 2, b0 + (takik[1] if takik else 2) + 2, a1 - kulit - 2, b0 + rangka - 2, G["arsir"], isi="#fff")
        for x, d in ((a0, 1), (a1, -1)): b = q if d == 1 else b0; s.kotak(x, b, x + d * kulit, b1, G["bantu"], isi=papan_ or PAPAN); s.kotak(x, b, x + d * 1.4, b1, None, isi=lapis_)
        s.poli(P, G["lihat"])


def kanal_u(s, a, b, dalam=20, lebar_=14, t=2):
    """profil U penjepit kaca, kebuka ke arah b positif. a = tengah kaca"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kusen"): profil(s, [K4(a - lebar_ / 2, b, a + lebar_ / 2, b + t), K4(a - lebar_ / 2, b, a - lebar_ / 2 + t, b + dalam), K4(a + lebar_ / 2 - t, b, a + lebar_ / 2, b + dalam)], ALU, G["bantu"])


def kaca_jepit(s, a, b, tebal=8, sampai=300, dalam=20, ganjal=4, lebar_=14):
    """kaca tanpa rangka di dalam profil U: karet ganjal di ujung, sealant dua sisi di bibir U"""
    k = tebal / 2; kanal_u(s, a, b, dalam, lebar_)
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kaca"):
        kaca_iris(s, a - k, b + 2 + ganjal, a + k, sampai); karet(s, a - k, b + 2, a + k, b + 2 + ganjal)
        for x0, x1 in ((a - lebar_ / 2 + 2, a - k), (a + k, a + lebar_ / 2 - 2)): sealant(s, x0, b + dalam - 6, x1, b + dalam + 2)


def kayu(s, loops, w=None, isi=KAYU):
    """kayu solid kepotong: isi warna kayu dan arsir serat ujungnya"""
    g = gabung(loops)
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kayu"): s.bidang(g, isi, None); s.arsir(g, "kayu"); s.bidang(g, None, w or G["kusen"])


def daun_papan(s, a0, a1, b0, b1, papan_=10, klos=40, rangka=30, lebar_=90, t=2, awal=None):
    """daun pintu kayu rata: rangka hollow di tengah, klos kayu di tepi buat sekrup engsel dan rumah kunci, papan kayu lidah alur di dua muka. b0 = tepi daun, b1 = batas gambar. klos=0 dan lebar_=None: potongan tegak, papannya menerus. awal = letak sambungan papan pertama"""
    K = s.v.K; m0, m1 = a0 + papan_, a1 - papan_
    with K.lapis("GARIS POTONG"), K.tag("daun"): s.kotak(a0, b0, a1, b1, None, isi="#fff")
    if klos: kayu(s, [K4(m0, b0, m1, b0 + klos)], G["sedang"])
    hollow(s, m0, b0 + klos, m1, b0 + klos + rangka, t, G["sedang"])
    for x in (a0, m1): kayu(s, [K4(x, b0, x + papan_, b1)], G["sedang"], ULIN)
    with K.lapis("GARIS POTONG"), K.tag("daun"):
        if lebar_:
            q = b0 + lebar_ if awal is None else awal
            while q < b1 - 2:
                for x in (a0, m1): s.poli([(x, q), (x + papan_ * .33, q), (x + papan_ * .33, q - 5), (x + papan_ * .67, q - 5), (x + papan_ * .67, q), (x + papan_, q)], G["bantu"], tutup=False)
                q += lebar_
        s.kotak(a0, b0, a1, b1, G["lihat"])


# badan kunci pintar: lebar, tinggi, poros tuas dari ujung bawah, tebal badan, panjang tuas dari poros, tonjolan tuas dari muka daun. Ukuran lain: lewat u=dict(...)
PINTAR = dict(l=66, h=320, turun=115, t=33, tuas=127, tonjol=86)


def kunci_pintar_depan(v, x, y, arah=1, luar=True, u=None):
    """kunci pintar dari depan. (x, y) = poros tuas, arah = arah tuas (1 ke kanan). luar=False: sisi dalam, tanpa papan sandi dan lubang kunci"""
    u = u or PINTAR; l = u["l"] / 2; y0, y1 = y - u["turun"], y - u["turun"] + u["h"]; b = y + 78
    v.kbulat(x - l, y0, x + l, y1, 12, G["sedang"], isi="#d4d7da")
    if luar:
        v.kbulat(x - l + 5, b, x + l - 5, y1 - 5, 9, G["bantu"], isi="#2b2f33")
        if v.skala <= 10: [v.bulat(x + (i - 1) * 17, b + 22 + j * 19, 5.5, None, isi="#c9ced3") for i in range(3) for j in range(4)]
        v.kotak(x - 4, y - 66, x + 4, y - 42, None, isi="#222")
    v.bulat(x, y, 15, G["bantu"], isi="#aeb4ba"); p, q = sorted((x - arah * 11, x + arah * u["tuas"])); v.kbulat(p, y - 11, q, y + 11, 8, G["bantu"], isi="#3a3f44")


def kunci_pintar_sisi(v, x, y, l, u=None):
    """kunci pintar dari samping, di potongan tegak. x = muka daun, l = 1 kalau badannya ke x positif, y = poros tuas"""
    u = u or PINTAR; k = lambda a, b, y0, y1, w, isi: v.kotak(min(x + l * a, x + l * b), y0, max(x + l * a, x + l * b), y1, w, isi=isi)
    k(0, u["t"], y - u["turun"], y - u["turun"] + u["h"], G["bantu"], "#d4d7da"); k(u["t"], u["tonjol"] - 18, y - 9, y + 9, None, "#333"); k(u["tonjol"] - 18, u["tonjol"], y - 11, y + 11, G["bantu"], "#333")


def kunci_pintar_atas(s, a0, a1, b, arah=1, u=None):
    """kunci pintar dari atas, 1:5: badan di dua muka daun (a0 dan a1), poros tembus, dan dua tuas. b = poros, arah = arah tuas terhadap b"""
    u = u or PINTAR; l = u["l"] / 2
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("kunci"):
        s.kotak(a0, b - 5, a1, b + 5, None, isi="#333")
        for m, k in ((a0, -1), (a1, 1)):
            q = lambda x: m + k * x
            for x0, x1, y0, y1, isi in ((0, u["t"], b - l, b + l, "#d4d7da"), (u["t"], u["tonjol"] - 18, b - 9, b + 9, "#aeb4ba"), (u["tonjol"] - 18, u["tonjol"], b - arah * 11, b + arah * u["tuas"], "#8d949b")):
                s.kotak(min(q(x0), q(x1)), min(y0, y1), max(q(x0), q(x1)), max(y0, y1), G["sedang"], isi=isi)


# ================================================================== GAMBAR TIPE 1:25
# satu tipe = dict(w, h, d=(muka luar kusen, muka dalam), batang=[(u0, z0, u1, z1)], isi=[daun]). u dari kiri dilihat dari luar, z dari tepi bawah bukaan.
# daun = dict(j=ayun|jungkit|geser|mati, k=(u0, z0, u1, z1), s=lebar batang (0 = tanpa rangka), e=sisi engsel, ke=arah geser 1/-1, d=(tebal daun di dalam dinding), g=tinggi gagang, n=jumlah engsel, t=[tulisan])
# daun pintu masif = dict(j="pintu", k, e, d=(muka luar, muka dalam), buka="dalam"|"luar", lapis=bahan mukanya, g=tinggi gagang, gt=jarak gagang dari tepi daun, kn=tinggi lubang kunci (None kalau satu badan), n=jumlah engsel, bawah=celah ke lantai, sudut=sudut bukaan di denah, gagang="pintar" = kunci pintar dua muka, atas=celah atas daun). panel = dict(j="panel", k, lapis): papan rata muka kusen, menutup kusennya
# T["warna"], T["warna_henti"] = warna kusen dan bibir penahannya kalau bukan aluminium
BINGKAI, KUSEN25 = "#e3e6e9", "#cfd4d9"
MUKA_DAUN = {"hpl": ("#f3e6d2", "#cdb08a", 1.35), "ulin": ("#dcc09a", "#a9814f", .8), "pvc": ("#f4f5f6", None, 0), "besi": ("#dfe2e5", None, 0), "cat": ("#f4f1ea", None, 0)}          # bahan muka daun: (isi, warna garis serat, jaraknya mm kertas)


def muka_daun(v, a, b, e, f, lapis, tegak=True):
    """muka daun atau panel masif di tampak: isi warna bahan dan garis seratnya"""
    isi, c, j = MUKA_DAUN[lapis]
    with v.K.lapis("HATCH"), v.K.tag("daun"):
        v.kotak(a, b, e, f, None, isi=isi)
        if c: v.arsir([K4(a, b, e, f)], 90 if tegak else 0, j, c=c)


def _titik_engsel(a, b, n):
    p = 180 if b - a > 700 else (b - a) * .2; return [a + p + (b - a - 2 * p) * i / (n - 1) for i in range(n)] if n > 1 else [(a + b) / 2]


def panah_geser(v, x, y, l, ke):
    """panah arah geser. ke = 1 ke kanan, -1 ke kiri, 0 dua arah"""
    v.garis(x - l / 2, y, x + l / 2, y, G["sedang"])
    for q in ((ke,) if ke else (1, -1)): S.kepala_panah(v.K, *v.T(x + q * l / 2, y), 0 if q > 0 else math.pi)


def gagang_depan(v, x, y, ke, kunci=None):
    """gagang tuas dari depan: roset, tuas ke arah engsel (ke = 1: engsel di kiri), lubang kunci di bawahnya"""
    v.bulat(x, y, 26, G["bantu"], isi="#d4d7da"); a, b = sorted((x + ke * 9, x - ke * 122)); v.kotak(a, y - 10, b, y + 10, G["bantu"], isi="#333")
    if kunci: v.bulat(x, kunci, 23, G["bantu"], isi="#d4d7da"); v.bulat(x, kunci, 8, None, isi="#222")


def tampak(v, T, z=0, u=0, tulis=True, balik=False):
    """tampak kusen dari luar. z = letak tepi bawah bukaan. balik=True: dilihat dari dalam"""
    K = v.K; W_ = T["w"]; q = (lambda k: (u + W_ - k[2], z + k[1], u + W_ - k[0], z + k[3])) if balik else (lambda k: (u + k[0], z + k[1], u + k[2], z + k[3])); m = {"kiri": "kanan", "kanan": "kiri"} if balik else {}
    for c in sorted(T["isi"], key=lambda c: -c.get("d", (0,))[0] * (-1 if balik else 1)):
        a, b, e, f = q(c["k"]); s = c.get("s", 50)
        if c["j"] == "dinding":
            with K.lapis("SANITAIR"), K.tag("dinding 50"): v.kotak(a, b, e, f, G["lihat"], isi="#fff")
            continue
        if c["j"] == "kasa":
            with K.lapis("HATCH"), K.tag("kasa"): v.arsir([K4(a, b, e, f)], 45, .9, c="#8a8a8a"); v.arsir([K4(a, b, e, f)], 135, .9, c="#8a8a8a")
            with K.lapis("SANITAIR"), K.tag("kasa"): v.bidang([K4(a, b, e, f), K4(a + 18, b + 18, e - 18, f - 18)[::-1]], BINGKAI, G["bantu"])
            continue
        if c["j"] == "panel": continue
        if c["j"] == "pintu":
            muka_daun(v, a + 4, b + c.get("bawah", 10), e - 4, f - 4, c.get("lapis", "hpl"))
            with K.lapis("SANITAIR"), K.tag("daun"): v.kotak(a, b, e, f, G["bantu"]); v.kotak(a + 4, b + c.get("bawah", 10), e - 4, f - 4, G["lihat"])
            continue
        a, b, e, f = q(luar_daun(c)); S.kaca_depan(v, a + s, b + s, e - s, f - s); r = s or (0 if c.get("lepas") else LIS)                      # daun di rel: tepi atas bawahnya ketutup kusen, kaca mati: lis 12 keliling
        with K.lapis("SANITAIR"), K.tag("kusen"): v.bidang([K4(a, b, e, f), K4(a + r, b + r, e - r, f - r)[::-1]], BINGKAI, None); v.kotak(a, b, e, f, G["lihat"]); v.kotak(a + r, b + r, e - r, f - r, G["lihat" if s else "arsir"])
    with K.lapis("SANITAIR"), K.tag("kusen"):
        zp = min([c["k"][1] for c in T["isi"] if c["j"] == "panel"] or [T["h"] + 1]); B = [(k[0], k[1], k[2], min(k[3], zp)) for k in T["batang"] if k[1] < zp]          # panel menutup kusen di belakangnya
        if B: v.bidang(gabung([K4(*q(k)) for k in B]), T.get("warna", KUSEN25), G["lihat"])
    for c in (c for c in T["isi"] if c["j"] == "panel"):
        a, b, e, f = q(c["k"]); muka_daun(v, a, b, e, f, c.get("lapis", "hpl"))
        with K.lapis("SANITAIR"), K.tag("daun"): v.kotak(a, b, e, f, G["lihat"])
    for c in T["isi"]:
        a, b, e, f = q(luar_daun(c)); s = c.get("s", 50); j = c["j"]; h = m.get(c.get("e"), c.get("e")); cx, cz = (a + e) / 2, (b + f) / 2
        with K.lapis("NOTASI"), K.tag("jendela:arah"):
            if j in ("ayun", "lipat", "pintu"): x, y = (a, e) if h == "kiri" else (e, a); v.poli([(y, f), (x, cz), (y, b)], G["bantu"], tutup=False, pola="putus")
            elif j == "jungkit": v.poli([(a, b), (cx, f), (e, b)], G["bantu"], tutup=False, pola="putus")
            elif j == "geser":
                r = c["ke"] * (-1 if balik else 1); l = min(320, (e - a) * .3); panah_geser(v, cx, b + (f - b) * c.get("panah", .36), l, r)
        with K.lapis("SANITAIR"), K.tag("engsel"):
            if j in ("ayun", "lipat") and c.get("n", 3): x = a if h == "kiri" else e; [v.kotak(x - 11, y - 50, x + 11, y + 50, G["bantu"], isi="#444") for y in _titik_engsel(b, f, c.get("n", 3))]
            elif j == "pintu" and c.get("n", 4): x = a if h == "kiri" else e; sembunyi = (c.get("buka", "dalam") == "dalam") != balik; [v.kotak(x - 12, y - 63, x + 12, y + 63, G["bantu"], **(dict(pola="halus") if sembunyi else dict(isi="#444"))) for y in _titik_engsel(b + c.get("bawah", 10), f, c.get("n", 4))]          # putus-putus = di balik daun, tidak kelihatan dari sisi ini
            elif j == "jungkit": [v.kotak(x - 50, f - 11, x + 50, f + 11, G["bantu"], isi="#444") for x in _titik_engsel(a, e, c.get("n", 2))]
        with K.lapis("SANITAIR"), K.tag("gagang"):
            if "g" in c:
                y = z + c["g"]
                if j == "pintu":
                    r = 1 if h == "kiri" else -1; x = (e if h == "kiri" else a) - r * (4 + c.get("gt", 100))
                    if c.get("gagang") == "pintar": kunci_pintar_depan(v, x, y, -r, not balik)
                    else: gagang_depan(v, x, y, r, z + c["kn"] if c.get("kn") else None)
                if j == "ayun": x = (e - s / 2) if h == "kiri" else (a + s / 2); v.kotak(x - 12, y - 65, x + 12, y + 65, G["bantu"], isi="#222")
            if j == "jungkit" and c.get("knip", 1): [v.kotak(x - 30, b + s / 2 - 12, x + 30, b + s / 2 + 12, G["bantu"], isi="#222") for x in [a + (e - a) * (2 * i + 1) / (2 * c.get("knip", 1)) for i in range(c.get("knip", 1))]]
    for n, w, isi in (("kunci", 11, "#222"), ("tarik", 9, "#fff")):
        with K.lapis("SANITAIR"), K.tag("gagang"):
            for x, y in T.get(n, ()): x = W_ - x if balik else x; v.kotak(u + x - w, z + y - 60, u + x + w, z + y + 60, G["bantu"], isi=isi)
    for c in T["isi"]:
        a, b, e, f = q(c["k"]); cx = (a + e) / 2
        if tulis and c.get("t"):
            x, y = v.T(cx, b + (f - b) * c.get("ty", .5))
            with K.lapis("TEKS"), K.tag("nama daun"): [K.teks(p, x, y + (i - (len(c["t"]) - 1) / 2) * 2.7, H["ukuran"], "cc", latar=True) for i, p in enumerate(c["t"])]


def satu_sisi(nilai, n): return nilai[n] if isinstance(nilai, (tuple, list)) else nilai          # satu nilai buat dua sisi, atau (sisi awal, sisi akhir)


def iris(v, T, sumbu, di, m, sisi=(True, True)):
    """bagian kusen yang kepotong. sumbu = "u": potongan tegak di u = di, jalan sepanjang z. sumbu = "z": irisan datar di z = di, jalan sepanjang u. m(t, d) = titik di papan, t sepanjang bukaan, d dalamnya dinding.
    Kusen, bibir penahan, karet, daun, kaca, sealant, dan angkur ikut. sisi = angkur di ujung awal dan akhir. ak = letak angkur di tebal dinding: satu angka, atau (sisi awal, sisi akhir) kalau besi kolomnya bikin dua sisinya beda. plug = S6 atau S8, boleh beda tiap sisi juga. ak_atas, ak_bawah, plug_atas, plug_bawah kalau kepala atau ambangnya beda, misalnya di bawah janggutan"""
    K = v.K; i, j, r, s_ = (0, 2, 1, 3) if sumbu == "u" else (1, 3, 0, 2); d0, d1 = T["d"]; tot = max([k[3] for k in T["batang"]] or [T["h"]]) if sumbu == "u" else T["w"]; ck = T.get("celah_" + sumbu, T.get("celah", SEAL)); lihat = G["lihat"]
    q = lambda a, b, p, o, w, isi, c="#000": v.poli([m(a, p), m(b, p), m(b, o), m(a, o)], w, c=c, isi=isi)
    with K.lapis("GARIS POTONG"), K.tag("kusen"):
        for k in T["batang"]:
            if not k[i] < di < k[j]: continue
            a, b = k[r], k[s_]; e, f = k[4] if len(k) > 4 else (d0, d1); a0 = a + (ck if a <= 0 else 0); b0 = b - (ck if b >= tot else 0); q(a0, b0, e, f, G["kusen"], T.get("warna", KUSEN25))
            for ujung, g, l in ((a, a0, -1), (b, b0, 1)):
                if (l < 0 and ujung <= 0) or (l > 0 and ujung >= tot):
                    if ck: [q(ujung, g, x, y, None, "#6b6b6b") for x, y in ((e, e + 8), (f - 8, f))]
        for n, (t, l) in enumerate(((0, 1), (tot, -1))):
            if not sisi[n] or (n and sumbu == "u" and tot < T["h"]) or not any(k[i] < di < k[j] and (k[r] <= 0 if n == 0 else k[s_] >= tot) for k in T["batang"]): continue
            c, p_ = satu_sisi(T.get("ak", d0 + 28), n), satu_sisi(T.get("plug", "S8"), n)
            if sumbu == "u": c, p_ = T.get(("ak_bawah", "ak_atas")[n], c), T.get(("plug_bawah", "plug_atas")[n], p_)
            P = PLUG[p_] if isinstance(p_, str) else p_; y = P["lubang"]; r_ = P["bor"] / 2 + 1; q(t - l * y, t - l * (y - P["plug"]), c - r_, c + r_, G["arsir"], "#fff"); v.garis(*m(t + l * 10, c), *m(t + l * (PANGKAL - P["panjang"]), c), G["sedang"]); q(t + l * 7, t + l * 12, c - 7, c + 7, None, "#111")
    for c in T["isi"]:
        k = c["k"]
        if not k[i] < di < k[j]: continue
        a, b = k[r], k[s_]; s = c.get("s", 50); J = c["j"]; p, o = c.get("d", (54, 100)); g = c.get("kaca", 5) / 2 + 1.5; tg = (p + o) / 2
        if J == "panel":
            with K.lapis("GARIS POTONG"), K.tag("daun"): [q(a, b, x, y, G["bantu"], PAPAN) for x, y in ((d0, d0 + 8), (d1 - 8, d1))]; [v.garis(*m(a, y), *m(b, y), G["bantu"], c=HPL) for y in (d0, d1)]
            continue
        if J == "pintu":
            dalam = c.get("buka", "dalam") == "dalam"; x0, x1 = (p - 16, p - 4) if dalam else (o + 4, o + 16); k0, k1 = (p - 4, p) if dalam else (o, o + 4)
            with K.lapis("GARIS POTONG"), K.tag("kusen"):
                for t_, l in () if not c.get("henti", 1) else ((a, 1), (b, -1)) if sumbu == "z" else ((b, -1),): q(t_, t_ + l * 14, x0, x1, G["bantu"], T.get("warna_henti", "#5f656b")); q(t_ + l * 5, t_ + l * 13, k0, k1, None, "#111")
            if sumbu == "u": daun_masif(v, [m(a + c.get("bawah", 10), p), m(b - c.get("atas", 4), p), m(b - c.get("atas", 4), o), m(a + c.get("bawah", 10), o)], **ISI_DAUN.get(c.get("lapis"), {}))
            continue          # di denah daun yang tertutup tidak digambar, supaya tidak tertukar dengan garis dinding
        if J in ("kasa", "dinding"): continue
        l = luar_daun(c); a1, b1 = l[r], l[s_]; k_ = BATANG - GIGIT if s else LONGGAR_LIS
        with K.lapis("GARIS POTONG"), K.tag("kaca"): q(a1 + k_, b1 - k_, tg - g, tg + g, G["bantu"], "#bfe0ee")
        with K.lapis("GARIS POTONG"), K.tag("daun"):
            if s:
                for x, y in ((a1, a1 + s), (b1 - s, b1)): q(x, y, p, o, lihat, "#fff")
            else:
                for x, y in ((a, a + LIS), (b - LIS, b)): [q(x, y, z, w, G["bantu"], KUSEN25) for z, w in ((tg - g - c.get("lis", 13), tg - g), (tg + g, tg + g + c.get("lis", 13)))]
            if J in ("ayun", "jungkit"):
                for x, l in ((a, 1), (b, -1)): q(x + l * 5, x + l * 12, o, o + 4, None, "#111"); q(x, x + l * 12, o + 4, o + 16, G["bantu"], "#5f656b")


ISI_DAUN = {"pvc": dict(warna=("#eef1f3", "#fff", "#c3c9cf")), "cat": dict(warna=("#efece4", "#fff", "#c3c9cf")), "ulin": dict(kulit=10, tepi=30, warna=(ULIN, "#fff", "#c3c9cf"))}          # susunan daun per bahan muka kalau beda dari daun HPL: tebal papan, lebar rangka, (warna papan, isi, rangka)


def daun_masif(v, P, kulit=6, tepi=40, warna=(PAPAN, "#fff", "#c3c9cf")):
    """irisan daun pintu di 1:25. P = empat sudutnya, sisi panjangnya P0 ke P1. Rangka di dua ujung, isi di tengah, papan di dua muka"""
    (ax, ay), (bx, by), _, (dx, dy) = P; l, t = math.hypot(bx - ax, by - ay), math.hypot(dx - ax, dy - ay); u, n = ((bx - ax) / l, (by - ay) / l), ((dx - ax) / t, (dy - ay) / t); f = lambda s, r: (ax + u[0] * s + n[0] * r, ay + u[1] * s + n[1] * r); q = lambda a, c, b, e: [f(a, c), f(b, c), f(b, e), f(a, e)]
    with v.K.lapis("GARIS POTONG"), v.K.tag("daun"): v.poli(P, None, isi=warna[0]); v.poli(q(0, kulit, l, t - kulit), G["arsir"], isi=warna[1]); [v.poli(q(a, kulit, a + tepi, t - kulit), G["arsir"], isi=warna[2]) for a in (0, l - tepi)]; v.poli(P, G["lihat"])
    return f, l, t


def sudut_tahan(jarak, panjang, sela): return math.degrees(math.acos((panjang - sela) / jarak))          # sudut buka daun yang berhenti di penahan dinding. jarak = dari as engsel, panjang = tonjolan penahannya, sela = muka daun ke dinding di engselnya


def daun_buka(c):
    """empat sudut daun pintu masif waktu dibuka sampai penahannya, di papan denah. Dipakai gambar denah dan penguji jarak daun ke alat di dinding"""
    a, _, e, _ = c["k"]; p, o = c.get("d", (100, 150)); s = 1 if c.get("buka", "dalam") == "dalam" else -1; g = 1 if c["e"] == "kiri" else -1; l, t = e - a - 8, o - p; th = math.radians(c.get("sudut", 90))
    kx, ky = (a + 2 if g > 0 else e - 2), (o if s > 0 else p) + 5 * s; ux, uy = math.cos(th) * g, math.sin(th) * s; nx, ny = math.sin(th) * g, -math.cos(th) * s; return [(kx + ux * x + nx * y, ky + uy * x + ny * y) for x, y in ((2, 5), (2 + l, 5), (2 + l, 5 + t), (2, 5 + t))]


def _pintu_buka(v, c):
    """daun pintu masif waktu dibuka di denah: daunnya kepotong, busur dari ujung daun ke kusen seberang, engsel, dan gagang dua muka"""
    a, _, e, _ = c["k"]; p, o = c.get("d", (100, 150)); s = 1 if c.get("buka", "dalam") == "dalam" else -1; g = 1 if c["e"] == "kiri" else -1; l, t = e - a - 8, o - p; th = math.radians(c.get("sudut", 90)); K = v.K
    kx, ky = (a + 2 if g > 0 else e - 2), (o if s > 0 else p) + 5 * s; ux, uy = math.cos(th) * g, math.sin(th) * s; nx, ny = math.sin(th) * g, -math.cos(th) * s; f = lambda x, y: (kx + ux * x + nx * y, ky + uy * x + ny * y)
    daun_masif(v, daun_buka(c), **ISI_DAUN.get(c.get("lapis"), {}))
    with K.lapis("SANITAIR"), K.tag("jendela:buka"): v.busur(kx, ky, l + 2, *((0, s * c.get("sudut", 90)) if g > 0 else (180, 180 - s * c.get("sudut", 90))), G["bantu"], c="#666")
    with K.lapis("SANITAIR"), K.tag("engsel"): v.bulat(kx, ky, 7, G["bantu"], isi="#444")
    if c.get("tahan"):          # penahan daun: (jarak dari as engsel, letak u muka dindingnya). Tanpa dinding = penahan lantai
        x, w = c["tahan"]; (p0, q0) = f(x, 5); r = 1 if w is None or p0 > w else -1
        with K.lapis("SANITAIR"), K.tag("penahan"):
            if w is None: v.bulat(p0 - g * 19, q0, 19, G["bantu"], isi="#fff"); v.bulat(p0 - g * 19, q0, 9, None, isi="#333")
            else: v.kotak(w, q0 - 7, p0 - r * 12, q0 + 7, G["bantu"], isi="#d4d7da"); v.kotak(w, q0 - 17, w + r * 7, q0 + 17, G["bantu"], isi="#d4d7da"); v.kotak(p0 - r * 12, q0 - 12, p0, q0 + 12, None, isi="#222")
    if "g" in c:
        x = 2 + l - c.get("gt", 100)
        with K.lapis("SANITAIR"), K.tag("gagang"):
            for y, r in ((5, -1), (5 + t, 1)): [v.poli([f(x + i, y + r * j), f(x + i_, y + r * j), f(x + i_, y + r * j_), f(x + i, y + r * j_)], None, isi="#333") for i, i_, j, j_ in (((-33, 33, 0, 33), (-9, 9, 33, 68), (-127, 11, 68, 86)) if c.get("gagang") == "pintar" else ((-26, 26, 0, 8), (-8, 8, 8, 36), (-122, 9, 36, 52)))]


def _buka(v, p, isi="#fff"): v.poli(p, G["bantu"], c="#666", isi=isi)


def lipatan(v, u0, u1, n, l, d=50, ke=-1, tebal=40):
    """tumpukan daun lipat waktu dibuka, garis tipis: n daun selebar l dari u0 sampai u1, sambungan genap tetap di rel (kedalaman d), yang ganjil maju ke arah ke"""
    p = (u1 - u0) / n; t = math.sqrt(max(l * l - p * p, 0)); P = [(u0 + i * p, d + (ke * t if i % 2 else 0)) for i in range(n + 1)]
    with v.K.lapis("SANITAIR"), v.K.tag("jendela:buka"):
        for (a, b), (e, f) in zip(P, P[1:]): q = math.hypot(e - a, f - b); x, y = -(f - b) / q * tebal / 2, (e - a) / q * tebal / 2; _buka(v, [(a + x, b + y), (e + x, f + y), (e - x, f - y), (a - x, b - y)])


def denah(v, T, z, buka=True, sudut=90, sisi=(True, True)):
    """irisan datar di ketinggian z dari tepi bawah bukaan. Papan: x = u, y = dalamnya dinding, 0 muka luar, naik ke dalam. Daun ayun juga digambar terbuka, garisnya tipis"""
    K = v.K; m = lambda t, d: (t, d)
    if T.get("rel"):
        with K.lapis("SANITAIR"), K.tag("rel"): v.kotak(0, T["d"][0], T["w"], T["d"][1], G["bantu"], c="#777", isi="#f1f3f4"); [v.garis(0, q, T["w"], q, G["arsir"], c="#777") for r in T["rel"] for q in r]
    elif T.get("ambang", True):
        with K.lapis("SANITAIR"), K.tag("ambang"): v.kotak(2, -20, T["w"] - 2, 0, G["arsir"], c="#777", isi="#fff"); v.kotak(0, 0, T["w"], T["d"][1], G["bantu"], c="#777", isi="#f1f3f4"); v.garis(0, T["d"][0], T["w"], T["d"][0], G["bantu"], c="#777")
    for c in T["isi"]:
        a, b, e, f = c["k"]
        if not b < z < f or not buka: continue
        p = c.get("d", (54, 100))[0]
        if c["j"] == "pintu": _pintu_buka(v, c)
        elif c["j"] == "ayun":
            l = e - a - 2 * CELAH_AYUN; tb = c.get("d", (54, 100))[1] - p; x, g = (a + CELAH_AYUN, 1) if c["e"] == "kiri" else (e - CELAH_AYUN, -1); t = math.radians(sudut); ux, uy = math.cos(t) * g, -math.sin(t); nx, ny = math.sin(t) * g, math.cos(t)
            with K.lapis("SANITAIR"), K.tag("jendela:buka"):
                _buka(v, [(x, p), (x + ux * l, p + uy * l), (x + ux * l + nx * tb, p + uy * l + ny * tb), (x + nx * tb, p + ny * tb)]); a0, a1 = (0, -sudut) if g > 0 else (180, 180 + sudut); v.busur(x, p, l, a0, a1, G["bantu"], c="#666")
        elif c["j"] == "geser":
            l = min(420, (e - a) * .4); y = T.get("panah", -95); cx = (a + e) / 2 + c.get("gp", 0)
            with K.lapis("NOTASI"), K.tag("jendela:arah"): panah_geser(v, cx, y, l, c["ke"])
    if T.get("lipatan") and buka: lipatan(v, **T["lipatan"])
    iris(v, T, "z", z, m, sisi)
    with K.lapis("SANITAIR"), K.tag("gagang"):
        for c in T["isi"]:
            a, b, e, f = c["k"]; s = c.get("s", 50); o = c.get("d", (54, 100))[1]
            if not b < z < f: continue
            if c["j"] == "ayun":
                x = e - s / 2 if c["e"] == "kiri" else a + s / 2; v.kotak(x - 10, o, x + 10, o + 12, None, isi="#222"); v.kotak(x - 7, o + 12, x + 7, o + 48, None, isi="#222"); h = a + 2 if c["e"] == "kiri" else e - 2; v.bulat(h, c.get("d", (54, 100))[0] - 7, 7, G["bantu"], isi="#fff")
            elif c.get("tarik"): x = e - s / 2 if c["ke"] < 0 else a + s / 2; v.kotak(x - 5, o, x + 5, o + 34, None, isi="#333"); v.kotak(x - 12, o + 34, x + 12, o + 46, None, isi="#333")
        for x, _ in T.get("kunci", ()): o = max(c.get("d", (54, 100))[1] for c in T["isi"] if c["k"][0] <= x <= c["k"][2] and c["k"][1] < z < c["k"][3]); v.kotak(x - 13, o, x + 13, o + 26, None, isi="#222")


def potongan(v, T, u, z=0, buka=True, sisi=(False, True)):
    """irisan tegak di jarak u dari sisi kiri. Papan: x = dalamnya dinding (luar di kiri), y = ketinggian. z = letak tepi bawah bukaan. Daun jungkit juga digambar terbuka"""
    K = v.K; m = lambda t, d: (d, z + t)
    with K.lapis("SANITAIR"), K.tag("kusen belakang"):
        a, b = min(0, T["d"][0]), z + T.get("hk", T["h"]); v.kotak(a, z, T.get("dalam", T["d"][1]), b, G["bantu"], c="#777", isi="#fff"); v.kotak(T["d"][0], z, T["d"][1], b, G["bantu"], c="#777", isi="#f1f3f4")
    for c in T["isi"]:
        a, b, e, f = c["k"]
        if not a < u < e or c["j"] != "jungkit" or not buka: continue
        p, o = c.get("d", (54, 100)); l = f - b; sd = c.get("sudut") or sudut_hak(l); r = lambda *q: (lambda w: (w[0], z + b + w[1]))(putar_jungkit(l, sd, q))
        with K.lapis("SANITAIR"), K.tag("jendela:buka"): _buka(v, [r(p, l - CELAH_AYUN), r(p, CELAH_AYUN), r(o, CELAH_AYUN), r(o, l - CELAH_AYUN)])
        if c.get("hak"):          # hak angin waktu daun kebuka: dari pin di daun ke pin di kusen sisi
            (x0, y0), (x1, y1) = r(*HAK_DAUN), (HAK_KUSEN[0], z + b + HAK_KUSEN[1])
            with K.lapis("SANITAIR"), K.tag("hak angin"): v.garis(x0, y0, x1, y1, G["sedang"], c="#333"); [v.bulat(*q, 6, G["bantu"], c="#333", isi="#fff") for q in ((x0, y0), (x1, y1))]
    iris(v, T, "u", u, m, sisi)
    with K.lapis("SANITAIR"), K.tag("gagang"):
        for c in T["isi"]:
            a, b, e, f = c["k"]; s = c.get("s", 50); p, o = c.get("d", (54, 100))
            if not a < u < e: continue
            if c.get("tarik"):
                y, l = z + c["g"], c["tarik"] / 2; v.kotak(o + 34, y - l, o + 46, y + l, G["bantu"], isi="#333"); [v.kotak(o, y + r * (l - 25) - 6, o + 34, y + r * (l - 25) + 6, None, isi="#333") for r in (1, -1)]
            elif c["j"] in ("ayun", "geser") and "g" in c: v.kotak(o, z + c["g"] - 60, o + 12, z + c["g"] + 60, G["bantu"], isi="#d4d7da"); v.kotak(o + 12, z + c["g"] - 10, o + 45, z + c["g"] + 10, None, isi="#222"); v.kotak(o + 32, z + c["g"] - 50, o + 45, z + c["g"] + 10, None, isi="#222")
            elif c["j"] == "pintu" and c.get("gagang") == "pintar": kunci_pintar_sisi(v, o, z + c["g"], 1); kunci_pintar_sisi(v, p, z + c["g"], -1)
            elif c["j"] == "pintu" and "g" in c:
                for y, r, tuas in ((z + c["g"], 26, True),) + (((z + c["kn"], 23, False),) if c.get("kn") else ()):
                    for x, l in ((o, 1), (p, -1)):
                        v.kotak(*sorted((x, x + l * 9))[:1], y - r, sorted((x, x + l * 9))[1], y + r, G["bantu"], isi="#d4d7da")
                        if tuas: v.kotak(min(x + l * 9, x + l * 36), y - 8, max(x + l * 9, x + l * 36), y + 8, None, isi="#333"); v.kotak(min(x + l * 36, x + l * 52), y - 10, max(x + l * 36, x + l * 52), y + 10, G["bantu"], isi="#333")
            elif c["j"] == "jungkit": v.kotak(o, z + b + 14, o + 30, z + b + 36, None, isi="#222"); v.bulat(p - 7, z + f - 2, 7, G["bantu"], isi="#fff")


def ambang25(v, z, kusen=50, lewat=20):
    """pelat aluminium di ambang luar, skala 1:25"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("kusen"): v.poli([(kusen + 18, z + 2), (kusen, z + 2), (-lewat, z - 5), (-lewat, z - 19)], G["lihat"], tutup=False)


def keliling(v, dinding, kolom, w, x0, x1, y0, y1, plester=25, lubang=None, buang=(), polos=()):
    """dinding dan kolom di kiri kanan bukaan, irisan datar. Papan: x = u, y = dalamnya dinding. dinding, kolom: kotak (u0, d0, u1, d1). Bukaan 0..w dibuang. Kolom digambar pakai beton (besinya dari pemanggil). polos: jalur plester yang tidak ada, sama dengan S.dinding_denah"""
    from shapely.geometry import box
    from shapely.ops import unary_union
    K = v.K; lb = unary_union([box(p, -5000, q, 5000) for p, q in lubang or [(0, w)]] + [box(*q) for q in buang]); D, C = unary_union([box(*q) for q in dinding]), unary_union([box(*q) for q in kolom]).intersection(box(x0 - 30, y0 - 30, x1 + 30, y1 + 30)); U = unary_union([D, C]).difference(lb); D = U.difference(C); i = U.buffer(-plester, join_style=2).intersection(D); D = D.difference(unary_union([box(*q) for q in polos]))
    lo = lambda g: [[list(p.exterior.coords)[:-1]] + [list(h.coords)[:-1] for h in p.interiors] for p in (g.geoms if hasattr(g, "geoms") else [g]) if not p.is_empty and p.geom_type == "Polygon"]
    with v.jendela(x0, y0, x1, y1):
        with K.lapis("GARIS POTONG"), K.tag("dinding"):
            for p in lo(D): v.bidang(p, "#fff", S.tebal_potong(v))
            for p in lo(i): S.arsir_bahan(v, p, "hebel"); v.bidang(p, None, G["bantu"])
        kl = lambda q: (max(q[0], x0 - 30), max(q[1], y0 - 30), min(q[2], x1 + 30), min(q[3], y1 + 30))
        S.beton(v, [K4(*kl(q)) for q in kolom])


def level_titik(v, x, z, t, ke=1):
    """segitiga kecil di muka benda dan angkanya. ke = 1 angka di kanan, -1 di kiri"""
    a, b = v.T(x, z)
    with v.K.lapis("NOTASI"), v.K.tag("level"): v.K.poli([(a, b), (a - .85, b - 1.4), (a + .85, b - 1.4)], None, isi="#000")
    with v.K.lapis("TEKS"), v.K.tag("level"): v.K.teks(t, a + ke * 1.5, b - 1.5, H["kecil"], "cl" if ke > 0 else "cr", b=True)


def kepala(L, x0, y0, x1, kode, nama, isi):
    """strip judul satu tipe: kode di lingkaran, nama, satu baris keterangan pendek, garis tebal di bawahnya. Kembali y garisnya"""
    r = 5.0
    with L.lapis("NOTASI"), L.tag("kepala tipe"): L.bulat(x0 + r, y0 + r, r, G["kusen"], isi="#fff"); L.garis(x0, y0 + 2 * r + 1.6, x1, y0 + 2 * r + 1.6, G["kusen"])
    with L.lapis("TEKS"), L.tag("kepala tipe"):
        L.teks(kode, x0 + r, y0 + r, 3.6 if len(kode) < 3 else 3.0, "cc", b=True); L.teks(nama, x0 + 2 * r + 3, y0 + 3.0, H["judul_detail"], "cl", b=True); L.teks(isi, x0 + 2 * r + 3, y0 + 7.6, H["label"], "cl")
    L.catat("tipe kusen", kode=kode); return y0 + 2 * r + 1.6


def kotak_tipe(L, x0, y0, x1, y1, kode, nama, isi, kolom=3, tinggi=None, lebar_kode=17, bagi=None):
    """bingkai satu tipe: kode besar, nama, dan daftar bahan di atas, gambarnya di bawah. isi: [(judul, isi), ...] urut turun per kolom. Kembali y bawah kepala bingkainya"""
    n = math.ceil(len(isi) / kolom); t = tinggi or 7.6 + n * 3.25; xs = x0 + lebar_kode
    with L.lapis("NOTASI"), L.tag("bingkai tipe"): L.kotak(x0, y0, x1, y1, G["bantu"]); L.garis(x0, y0 + t, x1, y0 + t, G["bantu"]); L.garis(xs, y0, xs, y0 + t, G["bantu"])
    with L.lapis("TEKS"), L.tag("bingkai tipe"):
        L.teks(kode, (x0 + xs) / 2, y0 + t / 2, 5.0 if len(kode) < 4 else 4.2, "cc", b=True); L.teks(nama, xs + 2.5, y0 + 3.5, H["sub"], "cl", b=True); w = (x1 - xs - 2) / kolom; B = bagi or [w * i for i in range(kolom)]
        for i, (a, b) in enumerate(isi):
            k, r = divmod(i, n); x = xs + 2.5 + B[k]; y = y0 + 7.9 + r * 3.25; L.teks(a, x, y, H["kecil"], "cl", b=True); L.teks(b, x + LEBAR_LABEL, y, H["ukuran"], "cl")
    L.catat("tipe kusen", kode=kode); return y0 + t


LEBAR_LABEL = 15.5


# ================================================================== PINTU DAN GERBANG BESI
BAJA, BAJA_JAUH, BAJA_POTONG, NYLON = "#b6bcc2", "#edeff0", "#8d949b", "#f3e6b8"          # profil tampak, profil di belakang garis potong, profil kepotong, blok nylon


def daun_besi(v, x0, z0, x1, z1, r=40, palang=(), tiang=(), pola=1.15, isi="#f7f8f8", warna=BAJA):
    """tampak daun besi: rangka hollow r keliling, palang [(z0, z1)] selebar daun, tiang [(x0, x1, z0, z1)] di antaranya. pola = jarak titik pelat berlubang di kertas, None = pelat polos"""
    from shapely.geometry import box
    K = v.K; R = [K4(x0, z0, x0 + r, z1), K4(x1 - r, z0, x1, z1), K4(x0, z1 - r, x1, z1), K4(x0, z0, x1, z0 + r)] + [K4(x0, a, x1, b) for a, b in palang]
    with K.lapis("GARIS POTONG"), K.tag("daun"): v.kotak(x0, z0, x1, z1, None, isi=isi)          # titik pelatnya di lapis yang sama, soalnya lapis HATCH ada di bawah isian ini
    if pola:
        import simbol_tampak as ST
        g = box(x0, z0, x1, z1).difference(unary_union([Polygon(q) for q in R] + [box(a, c, b, d) for a, b, c, d in tiang]))
        with K.lapis("GARIS POTONG"), K.tag("pelat berlubang"): [ST.pola_lubang(v, q, pola) for q in (g.geoms if hasattr(g, "geoms") else [g])]
    with K.lapis("GARIS POTONG"), K.tag("daun"): [v.kotak(a, c, b, d, G["bantu"], isi=warna) for a, b, c, d in tiang]; v.bidang(gabung(R), warna, G["lihat"])


def baja(s, loops, isi=BAJA_POTONG, w=None, tag="baja"):
    """profil baja kepotong dari beberapa kotak: siku, pelat, kanal U"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag(tag): s.bidang(gabung(loops), isi, w or G["sedang"])


def pelat_lubang(s, a, b0, b1, t=2, jarak=15, lubang=10):
    """pelat berlubang kepotong: ruas pelat dan lubangnya selang-seling. a = tengah pelat"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("pelat berlubang"):
        q = b0
        while q < b1: s.kotak(a - t / 2, q, a + t / 2, min(b1, q + jarak - lubang), None, isi="#111"); q += jarak


def kanal_c(s, a, b, l=41, h=41, t=2.5, bibir=9.5):
    """rel kanal C kebuka ke arah b negatif. a = as, b = punggungnya"""
    k = l / 2; baja(s, [K4(a - k, b - t, a + k, b), K4(a - k, b - h, a - k + t, b), K4(a + k - t, b - h, a + k, b), K4(a - k, b - h, a - k + bibir, b - h + t), K4(a + k - bibir, b - h, a + k, b - h + t)], tag="rel")


def roda_gantung(s, a, b, l=41, h=41, t=2.5, bibir=9.5, d=24, turun=24, plat=40):
    """roda gantung di dalam kanal C: roda di kiri kanan celah, badan, dan baut ke pelat di atas daun. b = punggung kanal, turun = jarak bibir kanal ke muka atas daun"""
    k = l / 2; j = b - h + t
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("roda"):
        s.kotak(a - k + t + 1, j + d / 2 - 2.5, a + k - t - 1, j + d / 2 + 2.5, None, isi="#222"); [s.kotak(a + m * (k - t - 4) - 3, j, a + m * (k - t - 4) + 3, j + d, G["bantu"], isi="#fff") for m in (-1, 1)]
        s.kotak(a - 9, j + 3, a + 9, j + d - 4, G["bantu"], isi=GELAP); s.kotak(a - 6, b - h - turun, a + 6, j + 4, None, isi="#222"); s.kotak(a - 11, b - h - turun + 5, a + 11, b - h - turun + 14, G["bantu"], isi=GELAP); s.kotak(a - plat / 2, b - h - turun, a + plat / 2, b - h - turun + 5, G["bantu"], isi=BAJA_POTONG)


def nylon(s, a0, b0, a1, b1):
    """blok nylon penuntun"""
    with s.v.K.lapis("GARIS POTONG"), s.v.K.tag("penuntun"): s.kotak(a0, b0, a1, b1, G["sedang"], isi=NYLON); s.garis(a0, b0, a1, b1, G["arsir"]); s.garis(a0, b1, a1, b0, G["arsir"])
