"""simbol_plafon.py: simbol buat lembar finishing: pola lantai, plafon dan titik lampu, detail plafon, dinding.
Dipakai bareng simbol.py. Semua ukuran benda dalam mm asli lewat Pandang (v), tanda dan tulisan dalam mm kertas lewat Lembar (K). Tidak ada data proyek di sini."""
import math
from kertas import G, H, W, gabung, lebar, batas, arsir, potong_ruas
import simbol as S
K4 = S.kotak4
WARNA = {"lampu": W["lampu"], "led": "#e09a00", "led_isi": "#ffd257", "janggutan": W["janggutan"], "exhaust": W["vent"], "ac": "#00838f", "plint": "#8a4b08", "akses": "#6a1b9a", "shadow": "#c2185b", "rangka": "#5a5a5a"}


# ================================================================== lantai
def sisa_ubin(mulai, tepi, modul):
    """dari titik mulai pasang ke tembok seberang: (jumlah ubin utuh, sisa potongan mm, letak garis utuh terakhir)"""
    s = 1 if tepi > mulai else -1; L = abs(tepi - mulai); n = int((L + .5) // modul); return n, round(L - n * modul), mulai + s * n * modul


def rantai_ubin(mulai, tepi, modul, semua=False):
    """titik-titik ukuran buat v.ukur_h / v.ukur_v: titik mulai, garis ubin utuh terakhir, tepi. semua: tiap garis ubin ikut"""
    n, s, g = sisa_ubin(mulai, tepi, modul); a = 1 if tepi > mulai else -1; o = [mulai + a * i * modul for i in range(n + 1)] if semua else [mulai, g]; return sorted(set(o + [tepi]))


def plint(v, ruas, c=None):
    """plint di kaki dinding: garis tebal berwarna di muka dinding. ruas: (x0, y0, x1, y1)"""
    with v.K.lapis("NOTASI"), v.K.tag("plint"): v.banyak(ruas, G["kusen"], c=c or WARNA["plint"])


def batas_bahan(v, ruas, a=None, b=None, letak=None):
    """garis batas ganti bahan lantai. a, b = kode bahan di sisi kiri atau atas dan kanan atau bawah, ditulis di letak (kertas)"""
    with v.K.lapis("NOTASI"), v.K.tag("batas bahan"): v.banyak(ruas, G["kusen"])


def undakan(v, x, y, mm, turun="atas", di=None, antara=None):
    """tanda beda tinggi lantai, sama dengan simbol.undakan (sisi rendah selalu lebih ke bawah atau ke kanan di kertas, arsir tanahnya di bawah garis), tapi angkanya selalu di samping tanda jadi tidak motong garis tepinya. di = geser angka di kertas. antara = dua level ruang (m), dipakai kalau lantainya miring, sama dengan simbol.undakan (x, y), bawaannya sisi rendah"""
    K = v.K; X, Y = v.T(x, y); a, k = {"atas": (0, 1), "kanan": (90, 1), "bawah": (0, -1), "kiri": (90, -1)}[turun]; q = (lambda u, w: (X + u, Y + w * k)) if a == 0 else (lambda u, w: (X - w * k, Y + u)); t = "-%d" % mm; w = lebar(t, H["ukuran"]) / 2
    with K.lapis("NOTASI"), K.tag("undakan"):
        K.poli([q(-1.2, 3.7), q(1.8, 3.7), q(1.8, -3.7), q(-1.2, -3.7)], None, isi="#fff"); K.poli([q(-1, 3.4), q(-1, 0), q(.8, 0), q(.8, -3.4)], G["kusen"], tutup=False)
        K.banyak([(*q(-1, 3.2 - i * .85), *q(-.2, 3.6 - i * .85)) for i in range(4)] + [(*q(.8, -.4 - i * .85), *q(1.6, 0 - i * .85)) for i in range(4)], G["bantu"])
        a_, b_ = di or {"atas": (2.4 + w, -1.9), "bawah": (2.4 + w, 1.9), "kanan": (1.2 + w, -2.6), "kiri": (-1.2 - w, -2.6)}[turun]; K.teks(t, X + a_, Y + b_, H["ukuran"], "cc", b=True, latar=True)
    K.catat("undakan", mm=mm, x=X, y=Y, **({"antara": [round(q * 1000) for q in sorted(antara)]} if antara else {}))


# ================================================================== simbol lampu dan benda di plafon, ukuran kertas supaya kebaca di semua skala
def downlight(K, x, y, r=1.45, c=None):
    """lampu tanam: lingkaran dengan silang"""
    c = c or WARNA["lampu"]
    with K.lapis("NOTASI"), K.tag("lampu"): K.bulat(x, y, r, G["lihat"], c=c, isi="#fff"); K.garis(x - r - .7, y, x + r + .7, y, G["sedang"], c); K.garis(x, y - r - .7, x, y + r + .7, G["sedang"], c)


def outbow(K, x, y, r=1.45, c=None):
    """downlight tempel (outbow): sama, dalam kotak"""
    c = c or WARNA["lampu"]
    with K.lapis("NOTASI"), K.tag("lampu"): K.kotak(x - r - .35, y - r - .35, x + r + .35, y + r + .35, G["lihat"], c=c, isi="#fff"); K.bulat(x, y, r - .2, G["sedang"], c=c); K.garis(x - r, y, x + r, y, G["sedang"], c); K.garis(x, y - r, x, y + r, G["sedang"], c)


def gantung(v, x, y, d, c=None):
    """lampu gantung: kap sesuai diameter aslinya, titik gantung di tengah"""
    K = v.K; c = c or WARNA["lampu"]; a, b = v.T(x, y); r = max(d / 2 / v.skala, 1.3)
    with K.lapis("NOTASI"), K.tag("lampu"): K.bulat(a, b, r, G["lihat"], c=c, isi="#fff"); K.bulat(a, b, r * .45, G["sedang"], c=c); K.bulat(a, b, .35, None, isi=c)


def lampu_batang(v, x0, y0, x1, y1, c=None):
    """lampu batang (TL) gantung atau tempel: kotak sesuai ukuran asli"""
    K = v.K; c = c or WARNA["lampu"]
    with K.lapis("NOTASI"), K.tag("lampu"):
        v.kotak(x0, y0, x1, y1, G["lihat"], c=c, isi="#fff"); h = x1 - x0 > y1 - y0; m = ((y0 + y1) / 2) if h else ((x0 + x1) / 2); v.garis(*((x0, m, x1, m) if h else (m, y0, m, y1)), G["sedang"], c=c)


def sorot(K, x, y, ke="bawah", r=1.5, c=None):
    """lampu sorot: setengah lingkaran dengan panah arah cahaya"""
    c = c or WARNA["lampu"]; dx, dy = S.HADAP[ke]; t = math.atan2(dy, dx)
    with K.lapis("NOTASI"), K.tag("lampu"):
        K.poli([(x + r * math.cos(t + math.pi / 2 + i * math.pi / 10), y + r * math.sin(t + math.pi / 2 + i * math.pi / 10)) for i in range(11)], G["lihat"], c, isi="#fff"); K.garis(x, y, x + dx * 2.4, y + dy * 2.4, G["sedang"], c); S.kepala_panah(K, x + dx * 3, y + dy * 3, t, 1.3, c)


def lampu_dinding(K, x, y, ke="kiri", r=1.25, c=None):
    """lampu dinding: lingkaran nempel di muka dinding (x, y), ke = arah ruangnya"""
    c = c or WARNA["lampu"]; dx, dy = S.HADAP[ke]; a, b = x + dx * (r + .7), y + dy * (r + .7)
    with K.lapis("NOTASI"), K.tag("lampu"): K.garis(x, y, x + dx * .7, y + dy * .7, G["kusen"], c); K.garis(x - dy * 1.2, y - dx * 1.2, x + dy * 1.2, y + dx * 1.2, G["kusen"], c); K.bulat(a, b, r, G["lihat"], c=c, isi="#fff")


def lampu_tangga(K, x, y, ke="kiri", s=1.5, c=None):
    """lampu tanam di dinding tangga: kotak kecil terisi separuh"""
    c = c or WARNA["lampu"]; dx, dy = S.HADAP[ke]; a, b = x + dx * s * .75, y + dy * s * .75; h = s / 2
    with K.lapis("NOTASI"), K.tag("lampu"): K.kotak(a - h, b - h, a + h, b + h, G["sedang"], c=c, isi="#fff"); K.poli([(a - h, b + h), (a + h, b + h), (a + h, b - h)], None, isi=c)


def led(v, p, geser=0):
    """LED strip: pita kuning bertepi. p = titik-titik mm"""
    with v.K.lapis("NOTASI"), v.K.tag("led"):
        for a, b in zip(p, p[1:]): v.garis(*a, *b, G["besi_besar"], c=WARNA["led_isi"]); v.garis(*a, *b, G["bantu"], c=WARNA["led"], pola="halus")


def exhaust(K, x, y, s=3.4, c=None):
    """exhaust fan di plafon: kotak dengan kipas empat bilah"""
    c = c or WARNA["exhaust"]; h = s / 2
    with K.lapis("NOTASI"), K.tag("exhaust"):
        K.kotak(x - h, y - h, x + h, y + h, G["lihat"], c=c, isi="#fff")
        for q in range(4): t = math.radians(45 + 90 * q); K.poli([(x, y), (x + h * .8 * math.cos(t - .5), y + h * .8 * math.sin(t - .5)), (x + h * .8 * math.cos(t + .25), y + h * .8 * math.sin(t + .25))], G["bantu"], c)


def ac_split(v, x0, y0, x1, y1, ke, c=None, nama="AC"):
    """AC indoor di dinding: kotak sesuai ukuran asli, kodenya, panah arah hembusan"""
    K = v.K; c = c or WARNA["ac"]; a, b = v.T((x0 + x1) / 2, (y0 + y1) / 2); dx, dy = S.HADAP[ke]
    with K.lapis("NOTASI"), K.tag("ac"):
        v.kotak(x0, y0, x1, y1, G["lihat"], c=c, isi="#e0f3f5")
        for q in (-3.4, 0, 3.4): p = (a + dx * 2.2 + dy * q, b + dy * 2.2 + dx * q); K.garis(*p, p[0] + dx * 2.2, p[1] + dy * 2.2, G["bantu"], c); S.kepala_panah(K, p[0] + dx * 3, p[1] + dy * 3, math.atan2(dy, dx), 1.0, c)
        K.teks(nama, a, b, H["kecil"], "cc", b=True, c=c, rot=0 if x1 - x0 > y1 - y0 else 90)


def lubang_akses(v, x, y, s=600, c=None):
    """lubang kontrol di plafon: kotak putus dengan silang, ukuran asli"""
    K = v.K; c = c or WARNA["akses"]; h = s / 2
    with K.lapis("NOTASI"), K.tag("lubang akses"): v.kotak(x - h, y - h, x + h, y + h, G["lihat"], c=c); v.garis(x - h, y - h, x + h, y + h, G["bantu"], c=c); v.garis(x - h, y + h, x + h, y - h, G["bantu"], c=c)


# ================================================================== bidang plafon di denah
def bidang_plafon(v, loops, bahan="gypsum", kurang=(), modul=None, mulai=None):
    """bidang plafon dilihat dari bawah: isi abu tipis dan tepinya jelas. bahan: gypsum, lembap, panel (garis panelnya digambar), grc, beton (cuma dicat)"""
    K = v.K; L = gabung(loops, kurang) if kurang or len(loops) > 1 else loops; isi = {"gypsum": "#f1f1f1", "lembap": "#e6eff3", "panel": "#f3e6d2", "grc": "#e9ece2", "beton": "#dcdcdc"}[bahan]
    with K.lapis("LANTAI"), K.tag("plafon:" + bahan):
        v.bidang(L, isi, None)
        if modul:
            x0, y0, x1, y1 = batas(L); mx, my = mulai or (x0, y0); g = []
            for i in range(math.ceil((x0 - mx) / modul[0]), math.floor((x1 - mx) / modul[0]) + 1): g += [(*p, *q) for p, q in potong_ruas(L, (mx + i * modul[0], y0 - 1), (mx + i * modul[0], y1 + 1))]
            for i in range(math.ceil((y0 - my) / modul[1]), math.floor((y1 - my) / modul[1]) + 1): g += [(*p, *q) for p, q in potong_ruas(L, (x0 - 1, my + i * modul[1]), (x1 + 1, my + i * modul[1]))]
            v.banyak(g, G["bantu"], c="#8a7a5c")
        v.bidang(L, None, G["sedang"])


def tinggi_plafon(v, x, y, ch, elev=None, kode=None, dx=0, dy=0, nama=None, ket=None):
    """tanda tinggi plafon: nama ruang, CH dari lantai ruangnya, elevasi di bawahnya, kode bahan bulat di kirinya. ch=None: tidak ada lantai jadi di bawahnya, cukup elevasinya.
    elev: angka meter, atau tulisan buat plafon miring. ket = baris keterangan di bawah kotaknya"""
    K = v.K; a, b = v.T(x, y); a += dx; b += dy; e = "" if elev is None else elev if isinstance(elev, str) else S.level(elev); t = "CH %d" % round(ch) if ch else ""; h = H["label"]; w = max(lebar(t, h) * 1.05, lebar(e, H["ukuran"] if not t else H["kecil"]) * 1.05) + 2; dua = bool(t and e)
    with K.lapis("TEKS"), K.tag("tinggi plafon"):
        for i, q in enumerate(reversed(nama.split("\n") if nama else [])): K.teks(q, a, b - (4.5 if dua else 5.4) - i * 2.9, h, "cc", b=True, latar=True)
        K.kotak(a - w / 2, b - 2.7, a + w / 2, b + (2.8 if dua else .7), G["bantu"], isi="#fff"); K.teks(t or e, a, b - 1.0, h if t else H["ukuran"], "cc", b=True)
        if dua: K.garis(a - w / 2, b + .35, a + w / 2, b + .35, G["bantu"]); K.teks(e, a, b + 1.65, H["kecil"], "cc", c="#444")
        for i, q in enumerate(ket.split("\n") if ket else []): K.teks(q, a, b + (4.4 if dua else 3.0) + i * 2.4, H["kecil"], "cc", latar=True)
    if kode: S.kode_bahan(K, a - w / 2 - 3.0, b + (0 if dua else -1.0), kode)
    K.catat("tinggi plafon", nama=nama, ch=ch, elev=elev, kode=kode)


def label_garis(K, x, y, t, tx, ty, c="#000", isi="#fff"):
    """kotak nama yang nunjuk ke satu garis, buat COVE dan JANGGUTAN. (x, y) = ujung panah di garisnya, (tx, ty) = tengah kotak"""
    h = H["label"]; w = lebar(t, h) / 2 + 1.4; u = 1.9
    dx, dy = x - tx, y - ty; m = (tx + (w if dx > 0 else -w), ty) if abs(dx) > w + .5 else (tx, ty + (u if dy > 0 else -u))
    with K.lapis("NOTASI"), K.tag("nama garis"): K.garis(*m, x, y, G["bantu"], c); S.kepala_panah(K, x, y, math.atan2(y - m[1], x - m[0]), 1.7, c); K.kotak(tx - w, ty - u, tx + w, ty + u, G["sedang"], c=c, isi=isi)
    with K.lapis("TEKS"), K.tag("nama garis"): K.teks(t, tx, ty, h, "cc", b=True, c=c)


def garis_janggutan(v, ruas):
    """bibir janggutan di denah: garis hijau tebal di tepi luarnya"""
    with v.K.lapis("NOTASI"), v.K.tag("janggutan"): v.banyak(ruas, G["potong"], c=WARNA["janggutan"])


def garis_cove(v, x0, y0, x1, y1):
    """alur cove di denah: pita kosong dengan dua tepi"""
    with v.K.lapis("LANTAI"), v.K.tag("cove"): v.kotak(x0, y0, x1, y1, G["lihat"], isi="#fff")


def shadow_line(v, ruas, c=None):
    """celah nat bayangan (shadow line) di tepi plafon: garis warna di sepanjang tepinya. ruas: (x0, y0, x1, y1)"""
    with v.K.lapis("NOTASI"), v.K.tag("shadow line"): v.banyak(ruas, G["lihat"], c=c or WARNA["shadow"])


def arah_rangka(K, x, y, arah="h", jarak=600, c=None):
    """arah rangka pembagi plafon dan jaraknya: tiga batang sejajar, ukuran jaraknya melintang. arah h: batangnya sejajar sumbu mendatar kertas. jarak=None: tanpa angka, buat legenda"""
    c = c or WARNA["rangka"]; q = (lambda u, w: (x + u, y + w)) if arah == "h" else (lambda u, w: (x + w, y + u)); d = 1.55; t = "%d" % jarak if jarak else ""; w = lebar(t, H["kecil"])
    with K.lapis("NOTASI"), K.tag("arah rangka"):
        for i in (-1, 0, 1):
            for e in (-.28, .28): K.garis(*q(-4, i * d + e), *q(4, i * d + e), G["bantu"], c)
        K.garis(*q(-2.6, -d), *q(-2.6, 0), G["sedang"], c)
        for i in (-1, 0): m = q(-2.6, i * d); K.garis(m[0] - .5, m[1] + .5, m[0] + .5, m[1] - .5, G["lihat"], c)
    if t:
      with K.lapis("TEKS"), K.tag("arah rangka"): a, b = q(4.6 + (w / 2 if arah == "h" else H["kecil"] / 2 + .2), 0); K.teks(t, a, b, H["kecil"], "cc", c=c, latar=True)
    K.catat("arah rangka", arah=arah, jarak=jarak)


def duct(v, p, d=100, panah=True, c=None):
    """pipa buang udara di atas plafon: dua garis putus selebar diameternya, panah ke arah buangnya. p = titik-titik as, mm"""
    from kertas import geser
    K = v.K; c = c or WARNA["exhaust"]; a, b = geser(p, d / 2), geser(p, -d / 2)
    with K.lapis("PIPA"), K.tag("duct"):
        for q in (a, b): v.poli(q, G["sedang"], c=c, tutup=False, pola="halus")
        if panah: (x0, y0), (x1, y1) = v.T(*p[-2]), v.T(*p[-1]); t = math.atan2(y1 - y0, x1 - x0); K.garis(x0 + (x1 - x0) * .45, y0 + (y1 - y0) * .45, x1, y1, G["sedang"], c); S.kepala_panah(K, x1, y1, t, 1.6, c)


def pipa_atas(v, p, q, D, c, isi=None):
    """pipa di atas plafon dilihat dari atas: dua garis tipis selebar pipanya, warna sistemnya. p, q = as di dua ujung, mm"""
    L_ = math.dist(p, q) or 1; n = (-(q[1] - p[1]) / L_ * D / 2, (q[0] - p[0]) / L_ * D / 2)
    with v.K.lapis("PIPA"), v.K.tag("pipa atas plafon"): v.poli([(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]), (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])], G["sedang"], c=c, isi=isi)


