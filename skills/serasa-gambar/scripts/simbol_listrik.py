"""simbol_listrik.py: simbol lembar listrik dan AC: saklar per jumlah tuas, stop kontak, data, TV, panel, garis saklar ke lampu, AC dan pipanya, diagram satu garis, isometri.
Lampunya pakai simbol_plafon.py, supaya sama persis dengan lembar plafon. Tidak ada data proyek di sini.

Satu warna satu arti di semua lembar listrik:
  biru      lampu                     kuning    LED strip
  magenta   saklar dan garisnya       hijau tua stop kontak
  ungu      data dan TV               abu tua   panel, meteran, kabel utama
  oranye    pipa freon AC             biru muda pipa buangan AC
Lembar yang dibagi per MCB: warna grupnya dikasih lewat c=, jadi saklar, garis, lampu, dan papannya satu warna. LED tetap kuning.

Cara baca satu titik:
  lampu         kode jenis + grupnya, "E5 1b" = lampu E5 dinyalakan saklar 1 tuas b
  saklar        papan kecil [S1|a|b|c|d|1.1]: nomor saklar, tuasnya, MCB-nya. Tiap garis lengkung keluar dari tuasnya sendiri
  stop kontak   papan kecil [E21|+350|1.4]: kode, tinggi dari lantai ruangnya, MCB-nya

v = Pandang denah (mm asli). K = Lembar (mm kertas). Urutan gambar: garis lengkung, simbol, papan, baru tanda lampu lewat Letak.
"""
import math
from kertas import G, H, W, Pandang, batas, kena_kotak, lebar, muda
from periksa import RUANG, UTUH, _gelap, kotak_teks, ruas, semua_teks, tag
import simbol as S
import simbol_plafon as P

WARNA = {"lampu": P.WARNA["lampu"], "led": P.WARNA["led"], "saklar": W["saklar"], "kontak": W.get("stop_kontak", "#00796b"), "data": W.get("data", "#5e35b1"), "panel": W.get("panel", "#37474f"), "freon": W["freon"], "buangan": W.get("buangan_ac", W["air_bekas"]), "sorot": W["sorot"]}
HADAP = S.HADAP


def tinggi(mm): return "+%d" % round(mm) if mm >= 0 else "%d" % round(mm)      # tinggi dari lantai ruangnya, bukan dari lantai 1


# ================================================================== papan kecil: kepala berwarna, lalu kotak isinya
class Papan_:
    """papan kode. sel: [kepala, isi, isi, ...]. Tempatnya dihitung dulu, digambar belakangan, supaya garis yang keluar dari tuasnya ada di bawah papan"""
    def __init__(s, x, y, sel, c, h=None, t=3.4, ke="kanan", tebal=()):
        s.sel, s.c, s.h, s.t, s.tebal = [str(q) for q in sel], c, h or H["ukuran"], t, tebal
        L = [max(lebar(q, s.h) * 1.05 + 1.5, 3.4) for q in s.sel]; s.w = sum(L); x0 = x if ke == "kanan" else x - s.w if ke == "kiri" else x - s.w / 2; s.kotak = []
        for w in L: s.kotak.append((x0, y - t / 2, x0 + w, y + t / 2)); x0 += w
        s.batas = (s.kotak[0][0], y - t / 2, s.kotak[-1][2], y + t / 2)

    def pangkal(s, i, sisi="bawah"):
        """titik keluar garis dari sel ke-i"""
        a, b, c, d = s.kotak[i]; return {"bawah": ((a + c) / 2, d), "atas": ((a + c) / 2, b), "kiri": (a, (b + d) / 2), "kanan": (c, (b + d) / 2)}[sisi]

    def tepi(s, x, y):
        """titik di tepi papan yang paling dekat ke (x, y)"""
        a, b, c, d = s.batas; return min(max(x, a), c), min(max(y, b), d)

    def gambar(s, K, nama="papan"):
        with K.lapis("TEKS"), K.tag(nama):
            for i, ((a, b, c, d), q) in enumerate(zip(s.kotak, s.sel)): K.kotak(a, b, c, d, G["sedang"], c=s.c, isi=s.c if not i else "#fff"); K.teks(q, (a + c) / 2, (b + d) / 2, s.h, "cc", b=not i or i in s.tebal, c="#fff" if not i else s.c if i in s.tebal else "#000")
        return s


# ================================================================== saklar
def saklar(K, x, y, ke, tuas=1, hotel=False, c=None):
    """saklar di muka dinding (x, y) kertas. ke = arah ruangnya. Bulatan di dinding, satu tangkai, satu tanda per tuas. Dua tanda bolak balik dan bulatannya terisi = saklar hotel.
    Lebarnya di dinding cuma 1,8 mm kertas, jadi saklar yang bersebelahan 90 mm tetap kepisah di 1:50"""
    c = c or WARNA["saklar"]; dx, dy = HADAP[ke]; nx, ny = -dy, dx; cx, cy = x + dx * .85, y + dy * .85; n = 1 if hotel else tuas; p = 2.2 + .85 * (n - 1); t = 1.05
    with K.lapis("NOTASI"), K.tag("saklar"):
        K.garis(cx, cy, cx + dx * p, cy + dy * p, G["lihat"], c)
        for i in range(n): q = p - .85 * i; K.garis(cx + dx * q, cy + dy * q, cx + dx * (q + .35) + nx * t, cy + dy * (q + .35) + ny * t, G["lihat"], c)
        if hotel: K.garis(cx + dx * p, cy + dy * p, cx + dx * (p + .35) - nx * t, cy + dy * (p + .35) - ny * t, G["lihat"], c)
        K.bulat(cx, cy, .75, G["lihat"], c=c, isi=c if hotel else "#fff")
    K.catat("saklar", tuas=tuas, hotel=hotel, x=cx, y=cy); return cx + dx * (p + .5), cy + dy * (p + .5)


