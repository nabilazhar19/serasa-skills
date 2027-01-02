#!/usr/bin/env python3
"""progres.py: halaman progres gambar kerja, satu halaman buat satu set lembar. Dipakai semua proyek.

Dijalankan dari folder gambar proyeknya, atau pakai --di <folder> paling depan.

  python3 progres.py --pasang "Rumah Contoh"   sekali di awal: bikin progres/index.html dari sgk/halaman_progres.html
  python3 progres.py                  olah yang berubah saja, lalu cetak daftar file yang perlu diterbitkan
  python3 progres.py --baru-saja [NO ...]   tanpa nomor: cuma lembar baru yang ikut, yang sudah tampil tetap memakai gambar lamanya.
                                      dengan nomor: cuma nomor itu yang berubah. Tulis yang sudah dilihat saja
  python3 progres.py --sudah-terbit <kode>   dipanggil sesudah publish_files berhasil. Kodenya dicetak bareng daftarnya, biar yang ditandai
                                      pas dengan yang diterbitkan walau ada yang manggil progres.py di tengahnya. Tanpa kode: daftar terakhir

Masuk (cuma dibaca):
  daftar.json            semua lembar: no, judul, skala, kelompok, jalur
  jalur_nama.json        boleh tidak ada: {"denah": "Denah dan situasi"}, nama jalur yang tampil di halaman
  keluar/<NO>.png        lembar A3, lebar sekitar 4200
  keluar/<NO>.json       boleh tidak ada: {"status", "salah": [..], "nilai": {"paham": n, "teknis": n}, "catatan", "md5"}
                         Lolos cek cuma dipakai kalau salah kosong, dua nilainya minimal 8, dan gambarnya tidak berubah sejak dinilai:
                         dicocokkan ke "md5" PNG waktu dinilai kalau diisi, kalau tidak dari jam file ini (harus lebih baru dari gambarnya)
  keluar/jalur.json      boleh tidak ada: {"denah": "lagi ngerjain apa", ...}
  keluar/setuju.json     boleh tidak ada: {"AR-0201": {"gambar": "g/AR-0201-ab12cd.webp", "waktu": iso}}, salinan koleksi "setuju" di database halaman.
                         Halamannya sendiri baca database langsung, yang ini cuma buat pembuka yang tidak masuk akun
  keluar/revisi.json     boleh tidak ada: {"AR-0201": 2}, jumlah komentar yang belum beres di lembar itu
  keluar/tahan.json      boleh tidak ada: ["AR-0404"], gambarnya sudah ada tapi belum pantas dilihat
Keluar: progres/status.json, progres/k/<NO>-<sidik>.webp (kecil), progres/g/<NO>-<sidik>.webp (penuh, tidak ada warna atau garis yang hilang). index.html
tidak disentuh. Nama filenya ikut isi gambarnya, jadi HP tidak mungkin nampilin gambar lama yang kesimpen. Yang lama masuk daftar remove.

Yang dicetak ke stdout cuma JSON [{"as", "path"}], satu baris per kiriman, dikirim berurutan. Gambar lama yang dicabut (remove) dicetak ke stderr
per kiriman, bareng keterangan dan peringatan. Urutannya sudah dihitung, jadi halamannya tetap utuh selama pergantian: jangan ditukar atau digabung.
"""
import datetime, fcntl, hashlib, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if sys.argv[1:2] == ["--di"]: SINI = os.path.abspath(sys.argv[2]); del sys.argv[1:3]
else: SINI = os.getcwd()
KELUAR = os.path.join(SINI, "keluar"); P = os.path.join(SINI, "progres")
WIB = datetime.timezone(datetime.timedelta(hours=7))
KATA = ["Belum mulai", "Lagi digambar", "Preview", "Lolos cek"]
KODE = {"belum mulai": 0, "belum": 0, "lagi digambar": 1, "digambar": 1, "gambar": 1, "preview": 2, "lolos cek": 3, "lolos": 3, "lulus": 3}
JALUR = {}                                                # diisi dari daftar.json dan jalur_nama.json
LULUS = 8                                                 # nilai minimal dari 10, sama dengan periksa.py
MAKS_FILE, MAKS_BYTE = 240, 58 * 1024 * 1024              # batas sekali kirim 256 file (yang dicabut ikut dihitung) dan 64 MiB, disisain sedikit
MAKS_VERSI = 500                                          # satu versi halaman paling banyak 512 file
HALAMAN = ("index.html", "status.json")

