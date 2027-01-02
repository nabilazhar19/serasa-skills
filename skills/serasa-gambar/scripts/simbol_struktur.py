#!/usr/bin/env python3
"""simbol_struktur.py: simbol denah struktur: kolom, balok, plat, sloof, pondasi, pembungkus, stek, selongsong pipa, dan penempat kode.

Satu arti satu gambar di semua lembar struktur:
  beton baru                abu penuh, garis tebal
  beton yang udah dicor     putih diarsir miring
  kolom penumpu di bawah    abu muda, garis tipis
  kolom mulai di atas balok kotak putih bersilang, stek besinya harus udah nongol sebelum cor
  balok                     badan abu muda, tepinya putus kalau ketutup plat, penuh kalau kelihatan. Kode dan level ditulis di badannya
  balok numpu balok         segitiga hitam di ujung balok yang numpu
  janggutan                 garis hijau di sisi luar tepi balok

v selalu Pandang denah (y ke bawah). Ukuran bangunan mm asli, letak tulisan mm kertas. Kode ditaruh Tempat, jadi nggak ada yang numpuk.
"""
import math
from kertas import G, H, W, Pandang, batas, dalam, gabung, kena_kotak, lebar, potong_ruas, terdekat
from periksa import RUANG, UTUH, _gelap, kotak_teks, ruas, semua_teks, tag
import simbol as S

K4 = S.kotak4
BADAN = "#ededed"                                          # badan balok dan sloof baru
BAWAH = "#dcdcdc"                                          # kolom penumpu yang ada di bawah gambar ini
TERUS = "#f3f3f3"                                          # kolom kepotong di denah ini tapi mulainya, dan dihitungnya, di lantai bawah
ARSIR_COR = "#6a6a6a"
level3 = lambda z: S.level(z / 1000.0)                     # mm jadi tulisan level m


