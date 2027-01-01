#!/usr/bin/env python3
"""Palet dan gaya resmi RAB Serasa (gaya PSG House). Satu sumber untuk tab RAB dan Rekap.

build_rab.py memakainya otomatis waktu membuat tab RAB. Untuk tab Rekap, cetak permintaannya:
  python3 warna_rab.py rekap --sheet-id 123 --bab 4-14 --total 15 --judul 1 --kepala 3,19
Hasilnya JSON `requests` untuk spreadsheets.batchUpdate. Nilai dan rumus tidak disentuh.
"""
import argparse, json

NAVY = "#13384A"      # kepala tabel, baris total, judul Rekap
TEAL = "#036E70"      # kepala kolom Rekap
PUTIH = "#FFFFFF"
# (judul bab, pita subbab = baris bab di Rekap), urut bab I, II, ...
PALET = [("#13384A", "#E4EEF5"), ("#7A4A1E", "#F7ECDD"), ("#1F6478", "#D9EBEF"), ("#2F6B3A", "#E5F0E5"),
         ("#7B2F6B", "#F3E3EF"), ("#4B3F8F", "#E9E7F6"), ("#0B6B66", "#DDF1F1"), ("#8F5200", "#FBE6CC"),
         ("#8F2F2A", "#F5E3E1"), ("#4F6B1F", "#E5EEDB"), ("#1D5FA0", "#DCE9F7")]


def rgb(h): return {k: int(h[i:i + 2], 16) / 255 for k, i in (("red", 1), ("green", 3), ("blue", 5))}
def bab(i): return PALET[i % len(PALET)]
def tint(h): return "#" + "".join("%02X" % round(255 - (255 - int(h[i:i + 2], 16)) * .4) for i in (1, 3, 5))
def _rng(sid, r0, r1, n): return {"sheetId": sid, "startRowIndex": r0, "endRowIndex": r1, "startColumnIndex": 0, "endColumnIndex": n}


def isi(sid, r0, r1, n, bg, fg=None):
    f = {"backgroundColor": rgb(bg)}; m = "userEnteredFormat.backgroundColor"
    if fg: f["textFormat"] = {"foregroundColor": rgb(fg)}; m += ",userEnteredFormat.textFormat.foregroundColor"
    return {"repeatCell": {"range": _rng(sid, r0, r1, n), "cell": {"userEnteredFormat": f}, "fields": m}}


def banding(sid, rentang, lama=(), mulai=11):
    """rentang: [(baris judul, baris terakhir)] 1-based per bab. WAJIB dikirim sebelum warna sel:
    addBanding menutup isi sel yang sudah ada, termasuk kuning volume perkiraan dan pending."""
    q = [{"deleteBanding": {"bandedRangeId": x["bandedRangeId"]}} for x in lama if x["range"].get("startRowIndex", 0) >= mulai]
    for i, (a, b) in enumerate(rentang):
        t, p = bab(i)
        q.append({"addBanding": {"bandedRange": {"range": _rng(sid, a - 1, b, 11), "rowProperties": {
            "headerColor": rgb(t), "firstBandColor": rgb(PUTIH), "secondBandColor": rgb(tint(p))}}}})
    return q


def rekap(sid, a, b, total, judul=(1,), kepala=(3,), kolom=8):
    return ([isi(sid, r - 1, r, kolom, NAVY, PUTIH) for r in (*judul, total)]
            + [isi(sid, r - 1, r, kolom, TEAL, PUTIH) for r in kepala]
            + [isi(sid, r - 1, r, kolom, bab(i)[1]) for i, r in enumerate(range(a, b + 1))])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["rekap"]); ap.add_argument("--sheet-id", type=int, required=True)
    ap.add_argument("--bab", required=True, help="baris bab pertama-terakhir, mis. 4-14"); ap.add_argument("--total", type=int, required=True)
    ap.add_argument("--judul", default="1"); ap.add_argument("--kepala", default="3"); ap.add_argument("--kolom", type=int, default=8)
    x = ap.parse_args(); ang = lambda s: [int(v) for v in s.split(",") if v]
    a, b = (int(v) for v in x.bab.split("-"))
    print(json.dumps({"requests": rekap(x.sheet_id, a, b, x.total, ang(x.judul), ang(x.kepala), x.kolom)}))
