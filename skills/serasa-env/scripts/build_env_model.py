"""build_env_model.py - model analisis serasa-env dari ekspor SketchUp (format 4) + klasifikasi.

Masukan (folder <proyek>/_serasa_env):
  <nama>_model3d.json       ekspor SerasaRAB format 4 (seluruh model)
  env_classes_auto.json     hasil scripts/classify.py
  env_overrides.json        koreksi user / agen {eid: {cls, porosity, operable, construction}}  (opsional)
Keluaran:
  env_model3d.json          format 4, HANYA elemen bangunan; satu objek per elemen (modul berulang = satu objek per kluster).
                            tag muka "K|<kelas>|<keyakinan>|<eid>" -> viewport mewarnai per kelas.
  env_elements.json         daftar elemen untuk viewport & mesin analisis.
Pemakaian: python3 build_env_model.py <folder _serasa_env> [--export <nama>_model3d.json]
"""
import json, os, sys, collections

IGNORE = {"abaikan"}


def load(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except FileNotFoundError:
        return default


def main(folder, export_name=None):
    cfg = load(os.path.join(folder, "env_project.json"), {}) or {}
    export_name = export_name or cfg.get("export") or next(f for f in os.listdir(folder) if f.endswith("_model3d.json") and not f.startswith("env_"))
    src = load(os.path.join(folder, export_name))
    auto = load(os.path.join(folder, "env_classes_auto.json"))
    ov = load(os.path.join(folder, "env_overrides.json"), {}) or {}
    objs = {o["pid"]: o for o in src["objects"]}
    defs = src["defs"]
    els = auto["elements"]
    clusters = {c["id"]: c for c in auto.get("clusters", [])}

    # elemen akhir: per leaf, kecuali anggota kluster -> satu elemen "C<id>"
    groups = collections.OrderedDict()
    for e in els:
        eid = f"C{e['cluster']}" if "cluster" in e else e["id"]
        groups.setdefault(eid, []).append(e)

    tagsets, ts_idx = [""], {"": 0}
    out_objs, elements = [], []
    for eid, members in groups.items():
        e0 = members[0]
        o = ov.get(eid, {})
        cls = o.get("cls") or e0["cls"]
        conf = "user" if o.get("cls") else e0["conf"]
        if cls in IGNORE:
            continue
        leaves = []
        for e in members:
            r, li = e["id"].split(":")
            di, m, inh = objs[int(r)]["leaves"][int(li)]
            leaves.append([di, m, inh])
        nfaces = sum(len(defs[l[0]]["f"]) for l in leaves)
        ts = f"K|{cls}|{conf}|{eid}"
        if ts not in ts_idx:
            ts_idx[ts] = len(tagsets); tagsets.append(ts)
        bb = [min(e["bb"][k] for e in members) for k in range(3)] + [max(e["bb"][k] for e in members) for k in range(3, 6)]
        A = round(sum(e["A"] for e in members), 2); GA = round(sum(e["GA"] for e in members), 2)
        name = e0["name"] if len(members) == 1 else f"{e0['name']} ×{len(members)}"
        out_objs.append({"pid": eid, "name": name, "layer": "/".join(e0["tags"]), "bbox": bb, "leaves": leaves, "ft": [[ts_idx[ts], nfaces]]})
        el = {"eid": eid, "cls": cls, "auto_cls": e0["cls"], "conf": conf, "why": e0.get("why", ""), "name": name, "path": e0["path"],
              "epid": [e["epid"] for e in members][:50], "n": len(members), "bb": bb,
              "dims": [round((bb[k + 3] - bb[k]) / 1000, 3) for k in range(3)], "A": A, "GA": GA}
        if eid.startswith("C"):
            c = clusters.get(int(eid[1:]), {})
            el["porosity"] = c.get("porosity")
        for k in ("porosity", "operable", "construction", "note"):
            if k in o:
                el[k] = o[k]
        elements.append(el)

    out = {k: src[k] for k in ("format", "plugin", "model", "exported", "revision", "materials", "defs") if k in src}
    out.update({"tagsets": tagsets, "objects": out_objs, "rooms": [], "bands": [], "angle": 0, "levels": auto.get("levels", [])})
    # buang definisi yang tidak dipakai lagi (model jauh lebih ringan)
    used = sorted({l[0] for o in out_objs for l in o["leaves"]})
    remap = {d: i for i, d in enumerate(used)}
    out["defs"] = [defs[d] for d in used]
    for o in out_objs:
        o["leaves"] = [[remap[l[0]], l[1], l[2]] for l in o["leaves"]]
    tris = sum(len(d["t"]) // 3 for d in out["defs"])
    out["stats"] = {"objects": len(out_objs), "defs": len(used), "tris_defs": tris}
    tmp = os.path.join(folder, "env_model3d.json.tmp")
    json.dump(out, open(tmp, "w"), separators=(",", ":")); os.replace(tmp, os.path.join(folder, "env_model3d.json"))
    json.dump({"levels": auto.get("levels", []), "elements": elements}, open(os.path.join(folder, "env_elements.json"), "w"), ensure_ascii=False)
    c = collections.Counter(e["cls"] for e in elements)
    print(f"ok {len(elements)} elemen, {len(used)} definisi, {tris} segitiga definisi | " + ", ".join(f"{k} {v}" for k, v in c.most_common()))


if __name__ == "__main__":
    a = sys.argv[1:]
    ex = a[a.index("--export") + 1] if "--export" in a else None
    main(os.path.expanduser(a[0]), ex)
