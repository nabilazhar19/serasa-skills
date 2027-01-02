#!/usr/bin/env python3
"""rangka_beton.py: susun model rangka beton bertulang dari elemen struktur model (viewport/elemen.json + model.json)
dan tabel tipe DED (_serasa/struktur_ded.json), atau _serasa/struktur_desain.json kalau DED belum ada, lalu tulis _serasa/struktur.json untuk tab Struktur (rangka.js).

Isi struktur.json (satuan cm untuk koordinat, sama dengan format rangka lama):
  jenis 'beton', L0, simpul [[x,y,z]], batang [{a,b,s,g,e}], tumpuan [[i,'jepit'|'sendi',x,y,pc]],
  penampang {kunci: {b,h,tipe,g,n}}, tipe (tulangan DED), bahan, pelat [{n,kat,t,lv,z,luas,bagi:[[batang,m2]]}],
  tiap pelat lantai juga punya petak [[y,x0,x1]] (bentuk aslinya, untuk diafragma gempa), panel [{n,lv,lx,ly}], dinding [[batang, tinggi_m, panjang_tertutup_m]], pondasi {kode:{tiang,ukuran,simpul}},
  lantai [[kode,z]], catatan [...]
Pemakaian: python3 rangka_beton.py <folder _serasa>
"""
import base64, json, math, os, re, sys
from collections import defaultdict
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tahapan import sidik_struktur

# kode tipe -> peran. Pola DED mengikuti penamaan DED Andara; pola desain mengikuti kode standar Serasa (K-1515, B-2040, SL-1520, RB-1515).
# Proyek dengan penamaan lain mengisi "pola" di struktur_ded.json atau struktur_desain.json.
POLA_DED = dict(kolom=r"^(K\d|K-KP)$", balok=r"^(B\d|SL-)", pelat=r"^PL-S1$", kanopi=r"^PL-08$", tangga=r"^TG-1$")
POLA_DESAIN = dict(kolom=r"^K-?\d|^K-KP$", balok=r"^(B|BL|RB)-?\d|^SL-", pelat=r"^PL-(?!08$)", kanopi=r"^PL-08$", tangga=r"^TG-")

TOL_Z = 15.0      # cm, beda tinggi yang masih dianggap satu titik temu
TOL_UJUNG = 25.0  # cm, ujung balok boleh diperpanjang sampai as kolom/balok lain sejauh ini
SEL = 10.0        # cm, ukuran sel raster pelat dan dinding


def muat(d):
    rd = lambda n: json.load(open(os.path.join(d, n), encoding="utf-8"))
    ada = os.path.exists(os.path.join(d, "struktur_ded.json"))
    ded = rd("struktur_ded.json" if ada else "struktur_desain.json")
    if not ada:   # belum ada DED: ukuran dari model, tulangan ditentukan tulangan.cjs
        kurang = [k for k in ("bahan", "lokasi") if k not in ded]
        if kurang: sys.exit("struktur_desain.json belum lengkap, tanyakan ke PA: " + ", ".join(kurang))
        ded["pola"] = {**POLA_DESAIN, **ded.get("pola", {})}
        for k, v in dict(tipe={}, model={}, pelat={}, pondasi={}, sumber="Belum ada DED, tulangan dihitung dari model").items(): ded.setdefault(k, v)
    return rd("viewport/elemen.json"), rd("viewport/model.json"), ded


def mesh_per_elemen(M):
    raw = base64.b64decode(M["b"]); P = np.frombuffer(raw[:M["np"]], "<i2").reshape(-1, 3).astype(float) * M["u"] + np.array(M["o"])
    I = np.frombuffer(raw[M["np"]:], "<u2"); out = defaultdict(list); pv = ii = 0
    for e, m, nv, ni in M["ch"]:
        v = P[pv:pv + nv]; f = I[ii:ii + ni].reshape(-1, 3); out[e].append(v[f]); pv += nv; ii += ni
    return {k: np.concatenate(a) for k, a in out.items()}   # e -> (n,3,3) segitiga


def tipe_dari(t, ded):
    if not t: return None
    t2 = ded.get("model", {}).get(t, t)
    return t2 if t2 in ded["tipe"] else None


def sisi_panel(reg):
    """Dua sisi panel (m, as ke as balok) dari sel-selnya: kotak luarnya. Jalur tipis di tepi balok kotak luarnya besar tapi isinya hampir kosong (di bawah 30 persen), jadi dipakai persegi terbesar yang muat di dalamnya."""
    ra = np.array(reg); w, h = (ra.max(0) - ra.min(0) + 1).tolist()
    if len(reg) < .3 * w * h:
        A = np.zeros((h, w), int); A[ra[:, 1] - ra[:, 1].min(), ra[:, 0] - ra[:, 0].min()] = 1; T = np.zeros(w, int); best = (0, 1, 1)
        for r in A:
            T = (T + 1) * r
            for i in range(w):
                t = int(T[i])
                for j in range(i, w):
                    t = min(t, int(T[j]))
                    if not t: break
                    best = max(best, (t * (j - i + 1), j - i + 1, t))
        w, h = best[1:]
    return w * SEL / 100 + .15, h * SEL / 100 + .15


