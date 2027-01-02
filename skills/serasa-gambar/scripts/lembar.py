#!/usr/bin/env python3
"""lembar.py: lembar A3 Serasa: bingkai, kop, dan pengirim ke LayOut. Isinya digambar dengan simbol.py.

  L = Lembar("AR-0202", "DENAH LANTAI 2", skala="1:50", jenis="denah", kop={...})
  ... gambar ke L ...
  L.simpan("folder/AR-0202")            SVG dan PNG buat dilihat
  kirim([L, ...], "lembar.json")        daftar isi buat SGKLembar.buat di SketchUp, cuma kalau lulus gerbang periksa.py
"""
import datetime, hashlib, json, os, struct
from kertas import G, H, Kertas, lebar

BINGKAI = (10.0, 6.5, 413.5, 290.5)                      # sama dengan sgk.rb
KX = 370.0                                               # sisi kiri kop
RUANG = (14.0, 10.5, 366.0, 286.5)                       # daerah gambar
CATATAN_KOP = (371.0, 12.4, 412.5, 89.5)                 # kotak CATATAN di kop, di bawah tulisannya


def potong_judul(t, h=3.0, l=BINGKAI[2] - KX - 3):
    """judul yang tidak muat sebaris: angka tidak lepas dari katanya (DENAH KOLOM / LANTAI 1, bukan DENAH KOLOM LANTAI / 1), dan kata sambung ikut turun bareng kata sesudahnya. Yang ganti barisnya sudah ditulis, atau yang
    dua baris pun tidak muat, dibiarkan. Ganti barisnya ikut ke LayOut, jadi pratinjau dan LayOut sama"""
    if "\n" in t or lebar(t, h) <= l: return t
    K, B = [], [""]
    for k in t.split():
        if K and (k[0].isdigit() or K[-1].split()[-1].upper() in ("DAN", "KE", "DENGAN", "SAMPAI", "K.")): K[-1] += " " + k
        else: K.append(k)
    for k in K:
        if B[-1] and lebar(B[-1] + " " + k, h) > l: B.append(k)
        else: B[-1] = (B[-1] + " " + k).strip()
    return "\n".join(B) if len(B) == 2 and all(lebar(q, h) <= l for q in B) else t


def susun_kop(t, h, maks=None, l=BINGKAI[2] - KX):
    """tulisan di tengah kolom kop: barisnya dan tinggi hurufnya. maks: tinggi kotaknya dalam mm. Judul yang panjang dikecilin sampai muat, paling kecil 1,8.
    Hasilnya dipakai di SVG dan dikirim ke LayOut, jadi judul di LayOut tidak ganti baris sendiri (STOP KONTAK LANTAI / 2)"""
    while True:
        B = []
        for q in str(t).split("\n"):
            b = ""
            for k in q.split():
                if b and lebar(b + " " + k, h) > l - 3: B.append(b); b = k
                else: b = (b + " " + k).strip()
            B.append(b)
        if not maks or len(B) * h * 1.6 <= maks or h <= 1.85: return B, h
        h -= .1


def kop_lembar(kop, no):
    """kop satu lembar. kop["rev"] berlaku buat satu set. Lembar yang berubah sesudah setnya keluar ditulis di kop["revisi"]: {"ST-0301": [["2", "BESI KOLOM", "02-01-27"]]}, urut lama ke baru. Nomor revisinya jadi yang terakhir, isinya masuk tabel PERBAIKAN"""
    k = dict(kop or {}); R = (k.pop("revisi", None) or {}).get(no)
    if R: k["rev"], k["perbaikan"] = str(R[-1][0]), [["%s. %s" % (q[0], q[1]), q[2]] for q in R]
    return k


