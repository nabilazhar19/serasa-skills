"""silang.py: cocokkan isi antar lembar dari SVG yang sudah keluar. Dijalankan SEBELUM lembarnya dinilai orang.

Yang paling sering lolos dari pemeriksa per lembar itu angka atau kode yang beda di dua lembar. Yang keluar di sini daftar buat dibaca, bukan pasti salah: tiap baris dilihat, dibetulkan atau dibiarkan. 138 lembar selesai di bawah satu menit.

  python silang.py rujuk          kode yang disebut bareng nomor lembar, padahal di lembar itu kodenya tidak ada. Contoh: "KOLOM K15-A, BESI: ST-0201", padahal besinya di ST-0301
  python silang.py ukuran [n]     benda yang namanya sama (n kata terakhir, biasanya 2) tapi ukurannya lebih dari satu
  python silang.py level          nama yang sama tapi tingginya lebih dari satu
  python silang.py besi           nomor besi yang ditunjuk ke lembar daftar besi, padahal nomornya tidak ada di situ
  python silang.py merek [NO]     tipe barang di lembar lain yang belum ada di daftar barang (GN-0004)
  python silang.py sisa "POLA"    semua lembar yang masih menulis POLA, termasuk catatan di kop. Jalankan dengan yang LAMA tiap kali kode, ukuran, atau nama benda diganti
  python silang.py ditunda        barang yang ditunda tapi digambar tanpa kata DITUNDA. Daftarnya di ditunda.json: {"PANEL SURYA": "PANEL SURYA", "TOREN HUJAN": "TO2|TOREN AIR HUJAN"}
  python silang.py tulisan NO     semua tulisan satu lembar, satu label satu baris

Tambah --di <folder gambar> paling depan kalau tidak dijalankan dari foldernya. Isi folder: daftar.json dan keluar/<NO>.svg.
"""
import html, json, os, re, sys
from collections import Counter, defaultdict

KODE = re.compile(r"(?<![A-Z0-9/.\-])(K\d{2,3}(?:-[A-Z](?:\.\d+)?)?|B\d{2}(?:/\d{2})?-[A-Z](?:\.\d+)?|S\d{2}-[A-Z](?:\.\d+)?|KK\d+(?:\.\d+)?|JG\d+[AB]?|LS\d+|PC\d|PG\d|RA\d|KD\d|RK\d+|PD\d|T[WUPHS]\d|P[1-9]|JP\d|J\d{1,2}|G[1-9]|PT\d|PA\d|PS\d|W\d{1,2}|F\d{1,2}|C\d|R\d{1,2}|RD\d|LP\d|LT\d|FD\d|PK\d+|E\d{1,2}[A-Z]?|T\d{1,2}|(?:AB|AP|AH|AK|ABK|VT|TM)-\d+|FR\d|AC\d|BA\d|UL\d|BT\d|KO\d|KR\d(?:\.\d)?|WT\d|CL\d|GT\d|GH\d|WH\d|SK\d|JW\d|HL\d|TZ\d|KS\d|MR\d)(?![A-Z0-9])")
LANJUTAN = re.compile(r"(?<![A-Z0-9/.\-])([KBS]\d{2,3}(?:/\d{2})?)-[A-Z](?:\.\d+)?((?:(?:, ?| DAN | SAMPAI )[A-Z]\.\d+(?![A-Z0-9]))+)")      # "S45-A.4, A.6, C.3" = tiga kode S45
LEMBAR = re.compile(r"\b((?:GN|AR|ST|EL|ME|PL)-\d{4})\b")
LEVEL = re.compile(r"((?:[A-Z][A-Z0-9/.'-]* ){1,4}?)((?:FFL |SFL |AS |ATAS |BAWAH |SISI ATAS |SISI BAWAH |PUNCAK )?)([+±-]\d\.\d{3})")
UKURAN = re.compile(r"((?:[A-Z][A-Z/.'-]+ ){0,3}[A-Z][A-Z/.'-]{2,}) ((?:M\d+X\d+|S\d+\b|Ø\d+(?:-\d+)?|D\d+(?:-\d+)?|\d+(?:,\d+)?(?:X\d+(?:,\d+)?){1,2}|\d+(?:,\d+)? MM|T\d+))(?![\dX])")
TIPE = re.compile(r"(?<![A-Z0-9.\-])((?=[A-Z0-9\-]*\d)(?=[A-Z0-9\-]*[A-Z])[A-Z]{2,4}[- ]?\d{2,}[A-Z0-9\-]*)(?![A-Z0-9])")


def kode(t):
    """semua kode di satu tulisan, termasuk yang disingkat: 'S45-A.4, A.6' = S45-A.4 dan S45-A.6"""
    return set(KODE.findall(t)) | {m.group(1) + "-" + k for m in LANJUTAN.finditer(t) for k in re.findall(r"[A-Z]\.\d+", m.group(2))}


