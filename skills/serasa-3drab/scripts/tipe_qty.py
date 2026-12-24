#!/usr/bin/env python3
"""
tipe_qty.py - volume RAB dari kode tipe Serasa (Katalog Tipe + elemen model beratribut `serasa`).

Dipakai build_rab.py untuk baris input bertipe `tipe` dan `tipe_bab`, dan oleh serasa-core (Serasa.sync) untuk BBS.
Tanpa library tambahan.

Sumber:
  elemen  = project.json / model_elements.json hasil Serasa.sync: {"elements":[{kode,tipe,level,disiplin,ruang,n,vol,dims,hz,up,side,dn,...}]}
  katalog = katalog.json (cache Katalog Tipe Serasa): {"tipe":{kode:{...}}, "komponen":[...], "analisa":[...]}

Ukur (kolom `ukur` di tab Komponen) = nama singkat di UKUR atau rumus bebas dengan variabel:
  n jumlah, vol m3, a/b/c dimensi lokal terurut (m, a terpanjang), hz tinggi dunia (m),
  up/side/dn luas muka atas/tegak/bawah (m2), kg besi BBS elemen, t = c (tebal).
"""
import json, math, os, re

UKUR = {
    "unit": "n",
    "m3": "vol",
    "m1": "a",
    "m2": "vol/c",                     # luas bidang (dinding/pelat) bersih bukaan
    "m2_2muka": "2*vol/c",
    "m2_atas": "up",
    "m2_sisi": "side",
    "m2_bawah": "dn",
    "bek_kolom": "2*(b+c)*a",          # 4 sisi
    "bek_balok": "2*hz*a",             # 2 sisi (sloof)
    "bek_balok3": "(2*hz+(b+c-hz))*a", # 2 sisi + alas (ring balok, latei)
    "kg": "kg",
}
SAFE = {"min": min, "max": max, "abs": abs, "round": round, "ceil": math.ceil, "floor": math.floor, "sqrt": math.sqrt, "pi": math.pi}
STEEL = 0.0061654          # kg/m per mm2 (7850 kg/m3)
BATANG = 12.0              # panjang beli besi (m)


def _f(v, d=0.0):
    if v in (None, ""): return d
    if isinstance(v, (int, float)): return float(v)
    s = str(v).strip().replace("Rp", "").replace(" ", "")
    if re.match(r"^-?[\d.]+,\d+$", s): s = s.replace(".", "").replace(",", ".")   # 1.234,5 (locale ID)
    elif "," in s and "." not in s: s = s.replace(",", ".")
    try: return float(s)
    except ValueError: return d


def _path(p, base=None):
    if not p: return None
    p = os.path.expanduser(str(p))
    return p if os.path.isabs(p) else os.path.join(base or os.getcwd(), p)


# ------------------------------------------------------------------ katalog
def norm_katalog(k):
    """terima katalog.json atau dict mentah dari Sheet (list baris) -> {"tipe":{}, "komponen":[], "analisa":[]}"""
    tipe = k.get("tipe", {})
    if isinstance(tipe, list): tipe = {t["kode"]: t for t in tipe if t.get("kode")}
    komp = []
    for i, c in enumerate(k.get("komponen", [])):
        if not c.get("tipe"): continue
        c = dict(c)
        c.setdefault("id", f"{c['tipe']}/{c.get('slug') or c.get('komp') or i}")
        c["koef"] = _f(c.get("koef"), 1.0) or 1.0
        komp.append(c)
    return {"tipe": tipe, "komponen": komp, "analisa": k.get("analisa", []), "meta": k.get("meta", {})}


def load_katalog(path):
    return norm_katalog(json.load(open(path, encoding="utf-8")))


def load_elements(path):
    d = json.load(open(path, encoding="utf-8"))
    return d.get("elements", d) if isinstance(d, dict) else d


# ------------------------------------------------------------------ ukuran per elemen
ISI_KOTAK = 0.85          # volume/(a*b*c) di bawah ini = bukan kotak (dinding L, U, miring)


def tebal_tipe(t):
    """tebal bidang dari kolom dim tipe (cm -> m) bila tipenya bidang (satu angka, misal '12,5'); selain itu None"""
    d = parse_dim((t or {}).get("dim"))
    return d[0] / 100.0 if len(d) == 1 and d[0] > 0 else None