# ================================================================== penempat kode
class Tempat:
    """nyari tempat kosong buat kode. Semua yang udah digambar dibaca: tulisan, lingkaran, garis tebal, dan bidang yang didaftarin (kolom).
    sebar([...]) naruh banyak kode sekaligus: yang pilihannya paling sedikit duluan, lalu dirapiin sekali lagi"""
    def __init__(s, K, area=None, jaga=()):
        s.K, s.area = K, area or RUANG; s.jaga = [tuple(j) for j in jaga]; s.gagal = []; s.baca()

    def baca(s):
        K = s.K; s.kotak = [k for k, *_ in semua_teks(K)]; s.garis = []
        for o in K.B:
            if o["lp"] == "KOP": continue
            if o["j"] == "bulat" and o.get("isi") and o["r"] > 1.3: s.kotak.append((o["x"] - o["r"], o["y"] - o["r"], o["x"] + o["r"], o["y"] + o["r"]))
            if o["j"] not in ("poli", "banyak", "ukur"): continue
            w = o.get("w") or (.18 if o["j"] == "ukur" else 0)
            if w < .13 or (w < .25 and not _gelap(o.get("c")) and not tag(o).startswith(UTUH)): continue
            berat = w >= .35 or tag(o).startswith(UTUH) or o["j"] == "ukur"
            s.garis += [(p, q, berat) for p, q in ruas(o)]

    @staticmethod
    def _kena(a, b, m=.3): return min(a[2], b[2]) - max(a[0], b[0]) > -m and min(a[3], b[3]) - max(a[1], b[1]) > -m

    def biaya(s, k, lain=()):
        """0 = kosong bersih. None = nggak boleh"""
        A = s.area
        if k[0] < A[0] or k[1] < A[1] or k[2] > A[2] or k[3] > A[3]: return None
        if any(s._kena(k, q) for q in s.kotak) or any(s._kena(k, q) for q in lain) or any(s._kena(k, q, .42) for q in s.jaga): return None
        n = 0; g = .32; lega = (k[0] - g, k[1] - g, k[2] + g, k[3] + g)       # garis tebal dikasih jarak, kotak putih tulisannya nggak boleh nyentuh
        for p, q, berat in s.garis:
            if max(p[0], q[0]) < lega[0] or min(p[0], q[0]) > lega[2] or max(p[1], q[1]) < lega[1] or min(p[1], q[1]) > lega[3]: continue
            if berat and kena_kotak(p, q, lega): return None
            if kena_kotak(p, q, k): n += 1.2
        return n

    @staticmethod
    def baris(d):
        """tiap baris boleh tulisan aja atau (tulisan, tebal). Baris pertama tebal kecuali b=False"""
        return [t if isinstance(t, tuple) else (t, d.get("b", True) and (i == 0 or d.get("tebal_semua", False))) for i, t in enumerate(d["teks"])]

    def calon(s, d):
        """semua letak yang boleh: (biaya, kotak, tengah, titik tunjuk atau None, baris tulisannya). d["ganti"]: susunan tulisan lain yang dicoba kalau yang utama sempit"""
        o = s._calon(d)
        for g in d.get("ganti", ()): o += [(q[0] + 2.2, *q[1:]) for q in s._calon({**d, "teks": g})]
        return sorted(o, key=lambda q: q[0])

    def _calon(s, d):
        a, b, c, e = d["kotak"]; T = s.baris(d); h = d.get("h", H["label"]); w = max(lebar(t, h) * (1.05 if tb else 1) for t, tb in T) + .5; t = len(T) * h * 1.42 - h * .42 + .5; mx, my = (a + c) / 2, (b + e) / 2; o = []
        tetangga = [z for z in s.jaga if not (abs(z[0] - a) < .06 and abs(z[1] - b) < .06 and abs(z[2] - c) < .06 and abs(z[3] - e) < .06)]
        suka = d.get("suka", ("kanan", "kiri", "bawah", "atas"))
        for g in d.get("jauh", (.45, 1.1, 1.9, 2.8, 3.8, 5, 6.5, 8.5, 11)):
            geser = lambda m, r: [(m, 0)] + [(m + q * j * .7, .06 + j * .05) for j in range(1, int(r / .7) + 1) for q in (1, -1)] + [(m + q * r, .1 + r * .07) for q in (1, -1)]      # digeser pelan-pelan dari tengah sampai ujungnya masih nempel
            v_, h_ = geser(my, (e - b + t) / 2 + .5), geser(mx, (c - a + w) / 2 - .4)
            L = {"kanan": [((c + g + w / 2, y), q) for y, q in v_], "kiri": [((a - g - w / 2, y), q) for y, q in v_], "bawah": [((x, e + g + t / 2), q) for x, q in h_], "atas": [((x, b - g - t / 2), q) for x, q in h_]}
            for i, n in enumerate(suka):
                for (x, y), j in L[n]:
                    k = (x - w / 2, y - t / 2, x + w / 2, y + t / 2); n_ = s.biaya(k)
                    if n_ is None or (d.get("bersih") and n_): continue
                    n_ += sum(1.6 for z in tetangga if s._kena(k, z, .15 + max(.6, g)))      # lebih dekat ke benda lain: bacanya ketuker
                    tj = None
                    if g > d.get("tunjuk", 1.95):
                        p = terdekat(K4(a, b, c, e), x, y); q = (min(max(p[0], k[0]), k[2]), min(max(p[1], k[1]), k[3])); tj = (p, q)
                        if any(kena_kotak(p, q, z) for z in s.kotak) or any(kena_kotak(p, q, z) for z in s.jaga if not (z[0] - .1 <= p[0] <= z[2] + .1 and z[1] - .1 <= p[1] <= z[3] + .1)): continue
                    o.append((n_ + g * d.get("harga_jauh", .8) + i * .35 + j + (1.5 if tj else 0), k, (x, y), tj, T))
        return o

    def sebar(s, D):
        """D: {kotak (kertas), teks: [baris], h, b, c, suka, jauh}. Ditulis langsung. Kembaliannya kotak tulisannya, None kalau nggak muat"""
        C = [s.calon(d) for d in D]; pilih = [None] * len(D); urut = sorted(range(len(D)), key=lambda i: len(C[i]))
        def ambil(i):
            lain = [pilih[j][1] for j in range(len(D)) if j != i and pilih[j]]; tunjuk = [pilih[j][3] for j in range(len(D)) if j != i and pilih[j] and pilih[j][3]]
            for q in C[i]:
                if any(s._kena(q[1], z) for z in lain) or any(kena_kotak(*t, q[1]) for t in tunjuk): continue
                if q[3] and (any(kena_kotak(*q[3], z) for z in lain) or any(_silang(*q[3], *t) for t in tunjuk)): continue
                return q
        for i in urut: pilih[i] = ambil(i)
        for _ in range(3):
            for i in range(len(D)):
                if pilih[i] is None:                       # digusur: yang nutupin dipindah dulu
                    for q in C[i][:60]:
                        ganggu = [j for j in range(len(D)) if j != i and pilih[j] and (s._kena(q[1], pilih[j][1]) or (q[3] and kena_kotak(*q[3], pilih[j][1])) or (pilih[j][3] and kena_kotak(*pilih[j][3], q[1])))]
                        if len(ganggu) != 1: continue
                        j = ganggu[0]; lama = pilih[j]; pilih[j] = None; pilih[i] = q; baru = ambil(j)
                        if baru: pilih[j] = baru; break
                        pilih[i] = None; pilih[j] = lama
                a = pilih[i]; pilih[i] = None; b = ambil(i); pilih[i] = b or a
        K = s.K
        for d, q in zip(D, pilih):
            if not q: s.gagal.append(" ".join(t for t, _ in s.baris(d))); continue
            _, k, (x, y), tj, T = q; h = d.get("h", H["label"]); n = len(T); s.kotak.append(k)
            if tj:
                with K.lapis("NOTASI"), K.tag("tunjuk"): K.garis(*tj[0], *tj[1], G["bantu"], "#333"); K.bulat(*tj[0], .4, None, isi="#000")
            with K.lapis("TEKS"), K.tag(d.get("tag", "kode")):
                for i, (t, tb) in enumerate(T): K.teks(t, x, y + (i - (n - 1) / 2) * h * 1.42, h, "cc", b=tb, c=d.get("c", "#000"), latar=d.get("latar", True))
        return [q and q[1] for q in pilih]


