#!/usr/bin/env python3
"""kertas.py: kertas gambar Serasa. Tiap benda dicatat sekali, keluarnya dua: SVG/PNG buat dilihat, dan daftar isi buat LayOut.

Letak di kertas dalam mm dari pojok kiri atas lembar. Ukuran bangunan dalam mm asli lewat Pandang. Tanpa pustaka tambahan.
Tebal garis, tinggi huruf, dan warna cuma boleh diambil dari sgk/standar.json, jadi semua proyek keluar sama.
"""
import json, math, os, shutil, subprocess
from contextlib import contextmanager

SINI = os.path.dirname(os.path.abspath(__file__))
STD = json.load(open(os.path.join(SINI, "..", "sgk", "standar.json"), encoding="utf-8"))
G, H, W = STD["garis"], STD["huruf"], STD["warna"]
LAPIS = STD["lapis"]                                      # urutan tumpukan, yang terakhir paling atas
POLA = {"putus": (2.2, 1.1), "halus": (1.1, .7), "as": (5, 1, .8, 1), "potong": (7, 1.4, 1, 1.4)}
POLA_LO = {"putus": (":putus", .9), "halus": (":putus", .5), "as": (":titik", 1.0), "potong": (":potong", 1.3)}
R3 = lambda v: round(float(v), 3)


def lebar(s, h):
    """lebar tulisan di kertas (mm) untuk tinggi huruf kapital h"""
    t = STD["lebar"]
    return sum(t.get(c.upper(), .7) * (.92 if c.islower() else 1) for c in str(s)) * h


def latar_teks(t, x, y, h, a="cc"):
    """kotak putih di belakang tulisan, mepet hurufnya: x0, y0, x1, y1. SGK.teks menggambar kotak yang sama di LayOut"""
    w = lebar(t, h); y0 = {"t": y, "c": y - h / 2, "b": y - h}[a[0]]; x0 = {"l": x, "c": x - w / 2, "r": x - w}[a[1]]
    return x0 - .25 * h, y0 - .25 * h, x0 + w + .25 * h, y0 + 1.25 * h


ANGKA = {1.6: .95, 1.8: 1.46, 2.0: 1.47, 2.5: 1.64}           # jarak bawah angka ukuran ke garisnya di LayOut, per tinggi huruf. Diukur dari PDF LayOut


def muda(c, k):
    """warna dicampur putih sebanyak k"""
    c = "#" + "".join(q * 2 for q in c[1:]) if len(c) == 4 else c; return "#%02x%02x%02x" % tuple(round(int(c[i:i + 2], 16) * (1 - k) + 255 * k) for i in (1, 3, 5))


# ------------------------------------------------------------------ geometri
def luas(p): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, list(p[1:]) + [p[0]])) / 2


def batas(loops):
    X = [q[0] for l in loops for q in l]; Y = [q[1] for l in loops for q in l]
    return min(X), min(Y), max(X), max(Y)


def dalam(loops, x, y):
    """aturan genap-ganjil, jadi lubang ikut kehitung"""
    c = False
    for l in loops:
        n = len(l); j = n - 1
        for i in range(n):
            (x1, y1), (x2, y2) = l[i], l[j]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
            j = i
    return c


