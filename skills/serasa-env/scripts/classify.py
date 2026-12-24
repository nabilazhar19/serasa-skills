"""serasa-env classify: klasifikasi elemen dari ekspor format 4 + leaf_meta -> env_classes_auto.json

Pemakaian: python3 classify.py <folder _serasa_env>
Tag tambahan yang diabaikan (furnitur/dekor khusus proyek): env_project.json -> "ignore_tags": ["nama tag", ...]
Tag yang sama sekali tidak ikut (mis. struktur skematik) dikecualikan saat ekspor (SerasaEnv.export exclude_tags)."""
import json, math, sys, os, collections, re
P = os.path.expanduser(sys.argv[1])  # folder _serasa_env
_cfg = json.load(open(os.path.join(P, 'env_project.json'))) if os.path.exists(os.path.join(P, 'env_project.json')) else {}
_ex = _cfg.get('export') or next(f for f in os.listdir(P) if f.endswith('_model3d.json') and not f.startswith('env_'))
d = json.load(open(os.path.join(P, _ex))); M = json.load(open(os.path.join(P, 'leaf_meta.json')))
mats = d['materials']; defs = d['defs']
# Tag furnitur/dekor/vegetasi umum (semua bahasa yang lazim di model Serasa) + Tag tambahan per proyek dari env_project.json "ignore_tags"
_IGN = r'DECOR|DEKOR|VEGET|^VEG$|PLANT|TANAM|FURN|FURNI|PERABOT|MEBEL|SANITARY|SANITAIR|DESK|LAMP|LAMPU|CURTAIN|GORDEN|TIRAI|ENTOURAGE|PEOPLE|^Pot$'
IGN_KW = re.compile(_IGN, re.I)
IGN_EXACT = {str(t).strip().lower() for t in (_cfg.get('ignore_tags') or [])}
def ign_tags(tags): return bool(IGN_KW.search(' '.join(tags))) or any(str(t).strip().lower() in IGN_EXACT for t in tags)   # kata kunci umum + Tag persis dari proyek
IGN_NAME = re.compile(r'leaf|folha|flor|planta|plant|pot|vase|book|keyboard|macbook|imac|lamp|chair|kursi|meja|table|sofa|bed|kasur|pillow|bantal|curtain|tirai|toilet|closet|wastafel|sink|shower|kran|faucet|tv|kulkas|lemari|cabinet|rak', re.I)
GLASS = re.compile(r'glass|kaca|glaz|vidro|vetro', re.I)
def is_glass(mi):
    if mi < 0: return False
    n, r, g, b, a = mats[mi]; return a < 200 or bool(GLASS.search(n))
