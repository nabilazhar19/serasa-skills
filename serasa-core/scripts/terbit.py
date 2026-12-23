#!/usr/bin/env python3
"""terbit.py: kirim paket viewport satu proyek ke serasa.cloud.

  terbit.py <folder _serasa> [--url https://os.serasa.cloud] [--ged rumah] [--label "sesudah sync"]
            [--alasan "klien minta dapur mundur"] [--klien] [--coba]

Masuk : hasil Serasa.sync di folder _serasa (model_elements.json, model3d.json, project.json) dan
        hasil modul yang sudah ada di situ (rab.json, env.json, struktur.json, bentrok.json, konstruksi.json, lembar.json, besi.json).
Keluar: satu rilis baru di os.serasa.cloud. Rilis lama disimpan dua terakhir, selebihnya dihapus sendiri.

Tiap terbit, server membandingkan model baru dengan yang lama dan mengisi log perubahan. --alasan ikut tampil di log itu.
--klien juga memperbarui halaman klien: analisis lingkungan dan model arsitektur saja, tanpa struktur, MEP, dan harga.
Gambar kartu proyek diambil dari _serasa/kartu.jpg (baru saja dibuat plugin SketchUp) kalau ada.

Token terbit dibaca dari <folder bersama SerasaRAB>/cloud.json ({"url":..., "token":...}), bukan dari baris perintah,
supaya tidak pernah muncul di layar atau di riwayat. Buat token lewat https://os.serasa.cloud/sambung.
"""
import argparse, json, os, re, shutil, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "..", "skills", "serasa-os", "scripts"))

# nama berkas di rilis -> nama berkas di folder _serasa (yang ada saja yang ikut)
MODUL = {"rab": "rab.json", "env": "env.json", "struktur": "struktur.json", "bentrok": "bentrok.json",
         "konstruksi": "konstruksi.json", "lembar": "lembar.json", "besi": "besi.json", "proyek": "kartu.json",
         "bidang": "bidang.json"}
PER_GEDUNG = ("rab", "struktur", "bentrok", "bidang")


def home_shared():
    if os.name == "nt": return os.path.join(os.environ.get("APPDATA", ""), "SerasaRAB")
    return os.path.expanduser("~/Library/Application Support/SerasaRAB")


def baca_cloud(url=None):
    f = os.path.join(home_shared(), "cloud.json")
    c = {}
    if os.path.exists(f):
        try: c = json.load(open(f, encoding="utf-8"))
        except ValueError: pass
    c["url"] = (url or c.get("url") or "https://os.serasa.cloud").rstrip("/")
    # Kiriman rilis lewat host klien: os.serasa.cloud dijaga Cloudflare Access untuk semua jalurnya,
    # dan penjagaan itu tidak dilonggarkan. Jalur ini dijaga token terbit.
    c["terbit"] = (c.get("terbit") or "https://klien.serasa.cloud/_terbit").rstrip("/")
    if not c.get("token"):
        sys.exit("Belum tersambung ke serasa.cloud. Buka " + c["url"] + "/sambung, buat token,\n"
                 "lalu di SketchUp: Extensions > Serasa > Sambungkan ke serasa.cloud.")
    return c


def simpan_cloud(token, url="https://os.serasa.cloud", terbit="https://klien.serasa.cloud/_terbit"):
    """dipanggil plugin SketchUp: simpan token di folder bersama, hanya bisa dibaca pemilik komputer"""
    os.makedirs(home_shared(), exist_ok=True)
    f = os.path.join(home_shared(), "cloud.json")
    with open(f, "w", encoding="utf-8") as h:
        json.dump({"url": url.rstrip("/"), "terbit": terbit.rstrip("/"), "token": token}, h)
    try: os.chmod(f, 0o600)
    except OSError: pass
    return f


def baca_json(f):
    try: return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else None
    except ValueError: return None