class Set:
    """semua lembar satu folder. S[no] = [(x, y, tinggi huruf, tulisan, putaran, rata)], L[no] = [(x, y, label)], kop tidak ikut"""
    def __init__(s, folder, kop=369.5):
        s.folder, s.kop = folder, kop
        with open(os.path.join(folder, "daftar.json"), encoding="utf-8") as f: s.NO = [d["no"] for d in json.load(f)]
        s.S = {n: s.tulisan(n) for n in s.NO if os.path.exists(s.svg(n))}; s.L = {n: s.label(t) for n, t in s.S.items()}; s.K = {n: set().union(*(kode(t) for _, _, t in L)) if L else set() for n, L in s.L.items()}
    def svg(s, no): return os.path.join(s.folder, "keluar", no + ".svg")
    def tulisan(s, no):
        with open(s.svg(no), encoding="utf-8") as f: isi = f.read()
        O = []; angka = lambda k, a, d=0.0: (lambda m: float(m.group(1)) if m else d)(re.search(k, a))
        for a, t in re.findall(r"<text\b([^>]*)>(.*?)</text>", isi, re.S):
            m = re.search(r'text-anchor="(\w+)"', a); O.append((angka(r'\bx="(-?[\d.]+)"', a), angka(r'\by="(-?[\d.]+)"', a), angka(r'font-size="([\d.]+)"', a), html.unescape(re.sub("<[^>]+>", "", t)).strip(), angka(r"rotate\((-?[\d.]+)", a), m.group(1) if m else "start"))
        return O
    def label(s, T, kop=False):
        """baris yang jadi satu label digabung: x sama, hurufnya sama tinggi, dan jaraknya satu baris. Di pustaka ini satu baris 1,0 sampai 1,2 kali tinggi huruf, antar label paling dekat 1,48"""
        O = []
        for t in sorted((t for t in T if t[3] and (kop or t[0] < s.kop)), key=lambda t: (round(t[0], 1), t[5], t[4], t[1])):
            q = O[-1][-1] if O else None
            if q and abs(q[0] - t[0]) < .15 and q[5] == t[5] and q[4] == t[4] == 0 and 0 < t[1] - q[1] < t[2] * 1.3 and abs(q[2] - t[2]) < .05: O[-1].append(t)
            else: O.append([t])
        return [(g[0][0], g[0][1], " ".join(q[3] for q in g)) for g in O]

    def rujuk(s):
        n, R = 0, []
        for no in s.NO:
            for x, y, t in s.L.get(no, ()):
                tuju = sorted({q for q in LEMBAR.findall(t) if q != no}); kd = kode(t)
                if not tuju or not kd: continue
                n += 1; A = set().union(*(s.K.get(q, set()) for q in tuju)); kurang = sorted(k for k in kd if k not in A and not any(a.startswith((k + ".", k + "-")) for a in A) and k.split(".")[0] not in A)
                if len(kurang) == len(kd): R.append((no, round(x), round(y), kurang, tuju, t))
        return n, R
    def banyak(s, pola, nilai, nama):
        """{nama: {nilai: {lembar}}} yang nilainya lebih dari satu dan ketemu di lembar yang beda"""
        D = defaultdict(lambda: defaultdict(set))
        for no, L in s.L.items():
            for _, _, t in L:
                for m in pola.finditer(t): D[nama(m)][nilai(m)].add(no)
        return {k: v for k, v in sorted(D.items()) if k and len(v) > 1 and len(set().union(*v.values())) > 1}
    def ukuran(s, n=2): return s.banyak(UKURAN, lambda m: m.group(2), lambda m: " ".join(m.group(1).split()[-n:]))
    def level(s): return s.banyak(LEVEL, lambda m: m.group(3), lambda m: (" ".join(m.group(1).split()[-2:]) + " " + m.group(2)).strip())
    def besi(s, bbs=r"ST-06\d\d"):
        R, P = [], {n: {t[3] for t in T} for n, T in s.S.items() if re.fullmatch(bbs, n)}
        for no, L in s.L.items():
            if no in P: continue
            for x, y, t in L:
                for m in re.finditer(r"NO\. ?(\d+[A-Z]?)((?:(?:,| DAN| SAMPAI) ?\d+[A-Z]?)*)[^.]{0,60}?(?:DI |LIHAT |: )?(%s)" % bbs, t):
                    a = re.findall(r"\d+[A-Z]?", m.group(1) + " " + m.group(2)); st = m.group(3)
                    if " SAMPAI " in m.group(2) and a[-1].isdigit() and a[-2].isdigit(): a = a[:-2] + [str(i) for i in range(int(a[-2]), int(a[-1]) + 1)]
                    R.append((no, round(x), round(y), a, st, [k for k in a if not any(q == k or re.fullmatch(k + "[A-Z]", q) for q in P.get(st, ()))]))
        return R
    def sisa(s, pola):
        """sesudah kode, ukuran, atau nama diganti: [(lembar, x, y, tulisan)] yang masih menulis yang lama. Satu benda biasanya ditulis di denah, potongan, tabel, catatan, dan kop"""
        p = re.compile(pola); return [(no, round(x), round(y), t) for no, T in s.S.items() for x, y, t in s.label(T, True) if p.search(t)]
    def ditunda(s, barang):
        """barang: {nama: pola}. Lembar yang menulis barangnya harus bilang DITUNDA di label itu, di baris tabel yang sama, atau di kotak catatan kop yang menyebut barangnya. Tukang cuma buka lembarnya sendiri"""
        R = []
        for no, T in s.S.items():
            L = s.label(T, True); K = " ".join(t for x, _, t in L if x >= s.kop); baris = [y for x, y, t in L if x < s.kop and "DITUNDA" in t]
            for n, p in barang.items():
                q = [(x, y, t) for x, y, t in L if x < s.kop and re.search(p, t)]
                if q and not any("DITUNDA" in t or any(abs(y - b) < .5 for b in baris) for _, y, t in q) and not ("DITUNDA" in K and re.search(p, K)): R.append((no, round(q[0][0]), round(q[0][1]), n, q[0][2]))
        return R
    def merek(s, daftar="GN-0004"):
        """kode gambar (pipa, balok, lubang) bukan tipe barang: yang cocok KODE, dan yang pernah berdiri sendiri jadi satu label"""
        kode_ = {t for L in s.L.values() for _, _, t in L if TIPE.fullmatch(t)}; f = lambda no: {k for _, _, t in s.L.get(no, ()) for k in TIPE.findall(t) if k not in kode_ and not LEMBAR.fullmatch(k) and not KODE.fullmatch(k) and not re.fullmatch(r"(IP|KE|K)[- ]?\d+|RJ45", k)}; A = f(daftar); R = defaultdict(set)
        for no in s.S:
            if no != daftar:
                for k in f(no) - A: R[k].add(no)
        return dict(sorted(R.items()))