def det(m): return abs(m[0]*(m[4]*m[8]-m[5]*m[7]) - m[1]*(m[3]*m[8]-m[5]*m[6]) + m[2]*(m[3]*m[7]-m[4]*m[6]))
# per-def: local area & bbox & glass area share & dominant normal
info = []
for g in defs:
    v, t = g['v'], g['t']
    if not v: info.append(None); continue
    A = 0; GA = 0; fi = 0; cnt = 0; glassf = [is_glass(mi) for mi, n in g['f']]; fidx = []
    for k, (mi, n) in enumerate(g['f']): fidx += [k]*n
    nrm = collections.Counter()
    for i in range(0, len(t), 3):
        p = [v[3*t[i+k]:3*t[i+k]+3] for k in range(3)]
        u = [p[1][j]-p[0][j] for j in range(3)]; w = [p[2][j]-p[0][j] for j in range(3)]
        c = (u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]); a = 0.5*math.sqrt(sum(x*x for x in c))
        A += a
        if fidx and glassf[fidx[i//3]]: GA += a
    xs, ys, zs = v[0::3], v[1::3], v[2::3]
    info.append(dict(A=A/1e6, GA=GA/1e6, bb=(min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)), tri=len(t)//3))
def wbb(b, m):
    pts = [(x, y, z) for x in (b[0], b[3]) for y in (b[1], b[4]) for z in (b[2], b[5])]
    w = [(m[0]*x+m[3]*y+m[6]*z+m[9], m[1]*x+m[4]*y+m[7]*z+m[10], m[2]*x+m[5]*y+m[8]*z+m[11]) for x, y, z in pts]
    return [min(p[i] for p in w) for i in range(3)] + [max(p[i] for p in w) for i in range(3)]
E = []
for o in d['objects']:
    meta = M[str(o['pid'])]
    for li, (di, m, inh) in enumerate(o['leaves']):
        I = info[di]
        if not I: continue
        epid, path, tags = meta[li]
        s = det(m) ** (2/3); bb = wbb(I['bb'], m)
        dx, dy, dz = (bb[3]-bb[0])/1000, (bb[4]-bb[1])/1000, (bb[5]-bb[2])/1000
        A = I['A']*s; GA = I['GA']*s
        if inh >= 0 and is_glass(inh) and all(mi < 0 for mi, n in defs[di]['f']): GA = A
        E.append(dict(id=f"{o['pid']}:{li}", epid=epid, root=o['pid'], d=di, name=path[-1], path='/'.join(path), tags=tags,
                      bb=[round(x) for x in bb], dims=[round(dx, 3), round(dy, 3), round(dz, 3)], A=round(A, 3), GA=round(GA, 3),
                      tri=I['tri'], dens=round(I['tri']/max(A, 1e-3), 1)))
# floor levels from slab-like horizontals
def thin(e): return sorted(e['dims'])[0]
lv = collections.Counter()
for e in E:
    dx, dy, dz = e['dims']; t = min(dx, dy)
    if ign_tags(e['tags']): continue
    if dz <= 0.8 and dx*dy >= 4 and dz < 0.5*min(dx, dy) and not e['GA']: lv[round(e['bb'][5]/50)*50] += dx*dy
levels = sorted(z for z, a in lv.items() if a > 10)
merged = []
for z in levels:
    if merged and z - merged[-1] < 600: continue
    merged.append(z)
dz_ = collections.Counter()
for e in E:
    dx, dy, dz = e['dims']; t = min(dx, dy)
    if ign_tags(e['tags']): continue
    if 0.025 <= t <= 0.07 and 0.6 <= max(dx, dy) <= 1.3 and 1.9 <= dz <= 2.6: dz_[round(e['bb'][2]/100)*100] += 1
dl = sorted(z for z, n in dz_.items() if n >= 2)
dmerged = []
for z in dl:
    if dmerged and z - dmerged[-1] < 600: continue
    dmerged.append(z)
LEVELS = dmerged if len(dmerged) >= 1 else (merged or [0])
def floor_of(z):
    c = [l for l in LEVELS if l <= z + 100]; return c[-1] if c else LEVELS[0]
# repeated-module clusters (roster / genteng / nako / grating)
bydef = collections.defaultdict(list)
for e in E: bydef[e['d']].append(e)
def classify(e):
    dx, dy, dz = e['dims']; t = min(dx, dy, dz); tags = ' '.join(e['tags'])
    if ign_tags(e['tags']): return ('abaikan', 'furnitur/dekor/vegetasi (tag)', 'tinggi')
    if IGN_NAME.search(e['path']) and e['GA'] < 0.5*e['A']: return ('abaikan', 'furnitur/dekor (nama)', 'tinggi')
    if e['dens'] > 60 and max(dx, dy, dz) < 3 and len(bydef[e['d']]) < 25: return ('abaikan', 'objek detail high-poly', 'sedang')
    if max(dx, dy, dz) < 0.12 and len(bydef[e['d']]) < 20: return ('abaikan', 'objek kecil', 'sedang')
    if re.search(r'(^|/)link|chain|rantai', e['path'], re.I): return ('abaikan', 'rantai talang / aksesoris', 'tinggi')
    if max(dx, dy, dz) < 0.05: return ('abaikan', 'modul sangat kecil', 'sedang')
    return None
for e in E:
    r = classify(e)
    if r: e['cls'], e['why'], e['conf'] = r[0], r[1], r[2]
keep = [e for e in E if 'cls' not in e]
# glass
for e in keep:
    if e['GA'] <= 0.3*e['A'] or e['GA'] < 0.01: continue
    dx, dy, dz = e['dims']; z0 = e['bb'][2] - floor_of(e['bb'][2]); h = dz; w = max(dx, dy)
    horiz = dz < 0.05 and dx > 0.2 and dy > 0.2
    if horiz: e['cls'], e['why'], e['conf'] = 'kaca_skylight', 'kaca horizontal', 'sedang'
    elif h <= 0.2 and 0.3 <= w <= 1.5: e['cls'], e['why'], e['conf'] = 'kaca_nako', f'bilah kaca h={h:.2f} m', 'sedang'
    elif w <= 0.45 and h <= 0.45: e['cls'], e['why'], e['conf'] = 'kaca_kecil', f'kaca {w:.2f}x{h:.2f} m (glass block / kaca mati kecil?)', 'rendah'
    elif z0 >= 1900 and h <= 0.9: e['cls'], e['why'], e['conf'] = 'kaca_bouven', f'kaca di atas {z0/1000:.2f} m dari lantai, h={h:.2f}', 'sedang'
    elif z0 <= 150 and h >= 1.8: e['cls'], e['why'], e['conf'] = 'kaca_pintu', f'kaca dari lantai, h={h:.2f}', 'sedang'
    else: e['cls'], e['why'], e['conf'] = 'kaca_jendela', f'kaca {w:.2f}x{h:.2f} m, ambang {z0/1000:.2f} m', 'sedang'
# nako stacks raise confidence
nk = [e for e in keep if e.get('cls') == 'kaca_nako']
for e in nk:
    same = [f for f in nk if f is not e and abs(f['bb'][0]-e['bb'][0]) < 30 and abs(f['bb'][1]-e['bb'][1]) < 30]
    if len(same) >= 2: e['conf'] = 'tinggi'; e['why'] += f', tumpukan {len(same)+1} bilah'
    else: e['conf'] = 'rendah'; e['why'] += ', tidak bertumpuk'
def raster_porosity(grp, ax, bb, cell=10.0):
    """porositas = 1 - (luas tertutup modul / luas bidang), raster sel 10 mm (pustaka standar saja, tanpa numpy)."""
    ia, ib = [k for k in range(3) if k != ax]
    W = int((bb[ia+3]-bb[ia])/cell)+1; H = int((bb[ib+3]-bb[ib])/cell)+1
    if W*H > 4e6: cell *= math.sqrt(W*H/4e6); W = int((bb[ia+3]-bb[ia])/cell)+1; H = int((bb[ib+3]-bb[ib])/cell)+1
    g = bytearray(W*H); obj = {o['pid']: o for o in d['objects']}
    for e in grp:
        r, li = e['id'].split(':'); di, m, inh = obj[int(r)]['leaves'][int(li)]
        v, t = defs[di]['v'], defs[di]['t']
        P = []
        for i in range(0, len(v), 3):
            x, y, z = v[i], v[i+1], v[i+2]
            w = (x*m[0]+y*m[3]+z*m[6]+m[9], x*m[1]+y*m[4]+z*m[7]+m[10], x*m[2]+y*m[5]+z*m[8]+m[11])
            P.append(((w[ia]-bb[ia])/cell, (w[ib]-bb[ib])/cell))
        for k in range(0, len(t), 3):
            p = (P[t[k]], P[t[k+1]], P[t[k+2]])
            y0 = max(int(math.floor(min(q[1] for q in p))), 0); y1 = min(int(math.ceil(max(q[1] for q in p))), H-1)
            for row in range(y0, y1+1):   # isi baris: pusat sel di dalam / tepat di tepi segitiga
                yc = row + 0.5; xs = []
                for a, b in ((p[0], p[1]), (p[1], p[2]), (p[2], p[0])):
                    if (a[1] - yc) * (b[1] - yc) <= 0 and a[1] != b[1]: xs.append(a[0] + (yc - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
                    elif a[1] == b[1] == yc: xs += [a[0], b[0]]
                if not xs: continue
                c0 = max(int(math.ceil(min(xs) - 0.5)), 0); c1 = min(int(math.floor(max(xs) - 0.5)), W-1)
                if c1 >= c0: g[row*W+c0:row*W+c1+1] = b'\x01' * (c1 - c0 + 1)
    return round(1 - sum(g) / (W*H), 2)
# module clusters
def _c(e, k): return (e['bb'][k] + e['bb'][k+3]) / 2
def split_planar(grp):
    bb = [min(e['bb'][k] for e in grp) for k in range(3)] + [max(e['bb'][k] for e in grp) for k in range(3, 6)]
    D = [(bb[k+3]-bb[k])/1000 for k in range(3)]
    if min(D) <= 0.6 or D[2] < 1.0 or bb[2] > 4000: return [grp]
    out, rest = [], grp[:]
    for ax in (0, 1):
        bins = collections.defaultdict(list)
        for e in rest: bins[round(_c(e, ax)/250)].append(e)
        for k in sorted(bins, key=lambda k: -len(bins[k])):
            b = bins[k]; other = 1 - ax
            if len(b) >= 12 and (max(_c(e, other) for e in b) - min(_c(e, other) for e in b)) > 800:
                out.append(b); rest = [e for e in rest if e not in b]
    if rest: out.append(rest) if len(rest) >= 12 else [x.update(cls='lain', why='modul sisa', conf='rendah') for x in rest]
    return out or [grp]
clusters = []
for di, es in bydef.items():
    es = [e for e in es if 'cls' not in e]
    es = [e for e in es if not re.search(r'link|chain|rail|tangga|stair', e['path'] + ' '.join(e['tags']), re.I)]
    if len(es) < 25: continue
    rest = es[:]
    while rest:
        seed = rest.pop(); grp = [seed]; q = [seed]; tol = max(seed['dims'])*1000*2.5 + 50
        while q:
            a = q.pop(); near = [b for b in rest if all(abs((a['bb'][k]+a['bb'][k+3])/2-(b['bb'][k]+b['bb'][k+3])/2) < tol for k in range(3))]
            for b in near: rest.remove(b); grp.append(b); q.append(b)
        if len(grp) >= 12: clusters.extend(split_planar(grp))
        else:
            for b in grp: b['cls'], b['why'], b['conf'] = 'lain', 'modul berulang sedikit', 'rendah'
for ci, grp in enumerate(clusters):
    bb = [min(e['bb'][k] for e in grp) for k in range(3)] + [max(e['bb'][k] for e in grp) for k in range(3, 6)]
    D = [(bb[k+3]-bb[k])/1000 for k in range(3)]; z0 = bb[2]
    m0 = grp[0]['dims']; mats_ = grp[0]['name']
    thin_axis = D.index(min(D))
    plane = [D[k] for k in range(3) if k != thin_axis]; parea = plane[0]*plane[1]
    por = raster_porosity(grp, thin_axis, bb)
    if (thin_axis == 2 and z0 > 4000 and D[2] > 0.3) or (thin_axis != 2 and D[2] > 1 and z0 > 4500 and len(grp) > 300) or (z0 > 6000 and max(D) > 3 and sorted(D)[1] < 0.4):
        cls, why = 'atap_genteng', f'{len(grp)} modul genteng'
    elif thin_axis == 2 and D[2] < 0.3: cls, why = 'grating', f'{len(grp)} modul horizontal'
    elif thin_axis == 2: cls, why = 'roster', f'{len(grp)} modul, denah berbentuk L/U (porositas perlu dicek)'
    else: cls, why = 'roster', f'{len(grp)} modul {m0[2]:.2f}x{m0[1]:.2f} m'
    for e in grp:
        e['cls'], e['why'], e['conf'], e['cluster'] = cls, why + f', porositas ±{por*100:.0f}%', ('sedang' if cls != 'atap_genteng' else 'tinggi'), ci
    clusters[ci] = dict(id=ci, did=grp[0]['d'], cls=cls, n=len(grp), bb=bb, porosity=round(float(por), 2), dims=[round(x, 2) for x in D])
# remaining architectural
for e in keep:
    if 'cls' in e: continue
    dx, dy, dz = e['dims']; ds = sorted([dx, dy, dz]); t = ds[0]; tags = ' '.join(e['tags'])
    z0 = e['bb'][2] - floor_of(e['bb'][2])
    if 'Tangga' in tags or re.search(r'tangga|stair|railing|railling', e['path'], re.I):
        e['cls'], e['why'], e['conf'] = ('railing' if re.search('rail', e['path'], re.I) else 'tangga'), 'tag/nama tangga', 'tinggi'
    elif 'DOOR OPENED' in tags or (0.025 <= t <= 0.07 and 0.6 <= max(dx, dy) <= 1.3 and 1.9 <= dz <= 2.6):
        e['cls'], e['why'], e['conf'] = 'pintu', f'daun pintu {max(dx,dy):.2f}x{dz:.2f}', 'tinggi'
    elif dz >= 1.2 and t <= 0.4 and max(dx, dy) >= 0.5 and dz/t > 6:
        e['cls'], e['why'], e['conf'] = 'dinding', f'tebal {t*1000:.0f} mm, tinggi {dz:.2f} m', 'tinggi' if t >= 0.08 else 'sedang'
    elif re.search(r'link|chain|rantai', e['path'], re.I):
        e['cls'], e['why'], e['conf'] = 'lain', 'rantai/aksesoris', 'tinggi'
    elif dz <= 0.8 and dx*dy >= 1.0 and dz < 0.5*min(dx, dy):
        big = dx*dy >= 3
        e['cls'], e['why'], e['conf'] = ('lantai_dak' if big else 'lain'), f'pelat {dx:.1f}x{dy:.1f} m tebal {dz*1000:.0f}' + ('' if big else ' (kecil: anak tangga / meja / step)'), ('tinggi' if big else 'sedang')
    elif dz >= 1.5 and max(dx, dy) <= 0.6:
        e['cls'], e['why'], e['conf'] = 'kolom', f'{dx*1000:.0f}x{dy*1000:.0f} mm', 'sedang'
    elif dz <= 0.8 and max(dx, dy) >= 1.5 and min(dx, dy) <= 0.6:
        e['cls'], e['why'], e['conf'] = 'balok_listplank', f'{max(dx,dy):.1f} m', 'rendah'
    elif t <= 0.12 and max(ds) >= 0.4:
        e['cls'], e['why'], e['conf'] = 'kusen_rangka', f'profil {t*1000:.0f} mm', 'rendah'
    elif dz > 0.5 and dx > 1 and dy > 1 and e['bb'][2] > 4000:
        e['cls'], e['why'], e['conf'] = 'atap', 'massa miring di level atap (bidang atap / rangka di bawah genteng?)', 'sedang'
    else:
        e['cls'], e['why'], e['conf'] = 'lain', 'tidak terklasifikasi', 'rendah'
# kluster yang saling menumpuk (salinan / opsi desain) -> perlu konfirmasi
for i, a in enumerate(clusters):
    for b in clusters[i+1:]:
        ov_ = all(min(a['bb'][k+3], b['bb'][k+3]) - max(a['bb'][k], b['bb'][k]) > 0.6*min(a['bb'][k+3]-a['bb'][k], b['bb'][k+3]-b['bb'][k]) for k in range(3))
        if a.get('did') == b.get('did'): continue
        sim = all(min(a['bb'][k+3]-a['bb'][k], b['bb'][k+3]-b['bb'][k]) > 0.8*max(a['bb'][k+3]-a['bb'][k], b['bb'][k+3]-b['bb'][k]) for k in range(3))
        if ov_ and sim:
            for e in E:
                if e.get('cluster') in (a['id'], b['id']): e['conf'] = 'rendah'; e['why'] = e['why'].split(' · ')[0] + ' · menumpuk dengan objek lain (salinan / opsi desain?)'
out = dict(levels=LEVELS, clusters=clusters, elements=[{k: e[k] for k in ('id','epid','root','name','path','tags','bb','dims','A','GA','cls','why','conf','cluster') if k in e} for e in E])
json.dump(out, open(os.path.join(P, 'env_classes_auto.json'), 'w'), ensure_ascii=False)
c = collections.Counter((e['cls'], e['conf']) for e in E); a = collections.Counter(); 
for e in E: a[e['cls']] += e['A']
print('levels', LEVELS)
for (k, cf), n in sorted(c.items()): print(f'{k:16s} {cf:7s} {n:6d}  A={a[k]:.0f}')
print('clusters', [(x['cls'], x['n'], x['porosity'], x['dims'], x['bb'][2]) for x in clusters])