def pipa_potong(v, x, z, D, c, t=None):
    """pipa kepotong melintang: dinding luar dan dalam, warna sistemnya. t = tebal dinding pipa, kosong = 4% garis tengahnya"""
    with v.K.lapis("PIPA"), v.K.tag("pipa atas plafon"):
        v.bulat(x, z, D / 2, G["lihat"], c=c, isi="#ffffff")
        if D / v.skala > 3: v.bulat(x, z, D / 2 - (t or D * .04), G["arsir"], c=c)
        if D / v.skala > 1.4: r = D * .22; v.garis(x - r, z, x + r, z, G["arsir"], c=c); v.garis(x, z - r, x, z + r, G["arsir"], c=c)


def grille(v, x, y, s=200, c=None):
    """grille keluaran udara: kotak bergaris, ukuran asli"""
    c = c or WARNA["exhaust"]; h = s / 2
    with v.K.lapis("NOTASI"), v.K.tag("grille"): v.kotak(x - h, y - h, x + h, y + h, G["lihat"], c=c, isi="#fff"); [v.garis(x - h, y - h + s * i / 5, x + h, y - h + s * i / 5, G["bantu"], c=c) for i in range(1, 5)]


def garis_lampu(v, ruas, c=None):
    """garis bantu tipis dari as lampu ke rantai ukurannya"""
    with v.K.lapis("NOTASI"), v.K.tag("as lampu"): [v.garis(*r, G["bantu"], c=c or WARNA["lampu"], pola="halus") for r in ruas]