def evars(e, kg=0.0, t_tipe=None):
    """Variabel ukur satu elemen. c/t = tebal. Untuk elemen yang bukan kotak (dinding L, U, miring), sisi terkecil
    kotak batas bukan tebal, jadi tebal diambil dari tipe; tanpa tipe, luas bidang diperkirakan dari muka tegak/2."""
    dims = sorted([_f(x) for x in (e.get("dims") or [0, 0, 0])] + [0, 0, 0], reverse=True)[:3]
    a, b, c = dims
    vol = e.get("vol")
    est = vol in (None, "") or _f(vol) <= 0
    vol = a * b * c if est else _f(vol)
    side = _f(e.get("side"))
    isi = vol / (a * b * c) if a * b * c > 0 else 1.0
    if not est and isi < ISI_KOTAK:
        if t_tipe:
            c = t_tipe
        elif side > 0:
            c = vol / (side / 2.0)
    return {"n": _f(e.get("n"), 1.0) or 1.0, "vol": vol, "a": a, "b": b, "c": c or 1e-9, "t": c or 1e-9,
            "hz": _f(e.get("hz")), "up": _f(e.get("up")), "side": side, "dn": _f(e.get("dn")), "kg": kg}, est


def eval_ukur(expr, v):
    expr = UKUR.get(str(expr).strip(), str(expr).strip()) or "n"
    if re.search(r"__|import|lambda|\bopen\b|\bexec\b|\beval\b", expr): raise ValueError("rumus ukur tidak diizinkan: " + expr)
    return float(eval(expr, {"__builtins__": {}}, dict(SAFE, **v)))


# ------------------------------------------------------------------ cek dimensi model vs tipe
def parse_dim(s):
    """'15x15' / '15/20' / '12,5' (cm) -> [15.0, 15.0] urut besar->kecil; kosong -> []"""
    v = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", str(s or ""))]
    return sorted(v, reverse=True)


def cek_dimensi(elements, katalog, tol_cm=0.5):
    """Bandingkan penampang elemen (dimensi terkecil, cm) dengan kolom `dim` tipe di katalog.
    Tipe 15x15 dicek ke 2 dimensi terkecil elemen, tipe 12,5 (tebal dinding/plat) ke 1 dimensi terkecil.
    -> {"beda": [{kode,tipe,nominal,model,beda_cm}], "per_tipe": {tipe: {n, beda, model_min, model_max}}}"""
    beda, per = [], {}
    for e in elements:
        t = (katalog.get("tipe") or {}).get(e.get("tipe")) or {}
        nom = parse_dim(t.get("dim"))
        if not nom or not e.get("dims"): continue
        d = sorted((_f(x) * 100 for x in e["dims"]), reverse=True)
        m = sorted(d[-len(nom):], reverse=True) if len(d) >= len(nom) else d
        dev = max(abs(a - b) for a, b in zip(m, nom))
        s = per.setdefault(e["tipe"], {"n": 0, "beda": 0, "nominal": t.get("dim"), "model": set()})
        s["n"] += 1; s["model"].add("x".join(f"{x:g}" for x in (round(y, 1) for y in m)))
        if dev > tol_cm:
            s["beda"] += 1
            beda.append({"kode": e.get("kode"), "tipe": e["tipe"], "nominal": t.get("dim"),
                         "model": "x".join(f"{round(x, 1):g}" for x in m), "beda_cm": round(dev, 1)})
    for s in per.values(): s["model"] = sorted(s["model"])
    return {"beda": beda, "per_tipe": per, "toleransi_cm": tol_cm}


# ------------------------------------------------------------------ BBS
def parse_tulangan(s):
    """'4P8 S6-200' / '4Ø8 + Ø6-200' / '4D10;S8-150' -> {"pokok":[(n,d,jenis)], "sengkang":[(d,jarak_m)]}"""
    s = str(s or "").upper().replace("Ø", "P").replace("⌀", "P")
    sk = [(int(d), int(j) / 1000.0) for d, j in re.findall(r"(?:S|SK|SENGKANG)\s*[PD]?(\d+)\s*-\s*(\d+)", s)]
    s2 = re.sub(r"(?:S|SK|SENGKANG)\s*[PD]?\d+\s*-\s*\d+", " ", s)
    sk += [(int(d), int(j) / 1000.0) for d, j in re.findall(r"(?<![\d])[PD](\d+)\s*-\s*(\d+)", s2)]
    s2 = re.sub(r"(?<![\d])[PD]\d+\s*-\s*\d+", " ", s2)
    pk = [(int(n), int(d), j) for n, j, d in re.findall(r"(\d+)\s*([PD])(\d+)", s2)]
    return {"pokok": pk, "sengkang": sk}


