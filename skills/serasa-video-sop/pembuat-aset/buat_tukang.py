"""Bangun tukang ber-APD (badan, baju, rompi, helm, sarung tangan, boots) lalu tulis GLB.
Badan & baju: MakeHuman/MPFB (CC0). Boots: Poly Haven (CC0). Rompi, helm, tali: dibuat di sini.
Semua sendi diberi orientasi istirahat identitas supaya gampang dipose di JS.
"""
import bpy, sys, os, json, struct, math, glob
import numpy as np
import scipy.sparse as sp
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dasar

OUT = os.path.join(os.environ.get('SVS_KERJA', os.path.expanduser('~/svs-kerja')), 'orang/glb'); os.makedirs(OUT, exist_ok=True)


# ---------- alat mesh ----------
class M:
    def __init__(s, V, F, UV=None, W=None, N=None):
        s.V = np.asarray(V, float); s.F = np.asarray(F, int).reshape(-1, 3)
        s.UV = np.zeros((len(s.V), 2)) if UV is None else np.asarray(UV, float)
        s.W = W; s.N = N

    def salin(s): return M(s.V.copy(), s.F.copy(), s.UV.copy(), None if s.W is None else s.W.copy(), None if s.N is None else s.N.copy())


def normal(V, F, las=True):
    """normal halus, titik yang berimpit dianggap satu supaya sambungan UV tidak kelihatan"""
    if las:
        _, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True); inv = inv.reshape(-1)
    else: inv = np.arange(len(V))
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a); acc = np.zeros((inv.max() + 1, 3))
    # bobot sudut supaya hasilnya rapi di mesh kotak
    def sudut(p, q, r):
        u = q - p; v = r - p; k = (u * v).sum(1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1) + 1e-12); return np.arccos(np.clip(k, -1, 1))
    nn = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-15)
    for k, (p, q, r) in enumerate(((a, b, c), (b, c, a), (c, a, b))): np.add.at(acc, inv[F[:, k]], nn * sudut(p, q, r)[:, None])
    acc /= np.linalg.norm(acc, axis=1, keepdims=True) + 1e-15
    return acc[inv]


def klip(m, f):
    """potong mesh di garis f=0, sisakan bagian f>0 (tepi mulus, bukan bergerigi)"""
    f = np.where(np.abs(f) < 1e-9, 1e-9, f); pos = f > 0; F = m.F; k = pos[F].sum(1); utuh = F[k == 3]
    V, UV, W = [m.V], [m.UV], [m.W] if m.W is not None else None
    n0 = len(m.V); cache = {}; bv, bu, bw = [], [], []; baru = []
    def titik(i, j):
        key = (i, j) if i < j else (j, i)
        if key not in cache:
            t = f[key[0]] / (f[key[0]] - f[key[1]]); cache[key] = n0 + len(bv)
            bv.append(m.V[key[0]] * (1 - t) + m.V[key[1]] * t); bu.append(m.UV[key[0]] * (1 - t) + m.UV[key[1]] * t)
            if m.W is not None: bw.append(m.W[key[0]] * (1 - t) + m.W[key[1]] * t)
        return cache[key]
    for tri in F[(k == 1) | (k == 2)]:
        p = pos[tri]
        if p.sum() == 1:
            i = int(np.argmax(p)); a, b, c = tri[i], tri[(i + 1) % 3], tri[(i + 2) % 3]; baru.append((a, titik(a, b), titik(a, c)))
        else:
            i = int(np.argmin(p)); a, b, c = tri[i], tri[(i + 1) % 3], tri[(i + 2) % 3]; x, y = titik(a, b), titik(a, c); baru += [(x, b, c), (x, c, y)]
    V = np.vstack([m.V] + ([np.array(bv)] if bv else [])); UV = np.vstack([m.UV] + ([np.array(bu)] if bu else [])); W = None if m.W is None else np.vstack([m.W] + ([np.array(bw)] if bw else []))
    return rapikan(M(V, np.vstack([utuh.reshape(-1, 3), np.array(baru, int).reshape(-1, 3)]), UV, W))


def rapikan(m):
    if len(m.F) == 0: return m
    u, inv = np.unique(m.F, return_inverse=True)
    return M(m.V[u], inv.reshape(-1, 3), m.UV[u], None if m.W is None else m.W[u], None if m.N is None else m.N[u])


def tepi(F):
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1); u, c = np.unique(e, axis=0, return_counts=True); return u, c