# ================================================================== detail lantai dan plafon 1:20 sampai 1:5: sekrup, baut, lis, LED
ARAH = {"bawah": (0, -1), "atas": (0, 1), "kiri": (-1, 0), "kanan": (1, 0)}
LOGAM, PAPAN = "#8a8a8a", "#ead9bd"


def _lokal(x, z, ke):
    """koordinat setempat: s searah ke, n melintangnya"""
    a, b = ARAH[ke] if isinstance(ke, str) else ke; return lambda s, n=0: (x + a * s - b * n, z + b * s + a * n)


def sekrup(v, x, z, p=25, ke="bawah", d=4):
    """sekrup dari samping: kepalanya rata di (x, z), batangnya masuk sejauh p ke arah ke"""
    q = _lokal(x, z, ke)
    with v.K.lapis("BESI"), v.K.tag("sekrup"): v.poli([q(0, -d), q(0, d), q(d, d / 2), q(p - 2 * d, d / 2), q(p), q(p - 2 * d, -d / 2), q(d, -d / 2)], None, isi="#222")


def dinabolt(v, x, z, p=75, ke="bawah", d=8):
    """dinabolt dari samping. (x, z) = muka luar benda yang dijepit, p = panjang batang dari situ ke ujungnya di dalam beton"""
    q = _lokal(x, z, ke); k = lambda a, b, n: [q(a, -n), q(b, -n), q(b, n), q(a, n)]
    with v.K.lapis("BESI"), v.K.tag("baut"):
        v.poli(k(-d * 1.4, p - 2 * d, d / 2), None, isi="#444"); v.poli([q(p - 2 * d, -d / 2), q(p, -d * .8), q(p, d * .8), q(p - 2 * d, d / 2)], None, isi="#222")
        v.poli(k(-2, 0, d * 1.1), None, isi="#222"); v.poli(k(-2 - d * .8, -2, d * .8), G["bantu"], isi="#fff")