def lengkung(p, q, b=.18, n=16):
    """titik garis lengkung p ke q. b = tinggi lengkungnya dibanding jaraknya, minus = sisi sebaliknya"""
    dx, dy = q[0] - p[0], q[1] - p[1]; mx, my = (p[0] + q[0]) / 2 - dy * b * 2, (p[1] + q[1]) / 2 + dx * b * 2
    return [((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * mx + t * t * q[0], (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * my + t * t * q[1]) for t in (i / n for i in range(n + 1))]


def garis_saklar(K, titik, b=.16, c=None, w=None, bulat=()):
    """garis lengkung berantai: tuas saklar ke lampu pertama, lampu pertama ke kedua, dan seterusnya. b satu angka atau satu per ruas. bulat = titik yang nyambung ke LED, ditandai titik"""
    c = c or WARNA["saklar"]; n = len(titik) - 1; B = list(b) if isinstance(b, (list, tuple)) else [b] * n; B += [B[-1] if B else .16] * (n - len(B))
    with K.lapis("NOTASI"), K.tag("garis saklar"):
        for p, q, k in zip(titik, titik[1:], B): K.poli(lengkung(p, q, k), w or G["sedang"], c, tutup=False)
        for q in bulat: K.bulat(*q, .55, None, isi=c)


# ================================================================== stop kontak, data, TV
def kontak(K, x, y, ke, jenis="biasa", c=None):
    """stop kontak di muka dinding (x, y) kertas, ke = arah ruangnya. biasa: setengah lingkaran putih. air: terisi penuh, tahan air. ac: berkotak. Tangkai silang = ada arde"""
    c = c or WARNA["kontak"]; dx, dy = HADAP[ke]; a = math.atan2(dy, dx); r = 1.55; L = [(x + r * math.cos(a + math.radians(q)), y + r * math.sin(a + math.radians(q))) for q in range(-90, 91, 12)]
    with K.lapis("NOTASI"), K.tag("kontak"):
        if jenis == "ac": K.poli([(x - dy * 2.0, y - dx * 2.0), (x + dy * 2.0, y + dx * 2.0), (x + dy * 2.0 + dx * 2.1, y + dx * 2.0 + dy * 2.1), (x - dy * 2.0 + dx * 2.1, y - dx * 2.0 + dy * 2.1)], G["sedang"], c, isi="#fff")
        K.poli(L, G["kusen"], c, isi=c if jenis == "air" else "#fff"); K.garis(x - dy * 2.0, y - dx * 2.0, x + dy * 2.0, y + dx * 2.0, G["kusen"], c)
        K.garis(x + dx * r, y + dy * r, x + dx * 3.2, y + dy * 3.2, G["lihat"], c); K.garis(x + dx * 2.5 - dy * .9, y + dy * 2.5 - dx * .9, x + dx * 2.5 + dy * .9, y + dy * 2.5 + dx * .9, G["lihat"], c)
    K.catat("kontak", tipe=jenis, x=x, y=y); return x + dx * 1.6, y + dy * 1.6


def data(K, x, y, ke, t, c=None, r=1.6):
    """titik data atau TV: segitiga di dinding, hurufnya di dalam papan di sampingnya. r = setengah lebarnya, dikecilin kalau bersebelahan rapat"""
    c = c or WARNA["data"]; dx, dy = HADAP[ke]; m = 2.6 if r > 1 else 2.2
    with K.lapis("NOTASI"), K.tag("data"): K.poli([(x - dy * r, y - dx * r), (x + dy * r, y + dx * r), (x + dx * m, y + dy * m)], G["lihat"], c, isi=c if t == "TV" else "#fff")
    K.catat("data", tipe=t, x=x, y=y); return x + dx * m, y + dy * m


def panel(v, x0, y0, x1, y1, c=None, tebal=0):
    """box panel di dinding, ukuran asli, separuh terisi. tebal = paling tipis sekian mm kertas biar tetap kebaca"""
    c = c or WARNA["panel"]; a, b = v.T(x0, y0); p, q = v.T(x1, y1); a, p = min(a, p), max(a, p); b, q = min(b, q), max(b, q)
    if tebal and q - b < tebal: m = (b + q) / 2; b, q = m - tebal / 2, m + tebal / 2
    if tebal and p - a < tebal: m = (a + p) / 2; a, p = m - tebal / 2, m + tebal / 2
    with v.K.lapis("NOTASI"), v.K.tag("panel"): v.K.kotak(a, b, p, q, G["lihat"], c=c, isi="#fff"); v.K.poli([(a, q), (p, q), (p, b)], None, isi=c)
    v.K.catat("panel", x=(a + p) / 2, y=(b + q) / 2); return (a + p) / 2, (b + q) / 2


def tunjuk_papan(K, x, y, papan, c=None):
    """garis tipis dari simbol ke papannya, masuk dari sisi yang paling dekat"""
    a, b = papan.tepi(x, y)
    if math.hypot(a - x, b - y) > .3:
        with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli([(x, y), (a, b)], G["bantu"], c or papan.c, tutup=False)


# ================================================================== tempat kosong buat tanda kecil
class Letak:
    """nyari tempat kosong di sekitar satu simbol. Yang udah digambar dibaca semua: tulisan, simbol, dinding, dan garis tebal"""
    def __init__(s, K, area=None, jaga=()):
        s.K, s.area = K, area or RUANG; s.kotak = [tuple(j) for j in jaga]; s.berat, s.ringan = [], []
        for k, _, _, _, z in semua_teks(K): s.kotak.append(z or k)
        s.teks = list(s.kotak)                                                # garis bantu boleh lewat simbol, tidak boleh lewat tulisan
        for o in K.B:
            if o["lp"] == "KOP": continue
            if o["j"] == "bulat" and o.get("isi") and o["r"] > 1: s.kotak.append((o["x"] - o["r"], o["y"] - o["r"], o["x"] + o["r"], o["y"] + o["r"]))
            if o["j"] == "poli" and o.get("isi") and tag(o) in ("lampu", "kontak", "papan", "data", "panel", "ac", "jaga"): s.kotak.append(batas([o["p"]]))
            if o["j"] not in ("poli", "banyak", "ukur"): continue
            w = o.get("w") or (.18 if o["j"] == "ukur" else 0)
            if w < .13: continue
            if w >= .35 or tag(o).startswith(UTUH) or o["j"] == "ukur" or tag(o) == "led": s.berat += ruas(o)
            elif w >= .25 or _gelap(o.get("c")): s.ringan += ruas(o)

    def jaga(s, k): s.kotak.append(tuple(k)); s.teks.append(tuple(k))

    def biaya(s, k):
        A = s.area
        if k[0] < A[0] or k[1] < A[1] or k[2] > A[2] or k[3] > A[3]: return None
        if any(min(k[2], q[2]) - max(k[0], q[0]) > -.25 and min(k[3], q[3]) - max(k[1], q[1]) > -.25 for q in s.kotak): return None
        dekat = lambda p, q: not (max(p[0], q[0]) < k[0] or min(p[0], q[0]) > k[2] or max(p[1], q[1]) < k[1] or min(p[1], q[1]) > k[3])
        if any(dekat(p, q) and kena_kotak(p, q, k) for p, q in s.berat): return None
        return 1.5 * sum(1 for p, q in s.ringan if dekat(p, q) and kena_kotak(p, q, k))

    def cari(s, x, y, w, h, r=2.3, jauh=(0, .7, 1.6, 2.8, 4.2, 6), suka=None):
        """tengah kotak w x h yang kosong di sekitar (x, y), paling dekat dan paling sedikit nindih garis. r = jari-jari simbolnya"""
        C = []
        for g in jauh:
            a, b = r + g + w / 2, r + g + h / 2
            for i, (u, z) in enumerate(((a, 0), (-a, 0), (0, b), (0, -b), (a * .93, b * .8), (-a * .93, b * .8), (a * .93, -b * .8), (-a * .93, -b * .8), (w / 2, b), (-w / 2, b), (w / 2, -b), (-w / 2, -b))):
                n = s.biaya((x + u - w / 2, y + z - h / 2, x + u + w / 2, y + z + h / 2))
                if n is not None: C.append((n + g * .8 + i * .12 - (2 if i < 4 and suka == ("kanan", "kiri", "bawah", "atas")[i] else 0), x + u, y + z))
        return min(C)[1:] if C else None


def rantai(L, v, arah, ps, di, titik=(), ext=None, geser=None, h=None):
    """rantai ukuran titik listrik dari muka dinding atau as, tempatnya digeser sendiri supaya angkanya tidak nindih apa pun. L = Letak. arah h: deretan x di garis y = di (mm). titik: (x, y) mm yang ditarik garis bantunya ke rantai.
    geser = pilihan geseran mm dari di. Kembaliannya letak yang dipakai, atau None kalau semua pilihan ketindih"""
    K = L.K; hz = arah == "h"; X = v.X if hz else v.Y; P_ = sorted({round(X(q), 3) for q in ps}); h = h or H["ukuran"]; B = []
    for g in geser if geser is not None else [q * t for q in range(0, 401, 40) for t in ((1, -1) if q else (1,))]:
        q = (v.Y if hz else v.X)(di + g); n = abs(g) / 60; o = {"arah": arah, "pos": q, "ps": P_, "skala": v.skala, "h": h}; T = lambda u, w: (u, w) if hz else (w, u)
        for t, x, y, hh, rot, _ in K._angka(o):
            w = lebar(t, hh); k = (x - hh / 2 - .2, y - w / 2 - .2, x + hh / 2 + .2, y + w / 2 + .2) if rot else (x - w / 2 - .2, y - hh / 2 - .2, x + w / 2 + .2, y + hh / 2 + .2); c = L.biaya(k); n += 100 if c is None else c * 2
        a, b = T(P_[0] - 1.4, q), T(P_[-1] + 1.4, q); n += 100 * sum(1 for k in L.teks if kena_kotak(a, b, k))
        n += 12 * sum(1 for (p, r) in L.berat if abs(T(*p)[1] - q) < .7 and abs(T(*r)[1] - q) < .7 and min(max(T(*p)[0], T(*r)[0]), P_[-1]) - max(min(T(*p)[0], T(*r)[0]), P_[0]) > 1)
        for x, y in titik: (x, y), u = v.T(x, y), T(*v.T(x, y))[0]; e = T(u, q); n += 100 * sum(1 for k in L.teks if kena_kotak((x, y), e, k))
        B.append((n, g))
    n, g = min(B)
    if n >= 100: return None
    (v.ukur_h if hz else v.ukur_v)(ps, (v.Y if hz else v.X)(di + g), None if ext is None else (v.Y if hz else v.X)(ext), h); P.garis_lampu(v, [(x, y, x, di + g) if hz else (x, y, di + g, y) for x, y in titik]); o = K.B[-1] if K.B[-1]["j"] == "ukur" else next(q for q in reversed(K.B) if q["j"] == "ukur")
    for t, x, y, hh, rot, _ in K._angka(o): w = lebar(t, hh); L.jaga((x - hh / 2, y - w / 2, x + hh / 2, y + w / 2) if rot else (x - w / 2, y - hh / 2, x + w / 2, y + hh / 2))
    L.berat += ruas(o); return di + g


def tanda_lampu(K, L, x, y, kode, grup, r=2.3, suka=None, di=None, c=None, cg=None):
    """tanda di samping lampu: kode jenis warna lampu (c), grupnya warna saklar atau warna MCB (cg). L = Letak. di = geser sendiri (dx, dy) dari pusat lampu. Kembaliannya False kalau tidak ada tempat"""
    h = H["ukuran"]; a, b = lebar(kode, h), lebar(grup, h) * 1.05; w = a + b + 1.5; t = h + .9; p = (x + di[0], y + di[1]) if di else L.cari(x, y, w, t, r, suka=suka)
    if not p: return False
    X, Y = p
    with K.lapis("TEKS"), K.tag("tanda lampu"):
        K.kotak(X - w / 2, Y - t / 2, X + w / 2, Y + t / 2, None, isi="#fff"); K.teks(kode, X - w / 2 + .35, Y, h, "cl", c=c or WARNA["lampu"]); K.teks(grup, X + w / 2 - .35, Y, h, "cr", b=True, c=cg or WARNA["saklar"])
    if math.hypot(max(abs(X - x) - w / 2, 0), max(abs(Y - y) - t / 2, 0)) > r + 1.4:
        q = (min(max(x, X - w / 2), X + w / 2), min(max(y, Y - t / 2), Y + t / 2)); d = math.dist(q, (x, y)); e = (x + (q[0] - x) * r / d, y + (q[1] - y) * r / d)
        with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli([e, q], G["bantu"], c or WARNA["lampu"], tutup=False)
    L.jaga((X - w / 2, Y - t / 2, X + w / 2, Y + t / 2)); K.catat("tanda lampu", kode=kode, grup=grup, x=X, y=Y); return True


def tanda_kode(K, L, x, y, kode, c, r=2.3, di=None, suka=None):
    """kode satu kata di samping simbolnya (panel, alat), kotak penuh berwarna. Kembaliannya False kalau tidak ada tempat"""
    h = H["ukuran"]; w = lebar(kode, h) * 1.05 + 1.4; t = h + 1.3; p = (x + di[0], y + di[1]) if di else L.cari(x, y, w, t, r, suka=suka)
    if not p: return False
    X, Y = p; k = (X - w / 2, Y - t / 2, X + w / 2, Y + t / 2)
    with K.lapis("TEKS"), K.tag("papan"): K.kotak(*k, None, isi=c); K.teks(kode, X, Y, h, "cc", b=True, c="#fff")
    a, b = min(max(x, k[0]), k[2]), min(max(y, k[1]), k[3])
    if math.dist((a, b), (x, y)) > r + 1:
        with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli([(x, y), (a, b)], G["bantu"], c, tutup=False)
    L.jaga(k); return True


def nama_ruang(K, x, y, nama, ffl=None, h=None):
    """nama ruang di lembar MEP: abu tua, FFL di bawahnya, karena tinggi stop kontak dan saklar dihitung dari lantai ruangnya"""
    h = h or H["label"]
    with K.lapis("TEKS"), K.tag("ruang:" + nama):
        n = nama.split("\n")
        for i, q in enumerate(n): K.teks(q, x, y - (1.45 if ffl is not None else 0) - (len(n) - 1 - i) * h * 1.4, h, "cc", b=True, c="#4a4a4a", latar=True)
        if ffl is not None: K.teks("FFL " + S.level(ffl), x, y + 1.45, H["kecil"], "cc", c="#4a4a4a", latar=True)


# ================================================================== tabel berwarna, kotak MCB, keterangan mendatar
def tabel(K, x, y, kolom, baris, judul_=None, tinggi=4.2, h=None, warna_kepala="#ececec"):
    """tabel dengan sel berwarna dan sel simbol. kolom: (judul, lebar). Isi sel: tulisan, (tulisan, warna) buat kotak penuh berwarna tulisan putih, atau fungsi(K, x, y) yang menggambar simbolnya di tengah sel.
    Keluarannya letak bawah tabel"""
    h = h or H["ukuran"]; W_ = sum(w for _, w in kolom)
    if judul_:
        with K.lapis("TEKS"), K.tag("tabel"): K.teks(judul_, x, y, H["sub"], "tl", b=True)
        y += H["sub"] + 2
    def bungkus(t, w):
        o = []
        for q in str(t).split("\n"):
            b = ""
            for k in q.split():
                if b and lebar(b + " " + k, h) > w - 1.8: o.append(b); b = k
                else: b = (b + " " + k).strip()
            o.append(b)
        return o
    for i, r in enumerate([[c for c, _ in kolom]] + [list(q) for q in baris]):
        t = [("" if callable(q) else q[0] if isinstance(q, tuple) else str(q)) for q in r]
        if i: K.catat("baris tabel", isi=[" ".join(q.split()) or "SIMBOL" * callable(z) for q, z in zip(t, r)], kepala=[c for c, _ in kolom])
        B = [bungkus(q, w) for q, (_, w) in zip(t, kolom)]; g = max(tinggi, max(len(q) for q in B) * h * 1.45 + 1.3); a = x
        with K.lapis("NOTASI"), K.tag("tabel"): K.kotak(x, y, x + W_, y + g, G["bantu"], isi=warna_kepala if not i else "#fff")
        for q, z, (_, w) in zip(B, r, kolom):
            warna = z[1] if i and isinstance(z, tuple) else None
            with K.lapis("NOTASI"), K.tag("tabel"): K.kotak(a, y, a + w, y + g, G["bantu"], isi=warna)
            if callable(z): z(K, a + w / 2, y + g / 2)
            else:
                with K.lapis("TEKS"), K.tag("tabel"):
                    for m, e in enumerate(q): K.teks(e, a + (w / 2 if warna else .9), y + g / 2 + (m - (len(q) - 1) / 2) * h * 1.45, h, "cc" if warna else "cl", b=not i or bool(warna), c="#fff" if warna else "#000")
            a += w
        y += g
    return y


def kotak_mcb(K, x, y, no, c, w=6.4, t=3.4):
    """kotak kecil berwarna berisi nomor MCB. (x, y) = tengahnya"""
    with K.lapis("NOTASI"), K.tag("mcb"): K.kotak(x - w / 2, y - t / 2, x + w / 2, y + t / 2, None, isi=c)
    with K.lapis("TEKS"), K.tag("mcb"): K.teks(no, x, y, H["ukuran"], "cc", b=True, c="#fff")


def deret(K, x, y, isi, akhir=RUANG[2], jarak=4.6, sela=3.2, h=None):
    """keterangan mendatar satu baris atau lebih: (fungsi gambar(K, x, y), lebar gambarnya, tulisan). Pindah baris sendiri kalau mentok di akhir"""
    h = h or H["ukuran"]; a = x
    for f, w, t in isi:
        L = w + 1.2 + lebar(t, h) * 1.03
        if a > x and a + L > akhir: a = x; y += jarak
        f(K, a + w / 2, y)
        with K.lapis("TEKS"), K.tag("legenda"): K.teks(t, a + w + 1.2, y, h, "cl")
        a += L + sela
    return y


def siku(P, tol=90, lurus=.25):
    """jalur dari model diluruskan jadi garis siku: ruas serong kecil diluruskan, zigzag lebih pendek dari tol (mm) dibuang. P = titik (x, y, z). Keluarannya daftar garis urut dari awal jalur: ["h"|"v", letak, dari, sampai, tinggi rata-rata]"""
    G_ = []
    for p, q in zip(P, P[1:]):
        dx, dy = q[0] - p[0], q[1] - p[1]; z = (p[2] + q[2]) / 2
        if math.hypot(dx, dy) < 12: continue
        if min(abs(dx), abs(dy)) > max(60, lurus * max(abs(dx), abs(dy))): G_ += [["h", p[1], p[0], q[0], z], ["v", q[0], p[1], q[1], z]]
        elif abs(dx) >= abs(dy): G_.append(["h", (p[1] + q[1]) / 2, p[0], q[0], z])
        else: G_.append(["v", (p[0] + q[0]) / 2, p[1], q[1], z])
    def satukan(G_):
        o = []
        for g in G_:
            if o and o[-1][0] == g[0]: c = o[-1]; a, b = abs(c[3] - c[2]), abs(g[3] - g[2]); r = lambda i: (c[i] * a + g[i] * b) / max(a + b, 1e-9); o[-1] = [g[0], r(1), c[2], g[3], r(4)]
            else: o.append(list(g))
        return o
    G_ = satukan(G_)
    while True:
        k = [i for i, g in enumerate(G_) if abs(g[3] - g[2]) < tol]
        if not k or len(G_) < 2: break
        G_.pop(min(k, key=lambda i: abs(G_[i][3] - G_[i][2]))); G_ = satukan(G_)
    return G_


def jalur_siku(v, G_, awal, akhir, geser=0.0):
    """garis siku jadi titik kertas: mulai di awal, tiap garis digeser `geser` mm kertas supaya beberapa kabel di jalur yang sama tetap kebaca, berakhir tepat di akhir (mm asli). Keluarannya [(titik, titik, tinggi)] per ruas"""
    (ax, ay), (bx, by) = v.T(*awal[:2]), v.T(*akhir[:2]); L = [(g[0], (v.Y if g[0] == "h" else v.X)(g[1]) + geser, g[4]) for g in G_]
    if not L: return [((ax, ay), (bx, by), 0)]
    p = [(ax + geser, ay)] if L[0][0] == "h" else [(ax, ay + geser)]; p.append((ax + geser, L[0][1]) if L[0][0] == "h" else (L[0][1], ay + geser)); z = [L[0][2]]
    for a, b in zip(L, L[1:]): p.append((b[1], a[1]) if a[0] == "h" else (a[1], b[1])); z.append(a[2])
    p.append((bx, L[-1][1]) if L[-1][0] == "h" else (L[-1][1], by)); z.append(L[-1][2]); p.append((bx, by)); z.append(L[-1][2]); return [(a, b, c) for a, b, c in zip(p, p[1:], z) if math.dist(a, b) > .05]


def kabel(K, p, c, w=None, pola=None):
    """jalur kabel di denah, titik kertas, belokan siku"""
    with K.lapis("PIPA"), K.tag("jalur kabel"): K.poli(p, w or G["kusen"], c, tutup=False, pola=pola)


# ================================================================== AC
def ac_luar(v, x0, y0, x1, y1, ke, c=None, tag_="ac"):
    """unit luar dilihat dari atas, ukuran asli. ke = arah hembusannya: kisi kipas di sisi itu"""
    K = v.K; c = c or P.WARNA["ac"]; dx, dy = HADAP[ke]
    with K.lapis("NOTASI"), K.tag(tag_):
        v.kotak(x0, y0, x1, y1, G["kusen"], c=c, isi="#e0f3f5"); g = []; s = 26
        a, b, p, q = {"bawah": (x0, y1 - 60, x1, y1), "atas": (x0, y0, x1, y0 + 60), "kanan": (x1 - 60, y0, x1, y1), "kiri": (x0, y0, x0 + 60, y1)}[ke]; v.kotak(a, b, p, q, G["bantu"], c=c)
        n = int(((p - a) if dy else (q - b)) // 55)
        for i in range(1, n): g.append((a + (p - a) * i / n, b, a + (p - a) * i / n, q) if dy else (a, b + (q - b) * i / n, p, b + (q - b) * i / n))
        v.banyak(g, G["arsir"], c=c); X, Y = v.T((x0 + x1) / 2 + dx * (x1 - x0) / 2, (y0 + y1) / 2 + dy * (y1 - y0) / 2)
        for k in (-4, 0, 4): u, w = X + dy * k + dx * .6, Y + dx * k + dy * .6; K.garis(u, w, u + dx * 2.6, w + dy * 2.6, G["bantu"], c); S.kepala_panah(K, u + dx * 3.4, w + dy * 3.4, math.atan2(dy, dx), 1.0, c)


def pipa_ac(v, p, jenis="freon", w=None, di_atas=False, c=None):
    """jalur pipa AC di denah, garis tengahnya digambar di tempat aslinya. freon: garis tebal oranye. buangan: garis putus biru muda. di_atas = lewat plafon lantai ini"""
    c = c or WARNA[jenis]
    with v.K.lapis("PIPA"), v.K.tag("pipa " + jenis): v.poli(p, w or (G["besi_besar"] if jenis == "freon" else G["potong"]), c=c, tutup=False, pola="putus" if jenis == "buangan" else None)


def naik_turun(K, x, y, ke="naik", c="#000", r=1.35):
    """pipa tegak di denah: lingkaran, titik kalau naik ke lantai atas, silang kalau turun ke lantai bawah"""
    with K.lapis("SANITAIR"), K.tag("pipa tegak"):
        K.bulat(x, y, r, G["lihat"], c=c, isi="#fff")
        if ke == "naik": K.bulat(x, y, .45, None, isi=c)
        else: q = r * .7; K.garis(x - q, y - q, x + q, y + q, G["sedang"], c); K.garis(x - q, y + q, x + q, y - q, G["sedang"], c)


# ================================================================== isometri
class Isometri:
    """gambar isometri 30 derajat dari titik asli model (x, y, z mm). x ke kanan bawah, y ke kiri bawah, z tegak lurus ke atas. putar: 0, 90, 180, 270 kalau sisi yang mau dilihat ada di belakang"""
    def __init__(s, K, ox, oy, skala, putar=0, pusat=(0, 0, 0)): s.K, s.ox, s.oy, s.k, s.r, s.p = K, ox, oy, 1.0 / skala, math.radians(putar), pusat

    def T(s, x, y, z):
        x, y, z = x - s.p[0], y - s.p[1], z - s.p[2]; x, y = x * math.cos(s.r) - y * math.sin(s.r), x * math.sin(s.r) + y * math.cos(s.r)
        return s.ox + (x - y) * .8660254 * s.k, s.oy + ((x + y) * .5 - z) * s.k

    def kedalam(s, x, y, z): x, y = x * math.cos(s.r) - y * math.sin(s.r), x * math.sin(s.r) + y * math.cos(s.r); return x + y + z      # makin besar makin depan

    def poli(s, p, w=None, **o): s.K.poli([s.T(*q) for q in p], w, **o)

    def kotak(s, x0, y0, z0, x1, y1, z1, c="#000", isi="#fff", w=None):
        """kotak tiga sisi yang kelihatan: atas, dan dua sisi depan"""
        w = w or G["lihat"]; X = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; i = max(range(4), key=lambda i: s.kedalam(*X[i], 0)); a, b, d = X[i - 1], X[i], X[(i + 1) % 4]
        s.poli([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], w, c=c, isi=muda(isi, .0) if isi else None); s.poli([(*b, z0), (*d, z0), (*d, z1), (*b, z1)], w, c=c, isi=isi); s.poli([(*q, z1) for q in X], w, c=c, isi=isi)

    def pipa(s, p, w, c, pola=None, putih=.5, nama="pipa"):
        """jalur pipa satu garis. Garis putih di belakangnya bikin yang lewat di belakang keputus sedikit, jadi kelihatan mana yang di depan"""
        P_ = [s.T(*q) for q in p]
        with s.K.lapis("PIPA"), s.K.tag(nama):
            if putih: s.K.poli(P_, w + putih * 2, "#fff", tutup=False)
            s.K.poli(P_, w, c, tutup=False, pola=pola)

    def panah(s, a, b, c, h=1.9, di=.5):
        """arah aliran di tengah ruas a ke b"""
        p, q = s.T(*a), s.T(*b); x, y = p[0] + (q[0] - p[0]) * di, p[1] + (q[1] - p[1]) * di
        with s.K.lapis("NOTASI"), s.K.tag("arah aliran"): S.kepala_panah(s.K, x + (q[0] - p[0]) / max(math.dist(p, q), .1) * h / 2, y + (q[1] - p[1]) / max(math.dist(p, q), .1) * h / 2, math.atan2(q[1] - p[1], q[0] - p[0]), h, c)


# ================================================================== diagram satu garis
class SatuGaris:
    """benda diagram satu garis, ukuran kertas. Garis utama tegak, cabangnya ke kanan"""
    def __init__(s, K, c=None): s.K, s.c = K, c or WARNA["panel"]

    def kabel(s, *p, w=None, c=None, pola=None):
        with s.K.lapis("NOTASI"), s.K.tag("kabel"): s.K.poli(p, w or G["kusen"], c or s.c, tutup=False, pola=pola)

    def titik(s, x, y, c=None):
        with s.K.lapis("NOTASI"), s.K.tag("kabel"): s.K.bulat(x, y, .65, None, isi=c or s.c)

    def mcb(s, x, y, t="", tegak=False, c=None, kutub=1):
        """pemutus: garis miring dengan silang kecil. (x, y) = tengahnya, kabelnya diputus 5 mm. t = arusnya"""
        K = s.K; c = c or s.c; u = (0, 1) if tegak else (1, 0); n = (1, 0) if tegak else (0, -1); a = (x - u[0] * 2.5, y - u[1] * 2.5); b = (x + u[0] * 2.5, y + u[1] * 2.5)
        with K.lapis("NOTASI"), K.tag("mcb"):
            q = 1.6; K.kotak(min(a[0], b[0]) - q * abs(n[0]), min(a[1], b[1]) - q * abs(n[1]), max(a[0], b[0]) + q * abs(n[0]), max(a[1], b[1]) + q * abs(n[1]), None, isi="#fff")
            K.garis(*a, b[0] + n[0] * 2.0 - u[0] * .4, b[1] + n[1] * 2.0 - u[1] * .4, G["kusen"], c); q = .75; K.garis(b[0] - q, b[1] - q, b[0] + q, b[1] + q, G["lihat"], c); K.garis(b[0] - q, b[1] + q, b[0] + q, b[1] - q, G["lihat"], c); K.bulat(*a, .5, None, isi=c)
            for i in range(kutub if kutub > 1 else 0): k = 1.6 + i * .9; K.garis(a[0] + u[0] * k + n[0] * (k * .42 - .75) - u[0] * .3, a[1] + u[1] * k + n[1] * (k * .42 - .75) - u[1] * .3, a[0] + u[0] * k + n[0] * (k * .42 + .75) + u[0] * .3, a[1] + u[1] * k + n[1] * (k * .42 + .75) + u[1] * .3, G["bantu"], c)
        if t:
            with K.lapis("TEKS"), K.tag("mcb"): K.teks(t, *((x + 4.6, y) if tegak else (x, y - 3.6)), H["ukuran"], "cl" if tegak else "bc", b=True)

    def elcb(s, x, y, t="", tegak=False, c=None):
        """ELCB (GPAS): kotak berisi lingkaran pengukur arus bocor"""
        K = s.K; c = c or s.c; a, b = (3.2, 3.6) if tegak else (4.2, 2.8)
        with K.lapis("NOTASI"), K.tag("elcb"): K.kotak(x - a, y - b, x + a, y + b, G["lihat"], c=c, isi="#fff"); K.garis(x, y - b, x, y + b, G["kusen"], c) if tegak else K.garis(x - a, y, x + a, y, G["kusen"], c); K.poli([(x + 1.7 * math.cos(q * math.pi / 12), y + .8 * math.sin(q * math.pi / 12)) if tegak else (x + .8 * math.cos(q * math.pi / 12), y + 1.7 * math.sin(q * math.pi / 12)) for q in range(24)], G["lihat"], c)
        if t:
            with K.lapis("TEKS"), K.tag("elcb"): K.teks(t, *((x + a + 1.2, y) if tegak else (x, y - b - 1)), H["ukuran"], "cl" if tegak else "bc", b=True)

    def meter(s, x, y, t="KWH", r=4.2, c=None):
        c = c or s.c
        with s.K.lapis("NOTASI"), s.K.tag("meter"): s.K.kotak(x - r, y - r, x + r, y + r, G["kusen"], c=c, isi="#fff"); s.K.garis(x - r, y - r * .35, x + r, y - r * .35, G["sedang"], c)
        with s.K.lapis("TEKS"), s.K.tag("meter"): s.K.teks(t, x, y + r * .32, H["ukuran"], "cc", b=True)

    def rel(s, x, y0, y1, c=None):
        """rel pembagi di dalam panel"""
        with s.K.lapis("NOTASI"), s.K.tag("rel"): s.K.garis(x, y0, x, y1, .7, c or s.c)

    def panel(s, x0, y0, x1, y1, t, ket=()):
        """batas box panel: garis putus, namanya di kiri atas"""
        with s.K.lapis("NOTASI"), s.K.tag("box panel"): s.K.kotak(x0, y0, x1, y1, G["sedang"], c=s.c, pola="putus")
        with s.K.lapis("TEKS"), s.K.tag("box panel"):
            s.K.teks(t, x0 + 1.5, y0 + 1.6, H["sub"], "tl", b=True)
            for i, q in enumerate(ket): s.K.teks(q, x0 + 1.5, y0 + 5.4 + i * 2.9, H["ukuran"], "tl", c="#444")

    def arde(s, x, y, c="#2e7d32"):
        """arde: tiga garis makin pendek"""
        with s.K.lapis("NOTASI"), s.K.tag("arde"): [s.K.garis(x - q, y + i * .9, x + q, y + i * .9, G["kusen"], c) for i, q in enumerate((2.2, 1.4, .6))]

    def saklar(s, x, y, t="", tegak=False, c=None):
        """saklar pemisah: sama dengan pemutus, tapi ujungnya palang, bukan silang. Mutus dengan tangan, tidak jatuh sendiri"""
        K = s.K; c = c or s.c; u = (0, 1) if tegak else (1, 0); n = (1, 0) if tegak else (0, -1); a = (x - u[0] * 2.5, y - u[1] * 2.5); b = (x + u[0] * 2.5, y + u[1] * 2.5)
        with K.lapis("NOTASI"), K.tag("saklar utama"):
            q = 1.6; K.kotak(min(a[0], b[0]) - q * abs(n[0]), min(a[1], b[1]) - q * abs(n[1]), max(a[0], b[0]) + q * abs(n[0]), max(a[1], b[1]) + q * abs(n[1]), None, isi="#fff")
            K.garis(*a, b[0] + n[0] * 2.0 - u[0] * .4, b[1] + n[1] * 2.0 - u[1] * .4, G["kusen"], c); K.garis(b[0] - n[0] * 1.1, b[1] - n[1] * 1.1, b[0] + n[0] * 1.1, b[1] + n[1] * 1.1, G["kusen"], c); K.bulat(*a, .5, None, isi=c)
        if t:
            with K.lapis("TEKS"), K.tag("saklar utama"): K.teks(t, *((x + 4.6, y) if tegak else (x, y - 3.6)), H["ukuran"], "cl" if tegak else "bc", b=True)

    def kontaktor(s, x, y, t="K", c=None, w=5.0, h=3.6):
        """kontaktor: kotak berhuruf di garis cabangnya, digerakkan garis putus dari timer"""
        c = c or s.c
        with s.K.lapis("NOTASI"), s.K.tag("kontaktor"): s.K.kotak(x - w / 2, y - h / 2, x + w / 2, y + h / 2, G["lihat"], c=c, isi="#fff")
        with s.K.lapis("TEKS"), s.K.tag("kontaktor"): s.K.teks(t, x, y, H["ukuran"], "cc", b=True, c=c)

    def timer(s, x, y, ke=None, r=2.3, c=None):
        """timer harian: jam bulat. ke = (x, y) alat yang digerakkannya"""
        c = c or s.c
        with s.K.lapis("NOTASI"), s.K.tag("timer"):
            if ke: s.K.garis(x, y - r, *ke, G["sedang"], c, "halus")
            s.K.bulat(x, y, r, G["lihat"], c=c, isi="#fff"); s.K.garis(x, y, x, y - r * .68, G["sedang"], c); s.K.garis(x, y, x + r * .5, y + r * .12, G["sedang"], c); [s.K.garis(x + r * .82 * math.cos(math.radians(q)), y + r * .82 * math.sin(math.radians(q)), x + r * math.cos(math.radians(q)), y + r * math.sin(math.radians(q)), G["bantu"], c) for q in range(0, 360, 30)]

    def surya(s, x, y, w=8.0, h=5.0, c="#8a8a8a"):
        """panel surya: bidang miring berkotak"""
        with s.K.lapis("NOTASI"), s.K.tag("panel surya"):
            q = lambda i, j: (x - w / 2 + w * i / 4 + (1 - j / 2) * 1.2, y - h / 2 + h * j / 2); s.K.poli([q(0, 0), q(4, 0), q(4, 2), q(0, 2)], G["sedang"], c, "#fff"); [s.K.garis(*q(i, 0), *q(i, 2), G["arsir"], c) for i in (1, 2, 3)]; s.K.garis(*q(0, 1), *q(4, 1), G["arsir"], c)


def isi_box(K, x, y, baris, kolom=12, modul=4.8, tinggi=11.5, tepi=3.0, sela=3.4, rel=(), c=None, h=None):
    """muka dalam box panel: alat di tiap rel DIN sesuai jumlah modulnya. baris: [[(baris tulisan, modul, warna atau None), ...], ...]; tulisan None = tempat kosong.
    rel: [(nama, warna)] rel sambung di bawahnya. Keluarannya (kanan, bawah) kertas"""
    c = c or WARNA["panel"]; h = h or H["kecil"]; W_ = kolom * modul + 2 * tepi; T_ = tepi + len(baris) * (tinggi + sela) + len(rel) * 3.6 + .6
    with K.lapis("NOTASI"), K.tag("isi box"): K.kotak(x, y, x + W_, y + T_, G["kusen"], c=c, isi="#fbfbfb")
    for i, B in enumerate(baris):
        a = x + tepi; b = y + tepi + i * (tinggi + sela)
        with K.lapis("NOTASI"), K.tag("isi box"): K.kotak(x + 1.2, b + tinggi * .5 - .7, x + W_ - 1.2, b + tinggi * .5 + .7, G["arsir"], c="#777", isi="#dcdcdc")
        for t, n, w in B:
            L_ = n * modul
            if t is None:
                with K.lapis("NOTASI"), K.tag("isi box"): [K.kotak(a + j * modul, b, a + (j + 1) * modul, b + tinggi, G["arsir"], c="#999", isi="#fff", pola="halus") for j in range(n)]
            else:
                with K.lapis("NOTASI"), K.tag("isi box"):
                    K.kotak(a, b, a + L_, b + tinggi, G["sedang"], c="#333", isi="#fff"); K.kotak(a, b, a + L_, b + 3.4, G["bantu"], c="#333", isi=w or c); q = min(1.2, L_ * .22); K.kotak(a + L_ / 2 - q, b + tinggi - 2.7, a + L_ / 2 + q, b + tinggi - .8, G["bantu"], c="#333", isi="#555")
                with K.lapis("TEKS"), K.tag("isi box"):
                    K.teks(t[0], a + L_ / 2, b + 1.7, h, "cc", b=True, c="#fff"); [K.teks(q, a + L_ / 2, b + 4.9 + j * 2.4, h, "cc") for j, q in enumerate(t[1:])]
            a += L_
    b = y + tepi + len(baris) * (tinggi + sela) + .3
    for i, (t, w) in enumerate(rel):
        with K.lapis("NOTASI"), K.tag("isi box"): K.kotak(x + tepi, b + i * 3.6, x + tepi + kolom * modul * .42, b + i * 3.6 + 2, G["bantu"], c="#333", isi=w); [K.bulat(x + tepi + 1.6 + j * 2.4, b + i * 3.6 + 1, .42, None, isi="#fff") for j in range(int((kolom * modul * .42 - 2) / 2.4) + 1)]
        with K.lapis("TEKS"), K.tag("isi box"): K.teks(t, x + tepi + kolom * modul * .42 + 1.4, b + i * 3.6 + 1, h, "cl")
    return x + W_, y + T_