def haluskan(V, F, n=10, lam=0.5, jaga=None):
    e, c = tepi(F); N = len(V); b = np.zeros(N, bool); be = e[c == 1]; b[be.ravel()] = True
    i = np.r_[e[:, 0], e[:, 1]]; j = np.r_[e[:, 1], e[:, 0]]; ok = ~b[i]
    bi = np.r_[be[:, 0], be[:, 1]]; bj = np.r_[be[:, 1], be[:, 0]]
    A = sp.coo_matrix((np.ones(ok.sum() + len(bi)), (np.r_[i[ok], bi], np.r_[j[ok], bj])), shape=(N, N)).tocsr(); d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1; A = sp.diags(1 / d) @ A
    V = V.copy()
    for _ in range(n):
        L = A @ V - V; s = lam * np.where(b, 0.6, 1.0)[:, None]
        if jaga is not None: s = s * jaga[:, None]
        V = V + L * s
    return V


def dorong(V, F, dasarV, dasarN, dmin, putar=3, halus=2):
    """jaga jarak minimal dari permukaan di bawahnya"""
    t = cKDTree(dasarV); dmin = np.broadcast_to(dmin, len(V))
    for _ in range(putar):
        _, q = t.query(V, k=4); d = ((V[:, None] - dasarV[q]) * dasarN[q]).sum(2).min(1); g = np.maximum(dmin - d, 0); n = dasarN[q[:, 0]]
        V = V + n * g[:, None]; V = haluskan(V, F, halus, 0.4)
    return V


def lingkar(F):
    """rangkai tepi terbuka jadi loop berurutan"""
    e, c = tepi(F); be = e[c == 1]; nb = {}
    for a, b in be: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    loops, pakai = [], set()
    for s in list(nb):
        if s in pakai: continue
        L = [s]; pakai.add(s); cur = s
        while True:
            nx = [x for x in nb[cur] if x not in pakai]
            if not nx: break
            cur = nx[0]; pakai.add(cur); L.append(cur)
        if len(L) > 5: loops.append(L)
    return loops


def pita(P, W, r1=0.0035, r2=0.0018, seg=8, tutup=True, up=None):
    """sapukan penampang lonjong sepanjang jalur P (bis kain, tali, kawat)"""
    P = np.asarray(P, float); n = len(P); T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    if not tutup: T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    U = np.tile([0, 0, 1.0], (n, 1)) if up is None else np.asarray(up, float); B = np.cross(T, U); B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-9; U = np.cross(B, T)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); V = (P[:, None] + B[:, None] * (np.cos(a) * r1)[None, :, None] + U[:, None] * (np.sin(a) * r2)[None, :, None]).reshape(-1, 3)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; UV = np.stack([np.tile(a / (2 * np.pi), n), np.repeat(s, seg)], 1)
    F = []; m = n if tutup else n - 1
    for i in range(m):
        for k in range(seg):
            p, q = i * seg + k, i * seg + (k + 1) % seg; r, t = ((i + 1) % n) * seg + k, ((i + 1) % n) * seg + (k + 1) % seg; F += [(p, r, q), (q, r, t)]
    return M(V, F, UV, None if W is None else np.repeat(W, seg, 0))


