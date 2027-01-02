#!/usr/bin/env python3
"""kartu.py: kartu proyek, satu halaman kecil yang dibaca AI dan dashboard sebelum membuka data lain.

  kartu.py <folder _serasa>                           susun ulang kartu.json dari project.json dan data modul
  kartu.py <folder _serasa> --isi pj.struktur="Budi"  catat isian orang (penanggung jawab, target, lokasi, keputusan)
  kartu.py <folder _serasa> --modul env --status selesai --ket "OTTV 13,8"

Kartu dijaga di bawah 4 KB. Angka selalu diambil dari data modul, yang diketik orang cuma bagian `proyek`, `pj`, `keputusan`,
dan `tanya`. Penanggung jawab tiap proyek beda, jadi yang kosong muncul di `tanya` dan wajib ditanyakan waktu proyek dibuka.
"""
import argparse, datetime, json, os, sys

MAKS = 4096
PJ = [("arsitek", "Siapa arsitek proyek ini?"), ("struktur", "Siapa penanggung jawab struktur yang namanya masuk kop?"), ("rab", "Siapa yang pegang RAB?"), ("mep", "Siapa yang pegang MEP?"), ("gambar", "Siapa yang pegang gambar kerja?"), ("lapangan", "Siapa site manager atau pengawasnya?")]
MODUL = ("model", "rab", "struktur", "env", "gambar", "bentrok", "konstruksi")
ANGKA = {"target", "luas", "per_m2"}  # isian lain tetap teks: kode "0084" tidak boleh jadi 84.0
skrg = lambda: datetime.datetime.now().astimezone().isoformat(timespec="minutes")


def rd(d, n, x=None):
    try: return json.load(open(os.path.join(d, n), encoding="utf-8"))
    except (OSError, ValueError): return x


def hitung(d, K):
    """angka modul dari file data yang ada; modul tanpa file tetap 'belum'"""
    p = rd(d, "project.json"); M = K.setdefault("modul", {}); out = {}
    if p:
        m, r, b, q = p.get("meta", {}), p.get("rab") or {}, p.get("bbs") or {}, p.get("qa") or {}
        K["proyek"] = {**{k: m.get(v) for k, v in (("nama", "proyek"), ("kode", "kode"), ("tier", "tier"), ("gerbang", "gerbang")) if m.get(v)}, **K.get("proyek", {}), **({"gerbang": m["gerbang"]} if m.get("gerbang") else {})}
        out["model"] = dict(status="ada", file=m.get("file"), rev=m.get("rev"), oleh=m.get("oleh") or None, sync=m.get("sync"), elemen=len(p.get("elemen") or []))
        if r.get("total"):
            it = [i for x in r.get("bab") or [] for i in x.get("items", [])]; out["rab"] = dict(status="lengkap" if m.get("lengkap", True) and not any(i.get("asumsi") for i in it) else "perlu dicek", total=r["total"], per_m2=r.get("per_m2"), baris=len(it), asumsi=sum(bool(i.get("asumsi")) for i in it), besi_kg=b.get("total_kg"))
        if m.get("peringatan"): out["model"]["awas"] = [str(x)[:140] for x in m["peringatan"][:3]]
        if q.get("gate"): out["model"]["qa"] = f"{q['gate']} {'lolos' if q.get('lolos') else 'belum lolos'}"
        if isinstance(q.get("bentrok"), list): out["bentrok"] = dict(status="ada", jumlah=len(q["bentrok"]))
        if p.get("keputusan") and not K.get("keputusan"): K["keputusan"] = [str(x if isinstance(x, str) else x.get("isi") or x)[:160] for x in p["keputusan"][-5:]]
    for n, f, ambil in (("env", "env.json", lambda j: dict(ruang=len(j.get("rooms") or j.get("ruang") or []))), ("struktur", "struktur.json", lambda j: dict(batang=len(j.get("batang") or []), terpakai=j.get("maks"))),
                        ("gambar", "gambar.json", lambda j: dict(lembar=len(j.get("lembar") or []))), ("konstruksi", "konstruksi.json", lambda j: dict(tahap=len(j.get("tahap") or []))), ("bentrok", "bentrok.json", lambda j: dict(jumlah=len(j.get("bentrok") or []) if isinstance(j, dict) else len(j)))):
        j = rd(d, f) or rd(d, os.path.join("viewport", f))
        if j: out[n] = {"status": "ada", **{k: v for k, v in ambil(j).items() if v}}
    for n in MODUL:
        lama = M.get(n) or {}; M[n] = {**({"status": "belum"} if n not in out else out[n]), **{k: lama[k] for k in ("ket", "kunci") if lama.get(k)}}
        if lama.get("manual"): M[n].update(status=lama["status"], manual=True)
    t = (rd(d, "tahapan.json") or {}).get("ringkas")
    if t: K["tahap"] = f"{t['tahap']} {t['nama']} · {t['lulus']}/{t['butir']} butir lulus" if t.get("tahap") else "7 tahap perencanaan lulus"
    return K