def _silang(a, b, c, d):
    k = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); return k(a, b, c) * k(a, b, d) < 0 and k(c, d, a) * k(c, d, b) < 0


# ================================================================== kolom
def arsir_cor(v, loops, jarak=.8):
    """tanda beton yang udah dicor: putih, arsir miring"""
    v.bidang(loops, "#ffffff"); v.arsir(loops, 45, jarak, G["bantu"], ARSIR_COR)


def kolom(v, daftar, w=None, catat=True):
    """daftar: {kotak, kode, status, lama, mulai}. status: baru, cor, bawah (penumpu di bawah), terus (nerus dari lantai bawah, dihitung di sana), lepas (berhenti di bawah balok, nggak mikul), mulai (berdiri di atas balok, dilihat dari denah balok).
    lama = kotak bagian yang udah dicor, sisanya beton sambungan baru. mulai=True: titik putih di tengah, kolom ini mulai dari balok atau sloof, nggak ada kolom atau pile cap di bawahnya"""
    K = v.K; w = w or G["potong"]
    for d in daftar:
        p = K4(*d["kotak"]); st = d.get("status", "baru"); kd = d.get("kode", "")
        with K.lapis("GARIS POTONG"), K.tag("kolom:" + kd):
            if st == "cor": arsir_cor(v, [p]); v.poli(p, w)
            elif st == "bawah": v.poli(p, G["sedang"], isi=BAWAH)
            elif st == "terus": v.poli(p, w, isi=TERUS)
            elif st == "lepas": v.poli(p, G["lihat"], isi="#fff", pola="halus")                    # berhenti di bawah balok, bukan penumpunya
            elif st == "mulai":
                v.poli(p, G["lihat"], isi="#fff"); x0, y0, x1, y1 = d["kotak"]; v.garis(x0, y0, x1, y1, G["sedang"]); v.garis(x0, y1, x1, y0, G["sedang"])
            else: v.poli(p, w, isi=W["beton"])
            if d.get("mulai"): v.K.bulat((v.X(d["kotak"][0]) + v.X(d["kotak"][2])) / 2, (v.Y(d["kotak"][1]) + v.Y(d["kotak"][3])) / 2, .52, G["bantu"], isi="#fff")
            if d.get("lama"): arsir_cor(v, [K4(*d["lama"])]); v.poli(K4(*d["lama"]), G["lihat"]); v.poli(p, w)
        if catat: K.catat("kolom", kode=kd, kotak=batas([v.P(p)]), kode_ada=False)