def panel_pelat(P, balok, lv, z, mulai=0):
    """Panel pelat: daerah sel yang dibatasi balok. P: pusat sel (cm), balok: [(ujung a, ujung b, lebar cm)] setinggi pelat itu."""
    P = np.asarray(P, float); x0, y0 = P.min(0) - SEL / 2; ix = np.round((P[:, 0] - x0 - SEL / 2) / SEL).astype(int); iy = np.round((P[:, 1] - y0 - SEL / 2) / SEL).astype(int); o = []
    G = {(a, b): 1 for a, b in zip(ix.tolist(), iy.tolist())}
    for (ax, ay, *_), (bx, by, *_), b_ in balok:
        w = max(b_, 15) / 2
        for (a, b) in G:
            px, py = x0 + SEL / 2 + a * SEL, y0 + SEL / 2 + b * SEL
            if min(ax, bx) - w <= px <= max(ax, bx) + w and min(ay, by) - w <= py <= max(ay, by) + w: G[(a, b)] = 0
    sudah = set()
    for c0, v in G.items():
        if not v or c0 in sudah: continue
        q, reg = [c0], []
        while q:
            c = q.pop()
            if c in sudah or not G.get(c): continue
            sudah.add(c); reg.append(c); q += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
        luas = len(reg) * (SEL / 100) ** 2
        if luas < .5: continue
        ra = np.array(reg); lx, ly = sisi_panel(reg)
        o.append(dict(n=f"S-1 {lv} #{mulai + len(o) + 1}", lv=lv, lx=round(min(lx, ly), 2), ly=round(max(lx, ly), 2), luas=round(luas, 2), x=round(x0 + SEL * (ra[:, 0].mean() + .5), 1), y=round(y0 + SEL * (ra[:, 1].mean() + .5), 1), z=z))
    return o


