#!/usr/bin/env python3
"""tanya.py: ambil potongan kecil dari data proyek, tanpa membuka file utuh.

  tanya.py <folder _serasa>                 kartu proyek
  tanya.py <folder> kode K-1515-L000-B2     satu elemen: ukuran, volume, baris RAB tipenya, besi
  tanya.py <folder> tipe K-1515             satu tipe: jumlah, volume, RAB, besi
  tanya.py <folder> ruang "KM"              isi satu ruang
  tanya.py <folder> rab [bab|kata]          rekap bab, atau baris yang cocok
  tanya.py <folder> besi                    rekap besi
  tanya.py <folder> harga                   perkiraan biaya kasar dari volume model x harga AHS. Cuma dijalankan kalau pengguna minta
  tanya.py <folder> beda                    yang berubah di sync terakhir
  tanya.py <folder> bolong                  yang belum lengkap: tanpa kode, tanpa RAB, asumsi, volume ketikan, ukuran beda
  tanya.py <folder> cari <kata>             cari di kode, nama, ruang, dan uraian RAB

Jawaban dipotong 40 baris (ubah dengan --maks). Ini cara AI membaca proyek: kartu dulu, lalu tanya yang perlu.
"""
import argparse, collections, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kartu import rd, teks, hitung

rp = lambda v: "Rp" + f"{int(round(v or 0)):,}".replace(",", ".")
ang = lambda v: f"{v:g}".replace(".", ",") if isinstance(v, (int, float)) else str(v)