def kode_kolom(v, daftar, tempat, h=None, baris=None):
    """kode tiap kolom di sebelahnya, dicariin tempat kosong. baris(d) = daftar tulisan, bawaannya kodenya aja. Baris "a / b" yang nggak muat dipecah jadi dua baris"""
    K = v.K; D = []
    for d in daftar:
        T = (baris or (lambda q: [q["kode"]]))(d); pecah = [z for t in T for z in ((t,) if isinstance(t, str) or " / " not in t[0] else ((t[0].split(" / ")[0] + " /", t[1]), (t[0].split(" / ")[1], t[1])))]
        D.append(dict(kotak=batas([v.P(K4(*d["kotak"]))]), teks=T, h=h or H["label"], tag="kode kolom", **({"ganti": [pecah]} if len(pecah) > len(T) else {}), **d.get("letak", {})))
    R = tempat.sebar(D)
    for d, q, r in zip(daftar, D, R):
        if not r: continue
        for i in K.info:
            if i["jenis"] == "kolom" and i["kode"] in d.get("kode_semua", [d["kode"]]) and math.dist(i["kotak"][:2], q["kotak"][:2]) < .05: i["kode_ada"] = True
    return R


# ================================================================== balok dan sloof
def balok(v, daftar, plat=(), isi=BADAN, tebal=None):
    """balok dilihat dari atas. daftar: {kotak, arah "X"/"Y", status}. plat = daftar loop plat yang satu tinggi sama balok: sisi yang ditempel plat garisnya putus, sisi yang kebuka penuh.
    Balok yang dicor bareng jadi satu badan, jadi di persilangan nggak ada garis. status "atas" = nongol di atas plat, "bawah" = di bawah plat atau nggak ketutup plat: badannya sendiri, semua tepinya penuh. status "cor" = udah dicor"""
    K = v.K; w = tebal or G["kusen"]; loops = [l for l in plat]; kel = {}
    for d in daftar: kel.setdefault((d.get("status"), d.get("tinggi")) if d.get("status") else None, []).append(d)
    with K.lapis("GARIS POTONG"), K.tag("balok"):
        for st, D in sorted(kel.items(), key=lambda q: (q[0] is not None, str(q[0]))):
            B = gabung([K4(*d["kotak"]) for d in D])
            if st and st[0] == "cor": arsir_cor(v, B, .95)
            else: v.bidang(B, isi)
            for l in B:
                for a, b in zip(l, l[1:] + l[:1]):
                    L = math.dist(a, b); n = ((b[1] - a[1]) / L * 25, -(b[0] - a[0]) / L * 25)          # keluar: daerahnya selalu di sisi +normal
                    if st or not loops: v.garis(*a, *b, w); continue
                    A_, B_ = (a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1])
                    for p, q in potong_ruas(loops, A_, B_): v.garis(p[0] - n[0], p[1] - n[1], q[0] - n[0], q[1] - n[1], G["lihat"], pola="halus", c="#222")
                    for p, q in potong_ruas(loops, A_, B_, luar=True): v.garis(p[0] - n[0], p[1] - n[1], q[0] - n[0], q[1] - n[1], w)
    K.catat("balok struktur", n=len(daftar))


def balok_miring(v, kotak, arah, naik, w=None):
    """balok miring dilihat dari atas: tepinya penuh, panah di tengah badannya nunjuk ke ujung yang tinggi. naik: 1 = makin tinggi ke X atau Y besar, -1 sebaliknya. Kodenya nyusul lewat kode_balok, kotak tulisannya nutup garis panah"""
    K = v.K; x0, y0, x1, y1 = kotak; X = arah == "X"; (a, b), (c, d) = v.T(x0, y0), v.T(x1, y1); m = (b + d) / 2 if X else (a + c) / 2; p, q = ((a, c) if X else (b, d))[::1 if naik > 0 else -1]; s = 1 if q > p else -1
    with K.lapis("GARIS POTONG"), K.tag("balok miring"): v.poli(K4(*kotak), w or G["kusen"], isi=BADAN)
    with K.lapis("NOTASI"), K.tag("balok miring"):
        e, f = p + s * .9, q - s * .8; K.garis(*((e, m, f, m) if X else (m, e, m, f)), G["bantu"], "#333"); S.kepala_panah(K, *((f, m) if X else (m, f)), math.atan2(0 if X else s, s if X else 0), 1.9)
    K.catat("balok miring", kotak=batas([v.P(K4(*kotak))]))


