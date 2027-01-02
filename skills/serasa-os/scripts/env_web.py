#!/usr/bin/env python3
"""env_web.py: ubah hasil Serasa Env jadi env.json yang dibaca viewport dan halaman klien.

  env_web.py <folder _serasa> [--env <folder _serasa_env>]

Masuk : <proyek>/_serasa_env/env_project.json dan results/*.json (ditulis viewport Serasa Env waktu tiap tab dihitung)
Keluar: <folder _serasa>/env.json

Isinya cuma yang benar-benar tersimpan. Tab yang belum dihitung tidak ditulis, jadi di web tampil "belum dihitung",
bukan angka nol. Denah warna per titik dan panah angin tidak disimpan Serasa Env; di web diganti angka per ruang.
"""
import argparse, json, os, sys


def baca(f):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return None


def susun(d):
    cfg = baca(os.path.join(d, "env_project.json")) or {}
    R = {t: baca(os.path.join(d, "results", t + ".json")) or {} for t in ("rooms", "thermal", "daylight", "wind", "energy", "surface")}
    if cfg.get("lat") is None or cfg.get("lon") is None:
        raise SystemExit("lokasi (lat, lon) belum diisi di env_project.json. Tanya PA lokasinya, lalu tools.py init --lat --lon --north")
    ruang = {}
    for r in R["rooms"].get("rooms") or []:
        ruang[r["id"]] = dict(id=r["id"], n=r.get("name"), lv=int(r.get("lantai") or 1) - 1, a=r.get("luas_m2"),
                              z=round((r.get("ffl_m") or 0) * 100, 1), c=[round(v / 10, 1) for v in r["pusat_mm"]])
    asing = set()
    def isi(tab, f):
        for x in R[tab].get("rooms") or []:
            if x.get("id") in ruang: ruang[x["id"]].update(f(x))
            else: asing.add(x.get("ruang") or x.get("id"))
    isi("thermal", lambda x: dict(p=x["per_jam"], max=x["maks"], ph=x["jam_maks"], unc=x["jam_tidak_nyaman"], kaca=x.get("kaca_m2")))
    isi("daylight", lambda x: dict(df=x["df_rata"], dfmin=x["df_min"], ok=x["persen_area_memenuhi"] / 100))
    isi("wind", lambda x: dict(ach=x["ach"], silang=bool(x["ventilasi_silang"]), buka=x["bukaan_efektif_m2"], v=x["v_rata_ms"]))
    # ffl_m di hasil Serasa Env relatif ke titik asal model analisis; level terendah disamakan ke level_mm kalau ada
    lv = (baca(os.path.join(d, "env_elements.json")) or {}).get("levels") or []
    for r in ruang.values():
        if r["lv"] < len(lv): r["z"] = round(lv[r["lv"]] / 10, 1)
    out = dict(ringkas=True, meta=dict(lat=cfg["lat"], lon=cfg["lon"], tz=cfg.get("tz", 7), north=cfg.get("north", 90)), ruang=list(ruang.values()))
    if not cfg.get("north_ok", False):
        out["meta"].update(sementara=True, catatan="Arah utara belum dikonfirmasi PA, jadi hasil matahari dan panas masih sementara.")
    ada = lambda t: any(x.get("id") in ruang for x in R[t].get("rooms") or [])
    if ada("thermal"): out.update(batas=R["thermal"]["limit_c"], hari=R["thermal"].get("day"))
    if ada("daylight"): out["target_lux"] = R["daylight"].get("target_lux")
    if ada("wind"): out["angin"] = dict(deg=R["wind"]["angin_dari_deg"], v10=R["wind"]["v10"], lv=[])
    if R["energy"].get("ottv") is not None:
        out["energi"] = {k: R["energy"][k] for k in ("ottv", "rttv", "batas", "orientasi", "kwh_ac", "kwh_lampu", "kwh_lain", "kwh_total", "ike", "tarif", "setpoint")}
    if R["surface"].get("rows"):
        out["baris"] = [dict(k=x["permukaan"], kons=x["konstruksi"], a=x["luas"], so=x["per_jam_luar"], simax=x["puncak_dalam"]) for x in R["surface"]["rows"]]
    return out, sorted(str(a) for a in asing)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("data"); a.add_argument("--env"); o = a.parse_args()
    d = os.path.abspath(o.data); e = o.env or os.path.join(os.path.dirname(d), "_serasa_env")
    if not os.path.isdir(os.path.join(e, "results")): sys.exit(f"hasil Serasa Env belum ada di {e}. Buka viewport Env dan hitung tab-nya dulu.")
    j, asing = susun(e)
    json.dump(j, open(os.path.join(d, "env.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    tab = [n for n, ok in (("ruang", "batas" in j), ("cahaya", "target_lux" in j), ("angin", "angin" in j), ("energi", "energi" in j), ("permukaan", "baris" in j)) if ok]
    print(f"env.json: {len(j['ruang'])} ruang, tab terisi: {', '.join(tab) or 'matahari saja'}")
    kurang = [n for n in ("ruang", "cahaya", "angin", "energi", "permukaan") if n not in tab]
    if kurang: print("belum dihitung:", ", ".join(kurang))
    if asing: print("AWAS, hasil lama untuk ruang yang sudah tidak ada, hitung ulang tab-nya:", ", ".join(asing))


if __name__ == "__main__":
    main()