def susun(d, isi=(), modul=None, status=None, ket=None):
    K = rd(d, "kartu.json") or {"versi": 1}; K.setdefault("pj", {})
    for x in isi:
        k, v = x.split("=", 1); a = k.split("."); v = v.strip().strip('"')
        if a[0] in ("keputusan", "tanya"): K.setdefault(a[0], []).append(v)
        elif len(a) == 2: K.setdefault(a[0], {})[a[1]] = float(v) if a[1] in ANGKA and v.replace(".", "", 1).isdigit() else v
        else: sys.exit(f"isian {k} tidak dikenal. Contoh: pj.arsitek, proyek.target, proyek.lokasi, keputusan")
    if modul:
        if modul not in MODUL: sys.exit(f"modul {modul} tidak dikenal: {', '.join(MODUL)}")
        m = K.setdefault("modul", {}).setdefault(modul, {})
        if status: m.update(status=status, manual=True)
        if ket: m["ket"] = ket[:160]
    hitung(d, K); K["tanya"] = [t for k, t in PJ if not K["pj"].get(k)] + [t for t in K.get("tanya", []) if t not in dict(PJ).values()]
    if not K.get("proyek", {}).get("target"): K["tanya"].append("Berapa target biaya fisiknya?") if "Berapa target biaya fisiknya?" not in K["tanya"] else None
    else: K["tanya"] = [t for t in K["tanya"] if t != "Berapa target biaya fisiknya?"]
    K["keputusan"] = K.get("keputusan", [])[-8:]; K["diubah"] = skrg()
    while len(json.dumps(K, ensure_ascii=False).encode()) > MAKS and K["keputusan"]: K["keputusan"].pop(0)
    t = os.path.join(d, "kartu.json.tmp"); json.dump(K, open(t, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(t, os.path.join(d, "kartu.json")); return K


def teks(K):
    p = K.get("proyek", {}); rp = lambda v: "Rp" + f"{int(v):,}".replace(",", "."); o = [f"{p.get('kode', '-')} {p.get('nama', '-')} · tier {p.get('tier', '?')} · gerbang {p.get('gerbang', '?')}" + (f" · target {rp(p['target'])}" if p.get("target") else "") + (f" · {p['lokasi']}" if p.get("lokasi") else "")]
    o.append("PJ: " + (", ".join(f"{k} {v}" for k, v in K.get("pj", {}).items() if v) or "belum diisi"))
    if K.get("tahap"): o.append("Tahap: " + K["tahap"])
    for n, m in K.get("modul", {}).items(): o.append(f"{n}: {m.get('status')}" + "".join(f" · {k} {rp(v) if k in ('total', 'per_m2') else v}" for k, v in m.items() if k not in ("status", "manual", "awas") and v not in (None, "", 0)) + "".join(f"\n  AWAS {a}" for a in m.get("awas", [])))
    if K.get("keputusan"): o.append("Keputusan: " + "; ".join(K["keputusan"]))
    if K.get("tanya"): o.append("Tanyakan: " + " ".join(K["tanya"]))
    return "\n".join(o)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("data"); a.add_argument("--isi", action="append", default=[]); a.add_argument("--modul"); a.add_argument("--status"); a.add_argument("--ket"); o = a.parse_args()
    print(teks(susun(o.data, o.isi, o.modul, o.status, o.ket)))