def seragam(P, W, N, jarak=0.005, halus=8):
    """loop tepi hasil potongan disampel ulang rata & dihaluskan supaya bis tidak bergerigi"""
    Q = np.vstack([P, P[:1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n = max(12, int(s[-1] / jarak)); t = np.linspace(0, s[-1], n, endpoint=False)
    f = lambda A: np.stack([np.interp(t, s, np.r_[A[:, k], A[0, k]]) for k in range(A.shape[1])], 1); h = lambda X: 0.5 * X + 0.25 * (np.roll(X, 1, 0) + np.roll(X, -1, 0)); P2, W2, N2 = f(P), f(W), f(N)
    for _ in range(halus): P2, N2 = h(P2), h(h(N2))
    return P2, W2 / W2.sum(1, keepdims=True), N2 / (np.linalg.norm(N2, axis=1, keepdims=True) + 1e-9)


def buang_serpihan(m, luas_min=0.0006):
    """hapus potongan lepas yang kecil (sisa irisan di tepi kerah)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, inv = np.unique(np.round(m.V, 5), axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max() + 1; F = np.asarray(m.F); a = inv[F]; e = np.vstack([a[:, [0, 1]], a[:, [1, 2]]]); _, c = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    k = c[a[:, 0]]; P = m.V[F]; L = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); A = np.bincount(k, L); m.F = F[A[k] >= luas_min]; return m


def gabung(L):
    L = [x for x in L if len(x.F)]; o = 0; F = []
    for x in L: F.append(x.F + o); o += len(x.V)
    return M(np.vstack([x.V for x in L]), np.vstack(F), np.vstack([x.UV for x in L]), np.vstack([x.W for x in L]), None if any(x.N is None for x in L) else np.vstack([x.N for x in L]))


def kotak(c, s, W, R=None):
    c = np.asarray(c, float); s = np.asarray(s, float) / 2; q = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * s
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; V, F, UV = [], [], []
    for a in f:
        o = len(V); V += [q[i] for i in a]; F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]; UV += [(0, 0), (1, 0), (1, 1), (0, 1)]
    V = np.array(V); V = V if R is None else V @ np.asarray(R).T
    m = M(V + c, F, UV, np.tile(W, (len(V), 1))); m.N = normal(m.V, m.F, False); return m


# ---------- dari Blender ----------
def ambil(o, tulang, sub=1):
    """ambil mesh jadi: topologi asli (las) dan versi pecah UV"""
    for md in o.modifiers:
        if md.type == 'ARMATURE': md.show_viewport = False
        if md.type == 'SUBSURF': o.modifiers.remove(md)
    if sub: md = o.modifiers.new('halus', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
    n = len(me.vertices); V = np.zeros(n * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); mw = np.array(o.matrix_world); V = V @ mw[:3, :3].T + mw[:3, 3]
    nt = len(me.loop_triangles); T = np.zeros(nt * 3, int); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3); TL = np.zeros(nt * 3, int); me.loop_triangles.foreach_get('loops', TL); TL = TL.reshape(-1, 3)
    uv = np.zeros(len(me.loops) * 2)
    if me.uv_layers: me.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2); peta = {g.index: tulang[g.name] for g in o.vertex_groups if g.name in tulang}; W = np.zeros((n, len(tulang)))
    for v in me.vertices:
        for g in v.groups:
            if g.group in peta: W[v.index, peta[g.group]] += g.weight
    s = W.sum(1, keepdims=True); W = np.divide(W, s, out=np.zeros_like(W), where=s > 1e-6)
    las = M(V, T, None, W)
    lv = T.reshape(-1); lu = np.round(uv[TL.reshape(-1)], 6); key = np.c_[lv, lu]; u, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    pecah = M(V[lv[idx]], inv.reshape(-1, 3), lu[idx], W[lv[idx]]); pecah.asal = lv[idx]
    e.to_mesh_clear(); return las, pecah


def bersihkan_bobot(m, J, izin=None):
    """buang bobot yang nyasar ke sendi jauh; titik tanpa bobot ikut tetangga terdekat"""
    W = m.W.copy()
    if izin is not None:
        for sisi, tanda in (('Left', 1), ('Right', -1)):
            boleh = np.array([izin(n.replace('mixamorig:', ''), sisi) for n in J]); b = np.sign(m.V[:, 0]) == tanda; W[np.ix_(b, ~boleh)] = 0
    s = W.sum(1); rusak = s < 0.35
    if rusak.any(): W[rusak] = W[~rusak][cKDTree(m.V[~rusak]).query(m.V[rusak])[1]]
    m.W = W / W.sum(1, keepdims=True); return m


# ---------- bagian APD ----------
def rompi(las, J, B):
    """rompi keselamatan: turunan torso baju, dipotong pola, dihaluskan, diberi tebal"""
    V = las.V; lengan = las.W[:, [J[f'mixamorig:{s}{n}'] for s in ('Left', 'Right') for n in ('Arm', 'ForeArm', 'Hand')]].sum(1)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]; ax = np.abs(x); S = B['bahu']; yc = B['yc']
    f_hem = z - B['hem']; f_lg = np.minimum(np.hypot(ax - (S[0] + 0.030), z - (S[2] - 0.012)) - 0.108, (0.42 - lengan) * 0.2)
    depan = y < yc
    f_leher = np.where(depan, ax - 0.33 * (z - B['v']) - 0.004, np.maximum(ax - 0.080, B['leher_blk'] - z)); f_leher = np.where(z < B['v'] - 0.05, 1, f_leher)
    f = np.minimum(np.minimum(f_hem, f_lg), f_leher); r = klip(las, f)
    # buang serpihan kecil
    e, _ = tepi(r.F); g = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(r.V),) * 2), directed=False)[1]; besar = np.bincount(g).argmax(); r = rapikan(M(r.V, r.F[g[r.F[:, 0]] == besar], r.UV, r.W))
    nb = normal(las.V, las.F); V0 = r.V.copy(); V1 = haluskan(V0, r.F, 45, 0.55); n = normal(V1, r.F); jauh = 0.011 + 0.010 * np.clip((1.16 - V1[:, 2]) / 0.26, 0, 1)
    V1 = V1 + n * jauh[:, None]; V1 = dorong(V1, r.F, las.V, nb, jauh * 0.8, 5, 3)
    # lipatan halus kain: gelombang memanjang yang makin besar ke bawah
    th = np.arctan2(V1[:, 0], -(V1[:, 1] - yc)); n = normal(V1, r.F); g = np.clip((1.18 - V1[:, 2]) / 0.28, 0, 1)
    gel = 0.0030 * np.sin(th * 9 + 1.3 + V1[:, 2] * 6) + 0.0020 * np.sin(th * 17 + V1[:, 2] * 14) + 0.0014 * np.sin(V1[:, 2] * 60 + th * 5); V1 = V1 + n * (gel * (0.25 + 0.75 * g))[:, None]
    r.V = V1; th = np.arctan2(V1[:, 0], -(V1[:, 1] - yc)); R = 0.155; r.UV = np.stack([np.where(np.abs(th) < np.pi / 2, th, np.sign(th) * (np.pi - np.abs(th))) * R, V1[:, 2]], 1)
    return r


def lapis(r, f, geser):
    """ambil sebagian permukaan r sebagai lapisan tipis di atasnya"""
    n = normal(r.V, r.F); m = M(r.V + n * geser, r.F, r.UV, r.W); return klip(m, f)


def tebal(r, t):
    n = normal(r.V, r.F); dalam = M(r.V - n * t, r.F[:, ::-1], r.UV, r.W); luar = r.salin(); luar.N = n; dalam.N = -n; return gabung([luar, dalam])


def helm(B, W, warna_logo=True):
    """cangkang helm: superelips + tiga rusuk + lidah depan, dua lapis"""
    a, b, c = B['h_a'], B['h_b'], B['h_c']; O = np.array(B['h_o']); nt, nf = 128, 40; p = 2.35
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False)  # 0 = depan (-y)
    def titik(ph, t, luar=0.0):
        s, k = np.sin(ph) ** (2 / p), np.cos(ph) ** (2 / p); x = a * s * np.sin(t); y = -b * s * np.cos(t); z = c * k
        rusuk = 0.0065 * np.exp(-(x / 0.013) ** 4) + 0.0035 * (np.exp(-((np.abs(x) - 0.040) / 0.009) ** 4)); rusuk = rusuk * np.clip((np.pi / 2 - ph) / 0.35, 0, 1) ** 0.8
        q = np.stack([x, y, z], -1); n = np.stack([x / a ** 2, y / b ** 2, z / c ** 2 + 1e-6], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return q + n * (rusuk + luar)[..., None], n
    cincin = [titik(np.full(nt, ph), th)[0] for ph in np.linspace(0.02, np.pi / 2, nf)]
    rim = cincin[-1]; arah = np.stack([np.sin(th), -np.cos(th), np.zeros(nt)], 1); lebar = 0.011 + 0.036 * np.clip(np.cos(th), 0, 1) ** 1.6
    for s in np.linspace(0, 1, 8)[1:]: q = rim + arah * (lebar * s)[:, None]; q[:, 2] += -0.32 * lebar * s - 0.0015 * np.sin(s * np.pi) + (0.0022 if s > 0.95 else 0); cincin.append(q)
    P = np.array(cincin); nr = len(P); V = P.reshape(-1, 3); idx = np.arange(nr * nt).reshape(nr, nt); A, Bq, C, D = idx[:-1], np.roll(idx[:-1], -1, 1), idx[1:], np.roll(idx[1:], -1, 1)
    F = np.vstack([np.stack([A, C, Bq], -1).reshape(-1, 3), np.stack([Bq, C, D], -1).reshape(-1, 3)])
    V = np.vstack([V, [[0, 0, c + 0.0065]]]); F = np.vstack([F, np.stack([np.full(nt, len(V) - 1), idx[0], np.roll(idx[0], -1)], 1)])
    UV = np.stack([np.arctan2(V[:, 0], -V[:, 1]) * 0.11, np.linalg.norm(V, axis=1) * 1.2 + V[:, 2]], 1)
    n = normal(V, F, False)
    if (n * V).sum(1).mean() < 0: F = F[:, ::-1]; n = -n
    miring = math.radians(B['h_tilt']); Rm = np.array([[1, 0, 0], [0, math.cos(miring), -math.sin(miring)], [0, math.sin(miring), math.cos(miring)]])
    luar = M(V, F, UV); luar.N = n; dalam = M(V - n * 0.0026, F[:, ::-1], UV); dalam.N = -n
    e, k = tepi(F); L = lingkar(F)[0]; L2 = np.array(L); bib = []
    for i in range(len(L2)): q, r_ = L2[i], L2[(i + 1) % len(L2)]; bib += [(q, r_, q + len(V)), (r_, r_ + len(V), q + len(V))]
    ring = M(np.vstack([V, V - n * 0.0026]), bib, np.vstack([UV, UV])); ring = rapikan(ring); ring.N = normal(ring.V, ring.F, False)
    if (ring.N * ring.V).sum(1).mean() < 0: ring.F = ring.F[:, ::-1]; ring.N = -ring.N
    # tempelan logo di dahi
    ph, tt = np.meshgrid(np.linspace(0.93, 1.33, 14), np.linspace(-0.23, 0.23, 14), indexing='ij'); q, nn = titik(ph.ravel(), tt.ravel(), 0.0006); i = np.arange(196).reshape(14, 14); a_, b_, c_, d_ = i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]
    dF = np.vstack([np.stack([a_, c_, b_], -1).reshape(-1, 3), np.stack([b_, c_, d_], -1).reshape(-1, 3)]); dUV = np.stack([(tt.ravel() + 0.23) / 0.46, 1 - (ph.ravel() - 0.93) / 0.40], 1); dn = normal(q, dF, False)
    if (dn * q).sum(1).mean() < 0: dF = dF[:, ::-1]; dn = -dn
    decal = M(q, dF, dUV); decal.N = dn
    # ikat kepala di dalam + putaran belakang
    t = np.linspace(0, 2 * np.pi, 72, endpoint=False); jl = np.stack([(a - 0.013) * np.sin(t), -(b - 0.014) * np.cos(t), np.full(72, 0.010)], 1); ikat = pita(jl, None, 0.0022, 0.016, 8, True); kn = pita(np.array([[0, b - 0.014 + y, 0.006] for y in (0, 0.006, 0.012, 0.0125)]), None, 0.016, 0.016, 20, False, up=np.tile([0, 0, 1.0], (4, 1)))
    dal = M(np.vstack([ikat.V, kn.V]), np.vstack([ikat.F, kn.F + len(ikat.V)]), np.vstack([ikat.UV, kn.UV])); dal.N = normal(dal.V, dal.F)
    for m in (luar, dalam, ring, decal, dal): m.V = m.V @ Rm.T + O; m.N = m.N @ Rm.T; m.W = np.tile(W, (len(m.V), 1))
    return gabung([luar, dalam, ring]), dal, decal, Rm


def boots(sisi, J, B, Wn):
    import trimesh
    s = trimesh.load(os.path.join(os.environ.get('SVS_KERJA', os.path.expanduser('~/svs-kerja')), 'aset/ph/model/rubber_boots/rubber_boots.gltf'), process=False); g = s.geometry['rubber_boots_LOD0.' + ('L_1' if sisi == 'Left' else 'R_1')]
    P = np.asarray(g.vertices); uv = np.asarray(g.visual.uv); N = np.asarray(g.vertex_normals); V = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); N = np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1); F = np.asarray(g.faces)
    a, l = B['kaki'][sisi], B['lutut'][sisi]; t = np.clip((V[:, 2] - 0.05) / 0.25, 0, 1); t = t * t * (3 - 2 * t); lebar = 1.06 + 0.30 * t; V[:, 0] *= lebar; V[:, 1] = (V[:, 1] - 0.067) * (1.02 + 0.10 * t)
    sb = np.clip((V[:, 2] - 0.09) / (l[2] - 0.09), 0, 1); V[:, 0] += a[0] + (l[0] - a[0]) * sb; V[:, 1] += a[1] + (l[1] - a[1]) * sb
    W = np.zeros((len(V), Wn)); hl = np.clip((V[:, 2] - 0.075) / 0.085, 0, 1); hl = hl * hl * (3 - 2 * hl); jari = np.clip((B['jari'][sisi][1] + 0.012 - V[:, 1]) / 0.035, 0, 1) * (1 - hl)
    W[:, J[f'mixamorig:{sisi}Leg']] = hl; W[:, J[f'mixamorig:{sisi}ToeBase']] = jari; W[:, J[f'mixamorig:{sisi}Foot']] = 1 - hl - jari
    m = M(V, F, uv, W); m.N = normal(V, F); return m


def tali_dagu(kep, J, B, Rm, W):
    """pita dagu yang menempel di wajah"""
    t = cKDTree(kep.V); n = normal(kep.V, kep.F); O = np.array(B['h_o']); kunci = np.array([[0.097, -0.052, 0.004], [0.090, -0.058, -0.040], [0.076, -0.068, -0.085], [0.052, -0.088, -0.122], [0.022, -0.104, -0.137], [0, -0.107, -0.139]]); kunci[:, 1] += 0.050
    kunci = np.vstack([kunci, kunci[-2::-1] * [-1, 1, 1]]); from_ = np.linspace(0, 1, len(kunci)); tt = np.linspace(0, 1, 90)
    from scipy.interpolate import CubicSpline
    P = CubicSpline(from_, kunci)(tt) + O; q = t.query(P)[1]; d = ((P - kep.V[q]) * n[q]).sum(1); P = P + n[q] * (0.0030 - d)[:, None]
    for _ in range(12): P[1:-1] = P[1:-1] * 0.5 + (P[:-2] + P[2:]) * 0.25
    q = t.query(P)[1]; up = n[q]; tal = pita(P, np.tile(W, (len(P), 1)), 0.0075, 0.0009, 8, False, up=up); tal.N = normal(tal.V, tal.F)
    i = 24; T = P[i + 1] - P[i - 1]; T /= np.linalg.norm(T); Bv = np.cross(T, up[i]); Bv /= np.linalg.norm(Bv); R = np.stack([T, Bv, np.cross(T, Bv)], 1)
    return gabung([tal, kotak(P[i] + up[i] * 0.002, (0.020, 0.021, 0.006), W, R)])


def ritsleting(r, B, J):
    """gigi ritsleting beneran sepanjang bukaan depan"""
    n = normal(r.V, r.F); dep = (np.abs(r.V[:, 0]) < 0.02) & (r.V[:, 1] < B['yc']); t = cKDTree(r.V[dep][:, [2]]); idx = np.where(dep)[0]; z = np.arange(B['hem'] + 0.006, B['v'] - 0.004, 0.0032); q = idx[t.query(z[:, None])[1]]
    y = np.array([r.V[dep][np.argsort((r.V[dep][:, 2] - zz) ** 2 + r.V[dep][:, 0] ** 2)[:3], 1].mean() for zz in z]); y = np.convolve(np.pad(y, 6, mode='edge'), np.ones(13) / 13, 'valid'); L = []
    pit = pita(np.stack([np.zeros_like(z), y - 0.0008, z], 1), r.W[q], 0.0095, 0.0009, 6, False, up=np.tile([0, -1.0, 0], (len(z), 1))); pit.N = normal(pit.V, pit.F)
    for i, zz in enumerate(z): L.append(kotak([(0.0013 if i % 2 else -0.0013), y[i] - 0.0024, zz], (0.0042, 0.0022, 0.0019), r.W[q[i]]))
    L += [kotak([0, y[-1] - 0.0045, z[-1] - 0.006], (0.0085, 0.006, 0.012), r.W[q[-1]]), kotak([0, y[-1] - 0.0075, z[-1] - 0.026], (0.0062, 0.0016, 0.030), r.W[q[-1]])]
    return pit, gabung(L)


# ---------- GLB ----------
def tulis_glb(path, bagian, nama, induk, kepala):
    G = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1); buf = bytearray(); views, acc = [], []
    def tambah(arr, ct, tp, tgt=None, norm=False, mm=False):
        while len(buf) % 4: buf.append(0)
        o = len(buf); b = arr.tobytes(); buf.extend(b); v = dict(buffer=0, byteOffset=o, byteLength=len(b))
        if tgt: v['target'] = tgt
        views.append(v); a = dict(bufferView=len(views) - 1, componentType=ct, count=len(arr), type=tp)
        if norm: a['normalized'] = True
        if mm: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        acc.append(a); return len(acc) - 1
    H = G(np.asarray(kepala)); nodes = [dict(name=n.replace('mixamorig:', ''), translation=(H[i] - (H[induk[i]] if induk[i] >= 0 else 0)).tolist()) for i, n in enumerate(nama)]
    for i, p in enumerate(induk):
        if p >= 0: nodes[p].setdefault('children', []).append(i)
    ibm = np.tile(np.eye(4, dtype=np.float32), (len(nama), 1, 1)); ibm[:, 3, :3] = -H; ai = tambah(ibm.reshape(len(nama), 16).astype('<f4'), 5126, 'MAT4'); meshes, mats, tot = [], [], 0; akar = [i for i, p in enumerate(induk) if p < 0]
    for k, m in bagian.items():
        N = m.N if m.N is not None else normal(m.V, m.F); N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12); W = m.W; j = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, j, 1); w = w / (w.sum(1, keepdims=True) + 1e-12); wi = np.round(w * 255).astype(int); wi[:, 0] += 255 - wi.sum(1)
        n8 = np.zeros((len(N), 4), np.int8); n8[:, :3] = np.round(G(N) * 127)
        at = dict(POSITION=tambah(G(m.V).astype('<f4'), 5126, 'VEC3', 34962, mm=True), NORMAL=None, TEXCOORD_0=tambah(np.stack([m.UV[:, 0], 1 - m.UV[:, 1]], 1).astype('<f4'), 5126, 'VEC2', 34962), JOINTS_0=tambah(j.astype(np.uint8), 5121, 'VEC4', 34962), WEIGHTS_0=tambah(wi.astype(np.uint8), 5121, 'VEC4', 34962, True))
        while len(buf) % 4: buf.append(0)
        o = len(buf); buf.extend(n8.tobytes()); views.append(dict(buffer=0, byteOffset=o, byteLength=len(n8) * 4, byteStride=4, target=34962)); acc.append(dict(bufferView=len(views) - 1, componentType=5120, count=len(n8), type='VEC3', normalized=True)); at['NORMAL'] = len(acc) - 1
        ii = m.F.reshape(-1); ind = tambah(ii.astype('<u4' if len(m.V) > 65535 else '<u2'), 5125 if len(m.V) > 65535 else 5123, 'SCALAR', 34963); mats.append(dict(name=k, pbrMetallicRoughness=dict(baseColorFactor=[0.8, 0.8, 0.8, 1], roughnessFactor=0.8, metallicFactor=0)))
        meshes.append(dict(name=k, primitives=[dict(attributes=at, indices=ind, material=len(mats) - 1)])); nodes.append(dict(name=k, mesh=len(meshes) - 1, skin=0)); tot += len(m.F)
        print(f'   {k:12s} titik {len(m.V):6d} segitiga {len(m.F):6d}')
    while len(buf) % 4: buf.append(0)
    g = dict(asset=dict(version='2.0', generator='serasa-video-sop'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=akar + list(range(len(nama), len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, skins=[dict(joints=list(range(len(nama))), inverseBindMatrices=ai)], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))])
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf))
    print('  ', os.path.basename(path), round(os.path.getsize(path) / 1e6, 2), 'MB, segitiga', tot)


def buat(id, **kw):
    print('==', id); o = dasar.orang(id, **kw); rig = o['rig']; bones = list(rig.data.bones); nama = [b.name for b in bones]; J = {n: i for i, n in enumerate(nama)}; mw = np.array(rig.matrix_world); H = np.array([mw[:3, :3] @ np.array(b.head_local) + mw[:3, 3] for b in bones]); induk = [J[b.parent.name] if b.parent else -1 for b in bones]; nW = len(nama)
    K = lambda n: H[J['mixamorig:' + n]]; satu = lambda n: np.eye(nW)[J['mixamorig:' + n]]
    blas, bpec = ambil(o['badan'], J, 1); clas, cpec = ambil(o['baju'], J, 1); [bersihkan_bobot(x, J) for x in (blas, bpec, clas, cpec)]
    kepV = blas.V[(blas.W[:, J['mixamorig:Head']] > 0.6)]; dahi = kepV[kepV[:, 2] > kepV[:, 2].max() - 0.12]; top = kepV[:, 2].max(); hx = np.abs(dahi[:, 0]).max(); ymin, ymax = dahi[:, 1].min(), dahi[:, 1].max(); print('   kepala: puncak', round(top, 3), 'lebar', round(hx * 2, 3), 'y', round(ymin, 3), round(ymax, 3))
    skala = top / 1.668; bahu = K('LeftArm')
    B = dict(bahu=bahu, yc=float(bahu[1]) + 0.005, hem=K('Hips')[2] + 0.012, v=bahu[2] - 0.150, leher_blk=K('Neck')[2] - 0.022, kaki={s: K(s + 'Foot') for s in ('Left', 'Right')}, lutut={s: K(s + 'Leg') for s in ('Left', 'Right')}, jari={s: K(s + 'ToeBase') for s in ('Left', 'Right')},
             h_a=hx + 0.0155, h_b=(ymax - ymin) / 2 + 0.0165, h_c=0.121, h_o=[0, (ymin + ymax) / 2 + 0.001, top - 0.092], h_tilt=-6.0)
    bag = {}
    # kulit: kepala + leher + sedikit dada saja
    kepala = klip(bpec, bpec.V[:, 2] - (K('Neck')[2] - 0.17)); w_l = kepala.W[:, [J[f'mixamorig:{s}{n}'] for s in ('Left', 'Right') for n in ('Arm', 'ForeArm', 'Hand')]].sum(1); kepala = klip(kepala, 0.3 - w_l); kepala.N = normal(kepala.V, kepala.F); bag['kulit'] = kepala
    # baju: celana dipotong di mulut boots dan dirampingkan biar masuk
    z = cpec.V[:, 2]; V = cpec.V.copy()
    for s in ('Left', 'Right'):
        a, l = B['kaki'][s], B['lutut'][s]; sis = np.sign(a[0]) == np.sign(V[:, 0]); t = np.clip((0.470 - z) / 0.115, 0, 1); t = t * t * (3 - 2 * t); u = np.clip((z - a[2]) / (l[2] - a[2]), 0, 1.2); pus = a[None, :2] * (1 - u[:, None]) + l[None, :2] * u[:, None]; d = V[:, :2] - pus; r = np.linalg.norm(d, axis=1) + 1e-9; rb = np.minimum(r, 0.052 + 0.002 * np.sin(np.arctan2(d[:, 1], d[:, 0]) * 7)); rr = r * (1 - t) + rb * t; m_ = sis & (z < 0.55); V[m_, :2] = (pus + d * (rr / r)[:, None])[m_]
    cp = M(V, cpec.F, cpec.UV, cpec.W); cp = klip(cp, cp.V[:, 2] - 0.318); cp.N = normal(cp.V, cp.F); bag['baju'] = cp
    # rompi
    r = rompi(clas, J, B); xr, yr, zr = r.V.T; ax = np.abs(xr); bag['rompi'] = tebal(r, 0.0022)
    b1, b2 = B['hem'] + 0.075, B['hem'] + 0.185; tegak = lambda w: np.minimum(w - np.abs(ax - 0.112), zr - b2)
    bag['lis'] = gabung([x for x in (lapis(r, np.maximum.reduce([0.036 - np.abs(zr - b1), 0.036 - np.abs(zr - b2), tegak(0.034)]), 0.0007),)]); bag['strip'] = gabung([lapis(r, np.maximum.reduce([0.0245 - np.abs(zr - b1), 0.0245 - np.abs(zr - b2), tegak(0.0225)]), 0.0016)])
    for k in ('lis', 'strip'): bag[k] = buang_serpihan(bag[k]); bag[k].N = normal(bag[k].V, bag[k].F)
    nr = normal(r.V, r.F); bis = []
    for L in lingkar(r.F):
        Q, Wq, Nq = seragam(r.V[L], r.W[L], nr[L]); bis.append(pita(Q, Wq, 0.0052, 0.0026, 10, True, up=Nq))
    bis = gabung(bis); bis.N = normal(bis.V, bis.F); pit, gigi = ritsleting(r, B, J); bag['bis'] = gabung([bis, pit]); bag['logam'] = gigi
    blk = lapis(r, np.minimum(np.minimum(0.074 - ax, 0.047 - np.abs(zr - (b2 + 0.090))), (yr - B['yc']) * 5), 0.0012); blk.UV = np.stack([0.5 - blk.V[:, 0] / 0.148, (blk.V[:, 2] - (b2 + 0.090) + 0.047) / 0.094], 1); blk.N = normal(blk.V, blk.F); bag['cetak'] = blk
    # helm, tali, rambut di bawah helm
    hl, dal, dec, Rm = helm(B, satu('Head')); bag['helm'] = hl; bag['helm_dalam'] = dal; bag['logo_helm'] = dec; bag['tali'] = tali_dagu(kepala, J, B, Rm, satu('Head'))
    if 'rambut' in o:
        _, rb = ambil(o['rambut'], J, 0); q = (rb.V - np.array(B['h_o'])) @ Rm; e = np.sqrt((q[:, 0] / (B['h_a'] - 0.008)) ** 2 + (q[:, 1] / (B['h_b'] - 0.009)) ** 2); q2 = q.copy(); m_ = q[:, 2] > -0.03; skl = np.where(e > 1, 1 / e, 1); q2[m_, 0] *= skl[m_]; q2[m_, 1] *= skl[m_]; rb.V = q2 @ Rm.T + np.array(B['h_o']); rb = klip(rb, 0.020 - q[:, 2]); rb.N = normal(rb.V, rb.F); bag['rambut'] = rb
    for k, n in (('mata', 'mata'), ('alis', 'alis'), ('bulu', 'bulu')): _, x = ambil(o[n], J, 1 if k == 'mata' else 0); x.N = normal(x.V, x.F); bag[k] = x
    _, sr = ambil(o['sarung'], J, 1); sr = bersihkan_bobot(sr, J, lambda n, s: n in (s + 'ForeArm', s + 'Hand') or n.startswith(s + 'Hand')); n = normal(sr.V, sr.F); sr.V = sr.V + n * 0.0012; sr.N = n; bag['sarung'] = sr
    bt = gabung([boots(s, J, B, nW) for s in ('Left', 'Right')]); bag['boots'] = bt
    tulis_glb(f'{OUT}/{id}.glb', bag, nama, induk, H); json.dump({k: (v.tolist() if hasattr(v, 'tolist') else v) for k, v in B.items() if not isinstance(v, dict)}, open(f'{OUT}/{id}.json', 'w'))
    return bag


TUKANG = dict(
    asep=dict(nama='asep', usia=0.60, otot=0.62, berat=0.50, tinggi=0.42, proporsi=0.55, ras=(0.78, 0.10, 0.12), kulit='middleage_asian_male', baju='male_casualsuit01', rambut='short04', alis='eyebrow006'),
    dadang=dict(nama='dadang', usia=0.72, otot=0.52, berat=0.60, tinggi=0.36, proporsi=0.42, ras=(0.70, 0.05, 0.25), kulit='old_asian_male', baju='male_casualsuit03', rambut='short04', alis='eyebrow002'),
    ujang=dict(nama='ujang', usia=0.50, otot=0.66, berat=0.44, tinggi=0.50, proporsi=0.62, ras=(0.72, 0.18, 0.10), kulit='young_asian_male', baju='male_casualsuit01', rambut='short04', alis='eyebrow008'),
)
if __name__ == '__main__':
    pilih = sys.argv[1:] or list(TUKANG)
    for i in pilih:
        k = dict(TUKANG[i]); k.pop('nama'); buat(i, **k)