def bbs_element(e, t, p=None):
    """baris BBS satu elemen linear (kolom/balok/sloof/latei). Parameter dari tipe['bbs'] (json) atau default."""
    p = dict({"selimut": 0.025, "tambah_pokok": 0.30, "kait_sengkang": 0.10}, **(p or {}))
    tl = parse_tulangan(t.get("tulangan"))
    if not tl["pokok"] and not tl["sengkang"]: return []
    v, _ = evars(e)
    L, n = v["a"], v["n"]
    s1, s2 = v["b"], v["c"]
    rows = []
    for nb, d, j in tl["pokok"]:
        pot = round(L + 2 * p["tambah_pokok"], 3)
        rows.append({"kode": e.get("kode"), "elemen": e.get("ruang") or e.get("nama") or "", "tipe": t.get("kode") or e.get("tipe"),
                     "bentuk": "L" if p["tambah_pokok"] > 0 else "LURUS", "d": d, "jenis": "ulir" if j == "D" else "polos",
                     "potong": pot, "per": nb, "unit": int(n), "jml": int(nb * n), "dim": {"L": round(L, 3)}})
    for d, jr in tl["sengkang"]:
        cnt = math.ceil(L / jr - 1e-9) + 1
        w, h = max(s1 - 2 * p["selimut"], 0.04), max(s2 - 2 * p["selimut"], 0.04)
        pot = round(2 * (w + h) + 2 * p["kait_sengkang"], 3)
        rows.append({"kode": e.get("kode"), "elemen": e.get("ruang") or e.get("nama") or "", "tipe": t.get("kode") or e.get("tipe"),
                     "bentuk": "SENGKANG", "d": d, "jenis": "polos", "potong": pot, "per": cnt, "unit": int(n),
                     "jml": int(cnt * n), "dim": {"a": round(w, 3), "b": round(h, 3)}, "ket": f"jarak {int(jr * 1000)} mm"})
    for r in rows:
        r["total_m"] = round(r["potong"] * r["jml"], 3)
        r["kg"] = round(r["total_m"] * STEEL * r["d"] ** 2, 3)
    return rows


def parse_bbs_param(s):
    """kolom `bbs` katalog: JSON {"tambah_pokok":0.15} atau ringkas 'stek=15; selimut=2,5; kait=10' (cm)"""
    s = str(s).strip()
    try: return json.loads(s)
    except ValueError: pass
    alias = {"stek": "tambah_pokok", "tambah": "tambah_pokok", "kait": "kait_sengkang", "selimut": "selimut"}
    out = {}
    for k, v in re.findall(r"([a-z_]+)\s*[=:]\s*(-?\d+(?:[.,]\d+)?)", s.lower()):
        k = alias.get(k, k); v = float(v.replace(",", "."))
        out[k] = v / 100.0 if k in ("tambah_pokok", "kait_sengkang", "selimut") and v >= 1 else v
    return out or None


def bbs(elements, katalog):
    """BBS semua elemen yang tipenya punya `tulangan`. -> {"rows","rekap","tipe","per_elemen":{kode:kg}}"""
    T = katalog["tipe"]; rows = []
    for e in elements:
        t = T.get(e.get("tipe"))
        if not t or not t.get("tulangan"): continue
        prm = t.get("bbs")
        if isinstance(prm, str) and prm.strip():
            prm = parse_bbs_param(prm)
        rows += bbs_element(e, dict(t, kode=e.get("tipe")), prm if isinstance(prm, dict) else None)
    per = {}
    for r in rows: per[r["kode"]] = per.get(r["kode"], 0.0) + r["kg"]
    rek = {}
    for r in rows:
        x = rek.setdefault(r["d"], {"d": r["d"], "total_m": 0.0, "kg": 0.0})
        x["total_m"] += r["total_m"]; x["kg"] += r["kg"]
    rekap = []
    for d in sorted(rek):
        x = rek[d]; btg = math.ceil(x["total_m"] / BATANG) if x["total_m"] else 0
        beli = btg * BATANG * STEEL * d ** 2
        rekap.append({"d": d, "total_m": round(x["total_m"], 2), "kg": round(x["kg"], 2), "batang": btg,
                      "beli_kg": round(beli, 2), "sisa_persen": round(100 * (1 - x["kg"] / beli), 1) if beli else 0})
    tt = {}
    for r in rows:
        x = tt.setdefault(r["tipe"], {"kode": r["tipe"], "nama": (T.get(r["tipe"]) or {}).get("nama", r["tipe"]), "kg": 0.0})
        x["kg"] += r["kg"]
    for x in tt.values(): x["kg"] = round(x["kg"], 2)
    return {"rows": rows, "rekap": rekap, "tipe": sorted(tt.values(), key=lambda x: -x["kg"]),
            "per_elemen": {k: round(v, 3) for k, v in per.items()}, "total_kg": round(sum(r["kg"] for r in rows), 2)}