def slug(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", str(s).lower())).strip("-") or "proyek"


def cfg_proyek(pj, ged, berkas, ukuran, ruang=None):
    """konfigurasi yang dibaca viewport: bangunan, as, level, berkas yang ada"""
    meta = pj.get("meta") or {}
    lv = [x for x in (pj.get("level") or []) if isinstance(x, dict)]
    # z di serasa.json adalah ambang pembagi level (cm), bukan peil lantai. Peil ±0,00 = "elev" kalau diisi, kalau tidak 0.
    z0 = next((float(x["elev"]) for x in lv if x.get("kode") == "L+000" and x.get("elev") is not None), 0.0)
    zmin = min([float(x.get("z") or 0) for x in lv] or [0.0])
    g = pj.get("grid") or {}
    sync = str(meta.get("sync") or "")[:10]
    return {"ged": {ged: "Rumah"}, "L0": z0, "tanah": round(zmin / 100.0, 3),
            "stat": " · ".join(x for x in [f"Sync {sync}" if sync else "", f"rev {meta['rev']}" if meta.get("rev") else "",
                                           f"gerbang {meta['gerbang']}" if meta.get("gerbang") else ""] if x),
            "as": {ged: {"x": g.get("x") or [], "y": g.get("y") or []}} if g.get("x") or g.get("y") else {},
            "ruang": {ged: ruang["nama"]} if (ruang or {}).get("nama") else {}, "iris": {}, "berkas": sorted(berkas), "ukuran": ukuran}


def ringkas_proyek(pj, punya, modul_rab=None, papan=None):
    """baris proyek di halaman depan: status tiap modul dan angka RAB"""
    meta, rab = pj.get("meta") or {}, pj.get("rab") or {}
    it = [i for b in (rab.get("bab") or []) for i in (b.get("items") or [])]
    siap = {k: {"s": "jalan" if k in punya else "belum"} for k in ("rab", "env", "struktur", "gambar", "konstruksi")}
    r = {"jenis": "Rumah tinggal", "folder": meta.get("file") or "", "siap": siap,
         "ket": " · ".join(x for x in [f"tier {meta['tier']}" if meta.get("tier") else "",
                                       f"gerbang {meta['gerbang']}" if meta.get("gerbang") else ""] if x)}
    if papan:
        import tahapan
        r["tahap"] = tahapan.papan_ringkas(papan)
    if rab.get("total"):
        r["rab"] = {"total": rab["total"], "baris": len(it), "tunggu": sum(1 for i in it if not i.get("harga"))}
    elif modul_rab:
        r["rab"] = {"total": modul_rab.get("total"), "baris": len(modul_rab.get("baris") or []), "tunggu": len(modul_rab.get("tunggu") or [])}
    return r


def papan_tahap(d):
    """checklist 7 tahap, dinilai ulang waktu terbit. Skill serasa-os versi lama tidak punya tahapan.papan: dashboard kosong, rilis tetap jalan"""
    try: import tahapan
    except ImportError: return None
    return tahapan.papan(d) if hasattr(tahapan, "papan") else None


def susun(d, out, ged):
    """bangun isi rilis di folder out; kembalikan daftar berkas + ukuran model"""
    import paket
    paket.paket(d, out)
    for a, b in (("elemen.json", f"elemen-{ged}.json"), ("model.json", f"model-{ged}.json")):
        os.replace(os.path.join(out, a), os.path.join(out, b))
    os.remove(os.path.join(out, "tahap.json")) if os.path.exists(os.path.join(out, "tahap.json")) else None
    for nama, asal in MODUL.items():
        f = os.path.join(d, asal)
        if nama == "proyek" and os.path.exists(os.path.join(d, "proyek.json")):
            f = os.path.join(d, "proyek.json")  # kartu + data tab Proyek (gedung, keputusan, file); kalau belum ada, kartu saja
        if os.path.exists(f):
            shutil.copyfile(f, os.path.join(out, f"{nama}-{ged}.json" if nama in PER_GEDUNG else f"{nama}.json"))
    papan = papan_tahap(d)
    if papan: json.dump(papan, open(os.path.join(out, "tahapan.json"), "w", encoding="utf-8"), ensure_ascii=False)
    berkas = sorted(x for x in os.listdir(out) if x.endswith(".json"))
    # lembar gambar kerja (webp) ikut kalau lembar.json ada: lembar.json menunjuk gambar/<f>.webp
    g = os.path.join(d, "gambar")
    if os.path.exists(os.path.join(d, "lembar.json")) and os.path.isdir(g):
        os.makedirs(os.path.join(out, "gambar"), exist_ok=True)
        for x in sorted(os.listdir(g)):
            if re.match(r"^[A-Za-z0-9_-]+\.webp$", x):
                shutil.copyfile(os.path.join(g, x), os.path.join(out, "gambar", x)); berkas.append("gambar/" + x)
    return berkas, {ged: os.path.getsize(os.path.join(out, f"model-{ged}.json"))}


DISIPLIN_LAIN = {"pondasi", "sloof", "kolom", "ring", "latei", "tiang", "balok", "rangka", "urugan", "bore",
                 "plumbing", "listrik", "mep", "ac", "hydrant"}


def susun_klien(out, keluar, ged):
    """isi halaman klien: env.json, elemen dan model arsitektur saja. Pelat dan tangga ikut karena jadi lantai yang kelihatan"""
    import base64
    E = baca_json(os.path.join(out, f"elemen-{ged}.json")) or []; m = baca_json(os.path.join(out, f"model-{ged}.json"))
    env = baca_json(os.path.join(out, "env.json"))
    if not env or not m: return []
    pakai = [e for e in E if e.get("c") not in DISIPLIN_LAIN]; baru = {e["i"]: i for i, e in enumerate(pakai)}
    b = base64.b64decode(m["b"]); pos, idx, ch, a, z = [], [], [], 0, m["np"]
    for i, mt, nv, ni in m["ch"]:
        if i in baru: ch.append([baru[i], mt, nv, ni]); pos.append(b[a:a + nv * 6]); idx.append(b[z:z + ni * 2])
        a += nv * 6; z += ni * 2
    pb = b"".join(pos)
    # yang tersisa cuma yang dibutuhkan layar: jenis, letak, lantai. Kode, spek, volume, dan besi tidak ikut
    el = [dict({k: e[k] for k in ("c", "b", "lv") if e.get(k) is not None}, i=i, t=e.get("t") if e.get("c") == "kusen" else None, n="") for i, e in enumerate(pakai)]
    os.makedirs(keluar, exist_ok=True)
    for nama, isi in (("env.json", env), (f"elemen-{ged}.json", el), (f"model-{ged}.json", dict(m, ch=ch, np=len(pb), b=base64.b64encode(pb + b"".join(idx)).decode()))):
        json.dump(isi, open(os.path.join(keluar, nama), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return sorted(os.listdir(keluar))


def kirim_gambar(c, proyek, rilis, f):
    """gambar kartu otomatis. Pilihan orang di web tidak ditimpa. Gagal di sini tidak membatalkan terbitan"""
    req = urllib.request.Request(f"{c['terbit'].rsplit('/', 1)[0]}/_kerja/{proyek}/gambar?otomatis=1&rilis={rilis}", data=open(f, "rb").read(), method="PUT",
                                 headers={"authorization": "Bearer " + c["token"], "content-type": "image/jpeg", "user-agent": "serasa-terbit/1.0 (+https://os.serasa.cloud)"})
    try:
        with urllib.request.urlopen(req, timeout=60): print("  gambar kartu diperbarui")
    except (urllib.error.URLError, OSError) as e: print("  gambar kartu tidak terkirim:", e)


def kirim(c, proyek, rilis, out, berkas, isi, coba=False, modul="viewport"):
    def panggil(jalan, data, tipe, metode):
        req = urllib.request.Request(f"{c['terbit']}/{jalan}", data=data, method=metode,
                                     headers={"authorization": "Bearer " + c["token"], "content-type": tipe,
                                              "user-agent": "serasa-terbit/1.0 (+https://os.serasa.cloud)"})
        for n in range(3):
            try:
                with urllib.request.urlopen(req, timeout=180) as r: return json.load(r)
            except urllib.error.HTTPError as e:
                pesan = e.read().decode("utf-8", "replace")[:300]
                if e.code in (502, 503, 504) and n < 2: time.sleep(2 * (n + 1)); continue
                sys.exit(f"terbit gagal ({e.code}) di {jalan}: {pesan}")
            except (TimeoutError, ConnectionResetError) as e:
                if n < 2: time.sleep(3 * (n + 1)); continue
                sys.exit(f"terbit putus di {jalan}: {e}")
            except urllib.error.URLError as e:
                if n < 2: time.sleep(2 * (n + 1)); continue
                sys.exit(f"tidak bisa menghubungi {c['url']}: {e.reason}")
    if coba:
        print("coba saja, tidak dikirim:", len(berkas), "berkas,", sum(os.path.getsize(os.path.join(out, b)) for b in berkas) // 1024, "KB")
        return {"ok": True, "coba": True}
    for b in berkas:
        with open(os.path.join(out, b), "rb") as h:
            panggil(f"{proyek}/{modul}/{rilis}/{b}", h.read(), "image/webp" if b.endswith(".webp") else "application/json", "PUT")
        print("  terkirim", b)
    return panggil(f"{proyek}/{modul}/{rilis}/selesai", json.dumps(isi).encode(), "application/json", "POST")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("data"); a.add_argument("--url"); a.add_argument("--ged", default="rumah")
    a.add_argument("--label"); a.add_argument("--alasan"); a.add_argument("--klien", action="store_true"); a.add_argument("--coba", action="store_true"); o = a.parse_args()
    d = os.path.abspath(o.data)
    if not os.path.isdir(d): sys.exit(f"folder tidak ada: {d}")
    c = baca_cloud(o.url) if not o.coba else {"url": "https://os.serasa.cloud", "terbit": "", "token": "x"}
    pj = json.load(open(os.path.join(d, "project.json"), encoding="utf-8")) if os.path.exists(os.path.join(d, "project.json")) else {}
    meta = pj.get("meta") or {}
    nama = meta.get("proyek") or os.path.basename(os.path.dirname(d)) or "Proyek"
    kode = str(meta.get("kode") or "") or None
    proyek = slug(kode or nama)
    out = tempfile.mkdtemp(prefix="terbit-")
    try:
        berkas, ukuran = susun(d, out, o.ged)
        punya = {n for n in ("rab", "env", "struktur", "konstruksi") if any(b.startswith(n) for b in berkas)}
        if any(b.startswith("lembar") for b in berkas): punya.add("gambar")
        isi = {"nama": nama, "kode": kode, "label": o.label or f"sync {str(meta.get('sync') or '')[:10]}".strip(), "alasan": o.alasan,
               "berkas": berkas, "cfg": cfg_proyek(pj, o.ged, berkas, ukuran, baca_json(os.path.join(d, "ruang.json"))), "ringkas": ringkas_proyek(pj, punya, baca_json(os.path.join(d, "rab.json")), baca_json(os.path.join(out, "tahapan.json")))}
        rilis = f"r-{int(time.time())}"
        print(f"{nama} ({proyek}) · {len(berkas)} berkas · rilis {rilis}")
        hasil = kirim(c, proyek, rilis, out, berkas, isi, o.coba)
        if hasil.get("perubahan"): print(f"  {hasil['perubahan']} baris masuk log perubahan. Lapangan masih melihat versi sebelumnya sampai versi ini disahkan di web, tab Log")
        kartu = os.path.join(d, "kartu.jpg")
        if os.path.exists(kartu) and time.time() - os.path.getmtime(kartu) < 900 and not o.coba: kirim_gambar(c, proyek, rilis, kartu)
        if o.klien:
            bk = susun_klien(out, os.path.join(out, "_klien"), o.ged)
            if bk:
                print("halaman klien:", ", ".join(bk))
                kirim(c, proyek, rilis.replace("r-", "e-"), os.path.join(out, "_klien"), bk, {"nama": nama, "kode": kode, "label": isi["label"], "berkas": bk}, o.coba, "env")
            else: print("halaman klien belum bisa diisi: env.json belum ada. Jalankan env_web.py dulu")
        if hasil.get("ok") and not o.coba:
            print(f"selesai: {c['url']}/#/{slug(nama)}")
        return hasil
    finally:
        shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    main()
