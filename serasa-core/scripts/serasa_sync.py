#!/usr/bin/env python3
"""
serasa_sync.py - bagian Python dari Serasa.sync (serasa-core v0.1).

  python3 serasa_sync.py --config "<proyek>/02 Export/serasa.json" [--no-push] [--rebuild] [--ahs ahs.json] [--katalog-cache]

Masukan (ditulis Serasa.sync di SketchUp ke export_dir):
  model_elements.json   elemen beratribut serasa + ukuran (m, m2, m3)
Keluaran (export_dir):
  project.json          savegame proyek: meta, level, elemen per kode, tipe terpakai, RAB + diff, BBS, QA, keputusan
  katalog.json          cache Katalog Tipe Serasa (Sheet -> lokal)
  rab_input.json        input build_rab = input RAB proyek + pointer elemen/katalog (baris `tipe` dihitung dari model)
  rab_summary.json      semua baris RAB (format dashboard)
  bbs.json              BBS lengkap
  snapshot.json         satu file untuk dashboard: {savedAt, dash, rab, rabSummary, bbs, bbsFull, model}
Claude cukup publish snapshot.json (dan model3d.json bila berubah) ke artifact dashboard.

serasa.json (kunci yang dibaca di sini):
  {"proyek","kode","tier","gerbang","export_dir",
   "katalog": {"sheet_id": "...", "cache": "katalog.json"},
   "rab": {"input": "<input RAB proyek>.json", "spreadsheet": "...", "tab": "...", "creds": "<key.json>", "builder": "<build_rab.py opsional>",
           "ahs_ganti": {"L18": "L17"}},     kode AHS pengganti kalau di daftar harga wilayah ini kodenya tidak ada
   "qa": {"tanpa_kode_wajar": 91},            jumlah objek tanpa kode yang memang dibiarkan (misal MEP yang belum dikode)
   "luasan": {"total_beratap": 39.6, ...}, "acuan_total": 101607778}
"""
import argparse, copy, datetime, difflib, glob, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gabung as GB


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None).isoformat() + "Z"


def rd(p, d=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return d


def wr(p, obj, compact=False):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":") if compact else None, indent=None if compact else 1)
    os.replace(tmp, p)


def rp(x):
    return "Rp" + f"{int(round(x)):,}".replace(",", ".")


# ------------------------------------------------------------------ lokasi builder serasa-3drab
def find_scripts(cfg, base):
    cand = []
    if (cfg.get("rab") or {}).get("builder"): cand.append(os.path.dirname(os.path.join(base, cfg["rab"]["builder"])))
    cand += [os.path.join(HERE, "..", "..", "skills", "serasa-3drab", "scripts")]
    home = (os.path.join(os.environ.get("APPDATA", ""), "SerasaRAB") if os.name == "nt"
            else os.path.expanduser("~/Library/Application Support/SerasaRAB"))
    cand += [os.path.join(home, "scripts"), os.path.join(os.path.expanduser("~/.local/share/SerasaRAB"), "scripts")]
    for d in cand:
        if os.path.isfile(os.path.join(d, "build_rab.py")) and os.path.isfile(os.path.join(d, "tipe_qty.py")):
            return os.path.abspath(d)
    sys.exit("build_rab.py + tipe_qty.py (serasa-3drab >= 2.9) tidak ditemukan; jalankan setup serasa-3drab")