class Lembar(Kertas):
    def __init__(s, no, judul, skala, jenis, kop=None):
        super().__init__(420.0, 297.0); s.no, s.judul, s.skala, s.jenis = no, judul, skala, jenis; s.kop = {"proyek": "", "pemilik": "", "konsultan": "", "alamat": "", "arsitek": "", "struktur": "", "kontraktor": "", "logo": "", "logo_kontraktor": "", "alamat_kontraktor": "", "tgl": "", "rev": "0", "untuk": "", "kode": no[:2], **kop_lembar(kop, no), "judul": potong_judul(judul), "skala": skala, "nomor": no}
        with s.cuma_svg(), s.lapis("KOP"): _kop(s, s.kop)

    def catatan_kop(s, judul, isi, warna="#c0161d"):
        """catatan yang berlaku ke selembar, di kotak CATATAN di kop. Buat barang yang ditunda atau aturan yang sama di beberapa lembar: letaknya sama di semua lembar, jadi kebaca duluan. Merah = jangan dikerjakan dulu, hitam = aturan biasa. Dipanggil dua kali, yang kedua turun ke bawahnya. Ikut dikirim ke LayOut"""
        x0, y, x1, y1 = CATATAN_KOP; y = getattr(s, "bawah_catatan", y); h = H["ukuran"]
        def bungkus(t, h, l, tebal=1):
            o = [""]
            for k in t.split():
                if o[-1] and lebar(o[-1] + " " + k, h) * tebal > l: o.append(k)
                else: o[-1] = (o[-1] + " " + k).strip()
            return o
        with s.lapis("TEKS"), s.tag("catatan kop"):
            for q in bungkus(judul, H["label"], x1 - x0 - .6, 1.05): s.teks(q, x0, y, H["label"], "tl", b=True, c=warna); y += H["label"] * 1.5
            y += .9
            for i, t in enumerate(isi):
                s.teks("%d." % (i + 1), x0, y, h, "tl")
                for q in bungkus(t, h, x1 - x0 - 4): s.teks(q, x0 + 3.4, y, h, "tl"); y += h * 1.55
                y += .8
        if y - .8 > y1: s.kop_lewat.append("catatan kop: " + judul)
        s.bawah_catatan = y + 2; return y


def _kop(K, f):
    """pratinjau kop. Di LayOut kop digambar SGK.kop dengan letak yang sama"""
    l, a, r, b = BINGKAI; x = KX; y = lambda mm: b - mm; tb, hl = G["lihat"], G["arsir"]; K.kop_lewat = []
    K.kotak(l, a, r, b, G["potong"]); K.garis(x, a, x, b, G["potong"])
    for h in (13.3, 26.0, 44.0, 72.0, 85.3, 96.4, 137.8, 151.5, 168.5, 200.4): K.garis(x, y(h), r, y(h), tb)
    K.garis(x, y(10.1), r, y(10.1), hl); lb = lambda s, h: K.teks(s, x + 1, y(h - 1.9), 1.6)
    K.teks("CATATAN :", x + 1, a + 2.2, 1.6)
    for i in range(8): K.garis(x, y(200.4 - (i + 1) * 3.2), r, y(200.4 - (i + 1) * 3.2), hl)
    x1, x2 = x + 24.2, x + 35.5
    for q in (x1, x2): K.garis(q, y(200.4), q, y(168.5), hl)
    for s, q in (("PERBAIKAN", (x + x1) / 2), ("TGL", (x1 + x2) / 2), ("PARAF", (x2 + r) / 2)): K.teks(s, q, y(171.4), 1.6, "cc")
    for i, (s, t) in enumerate(f.get("perbaikan") or []):                     # yang paling lama paling bawah, tepat di atas judul kolomnya
        K.teks(s, x + .8, y(176.4 + i * 3.2), 1.45, "cl"); K.teks(t, (x1 + x2) / 2, y(176.4 + i * 3.2), 1.3, "cc")
        if lebar(s, 1.45) > x1 - x - 1.2 or i > 7: K.kop_lewat.append(s)
    for s, h in (("PROYEK :", 168.5), ("PEMILIK :", 151.5), ("KONSULTAN :", 137.8), ("ARSITEK :", 96.4), ("STRUKTUR :", 85.3), ("KONTRAKTOR :", 72.0), ("JUDUL GAMBAR :", 44.0), ("SKALA", 26.0)): lb(s, h)
    xs = x + 28; K.garis(xs, y(26), xs, y(13.3), hl); K.garis(xs + 4.5, y(26), xs + 4.5, y(13.3), hl)
    for i in range(4):
        if i: K.garis(xs, y(26 - i * 3.175), r, y(26 - i * 3.175), hl)
        K.teks("TGL", xs + 2.25, y(26 - i * 3.175 - 1.6), 1.2, "cc")
    xa, xb = x + 17.5, x + 30.5
    for q in (xa, xb): K.garis(q, y(13.3), q, b, hl)
    for s, q in (("DIKELUARKAN UNTUK", (x + xa) / 2), ("KODE GAMBAR", (xa + xb) / 2), ("NO. GAMBAR", (xb + r) / 2)): K.teks(s, q, y(11.7), 1.3, "cc")
    K.garis(x, y(3.3), xa, y(3.3), hl); K.garis(xb, y(3.3), r, y(3.3), hl); K.teks("TGL  %s" % f["tgl"], x + 1, y(1.6), 1.4); c = (x + r) / 2
    def m(s, yy, h, maks=None):
        """tulisan di tengah kolom. maks: tinggi kotaknya dalam mm"""
        if not s: return
        B, h = susun_kop(s, h, maks)
        if maks and len(B) * h * 1.6 > maks or any(lebar(q, h) > r - x - 1 for q in B): K.kop_lewat.append(str(s).replace("\n", " "))
        for i, q in enumerate(B): K.teks(q, c, yy + (i - (len(B) - 1) / 2) * h * 1.6, h, "cc")
    def logo(path, yy, l_=29.0):
        """logo PNG di tengah kolom. Lebarnya tetap, tingginya ikut perbandingan gambarnya, sama dengan kop di sgk_simbol.rb"""
        if path: a, b_ = struct.unpack(">II", open(path, "rb").read(24)[16:24]); t = l_ * b_ / a; K.foto(path, c - l_ / 2, yy - t / 2, c + l_ / 2, yy + t / 2)
    logo(f["logo"], y(126)); logo(f["logo_kontraktor"], y(63.5))
    m(f["proyek"], y(158.2), 2.9, 12); m(f["pemilik"], y(143.2), 2.6, 9); m(f["konsultan"], y(117.5), 2.5); m(f["alamat"], y(108), 1.7); m(f["arsitek"], y(89.2), 2.3, 7.5); m(f["struktur"], y(77.2), 2.3, 8); m(f["kontraktor"], y(57), 2.3); m(f["alamat_kontraktor"], y(52), 1.7); m(f["judul"], y(33.2), 3.0, 11)
    K.teks(f["skala"], x + 14, y(19.5), 2.4, "cc"); K.teks(f["nomor"], (x + 30.5 + r) / 2, y(6.8), 2.1, "cc"); K.teks("REV. : %s" % (f["rev"] or "-"), x + 31.2, y(1.6), 1.5); K.teks(f["untuk"], x + 8.75, y(6.7), 1.6, "cc"); K.teks(f["kode"], x + 24, y(6), 2.0, "cc")