def led_potong(v, x, z, ke="bawah", b=16, t=7, sinar=16):
    """LED strip di rumah aluminium, dipotong melintang. (x, z) = tengah sisi yang menempel, ke = arah cahayanya"""
    q = _lokal(x, z, ke); k = lambda a, c, n: [q(a, -n), q(c, -n), q(c, n), q(a, n)]
    with v.K.lapis("SANITAIR"), v.K.tag("led"):
        v.poli(k(0, t, b / 2), G["bantu"], isi="#cfd4d8"); v.poli(k(t * .3, t, b / 2 - 2), None, isi=WARNA["led_isi"])
        for n in (-1, 0, 1): v.poli([q(t + 2, n * b * .3), q(t + sinar, n * b * .75)], G["bantu"], c=WARNA["led"], tutup=False)


def lis_u(v, x, z, b=10, h=10, buka="kanan"):
    """lis U aluminium dipotong melintang. (x, z) = pojok bawah di sisi yang terbuka"""
    s = 1 if buka == "kanan" else -1
    with v.K.lapis("GARIS POTONG"), v.K.tag("lis"): v.poli([(x, z), (x - s * b, z), (x - s * b, z + h), (x, z + h)], G["lihat"], c="#222", tutup=False)


def lis_t(v, x, z, b=25, t=2, kaki=12):
    """lis T aluminium penutup sambungan dua bahan lantai. (x, z) = tengah, di muka lantai"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("lis"): v.poli([(x - b / 2, z), (x - 1.2, z), (x - 1.2, z - kaki), (x + 1.2, z - kaki), (x + 1.2, z), (x + b / 2, z), (x + b / 2 - 2, z + t), (x - b / 2 + 2, z + t)], None, isi="#222")


def siku(v, x, z, a=50, b=50, t=5, ke=(1, -1)):
    """besi siku dipotong melintang. (x, z) = pojok luarnya, a = kaki mendatar, b = kaki tegak, ke = arah kedua kakinya"""
    s, u = ke
    with v.K.lapis("GARIS POTONG"), v.K.tag("siku"): v.poli([(x, z), (x + s * a, z), (x + s * a, z + u * t), (x + s * t, z + u * t), (x + s * t, z + u * b), (x, z + u * b)], G["bantu"], isi=LOGAM)


def tanda_level(v, x, z, teks, nama=None, di="kanan", c="#000", angkat=0):
    """level di potongan detail: segitiga kecil yang ujungnya kena muka benda, tulisannya di samping. teks boleh daftar, dari bawah ke atas. angkat = tulisannya dinaikin mm kertas, supaya garis tunjuk bisa lewat di bawahnya"""
    K = v.K; a, b = v.T(x, z); s = 1 if di == "kanan" else -1; T = [teks] if isinstance(teks, str) else list(teks); h = H["ukuran"]; y = b - 1.7 - angkat
    with K.lapis("NOTASI"), K.tag("level"):
        K.poli([(a, b), (a - 1.1, b - 1.7), (a + 1.1, b - 1.7)], G["bantu"], c=c, isi="#fff"); K.garis(a - (0 if angkat else 1.1 * s), y, a + s * (2.2 + max(lebar(t, h) for t in T)), y, G["bantu"], c)
        if angkat: K.garis(a, b - 1.7, a, y, G["bantu"], c)
    with K.lapis("TEKS"), K.tag("level"):
        y -= .6
        for t in T: K.teks(t, a + s * 1.6, y, h, "bl" if s > 0 else "br", c=c); y -= h * 1.5
        if nama: K.teks(nama, a + s * 1.6, y - .3, H["label"], "bl" if s > 0 else "br", b=True, c=c)


# ================================================================== langit-langit gantung dipotong, rangka satu lapis
class Papan:
    """garis muka bawah papan dari p ke q (kiri ke kanan), datar atau miring. s = jarak sepanjang papan dari p, d = tegak lurus ke atas"""
    def __init__(m, p, q):
        m.p, m.q, m.L = p, q, math.dist(p, q); m.u = ((q[0] - p[0]) / m.L, (q[1] - p[1]) / m.L); m.n = (-m.u[1], m.u[0]); m.sudut = math.degrees(math.atan2(m.u[1], m.u[0]))
    def t(m, s, d=0): return (m.p[0] + m.u[0] * s + m.n[0] * d, m.p[1] + m.u[1] * s + m.n[1] * d)
    def s(m, x): return (x - m.p[0]) / m.u[0]
    def kotak(m, s0, d0, s1, d1): return [m.t(s0, d0), m.t(s1, d0), m.t(s1, d1), m.t(s0, d1)]


def gypsum(v, P, t=9, isi="#ffffff", w=None):
    """papan langit-langit kepotong mengikuti garis muka bawah P (kiri ke kanan), tebalnya ke atas, sudutnya nyambung"""
    n = []
    for i, p in enumerate(P):
        a = Papan(P[i - 1], p).n if i else None; b = Papan(p, P[i + 1]).n if i < len(P) - 1 else None; a, b = a or b, b or a
        k = (a[0] + b[0], a[1] + b[1]); q = t / max(.2, (k[0] * a[0] + k[1] * a[1])); n.append((p[0] + k[0] * q, p[1] + k[1] * q))
    with v.K.lapis("GARIS POTONG"), v.K.tag("papan plafon"): v.poli(list(P) + n[::-1], w or (G["lihat"] if v.skala >= 20 else G["kusen"]), isi=isi)
    v.K.catat("plafon", z=min(p[1] for p in P), rangka=True); return n


def hollow_potong(v, m, s, d=9, b=40, h=40, tebal=1.6, w=None):
    """hollow kepotong melintang di atas papan m. s = sumbunya, d = jarak dari muka bawah papan, b x h = lebar dan tinggi. Tanda silang = batang yang kepotong"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("hollow"):
        k = m.kotak(s - b / 2, d, s + b / 2, d + h); v.poli(k, w or G["lihat"], isi="#ffffff")
        if v.skala <= 10: v.poli(m.kotak(s - b / 2 + tebal, d + tebal, s + b / 2 - tebal, d + h - tebal), G["arsir"])
        for a, c in ((0, 2), (1, 3)): v.garis(*k[a], *k[c], G["arsir"])