def main(a):
    folder = os.getcwd()
    if a[:1] == ["--di"]: folder = a[1]; a = a[2:]
    if not a: print(__doc__); return
    s = Set(folder); nama = lambda q: ",".join(sorted(q)) if len(q) <= 4 else "%d lembar" % len(q)
    if a[0] == "rujuk":
        n, R = s.rujuk(); [print("%s (%d,%d) %s tidak ada di %s | %s" % (no, x, y, ",".join(k), ",".join(q), t[:200])) for no, x, y, k, q, t in R]; print("%d tulisan rujukan diperiksa, %d perlu dibaca" % (n, len(R)))
    elif a[0] in ("ukuran", "level"):
        R = s.ukuran(int(a[1]) if len(a) > 1 else 2) if a[0] == "ukuran" else s.level(); [print("%s | %s" % (k, "; ".join("%s: %s" % (u, nama(c)) for u, c in sorted(v.items(), key=lambda q: -len(q[1]))))) for k, v in R.items()]; print("%d nama punya lebih dari satu %s" % (len(R), a[0]))
    elif a[0] == "besi":
        R = s.besi(); [print("%s (%d,%d) nomor %s tidak ada di %s" % (no, x, y, ",".join(h), st)) for no, x, y, _, st, h in R if h]; print("%d rujukan nomor besi diperiksa, %d tidak ketemu" % (len(R), sum(1 for q in R if q[5])))
    elif a[0] == "merek": R = s.merek(*a[1:2]); [print(k, "|", nama(v)) for k, v in R.items()]; print("%d tipe belum ada di daftar barang" % len(R))
    elif a[0] == "sisa" and len(a) > 1: R = s.sisa(a[1]); [print("%s (%d,%d) %s" % (*q[:3], q[3][:200])) for q in R]; print("%d tulisan di %d lembar" % (len(R), len({q[0] for q in R})))
    elif a[0] == "ditunda":
        with open(os.path.join(folder, "ditunda.json"), encoding="utf-8") as f: R = s.ditunda(json.load(f))
        [print("%s (%d,%d) %s ditulis tanpa DITUNDA | %s" % (*q[:4], q[4][:160])) for q in R]; print("%d lembar belum menulis DITUNDA" % len({q[0] for q in R}))
    elif a[0] == "tulisan": [print("(%.0f,%.0f) %s" % q) for q in sorted(s.L[a[1]], key=lambda q: (round(q[0]), q[1]))]
    else: print(__doc__)


if __name__ == "__main__": main(sys.argv[1:])
