"""proyeksi.py: ubah model viewport jadi garis 2D (denah, potongan, tampak).

Model dibaca dari paket viewport: elemen.json (daftar elemen) dan model.json (segitiga, cm). Garis yang ketutup benda lain
dibuang dengan urutan jarak per elemen, jadi hasilnya langsung bersih untuk gambar kerja.
"""
import base64, json, os
import numpy as np
from shapely import unary_union, set_precision
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge, polygonize



def satukan(P, g=.02):
    """gabung poligon, tahan terhadap segitiga yang nyaris gepeng"""
    P = [p for p in P if p is not None and not p.is_empty]
    if not P: return Polygon()
    for f in (lambda: unary_union(P, grid_size=g), lambda: unary_union([p.buffer(.015, join_style=2) for p in P]), lambda: unary_union([set_precision(p.buffer(.03), .05) for p in P])):
        try: return f()
        except Exception: continue
    return max(P, key=lambda p: p.area)


def lengket(S, tol=.13):
    """satukan ujung yang selisihnya di bawah tol, karena koordinat paket dibulatkan 0,05 cm"""
    P = S.reshape(-1, 2); sel, pusat = {}, []; idx = np.empty(len(P), int)
    for i, p in enumerate(P):
        c = (int(p[0] // tol), int(p[1] // tol)); k = None
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for j in sel.get((c[0] + a, c[1] + b), ()):
                    if abs(pusat[j][0] - p[0]) < tol and abs(pusat[j][1] - p[1]) < tol: k = j; break
        if k is None: k = len(pusat); pusat.append((round(float(p[0]), 2), round(float(p[1]), 2))); sel.setdefault(c, []).append(k)
        idx[i] = k
    return np.array(pusat)[idx].reshape(-1, 2, 2)


def tutup(S, maks=45):
    """model SketchUp sering tidak punya muka di ujung atau atas dinding yang ketutup benda lain. Ujung garis yang menggantung
    disambung: pasangan terdekat, plus garis lurus ke titik lain di ketinggian atau posisi yang sama"""
    K = {}
    for a, b in S:
        for p in (tuple(a), tuple(b)): K[p] = K.get(p, 0) + 1
    G = [p for p, n in K.items() if n % 2]
    if not G: return S
    J = sorted((np.hypot(p[0] - q[0], p[1] - q[1]), i, j) for i, p in enumerate(G) for j, q in enumerate(G) if i < j); pakai, baru = set(), []
    for d, i, j in J:
        if d > maks: break
        if i in pakai or j in pakai: continue
        pakai |= {i, j}; baru.append([G[i], G[j]])
    for ax in (0, 1):
        for lv in {round(p[ax], 1) for p in G}:
            Q = sorted({p[1 - ax] for p in K if abs(p[ax] - lv) < .15}); w = lv
            baru += [[(w, a), (w, b)] if ax == 0 else [(a, w), (b, w)] for a, b in zip(Q, Q[1:]) if b - a > .1]
    return np.concatenate([S, np.array(baru, float)]) if baru else S


def di_dalam(S, f, L):
    """bidang f ada di dalam garis tepi S. Dicek ke 4 arah: 3 ganjil pasti di dalam; 2 ganjil (dua ujung bolong) di dalam kalau
    minimal separuh kelilingnya memang garis asli L"""
    x, y = f.representative_point().coords[0]; a, b = S[:, 0], S[:, 1]; n = 0
    for u, v, p, q in ((0, 1, x, y), (1, 0, y, x)):
        c = (a[:, v] > q) != (b[:, v] > q); t = a[c, u] + (q - a[c, v]) / (b[c, v] - a[c, v]) * (b[c, u] - a[c, u]); n += int((t > p).sum() % 2) + int((t < p).sum() % 2)
    return n > 2 or (n == 2 and f.boundary.intersection(L.buffer(.06)).length > .48 * f.length)


UV = {0: (1, 2), 1: (0, 2), 2: (0, 1)}


class Model:
    def __init__(self, folder, elemen="elemen.json", model="model.json"):
        self.E = json.load(open(os.path.join(folder, elemen), encoding="utf-8")); m = json.load(open(os.path.join(folder, model))); b = base64.b64decode(m["b"])
        P = np.frombuffer(b[:m["np"]], "<i2").reshape(-1, 3) * m["u"] + np.array(m["o"]); I = np.frombuffer(b[m["np"]:], "<u2"); self.P = {}; pv = pi = 0
        for i, _, nv, ni in m["ch"]:
            self.P.setdefault(i, []).append((P[pv:pv + nv], I[pi:pi + ni].reshape(-1, 3).astype(int))); pv += nv; pi += ni
        self.T = {i: np.concatenate([v[f] for v, f in a]) for i, a in self.P.items()}

    def iris(self, i, ax, pos):
        """poligon bagian yang terpotong bidang ax=pos, koordinat (u, v) cm"""
        T = self.T.get(i)
        if T is None: return None
        s = T[:, :, ax] - (pos + 1.37e-3); k = (s > 0).sum(1); X = T[(k == 1) | (k == 2)]; s = s[(k == 1) | (k == 2)]
        if not len(X): return None
        u, v = UV[ax]; seg = []
        for t, d in zip(X, s):
            q = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                if (d[a] > 0) != (d[b] > 0):
                    r = d[a] / (d[a] - d[b]); p = t[a] + (t[b] - t[a]) * r; q.append((p[u], p[v]))
            if len(q) == 2 and q[0] != q[1]: seg.append(q)
        if not seg: return None
        S = lengket(np.array(seg, float)); S = S[np.hypot(*(S[:, 0] - S[:, 1]).T) > .02]; out = []
        if not len(S): return None
        L = MultiLineString([[tuple(a), tuple(b)] for a, b in S])
        for f in polygonize(unary_union(MultiLineString([[tuple(a), tuple(b)] for a, b in tutup(S)]))):
            if f.area > .02 and di_dalam(S, f, L): out.append(f)
        return satukan(out, .01) if out else None

    def bayang(self, i, ax, arah, pos=None, sampai=None):
        """siluet bagian elemen di belakang bidang potong. arah +1 melihat ke sumbu positif"""
        T = self.T.get(i)
        if T is None: return None, None
        d = (T[:, :, ax] - (pos if pos is not None else 0)) * arah
        if pos is not None:
            m = (d > -1e-6).any(1); T, d = T[m], d[m]
        if sampai is not None and len(T):
            m = d.min(1) < sampai; T, d = T[m], d[m]
        if not len(T): return None, None
        u, v = UV[ax]; P = []
        for t, s in zip(T, d):
            if pos is not None and s.min() < -1e-6:
                q = []
                for a in range(3):
                    b = (a + 1) % 3
                    if s[a] >= 0: q.append(t[a])
                    if (s[a] >= 0) != (s[b] >= 0): q.append(t[a] + (t[b] - t[a]) * s[a] / (s[a] - s[b]))
                if len(q) < 3: continue
                p = Polygon([(x[u], x[v]) for x in q])
            else: p = Polygon([(x[u], x[v]) for x in t])
            if p.area > 1e-3: P.append(p if p.is_valid else p.buffer(0))
        if not P: return None, None
        g = satukan(P).buffer(.04, join_style=2).buffer(-.04, join_style=2); return g, float(max(0, d.min()))

    def rusuk(self, i, ax, arah, sudut=38, pos=None):
        """rusuk tajam pada muka yang menghadap pengamat, untuk detail sanitair dan perabot"""
        T = self.T.get(i)
        if T is None: return []
        if pos is not None:
            m = ((T[:, :, ax] - pos) * arah > -1e-6).all(1); T = T[m]
        if not len(T): return []
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); l = np.linalg.norm(n, axis=1); ok = l > 1e-9; T, n = T[ok], n[ok] / l[ok][:, None]; h = -n[:, ax] * arah > .15; K = {}
        for k, t in enumerate(np.round(T, 2)):
            for a, b in ((0, 1), (1, 2), (2, 0)): K.setdefault(tuple(sorted((tuple(t[a]), tuple(t[b])))), []).append(k)
        c = np.cos(np.radians(sudut)); u, v = UV[ax]; o = []
        for (a, b), f in K.items():
            f = list(f); hd = [k for k in f if h[k]]
            if hd and (len(f) == 1 or any(not h[k] for k in f) or (len(f) > 1 and float(n[f[0]] @ n[f[1]]) < c)):
                p, q = (a[u], a[v]), (b[u], b[v])
                if p != q: o.append(LineString([p, q]))
        return o


def garis(g):
    if g is None or g.is_empty: return []
    if g.geom_type in ("LineString", "LinearRing"): return [list(g.coords)]
    if hasattr(g, "geoms"): return [c for x in g.geoms for c in garis(x)]
    return []


def rapikan(L, tol=.06):
    """satukan potongan garis yang segaris dan buang dobel"""
    if not L: return []
    try: g = unary_union(L, grid_size=.02)
    except Exception: g = unary_union(L)
    g = linemerge(g) if g.geom_type != "LineString" else g
    return [list(x.simplify(tol).coords) for x in (g.geoms if hasattr(g, "geoms") else [g]) if x.length > .6]


def susun(M, ids, ax, arah, pos, detail=(), sampai=None):
    """lukis dari yang terdekat: kembalikan {i: [garis]} yang benar-benar kelihatan di belakang bidang potong"""
    A = []
    for i in ids:
        g, j = M.bayang(i, ax, arah, pos, sampai)
        if g is not None and not g.is_empty: A.append((j, i, g))
    A.sort(key=lambda x: x[0]); tutup = None; H = {}
    for j, i, g in A:
        L = [g.boundary]
        if M.E[i]["c"] in detail: L += M.rusuk(i, ax, arah, pos=pos)
        if tutup is not None: t = tutup.buffer(-.05); L = [x.difference(t) for x in L]
        r = rapikan([x for x in L if not x.is_empty])
        if r: H[i] = r
        tutup = g if tutup is None else satukan([tutup, g])
    return H
