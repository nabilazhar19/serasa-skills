"""Pemeriksaan offline FRS dari register terukur. Tidak membuka SKP atau menulis Sheet."""
import argparse
import json
from math import isfinite, dist
from pathlib import Path

PARTS = (("bekisting", "Bekisting", "m²"), ("ulir", "Besi ulir", "kg"),
         ("polos", "Besi polos", "kg"), ("beton", "Beton saja", "m³"))


def number(x, positive=False):
    if type(x) not in (float, int) or not isfinite(x) or x < 0 or (positive and not x):
        raise ValueError(f"Angka tidak sah: {x!r}")
    return x


def count(x):
    if type(x) is not int or x < 1:
        raise ValueError("Jumlah harus bilangan bulat positif")
    return x


def unique(rows):
    result = {}
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key.strip() or key in result:
            raise ValueError(f"ID kosong atau ganda: {key}")
        result[key] = row
    return result


def power(loads):
    houses = {}
    for key, item in unique(loads).items():
        if not item.get("source") or not item.get("house"):
            raise ValueError(f"{key}: lengkapi sumber dan rumah")
        group = houses.setdefault(item["house"], {"loads_va": {}, "missing": [], "estimated": False})
        n = count(item["qty"])
        if item.get("va") is not None:
            va = number(item["va"], True)
        elif item.get("w") is not None and item.get("pf") is not None:
            pf = number(item["pf"], True)
            if pf > 1:
                raise ValueError(f"{key}: faktor daya melebihi satu")
            va = number(item["w"], True) / pf
        else:
            group["missing"].append(key)
            continue
        group["loads_va"][key] = n * va
        group["estimated"] |= bool(item.get("estimated"))
    for group in houses.values():
        total = sum(group["loads_va"].values())
        group["known_va"] = total
        group["demand_va"] = None if group["missing"] else round(total * 0.65, 6)
    return houses


def well(points):
    choices = {}
    sources = None
    for key, item in unique(points).items():
        if item["feasible"] is not True:
            continue
        distances = item["distances_m"]
        if not distances or (sources is not None and set(distances) != sources):
            raise ValueError("Ukur semua kandidat ke daftar sumber pencemar yang sama")
        sources = set(distances)
        choices[key] = min(number(d) for d in distances.values())
    if not choices:
        return {"candidate": None, "status": "perlu kandidat layak"}
    best = max(choices, key=choices.get)
    return {"candidate": best, "minimum_m": choices[best], "compared_m": choices,
            "status": "target jarak tercapai" if choices[best] >= 10 else
                      "kurang dari 10 m, alternatif skematik perlu verifikasi sanitasi"}


def portal(member):
    """Dimensi daftar StrFast.check v2, mm. Kontak ujung balok sudah dikurangi."""
    points = member["xy"]
    if len(points) != 4 or any(len(p) != 2 for p in points):
        raise ValueError("Pakai hasil check portal StrFast v2")
    a, b = [number(dist(points[i], points[i+1]), True)/1000 for i in range(2)]
    h = number(member["z"][1]-member["z"][0], True)/1000
    if member.get("supports"):
        if abs(a*1000-member["clear_mm"]) > 1e-4:
            raise ValueError("Panjang bersih balok tidak cocok dengan StrFast")
        contact = a * (2*h+b)  # dua sisi, satu alas
    else:
        contact = 2*(a+b)*h  # empat sisi kolom
    return a*b*h, contact


def steel(rows, net):
    if rows is None:
        return None, False
    if isinstance(rows, dict):
        if not rows.get("source") or net is None:
            raise ValueError("Koefisien besi perlu sumber dan volume neto")
        return number(rows["kg_m3"], True)*net, True
    if not isinstance(rows, list):
        raise ValueError("Gunakan daftar batang atau koefisien kg_m3")
    return sum(count(r["qty"])*number(r["cut_m"], True)*number(r["kg_m"], True)
               for r in rows), False


def concrete(items, report=None):
    regs = unique(items)
    members = unique(report["placement"]) if report is not None else {}
    if report is not None and (not members or len(members) != report.get("elements", len(members))):
        raise ValueError("Daftar elemen StrFast kosong atau tidak lengkap")
    if members.keys() - regs.keys():
        raise ValueError("Belum ada rincian elemen StrFast: " + ", ".join(sorted(members.keys()-regs.keys())))
    out = []
    for key, r in regs.items():
        if not r.get("source") or r["basis"] not in ("DED","StrFast"):
            raise ValueError(f"{key}: cek dasar ukur")
        schematic = r["basis"] == "StrFast"
        if key in members:
            if not schematic or any(k in r for k in ("gross_m3","faces_m2")):
                raise ValueError(f"{key}: dua sumber volume")
            gross, faces = portal(members[key])
        else:
            gross, faces = r.get("gross_m3"), r.get("faces_m2")
        net = None if gross is None else number(number(gross, True)-number(r["overlap_m3"]), True)
        area = None if faces is None else number(number(faces)-number(r["excluded_m2"]))
        amounts = {"beton": (net, False), "bekisting": (area, False)}
        for name in ("ulir","polos"):
            amounts[name] = steel(r.get(name), net)
        detail = []
        for name, label, unit in PARTS:
            value, ratio = amounts[name]
            if value == 0 and not r.get("none", {}).get(name):
                raise ValueError(f"{key}: jelaskan mengapa {label} tidak diperlukan")
            detail.append({"uraian": label, "sat": unit, "vol": None if value is None else round(value, 8),
                           "estimated": value is not None and value > 0 and (schematic or ratio or name in r.get("estimates",[])),
                           "status": "pending" if value is None else r["none"][name] if not value else "terhitung"})
        out.append({"id":key, "source":r["source"], "basis":r["basis"], "parts":detail})
    return out


def review(data, report=None):
    result = {}
    if "loads" in data:
        result["power"] = power(data["loads"])
    if "wells" in data:
        result["well"] = well(data["wells"])
    if "earth" in data:
        earth = data["earth"]
        if not earth.get("topography") and not earth.get("datum"):
            result["ask"] = "Titik fisik mana yang jadi ±0,00 tanah eksisting dan berapa beda tingginya terhadap ±0,00 lantai rencana?"
    if "functional" in data:
        result["uncovered"] = [k for k,v in unique(data["functional"]).items()
                               if not (v.get("rab_row") or v.get("included_in") or v.get("excluded_by_user"))]
    if "structure" in data or report is not None:
        result["structure"] = concrete(data.get("structure",[]), report)
    if report is not None:
        result["strfast"] = {k: report[k] for k in ("project", "scope", "revision", "status") if k in report}
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("register", type=Path)
    cli.add_argument("--strfast", type=Path, help="Laporan JSON hasil check StrFast v2")
    args = cli.parse_args()
    try:
        data = json.loads(args.register.read_text(encoding="utf-8"))
        report = json.loads(args.strfast.read_text(encoding="utf-8")) if args.strfast else None
        print(json.dumps(review(data,report), ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        cli.error(str(e))