bilang = lambda *a: print(*a, file=sys.stderr)
alat = lambda n: shutil.which(n, path=os.environ.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin:/usr/bin")
md5 = lambda f: hashlib.md5(open(f, "rb").read()).hexdigest()


def baca(f, bawaan):
    try:
        with open(f, encoding="utf-8") as h: return json.load(h)
    except FileNotFoundError: return bawaan
    except ValueError as e: bilang("! %s tidak kebaca (%s), dilewati" % (os.path.relpath(f, SINI), e)); return bawaan


def tulis(f, isi):
    with open(f + ".tmp", "w", encoding="utf-8") as h: h.write(isi)
    os.replace(f + ".tmp", f)


def utuh(f):
    """PNG yang masih ditulis penggambar lain jangan dibaca dulu"""
    with open(f, "rb") as h:
        if h.read(8) != b"\x89PNG\r\n\x1a\n": return False
        h.seek(-12, 2); return h.read(12)[4:8] == b"IEND"


def jalan(*a): return subprocess.run(a, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def olah(no, png, s):
    """gambar penuh dan gambar kecil. Utamanya WebP tanpa susut: 4200 px cuma 250-320 KB. Tanpa cwebp jatuh ke PNG/JPG"""
    def coba(sub, *cara):
        for ext, f in cara:
            t = os.path.join(P, sub, ".%s.%d.%s" % (no, os.getpid(), ext))
            try: ok = f(t) and os.path.getsize(t) > 0
            except OSError: ok = False
            if ok:
                nama = "%s-%s.%s" % (no, s[:6], ext); os.replace(t, os.path.join(P, sub, nama))
                for q in os.listdir(os.path.join(P, sub)):
                    if q.startswith(no + "-") and q != nama: os.remove(os.path.join(P, sub, q))
                return "%s/%s" % (sub, nama)
            if os.path.exists(t): os.remove(t)
        raise RuntimeError("tidak ada alat gambar yang jalan")
    cw, ff, sp = alat("cwebp"), alat("ffmpeg"), alat("sips")
    pal = "split[a][b];[a]palettegen=max_colors=128:reserve_transparent=0:stats_mode=full[p];[b][p]paletteuse=dither=none"
    g = coba("g", ("webp", lambda t: cw and jalan(cw, "-quiet", "-lossless", "-z", "6", "-mt", png, "-o", t)), ("png", lambda t: ff and jalan(ff, "-v", "error", "-y", "-i", png, "-vf", pal, "-pix_fmt", "pal8", "-compression_level", "100", t)), ("png", lambda t: shutil.copyfile(png, t)))
    k = coba("k", ("webp", lambda t: cw and jalan(cw, "-quiet", "-resize", "640", "0", "-near_lossless", "60", "-z", "6", png, "-o", t)), ("jpg", lambda t: sp and jalan(sp, "-s", "format", "jpeg", "-s", "formatOptions", "75", "-Z", "640", png, "--out", t)))
    return g, k


def susun():
    D = baca(os.path.join(SINI, "daftar.json"), None)
    if not D or len({d["no"] for d in D}) != len(D): raise SystemExit("daftar.json kosong atau ada nomor yang dobel")
    nama = baca(os.path.join(SINI, "jalur_nama.json"), {}); JALUR.update({d["jalur"]: nama.get(d["jalur"]) or d["jalur"].replace("_", " ").capitalize() for d in D})
    fo = os.path.join(P, ".olah.json"); O = baca(fo, {}); pernah = {q[2:].rsplit("-", 1)[0] for q in baca(os.path.join(P, ".terbit.json"), {}) if q.startswith("g/")}; tahan = set(baca(os.path.join(KELUAR, "tahan.json"), [])) - pernah; N, tugas, sekarang = {}, [], datetime.datetime.now(WIB)
    for q in sorted(os.listdir(KELUAR)):
        if q.endswith(".png") and q[:-4] not in {d["no"] for d in D}: bilang("! %s tidak ada di daftar.json, dilewati" % q)
    for d in D:
        no, png = d["no"], os.path.join(KELUAR, d["no"] + ".png"); lama = O.get(no)
        if not os.path.exists(png) or no in tahan: continue             # yang ditahan cuma yang belum pernah tampil
        if not utuh(png):
            bilang("! %s.png belum selesai ditulis, dipakai yang lama dulu" % no)
            if lama: N[no] = lama
            continue
        s = md5(png)
        if lama and lama["sidik"] == s and all(os.path.exists(os.path.join(P, lama[q])) for q in "gk"): N[no] = lama
        else: tugas.append((no, png, s, os.path.getmtime(png)))
    with ThreadPoolExecutor(4) as X:
        for (no, png, s, t), h in zip(tugas, X.map(lambda q: _aman(*q[:3]), tugas)):
            if h is None:
                if O.get(no): N[no] = O[no]
                continue
            N[no] = {"sidik": s, "m": t, "t": datetime.datetime.fromtimestamp(t, WIB).isoformat(timespec="minutes"), "g": h[0], "k": h[1]}; bilang("  %s digarap, %d KB" % (no, os.path.getsize(os.path.join(P, h[0])) // 1024))
    for no in set(O) - set(N):                            # gambarnya ditarik lagi
        for q in "gk":
            if os.path.exists(os.path.join(P, O[no][q])): os.remove(os.path.join(P, O[no][q]))
        bilang("  %s ditarik dari halaman" % no)
    tulis(fo, json.dumps(N, indent=0)); N = beku(N)

    L = []; J1, J2 = baca(os.path.join(KELUAR, "setuju.json"), {}), baca(os.path.join(KELUAR, "revisi.json"), {})
    for d in D:
        no, n = d["no"], N.get(d["no"]); j = baca(os.path.join(KELUAR, no + ".json"), {}); j = j if isinstance(j, dict) else {}
        kata = str(j.get("status") or "").strip().lower(); st = KODE.get(kata)
        if kata and st is None: bilang("! %s: status %r tidak dikenal" % (no, j["status"]))
        if n and st in (None, 0): st = 2
        if not n and (st or 0) > 1: bilang("! %s dibilang %s, padahal gambarnya belum ada" % (no, KATA[st])); st = 1
        nilai = j.get("nilai") or {}; pn, tn = nilai.get("paham"), nilai.get("teknis"); salah = [str(q) for q in j.get("salah") or []]
        if st == 3:
            kurang = "masih ada yang salah" if salah else "nilainya belum lengkap atau di bawah %d" % LULUS if not all(isinstance(q, (int, float)) and q >= LULUS for q in (pn, tn)) else "gambarnya berubah sesudah dinilai, lihat lagi lalu tulis ulang %s.json" % no if (not n["sidik"].startswith(str(j["md5"])) if j.get("md5") else os.path.getmtime(os.path.join(KELUAR, no + ".json")) < n["m"] - 1) else ""
            if kurang: bilang("! %s belum bisa Lolos cek: %s" % (no, kurang)); st = 2
        r = {"no": no, "judul": d["judul"], "skala": d["skala"], "kelompok": d["kelompok"], "jalur": d["jalur"], "status": st or 0}
        if n: r.update(g=n["g"], k=n["k"], t=n["t"])
        if n and pn is not None and tn is not None: r.update(paham=pn, teknis=tn)
        if salah: r["salah"] = salah
        if j.get("catatan"): r["catatan"] = str(j["catatan"])
        if n and J1.get(no): r["setuju"] = {"gambar": J1[no]["gambar"], "waktu": J1[no]["waktu"]}
        if J2.get(no): r["revisi"] = int(J2[no])
        L.append(r)
    K = baca(os.path.join(KELUAR, "jalur.json"), {}); K = K if isinstance(K, dict) else {}
    for q in set(K) - set(JALUR): bilang("! jalur.json: %r tidak dikenal, yang ada %s" % (q, ", ".join(JALUR)))
    J = []
    for id_, nama in JALUR.items():
        G = [r for r in L if r["jalur"] == id_]; ada, lolos = sum("g" in r for r in G), sum(r["status"] == 3 for r in G)
        J.append({"id": id_, "nama": nama, "lagi": str(K.get(id_) or ("Kelar semua" if lolos == len(G) else "" if ada or any(r["status"] == 1 for r in G) else "Belum mulai")), "ada": ada, "lolos": lolos, "semua": len(G)})
    baris = lambda A: "[\n" + ",\n".join(json.dumps(a, ensure_ascii=False) for a in A) + "\n]"; badan = '"jalur": %s,\n"lembar": %s\n}\n' % (baris(J), baris(L)); fs = os.path.join(P, "status.json")
    try: sama = open(fs, encoding="utf-8").read().split("\n", 2)[2] == badan
    except (OSError, IndexError): sama = False
    if not sama: tulis(fs, '{\n"waktu": "%s",\n%s' % (sekarang.isoformat(timespec="minutes"), badan))      # jamnya cuma maju kalau isinya berubah
    bilang("%d dari %d lembar bisa dilihat, %d lolos cek, %d lagi digambar" % (sum("g" in r for r in L), len(L), sum(r["status"] == 3 for r in L), sum(r["status"] == 1 for r in L)))


def _aman(no, png, s):
    try: return olah(no, png, s)
    except Exception as e: bilang("! %s gagal diolah: %s" % (no, e)); return None


def beku(N):
    """--baru-saja: lembar yang sudah pernah tampil tetap memakai gambar yang terbit, jadi yang diterbitkan cuma lembar baru. Kalau ada nomor di belakangnya, cuma nomor itu yang berubah: yang baru tampil, yang lama diperbarui, sisanya tetap"""
    if "--baru-saja" not in sys.argv: return N
    T, cuma, o = baca(os.path.join(P, ".terbit.json"), {}), set(sys.argv[sys.argv.index("--baru-saja") + 1:]), {}
    jam = datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(P, ".terbit.json")), WIB).isoformat(timespec="minutes") if T else None
    for no, n in N.items():
        a = {q[0]: q for q in T if q[2:].startswith(no + "-")}
        if len(a) != 2 and cuma and no not in cuma: BEKU.update({n["g"]: n["g"], n["k"]: n["k"]}); continue      # lembar baru yang nomornya tidak ditulis belum dilihat siapa-siapa
        o[no] = dict(n, g=a["g"], k=a["k"], t=min(n["t"], jam)) if len(a) == 2 and no not in cuma and a["g"] != n["g"] else n
        if o[no] is not n: BEKU.update({a["g"]: n["g"], a["k"]: n["k"]})
    return o


BEKU = {}   # nama gambar yang terbit: nama gambar baru yang ditahan dulu


def pasang(proyek):
    """halaman kosong buat proyek ini. Yang sudah ada tidak ditimpa"""
    f = os.path.join(P, "index.html")
    if os.path.exists(f): raise SystemExit("progres/index.html sudah ada, tidak ditimpa")
    if not proyek.strip() or any(q in proyek for q in "<>&\""): raise SystemExit("nama proyeknya kosong atau ada tanda yang tidak boleh")
    tulis(f, open(os.path.join(SKILL, "sgk", "halaman_progres.html"), encoding="utf-8").read().replace("{{PROYEK}}", proyek.strip())); bilang("progres/index.html jadi")


def bagi(beda, buang, T, ukuran):
    """[[isi, dicabut], ..] per kiriman. Gambar baru duluan, lalu halamannya bareng gambar lama yang dicabut, biar halaman yang tampil tidak pernah nunjuk
    gambar yang tidak ada. Set besar tidak muat dobel dalam satu versi: gambar baru yang belum kebagian ikut kiriman yang mencabut. None: tetap tidak muat"""
    akhir = [q for q in beda if q in HALAMAN]; gbr = [q for q in beda if q not in HALAMAN]; K = [[[], []]]; b, hidup = 0, len(T)
    if not T: gbr, akhir = akhir + gbr, []                # halaman baru wajib punya index.html sejak kiriman pertama
    while gbr and hidup + (gbr[0] not in T) <= MAKS_VERSI:
        q = gbr.pop(0); u = ukuran(q)
        if K[-1][0] and (len(K[-1][0]) + 1 > MAKS_FILE or b + u > MAKS_BYTE): K.append([[], []]); b = 0
        K[-1][0].append(q); b += u; hidup += q not in T
    ganti = gbr + akhir; u = sum(ukuran(q) for q in ganti)
    if K[-1][0] and (gbr or len(K[-1][0]) + len(ganti) + len(buang) > MAKS_FILE or b + u > MAKS_BYTE): K.append([[], []]); b = 0
    muat = MAKS_FILE - len(K[-1][0]) - len(ganti); hidup += sum(q not in T for q in ganti)
    if muat < 0 or b + u > MAKS_BYTE or hidup - min(muat, len(buang)) > MAKS_VERSI: return None
    K[-1][0] += ganti; K[-1][1] = buang[:muat]; sisa = buang[muat:]
    while sisa: K.append([[], sisa[:MAKS_FILE]]); sisa = sisa[MAKS_FILE:]
    return [k for k in K if k[0] or k[1]]


def terbit():
    """bandingin isi progres/ dengan yang terakhir terbit"""
    F = {q: os.path.join(P, q) for q in ("index.html", "status.json") if os.path.exists(os.path.join(P, q))}
    for sub in "gk": F.update({"%s/%s" % (sub, q): os.path.join(P, sub, q) for q in sorted(os.listdir(os.path.join(P, sub))) if not q.startswith(".")})
    S = {q: md5(f) for q, f in F.items()}; T = baca(os.path.join(P, ".terbit.json"), {}); S = {q: h for q, h in S.items() if q not in BEKU.values()}; beda = [q for q in S if T.get(q) != S[q]]; buang = sorted(set(T) - set(S) - set(BEKU))
    beda.sort(); kel = bagi(beda, buang, T, lambda q: os.path.getsize(F[q]))
    if kel is None: raise SystemExit("%d file baru dan %d yang dicabut tidak muat dalam satu pembaruan. Terbitkan per kelompok: progres.py --baru-saja NO NO .." % (len(beda), len(buang)))
    if beda or buang:
        fs = os.path.join(P, ".siap.json"); R = {"isi": {q: S[q] for q in beda}, "buang": buang}; kode = hashlib.md5(json.dumps(R, sort_keys=True).encode()).hexdigest()[:6]
        A = baca(fs, {}); A.pop(kode, None); A[kode] = R; tulis(fs, json.dumps(dict(list(A.items())[-20:])))
    for isi, _ in kel or [[[], []]]: print(json.dumps([{"as": q, "path": F[q]} for q in isi], ensure_ascii=False), flush=True)
    bilang("%d file perlu diterbitkan, %d KB" % (len(beda), sum(os.path.getsize(F[q]) for q in beda) // 1024) if beda else "tidak ada yang berubah sejak terakhir terbit")
    for i, (isi, cabut) in enumerate(kel, 1):
        if len(kel) > 1: bilang("kiriman %d dari %d: %d file, %d dicabut" % (i, len(kel), len(isi), len(cabut)))
        if cabut: bilang(("kiriman %d " % i if len(kel) > 1 else "") + "isi juga remove: " + json.dumps(cabut))
    if beda or buang: bilang("sesudah terbit: python3 progres.py --sudah-terbit %s" % kode)


def main():
    for sub in ("", "g", "k"): os.makedirs(os.path.join(P, sub), exist_ok=True)
    with open(os.path.join(P, ".kunci"), "w") as kunci:   # beberapa penggambar bisa manggil barengan
        fcntl.flock(kunci, fcntl.LOCK_EX)
        if "--sudah-terbit" in sys.argv[1:]:
            fs, f = os.path.join(P, ".siap.json"), os.path.join(P, ".terbit.json"); A = baca(fs, {}); kode = next((q for q in sys.argv[1:] if q in A), None if sys.argv[-1] != "--sudah-terbit" or not A else list(A)[-1])
            if kode is None: raise SystemExit("kodenya tidak ada, jalanin progres.py dulu")
            R = A.pop(kode); T = baca(f, {}); T.update(R["isi"]); [T.pop(q, None) for q in R["buang"]]
            tulis(f, json.dumps(T, indent=0, sort_keys=True)); tulis(fs, json.dumps(A)); bilang("%d file ditandai sudah terbit" % len(R["isi"])); return
        if sys.argv[1:2] == ["--pasang"]: pasang(" ".join(sys.argv[2:])); return
        susun(); terbit()


if __name__ == "__main__": main()