def janggutan(v, x0, y0, x1, y1, luar, kode=None):
    """beton tipis yang menggantung di bawah tepi balok: garis hijau tebal di sisi luar tepinya. luar: 1 ke kanan/bawah, -1 ke kiri/atas. Kodenya di tengah garis, digeser kalau di situ udah ada tulisan"""
    K = v.K; (a, b), (c, d) = v.T(x0, y0), v.T(x1, y1); X = abs(c - a) > abs(d - b); g = .52 * luar
    with K.lapis("NOTASI"), K.tag("janggutan"): K.garis(a + (0 if X else g), b + (g if X else 0), c + (0 if X else g), d + (g if X else 0), G["kusen"], W["janggutan"])
    if not kode: return
    h = H["kecil"]; w = lebar(kode, h) / 2 + .35; e = 1.75 * luar if X else (w + .9) * luar; T = [k for k, *_ in semua_teks(K)]
    for s in (.5, .38, .62, .26, .74, .16, .84):
        mx, my = a + (c - a) * s + (0 if X else e), b + (d - b) * s + (e if X else 0); k = (mx - w, my - h * .7, mx + w, my + h * .7)
        if not any(min(k[2], z[2]) - max(k[0], z[0]) > -1.6 and min(k[3], z[3]) - max(k[1], z[1]) > -1.6 for z in T): break
    with K.lapis("TEKS"), K.tag("janggutan"): K.teks(kode, mx, my, h, "cc", b=True, c=W["janggutan"], latar=True)


def numpu(v, x, y, ke):
    """segitiga di ujung balok yang numpu ke balok lain. ke = arah kertas ke balok penumpunya"""
    K = v.K; a, b = v.T(x, y); dx, dy = S.HADAP[ke]; t = 1.25
    with K.lapis("NOTASI"), K.tag("numpu"): K.poli([(a, b), (a - dx * t - dy * .72, b - dy * t - dx * .72), (a - dx * t + dy * .72, b - dy * t + dx * .72)], None, isi="#000")


def kode_balok(v, daftar, halang=(), h=None, isi=BADAN, tempat=None, suka=None):
    """kode dan level di dalam badan balok, searah baloknya. halang: kotak mm yang motong badan balok (kolom, balok lain). teks: [lengkap, pendek], dicoba dari yang lengkap.
    Yang nggak muat di badan balok ditaruh di sebelahnya lewat Tempat. Kembaliannya daftar yang ditulis di luar"""
    K = v.K; h = h or H["kecil"]; luar = []; T = [k for k, *_ in semua_teks(K)] + [batas([o["p"]]) for o in K.B if tag(o) == "numpu" and o["j"] == "poli"]      # segitiga tumpuan nggak boleh ketutup kodenya
    for d in daftar:
        x0, y0, x1, y1 = d["kotak"]; X = d["arah"] == "X"; p, q = (x0, x1) if X else (y0, y1); c0, c1 = (y0, y1) if X else (x0, x1); iv = [(p, q)]
        for a, b, c, e in halang:
            u0, u1, w0, w1 = (a, c, b, e) if X else (b, e, a, c)
            if min(w1, c1) - max(w0, c0) < 5 or (abs(u0 - p) < 1 and abs(u1 - q) < 1 and abs(w0 - c0) < 1): continue
            iv = [z for s, t in iv for z in ((s, min(t, u0)), (max(s, u1), t)) if z[1] - z[0] > 1]
        ok = False; tinggi = (c1 - c0) * v.k - .3
        hh = min(h if tinggi < 3 else H["label"], tinggi)
        for t in d["teks"]:
            w = lebar(t, hh) * 1.05 + .7
            for s, e in sorted(iv, key=lambda z: z[0] - z[1]):
                if (e - s) * v.k < w + .5: continue
                m = (s + e) / 2; r = ((e - s) * v.k - w - .5) / 2 / v.k
                for f in (0, .25, -.25, .5, -.5, .75, -.75, 1, -1):
                    u = m + f * r; a, b = v.T(u, (c0 + c1) / 2) if X else v.T((c0 + c1) / 2, u); k = (a - w / 2, b - hh / 2, a + w / 2, b + hh / 2) if X else (a - hh / 2, b - w / 2, a + hh / 2, b + w / 2)
                    if any(min(k[2], z[2]) - max(k[0], z[0]) > .2 and min(k[3], z[3]) - max(k[1], z[1]) > .2 for z in T): continue
                    j = (tinggi - .12) / 2; g = (a - w / 2, b - j, a + w / 2, b + j) if X else (a - j, b - w / 2, a + j, b + w / 2)
                    with K.lapis("NOTASI"), K.tag("kode balok"): K.kotak(*g, None, isi="#ffffff" if d.get("status") == "cor" else isi)
                    with K.lapis("TEKS"), K.tag("kode balok"): K.teks(t, a, b, hh, "cc", b=True, rot=0 if X else 90)
                    T.append(k); ok = True; break
                if ok: break
            if ok: break
        if not ok: luar.append(d)
    if tempat and luar: tempat.baca(); tempat.sebar([dict(kotak=batas([v.P(K4(*d["kotak"]))]), teks=d["luar"] if "luar" in d else [d["teks"][0]], h=h, tag="kode balok", **({"suka": suka} if suka else {}), **d.get("letak", {})) for d in luar])
    return luar