def susun(E, M, ded):
    pola = {**POLA_DED, **ded.get("pola", {})}; cocok = lambda n, t: re.match(pola[n], t or "")
    tpl = next((p["t"] for p in ded["pelat"].values() if p.get("t")), None)   # tebal pelat lantai, mm
    if not tpl:   # belum ditentukan: ikut model, yang paling tipis
        tb = [min(e["d"]) for e in E if cocok("pelat", e.get("t")) and e.get("d")]; tpl = round(min(tb) * 1000) if tb else 120
        ded["pelat"] = {"S-1": dict(t=tpl)}
    tpl /= 1000
    cat = []; TR = mesh_per_elemen(M)
    kol, bal, miring = [], [], []          # anggota garis
    bebas, lepas_k = set(ded.get("lepas") or []), []
    for e in E:
        t, b = e.get("t") or "", e.get("b")
        if not b: continue
        x0, y0, z0, x1, y1, z1 = b; dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        tp = tipe_dari(t, ded)
        if cocok("kolom", t) and e.get("k") in bebas:   # kolom praktis yang dilepas dari balok: cuma pengaku dinding
            lepas_k.append(e); continue
        if cocok("kolom", t):
            kol.append(dict(e=e["i"], t=t, tp=tp, x=(x0 + x1) / 2, y=(y0 + y1) / 2, z0=z0, z1=z1, bx=dx, by=dy))
        elif cocok("balok", t):
            arah = 0 if dx >= dy else 1
            dalam = (e.get("d") or [0, 0])[1] * 100 or dz
            if dz > dalam + 12:                      # balok miring (bordes, tangga, atap): jadi beban titik di kedua ujungnya
                T = TR.get(e["i"]); ax = 0 if arah == 0 else 1; s0, s1 = (x0, x1) if arah == 0 else (y0, y1)
                za = zb = z1
                if T is not None:
                    V = T.reshape(-1, 3); za = V[V[:, ax] < s0 + 20][:, 2].mean(); zb = V[V[:, ax] > s1 - 20][:, 2].mean()
                c = (y0 + y1) / 2 if arah == 0 else (x0 + x1) / 2
                pa = [s0, c, za] if arah == 0 else [c, s0, za]; pb = [s1, c, zb] if arah == 0 else [c, s1, zb]
                miring.append(dict(e=e["i"], k=e.get("k"), a=pa, b=pb, w=24 * (e.get("v") or 0))); continue
            g = "sloof" if t.startswith("SL") else "balok"
            if g == "balok" and z1 < 40: g = "balok"   # balok rendah tetap balok
            bal.append(dict(e=e["i"], t=t, tp=tp, g=g, arah=arah, c=(y0 + y1) / 2 if arah == 0 else (x0 + x1) / 2,
                            s0=x0 if arah == 0 else y0, s1=x1 if arah == 0 else y1, z=z1, lebar=dy if arah == 0 else dx, tinggi=dz))
    pc = [dict(e=e["i"], t=e["t"], b=e["b"]) for e in E if (e.get("t") or "").startswith("PD-")]

    # --- titik stasiun per anggota, lalu disatukan
    st = []          # (anggota, param, x, y, z)
    par = []
    def baru(a, p, x, y, z):
        st.append((a, p, x, y, z)); par.append(len(par)); return len(st) - 1
    def akar(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    def satu(i, j): par[akar(i)] = akar(j)
    A = [("k", k) for k in kol] + [("b", b) for b in bal]
    kid = {id(k): i for i, k in enumerate(kol)}; bid = {id(b): len(kol) + i for i, b in enumerate(bal)}
    ujung = {}
    for i, k in enumerate(kol):
        ujung[(i, "bawah")] = baru(i, k["z0"], k["x"], k["y"], k["z0"]); ujung[(i, "atas")] = baru(i, k["z1"], k["x"], k["y"], k["z1"])
    def tb(b, s):
        return (s, b["c"]) if b["arah"] == 0 else (b["c"], s)
    for j, b in enumerate(bal):
        a = len(kol) + j; x, y = tb(b, b["s0"]); ujung[(a, 0)] = baru(a, b["s0"], x, y, b["z"]); x, y = tb(b, b["s1"]); ujung[(a, 1)] = baru(a, b["s1"], x, y, b["z"])
    # balok - kolom
    for j, b in enumerate(bal):
        a = len(kol) + j
        for i, k in enumerate(kol):
            s, c = (k["x"], k["y"]) if b["arah"] == 0 else (k["y"], k["x"])
            hk = (k["by"] if b["arah"] == 0 else k["bx"]) / 2
            if abs(c - b["c"]) > b["lebar"] / 2 + hk + 5: continue
            if not (b["s0"] - TOL_UJUNG - hk <= s <= b["s1"] + TOL_UJUNG + hk): continue
            if not (k["z0"] - TOL_Z <= b["z"] and b["z"] - b["tinggi"] <= k["z1"] + TOL_Z): continue
            # balok di atas kepala kolom ini, tapi masih di badan kolom yang menumpuk di atasnya: sambungannya di kolom atas saja.
            # Kalau dua-duanya disambung, balok lain di kepala kolom ikut terangkat dan jadi patah.
            if b["z"] > k["z1"] + 12 and any(abs(k["x"] - o["x"]) < 10 and abs(k["y"] - o["y"]) < 10 and o is not k and o["z0"] - 2 <= b["z"] <= o["z1"] and abs(o["z0"] - k["z1"]) <= 25 for o in kol): continue
            p = baru(i, min(b["z"], max(k["z1"], b["z"])) if b["z"] <= k["z1"] else k["z1"], k["x"], k["y"], b["z"]); q = baru(a, s, k["x"], k["y"], b["z"]); satu(q, p); continue
            p = baru(i, b["z"], k["x"], k["y"], b["z"]); q = baru(a, s, k["x"], k["y"], b["z"]); satu(q, p)
    # balok - balok (bersilangan)
    for j, b in enumerate(bal):
        for j2 in range(j + 1, len(bal)):
            b2 = bal[j2]
            if b["arah"] == b2["arah"] or abs(b["z"] - b2["z"]) > TOL_Z: continue
            s1, s2 = b2["c"], b["c"]   # posisi silang pada b dan b2
            if not (b["s0"] - TOL_UJUNG <= s1 <= b["s1"] + TOL_UJUNG and b2["s0"] - TOL_UJUNG <= s2 <= b2["s1"] + TOL_UJUNG): continue
            x, y = tb(b, s1); z = max(b["z"], b2["z"])
            satu(baru(len(kol) + j, s1, x, y, z), baru(len(kol) + j2, s2, x, y, z))
    # balok segaris yang bersambung ujung ke ujung
    for j, b in enumerate(bal):
        for j2, b2 in enumerate(bal):
            if j2 <= j or b["arah"] != b2["arah"] or abs(b["c"] - b2["c"]) > 6 or abs(b["z"] - b2["z"]) > TOL_Z: continue
            for u, s in ((0, b["s0"]), (1, b["s1"])):
                for u2, s2 in ((0, b2["s0"]), (1, b2["s1"])):
                    if abs(s - s2) <= 8: satu(ujung[(len(kol) + j, u)], ujung[(len(kol) + j2, u2)])
    # kolom bertumpuk
    for i, k in enumerate(kol):
        for i2, k2 in enumerate(kol):
            if i2 != i and abs(k["x"] - k2["x"]) < 10 and abs(k["y"] - k2["y"]) < 10 and abs(k["z1"] - k2["z0"]) <= 25:
                satu(ujung[(i2, "bawah")], ujung[(i, "atas")])
    # tumpuan: kolom yang berdiri di pile cap
    tum = {}
    for i, k in enumerate(kol):
        for p in pc:
            x0, y0, z0, x1, y1, z1 = p["b"]
            if x0 - 2 <= k["x"] <= x1 + 2 and y0 - 2 <= k["y"] <= y1 + 2 and abs(z1 - k["z0"]) <= 60:
                tum[ujung[(i, "bawah")]] = p
    # sloof di atas pile cap tanpa kolom: tumpuan sendi di as pile cap
    for p in pc:
        x0, y0, z0, x1, y1, z1 = p["b"]
        if any(x0 - 2 <= k["x"] <= x1 + 2 and y0 - 2 <= k["y"] <= y1 + 2 for k in kol): continue
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for j, b in enumerate(bal):
            if b["g"] != "sloof": continue
            s, c = (cx, cy) if b["arah"] == 0 else (cy, cx)
            if abs(c - b["c"]) <= (y1 - y0 if b["arah"] == 0 else x1 - x0) / 2 and b["s0"] - 5 <= s <= b["s1"] + 5:
                x, y = tb(b, s); q = baru(len(kol) + j, s, x, y, b["z"]); tum[q] = dict(p, sendi=1)

    # stasiun satu anggota yang berdekatan disatukan
    pa = defaultdict(list)
    for i, x in enumerate(st): pa[x[0]].append((x[1], i))
    for L in pa.values():
        L.sort()
        for (p, i), (q, j) in zip(L, L[1:]):
            if q - p <= 6: satu(i, j)
    # --- simpul
    grup = defaultdict(list)
    for i in range(len(st)): grup[akar(i)].append(i)
    simpul, sid, sama = [], {}, {}
    for r, a in grup.items():
        pk = [i for i in a if st[i][0] < len(kol)]
        if pk:
            k = kol[st[pk[0]][0]]; zb = [st[i][4] for i in a if st[i][0] >= len(kol)]
            # balok yang menumpang di atas balok lain (upstand) ikut tinggi kepala kolom, bukan sebaliknya
            kep = max(st[i][1] for i in pk); dekat = [q for q in zb if q <= kep + 12]
            z = max(dekat or zb) if zb else st[pk[0]][4]; p = [k["x"], k["y"], z]
        else:
            p = list(np.mean([st[i][2:5] for i in a], axis=0))
        p = [round(v, 1) for v in p]; ky = (round(p[0] / 4), round(p[1] / 4), round(p[2] / 4))
        if ky in sama: n = sama[ky]
        else: n = sama[ky] = len(simpul); simpul.append(p)
        for i in a: sid[i] = n

    # --- batang: tiap anggota dipotong di stasiunnya
    per = defaultdict(list)
    for i, s in enumerate(st): per[s[0]].append((s[1], sid[i]))
    PN, batang = {}, []
    def kunci_pn(tp, t, b, h, g):
        k = f"{tp or t}:{round(b)}x{round(h)}"
        if k not in PN: PN[k] = dict(b=round(b) / 100, h=round(h) / 100, tipe=tp, g=g, n=f"{tp or t} {round(b)}/{round(h)}" + ("" if tp else " (tidak ada di DED)"))
        return k
    for a, L in per.items():
        L = sorted(L); n = [L[0]]
        for p, s in L[1:]:
            if s != n[-1][1]: n.append((p, s))
        if a < len(kol):
            k = kol[a]; s = kunci_pn(k["tp"], k["t"], k["by"], k["bx"], "kolom"); g = "kolom"; e = k["e"]
            # potongan di bawah tumpuan / di bawah sambungan pertama yang bukan tumpuan dibuang
            while len(n) > 1 and n[0][1] not in {sid[q] for q in tum} and len([1 for q in range(len(st)) if sid[q] == n[0][1]]) == 1: n = n[1:]
        else:
            b = bal[a - len(kol)]; s = kunci_pn(b["tp"], b["t"], b["lebar"], b["tinggi"], b["g"]); g = b["g"]; e = b["e"]
        for (p, u), (q, v) in zip(n, n[1:]):
            if u == v: continue
            batang.append(dict(a=u, b=v, s=s, g=g, e=e))
    tumpuan = []
    seen = set()
    for q, p in tum.items():
        i = sid[q]
        if i in seen: continue
        seen.add(i); tumpuan.append([i, "sendi" if p.get("sendi") else "jepit", simpul[i][0], simpul[i][1], p["t"], p["e"]])

    # --- potong ujung bebas yang pendek (sisa setengah lebar kolom, ujung balok yang lewat as)
    tset = {t[0] for t in tumpuan}
    while True:
        deg = defaultdict(int)
        for m in batang: deg[m["a"]] += 1; deg[m["b"]] += 1
        L = lambda m: math.dist(simpul[m["a"]], simpul[m["b"]])
        buang = [k for k, m in enumerate(batang) if L(m) < 40 and any(deg[u] == 1 and u not in tset for u in (m["a"], m["b"]))]
        if not buang: break
        bs = set(buang); batang = [m for k, m in enumerate(batang) if k not in bs]
    # --- buang komponen yang tidak tersambung ke tumpuan
    adj = defaultdict(set)
    for m in batang: adj[m["a"]].add(m["b"]); adj[m["b"]].add(m["a"])
    ok, todo = set(), [t[0] for t in tumpuan]
    while todo:
        i = todo.pop()
        if i in ok: continue
        ok.add(i); todo += list(adj[i])
    lepas = sorted({E[m["e"]]["k"] or E[m["e"]]["t"] for m in batang if m["a"] not in ok})
    if lepas: cat.append(f"{len(lepas)} elemen tidak tersambung ke tumpuan, tidak ikut dihitung: " + ", ".join(lepas[:12]))
    batang = [m for m in batang if m["a"] in ok]
    pakai = sorted({m["a"] for m in batang} | {m["b"] for m in batang} | {t[0] for t in tumpuan})
    ganti = {o: n for n, o in enumerate(pakai)}
    simpul = [simpul[o] for o in pakai]
    for m in batang: m["a"], m["b"] = ganti[m["a"]], ganti[m["b"]]
    tumpuan = [[ganti[t[0]], *t[1:]] for t in tumpuan if t[0] in ganti]

    # --- pelat: raster tapak dari muka atas mesh, tiap sel ke batang horizontal terdekat di tingginya
    hor = [i for i, m in enumerate(batang) if m["g"] != "kolom"]
    def seg(i):
        a, b = simpul[batang[i]["a"]], simpul[batang[i]["b"]]; return np.array(a), np.array(b)
    SEG = {i: seg(i) for i in hor}
    def tapak(e):
        T = TR.get(e["i"]);
        if T is None: return None
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ln = np.linalg.norm(n, axis=1) + 1e-9; atas = n[:, 2] / ln < -.9   # muka bawah (sofit): tidak terganggu kemiringan atau lapisan atas
        T = T[atas]
        if not len(T): return None
        x0, y0, _, x1, y1, _ = e["b"]; gx = np.arange(x0 + SEL / 2, x1, SEL); gy = np.arange(y0 + SEL / 2, y1, SEL); X, Y = np.meshgrid(gx, gy); P = np.c_[X.ravel(), Y.ravel()]; isi = np.zeros(len(P), bool)
        for t in T:
            a, b, c = t[:, :2]; v0, v1 = c - a, b - a; v2 = P - a; d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1
            if abs(d00 * d11 - d01 * d01) < 1e-9: continue
            m = (P[:, 0] >= min(a[0], b[0], c[0]) - 1) & (P[:, 0] <= max(a[0], b[0], c[0]) + 1) & (P[:, 1] >= min(a[1], b[1], c[1]) - 1) & (P[:, 1] <= max(a[1], b[1], c[1]) + 1)
            if not m.any(): continue
            w = v2[m]; d20, d21 = w @ v0, w @ v1; den = d00 * d11 - d01 * d01; u = (d11 * d20 - d01 * d21) / den; v = (d00 * d21 - d01 * d20) / den
            isi[np.where(m)[0][(u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)]] = True
        return P[isi]
    def bagi(P, z, rentang=30):
        cal = [i for i in hor if abs(SEG[i][0][2] - z) <= rentang and abs(SEG[i][1][2] - z) <= rentang]
        if not cal or not len(P): return [], P
        D = np.full((len(P), len(cal)), 1e9)
        for k, i in enumerate(cal):
            a, b = SEG[i][0][:2], SEG[i][1][:2]; ab = b - a; L2 = ab @ ab
            t = np.clip(((P - a) @ ab) / max(L2, 1e-9), 0, 1); D[:, k] = np.linalg.norm(P - (a + np.outer(t, ab)), axis=1)
        j = D.argmin(1); jauh = D[np.arange(len(P)), j] > 450
        luas = defaultdict(float)
        for k in j[~jauh]: luas[cal[k]] += (SEL / 100) ** 2
        return [[i, round(v, 3)] for i, v in sorted(luas.items())], P[jauh]
    def petak(P):
        """Bentuk pelat apa adanya, lubang void dan tangga ikut: [[y, x awal, x akhir]] pusat sel, cm. Dipakai untuk diafragma gempa."""
        o = []
        for y, x in sorted((round(float(b), 1), round(float(a), 1)) for a, b in P):
            if o and o[-1][0] == y and abs(o[-1][2] + SEL - x) < 1: o[-1][2] = x
            else: o.append([y, x, x])
        return o
    pelat, panel = [], []
    lantai = sorted({round(e["b"][5]) for e in E if cocok("pelat", e.get("t"))})
    for e in E:
        t = e.get("t") or ""
        lt, kn, tg = cocok("pelat", t), cocok("kanopi", t), cocok("tangga", t)
        if lt and e["b"][2] < 0:
            cat.append(f"Pelat lantai dasar {e['k']} duduk di tanah, tidak dibebankan ke rangka."); continue
        if not (lt or kn or tg): continue
        if tg:   # tangga: tapak = kotak denahnya, beban dari volume betonnya, dibagi ke balok di rentang tingginya
            x0, y0, z0, x1, y1, z1 = e["b"]; X, Y = np.meshgrid(np.arange(x0 + SEL / 2, x1, SEL), np.arange(y0 + SEL / 2, y1, SEL)); P = np.c_[X.ravel(), Y.ravel()]
        else: P = tapak(e)
        if P is None or not len(P): continue
        z = e["b"][5]; kat = "tangga" if tg else "kanopi" if kn else ("dak" if z == max(lantai) else "lantai")
        tt = tpl if lt else .08 if kn else round((e.get("v") or 0) / max(len(P) * (SEL / 100) ** 2, .1), 3)
        bg, sisa = bagi(P, z, 40) if not tg else bagi(P, (e["b"][2] + z) / 2, (z - e["b"][2]) / 2 + 30)
        if len(sisa): cat.append(f"{e['k'] or t}: {len(sisa) * (SEL / 100) ** 2:.1f} m² tidak dekat balok mana pun, tidak dibebankan.")
        pelat.append(dict(n=f"{t} {e.get('lv')}", e=e["i"], kat=kat, t=tt, lv=e.get("lv"), z=z, luas=round(len(P) * (SEL / 100) ** 2, 2), bagi=bg))
        if lt: pelat[-1]["petak"] = petak(P)
        if lt: panel += panel_pelat(P, [(*SEG[i], PN[batang[i]["s"]]["b"] * 100) for i in hor if abs(SEG[i][0][2] - z) <= 30], e.get("lv"), z, sum(p["lv"] == e.get("lv") for p in panel))
    # --- dinding: muka tegak elemen kelas dinding, ditumpangkan ke batang di bawahnya
    tutup = defaultdict(dict)   # batang -> {bin: tinggi}
    for e in E:
        if e.get("c") != "dinding": continue
        T = TR.get(e["i"])
        if T is None: continue
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ln = np.linalg.norm(n, axis=1) + 1e-9; T = T[np.abs(n[:, 2] / ln) < .15]
        for t in T:
            zlo, zhi = t[:, 2].min(), t[:, 2].max()
            if zhi - zlo < 60: continue
            xy = t[:, :2]; d = np.linalg.norm(xy[:, None] - xy[None], axis=2); a, b = np.unravel_index(d.argmax(), d.shape)
            if d[a, b] < SEL: continue
            for i in hor:
                A, B = SEG[i]
                if not (A[2] - 30 <= zlo <= A[2] + 45): continue
                ab = B[:2] - A[:2]; L = np.linalg.norm(ab)
                if L < 1: continue
                u = ab / L; nrm = np.array([-u[1], u[0]]); w = PN[batang[i]["s"]]["b"] * 50 + 12
                p, q = xy[a] - A[:2], xy[b] - A[:2]
                if abs(p @ nrm) > w or abs(q @ nrm) > w: continue
                s0, s1 = sorted((p @ u, q @ u)); s0, s1 = max(s0, 0), min(s1, L)
                for k in range(int(s0 // SEL), int(math.ceil(s1 / SEL))):
                    tutup[i][k] = max(tutup[i].get(k, 0), zhi - max(zlo, A[2]))
    dinding = [[i, round(np.mean(list(v.values())) / 100, 2), round(len(v) * SEL / 100, 2)] for i, v in sorted(tutup.items()) if v]
    # --- balok miring: separuh berat ke simpul rangka terdekat di tiap ujung
    titik = []
    for e in lepas_k:   # beratnya tetap turun ke balok atau sloof di bawahnya
        b = e["b"]; c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[2]]; j = min(range(len(simpul)), key=lambda n: math.dist(simpul[n], c))
        titik.append([j, round(24 * (e.get("v") or 0), 3)])
    if lepas_k: cat.append("Dilepas dari balok, cuma pengaku dinding (di gambar wajib ada celah lentur di atasnya): " + ", ".join(e["k"] for e in lepas_k) + ".")
    for m in miring:
        for p in (m["a"], m["b"]):
            d = [math.dist(p, q) for q in simpul]; i = int(np.argmin(d))
            if d[i] < 120: titik.append([i, round(m["w"] / 2, 2), 0, m["k"]])
            else: cat.append(f"Balok miring {m['k']}: ujungnya tidak dekat simpul rangka, bebannya tidak masuk.")
    if miring: cat.append(f"{len(miring)} balok miring (tangga, bordes, atap) tidak dihitung sebagai batang; beratnya jadi beban titik di ujungnya.")
    # --- pondasi
    pon = {}
    for t in tumpuan:
        pon.setdefault(t[4], []).append(t[0])
    return dict(simpul=simpul, batang=batang, tumpuan=tumpuan, penampang=PN, pelat=pelat, panel=panel, dinding=dinding, titik=titik, catatan=cat, lantai=lantai)


def satukan_tiang(R, pel):
    """Pile cap satu tiang cuma punya satu titik tumpu, yaitu tiangnya. Dua kolom di cap itu, atau kolom yang tidak tepat di atas tiang,
    dihubungkan batang kaku ke sana, dan momennya dipikul sloof. Tanpa ini dua tumpuan terpisah menahan momen yang sebenarnya tidak bisa ditahan satu tiang."""
    P, per = R["simpul"], defaultdict(list)
    for t in R["tumpuan"]: per[t[5]].append(t)
    for e, L in per.items():   # satu pile cap di dua tempat berjauhan = nomor elemennya dobel di model, beban beberapa tiang kejumlah jadi satu
        r = max(math.dist(u[2:4], w[2:4]) for u in L for w in L)
        if r > 250: raise SystemExit(f"Pile cap elemen {e} dipakai {len(L)} tumpuan yang berjauhan sampai {r / 100:.1f} m. Beri kode sendiri untuk tiap pile cap di model, ekspor lagi, baru jalankan ini.")
    baru, n = [], 0
    for e, L in per.items():
        p = pel.get(e) or {}; xy = p.get("tiang_xy") or []
        if p.get("jenis") != "tiang" or len(xy) != 1 or p.get("tiang", 1) != 1: baru += L; continue
        x, y = xy[0][:2]; z = min(P[t[0]][2] for t in L); dekat = [t[0] for t in L if math.dist(P[t[0]], (x, y, z)) <= 5]
        if len(L) == 1 and dekat: baru.append([L[0][0], "sendi", *L[0][2:]]); continue
        if dekat: s = dekat[0]
        else: s = len(P); P.append([x, y, z])
        for t in L:
            if t[0] != s: R["batang"].append(dict(a=t[0], b=s, s="KAKU", g="kaku")); n += 1
        baru.append([s, "sendi", x, y, L[0][4], e])
    R["tumpuan"] = baru
    if n:
        R["penampang"]["KAKU"] = dict(b=.5, h=.5, tipe=None, g="kaku", n="Badan pile cap")
        R["catatan"].append(f"{n} kaki kolom dihubungkan kaku ke tiangnya, karena pile cap satu tiang cuma punya satu titik tumpu.")


def kap_tiang(ded, dalam):
    """Daya dukung izin satu tiang bor (kN) dari sondir: Meyerhof seperti laporan sondir, qc terkecil antara nilai ujung
    dan rata-rata 4D atas-bawah, dibatasi kuat bahan. dalam = kedalaman ujung dari muka tanah (m)."""
    S = ded.get("sondir")
    if not S: return None
    T = S["titik"][S["pakai"]]; dd, qc, jh = T["dalam"], T["qc"], T["jhp"]; D = ded["pondasi"]["tiang"]["D"] / 10   # cm
    A, K = math.pi * D * D / 4, math.pi * D; x = min(max(dalam, 0), dd[-1])
    ip = lambda a: float(np.interp(x, dd, a))
    rr = [q for z, q in zip(dd, qc) if x - 4 * D / 100 - 1e-6 <= z <= x + 4 * D / 100 + 1e-6] or [ip(qc)]
    q = min(ip(qc), sum(rr) / len(rr))
    tanah = (A * q / 3 + K * ip(jh) / 5) * 0.00981
    bahan = S.get("bahan", .25) * ded["bahan"]["fc"] * A * 100 / 1000
    return dict(kap=round(min(tanah, bahan), 1), tanah=round(tanah, 1), bahan=round(bahan, 1), dalam=round(dalam, 2), qc=round(q, 1))


def qc_atas(S, z0):
    """qc rata-rata (kg/cm2) 3 m pertama di bawah dasar pile cap: dasar kekakuan tanah samping tiang"""
    T = S["titik"][S["pakai"]]; q = [c for z, c in zip(T["dalam"], T["qc"]) if z0 - 1e-6 <= z <= z0 + 3]
    return round(sum(q) / len(q), 1) if q else 0


def baca_tangga(E, cocok):
    """tangga lurus dari kotak dan volumenya. Bentuk L atau U tidak bisa dibaca dari kotak, jadi ukurannya dikosongkan dan ditanyakan"""
    o = []
    for e in E:
        if not cocok("tangga", e.get("t")) or not e.get("b"): continue
        x0, y0, z0, x1, y1, z1 = e["b"]; pj, lb, tg = max(x1 - x0, y1 - y0) / 100, min(x1 - x0, y1 - y0) / 100, (z1 - z0) / 100; g = dict(k=e.get("k"), tipe=e["t"]); v = e.get("v") or 0
        if lb > 0 and pj > 0 and tg > .3:
            miring = math.hypot(pj, tg); t = (v - .5 * .175 * pj * lb) / (lb * miring) * 1000
            if 80 <= t <= 250 and .5 <= tg / pj <= .9: g.update(datar=round(pj, 2), tinggi=round(tg, 2), lebar=round(lb, 2), t=round(t / 5) * 5)
        o.append(g)
    return o


def main(d):
    E, M, ded = muat(d)
    R = susun(E, M, ded)
    L0 = min(t[2] for t in [[0, 0, R["simpul"][t[0]][2]] for t in R["tumpuan"]])
    pc = {}
    for e in E:
        if (e.get("t") or "").startswith("PD-"): pc.setdefault(e["t"], 0); pc[e["t"]] += 1
    pel = {}
    for e in E:
        t = e.get("t") or ""
        if t.startswith("PD-"):
            pel[e["i"]] = dict(k=e.get("k"), tipe=t, tiang=ded["pondasi"].get(t, {}).get("tiang", 1), berat=round(24 * (e.get("v") or 0), 2))
            b = e["b"]; mt = (ded.get("sondir") or {}).get("muka_tanah_z", 0)
            tg = [p for p in E if (p.get("t") or "").startswith("BP") and b[0] <= (p["b"][0] + p["b"][3]) / 2 <= b[3] and b[1] <= (p["b"][1] + p["b"][4]) / 2 <= b[4]]
            jn = ded["pondasi"].get(t, {}).get("jenis") or ("batu kali" if t.startswith("PD-BK") else "tiang" if tg or "tiang" in ded["pondasi"].get(t, {}) else "telapak" if "qa" in ded["pondasi"].get(t, {}) or "qa" in ded["pondasi"] else None)
            pel[e["i"]].update(jenis=jn, ukuran=[round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)], pusat=[round((b[0] + b[3]) / 2, 1), round((b[1] + b[4]) / 2, 1)],
                               tiang_xy=[[round((p["b"][0] + p["b"][3]) / 2, 1), round((p["b"][1] + p["b"][4]) / 2, 1), round(min(p["b"][3] - p["b"][0], p["b"][4] - p["b"][1]), 1), round(p["b"][5] - p["b"][2], 1)] for p in tg])
            if tg and "tiang" not in ded["pondasi"].get(t, {}): pel[e["i"]]["tiang"] = len(tg)
            if tg and ded.get("sondir"): pel[e["i"]]["qc_atas"] = qc_atas(ded["sondir"], (mt - b[2]) / 100)
            ks = [kap_tiang(ded, (mt - p["b"][2]) / 100) for p in tg if (ded["pondasi"].get("tiang") or {}).get("D")]
            if ks and ks[0]: pel[e["i"]]["sondir"] = min(ks, key=lambda k: k["kap"]); pel[e["i"]]["kap"] = pel[e["i"]]["sondir"]["kap"]
    satukan_tiang(R, pel)
    out = dict(jenis="beton", sidik=sidik_struktur(E), pondasi_el=pel, sumber=ded["sumber"], L0=L0, bahan=ded["bahan"], tipe=ded["tipe"], pelat_tipe=ded["pelat"], pondasi=dict(ded["pondasi"], jumlah=pc), lokasi=ded["lokasi"], beban=ded.get("beban") or {}, batas=ded.get("batas") or {}, tangga=baca_tangga(E, lambda n, t: re.match({**POLA_DED, **ded.get("pola", {})}[n], t or "")), tangga_desain=ded.get("tangga") or {}, sondir={k: v for k, v in (ded.get("sondir") or {}).items() if k != "titik"} or None,
               grup={"kolom": ["Kolom", "#3f6fae"], "balok": ["Balok", "#d9663f"], "sloof": ["Sloof", "#8a6fd1"]}, **R)
    json.dump(out, open(os.path.join(d, "struktur.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    nb = len(R["batang"]); print(f"struktur.json: {len(R['simpul'])} simpul, {nb} batang ({sum(m['g']=='kolom' for m in R['batang'])} kolom), {len(R['tumpuan'])} tumpuan, "
                                 f"{len(R['pelat'])} pelat, {len(R['panel'])} panel, {len(R['dinding'])} batang memikul dinding")
    for c in R["catatan"]: print(" -", c)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "_serasa")