# ------------------------------------------------------------------ filter & kuantitas per komponen
def _match(e, where):
    for k, want in (where or {}).items():
        have = str(e.get(k) or "")
        alts = want if isinstance(want, list) else [want]
        ok = False
        for w in alts:
            w = str(w)
            if w.startswith("re:"):
                ok = re.search(w[3:], have) is not None
            else:
                ok = have == w
            if ok: break
        if not ok: return False
    return True


class TipeData:
    def __init__(self, elements, katalog):
        self.el, self.k = elements, katalog
        self.b = bbs(elements, katalog)
        self.komp = {c["id"]: c for c in katalog["komponen"]}
        self.used_tipe = set()

    def komponen(self, komp=None, tipe=None):
        if komp:
            c = self.komp.get(komp)
            if not c: raise KeyError(f"komponen katalog '{komp}' tidak ada")
            return c
        cs = [c for c in self.k["komponen"] if c["tipe"] == tipe]
        if len(cs) != 1: raise KeyError(f"tipe '{tipe}' punya {len(cs)} komponen; sebut 'komp'")
        return cs[0]

    def qty(self, c, where=None, tipe=None):
        """jumlah ukur komponen c untuk semua elemen bertipe c['tipe'] (atau `tipe`) yang cocok `where`."""
        tipes = tipe if isinstance(tipe, list) else [tipe or c["tipe"]]
        tot, kodes, est = 0.0, [], False
        for e in self.el:
            if e.get("tipe") not in tipes or not _match(e, where): continue
            v, e_est = evars(e, self.b["per_elemen"].get(e.get("kode"), 0.0), tebal_tipe((self.k.get("tipe") or {}).get(e.get("tipe"))))
            q = eval_ukur(c.get("ukur") or "n", v) * c["koef"]
            tot += q; kodes.append(e.get("kode") or e.get("pid")); est = est or (e_est and "vol" in UKUR.get(c.get("ukur"), c.get("ukur") or ""))
        self.used_tipe.update(tipes)
        return tot, kodes, est

    def unused(self):
        """elemen berkode yang tipenya tidak dipakai baris RAB mana pun"""
        return sorted({e.get("tipe") for e in self.el if e.get("tipe") and e.get("tipe") not in self.used_tipe})


def spec_ref(c):
    """komponen -> ('ahs', uraian AHS persis) atau ('audit', kode analisa)"""
    src = str(c.get("sumber") or "").upper()
    if src.startswith("AUDIT") or src.startswith("ANALISA") or (not c.get("uraian_ahs") and c.get("analisa")):
        return "audit", c.get("analisa") or c.get("kode")
    return "ahs", c.get("uraian_ahs") or c.get("spec")


def open_data(spec, base=None):
    s = spec.get("serasa") or {}
    base = base or spec.get("_base_dir")
    kat = s.get("katalog")
    kat = norm_katalog(kat) if isinstance(kat, dict) else load_katalog(_path(kat, base))
    el = s.get("elements")
    el = el if isinstance(el, list) else load_elements(_path(el, base))
    return TipeData(el, kat)


def analisa_items(katalog, have):
    """analisa katalog (tab Analisa) yang belum ada di spec['audit'] -> format input build_rab"""
    out = []
    for a in katalog.get("analisa", []):
        if a.get("code") and a["code"] not in have: out.append(a)
    return out


def fmt(x):
    return ("%.2f" % x).replace(".", ",")