# ================================================================== plat
TURUN = "#dfeaf5"                                          # bidang plat yang lebih rendah
def plat(v, loops, isi=None, w=None, status=None):
    """bidang plat satu tinggi. Isinya di lapis LANTAI, jadi latar arsitektur di atasnya tetap kelihatan. Tepinya garis tebal. status cor = udah dicor"""
    K = v.K
    with K.lapis("LANTAI"), K.tag("plat"):
        if status == "cor": arsir_cor(v, loops, 2.2)
        elif isi: v.bidang(loops, isi)
    with K.lapis("GARIS POTONG"), K.tag("plat"): v.bidang(loops, None, w or G["kusen"])


def turun(v, loops, warna=TURUN, w=None):
    """bagian plat yang lebih rendah: warna biru pucat dan garis batas penuh"""
    plat(v, loops, warna, w or G["lihat"])


def balok_pucat(v, daftar, isi=None, c="#8a8a8a"):
    """balok penumpu di denah plat: garis putus tipis abu, nggak rebutan sama besi dan level"""
    K = v.K; B = gabung([K4(*d["kotak"]) for d in daftar])
    with K.lapis("HATCH"), K.tag("balok pucat"):
        if isi: v.bidang(B, isi)
        for l in B: v.poli(l, G["bantu"], c=c, pola="halus")


def tepi_lubang(v, x0, y0, x1, y1, lewat, teks=None, sisi="kanan", jarak=70):
    """besi tambahan di keliling lubang plat: dua batang tiap sisi, ujungnya lewat dari sudut lubang. jarak = batang ke tepi lubang, mm"""
    K = v.K; g = jarak
    with K.lapis("BESI"), K.tag("tepi lubang"):
        for y in (y0 - g, y1 + g): v.garis(x0 - lewat, y, x1 + lewat, y, G["besi"], c=W["besi"])
        for x in (x0 - g, x1 + g): v.garis(x, y0 - lewat, x, y1 + lewat, G["besi"], c=W["besi"])
    if teks:
        s = 1 if sisi == "kanan" else -1
        with K.lapis("TEKS"), K.tag("tepi lubang"): K.teks(teks, v.X(x1 + lewat if s > 0 else x0 - lewat) + s * .8, v.Y(y1 + g), H["kecil"], "cl" if s > 0 else "cr", c=W["besi"], latar=True)


def kode_plat(v, x, y, kode, tebal, sfl, dx=0, dy=0, h=None, rot=0):
    """kotak dua baris: kode dan tebal di atas, level muka atas beton di bawah"""
    K = v.K; a, b = v.T(x, y); a += dx; b += dy; h = h or H["ukuran"]; p, q = "%s  T%d" % (kode, tebal), "SFL %s" % level3(sfl); w = max(lebar(p, h) * 1.05, lebar(q, h)) / 2 + .8; t = h * 1.62
    k = (a - w, b - t, a + w, b + t) if not rot else (a - t, b - w, a + t, b + w)
    with K.lapis("NOTASI"), K.tag("kode plat"): K.kotak(*k, G["sedang"], isi="#fff"); (K.garis(a - w, b, a + w, b, G["bantu"]) if not rot else K.garis(a, b - w, a, b + w, G["bantu"]))
    with K.lapis("TEKS"), K.tag("kode plat"):
        for i, (t_, tb) in enumerate(((p, True), (q, False))): s = (i - .5) * t; K.teks(t_, a if not rot else a + s, b + s if not rot else b, h, "cc", b=tb, rot=rot)
    K.catat("kode plat", kode=kode, sfl=sfl); return k