# ------------------------------------------------------------------ katalog (Google Sheet -> cache)
def sheet_service(creds):
    from google.oauth2 import service_account
    from googleapiclient.discovery import build as gbuild
    c = service_account.Credentials.from_service_account_file(creds, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return gbuild("sheets", "v4", credentials=c, cache_discovery=False).spreadsheets()


def rows_as_dicts(vals):
    if not vals: return []
    hdr = [str(h).strip().lower() for h in vals[0]]
    out = []
    for r in vals[1:]:
        if not any(str(x).strip() for x in r): continue
        out.append({h: (r[i] if i < len(r) else "") for i, h in enumerate(hdr) if h})
    return out


def parse_analisa(vals):
    """tab Analisa (format tab Audit RAB): baris kode (A=kode, B=uraian, C=sat, H=harga satuan) diikuti baris komponen
       (A kosong): B=komponen, C=sat, D=koef, E=harga komponen, G=sumber. Sumber 'AHS <kode>' -> harga live dari AHS RAB."""
    out, cur = [], None
    for r in vals:
        r = list(r) + [""] * 9
        a0 = str(r[0]).strip()
        if a0 and (a0 == "Kode" or re.match(r"^[A-E]\. ", a0) or not str(r[1]).strip()):
            cur = None; continue
        if a0:
            cur = {"code": a0, "name": str(r[1]).strip(), "sat": str(r[2]).strip(), "components": []}
            if re.match(r"^(P|J|PJ|BV|K)\d*[a-z]?$", a0): cur["group"] = "kusen"
            out.append(cur)
        elif cur and str(r[1]).strip():
            src = str(r[6]).strip()
            m = re.match(r"^AHS\s+([A-Z]+\d+[A-Za-z]?)$", src)
            price = ("AHSKODE:" + m.group(1)) if m else _num(r[4])
            cur["components"].append({"name": str(r[1]).strip(), "sat": str(r[2]).strip(), "koef": _num(r[3]), "price": price,
                                      "src": src or "Katalog Tipe Serasa"})
    return out


def resolve_ahs_codes(kat, ahs_items):
    """komponen analisa 'AHSKODE:K156' -> 'AHS:<uraian>' supaya Audit di RAB tetap VLOOKUP live"""
    by = {}
    for a in ahs_items: by.setdefault(str(a.get("c", "")).strip(), a["u"])
    for an in kat.get("analisa", []):
        for c in an["components"]:
            p = c["price"]
            if isinstance(p, str) and p.startswith("AHSKODE:"):
                u = by.get(p[8:]); c["price"] = ("AHS:" + u) if u else 0.0
                if not u: c["src"] += " (kode tidak ada di AHS)"


def _num(v):
    if isinstance(v, (int, float)): return float(v)
    s = str(v).replace("Rp", "").replace(" ", "")
    if re.match(r"^-?[\d.]+,\d+$", s): s = s.replace(".", "").replace(",", ".")
    elif "," in s and "." not in s: s = s.replace(",", ".")
    else: s = s.replace(".", "") if re.match(r"^-?\d{1,3}(\.\d{3})+$", s) else s
    try: return float(s)
    except ValueError: return 0.0


def fetch_katalog(cfg, base, cache):
    k = cfg.get("katalog") or {}
    sid, creds = k.get("sheet_id"), (cfg.get("rab") or {}).get("creds") or k.get("creds")
    if not (sid and creds): return rd(cache), "cache"
    try:
        S = sheet_service(os.path.join(base, creds))
        got = S.values().batchGet(spreadsheetId=sid, ranges=["Tipe!A1:Z500", "Komponen!A1:Z2000", "Analisa!A1:I3000"],
                                  valueRenderOption="UNFORMATTED_VALUE").execute()["valueRanges"]
        tv, kv, av = [g.get("values", []) for g in got]
        kat = {"meta": {"sheet_id": sid, "dibaca": now()},
               "tipe": {t["kode"]: t for t in rows_as_dicts(tv) if t.get("kode")},
               "komponen": rows_as_dicts(kv), "analisa": parse_analisa(av)}
        wr(cache, kat)
        return kat, "Sheet"
    except Exception as e:                       # offline / izin: pakai cache terakhir
        c = rd(cache)
        if c is None: sys.exit(f"Katalog tidak bisa dibaca ({e}) dan belum ada cache {cache}")
        return c, f"cache (Sheet gagal: {str(e)[:80]})"


def samakan_ahs(spec, kat, ahs_items, acuan, ganti_kode=None):
    """Uraian AHS beda-beda antar wilayah dan tahun, kodenya yang tetap. Uraian yang tidak ada di AHS ini diganti uraian dengan
       kode yang sama, atau dengan kode pengganti dari serasa.json (rab.ahs_ganti). Komponen katalog membawa kodenya sendiri
       (kolom kode_ahs); uraian di input proyek dicari kodenya lewat acuan [{u,c}].
       -> (jumlah uraian diganti, [(kode, uraian lama, usulan terdekat)] yang kodenya pun tidak ada)"""
    ada = {str(a["u"]).strip() for a in ahs_items}; kode = {}
    for a in ahs_items: kode.setdefault(str(a.get("c", "")).strip(), str(a["u"]).strip())
    lama = {str(a["u"]).strip(): str(a.get("c", "")).strip() for a in acuan or []}
    for k in kat.get("komponen", []):
        if k.get("uraian_ahs") and k.get("kode_ahs"): lama.setdefault(str(k["uraian_ahs"]).strip(), str(k["kode_ahs"]).strip())
    ganti, hilang = {}, {}

    def cari(c, u):
        x = kode.get(c) or kode.get(str((ganti_kode or {}).get(c, "")).strip())
        if x: ganti[u or c] = x
        else: hilang[u or c] = (c, u or c, (difflib.get_close_matches(u, ada, 1, .5) or [""])[0] if u else "")
        return x

    def jalan(x):
        if isinstance(x, dict): return {k: jalan(v) for k, v in x.items()}
        if isinstance(x, list): return [jalan(v) for v in x]
        if isinstance(x, str) and x.strip() in lama and x.strip() not in ada: return cari(lama[x.strip()], x.strip()) or x
        return x

    h = jalan(spec); spec.clear(); spec.update(h)
    for k in kat.get("komponen", []):
        u = str(k.get("uraian_ahs") or "").strip(); c = str(k.get("kode_ahs") or lama.get(u) or "").strip()
        if c and u not in ada: k["uraian_ahs"] = cari(c, u) or k.get("uraian_ahs") or ""
    return len(ganti), list(hilang.values())


# ------------------------------------------------------------------ RAB
def roman(s):
    return bool(re.match(r"^[IVXLC]+$", str(s).strip()))


def summary_from_builder(B, b, spec, ahs_items):
    """rabSummary dari baris builder + harga (AHS cache/live + analisa). Dipakai offline dan sebagai cadangan."""
    ahs = {a["u"]: a for a in ahs_items}
    def aprice(code, seen=()):
        a = next((x for x in spec.get("audit", []) if x["code"] == code), None)
        if not a: return 0.0
        tot = 0.0
        for c in a["components"]:
            p = c["price"]
            if isinstance(p, str) and p.startswith("AHS:"): p = _num(ahs.get(p[4:], {}).get("h", 0))
            tot += _num(c["koef"]) * _num(p)
        return tot
    babs, cur, ur = [], None, ""
    for row in b.rows:
        c, k = row["c"], row["k"]
        if k == "bab": cur = {"bab": c[0], "judul": c[1], "subtotal": 0.0, "items": []}; babs.append(cur); ur = ""; continue
        if k not in ("ahs", "audit", "kusen") or cur is None: continue
        ur = c[1] or ur
        if k == "ahs":
            a = ahs.get(c[5], {}); h = _num(a.get("h")); kode, sat, sumber = a.get("c", ""), a.get("s", ""), "AHS"
        else:
            h = aprice(c[4]); kode, sat, sumber = c[4], c[6], "analisa"
        j = round(h * _num(c[7]))
        cur["items"].append({"uraian": ur, "ruang": c[2], "kode": kode, "spec": c[5], "vol": _num(c[7]), "sat": sat, "harga": round(h, 2),
                             "jumlah": j, "asumsi": bool(row.get("estimated")), "catatan": row.get("quantity_note", ""), "sumber": sumber,
                             "src": row.get("src")})
        cur["subtotal"] += j
    for x in babs: x["subtotal"] = round(x["subtotal"])
    return babs


def summary_from_sheet(S, sid, tab, b):
    """baca balik tab RAB (nilai) setelah push -> angka persis seperti Sheet"""
    from build_rab import DS
    vals = S.values().get(spreadsheetId=sid, range=f"'{tab}'!A{DS}:K{b.total_row}", valueRenderOption="UNFORMATTED_VALUE").execute().get("values", [])
    babs, cur, ur = [], None, ""
    for row, v in zip(b.rows, vals + [[]] * (len(b.rows) - len(vals))):
        v = list(v) + [""] * 11
        if row["k"] == "bab": cur = {"bab": v[0], "judul": v[1], "subtotal": 0.0, "items": []}; babs.append(cur); ur = ""; continue
        if row["k"] not in ("ahs", "audit", "kusen") or cur is None: continue
        ur = v[1] or ur
        j = _num(v[9])
        cur["items"].append({"uraian": ur, "ruang": v[2], "kode": v[4], "spec": v[5], "vol": _num(v[7]), "sat": v[6], "harga": _num(v[8]),
                             "jumlah": round(j), "asumsi": bool(row.get("estimated")), "catatan": row.get("quantity_note", ""),
                             "sumber": "AHS" if row["k"] == "ahs" else "analisa", "src": row.get("src")})
        cur["subtotal"] += j
    for x in babs: x["subtotal"] = round(x["subtotal"])
    return babs


def diff_rab(old_babs, new_babs):
    def flat(bs):
        d = {}
        for b in bs or []:
            for i in b.get("items", []):
                k = (i["uraian"], i["ruang"], i.get("kode", ""))
                d[k] = i
        return d
    o, n = flat(old_babs), flat(new_babs)
    out = []
    for k in set(o) | set(n):
        a, b = o.get(k, {}), n.get(k, {})
        s = (b.get("jumlah", 0) or 0) - (a.get("jumlah", 0) or 0)
        if abs(s) >= 1 or a.get("vol") != b.get("vol"):
            out.append({"uraian": k[0], "ruang": k[1], "sat": (b or a).get("sat", ""), "vol_lama": a.get("vol", 0), "vol_baru": b.get("vol", 0), "selisih": s})
    return sorted(out, key=lambda x: -abs(x["selisih"]))


def diff_elements(old, new):
    sig = lambda e: (e.get("tipe"), e.get("level"), e.get("ruang"), round(e.get("vol") or 0, 4), tuple(round(x, 3) for x in e.get("dims") or []))
    o = {e.get("kode"): e for e in old or [] if e.get("kode")}
    n = {e.get("kode"): e for e in new or [] if e.get("kode")}
    cap = lambda l: sorted(l)[:12] + ([f"+{len(l) - 12} lainnya"] if len(l) > 12 else [])
    return {"elemen_baru": cap([k for k in n if k not in o]), "elemen_hilang": cap([k for k in o if k not in n]),
            "elemen_berubah": cap([k for k in n if k in o and sig(n[k]) != sig(o[k])])}


def baris_ketik(old, new, kat, babs):
    """Elemen ganti tipe (misal hebel jadi bata merah) ikut mengubah baris yang volumenya dihitung dari model. Baris yang
       volumenya diketik di input proyek tidak ikut. -> baris ketik di bab yang sama, supaya dicek orang"""
    o = {e.get("kode"): e.get("tipe") for e in old or [] if e.get("kode")}
    ganti = {t for e in new or [] if e.get("kode") in o and o[e["kode"]] != e.get("tipe") for t in (o[e["kode"]], e.get("tipe")) if t}
    bab = {str(k.get("bab")) for k in kat.get("komponen", []) if k.get("tipe") in ganti}
    return [(b["bab"], i["uraian"], i["ruang"], i["vol"], i["sat"]) for b in babs if str(b["bab"]) in bab for i in b["items"] if not i.get("src")]


def rekap(prev, babs, total):
    """bahan/upah per bab: rasio dari rekap sebelumnya (Sheet 'Rekap Klien'); biaya tambahan dihitung ulang dari persen di nama"""
    if not prev: return None
    r = copy.deepcopy(prev)
    pb = {x["bab"]: x for x in prev.get("bab", [])}
    out = []
    for b in babs:
        p = pb.get(b["bab"]); t = b["subtotal"]
        ratio = (p["bahan"] / p["total"]) if p and p.get("total") else 0.55
        out.append({"bab": b["bab"], "judul": b["judul"], "bahan": round(t * ratio), "upah": t - round(t * ratio), "total": t})
    r["bab"] = out
    r["bahan"] = sum(x["bahan"] for x in out); r["upah"] = sum(x["upah"] for x in out); r["fisik"] = total
    r["persenUpah"] = round(100 * r["upah"] / total, 1) if total else 0
    borongan = total
    for t in r.get("tambahan", []):
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*%", t["nama"])
        if m and re.search(r"overhead|profit|margin", t["nama"], re.I):
            t["nilai"] = round(total * float(m.group(1).replace(",", ".")) / 100); borongan += t["nilai"]
    r["borongan"] = borongan
    for t in r.get("tambahan", []):
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*%", t["nama"])
        if m and not re.search(r"overhead|profit|margin", t["nama"], re.I):
            t["nilai"] = round(borongan * float(m.group(1).replace(",", ".")) / 100)
    extra = sum(t["nilai"] for t in r.get("tambahan", []) if not re.search(r"overhead|profit|margin", t["nama"], re.I))
    r["grand"] = borongan + extra
    r["grandTanpaPpn"] = r["grand"] - sum(t["nilai"] for t in r.get("tambahan", []) if re.match(r"PPN", t["nama"]))
    r["persenDariKomponen"] = round(100 * (r["grand"] - total) / total, 1) if total else 0
    r["rekap_dari"] = "rasio bahan/upah per bab dari rekap sebelumnya"
    return r


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--no-push", action="store_true", help="hitung saja, Sheet tidak ditulis")
    ap.add_argument("--rebuild", action="store_true", help="izinkan bangun ulang tab bila struktur baris berubah")
    ap.add_argument("--ahs", help="cache AHS (offline): JSON [{u,s,h,c}] atau CSV tab AHS")
    ap.add_argument("--ahs-acuan", help="cache AHS yang dipakai waktu katalog ditulis, untuk menyamakan uraian lewat kode")
    ap.add_argument("--elements", help="(uji) model_elements.json lain")
    ap.add_argument("--oleh", help="nama yang sync, default dari model")
    ap.add_argument("--basis", type=int, help="rev project.json terakhir yang diambil SKP ini, default dari model")
    ap.add_argument("--tetap", action="store_true", help="tetap tulis Sheet walau banyak elemen hilang atau tanpa kode")
    a = ap.parse_args()

    cfgp = os.path.abspath(a.config); base = os.path.dirname(cfgp); cfg = rd(cfgp, {})
    out = os.path.join(base, cfg["export_dir"]) if cfg.get("export_dir") else base
    os.makedirs(out, exist_ok=True)
    sd = find_scripts(cfg, base); sys.path.insert(0, sd)
    import build_rab as B, tipe_qty as T

    elp = a.elements or os.path.join(out, "model_elements.json")
    me = rd(elp) or sys.exit(f"{elp} tidak ada: jalankan Serasa.sync di SketchUp")
    els = me.get("elements", [])
    kat, ksrc = fetch_katalog(cfg, base, os.path.join(out, (cfg.get("katalog") or {}).get("cache", "katalog.json")))
    kat = T.norm_katalog(kat or {"tipe": {}, "komponen": []})
    prev_proj = rd(os.path.join(out, "project.json"), {})
    prev_snap = rd(os.path.join(out, "snapshot.json"), {})
    log = [f"katalog: {len(kat['tipe'])} tipe, {len(kat['komponen'])} komponen ({ksrc})", f"elemen: {len(els)} berkode"]
    awas = []

    # ---- dua orang sync: gabung per kode. Basisnya isi SKP ini waktu sync terakhir (riwayat/skp-N, atau elemen-N kalau waktu
    #      itu tidak ada yang digabung), jadi perubahan orang lain yang belum ada di SKP ini tidak terhapus.
    mt0 = me.get("meta", {}); oleh = a.oleh or mt0.get("oleh") or ""; basis = a.basis if a.basis is not None else mt0.get("basis_rev")
    prev_rev = (prev_proj.get("meta") or {}).get("rev") or 0; rdir = os.path.join(out, "riwayat"); gab, els_skp = None, els
    arsip = lambda n, r: os.path.join(rdir, f"{n}-{r}.json")
    if basis is not None and prev_rev and (basis < prev_rev or os.path.exists(arsip("skp", basis))):
        b0 = rd(arsip("skp", basis)) or rd(arsip("elemen", basis)); d0 = rd(arsip("elemen", prev_rev)) or {"elements": prev_proj.get("elemen")}
        siapa = (prev_proj.get("meta") or {}).get("oleh") or "orang lain"
        if siapa == oleh: siapa = "sync lain"
        if b0 is None: sys.exit(f"BERHENTI: data proyek sudah rev {prev_rev} oleh {siapa}, SKP ini masih dari rev {basis} dan arsip rev itu sudah tidak ada. Tarik dulu data terbaru ke SKP.")
        els, gab = GB.gabung(b0["elements"], els, d0["elements"]); pesan = GB.ringkas(gab, siapa)
        if gab["tabrakan"]:
            print(f"BERHENTI: rev {prev_rev} oleh {siapa} bertabrakan dengan SKP ini (basis rev {basis}). project.json tidak diubah.")
            for x in pesan: print(x)
            sys.exit(4)
        log += pesan; me = dict(me, elements=els); elp = os.path.join(out, "model_elements.gabung.json"); wr(elp, me, compact=True)
    kembar = [os.path.basename(f) for f in glob.glob(os.path.join(out, "project (*).json")) + glob.glob(os.path.join(out, "project*konflik*.json")) + glob.glob(os.path.join(out, "project*conflict*.json"))]
    if kembar: awas.append(f"ada salinan bentrok dari Drive: {', '.join(kembar[:3])}. Dua orang menyimpan di waktu yang sama, samakan dulu.")

    # ---- elemen yang hilang atau tidak berkode bikin RAB kelihatan lebih murah dari seharusnya
    tk = mt0.get("tanpa_kode") or 0; lama = {e.get("kode") for e in prev_proj.get("elemen") or []}; lenyap = lama - {e.get("kode") for e in els} if lama else set()
    if len(lenyap) > max(3, .05 * len(lama)): awas.append(f"{len(lenyap)} dari {len(lama)} elemen sync lalu tidak ada lagi. Kalau bukan sengaja dihapus, kodenya lepas.")
    if tk > max((cfg.get("qa") or {}).get("tanpa_kode_wajar") or 0, .1 * (len(els) + tk)): awas.append(f"{tk} objek di model belum berkode, jadi belum masuk RAB.")
    if awas and not a.tetap: a.no_push = True

    # ---- renovasi: yang eksisting dan yang dibongkar tetap ada di data, tapi tidak dihitung sebagai pekerjaan baru
    fase = lambda e: str(e.get("fase") or "baru").strip().lower()
    hit, bongkar = [e for e in els if fase(e) == "baru"], {}
    if len(hit) < len(els):
        for e in els:
            if fase(e) == "bongkar": x = bongkar.setdefault(e.get("tipe") or "(kosong)", {"n": 0, "vol": 0}); x["n"] += 1; x["vol"] = round(x["vol"] + (e.get("vol") or 0), 4)
        elp = os.path.join(out, "model_elements.rab.json"); wr(elp, dict(me, elements=hit), compact=True)
        log.append(f"fase: {len(hit)} elemen baru dihitung, {sum(fase(e) == 'eksisting' for e in els)} eksisting dan {sum(x['n'] for x in bongkar.values())} bongkar tidak masuk pekerjaan baru")

    # ---- BBS + cek dimensi model vs tipe
    bb = T.bbs(hit, kat)
    dimc = T.cek_dimensi(els, kat, float((cfg.get("qa") or {}).get("toleransi_dim_cm", 0.5)))

    # ---- RAB
    rcfg = cfg.get("rab") or {}
    babs, b, total, push_msg = [], None, None, "RAB: tidak dikonfigurasi"
    if rcfg.get("input"):
        spec = rd(os.path.join(base, rcfg["input"])) or sys.exit("input RAB tidak terbaca: " + rcfg["input"])
        spec["serasa"] = {"elements": os.path.abspath(elp), "katalog": os.path.join(out, "katalog.json.sync")}
        wr(spec["serasa"]["katalog"], kat)
        spec.pop("_base_dir", None)
        if rcfg.get("tab"): spec["project"]["tab"] = rcfg["tab"]
        rin = os.path.join(out, "rab_input.json"); wr(rin, spec)
        if a.ahs:
            ahs_items = B.load_ahs(a.ahs)
        elif rcfg.get("spreadsheet") and rcfg.get("creds"):
            S = sheet_service(os.path.join(base, rcfg["creds"]))
            vals = S.values().get(spreadsheetId=rcfg["spreadsheet"], range="AHS!A1:E3000").execute().get("values", [])[1:]
            ahs_items = [{"u": r[0], "s": r[2] if len(r) > 2 else "", "h": r[3] if len(r) > 3 else "", "c": r[4] if len(r) > 4 else ""} for r in vals if r and r[0]]
            wr(os.path.join(out, "ahs_cache.json"), ahs_items, compact=True)
        else:
            ahs_items = rd(os.path.join(out, "ahs_cache.json"), []) or sys.exit("tidak ada AHS: isi rab.spreadsheet+creds atau --ahs")
        acuan = (B.load_ahs(a.ahs_acuan) if a.ahs_acuan else []) + rd(os.path.join(out, "ahs_acuan.json"), []) + rd(os.path.join(HERE, "..", "katalog", "ahs_acuan.json"), [])
        nsama, hil = samakan_ahs(spec, kat, ahs_items, acuan, rcfg.get("ahs_ganti"))
        if nsama: log.append(f"{nsama} uraian AHS disamakan lewat kode")
        for c, u, d in hil: log.append(f"AHS {c or '-'} tidak ada di daftar harga ini: {u[:70]}" + (f" · terdekat: {d[:70]}" if d else "") + " · isi rab.ahs_ganti")
        resolve_ahs_codes(kat, ahs_items); wr(spec["serasa"]["katalog"], kat)
        b = B.Builder(copy.deepcopy(spec), B.Ahs(ahs_items)).build()
        errs = [e for e in b.errors if not e.startswith("PERINGATAN")]
        warns = [e for e in b.errors if e.startswith("PERINGATAN")]
        if errs:
            for x in log:
                if x.startswith("AHS "): print(x)
            for e in errs: print("ERROR", e)
            sys.exit("BERHENTI: input RAB/katalog error, Sheet tidak ditulis")
        log += [w for w in warns[:5]]
        babs = summary_from_builder(B, b, b.spec, ahs_items)
        if not a.no_push and rcfg.get("spreadsheet") and rcfg.get("creds"):
            cmd = [sys.executable, os.path.join(sd, "build_rab.py"), rin, "--push", "--creds", os.path.join(base, rcfg["creds"]),
                   "--spreadsheet", rcfg["spreadsheet"], "--prepare", "patch"]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode == 3 and a.rebuild:
                cmd[-1] = "none"; r = subprocess.run(cmd, capture_output=True, text=True)
            push_msg = (r.stdout.strip().splitlines() or ["-"])[0] if r.returncode == 0 else (
                "RAB: STRUKTUR BERUBAH, Sheet tidak ditulis (ulang dengan rebuild)" if r.returncode == 3 else "RAB push GAGAL: " + (r.stderr or r.stdout)[-200:])
            if r.returncode == 0:
                try: babs = summary_from_sheet(S, rcfg["spreadsheet"], spec["project"]["tab"], b)
                except Exception as e: log.append(f"baca balik Sheet gagal ({e}); angka dari builder")
        else:
            push_msg = "RAB: dihitung lokal (Sheet tidak ditulis)"
        total = sum(x["subtotal"] for x in babs)
        pakai = {i["spec"]: i["kode"] for x in babs for i in x["items"] if i["sumber"] == "AHS" and i["kode"]}
        wr(os.path.join(out, "ahs_acuan.json"), [{"u": u, "c": c} for u, c in sorted(pakai.items())], compact=True)

    # ---- tipe di model yang tidak masuk RAB
    unused = sorted({e.get("tipe") for e in hit if e.get("tipe")} - (b.tipe.used_tipe if b is not None and b.tipe else set()))
    no_kat = sorted({e.get("tipe") for e in els if e.get("tipe") and e.get("tipe") not in kat["tipe"]})

    # ---- RAB vs BBS
    rab_kg = sum(i["vol"] for x in babs for i in x["items"] if str(i.get("sat")).lower() == "kg" and re.search(r"besi", i["uraian"] + i["spec"], re.I))
    sel = round(100 * (bb["total_kg"] - rab_kg) / rab_kg, 2) if rab_kg else 0

    # ---- project.json
    lu = cfg.get("luasan") or (prev_snap.get("rab") or {}).get("luasan") or {}
    area = lu.get("total_beratap") or lu.get("total") or 0
    rev = (prev_proj.get("meta", {}).get("rev") or 0) + 1
    tipe_used = {}
    for e in els:
        t = tipe_used.setdefault(e.get("tipe") or "(kosong)", {"n": 0, "nama": (kat["tipe"].get(e.get("tipe")) or {}).get("nama", "")})
        t["n"] += 1
    dif_rab = diff_rab((prev_proj.get("rab") or {}).get("bab"), babs) if babs else []
    dif_el = diff_elements(prev_proj.get("elemen"), els)
    ketik = baris_ketik(prev_proj.get("elemen"), els, kat, babs)
    qa = rd(os.path.join(out, "qa", f"qa_{cfg.get('gerbang', 'G3')}.json"))
    proj = {
        "meta": {"proyek": cfg.get("proyek"), "kode": cfg.get("kode"), "tier": cfg.get("tier"), "gerbang": cfg.get("gerbang"),
                 "file": me.get("meta", {}).get("file"), "model_mtime": me.get("meta", {}).get("model_mtime"), "sync": now(), "rev": rev, "oleh": oleh, "lengkap": not awas, "peringatan": awas,
                 "katalog": ksrc, "plugin": me.get("meta", {}).get("plugin")},
        "level": cfg.get("levels") or me.get("meta", {}).get("levels"), "grid": cfg.get("grid"), "luasan": lu,
        "elemen": [{k: e.get(k) for k in ("kode", "tipe", "level", "disiplin", "ruang", "n", "vol", "dims", "up", "side", "pid", "nama")} | ({"fase": e["fase"]} if e.get("fase") else {}) for e in els],
        "bongkar": bongkar, "tipe_terpakai": tipe_used, "tipe_tanpa_rab": unused, "tipe_tanpa_katalog": no_kat,
        "rab": {"total": total, "per_m2": round(total / area) if total and area else None, "bab": babs,
                "diff": {"total_lama": (prev_proj.get("rab") or {}).get("total"), "total_baru": total, "pekerjaan": dif_rab[:30], "baris_ketik_perlu_cek": [list(x) for x in ketik]},
                "acuan": cfg.get("acuan_total"), "selisih_acuan_persen": round(100 * (total - cfg["acuan_total"]) / cfg["acuan_total"], 3) if total and cfg.get("acuan_total") else None},
        "bbs": {"total_kg": bb["total_kg"], "rab_kg": round(rab_kg, 2), "selisih_persen": sel, "rekap": bb["rekap"], "tipe": bb["tipe"]},
        "qa": dict({k: qa.get(k) for k in ("gate", "waktu", "lolos", "tanpa_kode_n", "kode_ganda", "bentrok", "bentrok_cakupan", "tanam", "ngambang")} if qa else {},
                   dimensi=dimc),
        "revisi": prev_proj.get("revisi", []), "keputusan": prev_proj.get("keputusan", []),
    }
    wr(os.path.join(out, "project.json"), proj)
    os.makedirs(rdir, exist_ok=True); wr(arsip("elemen", rev), {"rev": rev, "oleh": oleh, "waktu": now(), "elements": els}, compact=True)
    if gab and any(gab[k] for k in ("dari_dia", "dihapus_dia")): wr(arsip("skp", rev), {"rev": rev, "oleh": oleh, "waktu": now(), "elements": els_skp}, compact=True)
    for n in ("elemen", "skp"):
        for f in glob.glob(os.path.join(rdir, n + "-*.json")):
            if int(re.search(r"(\d+)\.json$", f).group(1)) <= rev - 20: os.remove(f)

    # ---- dashboard snapshot (format dashboard RPC: rab/state, rabSummary, bbs/state, bbsFull)
    file = me.get("meta", {}).get("file"); mt = me.get("meta", {}).get("model_mtime")
    old_rab = prev_snap.get("rab") or {}
    rab_state = dict(old_rab, **{
        "bab": [{"bab": x["bab"], "judul": x["judul"], "subtotal": x["subtotal"]} for x in babs], "total": total,
        "perM2": proj["rab"]["per_m2"], "lengkap": not awas, "peringatan": awas, "oleh": oleh, "file": file, "modelMtime": mt, "updatedAt": now(),
        "jumlahBaris": sum(len(x["items"]) for x in babs), "pending": len(b.pend) if b else 0, "luasan": lu,
        "rev": (old_rab.get("rev") or 0) + (1 if total != old_rab.get("total") else 0),
        "diffTerakhir": dict(dif_el, pekerjaan=dif_rab[:15], selisih_total=(total or 0) - (old_rab.get("total") or 0),
                             total_baru=total, total_lama=old_rab.get("total"), waktu=now())})
    rk = rekap(old_rab.get("rekap"), babs, total) if total else None
    if rk: rk["rev"] = rab_state["rev"]; rab_state["rekap"] = rk
    rsum = {"meta": {"file": file, "model_mtime": mt, "rev": rab_state["rev"], "waktu": now(), "sheet": rcfg.get("spreadsheet"),
                     "tab": rcfg.get("tab"), "jumlah_elemen": len(els)}, "luasan": lu, "total": total, "per_m2": proj["rab"]["per_m2"],
            "bab": [dict(x, items=[{k: v for k, v in i.items() if k != "src"} for i in x["items"]]) for x in babs],
            "catatan": [f"Volume dari kode tipe di model ({len(els)} elemen)."] + ([f"Tipe di model tanpa baris RAB: {', '.join(unused)}"] if unused else [])}
    old_bbs = prev_snap.get("bbs") or {}
    banding = []
    for t in bb["tipe"]:
        rk_t = sum(i["vol"] for x in babs for i in x["items"] if str(i.get("sat")).lower() == "kg"
                   and str((i.get("src") or {}).get("detail", "")).startswith(t["kode"] + " "))
        banding.append({"tipe": t["kode"], "bbs": t["kg"], "rab": round(rk_t, 2), "selisih": round(t["kg"] - rk_t, 2)})
    bbs_state = dict(old_bbs, **{"rev": (old_bbs.get("rev") or 0) + 1, "modelMtime": mt, "mutu": old_bbs.get("mutu", ""),
                                 "total": {"struktur_kg": bb["total_kg"], "rab_struktur_kg": round(rab_kg, 2), "selisih_persen": sel},
                                 "rekap": bb["rekap"], "tipe": bb["tipe"]})
    bbs_full = {"meta": {"aturan": ["Panjang batang beli 12 m", "Pokok: panjang elemen + 2 x 30 cm penjangkaran/kait (atur di kolom bbs katalog)",
                                    "Sengkang: keliling dalam (selimut 2,5 cm) + 2 x 10 cm kait, jumlah = panjang / jarak + 1"]},
                "rekap": bb["rekap"], "tipe": bb["tipe"], "rows": bb["rows"], "banding": banding}
    wr(os.path.join(out, "rab_summary.json"), rsum, compact=True)
    wr(os.path.join(out, "bbs.json"), bbs_full, compact=True)
    snap = {"savedAt": now(), "dash": prev_snap.get("dash"), "rab": rab_state, "rabSummary": rsum, "bbs": bbs_state, "bbsFull": bbs_full,
            "model": prev_snap.get("model")}
    wr(os.path.join(out, "snapshot.json"), snap, compact=True)

    # ---- kartu proyek dan paket viewport (skill serasa-os)
    osk = None
    sys.path += [os.path.join(HERE, "..", "..", "skills", "serasa-os", "scripts")]
    try:
        import kartu as KT
        KT.susun(out)
        if (cfg.get("dashboard") or {}).get("per_elemen") and os.path.exists(os.path.join(out, "model3d.json")):
            import paket as PK
            e, t, _, _ = PK.paket(out, os.path.join(out, "viewport")); osk = f"paket viewport: {len(e)} elemen, {len(t)} tahap"
    except ImportError as e: osk = f"kartu/paket dilewati, skill serasa-os belum terpasang ({e})"
    except (Exception, SystemExit) as e: osk = f"kartu/paket GAGAL, data RAB tetap tersimpan: {e}"

    # ---- ringkasan (maks ±10 baris)
    for x in awas: print("AWAS:", x)
    if awas and not a.tetap: print("RAB belum dikirim ke Sheet. Cek dulu, lalu ulang dengan --tetap kalau memang benar.")
    print(f"rev {rev}" + (f" oleh {oleh}" if oleh else "") + (f", digabung dengan rev {prev_rev}" if gab else ""))
    print(push_msg)
    if total is not None:
        acu = proj["rab"]["selisih_acuan_persen"]
        print(f"RAB total {rp(total)}" + (f" · {rp(total / area)}/m2" if area else "") +
              (f" · selisih vs acuan {acu:+.2f}%" if acu is not None else "") +
              (f" · vs sync lalu {rp(total - (prev_proj.get('rab') or {}).get('total', 0))}" if (prev_proj.get('rab') or {}).get('total') else ""))
    print(f"BBS {bb['total_kg']} kg · RAB besi {round(rab_kg, 2)} kg · selisih {sel:+.2f}%")
    for l in log: print(l)
    if dimc["beda"]:
        print(f"DIMENSI beda dari tipe: {len(dimc['beda'])} elemen · " + " · ".join(
            f"{t} {v['nominal']} vs model {'/'.join(v['model'])} ({v['beda']}/{v['n']})" for t, v in dimc["per_tipe"].items() if v["beda"])[:300])
    if unused: print("tipe di model tanpa baris RAB:", ", ".join(unused))
    if no_kat: print("tipe tidak ada di katalog:", ", ".join(no_kat))
    if ketik:
        print(f"CEK {len(ketik)} baris di bab {', '.join(sorted({x[0] for x in ketik}))}: ada elemen ganti tipe, tapi volume baris ini diketik, jadi tidak ikut berubah: "
              + "; ".join(f"{u} {v:g} {t} ({r[:40]})" for _, u, r, v, t in ketik[:6]) + (f"; dan {len(ketik) - 6} lagi" if len(ketik) > 6 else ""))
    print(f"elemen baru {len(dif_el['elemen_baru'])} · hilang {len(dif_el['elemen_hilang'])} · berubah {len(dif_el['elemen_berubah'])}")
    if osk: print(osk)
    print("snapshot.json siap publish ->", os.path.join(out, "snapshot.json"))


if __name__ == "__main__":
    main()