def kirim(LL, path, folder=None, draf=False, proyek=None, **o):
    """tulis lembar.json buat SGKLembar.buat(path, 'hasil.layout'). Kembaliannya laporan gerbang.
    Lembar cuma dapat cap kalau lewat tiga pintu di periksa.gerbang. Tanpa cap, LayOut nyetempel DRAF di kopnya.
    folder: tempat nilai.json dan centang.json, bawaannya folder path. draf=True: ditulis juga walau belum lulus. o: ada, kusen, lengkap
    proyek: folder _serasa. Hasilnya dicatat di situ dan dibaca checklist 7 tahap (butir 5.5), jadi set yang mau dipakai membangun wajib diisi ini"""
    from periksa import BelumLulus, gerbang
    try: lapor, lulus = gerbang(LL, folder or os.path.dirname(os.path.abspath(path)), **o), True
    except BelumLulus as e:
        if not draf: raise
        lapor, lulus = str(e), False
    D = []
    for l in LL:
        isi = l.layout(); D.append({"no": l.no, "judul": l.judul, "kop": {**l.kop, "susun_judul": susun_kop(l.kop["judul"], 3.0, 11)}, "isi": isi, **({"gerbang": {"cap": cap(isi)}} if lulus else {})})
    with open(path, "w", encoding="utf-8") as h: json.dump({"lembar": D}, h, ensure_ascii=False)
    if proyek: _catat(proyek, LL, D, folder or os.path.dirname(os.path.abspath(path)), lulus, bool(o.get("lengkap")))
    return lapor


def _catat(proyek, LL, D, folder, lulus, lengkap):
    from periksa import _baca
    N = _baca(folder, "nilai.json"); m = os.path.join(proyek, "viewport", "elemen.json"); n = lambda no, k: sum((N.get(no) or {}).get(k) or [])
    j = {"versi": 1, "tgl": datetime.date.today().isoformat(), "sidik": hashlib.md5(open(m, "rb").read()).hexdigest()[:12] if os.path.exists(m) else None, "lulus": lulus, "lengkap": lengkap,
         "lembar": [{"no": l.no, "judul": l.judul, "jenis": l.jenis, "cap": (d.get("gerbang") or {}).get("cap"), "paham": n(l.no, "paham"), "teknis": n(l.no, "teknis"), "oleh": (N.get(l.no) or {}).get("oleh")} for l, d in zip(LL, D)]}
    f = os.path.join(proyek, "periksa_gambar.json")
    with open(f + ".tmp", "w", encoding="utf-8") as h: json.dump(j, h, ensure_ascii=False, indent=1)
    os.replace(f + ".tmp", f)


cap = lambda isi: hashlib.sha1(json.dumps(isi, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()      # dicek lagi di sgk_lembar.rb, jadi isinya tidak bisa diubah diam-diam
