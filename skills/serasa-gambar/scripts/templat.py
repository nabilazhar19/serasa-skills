#!/usr/bin/env python3
"""templat.py: bikin dan rawat template gambar kerja Serasa (DXF A3).

  templat.py bikin                         template dari standar.json + aset -> templat/serasa-a3.dxf
  templat.py periksa <file.dxf>            cek layer, gaya teks, gaya ukuran, dan blok wajib
  templat.py pasang <file.dxf>             pakai file hasil edit di AutoCAD sebagai template baru (versi lama disimpan)
  templat.py aset <file.dxf> --nama BLOK   simpan isi file sebagai blok di pustaka aset/

Template boleh diedit bebas di AutoCAD: kop, simbol, warna layer, gaya ukuran. Yang tidak boleh hilang cuma nama blok dan
nama atributnya, karena itu yang diisi skrip. `periksa` menyebut apa yang kurang.
"""
import argparse, datetime, json, os, shutil, sys
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

SINI = os.path.dirname(os.path.abspath(__file__)); AKAR = os.path.dirname(SINI)
TPL = os.path.join(AKAR, "templat", "serasa-a3.dxf"); STD = os.path.join(AKAR, "templat", "standar.json"); ASET = os.path.join(AKAR, "aset")
WAJIB = {"SRS_KOP_A3": ["PROYEK1", "PROYEK2", "PEMILIK", "KONSULTAN1", "KONSULTAN2", "ARSITEK", "STRUKTUR", "KONTRAKTOR", "JUDUL", "JUDUL2", "SKALA", "UNTUK", "KODE", "NOMOR", "TGL", "REV"],
         "SRS_AS": ["NO"], **{f"SRS_{a}_{b}": ["NO", "LEMBAR"] for a in ("POTONGAN", "TAMPAK") for b in ("ATAS", "BAWAH", "KIRI", "KANAN")}, "SRS_BUKAAN": ["KODE"], "SRS_PEIL": ["NAMA", "FFL"], "SRS_LEVEL": ["PEIL", "NAMA"],
         "SRS_JUDUL": ["JUDUL", "SKALA"], "SRS_TIPE": ["KODE"], "SRS_UTARA": [], **{f"SRS_DINDING_{b}": ["KODE"] for b in ("ATAS", "BAWAH", "KIRI", "KANAN")}, "SRS_LANTAI": ["KODE"], "SRS_PLAFON": ["KODE"], "SRS_ATAP": ["KODE"],
         "SRS_FFL": ["PEIL"], "SRS_CH": ["PEIL"], "SRS_PEIL_GARIS": ["NAMA", "PEIL"], "SRS_BEDA": ["NILAI"], "SRS_FD": [], "SRS_MIRING": ["NILAI"], "SRS_DETAIL": ["NO", "LEMBAR"], "SRS_NAIK": ["TEKS"], "SRS_SP": []}


def std():
    return json.load(open(STD, encoding="utf-8"))


def teks(b, s, x, y, h, al=TA.LEFT, **k):
    e = b.add_text(s, height=h, dxfattribs={"layer": k.pop("layer", "0"), "style": "SERASA", **k}); e.set_placement((x, y), align=al); return e


def att(b, tag, x, y, h, al=TA.MIDDLE_CENTER, bawaan="", layer="K - Isi", **k):
    e = b.add_attdef(tag, dxfattribs={"height": h, "style": "SERASA", "layer": layer, "prompt": tag, **k}); e.dxf.text = bawaan; e.set_placement((x, y), align=al); return e