def hollow_samping(v, m, s0, s1, d=9, h=40, w=None, tebal=1.6):
    """hollow yang kelihatan dari samping, sepanjang papan m"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("hollow"):
        v.poli(m.kotak(s0, d, s1, d + h), w or G["sedang"], isi="#f4f4f4")
        if v.skala <= 10: [v.garis(*m.t(s0, q), *m.t(s1, q), G["arsir"], c="#777") for q in (d + tebal, d + h - tebal)]


def gantungan(v, x, z0, z1, kepala="beton", b=40, lebih=0, kiri=True, kaki=40):
    """gantungan hollow tegak dari samping. z0 = muka bawah rangka, z1 = muka bawah beton, atau sisi bawah batang atap kalau kepala='batang' (lebih = naiknya di samping batang itu).
    Di beton: siku dan dinabolt M8. Di batang: dua sekrup. Kakinya dua sekrup ke rangka utama setinggi kaki"""
    r = b / 2
    with v.K.lapis("GARIS POTONG"), v.K.tag("gantungan"): v.kotak(x - r, z0, x + r, z1 + lebih if kepala == "batang" else z1 - 3, G["sedang"], isi="#ffffff"); v.garis(x - r + 5, z0 + kaki, x - r + 5, z1 - 6, G["arsir"], c="#999") if v.skala <= 10 else None
    T = [(x - 9, z0 + kaki / 2), (x + 9, z0 + kaki / 2)]
    if kepala == "batang": T += [(x - 8, z1 + lebih * .35), (x + 8, z1 + lebih * .75)]
    else:
        s = -1 if kiri else 1; T += [(x, z1 - 18), (x, z1 - 34)] if v.skala <= 10 else [(x, z1 - 26)]
        siku(v, x + s * r, z1, 50, 50, 5, (s, -1)); dinabolt(v, x + s * (r + 28), z1 - 5, 70, "atas", 8)
    with v.K.lapis("BESI"), v.K.tag("sekrup"): [v.bulat(*q, 4 if v.skala > 10 else 3.2, None, isi="#222") for q in T]


def gantungan_pendek(v, m, s, d0, d1, b=40):
    """gantungan pendek tegak lurus papan m, dari rangka utama ke sisi batang atap. d0, d1 = ujung bawah dan atasnya. Dua sekrup di tiap ujung"""
    with v.K.lapis("GARIS POTONG"), v.K.tag("gantungan"): v.poli(m.kotak(s - b / 2, d0, s + b / 2, d1), G["sedang"], isi="#ffffff")
    with v.K.lapis("BESI"), v.K.tag("sekrup"): [v.bulat(*m.t(s + q, d), 4, None, isi="#222") for d in (d0 + 18, d1 - 18) for q in (-9, 9)]


def downlight_potong(v, m, s, D=120, h=45, tepi=8):
    """lampu tanam dipotong: ring di muka papan, badan di atasnya, kabelnya. D = diameter ring"""
    r = D / 2; a = r - tepi
    with v.K.lapis("GARIS POTONG"), v.K.tag("downlight"):
        v.poli(m.kotak(s - a, 0, s + a, 9.5), None, isi="#ffffff"); v.poli([m.t(s - a, 0), m.t(s - a, h * .45), m.t(s - a * .55, h), m.t(s + a * .55, h), m.t(s + a, h * .45), m.t(s + a, 0)], G["sedang"], isi="#fff3cd")
        v.poli(m.kotak(s - r, -4, s + r, 0), G["sedang"], isi="#ffffff")
    with v.K.lapis("SANITAIR"), v.K.tag("kabel lampu"): v.kurva([m.t(s, h), m.t(s + 4, h + 26), m.t(s + 34, h + 30), m.t(s + 60, h + 48)], G["sedang"], tutup=False, c="#b3261e")


def rel_gorden(v, x, z, b=32, h=22, kain=0):
    """rel gorden aluminium dipotong melintang. (x, z) = tengah sisi atasnya yang menempel ke plafon. kain = panjang kain yang digambar di bawahnya"""
    r, t = b / 2, 2.2; k = v.K
    with k.lapis("SANITAIR"), k.tag("rel gorden"):
        v.poli([(x - r, z), (x + r, z), (x + r, z - h), (x + 4, z - h), (x + 4, z - h + t), (x + r - t, z - h + t), (x + r - t, z - t), (x - r + t, z - t), (x - r + t, z - h + t), (x - 4, z - h + t), (x - 4, z - h), (x - r, z - h)], G["bantu"], isi="#9aa3a9")
        v.kotak(x - 9, z - h + t + 1, x + 9, z - h + t + 9, G["arsir"], isi="#ffffff"); v.garis(x, z - h + t, x, z - h - 12, G["sedang"])
        if kain: v.poli([(x + (4 if i % 2 else -4), z - h - 12 - i * kain / 6) for i in range(7)], G["sedang"], c="#8a7a66", tutup=False)


def level_plafon(v, x, z, teks, nama=None, di="kanan", c="#000", turun=0):
    """level langit-langit: segitiga di bawah muka papan, ujungnya kena papan, tulisannya di bawah garis. teks boleh daftar, dari atas ke bawah"""
    K = v.K; a, b = v.T(x, z); s = 1 if di == "kanan" else -1; T = [teks] if isinstance(teks, str) else list(teks); h = H["ukuran"]; y = b + 1.7 + turun
    with K.lapis("NOTASI"), K.tag("level"):
        K.poli([(a, b), (a - 1.1, b + 1.7), (a + 1.1, b + 1.7)], G["bantu"], c=c, isi="#fff"); K.garis(a - (0 if turun else 1.1 * s), y, a + s * (2.2 + max(lebar(t, h) for t in T)), y, G["bantu"], c)
        if turun: K.garis(a, b + 1.7, a, y, G["bantu"], c)
    with K.lapis("TEKS"), K.tag("level"):
        y += .6
        if nama: K.teks(nama, a + s * 1.6, y, H["label"], "tl" if s > 0 else "tr", b=True, c=c); y += H["label"] * 1.5
        for t in T: K.teks(t, a + s * 1.6, y, h, "tl" if s > 0 else "tr", c=c); y += h * 1.5