def arah_besi(v, x0, y0, x1, y1, teks, sisi=1, h=None, di=.5):
    """arah besi plat: garis panjang searah batangnya, kait separuh di dua ujung, tulisannya nempel di garis. Koordinat mm. sisi: tulisan di kiri/atas (1) atau kanan/bawah (-1)"""
    K = v.K; (a, b), (c, d) = v.T(x0, y0), v.T(x1, y1); h = h or H["kecil"]; dt = abs(c - a) >= abs(d - b)
    with K.lapis("BESI"), K.tag("arah besi"):
        K.garis(a, b, c, d, G["lihat"], W["besi"]); L = math.hypot(c - a, d - b); ux, uy = (c - a) / L, (d - b) / L; n = (uy, -ux) if dt else (-uy, ux)
        for p, s in (((a, b), 1), ((c, d), -1)): K.garis(p[0], p[1], p[0] + s * ux * 1.5 + n[0] * 1.0, p[1] + s * uy * 1.5 + n[1] * 1.0, G["lihat"], W["besi"])
    mx, my = a + (c - a) * di, b + (d - b) * di; g = h / 2 + .6
    if not teks: return
    with K.lapis("TEKS"), K.tag("arah besi"): K.teks(teks, mx - (0 if dt else g * sisi), my - (g * sisi if dt else 0), h, "cc", rot=0 if dt else 90, c=W["besi"], latar=True)


def selongsong(v, x, y, d, sistem, no=None, dx=0, dy=0):
    """pipa yang nembus plat atau balok: lingkaran warna sistem dengan silang kecil. Selongsongnya dipasang sebelum cor"""
    K = v.K; a, b = v.T(x, y); r = max(d / 2 * v.k, .75)
    with K.lapis("PIPA"), K.tag("selongsong"): K.bulat(a, b, r, G["lihat"], c=W[sistem], isi="#fff"); K.garis(a - r, b, a + r, b, G["bantu"], W[sistem]); K.garis(a, b - r, a, b + r, G["bantu"], W[sistem])
    if no:
        with K.lapis("TEKS"), K.tag("selongsong"): K.teks(no, a + dx, b + dy, H["kecil"], "cc", b=True, c=W[sistem], latar=True)
    K.catat("selongsong", x=x, y=y, d=d, sistem=sistem)


def sparing(v, x, y, panjang, d, arah, warna="#000"):
    """pipa mendatar yang menembus balok atau janggutan, dilihat dari atas: selebar selongsongnya, nongol di dua muka beton. arah = sumbu jalannya pipa. Nomornya ditaruh Tempat"""
    K = v.K; r = max(d / 2, .5 / v.k); a = panjang / 2; k = (x - a, y - r, x + a, y + r) if arah == "X" else (x - r, y - a, x + r, y + a)
    with K.lapis("PIPA"), K.tag("sparing"): v.kotak(*k, G["lihat"], isi="#fff", c=warna); v.garis(*((x - a, y, x + a, y) if arah == "X" else (x, y - a, x, y + a)), G["bantu"], c=warna)
    K.catat("sparing", x=x, y=y, d=d); return batas([v.P(K4(*k))])