def bikin(keluar=TPL):
    S = std(); d = ezdxf.new("R2018", setup=["linetypes"]); d.units = 4; d.header["$MEASUREMENT"] = 1; d.header["$LTSCALE"] = 1; d.header["$PSLTSCALE"] = 0; d.header["$LWDISPLAY"] = 1
    d.styles.new("SERASA", dxfattribs={"font": S["font"]["utama"]}); d.styles.new("SERASA TEBAL", dxfattribs={"font": S["font"].get("tebal", "ARIALNB.TTF")}); d.set_wipeout_variables(frame=0); d.styles.new("SIMPLEX", dxfattribs={"font": "simplex.shx"})
    for n, p in (("SRS_AS", [12.0, 8.0, -1.6, 0.8, -1.6]), ("SRS_PUTUS", [3.2, 2.0, -1.2]), ("SRS_SAMAR", [1.6, 0.9, -0.7])):
        d.linetypes.add(n, p, description=n)
    for n, (w, lw, k) in S["layer"].items():
        l = d.layers.new(n, dxfattribs={"color": w, "lineweight": int(lw * 100) if lw else 0}); l.description = k
        if n == "N - Wipeout": l.dxf.plot = 1
    d.layers.get("N - Grid").dxf.linetype = "SRS_AS"
    for s in S["skala"]:
        x = d.dimstyles.new(f"SRS-{s}"); t = S["teks_mm"]["dimensi"]
        x.dxf.dimscale = s; x.dxf.dimtxt = t; x.dxf.dimtsz = 1.1; x.dxf.dimasz = 1.1; x.dxf.dimexe = 1.2; x.dxf.dimexo = 1.5; x.dxf.dimdle = 1.2; x.dxf.dimgap = 0.7; x.dxf.dimtad = 1; x.dxf.dimtih = 0; x.dxf.dimtoh = 0; x.dxf.dimdec = 0; x.dxf.dimrnd = 1; x.dxf.dimlfac = 1; x.dxf.dimtxsty = "SERASA"; x.dxf.dimclrd = 256; x.dxf.dimclre = 256; x.dxf.dimclrt = 256; x.dxf.dimtmove = 2; x.dxf.dimtfill = 1
    # ---------------- logo
    b = d.blocks.new("SRS_LOGO"); lg = json.load(open(os.path.join(ASET, "logo-serasa.json")))
    for p in lg["bagian"]:
        h = b.add_hatch(dxfattribs={"layer": "0"}); h.set_solid_fill(rgb=tuple(p["warna"]))
        for i, c in enumerate(p["cincin"]): h.paths.add_polyline_path(c, is_closed=True, flags=1 if i == 0 else 16)
    # ---------------- kop A3
    b = d.blocks.new("SRS_KOP_A3"); x0, y0, x1, y1 = S["kertas"]["bingkai"]; kx = S["kertas"]["kop_x"]; G = lambda p, q, t=1: b.add_line(p, q, dxfattribs={"layer": "K - Kop" if t else "K - Isi"})
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)), ((kx, y0), (kx, y1))): G(p, q)
    for y in (206.8, 175.0, 158.0, 144.2, 102.9, 91.7, 78.5, 50.4, 32.3, 19.6): G((kx, y), (x1, y))
    for y in (203.6, 200.5, 197.3, 194.1, 190.9, 187.7, 184.5, 181.4): G((kx, y), (x1, y), 0)
    for x in (394.5, 405.9): G((x, 175.0), (x, 206.8), 0)
    for y in (29.2, 26.0, 22.8): G((397.7, y), (x1, y), 0)
    G((397.7, 32.3), (397.7, 19.6), 0); G((401.9, 32.3), (401.9, 19.6), 0); G((387.8, 19.6), (387.8, y0), 0); G((400.9, 19.6), (400.9, y0), 0); G((kx, 16.4), (x1, 16.4), 0); G((kx, 9.5), (387.8, 9.5), 0); G((400.9, 9.5), (x1, 9.5), 0)
    for s, x, y in (("CATATAN :", kx + 1.9, 287.4), ("PROYEK :", kx + 1.9, 172.2), ("PEMILIK :", kx + 1.9, 155.2), ("KONSULTAN :", kx + 1.9, 141.4), ("ARSITEK :", kx + 1.9, 100.1), ("STRUKTUR :", kx + 1.9, 88.9), ("KONTRAKTOR :", kx + 1.9, 75.7), ("JUDUL GAMBAR :", kx + 1.9, 47.6), ("SKALA", kx + 1.9, 29.6)): teks(b, s, x, y, 1.6, layer="K - Isi")
    for s, x, y in (("PERBAIKAN", 382.4, 178.2), ("TGL", 400.2, 178.2), ("PARAF", 409.7, 178.2)): teks(b, s, x, y, 1.5, TA.MIDDLE_CENTER, layer="K - Isi")
    for y in (30.75, 27.6, 24.4, 21.2): teks(b, "TGL", 399.8, y, 1.2, TA.MIDDLE_CENTER, layer="K - Isi")
    for s, x in (("DIKELUARKAN UNTUK", 379.0), ("KODE GAMBAR", 394.3), ("NO. GAMBAR", 407.2)): teks(b, s, x, 18.0, 1.2, TA.MIDDLE_CENTER, layer="K - Isi")
    cx = (kx + x1) / 2
    att(b, "PROYEK1", cx, 168.0, 2.9); att(b, "PROYEK2", cx, 163.3, 2.9); att(b, "PEMILIK", cx, 149.8, 2.6); att(b, "KONSULTAN1", cx, 125.5, 2.5); att(b, "KONSULTAN2", cx, 121.3, 2.5); att(b, "ARSITEK", cx, 95.8, 2.3); att(b, "STRUKTUR", cx, 83.6, 2.3); att(b, "KONTRAKTOR", cx, 64.0, 2.3)
    att(b, "JUDUL", cx, 42.4, 3.0); att(b, "JUDUL2", cx, 37.7, 3.0); att(b, "SKALA", 384.0, 25.6, 2.4); att(b, "UNTUK", 379.0, 13.0, 1.6); att(b, "KODE", 394.3, 11.4, 2.1); att(b, "NOMOR", 407.2, 13.0, 2.1); att(b, "TGL", 379.0, 8.0, 1.4); att(b, "REV", 407.2, 8.0, 1.6)
    for i in range(4):
        for t, x in (("KET", kx + 1.5), ("TGL", 395.5)): att(b, f"R{i+1}_{t}", x, 182.95 + i * 3.15, 1.5, TA.MIDDLE_LEFT)
    for i in range(18): att(b, f"CAT{i+1}", kx + 1.9, 283.2 - i * 3.35, 1.45, TA.LEFT)
    # ---------------- simbol, digambar dalam mm kertas. Bentuknya mengikuti SGK Scrapbook. Tiap simbol punya penutup (wipeout),
    # jadi garis gambar di belakangnya tidak menembus hurufnya.
    import math
    N, T = {"layer": "N - Notasi"}, "N - Text"; bulat = lambda r, n=32: [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    def tutup(b, p): b.add_wipeout(p).dxf.layer = "N - Wipeout"
    def isi(b, p): h = b.add_hatch(dxfattribs=N); h.set_solid_fill(); h.paths.add_polyline_path(p, is_closed=True)
    def baru(n, p=None):
        b = d.blocks.new(n)
        if p: tutup(b, p)
        return b
    tebal = {"style": "SERASA TEBAL"}
    b = baru("SRS_AS", bulat(4.6)); b.add_circle((0, 0), 4.6, dxfattribs=N); att(b, "NO", 0, 0, S["teks_mm"]["as"], layer=T)
    for n in ("SRS_POTONGAN", "SRS_TAMPAK"):                  # empat arah, huruf dan nomor lembarnya selalu tegak
        for nm, sd in (("_ATAS", 0), ("_KIRI", 90), ("_BAWAH", 180), ("_KANAN", 270)):
            r, c, q = 5.95, math.cos(math.radians(sd)), math.sin(math.radians(sd)); R = lambda p: (p[0] * c - p[1] * q, p[0] * q + p[1] * c); b = baru(n + nm, bulat(4.2)); sayap = [(-r, 0), (0, r), (r, 0)]; tutup(b, [R(p) for p in sayap])
            isi(b, [R(p) for p in sayap + [(4.2 * math.cos(math.radians(w)), 4.2 * math.sin(math.radians(w))) for w in range(0, 181, 12)]]); b.add_circle((0, 0), 4.2, dxfattribs=N); b.add_line((-4.2, 0), (4.2, 0), dxfattribs=N)
            att(b, "NO", 0, 1.8, 2.4, layer=T); att(b, "LEMBAR", 0, -1.4, 1.35, layer=T)
    b = baru("SRS_DETAIL", bulat(3.7)); b.add_circle((0, 0), 3.7, dxfattribs=N); b.add_line((-3.7, 0), (3.7, 0), dxfattribs=N); att(b, "NO", 0, 1.7, 2.2, layer=T); att(b, "LEMBAR", 0, -1.3, 1.2, layer=T)
    b = baru("SRS_BUKAAN", bulat(2.9)); b.add_circle((0, 0), 2.9, dxfattribs=N); att(b, "KODE", 0, 0, 1.9, layer=T, **tebal)
    for nm, sd in (("KANAN", 0), ("ATAS", 90), ("KIRI", 180), ("BAWAH", 270)):        # ujung segitiga menunjuk dinding yang diberi kode
        c, q = round(math.cos(math.radians(sd))), round(math.sin(math.radians(sd))); R = lambda p: (p[0] * c - p[1] * q, p[0] * q + p[1] * c); p = [R(z) for z in ((-2.5, 3.3), (-2.5, -3.3), (2.5, 0))]
        b = baru("SRS_DINDING_" + nm, p); b.add_lwpolyline(p, close=True, dxfattribs=N); att(b, "KODE", *R((-.82, 0)), 1.22, layer=T)
    p = [(2.95 * math.cos(math.radians(90 + 60 * i)), 2.95 * math.sin(math.radians(90 + 60 * i))) for i in range(6)]; b = baru("SRS_LANTAI", p); b.add_lwpolyline(p, close=True, dxfattribs=N); att(b, "KODE", 0, 0, 1.45, layer=T)
    b = baru("SRS_PLAFON", bulat(2.6)); b.add_circle((0, 0), 2.6, dxfattribs=N); att(b, "KODE", 0, 0, 1.45, layer=T)
    p = [(-3.2, -1.8), (3.2, -1.8), (3.2, 1.8), (-3.2, 1.8)]; b = baru("SRS_ATAP", p); b.add_lwpolyline(p, close=True, dxfattribs=N); att(b, "KODE", 0, 0, 1.45, layer=T)
    b = baru("SRS_TIPE"); att(b, "KODE", 0, 0, 2.2, layer=T, **tebal)
    p = [(-8.2, -2), (8.2, -2), (8.2, 1.2), (-8.2, 1.2)]; b = baru("SRS_PEIL", p); b.add_lwpolyline(p, close=True, dxfattribs=N); att(b, "NAMA", 0, 3.2, S["teks_mm"]["ruang"], layer=T); att(b, "FFL", 0, -0.4, S["teks_mm"]["ffl"], layer=T)
    b = baru("SRS_LEVEL"); b.add_line((-4, 0), (26, 0), dxfattribs=N); isi(b, [(0, 0), (-1.5, 2.2), (0, 2.2)]); b.add_lwpolyline([(0, 0), (-1.5, 2.2), (1.5, 2.2)], close=True, dxfattribs=N); att(b, "PEIL", 4, 2.1, 2.2, TA.MIDDLE_LEFT, layer=T); att(b, "NAMA", 4, -1.9, 1.8, TA.MIDDLE_LEFT, layer=T)
    b = baru("SRS_PEIL_GARIS", bulat(1.85)); b.add_line((-4.7, 0), (27.2, 0), dxfattribs=N); b.add_circle((0, 0), 1.85, dxfattribs=N); b.add_line((0, -1.85), (0, 1.85), dxfattribs=N)
    for a0 in (0, 180): isi(b, [(0, 0)] + [(1.85 * math.cos(math.radians(a0 + w)), 1.85 * math.sin(math.radians(a0 + w))) for w in range(0, 91, 10)])
    att(b, "NAMA", 3.9, 1.9, 2.0, TA.MIDDLE_LEFT, layer=T); att(b, "PEIL", 3.9, -1.8, 2.0, TA.MIDDLE_LEFT, layer=T)
    b = baru("SRS_FFL", [(-4.3, 1.9), (4.3, 1.9), (4.3, 7.9), (-4.3, 7.9)]); b.add_lwpolyline([(-1.3, 1.5), (0, 0), (1.3, 1.5)], dxfattribs=N); teks(b, "FFL", 0, 6.3, 1.9, TA.MIDDLE_CENTER, layer=T); att(b, "PEIL", 0, 3.5, 1.9, layer=T)
    b = baru("SRS_CH", [(-6.6, -4.7), (6.6, -4.7), (6.6, -1.7), (-6.6, -1.7)]); b.add_lwpolyline([(-1.3, -1.5), (0, 0), (1.3, -1.5)], dxfattribs=N); att(b, "PEIL", 0, -3.2, 1.9, layer=T)
    b = baru("SRS_BEDA"); b.add_lwpolyline([(0, 1.9), (0, .3), (.9, .3), (.9, -1.9)], dxfattribs=N); att(b, "NILAI", 2.3, 0, 1.6, TA.MIDDLE_LEFT, layer=T)
    p = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; b = baru("SRS_FD", p); b.add_lwpolyline(p, close=True, dxfattribs=N); b.add_circle((0, 0), .55, dxfattribs=N); teks(b, "FD", -1.8, 0, 1.5, TA.MIDDLE_RIGHT, layer=T)
    b = baru("SRS_MIRING"); b.add_line((-3.6, 0), (2, 0), dxfattribs=N); isi(b, [(3.6, 0), (1.5, .7), (1.5, -.7)]); att(b, "NILAI", -.6, 1.4, 1.5, layer=T)
    b = baru("SRS_NAIK"); isi(b, [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]); b.add_line((0, 0), (12, 0), dxfattribs=N); isi(b, [(13.6, 0), (11.5, .7), (11.5, -.7)]); att(b, "TEKS", -1.6, 0, 1.8, TA.MIDDLE_RIGHT, layer=T)
    b = baru("SRS_SP"); b.add_lwpolyline([(0, -3.2), (0, 0), (3.2, 0)], dxfattribs=N); isi(b, [(0, -4), (-.5, -2.7), (.5, -2.7)]); isi(b, [(4, 0), (2.7, .5), (2.7, -.5)]); isi(b, bulat(.45, 12)); teks(b, "SP", 1.9, -1.5, 1.5, TA.MIDDLE_CENTER, layer=T)
    b = baru("SRS_JUDUL"); att(b, "JUDUL", 0, 1.3, S["teks_mm"]["judul"], TA.LEFT, layer=T); att(b, "SKALA", 0, -3.4, S["teks_mm"]["skala"], TA.LEFT, layer=T)
    b = baru("SRS_UTARA"); b.add_circle((0, 0), 6.4, dxfattribs=N); isi(b, [(0, 6.2), (-2.6, -5), (0, -3.4)]); b.add_lwpolyline([(0, 6.2), (2.6, -5), (0, -3.4), (-2.6, -5)], close=True, dxfattribs=N); teks(b, "U", 0, 9.2, 3.4, TA.MIDDLE_CENTER, layer=T, style="SERASA TEBAL")
    # ---------------- aset tambahan
    for f in sorted(os.listdir(ASET)):
        if f.lower().endswith(".dxf"): masuk(d, os.path.join(ASET, f), os.path.splitext(f)[0])
    p = d.layouts.get("Layout1"); p.page_setup(size=tuple(S["kertas"]["ukuran"]), margins=(0, 0, 0, 0), units="mm"); p.dxf.plot_layout_flags = p.dxf.plot_layout_flags | 32 | 128; p.dxf.current_style_sheet = S["kertas"]["ctb"]
    d.appids.new("SERASA"); d.header.custom_vars.append("SERASA_TEMPLAT", S["versi"]); d.saveas(keluar); print("template", keluar, os.path.getsize(keluar) // 1024, "KB, layer", len(d.layers), "blok", len([1 for b in d.blocks if not b.name.startswith("*")])); return d


def masuk(d, f, nama):
    from ezdxf.addons import Importer
    s = ezdxf.readfile(f)
    if nama in d.blocks: return
    im = Importer(s, d); b = d.blocks.new(nama); im.import_entities(s.modelspace(), b); im.finalize()


def periksa(f):
    d = ezdxf.readfile(f); S = std(); kurang = []
    kurang += [f"layer {n}" for n in S["layer"] if n not in d.layers]; kurang += [f"gaya ukuran SRS-{s}" for s in S["skala"] if f"SRS-{s}" not in d.dimstyles]
    if "SERASA" not in d.styles: kurang.append("gaya teks SERASA")
    for b, tags in WAJIB.items():
        if b not in d.blocks: kurang.append(f"blok {b}"); continue
        ada = {a.dxf.tag for a in d.blocks.get(b).query("ATTDEF")}; kurang += [f"atribut {t} di {b}" for t in tags if t not in ada]
    print("OK, template lengkap" if not kurang else "KURANG:\n  " + "\n  ".join(kurang)); return kurang


def pasang(f):
    if periksa(f): sys.exit("Template belum dipasang. Lengkapi dulu yang kurang, lalu ulangi.")
    S = std(); lama = os.path.join(AKAR, "templat", "lama"); os.makedirs(lama, exist_ok=True)
    if os.path.exists(TPL): shutil.copy2(TPL, os.path.join(lama, f"serasa-a3-v{S['versi']}.dxf"))
    a, b = S["versi"].split("."); S["versi"] = f"{a}.{int(b)+1}"; S["diubah"] = datetime.date.today().isoformat(); shutil.copy2(f, TPL); json.dump(S, open(STD, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("template versi", S["versi"], "terpasang, versi lama ada di templat/lama")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("aksi", choices=["bikin", "periksa", "pasang", "aset"]); a.add_argument("file", nargs="?"); a.add_argument("--nama"); o = a.parse_args()
    if o.aksi == "bikin": bikin()
    elif o.aksi == "periksa": sys.exit(1 if periksa(o.file or TPL) else 0)
    elif o.aksi == "pasang": pasang(o.file)
    else: shutil.copy2(o.file, os.path.join(ASET, (o.nama or os.path.splitext(os.path.basename(o.file))[0]) + ".dxf")); bikin()