def jawab(d, aksi="ringkas", arg=""):
    if aksi == "ringkas": K = rd(d, "kartu.json") or hitung(d, {}); return teks(K).split("\n")
    p = rd(d, "project.json") or sys.exit("project.json belum ada: jalankan Serasa.sync"); E = p.get("elemen") or []; R = [(b["bab"], b["judul"], i) for b in (p.get("rab") or {}).get("bab") or [] for i in b.get("items", [])]
    baris = lambda b, i: f"[{b}] {i['uraian']} · {i['ruang'][:60]} · {ang(i['vol'])} {i['sat']} x {rp(i['harga'])} = {rp(i['jumlah'])}" + (" · ASUMSI" if i.get("asumsi") else "")
    el = lambda e: f"{e['kode']} · {e.get('tipe')} · {e.get('ruang')} · {'x'.join(ang(x) for x in e.get('dims') or [])} m · vol {ang(e.get('vol') or 0)} m3"
    dari = lambda t: [baris(b, i) for b, _, i in R if t and (str((i.get("src") or {}).get("tipe", "")) == t or (" " + str((i.get("src") or {}).get("detail", "")).replace("/", " ").replace(",", " ").replace(";", " ") + " ").find(f" {t} ") >= 0)]
    bt = {t["kode"]: t for t in (p.get("bbs") or {}).get("tipe") or [] if t.get("kode")}; rx = re.compile(re.escape(arg), re.I)
    if aksi == "kode":
        h = [e for e in E if e["kode"] == arg] or [e for e in E if rx.search(e["kode"])]; o = [el(e) for e in h]
        if len(h) == 1: t = h[0].get("tipe"); o += [f"tipe: {(p.get('tipe_terpakai') or {}).get(t, {}).get('nama', '')}"] + dari(t) + ([f"besi tipe ini: {ang(bt[t]['kg'])} kg"] if t in bt else [])
        return o or [f"{arg} tidak ada"]
    if aksi == "tipe":
        h = [e for e in E if e.get("tipe") == arg]; v = sum(e.get("vol") or 0 for e in h); return ([f"{arg} {(p.get('tipe_terpakai') or {}).get(arg, {}).get('nama', '')}: {len(h)} elemen, {ang(round(v, 3))} m3"] + dari(arg) + ([f"besi: {ang(bt[arg]['kg'])} kg"] if arg in bt else []) + [el(e) for e in h]) if h else [f"tipe {arg} tidak dipakai. Yang ada: " + ", ".join(sorted({str(e.get('tipe')) for e in E}))]
    if aksi == "ruang": return [el(e) for e in E if rx.search(str(e.get("ruang")))] + [baris(b, i) for b, _, i in R if rx.search(str(i.get("ruang")))] or [f"ruang {arg} tidak ada. Yang ada: " + ", ".join(sorted({str(e.get('ruang')) for e in E}))]
    if aksi == "rab":
        r = p.get("rab") or {}
        if not arg: return [f"total {rp(r.get('total'))} · {rp(r.get('per_m2'))}/m2"] + [f"{b['bab']} {b['judul']}: {rp(b['subtotal'])} ({len(b['items'])} baris)" for b in r.get("bab") or []]
        return [baris(b, i) for b, j, i in R if b == arg.upper()] or [baris(b, i) for b, j, i in R if rx.search(i["uraian"] + " " + str(i["ruang"]) + " " + str(i.get("spec")))] or ["tidak ada baris yang cocok"]
    if aksi == "harga":
        a = [i for _, _, i in R if i.get("src") and not i.get("asumsi")]; k = [i for _, _, i in R if i not in a]; t = p.get("tipe_tanpa_rab") or []; m = p.get("meta") or {}
        if not a: return ["Belum bisa dihitung: belum ada baris RAB yang volumenya dari model. Beri kode tipe, sync, lalu coba lagi."]
        ada = {str(e.get("disiplin") or "").upper()[:3] for e in E}; b = {}
        for x, j, i in R: b[f"{x} {j}"] = b.get(f"{x} {j}", 0) + (i["jumlah"] if i in a else 0)
        return [f"Perkiraan dari model rev {m.get('rev')}: {rp(sum(i['jumlah'] for i in a))}, cuma pekerjaan yang volumenya sudah terbaca dari model. Bukan RAB final."] + [f"  {n}: {rp(v)}" for n, v in b.items() if v] + ["Belum dihitung:"] + ([f"  disiplin yang belum dimodel: {', '.join(n for c, n in (('ARS', 'arsitektur'), ('STR', 'struktur'), ('MEP', 'MEP')) if c not in ada)}"] if {"ARS", "STR", "MEP"} - ada else []) + ([f"  {len(t)} tipe di model tanpa baris RAB: {', '.join(t[:12])}"] if t else []) + ([f"  {len(k)} baris yang volumenya diketik atau asumsi, senilai {rp(sum(i['jumlah'] for i in k))}: {', '.join(i['uraian'] for i in k[:6])}"] if k else []) + ([] if t or k or {"ARS", "STR", "MEP"} - ada else ["  tidak ada"])
    if aksi == "besi": b = p.get("bbs") or {}; return [f"total {ang(b.get('total_kg') or 0)} kg · di RAB {ang(b.get('rab_kg') or 0)} kg · selisih {ang(b.get('selisih_persen') or 0)}%"] + [" · ".join(f"{k} {ang(v)}" for k, v in x.items() if not isinstance(v, (list, dict))) for x in (b.get("rekap") or []) if isinstance(x, dict)] + [f"{t['kode']}: {ang(t.get('kg') or 0)} kg" for t in bt.values()]
    if aksi == "beda":
        f = (p.get("rab") or {}).get("diff") or {}; m = p.get("meta") or {}; return [f"rev {m.get('rev')}" + (f" oleh {m['oleh']}" if m.get("oleh") else "") + f" · {rp(f.get('total_lama'))} -> {rp(f.get('total_baru'))} ({rp((f.get('total_baru') or 0) - (f.get('total_lama') or 0))})"] + [f"{x['uraian']} · {x['ruang'][:50]} · {ang(x['vol_lama'])} -> {ang(x['vol_baru'])} {x['sat']} · {rp(x['selisih'])}" for x in f.get("pekerjaan") or []]
    if aksi == "bolong":
        m, q = p.get("meta") or {}, p.get("qa") or {}; o = ["AWAS " + x for x in m.get("peringatan") or []]; a = [(b, i) for b, _, i in R if i.get("asumsi")]; k = ((p.get("rab") or {}).get("diff") or {}).get("baris_ketik_perlu_cek") or []; dm = (q.get("dimensi") or {}).get("beda") or []
        if p.get("tipe_tanpa_rab"): o.append("tipe tanpa baris RAB: " + ", ".join(p["tipe_tanpa_rab"]))
        if p.get("tipe_tanpa_katalog"): o.append("tipe tidak ada di katalog: " + ", ".join(p["tipe_tanpa_katalog"]))
        if a: o.append(f"{len(a)} baris asumsi senilai {rp(sum(i['jumlah'] for _, i in a))}:"); o += [baris(b, i) for b, i in a]
        if k: o.append(f"{len(k)} baris volume ketikan yang perlu dicek karena ada elemen ganti tipe:"); o += [f"[{x[0]}] {x[1]} · {x[2][:60]} · {ang(x[3])} {x[4]}" for x in k]
        if dm: o.append(f"{len(dm)} elemen ukurannya beda dari tipenya: " + ", ".join(str(x.get("kode")) for x in dm[:12] if isinstance(x, dict)))
        if q.get("gate") and not q.get("lolos"): o.append(f"QA {q['gate']} belum lolos: {q.get('tanpa_kode_n') or 0} tanpa kode, {len(q.get('bentrok') or [])} bentrok, {len(q.get('ngambang') or [])} batang ngambang")
        return o or ["tidak ada yang bolong"]
    if aksi == "cari": return [el(e) for e in E if rx.search(" ".join(str(e.get(k)) for k in ("kode", "tipe", "nama", "ruang")))] + [baris(b, i) for b, _, i in R if rx.search(i["uraian"] + " " + str(i["ruang"]) + " " + str(i.get("spec")) + " " + str(i.get("catatan")))] or ["tidak ketemu"]
    sys.exit(__doc__)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("data"); a.add_argument("aksi", nargs="?", default="ringkas"); a.add_argument("arg", nargs="*"); a.add_argument("--maks", type=int, default=40); o = a.parse_args()
    b = jawab(o.data, o.aksi, " ".join(o.arg)); print("\n".join(b[:o.maks]) + (f"\n... {len(b) - o.maks} baris lagi" if len(b) > o.maks else ""))