def batas_cor(v, pts, teks=None, dx=0, dy=0, rot=0):
    """garis tempat cor boleh berhenti: garis strip titik tebal merah"""
    K = v.K
    with K.lapis("NOTASI"), K.tag("batas cor"): v.poli(pts, G["kusen"], c=W["sorot"], tutup=False, pola="potong")
    if teks:
        x, y = v.T(*pts[len(pts) // 2])
        with K.lapis("TEKS"), K.tag("batas cor"): K.teks(teks, x + dx, y + dy, H["kecil"], "cc", b=True, c=W["sorot"], latar=True, rot=rot)


# ================================================================== pondasi
def bor(v, x, y, d, w=None):
    """tiang bor di bawah pile cap: lingkaran putus dan titik tengah"""
    K = v.K
    with K.lapis("NOTASI"), K.tag("tiang bor"): v.bulat(x, y, d / 2, w or G["lihat"], pola="halus"); a, b = v.T(x, y); r = d / 2 * v.k + .7; K.garis(a - r, b, a + r, b, G["bantu"], "#333"); K.garis(a, b - r, a, b + r, G["bantu"], "#333")
    K.catat("tiang bor", x=x, y=y)


def pile_cap(v, loops, status=None, w=None):
    """pile cap dari atas. status cor = udah dicor"""
    K = v.K
    with K.lapis("GARIS POTONG"), K.tag("pile cap"):
        if status == "cor": arsir_cor(v, loops, 1.4); v.bidang(loops, None, w or G["kusen"])
        else: v.bidang(loops, W["beton"], w or G["potong"])


# ================================================================== contoh kecil buat legenda
def contoh(f, skala=75):
    """bungkus simbol jadi isian S.legenda: f(v) digambar di tengah kotaknya, skala bebas"""
    return lambda K, a, b: f(Pandang(K, a, b, skala))


def legenda(L, x, y, isi, judul_="TANDA", w=8, jarak=5.0):
    """S.legenda, tapi contohnya nggak ikut dihitung gerbang (kolom contoh nggak ditagih kode)"""
    n = len(L.info); y = S.legenda(L, x, y, judul_, isi, w=w, jarak=jarak); del L.info[n:]; return y


# isi legenda yang dipakai berulang. Tulisannya sama di semua lembar
def L_baru(v): kolom(v, [dict(kotak=(-190, -75, 190, 75))], catat=False)
def L_cor(v): kolom(v, [dict(kotak=(-190, -75, 190, 75), status="cor")], catat=False)
def L_terus(v): kolom(v, [dict(kotak=(-190, -75, 190, 75), status="terus")], catat=False)
def L_sambung(v): kolom(v, [dict(kotak=(-240, -75, 240, 75), lama=(-120, -75, 120, 75))], catat=False)
def L_bawah(v): kolom(v, [dict(kotak=(-190, -75, 190, 75), status="bawah")], catat=False)
def L_lepas(v): kolom(v, [dict(kotak=(-190, -75, 190, 75), status="lepas")], catat=False)
def L_dari_balok(v): kolom(v, [dict(kotak=(-190, -75, 190, 75), mulai=True)], catat=False)
def L_mulai(v): kolom(v, [dict(kotak=(-190, -75, 190, 75), status="mulai")], catat=False)
def L_balok_putus(v): balok(v, [dict(kotak=(-280, -75, 280, 75), arah="X")], [K4(-900, -900, 900, 900)])
def L_balok_penuh(v): balok(v, [dict(kotak=(-280, -75, 280, 75), arah="X")])
def L_miring(v): balok_miring(v, (-280, -75, 280, 75), "X", 1)
def L_numpu(v): balok(v, [dict(kotak=(-280, -75, 200, 75), arah="X")]); balok(v, [dict(kotak=(200, -150, 330, 150), arah="Y")]); numpu(v, 200, 0, "kanan")
def L_sparing(v): balok(v, [dict(kotak=(-280, -75, 280, 75), arah="X")]); sparing(v, 0, 0, 330, 114, "Y")
def L_plat(v): plat(v, [K4(-280, -130, 280, 130)])
def L_turun(v): turun(v, [K4(-280, -130, 280, 130)])
def L_plat_cor(v): plat(v, [K4(-280, -130, 280, 130)], status="cor")
def L_balok_pucat(v): balok_pucat(v, [dict(kotak=(-280, -75, 280, 75))])
def L_arah(v): arah_besi(v, -290, 0, 290, 0, "")
def L_selongsong(v): selongsong(v, 0, 0, 114, "air_bekas")
def L_batas_cor(v): batas_cor(v, [(-300, 0), (300, 0)])
def L_bidang(isi): return lambda v: plat(v, [K4(-280, -130, 280, 130)], isi, G["bantu"])
def L_janggutan(v): balok(v, [dict(kotak=(-280, -75, 280, 75), arah="X")]); janggutan(v, -280, 75, 280, 75, 1)