def potong_ruas(loops, a, b, luar=False):
    """bagian garis a-b yang ada di dalam (atau di luar) bidang"""
    dx, dy = b[0] - a[0], b[1] - a[1]; T = [0.0, 1.0]
    for l in loops:
        for p, q in zip(l, list(l[1:]) + [l[0]]):
            ex, ey = q[0] - p[0], q[1] - p[1]; k = dx * ey - dy * ex
            if abs(k) < 1e-12: continue
            t = ((p[0] - a[0]) * ey - (p[1] - a[1]) * ex) / k; u = ((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / k
            if 0 < t < 1 and -1e-9 <= u <= 1 + 1e-9: T.append(t)
    T.sort(); o = []
    for s, t in zip(T, T[1:]):
        if t - s > 1e-7 and dalam(loops, a[0] + dx * (s + t) / 2, a[1] + dy * (s + t) / 2) != luar:
            p, q = (a[0] + dx * s, a[1] + dy * s), (a[0] + dx * t, a[1] + dy * t)
            if o and math.dist(o[-1][1], p) < 1e-6: o[-1] = (o[-1][0], q)
            else: o.append((p, q))
    return o


def gabung(A, B=(), eps=.01):
    """gabungan daerah A dikurangi daerah B. Tiap daerah boleh satu poligon [(x, y), ...] atau daftar loop [[...], [...]] yang berlubang.
    Keluarannya daftar loop garis tepi yang utuh, tanpa garis sambungan di tengah. Beton yang dicor bareng keluar jadi satu bentuk."""
    daerah = lambda D: [r if isinstance(r[0][0], (list, tuple)) else [r] for r in D if r]
    A, B = daerah(A), daerah(B); KA, KB = [batas(r) for r in A], [batas(r) for r in B]; E = []
    for r in A + B:
        for l in r:
            for a, b in zip(l, list(l[1:]) + [l[0]]):
                if math.dist(a, b) > 1e-7: E.append((a, b, min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))
    def isi(x, y):
        for r, k in zip(B, KB):
            if k[0] <= x <= k[2] and k[1] <= y <= k[3] and dalam(r, x, y): return False
        return any(k[0] <= x <= k[2] and k[1] <= y <= k[3] and dalam(r, x, y) for r, k in zip(A, KA))
    R = {}; kunci = lambda p: (round(p[0], 2), round(p[1], 2))
    for a, b, x0, y0, x1, y1 in E:
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); T = [0.0, 1.0]
        for c, d, u0, v0, u1, v1 in E:
            if u1 < x0 - eps or u0 > x1 + eps or v1 < y0 - eps or v0 > y1 + eps: continue
            ex, ey = d[0] - c[0], d[1] - c[1]; k = dx * ey - dy * ex
            if abs(k) > 1e-9 * L * math.hypot(ex, ey):
                t = ((c[0] - a[0]) * ey - (c[1] - a[1]) * ex) / k; u = ((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / k
                if 0 < t < 1 and -1e-6 <= u <= 1 + 1e-6: T.append(t)
            elif abs((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / L < eps:
                for q in (c, d):
                    t = ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / L / L
                    if 0 < t < 1: T.append(t)
        T.sort(); nx, ny = -dy / L * eps, dx / L * eps
        for s, t in zip(T, T[1:]):
            if (t - s) * L < eps / 2: continue
            mx, my = a[0] + dx * (s + t) / 2, a[1] + dy * (s + t) / 2; ki, ka = isi(mx + nx, my + ny), isi(mx - nx, my - ny)
            if ki == ka: continue
            p, q = (a[0] + dx * s, a[1] + dy * s), (a[0] + dx * t, a[1] + dy * t)
            if ka: p, q = q, p
            R[(kunci(p), kunci(q))] = (p, q)              # daerahnya selalu di sisi +normal
    M = {}
    for (kp, kq), (p, q) in R.items():
        if kp != kq: M.setdefault(kp, []).append((kq, p, q))
    out = []
    while M:
        k0 = next(iter(M)); k, l, arah = k0, [], None
        while k in M:
            C = M[k]; i = 0
            if len(C) > 1 and arah is not None:
                def belok(c): v = math.atan2(c[2][1] - c[1][1], c[2][0] - c[1][0]); return (v - arah + math.pi) % (2 * math.pi)
                i = max(range(len(C)), key=lambda j: belok(C[j]))
            kq, p, q = C.pop(i); arah = math.atan2(q[1] - p[1], q[0] - p[0]); l.append(p)
            if not C: del M[k]
            k = kq
            if k == k0: break
        l = lurus(l)
        if len(l) > 2 and abs(luas(l)) > eps: out.append(l)
    return out


def lurus(l, tol=1e-4):
    """buang titik di tengah garis lurus"""
    ubah = True; l = list(l)
    while ubah and len(l) > 3:
        ubah = False
        for i in range(len(l)):
            a, b, c = l[i - 1], l[i], l[(i + 1) % len(l)]; d = math.dist(a, c) or 1
            if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / d < tol * 10 and (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1]) >= 0:
                l.pop(i); ubah = True; break
    return l


def pinggir(loops, t):
    """pita setebal t di sisi dalam garis tepi, buat plester"""
    o = []
    for l in loops:
        for a, b in zip(l, list(l[1:]) + [l[0]]):
            L = math.dist(a, b)
            if L < 1e-6: continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; nx, ny = -uy * t, ux * t; e = t - .02
            a2, b2 = (a[0] - ux * e, a[1] - uy * e), (b[0] + ux * e, b[1] + uy * e)
            o.append([a2, b2, (b2[0] + nx, b2[1] + ny), (a2[0] + nx, a2[1] + ny)])
    return o


def geser(p, d, tutup=False):
    """garis patah digeser sejajar sejauh d ke kiri arah jalannya, tiap patahan tetap nyambung"""
    n = len(p); L = []
    for a, b in zip(p, p[1:] + (p[:1] if tutup else [])):
        l = math.dist(a, b); nx, ny = -(b[1] - a[1]) / l * d, (b[0] - a[0]) / l * d; L.append(((a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny)))
    def temu(s, t):
        (x1, y1), (x2, y2) = s; (x3, y3), (x4, y4) = t; D = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(D) < 1e-9: return s[1]
        a, b = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4; return (a * (x3 - x4) - (x1 - x2) * b) / D, (a * (y3 - y4) - (y1 - y2) * b) / D
    if tutup: return [temu(L[i - 1], L[i]) for i in range(n)]
    return [L[0][0]] + [temu(a, b) for a, b in zip(L, L[1:])] + [L[-1][1]]


def arsir(loops, sudut, jarak, mulai=0.0):
    """keluarga garis sejajar di dalam bidang. sudut derajat, berlawanan jarum jam dilihat di kertas"""
    t = math.radians(sudut); c, s = math.cos(t), math.sin(t)
    R = [[(x * c - y * s, x * s + y * c) for x, y in l] for l in loops]; o = []; y0, y1 = batas(R)[1], batas(R)[3]
    for k in range(math.ceil((y0 - mulai) / jarak), math.floor((y1 - mulai) / jarak) + 1):
        y = k * jarak + mulai + 1e-7; X = []
        for l in R:
            for (xa, ya), (xb, yb) in zip(l, l[1:] + l[:1]):
                if (ya > y) != (yb > y): X.append(xa + (xb - xa) * (y - ya) / (yb - ya))
        X.sort()
        for a, b in zip(X[::2], X[1::2]):
            if b - a > .05: o.append((a * c + y * s, -a * s + y * c, b * c + y * s, -b * s + y * c))
    return o


def acak(i, j, k=0): v = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return v - math.floor(v)


def tebar(loops, jarak, k=0):
    """titik acak yang tetap sama tiap digambar ulang"""
    x0, y0, x1, y1 = batas(loops)
    P = [((a + acak(a, b, k)) * jarak, (b + acak(a, b, k + 2)) * jarak) for b in range(math.floor(y0 / jarak), math.ceil(y1 / jarak) + 1) for a in range(math.floor(x0 / jarak), math.ceil(x1 / jarak) + 1)]
    return [p for p in P if dalam(loops, *p)]


def anyam(loops, sel=3.0, n=4):
    """arsir tanah: ikatan garis miring yang arahnya gantian"""
    x0, y0, x1, y1 = batas(loops); o = []; r = sel * .36
    for j in range(math.floor(y0 / sel / .93) - 1, math.ceil(y1 / sel / .93) + 2):
        for i in range(math.floor(x0 / sel) - 1, math.ceil(x1 / sel) + 2):
            cx, cy = (i + (.5 if j % 2 else 0)) * sel, j * sel * .93; a = math.radians(45 if (i + j) % 2 else -45); c, s = math.cos(a), math.sin(a)
            for k in range(n):
                q = (k - (n - 1) / 2) * sel * .175; p = (cx - q * s - r * c, cy + q * c - r * s); e = (cx - q * s + r * c, cy + q * c + r * s)
                o += [(u[0], u[1], v[0], v[1]) for u, v in potong_ruas(loops, p, e)]
    return o


def halus(P, tutup=True, n=7):
    """kurva halus lewat titik-titik (Catmull-Rom), keluar jadi garis patah pendek"""
    m = len(P); o = []
    for i in range(m if tutup else m - 1):
        p0 = P[(i - 1) % m] if tutup or i > 0 else P[i]; p1 = P[i]; p2 = P[(i + 1) % m]; p3 = P[(i + 2) % m] if tutup or i + 2 < m else p2
        for k in range(n):
            t = k / n; o.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return o if tutup else o + [P[-1]]


def tanpa_lubang(loops):
    """bidang berlubang jadi satu poligon dengan celah setipis nol, karena isian LayOut tidak kenal lubang"""
    L = sorted((list(l) for l in loops), key=lambda l: -abs(luas(l))); out = []
    for l in L:
        induk = next((o for o in out if dalam([o], *_titik_dalam(l))), None)
        if induk is None: out.append(l); continue
        if (luas(induk) > 0) == (luas(l) > 0): l.reverse()
        i, j = min(((i, j) for i in range(len(induk)) for j in range(len(l))), key=lambda q: math.dist(induk[q[0]], l[q[1]]))
        induk[i:i + 1] = [induk[i]] + l[j:] + l[:j + 1] + [induk[i]]
    return out


def gelap(c):
    """garis tipis warna gelap tetap nyoret tulisan, garis tipis pucat tidak"""
    c = c or "#000"; c = "#" + "".join(x * 2 for x in c[1:]) if len(c) == 4 else c
    return c[0] == "#" and sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) / 3 < 0x78


def kena_kotak(p, q, b):
    """garis p-q lewat dalam kotak b"""
    t0, t1 = 0.0, 1.0
    for s, e, lo, hi in ((p[0], q[0], b[0], b[2]), (p[1], q[1], b[1], b[3])):
        d = e - s
        if abs(d) < 1e-9:
            if s <= lo or s >= hi: return False
            continue
        a, c = sorted(((lo - s) / d, (hi - s) / d)); t0, t1 = max(t0, a), min(t1, c)
        if t0 >= t1: return False
    return True


def terdekat(p, x, y):
    """titik di tepi poligon tertutup p yang paling dekat ke (x, y)"""
    R = []
    for (a, b), (c, d) in zip(p, list(p[1:]) + [p[0]]):
        l = (c - a) ** 2 + (d - b) ** 2; t = max(0, min(1, ((x - a) * (c - a) + (y - b) * (d - b)) / l)) if l else 0; R.append((a + t * (c - a), b + t * (d - b)))
    return min(R, key=lambda q: math.dist(q, (x, y)))


def _titik_dalam(l):
    x0, y0, x1, y1 = batas([l])
    for k in range(1, 40):
        y = y0 + (y1 - y0) * ((k * .381966) % 1); s = arsir([l], 0, 1e9, y)
        if s: return (s[0][0] + s[0][2]) / 2, y
    return l[0]


# ------------------------------------------------------------------ kertas
def ke_png(nama, w=420, h=297, px=4200):
    """nama.svg yang kanvasnya bujur sangkar jadi nama.png seukuran kertas w x h mm. Di Mac pakai qlmanage, di tempat lain Chromium lewat Playwright"""
    q = px / max(w, h); W_, H_ = str(int(w * q)), str(int(h * q))
    if shutil.which("qlmanage"):
        d = os.path.dirname(os.path.abspath(nama)); subprocess.run(["qlmanage", "-t", "-s", str(px), "-o", d, nama + ".svg"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=60)
        t = nama + ".svg.png"; subprocess.run(["sips", "-c", H_, W_, t, "--out", nama + ".png"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True); os.remove(t)
    elif shutil.which("node"):
        js = "const{chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:%d,height:%d}});await p.setContent('<style>*{margin:0}svg{width:%dpx;height:%dpx}</style>'+require('fs').readFileSync(process.argv[1],'utf8'));await p.screenshot({path:process.argv[2],clip:{x:%d,y:%d,width:%s,height:%s}});await b.close()})()" % (px, px, px, px, (px - w * q) / 2, (px - h * q) / 2, W_, H_)
        subprocess.run(["node", "-e", js, nama + ".svg", nama + ".png"], check=True)
    return nama + ".png"


class Kertas:
    def __init__(s, w=420.0, h=297.0): s.w, s.h, s.B, s.lp, s._tag, s._klip, s._svg, s._pucat = w, h, [], "GARIS POTONG", None, None, False, None; s.info = []; s.asx, s.asy = [], []; s._tumpuk = (None,)

    @contextmanager
    def lapis(s, n):
        a = s.lp; assert n in LAPIS, n; s.lp = n; yield s; s.lp = a

    @contextmanager
    def tag(s, t):
        """nama benda, dipakai waktu lembarnya dicek"""
        a = s._tag; s._tag = t; yield s; s._tag = a

    @contextmanager
    def klip(s, x0, y0, x1, y1):
        a = s._klip; k = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        if a: k = (max(k[0], a[0]), max(k[1], a[1]), min(k[2], a[2]), min(k[3], a[3]))
        s._klip = k; yield s; s._klip = a

    @contextmanager
    def cuma_svg(s):
        a = s._svg; s._svg = True; yield s; s._svg = a

    @contextmanager
    def pucat(s, k=.58, tebal=None):
        """latar setengah warna: denah dasar di bawah gambar lantai, plafon, struktur, dan MEP. Garis jadi tipis dan abu, isian makin muda, supaya benda yang dibahas yang kebaca duluan.
        k = seberapa dekat ke putih. Isi latar tidak ikut dicatat, jadi tidak ditagih kode kolom atau kode kusen"""
        a = s._pucat; s._pucat = (k, tebal or G["sedang"]); yield s; s._pucat = a

    def catat(s, jenis, **o):
        if not s._pucat: s.info.append({"jenis": jenis, **o})

    def _(diri, **o):
        o["lp"] = diri.lp
        if diri._tag: o["tag"] = diri._tag
        if diri._svg: o["svg"] = True
        if diri._pucat:
            for q in ("c", "isi"):
                if o.get(q): o[q] = muda(o[q], diri._pucat[0])
            if o.get("w"): o["w"] = min(o["w"], diri._pucat[1])
        diri.B.append(o)

    # ---- benda dasar
    def poli(s, p, w=None, c="#000", isi=None, tutup=True, pola=None, ujung=None):
        p = [(float(a), float(b)) for a, b in p]; k = s._klip
        if len(p) < 2: return
        if k:
            x0, y0, x1, y1 = batas([p])
            if x0 >= k[0] and y0 >= k[1] and x1 <= k[2] and y1 <= k[3]: pass
            elif x1 < k[0] or x0 > k[2] or y1 < k[1] or y0 > k[3]: return
            else:
                if isi:
                    q = _klip_isi(p, k)
                    if len(q) > 2: s._(j="poli", p=q, w=None, c=c, isi=isi, tutup=True, pola=None)
                if w:
                    for q in _klip_garis(p + p[:1] if tutup else p, k): s._(j="poli", p=q, w=w, c=c, isi=None, tutup=False, pola=pola)
                return
        s._(j="poli", p=p, w=w, c=c, isi=isi, tutup=tutup, pola=pola, **({"ujung": ujung} if ujung else {}))

    def garis(s, x0, y0, x1, y1, w=.13, c="#000", pola=None): s.poli([(x0, y0), (x1, y1)], w, c, None, False, pola)
    def kotak(s, x0, y0, x1, y1, w=None, c="#000", isi=None, **o): s.poli([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], w, c, isi, **o)

    def bidang(s, loops, isi=None, w=None, c="#000"):
        """bidang berlubang: isian sekali, garis tepi per loop"""
        if not loops: return
        if isi and not s._klip: s._(j="bidang", loops=[[(float(a), float(b)) for a, b in l] for l in loops], isi=isi)
        elif isi:
            for l in tanpa_lubang(loops): s.poli(l, None, isi=isi)
        if w:
            for l in loops: s.poli(l, w, c)

    def bulat(s, x, y, r, w=None, c="#000", isi=None, pola=None):
        if r <= 0: raise ValueError("lingkaran di (%.1f, %.1f) jari-jarinya %.2f: LayOut berhenti di sini" % (x, y, r))
        k = s._klip
        if k and not (x - r >= k[0] and y - r >= k[1] and x + r <= k[2] and y + r <= k[3]):
            s.poli([(x + r * math.cos(i * math.pi / 24), y + r * math.sin(i * math.pi / 24)) for i in range(48)], w, c, isi); return
        s._(j="bulat", x=float(x), y=float(y), r=float(r), w=w, c=c, isi=isi, pola=pola)

    def busur(s, x, y, r, a0, a1, w=.13, c="#000", pola=None):
        n = max(4, math.ceil(abs(a1 - a0) / 4)); s.poli([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w, c, None, False, pola)

    def banyak(s, g, w=.09, c="#000"):
        """banyak garis pendek jadi satu grup: arsir, nat, rumput"""
        k = s._klip; o = []
        for x0, y0, x1, y1 in g:
            if k:
                for q in _klip_garis([(x0, y0), (x1, y1)], k): o.append((*q[0], *q[1]))
            else: o.append((x0, y0, x1, y1))
        if o: s._(j="banyak", g=[tuple(map(float, q)) for q in o], w=w, c=c)

    def titik(s, p, r=.1, c="#777"):
        k = s._klip; p = [q for q in p if not k or (k[0] <= q[0] <= k[2] and k[1] <= q[1] <= k[3])]
        if p: s._(j="titik", p=[(float(a), float(b)) for a, b in p], r=r, c=c)

    def teks(s, t, x, y, h=None, j="cl", b=False, c="#000", rot=0, latar=False, asli=False):
        """h tinggi huruf kapital di kertas. j: t/c/b (atas, tengah, bawah) + l/c/r (kiri, tengah, kanan)"""
        t = str(t); k = s._klip
        if not t or (k and not (k[0] <= x <= k[2] and k[1] <= y <= k[3])): return
        s._(j="teks", s=t if asli else t.upper(), x=float(x), y=float(y), h=h or H["label"], a=j, b=b, c=c, rot=rot, latar=latar)

    def foto(s, path, x0, y0, x1, y1): s._(j="foto", path=path, k=(x0, y0, x1, y1))

    def ukur(s, arah, pos, ps, skala, ext=None, h=None):
        """rantai ukuran. arah h: ps deretan x di garis y=pos. arah v: ps deretan y di garis x=pos. ext = ujung garis bantu dekat benda"""
        n = sorted({R3(p) for p in ps})
        if len(n) > 1:
            with s.lapis("DIMENSI"): s._(j="ukur", arah=arah, pos=float(pos), ps=n, skala=skala, ext=None if ext is None else float(ext), h=h or H["ukuran"])

    def _coret(s, o, t, x, y, h, rot):
        """angka ukuran yang dilewati garis tipis benda di bawahnya dikasih kotak putih. Kalau yang lewat garis tebal (potongan), angkanya dibiarkan dan ditolak gerbang: harus digeser"""
        k = (len(s.B), id(s.B[-1]))
        if s._tumpuk[0] != k:
            U = s.urut(); ext = lambda b: [((u, b["pos"]), (u, b["ext"])) if b["arah"] == "h" else ((b["pos"], u), (b["ext"], u)) for u in b["ps"]] if b["ext"] is not None else []
            R = [(n, b, batas(ext(b)) if b["j"] == "ukur" else batas([b["p"]]) if b["j"] == "poli" else (b["x"] - b["r"], b["y"] - b["r"], b["x"] + b["r"], b["y"] + b["r"]) if b["j"] == "bulat" else (min(min(g[0], g[2]) for g in b["g"]), min(min(g[1], g[3]) for g in b["g"]), max(max(g[0], g[2]) for g in b["g"]), max(max(g[1], g[3]) for g in b["g"])))
                                for n, b in enumerate(U) if b["lp"] != "KOP" and b["j"] in ("poli", "banyak", "bulat", "ukur") and (b["j"] != "banyak" or b["g"]) and (b["j"] != "ukur" or ext(b))]
            s._tumpuk = (k, R[::-1], {id(b): n for n, b in enumerate(U)})
        u, v = (lebar(t, h) / 2 - .25, h / 2 - .25)[::-1 if rot else 1]; q = (x - u, y - v, x + u, y + v); i = s._tumpuk[2][id(o)]; kena = False
        for n, b, d in s._tumpuk[1]:                         # dari yang paling atas di bawah angkanya
            if n > i or d[2] < q[0] or d[0] > q[2] or d[3] < q[1] or d[1] > q[3]: continue
            w = b.get("w") or 0
            if b["j"] == "ukur": kena = kena or n < i and any(kena_kotak(*(((e, b["pos"]), (e, b["ext"])) if b["arah"] == "h" else ((b["pos"], e), (b["ext"], e))), q) for e in b["ps"]); continue      # garis bantu rantai lain
            if b["j"] != "bulat" and (w >= .25 or w >= .13 and gelap(b.get("c"))):
                p = b.get("p"); G_ = [((e[0], e[1]), (e[2], e[3])) for e in b["g"]] if b["j"] == "banyak" else zip(p, p[1:] + p[:1]) if b["tutup"] else zip(p, p[1:])
                if any(kena_kotak(e, f, q) for e, f in G_):
                    if w >= .35: return False
                    kena = True
            if b.get("isi") and (b["j"] == "bulat" and math.hypot(max(abs(q[0] - b["x"]), abs(q[2] - b["x"])), max(abs(q[1] - b["y"]), abs(q[3] - b["y"]))) < b["r"] or b["j"] == "poli" and dalam([b["p"]], q[0], q[1]) and dalam([b["p"]], q[2], q[3])): break      # yang di bawah isian ini sudah tertutup
        return kena

    def _angka(s, o, coret=False):
        """letak angka tiap ruas ukuran. Ruas sempit: angkanya naik satu baris. Kena garis as: angkanya geser. khusus = bukan letak bawaan, atau berkotak putih (coret=True: dicek lawan garis benda di bawahnya)"""
        q, h, r = o["pos"], o["h"], []; hz = o["arah"] == "h"; A = s.asx if hz else s.asy
        for a, b in zip(o["ps"], o["ps"][1:]):
            t = "%d" % round((b - a) * o["skala"]); w = lebar(t, h) / 2; m = (a + b) / 2; n = q - ANGKA[h] - h / 2; k = False
            if 2 * w > b - a - .8: n -= h + .1; k = True
            else:
                kena = [g for g in A if abs(g - m) < w + .4]
                if kena: g = kena[0]; u, v = g - w - .8, g + w + .8; m = u if u - w - .4 > a and (m <= g or v + w + .4 > b) else v; k = True
            r.append([t, m, n, h, k, w])
        for _ in range(4):                                   # dua ruas sempit bersebelahan: angkanya saling geser
            for i, j in zip(r, r[1:]):
                g = i[5] + j[5] + .7 - (j[1] - i[1])
                if i[4] and j[4] and abs(i[2] - j[2]) < .1 and g > 0: i[1] -= g / 2; j[1] += g / 2
        r = [(t, m, n, h, 0, k) if hz else (t, n, m, h, 90, k) for t, m, n, h, k, _ in r]
        return [(*a[:5], a[5] or s._coret(o, *a[:5])) for a in r] if coret else r

    # ---- keluar
    def urut(s): return sorted(s.B, key=lambda o: LAPIS.index(o["lp"]))

    def svg(s, atas=(), kotak=None):
        f = lambda v: ("%.3f" % v).rstrip("0").rstrip(".") or "0"; E = []
        def gaya(o, isi="none"):
            a = 'fill="%s"' % (o.get("isi") or isi)
            if o.get("w"): a += ' stroke="%s" stroke-width="%s"' % (o["c"], f(o["w"]))
            if o.get("w") and o.get("pola"): a += ' stroke-dasharray="%s"' % " ".join(map(str, POLA[o["pola"]]))
            return a
        jalan = lambda p, z: "M" + "L".join("%s %s" % (f(a), f(b)) for a, b in p) + ("Z" if z else "")
        def tulis(t, x, y, h, a, b, c, rot, latar):
            wl = lebar(t, h); y0 = {"t": y, "c": y - h / 2, "b": y - h}[a[0]]; x0 = {"l": x, "c": x - wl / 2, "r": x - wl}[a[1]]; tr = ' transform="rotate(%s %s %s)"' % (f(-rot), f(x), f(y)) if rot else ""
            if latar: k = latar_teks(t, x, y, h, a); E.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#fff"%s/>' % (f(k[0]), f(k[1]), f(k[2] - k[0]), f(k[3] - k[1]), tr))
            E.append('<text x="%s" y="%s" font-size="%s" text-anchor="%s"%s fill="%s"%s>%s</text>' % (f(x), f(y0 + h), f(h / .716), {"l": "start", "c": "middle", "r": "end"}[a[1]], ' font-weight="700"' if b else "", c, tr, t.replace("&", "&amp;").replace("<", "&lt;")))
        for o in s.urut() + list(atas):
            j = o["j"]
            if j == "poli": E.append('<path d="%s" %s stroke-linejoin="%s"/>' % (jalan(o["p"], o["tutup"]), gaya(o), "miter" if (o.get("w") or 0) >= .3 else "round"))
            elif j == "bidang": E.append('<path fill-rule="evenodd" d="%s" fill="%s"/>' % ("".join(jalan(l, 1) for l in o["loops"]), o["isi"]))
            elif j == "bulat": E.append('<circle cx="%s" cy="%s" r="%s" %s/>' % (f(o["x"]), f(o["y"]), f(o["r"]), gaya(o)))
            elif j == "banyak": E.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % ("".join("M%s %sL%s %s" % tuple(map(f, q)) for q in o["g"]), o["c"], f(o["w"])))
            elif j == "titik": E.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % ("".join("M%s %sh.01" % (f(a), f(b)) for a, b in o["p"]), o["c"], f(2 * o["r"])))
            elif j == "teks": tulis(o["s"], o["x"], o["y"], o["h"], o["a"], o["b"], o["c"], o["rot"], o["latar"])
            elif j == "foto":
                import base64
                x0, y0, x1, y1 = o["k"]; m = "png" if o["path"].lower().endswith("png") else "jpeg"
                E.append('<image x="%s" y="%s" width="%s" height="%s" preserveAspectRatio="xMidYMid meet" href="data:image/%s;base64,%s"/>' % (f(x0), f(y0), f(x1 - x0), f(y1 - y0), m, base64.b64encode(open(o["path"], "rb").read()).decode()))
            elif j == "ukur":
                P, q, h = o["ps"], o["pos"], o["h"]; T = lambda u, v: (u, v) if o["arah"] == "h" else (v, u); gb = G["bantu"]
                for u in P:
                    if o["ext"] is not None and abs(o["ext"] - q) > .3: r = 1 if o["ext"] > q else -1; E.append('<path d="%s" stroke="#777" stroke-width="%s" fill="none"/>' % (jalan([T(u, q - r * 1.2), T(u, o["ext"])], 0), gb))
                    a, b = (u, q) if o["arah"] == "h" else (q, u); r = -1 if o["arah"] == "h" else 1; E.append('<path d="M%s %sl1.8 %s" stroke="#000" stroke-width="%s"/>' % (f(a - .9), f(b - .9 * r), 1.8 * r, G["lihat"]))
                E.append('<path d="%s" stroke="#000" stroke-width="%s"/>' % (jalan([T(P[0] - 1.4, q), T(P[-1] + 1.4, q)], 0), gb))
                for t, x, y, hh, rot, khusus in s._angka(o, True): tulis(t, x, y, hh, "cc", False, "#000", rot, khusus)
        k = kotak or (0, 0, s.w, s.h); m = max(k[2] - k[0], k[3] - k[1]); x0, y0 = (k[0] + k[2] - m) / 2, (k[1] + k[3] - m) / 2      # kanvas bujur sangkar, gambarnya di tengah
        return '<svg xmlns="http://www.w3.org/2000/svg" width="%s" height="%s" viewBox="%s %s %s %s" font-family="\'Arial Narrow\',\'Liberation Sans Narrow\',\'Helvetica Neue\',Arial,sans-serif"><rect x="%s" y="%s" width="%s" height="%s" fill="#fff"/>%s</svg>' % (f(m * 4), f(m * 4), f(x0), f(y0), f(m), f(m), f(x0), f(y0), f(m), f(m), "".join(E))

    def simpan(s, nama, px=4200, atas=(), kotak=None):
        """nama.svg dan nama.png. kotak (x0, y0, x1, y1) mm kertas buat ngintip sebagian"""
        open(nama + ".svg", "w", encoding="utf-8").write(s.svg(atas, kotak)); k = kotak or (0, 0, s.w, s.h); return ke_png(nama, k[2] - k[0], k[3] - k[1], px)

    def layout(s):
        """daftar isi buat SGKLembar: [fungsi, lapis, isian, pilihan]"""
        rgb = lambda c: [int((c if len(c) > 4 else "#" + "".join(q * 2 for q in c[1:]))[i:i + 2], 16) for i in (1, 3, 5)]; P = lambda p: [[R3(a), R3(b)] for a, b in p]; O = []
        def pil(o):
            r = {}
            if o.get("w") and o["c"] != "#000": r["c"] = rgb(o["c"])
            if o.get("isi"): r["isi"] = rgb(o["isi"])
            if o.get("w") and o.get("pola"): r["pola"], r["ps"] = POLA_LO[o["pola"]]
            return r
        for o in s.urut():
            if o.get("svg"): continue
            j, lp = o["j"], o["lp"]
            if j == "poli": O.append(["poli", lp, [P(o["p"]), o["w"]], {**pil(o), **({} if o["tutup"] else {"tutup": False})}])
            elif j == "bidang": O += [["poli", lp, [P(l), None], {"isi": rgb(o["isi"])}] for l in tanpa_lubang(o["loops"])]
            elif j == "bulat": O.append(["bulat", lp, [R3(o["x"]), R3(o["y"]), R3(o["r"]), o["w"]], pil(o)])
            elif j == "banyak": O.append(["banyak", lp, [[[R3(q) for q in g] for g in o["g"]], o["w"]], {"c": rgb(o["c"])}])
            elif j == "titik": O.append(["taburan", lp, [P(o["p"]), o["r"]], {"c": rgb(o["c"])}])
            elif j == "teks": O.append(["teks", lp, [o["s"] if not o["s"].startswith(":") else " " + o["s"], R3(o["x"]), R3(o["y"]), o["h"]], {"j": ":" + o["a"], "asli": True, **({"b": True} if o["b"] else {}), **({"c": rgb(o["c"])} if o["c"] != "#000" else {}), **({"rot": o["rot"]} if o["rot"] else {}), **({"latar": True} if o["latar"] else {})}])
            elif j == "foto": O.append(["gambar", lp, [o["path"], *map(R3, o["k"]), False], {}])
            elif j == "ukur":
                A = s._angka(o, True); O.append(["dim", lp, [":" + o["arah"], R3(o["pos"]), o["ps"], o["skala"]], {"ext": R3(o["ext"] - o["pos"]) if o["ext"] is not None else None, "h": o["h"], **({"kosong": [i for i, q in enumerate(A) if q[5]]} if any(q[5] for q in A) else {})}])
                O += [["teks", lp, [t, R3(x), R3(y), h], {"j": ":cc", "asli": True, "latar": True, **({"rot": rot} if rot else {})}] for t, x, y, h, rot, k in A if k]
        return O


def _klip_isi(p, k):
    for ax, v, s in ((0, k[0], 1), (0, k[2], -1), (1, k[1], 1), (1, k[3], -1)):
        o = []
        for a, b in zip(p, p[1:] + p[:1]):
            da, db = (a[ax] - v) * s, (b[ax] - v) * s
            if da >= 0: o.append(a)
            if (da >= 0) != (db >= 0): t = da / (da - db); o.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        p = o
        if not p: return []
    return p


def _klip_garis(p, k):
    out = []
    for a, b in zip(p, p[1:]):
        t0, t1 = 0.0, 1.0; dx, dy = b[0] - a[0], b[1] - a[1]; ok = True
        for d, q in ((-dx, a[0] - k[0]), (dx, k[2] - a[0]), (-dy, a[1] - k[1]), (dy, k[3] - a[1])):
            if abs(d) < 1e-12:
                if q < 0: ok = False
            else:
                r = q / d
                if d < 0: t0 = max(t0, r)
                else: t1 = min(t1, r)
        if not ok or t1 - t0 < 1e-9: continue
        u, v = (a[0] + dx * t0, a[1] + dy * t0), (a[0] + dx * t1, a[1] + dy * t1)
        if out and math.dist(out[-1][-1], u) < 1e-7: out[-1].append(v)
        else: out.append([u, v])
    return out


# ------------------------------------------------------------------ pandangan berskala
class Papan:
    """tempat gambar berskala. Semua masukan mm asli, tebal garis dan huruf mm kertas"""
    def __init__(s, K, T, k): s.K, s.T, s.k = K, T, k
    def P(s, p): return [s.T(*q) for q in p]
    def poli(s, p, w=None, **o): s.K.poli(s.P(p), w, **o)
    def garis(s, x0, y0, x1, y1, w=.13, **o): s.K.poli(s.P([(x0, y0), (x1, y1)]), w, tutup=False, **o)
    def kotak(s, x0, y0, x1, y1, w=None, **o): s.poli([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], w, **o)
    def bulat(s, x, y, r, w=None, **o): s.K.bulat(*s.T(x, y), r * s.k, w, **o)
    def bidang(s, loops, isi=None, w=None, **o): s.K.bidang([s.P(l) for l in loops], isi, w, **o)
    def kurva(s, p, w=None, tutup=True, **o): s.poli(halus(p, tutup), w, tutup=tutup, **o)
    def busur(s, x, y, r, a0, a1, w=.13, **o):
        n = max(4, math.ceil(abs(a1 - a0) / 4)); s.poli([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w, tutup=False, **o)
    def kbulat(s, x0, y0, x1, y1, r, w=None, **o):
        """kotak sudut bulat"""
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        s.poli([(cx + r * math.cos(math.radians(a + d)), cy + r * math.sin(math.radians(a + d))) for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)) for d in range(0, 91, 15)], w, **o)
    def banyak(s, g, w=.09, **o): s.K.banyak([(*s.T(a, b), *s.T(c, d)) for a, b, c, d in g], w, **o)
    def titik(s, p, r=.1, **o): s.K.titik(s.P(p), r, **o)
    def teks(s, t, x, y, h=None, dx=0, dy=0, **o): a, b = s.T(x, y); s.K.teks(t, a + dx, b + dy, h, **o)
    def arsir(s, loops, sudut, jarak, w=None, c=None, mulai=0): s.K.banyak(arsir([s.P(l) for l in loops], sudut, jarak, mulai), w or G["arsir"], c or W["arsir"])


class Pandang(Papan):
    """naik=True buat potongan dan tampak (z ke atas), naik=False buat denah (y ke bawah kertas)"""
    def __init__(s, K, ox, oy, skala, naik=False, mirror=False):
        s.ox, s.oy, s.skala, s.naik = ox, oy, skala, naik; k = 1.0 / skala; m = -1 if mirror else 1; super().__init__(K, lambda x, y: (ox + m * x * k, oy - y * k if naik else oy + y * k), k)
    def X(s, x): return s.T(x, 0)[0]
    def Y(s, y): return s.T(0, y)[1]
    def ukur_h(s, xs, y, ext=None, h=None): s.K.ukur("h", y, [s.X(x) for x in xs], s.skala, ext, h)
    def ukur_v(s, ys, x, ext=None, h=None): s.K.ukur("v", x, [s.Y(y) for y in ys], s.skala, ext, h)
    def letak(s, x, y, hadap="bawah", cermin=False):
        """sistem koordinat benda: 0,0 di titik tempelnya, +y ke arah hadapnya di kertas, +x ke kanan kalau hadap bawah"""
        a = math.radians({"bawah": 0, "kanan": 90, "atas": 180, "kiri": 270}.get(hadap, hadap)); c, d = math.cos(a), math.sin(a); X, Y = s.T(x, y); k = s.k; m = -1 if cermin else 1
        return Papan(s.K, lambda u, v: (X + k * (m * u * c + v * d), Y + k * (-m * u * d + v * c)), k)
    def jendela(s, x0, y0, x1, y1): (a, b), (c, d) = s.T(x0, y0), s.T(x1, y1); return s.K.klip(a, b, c, d)
