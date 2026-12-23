#!/usr/bin/env python3
"""catatan.py: baca catatan yang ditandai orang di web Serasa OS, lalu tandai yang sudah dikerjakan.

  catatan.py                                    semua proyek dan jumlah catatannya
  catatan.py <proyek>                           catatan yang siap dikerjakan
  catatan.py <proyek> --semua                   semua status, termasuk catatan lapangan yang belum diteruskan PA
  catatan.py <proyek> --foto 12 -o foto.jpg     simpan foto catatan nomor 12
  catatan.py <proyek> --beres 12 --hasil "..."  tandai nomor 12 sudah dikerjakan
  catatan.py <proyek> --log                     log perubahan, mana yang belum disahkan

<proyek> = nama di alamat web (contoh: andara-house) atau kode proyek.
AI cuma bisa menandai "sudah dikerjakan". Menutup catatan dan mengesahkan perubahan dilakukan orang di web.
Token dibaca dari cloud.json di komputer ini dan tidak pernah ditampilkan.
"""
import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "..", "..", "..", "serasa-core", "scripts")): sys.path.insert(0, p)


def alamat():
    import terbit
    c = terbit.baca_cloud()
    return c["terbit"].rsplit("/", 1)[0] + "/_kerja", c["token"]


def panggil(jalan="", badan=None, mentah=False):
    url, token = alamat()
    req = urllib.request.Request(url + jalan, data=None if badan is None else json.dumps(badan).encode(),
                                 headers={"authorization": "Bearer " + token, "content-type": "application/json", "user-agent": "serasa-terbit/1.0 (+https://os.serasa.cloud)"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.read() if mentah else json.load(r)
    except urllib.error.HTTPError as e:
        t = e.read().decode("utf-8", "replace")
        try: t = json.loads(t)["galat"]
        except (ValueError, KeyError, TypeError): t = t[:200]
        sys.exit(f"gagal ({e.code}): {t}")
    except urllib.error.URLError as e: sys.exit(f"tidak bisa menghubungi serasa.cloud: {e.reason}")


STATUS = {"masuk": "dari lapangan, belum diteruskan PA", "baru": "siap dikerjakan", "ai": "sudah dikerjakan, nunggu ditutup orang", "tutup": "ditutup"}


def teks(x):
    di = " · ".join(t for t in (x.get("gedung"), x.get("elemen"), "titik (cm) " + ", ".join(map(str, x["titik"])) if x.get("titik") else "", f"foto: --foto {x['id']}" if x.get("foto") else "") if t)
    return f"#{x['id']} [{x['jenis']}] {x['penulis']}, {x['dibuat']} UTC\n  {x['isi']}" + (f"\n  di {di}" if di else "") + (f"\n  hasil: {x['hasil']}" if x.get("hasil") else "")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("proyek", nargs="?"); a.add_argument("--semua", action="store_true"); a.add_argument("--log", action="store_true")
    a.add_argument("--foto", type=int); a.add_argument("-o", "--keluar"); a.add_argument("--beres", type=int); a.add_argument("--hasil"); a.add_argument("--json", action="store_true")
    o = a.parse_args()
    if not o.proyek:
        for p in panggil(): print(f"{p['id']}: {p['catatan_baru']} siap dikerjakan, {p['catatan_lapangan']} dari lapangan nunggu PA")
        return
    P = "/" + urllib.parse.quote(o.proyek, safe="")
    if o.beres:
        if not (o.hasil or "").strip(): sys.exit("isi --hasil: apa yang diubah, ditulis buat orang yang menandai")
        panggil(f"{P}/catatan/{o.beres}", {"status": "ai", "hasil": o.hasil.strip()}); print(f"#{o.beres} ditandai sudah dikerjakan. Yang menutup orangnya di web."); return
    d = panggil(P)
    if o.foto:
        x = next((c for c in d["catatan"] if c["id"] == o.foto), None)
        if not x or not x.get("foto"): sys.exit("catatan itu tidak punya foto")
        f = o.keluar or x["foto"]; open(f, "wb").write(panggil(f"{P}/foto/{x['foto']}", mentah=True)); print(f); return
    if o.log:
        for u in d["perubahan"]: print(f"#{u['id']} {u['dibuat']} UTC, tahap {u['tahap'] or '-'}: {u['judul']}" + (f" ({u['alasan']})" if u["alasan"] else "") + (", wajib baca" if u["wajib"] else "") + (f", disahkan {u['pengesah']}" if u["sah"] else ", BELUM disahkan"))
        return
    L = [c for c in d["catatan"] if o.semua or c["status"] == "baru"]
    if o.json: print(json.dumps(L, ensure_ascii=False, indent=1)); return
    for s in STATUS:
        k = [c for c in L if c["status"] == s]
        if k: print(f"== {len(k)} {STATUS[s]}"); print("\n".join(teks(c) for c in reversed(k)))
    if not L: print("tidak ada catatan yang siap dikerjakan")
    n = sum(c["status"] == "masuk" for c in d["catatan"])
    if n and not o.semua: print(f"\n{n} catatan lapangan nunggu diteruskan PA. Jangan dikerjakan dulu, kabari PA.")


if __name__ == "__main__":
    main()
