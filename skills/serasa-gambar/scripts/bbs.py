#!/usr/bin/env python3
"""bbs.py: daftar potong dan bengkok besi (BBS). Dari elemen dan tipe jadi baris, dari baris jadi daftar potong batang 12 m, lalu digambar di lembar.

Urutannya:
  1. bentuk(...)          satu bentuk besi: sisi luar ke luar, sudut tekuk, kait di dua ujung
  2. panjang(b)           panjang garis tengah besi, persis. potong(b) = dibulatin ke atas, ini yang ditulis dan dipotong
  3. deret_balok(...), sengkang_balok(...), sengkang_kolom(...), jaring(...)   elemen jadi besi
  4. baris(...), gabung(...)   satu baris satu bentuk besi
  5. potong_batang(...)   potongan disusun ke batang 12 m. rencana_potong(...) = beberapa tahap berurutan, sisa tahap sebelumnya dipakai duluan
  6. tabel_bbs(...), tabel_rekap(...), tabel_potong(...)   gambarnya

Semua mm dan kg. Nggak ada data proyek di sini.

Asal aturannya:
- Diameter dalam tekukan 6d buat besi utama dan 4d buat sengkang sampai D16, kait 90 derajat 12d, kait 180 derajat 4d minimal 65, kait sengkang 135 derajat 6d minimal 75:
  ACI 318-14 tabel 25.3.1 dan 25.3.2. SNI 2847:2019 disusun dari ACI 318-14, tapi angka di sini BELUM dibandingin ke teks SNI-nya.
- Panjang lewatan dan panjang masuk kait: rumus yang sama dengan tulangan.cjs (ACI 318-14 25.4.2.2, 25.4.3.1, 25.5.2.1), diuji sama di tests/test_bbs.py. BELUM dibandingin ke teks SNI.
- Berat per meter: tabel BSN RSNI3 2052:2024. D12 di situ besi polos.
"""
import math, os, random, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from kertas import G, H, W, lebar

KG = {6: .222, 8: .395, 10: .617, 12: .888, 13: 1.042, 16: 1.578, 19: 2.226, 22: 2.984, 25: 3.853, 29: 5.185, 32: 6.313}
STOK = 12000                                              # panjang batang yang dijual
SISA_PAKAI = 1000                                         # sisa sepanjang ini ke atas disimpan buat potongan lain
TANDA = lambda d: ("D%d" if d >= 10 else "Ø%d") % d


# ------------------------------------------------------------------ aturan tekuk, kait, sambungan
def dalam(d, sengkang=False): return (4 if sengkang and d <= 16 else 6) * d                       # diameter dalam tekukan
def ekor(d, sudut=135, sengkang=True):
    """bagian lurus sesudah tekukan kait"""
    if sudut >= 180: return max(4 * d, 65)
    return max(6 * d, 75) if sengkang else 12 * d
def luar(d, sengkang=False): return dalam(d, sengkang) / 2 + d                                    # jari-jari luar tekukan
def kaki90(d): return math.ceil((12 * d + luar(d)) / 10 - 1e-9) * 10                             # sisi kait 90 derajat besi utama, luar ke luar: D13 210, D16 260, D19 310
def lewatan(d, fc=25, fy=400, atas=False): return math.ceil(max(300, 1.3 * fy * (1.3 if atas else 1) * d / ((2.1 if d <= 19 else 1.7) * math.sqrt(fc))) / 50 - 1e-9) * 50
def masuk(d, fc=25, fy=400, atas=False): return math.ceil(max(300, fy * (1.3 if atas else 1) * d / ((2.1 if d <= 19 else 1.7) * math.sqrt(fc))) / 50 - 1e-9) * 50      # panjang penyaluran lurus
def kait_masuk(d, fc=25, fy=400, selimut=1, ikat=1):
    """panjang penyaluran kait dari muka tumpuan (SNI 2847:2019 pasal 25.4.3). selimut: 0,7 kalau selimut samping kait 65 atau lebih dan selimut di belakang ekornya 50 atau lebih. ikat: 0,8 kalau kaitnya dikurung sengkang tiap 3 kali diameter. 150 dan 8 kali diameter nggak ikut dikali"""
    return max(.24 * fy * selimut * ikat * d / math.sqrt(fc), 8 * d, 150)
def tegangan_kait(l, d, fc=25, fy=400, selimut=1, ikat=1):
    """tegangan (MPa) yang bisa dipegang kait yang masuknya cuma l, sebanding panjangnya. Dipakai buat nilai tumpuan yang lebih tipis dari syarat, bandingin sama tegangan yang dibutuhkan momennya. Kait yang lebih pendek dari 150 tetap nggak penuh menurut SNI, jadi bebannya juga harus dicek waktu kaitnya dianggap lepas"""
    return min(fy, fy * l / kait_masuk(d, fc, fy, selimut, ikat))
def kait180(d): return dalam(d) + 2 * d                                                           # tinggi luar kait 180 derajat: D13 104, D16 128
def sudut_kait(d, h, ds=8, selimut=40):
    """kait ujung besi balok: 90 derajat kalau kakinya muat di tinggi beton h, kalau nggak 180 derajat. D13 butuh tinggi 300"""
    return 90 if h >= 2 * selimut + ds + kaki90(d) - 1 else 180


def sumbu_kait(x, z, d, ekor, turun=True, miring=0, mundur=0, masuk=190):
    """sumbu satu batang berkait 180 derajat di ujung balok: [(jarak dari muka kait yang paling ujung, letak melintang, tinggi)]. turun: besi atas, kaitnya ke bawah. miring: kait direbahkan ke arah +x sekian derajat dari tegak, minus = ke arah sebaliknya. mundur: kaitnya berhenti lebih awal dari yang paling ujung"""
    r = (kait180(d) - d) / 2; a = math.radians(miring); s = -1 if turun else 1; P = [(max(masuk - mundur, r), 0)] + [(r - r * math.sin(math.pi * i / 16), r - r * math.cos(math.pi * i / 16)) for i in range(17)] + [(r + ekor, 2 * r)]
    return [(p + mundur, x + q * math.sin(a), z + s * q * math.cos(a)) for p, q in P]
def _jarak_ruas(a, b, c, e):
    """jarak terdekat dua ruas garis di ruang"""
    k = lambda p, q: sum(i * j for i, j in zip(p, q)); u, v, w = ([j - i for i, j in zip(p, q)] for p, q in ((a, b), (c, e), (c, a))); A, E, F, B_, C = k(u, u), k(v, v), k(v, w), k(u, v), k(u, w); J = lambda t: min(1., max(0., t)); n = A * E - B_ * B_
    if A < 1e-9: s, t = 0., J(F / E) if E > 1e-9 else 0.
    elif E < 1e-9: s, t = J(-C / A), 0.
    else:
        s = J((B_ * F - C * E) / n) if n > 1e-9 else 0.; t = (B_ * s + F) / E
        if not 0 <= t <= 1: t = J(t); s = J((B_ * t - C) / A)
    return math.dist([i + s * j for i, j in zip(a, u)], [i + t * j for i, j in zip(c, v)])
def jarak_batang(P, Q): return min(_jarak_ruas(a, b, c, e) for a, b in zip(P, P[1:]) for c, e in zip(Q, Q[1:]))
def kait_bentrok(K, longgar=1):
    """[(nomor batang, nomor batang, tembusnya mm)] batang di satu ujung balok yang saling tembus. K: [(titik sumbu, diameter)] dari sumbu_kait, batang lurus cukup dua titik. Batang yang nempel bukan bentrok. longgar: mm yang masih bisa digeser waktu merangkai"""
    return [(i, j, round(t, 1)) for i in range(len(K)) for j in range(i + 1, len(K)) for t in [(K[i][1] + K[j][1]) / 2 - jarak_batang(K[i][0], K[j][0])] if t > longgar]


def kaki_bersusun(atas, bawah, h, masuk):
    """{(1 atas / 2 bawah, lapis ke berapa dari muka beton): (sisa beton di ujung kaki, panjang masuk)} kaki 90 derajat besi berlapis di ujung balok setinggi h, semuanya tegak: lapis dalam rapat di belakang lapis luar, kaki besi bawah di belakang kaki besi atas.
    atas dan bawah: [(tinggi sumbu batang dari muka bawah balok, diameter, panjang kaki luar ke luar)] urut dari muka beton. masuk: panjang masuk lapis paling luar. Sisanya kurang dari selimut: kakinya nggak muat tegak dan harus direbahkan ke samping"""
    o, depan = {}, 0
    for no, L in ((1, atas), (2, bawah)):
        for i, (z, d, k) in enumerate(L): o[no, i + 1] = (z + d / 2 - k if no == 1 else h - (z - d / 2 + k), max(0, masuk - depan)); depan += d
    return o


# ------------------------------------------------------------------ bentuk besi
def bentuk(d, sisi, sudut=None, kait=(None, None), tutup=False, sengkang=False, **x):
    """sisi: panjang tiap sisi luar ke luar, urut dari satu ujung. sudut: belokan antar sisi dalam derajat, + ke kiri, - ke kanan. kait: [sudut, ekor] di ujung awal dan akhir.
    tutup=True buat sengkang kotak, sisi cukup [lebar, tinggi]"""
    s = [float(v) for v in sisi]
    if tutup: s = [s[0], s[1], s[0], s[1]]; sudut = [90, 90, 90]
    return dict(d=d, sisi=s, sudut=list(sudut) if sudut is not None else [90] * (len(s) - 1), kait=[list(k) if k else None for k in kait], tutup=tutup, sengkang=sengkang, **x)


def lurus(d, L): return bentuk(d, [L])
def berkaki(d, L, kiri=None, kanan=None, kaki=None):
    """besi utama lurus dengan kait 90 derajat di ujung yang diminta. L diukur luar ke luar"""
    k = kaki or kaki90(d); s = ([k] if kiri else []) + [L] + ([k] if kanan else []); return bentuk(d, s, [-90] * (len(s) - 1))


def engkol(b, jarak, maju, turun):
    """besi lurus atau berkaki yang di tengahnya ditekuk turun, misalnya besi atas balok yang ujungnya lebih rendah. jarak: dari ujung kiri sisi panjangnya ke titik tekuk pertama, maju dan turun: datar dan tegak antara dua titik tekuk"""
    m = b["sisi"].index(max(b["sisi"])); a = round(math.degrees(math.atan2(turun, maju)), 1); s = b["sisi"][:m] + [float(jarak), round(math.hypot(maju, turun)), b["sisi"][m] - jarak - maju] + b["sisi"][m + 1:]
    return {**b, "sisi": s, "sudut": b["sudut"][:m] + [-a, a] + b["sudut"][m:], "engkol": [m, maju, turun]}


def takik(b, jarak, maju, datar, turun):
    """besi lurus atau berkaki yang di tengahnya turun lewat bawah takikan beton lalu naik lagi. jarak: dari ujung kiri sisi panjangnya ke titik tekuk pertama, maju: datar tiap lereng, datar: bagian yang lurus di bawah takikan"""
    m = b["sisi"].index(max(b["sisi"])); a = round(math.degrees(math.atan2(turun, maju)), 1); l = round(math.hypot(maju, turun)); s = b["sisi"][:m] + [float(jarak), l, datar, l, b["sisi"][m] - jarak - 2 * maju - datar] + b["sisi"][m + 1:]
    return {**b, "sisi": s, "sudut": b["sudut"][:m] + [-a, a, a, -a] + b["sudut"][m:], "takik": [m, maju, datar, turun]}


def panjang(b):
    """panjang garis tengah besi: bagian lurus tiap sisi ditambah busur tekukan di jari-jari tengah. Persis, belum dibulatin"""
    d = b["d"]; r = dalam(d, b["sengkang"]) / 2; busur = lambda s: (r + d / 2) * math.radians(abs(s)); kurang = lambda s: (r + d) * min(1.0, math.tan(math.radians(min(abs(s), 90)) / 2))
    L = sum(b["sisi"]) + sum(busur(s) - 2 * kurang(s) for s in b["sudut"]); return L + sum(busur(k[0]) + k[1] - kurang(k[0]) for k in b["kait"] if k)


def potong(b): p = 5 if b["sengkang"] else 10; return int(math.ceil(panjang(b) / p - 1e-6) * p)


def cek_bentuk(b):
    """daftar yang nggak bisa dibengkok: sisi lebih pendek dari tekukannya, atau lebih panjang dari batang"""
    o = []; R = luar(b["d"], b["sengkang"]); t = [abs(k[0]) if k else 0 for k in b["kait"]]; S = [t[0]] + [abs(s) for s in b["sudut"]] + [t[1]]
    for i, s in enumerate(b["sisi"]):
        butuh = sum(R * min(1.0, math.tan(math.radians(min(a, 90)) / 2)) for a in S[i:i + 2])
        if s < butuh - 1: o.append("sisi %d lebih pendek dari tekukannya (%.0f)" % (s, butuh))
    if potong(b) > STOK: o.append("panjang potong %d lebih dari batang %d" % (potong(b), STOK))
    return o


# ------------------------------------------------------------------ jumlah sengkang
def posisi_sengkang(L, s1, s2, rapat=False, awal=50, tumpuan=0):
    """[(jarak dari muka tumpuan kiri, 1 tumpuan atau 2 lapangan)] tiap sengkang di satu bentang bersih L. Mulai 50 dari muka tumpuan, tumpuan = seperempat bentang tiap ujung. rapat=True buat kantilever.
    tumpuan: daerah rapat paling pendek, isi 2 kali tinggi balok (SNI 2847:2019 pasal 18.4.2.4). Yang dipakai yang lebih panjang dari itu dan seperempat bentang. Kalau s1 sama dengan s2 nggak ada bedanya, jadi nggak dihitung"""
    rata = lambda n, a, b, j: [(a + (b - a) * i / max(n - 1, 1) if n > 1 else (a + b) / 2, j) for i in range(n)]
    if L <= 2 * awal: return rata(max(1, round(L / max(s1, 1))), L / 4, L * 3 / 4, 1)
    k = max(1, math.ceil((max(L / 4, tumpuan if s1 != s2 else 0) - awal) / s1 - 1e-9) + 1); u = awal + (k - 1) * s1; g = L - 2 * u
    if rapat or g <= s1: return rata(math.ceil((L - 2 * awal) / s1 - 1e-9) + 1, awal, L - awal, 1)
    m = max(0, math.ceil(g / s2 - 1e-9) - 1); return [(awal + i * s1, 1) for i in range(k)] + [(u + g * (i + 1) / (m + 1), 2) for i in range(m)] + [(L - u + i * s1, 1) for i in range(k)]


def sengkang_balok(L, s1, s2, rapat=False, awal=50, tumpuan=0):
    """(tumpuan, lapangan) jumlah sengkang di satu bentang bersih L"""
    j = [q[1] for q in posisi_sengkang(L, s1, s2, rapat, awal, tumpuan)]; return j.count(1), j.count(2)


def zona_kolom(bersih, sendi=(), umin=500):
    """daerah kolom dari bawah ke atas: [(dari, sampai, 1 tumpuan atau 2 lapangan)]. bersih: bagian di antara balok. sendi: bagian yang ketemu balok, sengkangnya ikut tumpuan"""
    o = []
    for p, q in bersih:
        L = q - p; u = max(umin, L / 4); o += [(p, q, 1)] if L <= 2 * u else [(p, p + u, 1), (p + u, q - u, 2), (q - u, q, 1)]
    o += [(p, q, 1) for p, q in sendi if q > p]; o.sort(); r = []
    for p, q, j in o:
        if r and r[-1][2] == j and p <= r[-1][1] + 1: r[-1][1] = max(r[-1][1], q)
        else: r.append([p, q, j])
    return [tuple(v) for v in r]


def posisi_sengkang_kolom(zona, s1, s2, awal=50):
    """[(tinggi, 1 tumpuan atau 2 lapangan)] tiap sengkang kolom dari bawah ke atas, dari hasil zona_kolom. Yang pertama dan terakhir berjarak awal dari ujung kolomnya, dan di batas dua daerah yang jaraknya beda selalu ada satu.
    Daerah yang jaraknya sama disatuin dulu. Kalau tiap daerah dibulatin sendiri, jumlahnya lebih satu atau dua dari yang muat di tinggi kolomnya"""
    R = []
    for p, q, j in zona:
        s = s1 if j == 1 else s2
        if R and R[-1][2] == s: R[-1][1] = q
        else: R.append([p, q, s])
    if R[-1][1] - R[0][0] <= 2 * awal: return [((R[0][0] + R[-1][1]) / 2, 1)]
    R[0][0] += awal; R[-1][1] -= awal; R = [r for r in R if r[1] > r[0] + 1e-6]; o = [R[0][0]]
    for p, q, s in R: n = math.ceil((q - p) / s - 1e-9); o += [p + (q - p) * (i + 1) / n for i in range(n)]
    return [(z, min(j for p, q, j in zona if p - 1 <= z <= q + 1)) for z in o]


def sengkang_kolom(zona, s1, s2, awal=50):
    """(tumpuan, lapangan) sepanjang kolom dari hasil zona_kolom"""
    j = [q[1] for q in posisi_sengkang_kolom(zona, s1, s2, awal)]; return j.count(1), j.count(2)


# ------------------------------------------------------------------ besi balok, satu garis lurus bisa beberapa balok
def deret_balok(D, selimut=40, ujung=50, fc=25, fy=400, stok=STOK, bulat=50):
    """D: balok segaris, urut. Tiap balok: nama, x0, x1, y0 (bawah), y1 (atas), atas (n, d), bawah (n, d), ds (diameter sengkang), tumpuan [(dari, sampai, tinggi balok penumpu atau None kalau kolom)],
    bebas (kiri, kanan), muat (jumlah besi atas dan bawah yang masih muat di betonnya), bentang [(dari, sampai)] bersih. datar (kiri, kanan), boleh nggak ada: panjang kaki mendatar besi atas di ujung itu,
    buat tumpuan tipis yang kaitnya nggak cukup: kakinya masuk ke balok melintang di ujung itu.
    batas, boleh nggak ada: {(no, True kalau ujung kanan): (letak ujung besi, "kait" atau "bebas")} buat ujung yang betonnya nggak sampai ke tepi jauh penumpu: penumpunya lebih tipis, lebih sempit, atau geser dari baloknya. Letaknya dari cek_keluar_beton. Di ujung itu besinya berhenti, nggak diterusin ke balok sebelah.
    dalam_lurus, boleh nggak ada: {(no, True kalau ujung kanan): jumlah batang} buat balok tipis yang besinya berlapis dan penumpunya nggak lebih lebar dari baloknya: kait 180 derajat lapis dalam nggak muat di belakang kait lapis luar, jadi sekian batang ujungnya lurus dan berhenti di belakang ekor kait itu. Berlaku juga buat kaki 90 derajat yang terlalu banyak buat satu penumpu. Yang boleh lurus dicek dulu pakai kait_bentrok dan momen di muka tumpuannya.
    mundur, boleh nggak ada: {(no, True kalau ujung kanan): mm} buat kaki atau kait yang berdiri di belakang kaki besi lain (besi bawah di belakang besi atas): besinya berhenti sekian sebelum tempat biasanya, jadi batangnya ikut lebih pendek dan bisa masuk.
    sela, boleh nggak ada, dibaca dari balok pertama: batang yang dua ujungnya berkait atau berkaki dipotong sekian lebih pendek, ruang buat masukin dan geser batangnya di antara dua penumpu.
    Hasil: [dict(no 1 atas / 2 bawah, n, d, x0, x1, kiri, kanan, balok [nama], bentuk, sambung)]. kiri dan kanan: "kait", "lurus", "lewatan", "bebas", atau "dalam" (lurus di belakang kait lapis luar).
    Besi yang jumlahnya sama di balok sebelahnya diterusin lewat tumpuan. Besi lebihnya masuk balok sebelah sepanjang penyaluran kalau muat, kalau nggak dikait di tumpuan.
    Panjang ujung ke ujung dibikin kelipatan bulat dengan nerusin ujung lurusnya. Yang dua ujungnya berkait kelipatan 10, jadi panjang masuknya kurang paling banyak 5"""
    o = []; N = len(D)
    def taraf(q, no, d): c = selimut + q.get("ds", 8) + d / 2; return q["y1"] - c if no == 1 else q["y0"] + c        # tinggi sumbu besi atas atau bawah
    def tump(i, kanan):
        t = [q for q in D[i]["tumpuan"] if (q[1] >= D[i]["x1"] - 30 if kanan else q[0] <= D[i]["x0"] + 30)]; return (t[-1] if kanan else t[0]) if t else None
    for no, kunci, lv in ((1, "atas", "y1"), (2, "bawah", "y0")):
        batas = lambda m, kanan: (D[m].get("batas") or {}).get((no, kanan))
        nyambung = [abs(D[i][lv] - D[i + 1][lv]) <= 10 and D[i][kunci][1] == D[i + 1][kunci][1] and not batas(i, True) and not batas(i + 1, False) for i in range(N - 1)]; R = {}
        for k in range(1, max(q[kunci][0] for q in D) + 1):
            i = 0
            while i < N:
                if D[i][kunci][0] < k: i += 1; continue
                j = i
                while j + 1 < N and nyambung[j] and D[j + 1][kunci][0] >= k: j += 1
                R[(i, j)] = R.get((i, j), []) + [k]; i = j + 1
        for (i, j), urut in sorted(R.items()):
            n = len(urut); d = D[i][kunci][1]; ld = masuk(d, fc, fy, no == 1); bagian = []
            def akhir(m, sebelah, kanan):
                """(posisi ujung, cara, berapa batang) di ujung kanan atau kiri. m: balok terakhir, sebelah: balok berikutnya di garis yang sama atau None"""
                s = 1 if kanan else -1; t = tump(m, kanan)
                if batas(m, kanan): return [(*batas(m, kanan), n)]
                if t is None: return [(D[m]["x1"] - selimut if kanan else D[m]["x0"] + selimut, "bebas" if D[m]["bebas"][1 if kanan else 0] else "kait", n)]
                muka, jauh = (t[0], t[1]) if kanan else (t[1], t[0]); dalam_ = abs(jauh - muka) - ujung
                if dalam_ >= ld: return [(muka + s * ld, "lurus", n)]
                kait = (muka + s * (dalam_ - (D[m].get("mundur") or {}).get((no, kanan), 0)), "kait")
                if sebelah is None: return [(*kait, n)]
                q = D[sebelah]; y = taraf(D[m], no, d); ada = q["y0"] + selimut - 10 <= y - d / 2 and y + d / 2 <= q["y1"] - selimut + 10; panjang_ = abs((q["x1"] if kanan else q["x0"]) - muka) - ujung
                if not ada or panjang_ < ld: return [(*kait, n)]          # besinya bakal keluar dari beton balok sebelah
                r = min([n] + [max(0, q["muat"][i] - q[k][0]) for i, k in enumerate(("atas", "bawah")) if abs(taraf(q, i + 1, q[k][1]) - y) <= 35]); return [(muka + s * ld, "lurus", r)] * (r > 0) + [(*kait, n - r)] * (n > r)
            def pisah(U, m, kanan):
                """batang lapis dalam yang ujungnya lurus dipisah dari yang berkait. Lapis dalam = nomor urut paling belakang"""
                c = sum(k > D[m][kunci][0] - (D[m].get("dalam_lurus") or {}).get((no, kanan), 0) for k in urut); o_ = []
                for x, cara, q in U: t = min(q, c) if cara == "kait" else 0; c -= t; o_ += [[x, cara, q - t]] * (q > t) + [[x + (-1 if kanan else 1) * belakang_ekor(d), "dalam", t]] * (t > 0)
                return o_
            ki, ka = pisah(akhir(i, i - 1 if i else None, False), i, False), pisah(akhir(j, j + 1 if j + 1 < N else None, True), j, True); a = b = 0
            while a < len(ki) and b < len(ka):                        # pasangin ujung kiri dan kanan
                m = min(ki[a][2], ka[b][2]); bagian.append((m, ki[a][0], ki[a][1], ka[b][0], ka[b][1])); ki[a][2] -= m; ka[b][2] -= m; a += not ki[a][2]; b += not ka[b][2]
            def kait_di(m, kanan):
                """sudut kait di ujung itu: besi atas ikut yang lebih rendah antara balok dan balok penumpunya"""
                t = tump(m, kanan); q = D[m]; h = q["y1"] - q["y0"]; dt = (q.get("datar") or (None, None))[1 if kanan else 0]
                if dt and no == 1: return -dt                                # kaki mendatar sepanjang dt
                return sudut_kait(d, min(h, t[2]) if no == 1 and t and len(t) > 2 and t[2] else h, q.get("ds", 8), selimut)
            for m, x0, c0, x1, c1 in bagian:
                for r in _pecah(D, i, j, no, m, d, x0, c0, x1, c1, (kait_di(i, False), kait_di(j, True)), ld, lewatan(d, fc, fy, no == 1), stok, bulat): o.append(dict(no=no, d=d, balok=[q["nama"] for q in D[i:j + 1]], **r))
    return o


def belakang_ekor(d, sela=20): return round((7 * d / 2 + ekor(d, 180) + sela) / 10) * 10      # jarak ujung besi lurus lapis dalam dari ujung kait 180 derajat lapis luarnya: D13 130
def _kaki_bebas(D, d, selimut=40): return min(kaki90(d), max(luar(d), D["y1"] - D["y0"] - 2 * selimut))
def _bulatkan(x0, c0, x1, c1, k, sela=0):
    """panjang ujung ke ujung jadi kelipatan k. Dua ujung berkait: kelipatan 10 saja, supaya kaitnya nggak ketarik keluar dari tumpuan yang tipis"""
    L = x1 - x0; a, b = c0 in ("lurus", "lewatan"), c1 in ("lurus", "lewatan")
    if not a and not b: k = min(k, 10); t = (L - math.floor((L - (sela if c0 == c1 == "kait" else 0)) / k + 1e-6) * k) / 2; return x0 + t, x1 - t
    t = math.ceil(L / k - 1e-6) * k - L; return (x0 - t / 2, x1 + t / 2) if a and b else (x0 - t, x1) if a else (x0, x1 + t)


def _pecah(D, i, j, no, n, d, x0, c0, x1, c1, sudut, ld, lap, stok, bulat):
    """satu ruas besi jadi satu batang, atau dua batang kalau lebih dari panjang batang. Dipotong di kolom yang lebarnya cukup buat dua-duanya masuk penuh. Kalau nggak ada, dilewatkan: besi atas di tengah bentang, besi bawah di tumpuan, digilir"""
    def buat(a, ca, b, cb):
        a, b = _bulatkan(a, ca, b, cb, bulat, D[0].get("sela", 0)); kaki = [_kaki_bebas(q, d) if c == "bebas" and no == 1 else -u if c == "kait" and u < 0 else kaki90(d) if c == "kait" and u == 90 else None for c, q, u in ((ca, D[i], sudut[0]), (cb, D[j], sudut[1]))]
        s = [v for v in (kaki[0], b - a, kaki[1]) if v]; kt = [[180, ekor(d, 180)] if c == "kait" and u == 180 else None for c, u in ((ca, sudut[0]), (cb, sudut[1]))]
        return dict(x0=a, x1=b, kiri=ca, kanan=cb, datar=tuple(c == "kait" and u < 0 for c, u in ((ca, sudut[0]), (cb, sudut[1]))), bentuk=bentuk(d, s, [-90] * (len(s) - 1), kt))
    b = buat(x0, c0, x1, c1)
    if potong(b["bentuk"]) <= stok: return [dict(b, n=n, sambung=[])]
    lebar_ = sorted((abs((t[0] + t[1]) / 2 - (x0 + x1) / 2), t) for q in D[i:j + 1] for t in q["tumpuan"] if t[1] - t[0] >= ld + 20 and x0 < t[0] and t[1] < x1)
    for _, t in lebar_:                                                    # di kolom lebar dua-duanya masuk penuh, jadi nggak perlu digilir
        P = [buat(x0, c0, t[0] + ld, "lurus"), buat(t[1] - ld, "lurus", x1, c1)]
        if all(potong(q["bentuk"]) <= stok for q in P): return [dict(q, n=n, sambung=[]) for q in P]
    B = [v for q in D[i:j + 1] for v in q.get("bentang", [(q["x0"], q["x1"])])]; T = [((p + q) / 2, q - p) for p, q in B] if no == 1 else [((t[0] + t[1]) / 2, t[1] - t[0]) for g in D[i:j + 1] for t in g["tumpuan"]]
    calon = sorted({round(t) for t, L in T if x0 + lap < t < x1 - lap and max(t + lap / 2 - x0, x1 - t + lap / 2) + 450 <= stok and (no == 2 or L >= lap)}, key=lambda t: abs(t - (x0 + x1) / 2))
    if not calon: raise ValueError("besi %s perlu disambung lebih dari sekali: %.0f" % ("atas" if no == 1 else "bawah", x1 - x0))
    calon = calon[:2] if n > 1 else calon[:1]; o = []
    for g, t in enumerate(calon):
        m = n // len(calon) + (g < n % len(calon))
        if m: o += [dict(q, n=m, sambung=[t]) for q in (buat(x0, c0, t + lap / 2, "lewatan"), buat(t - lap / 2, "lewatan", x1, c1))]
    return o


# ------------------------------------------------------------------ pemeriksa letak dan tahap besi
def titik_besi(P, langkah=40):
    """titik rapat di sepanjang sumbu besi. P: [(x, y, z)] ujung dan titik tekuknya"""
    o = [tuple(P[0])]
    for a, b in zip(P, P[1:]): n = max(1, math.ceil(math.dist(a, b) / langkah)); o += [tuple(a[k] + (b[k] - a[k]) * i / n for k in (0, 1, 2)) for i in range(1, n + 1)]
    return o


def bidang(g, z0, z1, sela=5):
    """beton yang denahnya bukan kotak (plat bersudut banyak atau berlubang) buat tahap_pasang. g: bidang shapely"""
    from shapely.geometry import Point
    from shapely.prepared import prep
    q = prep(g.buffer(-sela)); return lambda p: z0 + sela < p[2] < z1 - sela and q.contains(Point(p[0], p[1]))


def tahap_pasang(titik, tahap, beton, sela=5):
    """(tahap, nama beton) paling awal satu besi harus dipasang: tahap cor bagiannya sendiri, atau tahap beton lain yang dimasukinya kalau beton itu dicor lebih dulu.
    titik: dari titik_besi. beton: [(nama, tahap, (x0, y0, z0, x1, y1, z1) atau fungsi dari bidang())]. sela: beton yang cuma kena kulitnya nggak dihitung"""
    o = (tahap, None)
    for n, t, k in beton:
        if t < o[0] and any(k(p) if callable(k) else all(k[i] + sela < p[i] < k[i + 3] - sela for i in (0, 1, 2)) for p in titik): o = (t, n)
    return o


def cek_tahap(besi, beton, sela=5):
    """besi yang tahap pasangnya kelewat: ujungnya masuk beton yang waktu itu udah keras. besi: [(nama, tahap pasang, P)]. Hasil: [tulisan], kosong kalau bener"""
    o = []
    for n, t, P in besi:
        a, b = tahap_pasang(titik_besi(P), t, beton, sela)
        if a < t: o.append("%s dipasang tahap %d, padahal masuk %s yang dicor tahap %d" % (n, t, b, a))
    return o


# ------------------------------------------------------------------ pemeriksa isi tabel. Semuanya ngasih [tulisan], kosong kalau bener
def cek_sama(daftar, apa="level"):
    """satu benda cuma boleh punya satu nilai di semua lembar, misalnya muka atas satu balok atau diameter satu nomor besi. daftar: [(benda, nilai persis seperti yang tertulis, lembar)]. Yang dibandingin tulisannya, jadi pembulatan yang beda juga ketangkep"""
    o = {}
    for k, v, l in daftar: o.setdefault(k, {}).setdefault(v, set()).add(l)
    return ["%s %s beda: %s" % (apa, k, ", ".join("%s di %s" % (v, "/".join(sorted(L))) for v, L in q.items())) for k, q in o.items() if len(q) > 1]


def cek_nomor(baris, boleh=()):
    """di satu elemen, satu nomor besi cuma boleh satu bentuk dan satu panjang, supaya label ikatannya nggak ketuker. baris: [(elemen, nomor, isi)], isi = yang beda kalau besinya beda, misalnya (diameter, sisi, potong). Besi yang panjangnya memang beda tiap batang ditaruh di satu baris, bukan di dua baris bernomor sama. boleh: [(elemen, nomor)] yang labelnya ditambah letak, dan aturannya ditulis di lembar itu"""
    o = {}
    for e, n, isi in baris: o.setdefault((e, n), set()).add(isi)
    return ["%s nomor %s dipakai %d besi yang beda" % (e, n, len(q)) for (e, n), q in o.items() if len(q) > 1 and (e, n) not in boleh]


def cek_lurus(daftar):
    """besi lurus tanpa kait cuma punya satu ukuran: yang di gambarnya harus sama dengan panjang potongnya. 1876 di gambar dan 1880 di kolom potong bikin tukang milih salah satu. daftar: [(nama, bentuk, potong)]"""
    return ["%s: di gambar %g, potong %g" % (n, b["sisi"][0], p) for n, b, p in daftar if len(b["sisi"]) == 1 and not any(b["kait"]) and abs(b["sisi"][0] - p) > .5]


def batas_sengkang(daerah, awal=50):
    """(paling sedikit, paling banyak) jumlah sengkang yang cocok sama jaraknya. daerah: [(panjang mm, jarak mm)] urut dari satu ujung, semuanya panjang bersih. Yang pertama dan terakhir berjarak awal dari ujungnya.
    Paling sedikit: tiap sengkang ditaruh sejauh mungkin dari yang sebelumnya, tapi nggak lebih dari jarak daerah yang dilewatinya. Paling banyak: tiap daerah dibulatin ke atas sekali, daerah yang jaraknya sama dihitung nyambung"""
    L = sum(l for l, _ in daerah); R = []; batas = []; x = 0
    for l, s in daerah:
        batas.append((x, x + l, s)); x += l
        if R and R[-1][1] == s: R[-1][0] += l
        else: R.append([l, s])
    if L <= 2 * awal: return 1, max(1, math.ceil(L / min(s for _, s in daerah) - 1e-9))      # celah sempit di antara dua tumpuan
    for i in (0, -1):
        s = awal
        while len(R) > 1 and R[i][0] <= s: s -= R.pop(i)[0]
        R[i][0] -= s
    def maju(x):                                                           # letak paling jauh buat sengkang berikutnya
        y = x + max(s for _, _, s in batas)
        for p, q, s in batas:
            if p < y - 1e-6 and q > x + 1e-6: y = min(y, max(p, x + s))
        return y
    x, n = awal, 1
    while x < L - awal - 1e-6: x = max(maju(x), x + 1); n += 1
    return n, 1 + sum(math.ceil(l / s - 1e-9) for l, s in R if l > 1e-6)


def cek_jumlah_sengkang(D, awal=50):
    """jumlah sengkang di tabel harus pas sama tinggi kolom atau bentang baloknya. Kurang: jaraknya lebih renggang dari rencana. Lebih: nggak muat di jarak itu, biasanya karena tiap daerah dibulatin sendiri atau tinggi kolomnya salah ambil. D: [(nama, jumlah di tabel, daerah)], daerah sama dengan batas_sengkang"""
    o = []
    for nama, n, daerah in D:
        a, b = batas_sengkang(daerah, awal); L = sum(l for l, _ in daerah)
        if not a <= n <= b: o.append("%s: %d sengkang di tabel, yang pas buat panjang %d %s" % (nama, n, round(L), "%d" % a if a == b else "%d sampai %d" % (a, b)))
    return o


def cek_keluar_beton(besi, beton, longgar=3, langkah=60):
    """besi yang nembus muka beton, atau selimutnya kurang dari rencana, termasuk di ujungnya. Tiap titik di sumbu batang dicoba ke enam arah sejauh setengah diameter + selimut. Di ujung batang, ke arah terusannya, cukup sejauh selimut ujungnya.
    besi: [(nama, diameter, selimut, P)], P = [(x, y, z)] ujung dan titik tekuknya. selimut: satu angka, atau (samping, ujung) kalau ujungnya beda, misalnya besi balok yang sampingnya masih dikurung sengkang. beton: [(nama, tahap, kotak atau fungsi bidang())] kayak di cek_tahap, semua beton yang nyambung ikut dimasukin, yang lama juga. longgar: mm yang nggak dihitung. Hasilnya satu kalimat per batang, di titik yang paling parah"""
    o = []
    for nama, d, c, P in besi:
        c, cu = c if isinstance(c, (list, tuple)) else (c, c); r = d / 2 + c; arah = {0: [a - b for a, b in zip(P[0], P[1])], -1: [a - b for a, b in zip(P[-1], P[-2])]}; lo, hi = ([f(p[i] for p in P) + s * r for i in (0, 1, 2)] for f, s in ((min, -1), (max, 1)))
        K = [k for _, _, k in beton if callable(k) or all(k[i] <= hi[i] and k[i + 3] >= lo[i] for i in (0, 1, 2))]; parah = None
        def ada(p, i, j): q = list(p); q[i] += j; return any(k(q) if callable(k) else all(k[m] - 1e-6 <= q[m] <= k[m + 3] + 1e-6 for m in (0, 1, 2)) for k in K)
        Q = titik_besi(P, langkah)
        for n, p in enumerate(Q):
            v = arah[0] if n == 0 else arah[-1] if n == len(Q) - 1 else None
            for i in (0, 1, 2):
                for s in (-1, 1):
                    lurus_ = v is not None and s * v[i] > .7 * math.hypot(*v); g, b = (0, cu) if lurus_ else (d / 2, c)      # di ujung batang nggak ada setengah diameter ke arah terusannya
                    if ada(p, i, s * max(0, g + b - longgar)): continue
                    u = next((t for t in range(int(g + b - longgar), -1, -1) if ada(p, i, s * t)), -d) - g
                    if parah is None or u - b < parah[0] - parah[3]: parah = (u, "XYZ"[i] + "-+"[s > 0], p, b)
        if parah: o.append("%s: %s ke arah %s di titik %d, %d, %d" % (nama, "keluar dari beton" if parah[0] < 0 else "selimutnya %d, rencananya %d," % (round(parah[0]), parah[3]), parah[1], *(round(v) for v in parah[2])))
    return o


def cek_stek(D):
    """stek harus muat di kolomnya, dan cukup panjang buat lewatan. D: [(nama, panjang stek dari alas kolomnya, panjang yang muat dari alas yang sama, lewatan dari rumus)]. Yang muat = sampai puncak besi kolomnya, atau puncak betonnya dikurangi selimut. Kolom yang lebih pendek dari lewatan: steknya sepanjang yang muat"""
    o = []
    for nama, s, m, l in D:
        if s > m + .5: o.append("%s: stek %d nggak muat, di kolomnya cuma ada %d" % (nama, s, m))
        elif s < min(l, m) - .5: o.append("%s: stek %d kurang, harusnya %d" % (nama, s, min(l, m)))
    return o


# ------------------------------------------------------------------ jaring besi plat
def jaring(loops, arah, jarak, awal=50):
    """garis besi di dalam bidang plat. arah "X" besinya sejajar X. Hasil: [(posisi, dari, sampai)], mulai 50 dari tepi"""
    from kertas import batas, potong_ruas
    x0, y0, x1, y1 = batas(loops); a, b = (y0, y1) if arah == "X" else (x0, x1); n = max(1, math.ceil((b - a - 2 * awal) / jarak - 1e-9) + 1); s = (b - a - 2 * awal) / max(1, n - 1); o = []
    for i in range(n):
        c = a + awal + i * s + .013
        for p, q in potong_ruas(loops, (x0 - 1, c), (x1 + 1, c)) if arah == "X" else potong_ruas(loops, (c, y0 - 1), (c, y1 + 1)):
            u, v = (p[0], q[0]) if arah == "X" else (p[1], q[1]); o.append((c, min(u, v), max(u, v)))
    return o


# ------------------------------------------------------------------ baris BBS
def baris(b, no, per, el, n=1, **x):
    """satu baris: bentuk b, nomor besi, jumlah per elemen, daftar elemen atau jumlah elemen"""
    L = potong(b); return dict(b=b, no=no, per=per, el=list(el) if isinstance(el, (list, tuple)) else [el], n=n, total=per * n, potong=L, berat=per * n * L / 1000 * KG[b["d"]], **x)


def kunci(b): return (b["d"], tuple(round(v) for v in b["sisi"]), tuple(b["sudut"]), tuple(tuple(k) if k else None for k in b["kait"]), b["tutup"])
def gabung(R, sama=("no", "per", "tahap")):
    """baris yang bentuk, nomor, dan jumlah per elemennya sama dijadiin satu, elemennya dikumpulin"""
    o = {}
    for r in R:
        k = (kunci(r["b"]), *(r.get(a) if not isinstance(r.get(a), list) else tuple(r[a]) for a in sama))
        if k in o: q = o[k]; q["el"] = q["el"] + [e for e in r["el"] if e not in q["el"]]; q["n"] += r["n"]; q["total"] += r["total"]; q["berat"] += r["berat"]
        else: o[k] = dict(r, el=list(r["el"]))
    return list(o.values())


def rekap(R):
    """{diameter: [total mm, kg, jumlah potong]}"""
    o = {}
    for r in R: q = o.setdefault(r["b"]["d"], [0, 0.0, 0]); q[0] += r["total"] * r["potong"]; q[1] += r["berat"]; q[2] += r["total"]
    return dict(sorted(o.items()))


# ------------------------------------------------------------------ potong batang 12 m
def isi_terbaik(muat, C, kelipatan=5, ragam=None, bebas=()):
    """isian paling penuh dari sisa potongan C {panjang: jumlah} ke ruang sepanjang muat. Hasil (terisi, {panjang: jumlah}). Potongan panjang didahulukan. ragam: paling banyak berapa panjang yang beda, yang ada di `bebas` nggak dihitung"""
    if ragam is not None: return _isi_ragam(muat, C, kelipatan, ragam, bebas)
    m = muat // kelipatan; topeng = (1 << (m + 1)) - 1; I = sorted(((L, c) for L, c in C.items() if c and L <= muat), reverse=True); R = [1]
    for L, c in I:
        u = L // kelipatan; a = r = R[-1]
        for _ in range(min(c, m // u)):
            r = (r << u) & topeng
            if not r: break
            a |= r
        R.append(a)
    t = R[-1].bit_length() - 1; o = {}; sisa = t
    for i in range(len(I), 0, -1):
        L, c = I[i - 1]; u = L // kelipatan
        for k in range(min(c, sisa // u) + 1):
            if R[i - 1] >> (sisa - k * u) & 1:
                if k: o[L] = k
                sisa -= k * u; break
    return t * kelipatan, o


def _isi_ragam(muat, C, kelipatan, ragam, bebas):
    """isi_terbaik yang panjang bedanya dibatasi. R[i][j]: panjang yang bisa terisi dari i ukuran pertama dengan j ukuran yang dihitung"""
    m = max(0, muat) // kelipatan; topeng = (1 << (m + 1)) - 1; I = sorted(((L, c) for L, c in C.items() if c and L <= muat), reverse=True); R = [[1] + [0] * ragam]
    for L, c in I:
        u = L // kelipatan; a = list(R[-1]); g = L not in bebas
        for j in range(ragam + 1):
            if j + g > ragam: break
            r = R[-1][j]
            for _ in range(min(c, m // u)):
                r = (r << u) & topeng
                if not r: break
                a[j + g] |= r
        R.append(a)
    t, j = max((R[-1][j].bit_length() - 1, -j) for j in range(ragam + 1) if R[-1][j]); j = -j; o = {}; sisa = t
    for i in range(len(I), 0, -1):
        L, c = I[i - 1]; u = L // kelipatan; g = L not in bebas
        if R[i - 1][j] >> sisa & 1: continue
        k = next(k for k in range(1, min(c, sisa // u) + 1) if j - g >= 0 and R[i - 1][j - g] >> (sisa - k * u) & 1); o[L] = k; sisa -= k * u; j -= g
    return t * kelipatan, o


LEBIH = (60, 120, 200, 300, 450, 600, 900, 1200)                           # sisa per batang yang dicoba diterima, supaya satu pola bisa diulang lebih banyak
BEBAN_POLA = .35                                                          # satu pola lagi dihitung seberat .35 batang: tiap pola minta setelan potong baru


def _ulang(C, stok, lebih, acak_=None, ragam=None):
    """potongan jadi pola yang bisa diulang sebanyak mungkin. Tiap langkah mulai dari potongan terpanjang, lalu dicari ulangan n terbesar yang sisanya masih di bawah `lebih`"""
    C = {L: c for L, c in C.items() if c}; P = []
    while C:
        a = max(C)
        if acak_ and len(C) > 1 and acak_.random() < .3: a = acak_.choice(sorted(C)[-min(5, len(C)):])
        for n in range(C[a], 0, -1):
            M = {L: c // n for L, c in C.items()}; M[a] -= 1; t, q = isi_terbaik(stok - a, M) if ragam is None else isi_terbaik(stok - a, M, ragam=ragam - 1, bebas=(a,))
            if stok - a - t <= lebih or n == 1: break
        q = {**q, a: q.get(a, 0) + 1}; n = min(C[L] // k for L, k in q.items()); P.append((n, dict(sorted(q.items(), reverse=True)))); C = {L: c - n * q.get(L, 0) for L, c in C.items() if c > n * q.get(L, 0)}
    return P


def potong_batang(C, stok=STOK, coba=12, benih=3, ragam=None, beban=BEBAN_POLA, lebih=LEBIH):
    """C {panjang potong: jumlah} jadi pola potong batang utuh: [(jumlah batang, {panjang: jumlah per batang})]. Dicoba berkali-kali dengan urutan beda, dipilih yang batang dan polanya paling sedikit. Benihnya tetap, jadi hasilnya selalu sama. ragam: paling banyak berapa panjang yang beda di satu batang. beban: satu pola lagi dihitung seberat berapa batang. lebih: sisa per batang yang dicoba diterima"""
    if any(L > stok for L in C): raise ValueError("ada potongan lebih panjang dari batang: %d" % max(C))
    r = random.Random(benih); suku = lambda P: sum(len(q) for _, q in P); T = [_ulang(C, stok, v, r if i else None, ragam) for v in lebih for i in range(coba + 1)]
    return min(T, key=lambda P: (round(sum(n for n, _ in P) + beban * len(P), 6), suku(P))) if T and any(C.values()) else []


def rencana_potong(TH, stok=STOK, batas=SISA_PAKAI, ragam=None, sela=0, **x):
    """daftar potong beberapa tahap yang dikerjain berurutan, satu diameter. TH: [(tahap, {panjang: jumlah})] urut waktunya. Sisa sepanjang `batas` ke atas dari tahap sebelumnya dipotong duluan, asal kepakai minimal separuhnya. Batang baru yang isinya sedikit juga dipindah ke sisa kalau muat.
    ragam: paling banyak berapa panjang yang beda di satu batang, biar yang motong nggak salah ukur. sela: sisa paling sedikit di tiap batang, buat tebal mata potong dan potongan yang meleset
    Hasil: dict(pola = [dict(tahap, n, stok, isi, sisa, dari = tahap asal sisanya atau None, lanjut = berapa yang sisanya dipakai tahap lain)], batang = {tahap: batang baru}, sisa = [(panjang, jumlah, tahap)] sisa panjang yang akhirnya nggak kepakai)"""
    gudang, O, batang = [], [], {}; penuh = lambda q: sum(L * k for L, k in q.items())
    for th, C in TH:
        C = {int(L): int(c) for L, c in C.items() if c}; baru = []; o = {}
        def dari_sisa(g, q, n):
            p = o.setdefault((g[0], g[2]["tahap"], tuple(sorted(q.items()))), dict(tahap=th, n=0, stok=g[0], isi=dict(sorted(q.items(), reverse=True)), sisa=g[0] - penuh(q), dari=g[2]["tahap"], lanjut=0)); p["n"] += n; g[1] -= n; g[2]["lanjut"] += n
            if p["sisa"] >= batas: baru.append([p["sisa"], n, p])
        for g in sorted(gudang, key=lambda g: -g[0]):
            while g[1] and C:
                t, q = isi_terbaik(int(g[0] - sela) // 5 * 5, C, ragam=ragam)
                if t < g[0] / 2: break
                n = min([g[1]] + [C[L] // k for L, k in q.items()]); dari_sisa(g, q, n); C = {L: c - n * q.get(L, 0) for L, c in C.items() if c > n * q.get(L, 0)}
        P = [list(q) for q in potong_batang(C, stok - sela, ragam=ragam, **x)]
        while P:                                                               # batang yang isinya muat di sisa yang masih ada nggak usah dibeli
            a = min(P, key=lambda q: penuh(q[1])); g = min((g for g in gudang if g[1] and g[0] >= penuh(a[1]) + sela), key=lambda g: g[0], default=None)
            if not g: break
            n = min(a[0], g[1]); dari_sisa(g, a[1], n); a[0] -= n; P = [q for q in P if q[0]]
        P = [dict(tahap=th, n=n, stok=stok, isi=q, sisa=stok - penuh(q), dari=None, lanjut=0) for n, q in P]; batang[th] = sum(p["n"] for p in P)
        baru += [[p["sisa"], p["n"], p] for p in P if p["sisa"] >= batas]; gudang = [g for g in gudang if g[1]] + baru
        O += sorted(o.values(), key=lambda p: -p["stok"]) + sorted(P, key=lambda p: (-max(p["isi"]), p["sisa"]))
    return dict(pola=O, batang=batang, sisa=[(g[0], g[1], g[2]["tahap"]) for g in sorted(gudang, key=lambda g: -g[0])])


# ================================================================== gambar. Semua letak mm kertas
MERAH = W["besi"]; PITA = "#dfe3e8"                                       # pita abu kebiruan = letak kolom atau balok penumpu
TEPI_BENTUK = 7.6                                                         # ruang di kiri dan kanan sel bentuk buat tulisan kait
koma = lambda v, n=1: "{:,.{}f}".format(v, n).translate({44: ".", 46: ","})
def ribu(v): return "{:,.0f}".format(v).replace(",", ".")


def _sm(): import simbol; return simbol
def _tulis(K, t, x, y, h=None, j="cc", **o):
    with K.lapis("TEKS"), K.tag("bbs"): K.teks(t, x, y, h or H["kecil"], j, **o)
def _garis(K, P, w=None, c=MERAH):
    with K.lapis("BESI"), K.tag("bentuk besi"): K.poli(P, w or G["besi"], c, tutup=False)
def _lengkung(x, y, r, a0, a1, n=8): return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def tulis_kait(k): return "%d° %d" % (k[0], k[1])


def gambar_besi(K, k, b, xa=None, xb=None, naik=False, datar=(False, False)):
    """besi memanjang di satu baris tabel: sisi panjangnya mendatar, di tiap ujung boleh ada satu kaki 90 derajat atau kait 180 derajat. k: kotak sel. xa, xb: letak dua ujungnya, supaya kelihatan di sebelah mana baloknya.
    naik: kakinya ke atas (besi bawah). datar: kaki di ujung itu dipasang mendatar, digambar miring. Panjang tiap sisi ditulis luar ke luar.
    b["u"] = "kanan" atau "kiri": besi U panjang yang dipasang rebah, lengkungnya di ujung itu. Digambar dari atas: dua kaki dan lengkungnya"""
    x0, y0, x1, y1 = k; h, hp = H["kecil"], H["ukuran"]; s = b["sisi"]
    if b.get("u"):
        xa = x0 + TEPI_BENTUK if xa is None else xa; xb = x1 - TEPI_BENTUK if xb is None else xb; d, xt, xo = (-1, xb, xa) if b["u"] == "kanan" else (1, xa, xb); r = .75; y = (y0 + y1) / 2 + (hp + .45) / 2 - r; t = "%d" % s[0]; w = lebar(t, hp) / 2 + .2
        _garis(K, [(xo, y)] + [(xt + d * (r - r * math.sin(math.radians(a))), y + r - r * math.cos(math.radians(a))) for a in range(0, 181, 15)] + [(xo, y + 2 * r)]); _tulis(K, "U %d" % s[1], xt - d * .5, y + r, j="cl" if d < 0 else "cr"); return _tulis(K, t, min(max((xa + xb) / 2, x0 + w), x1 - w), y - (hp / 2 + .45), hp)
    eg = b.get("engkol"); tk = b.get("takik"); m = (eg or tk)[0] if eg or tk else s.index(max(s)); kaki = [s[0] if m == 1 else None, s[-1] if m + (2 if eg else 4 if tk else 0) < len(s) - 1 else None]; kt = b["kait"]; f = 1.85; r = .8
    xa = x0 + TEPI_BENTUK if xa is None else xa; xb = x1 - TEPI_BENTUK if xb is None else xb; v = -1 if naik else 1; y = (y0 + y1) / 2 + v * (hp + .45 - f) / 2 - (.9 if eg or tk else 0); P = []; tr = 1.1 if eg else 0; ya = y
    for i, x, d in ((0, xa, 1), (1, xb, -1)):                              # d: arah dari ujung ke badan besi
        y = ya + tr * i
        if kaki[i] and datar[i]: q = [(x - d * 2.3, y + v * 1.5), (x, y)]; _tulis(K, "%d" % kaki[i], x - d * 2.75, y + v * 1.3, j="cr" if d > 0 else "cl")
        elif kaki[i]: q = [(x, y + v * f), (x, y)]; _tulis(K, "%d" % kaki[i], x - d * .55, y + v * f / 2, j="cr" if d > 0 else "cl")
        elif kt[i]: q = [(x + d * (r + 1.7), y + v * 2 * r)] + [(x + d * (r - r * math.sin(math.radians(a))), y + v * (r + r * math.cos(math.radians(a)))) for a in range(0, 181, 15)]; _tulis(K, tulis_kait(kt[i]), x - d * .5, y + v * r, j="cr" if d > 0 else "cl")
        else: q = [(x, y)]
        if eg and i == 0: l = s[m] + eg[1] + s[m + 2]; e = [xa + (xb - xa) * u / l for u in (s[m], s[m] + eg[1])]; q += [(e[0], ya), (max(e[1], e[0] + 1.1), ya + tr)]
        if tk and i == 0: l = sum(s[m:m + 5]) - s[m + 1] - s[m + 3] + 2 * tk[1]; e = [xa + (xb - xa) * u / l for u in (s[m], s[m] + tk[1], s[m] + tk[1] + tk[2], s[m] + 2 * tk[1] + tk[2])]; q += [(e[0], ya), (e[1], ya + 1.3), (e[2], ya + 1.3), (e[3], ya)]
        P += q if i == 0 else q[::-1]
    _garis(K, P)
    if tk:                                                                 # ruas kiri dan kanan di atas garis, ukuran turunnya di bawah
        for t, a, c in (("%d" % s[m], xa, e[0]), ("%d" % s[m + 4], e[3], xb)): _tulis(K, t, (a + c) / 2, ya - hp / 2 - .45, hp)
        t = "%d, %d, %d. TURUN %d" % (s[m + 1], s[m + 2], s[m + 3], tk[3]); w = lebar(t, h) / 2 + .2; return _tulis(K, t, min(max((e[1] + e[2]) / 2, x0 + w), x1 - w), ya + 1.3 + h / 2 + .5)
    if eg:                                                                 # tiga ruas: sebelum tekukan, miringnya, sesudahnya
        for t, a, c, z in (("%d" % s[m], xa, e[0], ya), ("%d" % s[m + 2], e[1], xb, ya + tr)): _tulis(K, t, (a + c) / 2, z - hp / 2 - .45, hp)
        t = "%d, TURUN %d" % (s[m + 1], eg[2]); kiri = e[0] - .4 - lebar(t, h)       # tekukan yang dekat ujung kiri: tulisannya pindah ke kanan, biar nggak nabrak ukuran kait atau sel sebelahnya
        if kiri < x0 + .3 or (kt[0] or kaki[0]) and kiri < xa + .3: return _tulis(K, t, max(e[0], xa + r + 1.7) + .5, ya + tr + h / 2 + (2 * r + .35 if kt[1] or kaki[1] else .5), j="cl")
        return _tulis(K, t, e[0] - .4, ya + tr + h / 2 + .5, j="cr")
    t = "%d" % s[m]; w = lebar(t, hp) / 2 + .2; _tulis(K, t, min(max((xa + xb) / 2, x0 + w), x1 - w), y - v * (hp / 2 + .45), hp)


def gambar_sengkang(K, k, b, maks=None):
    """sengkang kotak dengan dua kait di pojok kiri atas, atau besi ikat satu batang. Ukurannya luar ke luar"""
    x0, y0, x1, y1 = k; h = H["kecil"]; d1, d2 = b["kait"]; s = b["sisi"]
    if not b["tutup"]: return gambar_bentuk(K, k, b)
    B, T = s[0], s[1]; ruang_t = y1 - y0 - h - 1.6; ruang_l = min(maks or 99, x1 - x0 - 14.5); f = min(ruang_t / T, ruang_l / B); w, t = max(B * f, 2.6), max(T * f, 2.6); cx = x0 + 5.2 + max(w, 2.6) / 2 if maks else (x0 + x1) / 2 - 1.5; a, e, y = cx - w / 2, cx + w / 2, (y0 + y1 - t - h - .5) / 2; z = y + t
    _garis(K, [(a, y), (e, y), (e, z), (a, z), (a, y)]); q = min(1.7, w * .55, t * .55)
    for u in ((a + .75, y), (a, y + .75)): _garis(K, [u, (u[0] + q * .75, u[1] + q * .75)])
    _tulis(K, "%d" % B, cx, z + h / 2 + .4); _tulis(K, "%d" % T, a - .5, (y + z) / 2, j="cr"); _tulis(K, tulis_kait(d1), e + .7, y + h / 2 + .1, j="cl")


def gambar_ikat(K, k, b):
    """besi ikat satu batang lurus dengan kait di dua ujung: tulisan kait di atas ujungnya, panjang sisi di bawah"""
    x0, y0, x1, y1 = k; h = H["kecil"]; c = (x0 + x1) / 2; w = min(10.5, x1 - x0 - 9) / 2; y = (y0 + y1) / 2 - .1; P = []
    for d, kt in ((1, b["kait"][0]), (-1, b["kait"][1])):
        x = c - d * w; e = math.radians(180 - kt[0]) if kt else 0; q = [(x + d * 1.9 * math.cos(e), y + 1.9 * math.sin(e)), (x, y)] if kt else [(x, y)]; P += q if d > 0 else q[::-1]
        if kt: t = tulis_kait(kt); _tulis(K, t, min(max(x, x0 + lebar(t, h) / 2 + .3), c - .6 - lebar(t, h) / 2) if d > 0 else max(min(x, x1 - lebar(t, h) / 2 - .3), c + .6 + lebar(t, h) / 2), y - h / 2 - .55)
    _garis(K, P); _tulis(K, "%d" % b["sisi"][0], c, y + h / 2 + .55)


def sebaris(a, b, h, sela=.45):
    """dua kotak tulisan searah di satu garis yang jaraknya kurang dari sela (mm kertas): kebaca jadi satu angka atau satu kode, walaupun kotaknya nggak numpuk"""
    da, db = (q[2] - q[0] >= q[3] - q[1] for q in (a, b)); i, j = (0, 1) if da else (1, 0)
    return da == db and abs(a[j] + a[j + 2] - b[j] - b[j + 2]) / 2 < h * .6 and max(a[i], b[i]) - min(a[i + 2], b[i + 2]) < sela


def gambar_bentuk(K, k, b, tekan=.42, lebar_=None, luar_=False):
    """bentuk bebas: sisi dan sudutnya diurut, sisi yang pendek dibesarin supaya kelihatan. Nggak berskala, ukurannya yang dibaca. lebar_: lebar gambar yang diincar (mm kertas), dipakai buat U dan L siku yang pendek supaya tulisan dua ujungnya nggak ketemu. b["mulai"]: arah sisi pertama (0 mendatar ke kanan, 90 ke atas). Sudut yang bukan 90 ditulis di tekukannya. luar_: angka semua sisi ditulis di luar bentuknya, supaya dua angka di dalam U yang kecil nggak kebaca jadi satu"""
    x0, y0, x1, y1 = k; h = H["kecil"]; m = max(b["sisi"]); L = [(max(s, 1) / m) ** tekan for s in b["sisi"]]; a = float(b.get("mulai") or 0); P = [(0.0, 0.0)]; A = []
    for i, l in enumerate(L):
        A.append(a); P.append((P[-1][0] + l * math.cos(math.radians(a)), P[-1][1] - l * math.sin(math.radians(a))))
        if i < len(b["sudut"]): a += b["sudut"][i]
    if lebar_ and all(abs(abs(q) - 90) < 1 for q in b["sudut"]):                  # siku semua: boleh ditarik mendatar tanpa ngubah sudutnya
        bw, bh = (max(q) - min(q) for q in zip(*P)); r = min(lebar_, x1 - x0 - 9.5) / max(bw * (y1 - y0 - 5.4) / max(bh, 1e-6), 1e-6)
        if r > 1: P = [(q[0] * r, q[1]) for q in P]
    X, Y = [p[0] for p in P], [p[1] for p in P]; bw, bh = max(X) - min(X), max(Y) - min(Y); rw, rh = x1 - x0 - 9.5, y1 - y0 - 5.4; f = min(rw / max(bw, 1e-6), rh / max(bh, 1e-6)) if bh > 1e-6 else rw; g = lambda p: ((x0 + x1) / 2 + (p[0] - (max(X) + min(X)) / 2) * f, (y0 + y1) / 2 + (p[1] - (max(Y) + min(Y)) / 2) * f)
    Q = [g(p) for p in P]; kepala = []; buntut = []
    for i, kt in enumerate(b["kait"]):
        if not kt: continue
        p = Q[0] if i == 0 else Q[-1]; ar = A[0] + 180 if i == 0 else A[-1]; put = -kt[0] if i == 0 else kt[0]; put = put if b.get("balik") is None else -put; e = math.radians(ar + put); t = (p[0] + 1.7 * math.cos(e), p[1] - 1.7 * math.sin(e))
        if kt[0] >= 180: n = math.radians(ar + (90 if put > 0 else -90)); s_ = (p[0] + 1.3 * math.cos(n), p[1] - 1.3 * math.sin(n)); t = [s_, (s_[0] + 1.7 * math.cos(e), s_[1] - 1.7 * math.sin(e))]
        else: t = [t]
        if i == 0: kepala = t[::-1]
        else: buntut = t
        u = math.radians(ar); w = lebar(tulis_kait(kt), h); _tulis(K, tulis_kait(kt), p[0] + (w / 2 + .7) * (1 if math.cos(u) > .3 else -1 if math.cos(u) < -.3 else 0), p[1] - 1.2 * math.sin(u) - (0 if abs(math.sin(u)) > .3 else 0))
    _garis(K, kepala + Q + buntut); T = []; ruas = list(zip(Q, Q[1:])); semua = kepala + Q + buntut; ruas_ = list(zip(semua, semua[1:])); S = _sm()
    kena = lambda q: 3 * sum(S.kena_kotak(p, e, q) for p, e in ruas_) + 4 * sum(min(q[2], t[2]) - max(q[0], t[0]) > .1 and min(q[3], t[3]) - max(q[1], t[1]) > .1 or sebaris(q, t, h, .6) for t in T) + 5 * (q[0] < x0 + .3 or q[1] < y0 + .3 or q[2] > x1 - .3 or q[3] > y1 - .3)
    miring_ = [(Q[i + 1], "%d°" % round(abs(a)), i) for i, a in enumerate(b["sudut"]) if abs(abs(a) - 90) > 1]
    for q, t, i in miring_:                                                    # sudut: di sisi luar tekukannya dulu, terus keliling
        w = lebar(t, h); r = math.radians((A[i] + A[i + 1]) / 2 - (90 if b["sudut"][i] > 0 else -90)); C = [(q[0] + (w / 2 + .35 + j) * math.cos(r + u), q[1] - (h / 2 + .35 + j) * 1.15 * math.sin(r + u)) for j in (.2, .8, 1.5) for u in (0, .5, -.5, 1, -1, 1.6, -1.6, 2.4, -2.4, 3.14)]; C = [(c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2) for c in C]; k_ = min(C, key=lambda q: (kena(q), C.index(q))); T.append(k_); _tulis(K, t, (k_[0] + k_[2]) / 2, (k_[1] + k_[3]) / 2)
    X_, Y_ = zip(*Q)
    for (p, e), s in zip(ruas, b["sisi"]):
        t = "%d" % s; w = lebar(t, h); mx, my = (p[0] + e[0]) / 2, (p[1] + e[1]) / 2; l = math.dist(p, e) or 1; nx, ny = -(e[1] - p[1]) / l, (e[0] - p[0]) / l; C = []
        for geser_ in (0, .25, -.25, .45, -.45):
            for jauh in (0, .7, 1.6):                                          # yang rapat ke garisnya dulu, di atas atau di bawahnya
                for v in (-1, 1): u = abs(nx) * w / 2 + abs(ny) * h / 2 + .5 + jauh; q = (mx + (e[0] - p[0]) * geser_ + nx * v * u, my + (e[1] - p[1]) * geser_ + ny * v * u); C.append((q[0] - w / 2, q[1] - h / 2, q[0] + w / 2, q[1] + h / 2))
        dalam_ = lambda q: bool(lebar_ or luar_) and ((q[0] + q[2]) / 2 - mx) * (mx - (min(X_) + max(X_)) / 2) + ((q[1] + q[3]) / 2 - my) * (my - (min(Y_) + max(Y_)) / 2) < -1e-6      # bentuk yang ditarik: ukurannya ditulis di sisi luar supaya angka sisi tegak dan sisi datar nggak berjejer di dalam
        q = min(C, key=lambda q: (kena(q), dalam_(q), C.index(q))); T.append(q); _tulis(K, t, (q[0] + q[2]) / 2, (q[1] + q[3]) / 2)


def potongan_kolom(K, k, b, h, besi, ujung=("", ""), lama=(), maks=1 / 20):
    """penampang kecil letak besi tegak di sel tabel. Sisi panjang kolom selalu mendatar, jadi arahnya dibaca dari huruf as di dua ujungnya. k: kotak sel. b, h: sisi pendek dan panjang kolom (mm).
    besi: [(urutan hurufnya: 0 = A, 1 = B, 2 = C, letak sepanjang sisi panjang, letak sepanjang sisi pendek)]. A titik penuh, B lingkaran kosong, C silang. ujung: huruf as di arah ujung kiri dan kanan. lama: [(dari, sampai)] bagian kolom lama, diarsir abu"""
    x0, y0, x1, y1 = k; hh = H["kecil"]; wl = [lebar(t, hh) + .7 if t else .3 for t in ujung]; f = min((x1 - x0 - sum(wl)) / h, (y1 - y0) / b, maks); cx = (x0 + wl[0] + x1 - wl[1]) / 2; cy = (y0 + y1) / 2; a, c = cx - h * f / 2, cy - b * f / 2; u, v = lambda s: a + s * f, lambda s: c + s * f
    with K.lapis("LANTAI"), K.tag("penampang kolom"):
        K.kotak(a, c, u(h), v(b), None, isi="#f4f5f6"); [K.kotak(u(p), c, u(q), v(b), None, isi="#c9ced4") for p, q in lama]
    with K.lapis("NOTASI"), K.tag("penampang kolom"): K.kotak(a, c, u(h), v(b), G["sedang"], "#444")
    P = [(i, u(p), v(q)) for i, p, q in besi]; dekat = min((math.dist(p[1:], q[1:]) for n, p in enumerate(P) for q in P[:n]), default=9); r = min(.58, max(.34, dekat * .46))
    for i, p, q in P:
        with K.lapis("BESI"), K.tag("letak besi"):
            if i == 0: K.bulat(p, q, r, None, isi=MERAH)
            elif i == 1: K.bulat(p, q, r - .05, G["sedang"], MERAH, "#fff")
            else: [K.garis(p - r * .9, q - s * r * .9, p + r * .9, q + s * r * .9, G["sedang"], MERAH) for s in (1, -1)]
    for t, p, j in ((ujung[0], a - .45, "cr"), (ujung[1], u(h) + .45, "cl")):
        if t: _tulis(K, t, p, cy, j=j, b=True, c="#5b6470")
    K.catat("penampang kolom", b=b, h=h, besi=[list(q) for q in besi], ujung=list(ujung))


def bungkus(t, w, h=None):
    """tulisan dipatah per kata supaya muat selebar w"""
    h = h or H["kecil"]; o = []
    for q in str(t).split("\n"):
        k = ""
        for p in q.split():
            if k and lebar(k + " " + p, h) > w: o.append(k); k = p
            else: k = (k + " " + p).strip()
        o.append(k)
    return o


def lonjong(n, r=1.65, h=None, jeda=.3):
    """lingkaran nomor besi ditarik mendatar sejauh ini ke kiri dan ke kanan, supaya garisnya jeda mm dari sudut tulisannya. Satu dan dua huruf tetap lingkaran (0), tiga huruf seperti 100 dan 11A jadi lonjong"""
    h = h or H["kecil"]; p = lebar(str(n), h) * 1.05 / 2 + jeda - math.sqrt(r * r - h * h / 4); return p if p > .05 else 0


def bulat_nomor(K, x, y, n, r=1.65, h=None, dari=None):
    """satu nomor besi di lingkaran merah. dari: titik besinya di kertas, dikasih titik kecil dan garis yang berhenti di tepi lingkarannya"""
    p = lonjong(n, r, h)
    with K.lapis("NOTASI"), K.tag("kode besi"):
        if dari:
            g = math.atan2(dari[1] - y, dari[0] - x); s, c = abs(math.sin(g)), abs(math.cos(g)); t = r / s if r * c < p * s else p * c + math.sqrt(r * r - (p * s) ** 2)
            K.garis(*dari, x + t * math.cos(g), y + t * math.sin(g), G["bantu"], MERAH); K.bulat(*dari, .32, None, isi=MERAH)
        if p: K.poli([(x + (p if i < 13 else -p) + r * math.cos((i - (i > 12)) * math.pi / 12 - math.pi / 2), y + r * math.sin((i - (i > 12)) * math.pi / 12 - math.pi / 2)) for i in range(26)], G["sedang"], MERAH, "#fff")
        else: K.bulat(x, y, r, G["sedang"], MERAH, "#fff")
    with K.lapis("TEKS"), K.tag("kode besi"): K.teks(n, x, y, h or H["kecil"], "cc", b=True, c=MERAH)


def nomor_besi(K, x, y, N, r=1.65):
    """nomor besi dalam lingkaran merah, sama dengan di jadwal dan detail"""
    P = [2 * (r + lonjong(n, r)) for n in N]; c = x - (sum(P) + .1 * (len(N) - 1)) / 2
    for n, p in zip(N, P): bulat_nomor(K, c + p / 2, y, n, r); c += p + .1


# satu susunan tabel: (kunci isi baris, tulisan kepala, lebar mm). "nama" kolom kiri yang digabung satu blok, "no" lingkaran nomor besi, yang lain tulisan atau fungsi f(K, kotak)
def susunan_utama(satuan="BALOK"): return [("nama", "LETAK", 19.6), ("no", "NO", 7.4), ("gambar", "BENTUK DAN UKURAN LUAR (MM)", 41.6), ("besi", "BESI", 6.6), ("per", "TIAP %s" % satuan, 7.4), ("el", "JML %s" % satuan, 7.2), ("total", "TOTAL", 7.4), ("potong", "POTONG (MM)", 9.4), ("berat", "BERAT (KG)", 8.8)]
def susunan_menerus(w, satuan):
    """tabel besi memanjang yang letaknya ditulis di kolom sendiri, misalnya pembungkus sloof"""
    L = (14.6, 5.2, 9.8, 5.4, 6.9, 9.0, 7.2); return [("nama", satuan, L[0]), ("no", "NO", L[1]), ("gambar", "BENTUK, LUAR (MM)", round(w - sum(L), 2)), ("level", "LETAK", L[2]), ("besi", "BESI", L[3]), ("total", "TOTAL", L[4]), ("potong", "POTONG (MM)", L[5]), ("berat", "BERAT (KG)", L[6])]
def susunan_kolom(w, sempit=False, stek=None):
    """tabel besi tegak kolom. Sisa lebarnya buat gambar bentuk. sempit: empat tabel di satu lembar. stek: tulisan kepala kolom "stek" kalau besinya diikat ke stek beton lama"""
    L = (9.6, 7.4, 5.2, 7.2, 5.4, 5.0, 4.6, 6.9, 9.0, 7.2) if sempit else (11.0, 8.6, 7.0, 8.6, 6.4, 7.8, 7.8, 7.4, 9.4, 8.6); s = lambda t: t if sempit else t + " KOLOM"
    if stek: L = (11.0, 8.6, 6.4, 8.6, 6.4, 7.6, 7.4, 6.8, 9.2, 8.2)
    return [("nama", "KOLOM", L[0]), ("as", "AS", L[1])] + ([("stek", stek, 11.0)] if stek else []) + [("no", "NO", L[2]), ("gambar", "BENTUK, LUAR (MM)" if sempit else "BENTUK DAN UKURAN LUAR (MM)", round(w - sum(L) - (11.0 if stek else 0), 2)), ("level", "DARI KE", L[3]), ("besi", "BESI", L[4]), ("per", s("TIAP"), L[5]), ("el", s("JML"), L[6]), ("total", "TOTAL", L[7]), ("potong", "POTONG (MM)", L[8]), ("berat", "BERAT (KG)", L[9])]
def susunan_sengkang(w, satuan="BALOK", sempit=False):
    L = (8.6, 4.6, 16.0, 4.9, 10.8, 6.6, 9.1, 6.8) if sempit else (13.0, 5.2, 19.5, 6.0, 15.3, 7.4, 9.0, 8.2)      # yang sempit: kolom JUMLAH pas buat dua nomor sebaris
    return [("nama", "TIPE %s" % satuan, L[0]), ("no", "NO", L[1]), ("gambar", "BENTUK, LUAR (MM)" if sempit else "BENTUK DAN UKURAN LUAR (MM)", L[2]), ("besi", "BESI", L[3]), ("jarak", "JARAK (MM)", L[4]), ("rinci", "JUMLAH TIAP %s" % satuan, round(w - sum(L), 2)), ("total", "TOTAL", L[5]), ("potong", "POTONG (MM)", L[6]), ("berat", "BERAT (KG)", L[7])]
def lebar_sel(susunan, k): return next(q[2] for q in susunan if q[0] == k)
LEBAR_BBS = 115.4                                                        # tiga kolom tabel di satu lembar A3
SUSUNAN_SENGKANG = susunan_sengkang(LEBAR_BBS)
TEBAL_SEL = ("total", "potong")


def tulis_panjang(P):
    """tulisan jumlah tiap panjang potong: [(panjang, jumlah)] jadi ["12X890", "2X880", ...], yang terpanjang duluan"""
    o = {}
    for l, n in P: o[round(l)] = o.get(round(l), 0) + n
    return ["%dX%d" % (n, l) for l, n in sorted(o.items(), reverse=True)]


def tinggi_daftar(r): return len(r["daftar"]) * H["kecil"] * 1.42 + .9 if r.get("daftar") else 0


def panjang_beda(r, P, w, maks=3):
    """baris yang panjang potongnya beda-beda: tiap panjang ditulis dengan jumlahnya, nggak boleh cuma terpendek sampai terpanjang. Sampai maks macam: di sel POTONG. Lebih: satu daftar di kaki baris itu, selebar w (sel bentuk sampai sel jumlah), dan barisnya ditinggiin"""
    T_ = tulis_panjang(P); r["panjang_"] = sorted(P, reverse=True); r["n_panjang"] = T_
    if len(T_) <= maks: r["potong"] = ", ".join(T_); r["t"] = max(r["t"], len(T_) * H["ukuran"] * 1.42 + .8)
    else: r["potong"] = "LIHAT BAWAH"; r["daftar"] = bungkus("JUMLAH X POTONG: " + ", ".join(T_), w - 1.8); r["t"] += tinggi_daftar(r)
    return r


def cek_panjang(blok, tabel=()):
    """tiap baris yang panjangnya lebih dari satu wajib nulis semua panjang dengan jumlahnya, dan jumlahnya pas dengan TOTAL. tabel: nomor besi yang panjangnya ditulis di tabel sendiri"""
    o = []
    for b in blok:
        for r in b.get("baris") or ():
            P = r.get("panjang_") or (); T_ = tulis_panjang(P)
            if len(T_) < 2 or set(r.get("no") or ()) & set(tabel): continue
            s = " ".join([str(r.get("potong") or "")] + list(r.get("daftar") or ())).replace(",", " ").split(); nama = "%s no %s" % (" ".join(b.get("nama") or ()), "/".join(r.get("no") or ()) or "-")
            o += ["%s: panjang %s nggak ditulis dengan jumlahnya" % (nama, q) for q in T_ if q not in s]
            if sum(n for _, n in P) != r.get("n", sum(n for _, n in P)): o.append("%s: jumlah tiap panjang %d, totalnya %d" % (nama, sum(n for _, n in P), r["n"]))
    return o


def tabel_bbs(K, X, y0, y1, blok, susunan=None, t_kepala=6.4, ulang=()):
    """tabel BBS yang ngalir dari kolom ke kolom. X: letak kiri tiap kolom. y0, y1: batas atas dan bawahnya, boleh satu angka atau satu per kolom.
    blok: {"judul": tulisan, "susunan": susunan kolom baru (boleh nggak ada)} buat pita bagian, atau {"nama": [baris tulisan], "baris": [baris], "pita": [(dari, sampai, warna kalau bukan abu)] 0..1 letak penumpu di sel bentuk, "tanda": [(letak 0..1, huruf as)], "gabung": {kunci kolom: [baris tulisan]} kolom lain yang digabung satu blok kayak nama, "tepi": ruang tulisan kait di kiri kanan sel bentuk, "potongan": f(K, kotak) penampang kecil letak besi. Kalau ada, sel nama disatukan dengan sel sebelahnya: kode dan letaknya sebaris di atas, penampangnya di bawah}.
    baris: dict(t tinggi, no [nomor], gambar f(K, kotak), besi, per, el, total, potong, berat, rinci). Boleh ditambah "daftar": baris tulisan di kakinya, selebar sel bentuk sampai sel sebelum total (lihat panjang_beda). ulang: nomor kolom (dari 0) yang judul bagiannya ditulis lagi di atas kalau tabelnya nyambung ke situ. Hasil: (kolom terakhir, letak bawahnya)"""
    A = y0 if isinstance(y0, (list, tuple)) else [y0] * len(X); Z = y1 if isinstance(y1, (list, tuple)) else [y1] * len(X); n = [0, A[0]]; h = H["kecil"]; pakai = [susunan or susunan_utama()]; baris_ = h * 1.42
    def lebar_(): return sum(q[2] for q in pakai[0])
    def kotak_(x, y, t, isi="#ffffff"):
        with K.lapis("LANTAI"), K.tag("tabel bbs"): K.kotak(x, y, x + lebar_(), y + t, None, isi=isi)
        with K.lapis("NOTASI"), K.tag("tabel bbs"): K.kotak(x, y, x + lebar_(), y + t, G["bantu"])
    def tegak(y, t, lewat=0, putus=(), dalam=(0, 0)):                       # lewat: garis pemisah pertama yang nggak digambar. putus: [(y0, y1)] tempat garis di antara dalam = (x0, x1) berhenti, buat tulisan yang lewat beberapa sel
        x = X[n[0]]
        with K.lapis("NOTASI"), K.tag("tabel bbs"):
            for i, q in enumerate(pakai[0][:-1]):
                x += q[2]; a = y
                if i < lewat: continue
                for p, z in putus if dalam[0] + .01 < x < dalam[1] - .01 else ():
                    if p > a: K.garis(x, a, x, p, G["bantu"])
                    a = z
                if y + t > a + .01: K.garis(x, a, x, y + t, G["bantu"])
    def tengah(t, a, b, y, z, tebal_=False, hh=h):
        q = bungkus(t, b - a - .7, hh * (1.05 if tebal_ else 1))
        for i, p in enumerate(q): _tulis(K, p, (a + b) / 2, (y + z) / 2 + (i - (len(q) - 1) / 2) * hh * 1.42, hh, b=tebal_)
    def kepala():
        x, y = X[n[0]], n[1]; kotak_(x, y, t_kepala, "#ececec"); tegak(y, t_kepala)
        for _, t, w in pakai[0]: tengah(t, x, x + w, y, y + t_kepala, True); x += w
        n[1] += t_kepala
    def pindah(k=True, judul_=None):
        n[0] += 1
        if n[0] >= len(X): raise ValueError("tabel BBS nggak muat, sisa blok masih ada")
        n[1] = A[n[0]]
        if judul_ and n[0] in ulang: pita_(dict(judul=judul_ + " (LANJUTAN)"))
        if k: kepala()
    def pita_(b):
        t = b.get("t", 4.2); kotak_(X[n[0]], n[1], t, b.get("isi", "#f6e4e2")); _tulis(K, b["judul"], X[n[0]] + .9, n[1] + t / 2, H["ukuran"], j="cl", b=True); n[1] += t
    def tinggi(b, R): return max(sum(r["t"] for r in R) + (2.5 if b.get("tanda") else 0), len(b["nama"]) * baris_ + 1.1 + (6.4 if b.get("potongan") else 0))
    def isi_blok(b, R, lanjut):
        x, y = X[n[0]], n[1]; hs = 2.5 if b.get("tanda") else 0; t = tinggi(b, R); lebih = (t - hs - sum(r["t"] for r in R)) / len(R); kotak_(x, y, t); E = {}; e = x
        for q in pakai[0]: E[q[0]] = (e, e + q[2]); e += q[2]
        a, c = E["gambar"]; tp = b.get("tepi", TEPI_BENTUK); u = lambda q: a + tp + q * (c - a - 2 * tp); GB = b.get("gabung") or {}; mulai_ = min(E[q][0] for q in E if q != "nama" and q not in GB)
        with K.lapis("LANTAI"), K.tag("penumpu"):
            for v in b.get("pita") or (): K.kotak(u(v[0]), y + hs, max(u(v[1]), u(v[0]) + .45), y + t, None, isi=v[2] if len(v) > 2 else PITA)
        for p, s_ in b.get("tanda") or (): _tulis(K, s_, u(p), y + 1.35, b=True, c="#5b6470")
        pt = b.get("potongan"); e = y + hs; putus = []; daf = (E["gambar"][0], E["total"][0] if "total" in E else E["gambar"][1])
        for r in R: e += r["t"] + lebih; putus += [(e - tinggi_daftar(r), e)] if r.get("daftar") else []
        tegak(y, t, 1 if pt else 0, putus, daf); N = b["nama"] + (["(LANJUTAN)"] if lanjut else [])
        if pt:                                                             # kode dan as sebaris di atas, penampangnya mengisi sisa selnya
            v = pakai[0][1][0]; e = E[v][1]
            for i, s_ in enumerate(N): _tulis(K, s_, x + .9, y + .55 + (i + .5) * baris_, j="cl", b=i < b.get("tebal", 1))
            for i, s_ in enumerate(GB.get(v, ())): _tulis(K, s_, e - .7, y + .55 + (i + .5) * baris_, j="cr")
            pt(K, (x + .5, y + .9 + len(N) * baris_, e - .5, y + t - .6)); GB = {q: s_ for q, s_ in GB.items() if q != v}; E.pop(v)
        else:
            for i, s_ in enumerate(N): _tulis(K, s_, x + .9, y + t / 2 + (i - (len(N) - 1) / 2) * baris_, j="cl", b=i < b.get("tebal", 1))
        for q, L_ in GB.items():
            for i, s_ in enumerate(L_): _tulis(K, s_, sum(E[q]) / 2, y + t / 2 + (i - ((len(N) if len(L_) == len(b["nama"]) else len(L_)) - 1) / 2) * baris_)
        y += hs
        for i, r in enumerate(R):
            z = y + r["t"] + lebih
            if i or hs:
                with K.lapis("NOTASI"), K.tag("tabel bbs"): K.garis(mulai_, y, x + lebar_(), y, G["arsir"], "#8a8a8a")
            K.catat("baris bbs", nama=b["nama"], no=r.get("no"), isi=[r.get(q) for q in ("besi", "per", "el", "total", "potong", "berat")]); dl = z - tinggi_daftar(r)
            for j, s_ in enumerate(r.get("daftar") or ()): _tulis(K, s_, daf[0] + .9, dl + .3 + (j + .5) * baris_, j="cl")
            for q, (p, w) in E.items():
                v = r.get(q)
                if q == "nama" or q in GB or v in (None, "", []): continue
                zz = dl if daf[0] - .01 <= p < daf[1] - .01 else z
                if q == "no": nomor_besi(K, (p + w) / 2, (y + zz) / 2, v)
                elif callable(v): v(K, (p, y, w, zz))
                else: tengah(v, p, w, y, zz, q in TEBAL_SEL, H["ukuran"] if q in TEBAL_SEL + ("besi", "per", "el", "berat") else h)
            y = z
        n[1] += t
    mulai = False; jd = None
    for i, b in enumerate(blok):
        nx = blok[i + 1] if i + 1 < len(blok) else None
        if "judul" in b:
            t = b.get("t", 4.2); ganti = "susunan" in b or not mulai; perlu = t + (t_kepala if ganti else 0) + (sum(r["t"] for r in nx["baris"][:2]) if nx and "baris" in nx else 0)
            if n[1] + perlu > Z[n[0]]: pindah(not ganti)
            pakai[0] = b.get("susunan") or pakai[0]; pita_(b); jd = b.get("singkat", b["judul"])
            if ganti: kepala(); mulai = True
            continue
        if not mulai: kepala(); mulai = True
        R = list(b["baris"]); hs = 2.5 if b.get("tanda") else 0; lanjut = False
        while R:
            sisa = Z[n[0]] - n[1]
            if tinggi(b, R) <= sisa + .01: isi_blok(b, R, lanjut); break
            k = 0; s_ = hs
            while k < len(R) and s_ + R[k]["t"] <= sisa: s_ += R[k]["t"]; k += 1
            if k >= 3 and len(R) - k >= 2 and s_ >= (len(b["nama"]) + lanjut) * baris_ + 1.1: isi_blok(b, R[:k], lanjut); R = R[k:]; lanjut = True
            pindah(True, jd)
    return n[0], n[1]


def rinci_sengkang(hitung, s1, s2, w, wj, seri=""):
    """(tinggi, f sel JARAK, f sel JUMLAH) buat satu baris sengkang satu tipe. hitung: [(nomor, tumpuan, lapangan)]. Lihat rinci_kelompok"""
    return rinci_kelompok([(hitung, s1, s2, seri)], w, wj)


def rinci_kelompok(L, w, wj, atas=()):
    """(tinggi, f sel JARAK, f sel JUMLAH) buat satu baris sengkang, boleh beberapa tipe yang bentuk sengkangnya sama. L: [(hitung [(nomor, tumpuan, lapangan)], jarak tumpuan, jarak lapangan, seri)].
    Tiap jarak satu ruas: jaraknya di kolom JARAK, jumlahnya langsung per nomor, "A.1 = 30". Jarak tumpuan dan lapangannya sama: satu ruas, jumlahnya digabung. Jarak yang sama di dua tipe ikut satu ruas.
    w, wj: lebar kolom JUMLAH dan JARAK. seri: huruf di depan nomor, sama dengan yang tertulis di denah. atas: baris tulisan di atas jumlahnya, misalnya tempatnya"""
    h = H["kecil"]; b = h * 1.44; Z, o = [], []
    for hitung, s1, s2, seri in L:
        q = lambda i: ["%s%s = %d" % (seri + "." if seri else "", v[0], sum(v[1:]) if i is None else v[i]) for v in hitung if (sum(v[1:]) if i is None else v[i])]
        for J, I in [([("%d" % s1, True)], q(None))] if s1 == s2 else [([(n, False), ("%d" % s_, True)], q(i)) for n, s_, i in (("TUMPUAN", s1, 1), ("LAPANGAN", s2, 2)) if q(i)]:
            z = next((z for z in Z if z[0] == J), None)
            if not I: continue                                             # tipe yang nggak punya sengkang bentuk ini
            if z: z[1].extend(I)
            else: Z.append((J, I))
    for J, I in Z:
        kol = max(1, int((w - .7) / (max(lebar(t + ",", h) for t in I) + .55))); sebaris = sum(lebar(t, h) for t, _ in J) + .8 < wj - .8; n = max(-(-len(I) // kol), 1 if sebaris else len(J)); o.append((J, I, kol, sebaris, n))
    ta = len(atas) * b + (.5 if atas else 0)
    tg = ta + sum(z[4] for z in o) * b + (len(o) - 1) * .7 + 1.5
    def ruas(k): y = (k[1] + k[3]) / 2 - (tg - 1.5) / 2 + ta; return [(z, y + sum(v[4] for v in o[:i]) * b + i * .7) for i, z in enumerate(o)]
    def garis(K, k, y, i):
        if i:
            with K.lapis("NOTASI"), K.tag("tabel bbs"): K.garis(k[0], y - .35, k[2], y - .35, G["arsir"], "#8a8a8a")
    def jarak(K, k):
        for i, ((J, I, kol, sebaris, n), y) in enumerate(ruas(k)):
            garis(K, k, y, i); c = (k[0] + k[2]) / 2; m = y + n * b / 2
            if sebaris:
                x = c - (sum(lebar(t, h * (1.05 if v else 1)) for t, v in J) + .8 * (len(J) - 1)) / 2
                for t, v in J: _tulis(K, t, x, m, j="cl", b=v); x += lebar(t, h * (1.05 if v else 1)) + .8
            else: [_tulis(K, t, c, m + (e - (len(J) - 1) / 2) * b, b=v) for e, (t, v) in enumerate(J)]
    def jumlah(K, k):
        for i, t in enumerate(atas): _tulis(K, t, k[0] + .7, (k[1] + k[3]) / 2 - (tg - 1.5) / 2 + (i + .5) * b, j="cl")
        for i, ((J, I, kol, _, n), y) in enumerate(ruas(k)):
            garis(K, k, y, i); y += (n - -(-len(I) // kol)) * b / 2
            for e, t in enumerate(I): _tulis(K, t + "," * (e < len(I) - 1), k[0] + .7 + (e % kol) * (k[2] - k[0] - .7) / kol, y + (e // kol + .5) * b, j="cl")
    return tg, jarak, jumlah


def tabel_bor(K, x, y, R, w, judul_="TITIK BOR DI BETON LAMA", t=4.1):
    """jumlah lubang bor yang diisi lem. R: [(diameter besi, diameter lubang, dalam lubang, jumlah titik, dipakai buat apa)]. Hasil: letak bawahnya"""
    k = [("BESI", 7.4), ("LUBANG", 13.0), ("TITIK", 9.0), ("UNTUK", w - 29.4)]
    with K.lapis("TEKS"), K.tag("judul tabel"): K.teks(judul_, x, y, H["sub"], "tl", b=True)
    y += 3.6
    for i, b in enumerate([[q[0] for q in k]] + [[TANDA(d), "Ø%d X %d" % (o, l), ribu(n), u] for d, o, l, n, u in R] + ([["TOTAL", "", ribu(sum(q[3] for q in R)), ""]] if len(R) > 1 else [])):
        akhir = i == 0 or i > len(R); q_ = bungkus(b[3], k[3][1] - 1.6, H["kecil"]); tt = max(t, len(q_) * H["kecil"] * 1.42 + 1.1)
        with K.lapis("LANTAI"), K.tag("tabel bor"): K.kotak(x, y, x + w, y + tt, None, isi="#ececec" if i == 0 else "#ffffff")
        with K.lapis("NOTASI"), K.tag("tabel bor"): K.kotak(x, y, x + w, y + tt, G["bantu"])
        e = x
        for c, (v, (_, l)) in enumerate(zip(b, k)):
            if c < 3: _tulis(K, v, e + l / 2, y + tt / 2, H["kecil"] if v == "TOTAL" else H["ukuran"], b=akhir or c == 2) if v else None
            else: [_tulis(K, p, e + .8, y + tt / 2 + (a - (len(q_) - 1) / 2) * H["kecil"] * 1.42, j="cl", b=i == 0) for a, p in enumerate(q_)]
            if c:
                with K.lapis("NOTASI"), K.tag("tabel bor"): K.garis(e, y, e, y + tt, G["bantu"])
            e += l
        y += tt
    return y


def tabel_rekap(K, x, y, R, w=None, judul_="REKAP BESI DI LEMBAR INI", stok=None, t=4.6):
    """rekap per diameter. R: {diameter: (jumlah potongan, panjang mm, kg)}. stok: {diameter: (batang 12 m, persen sisa)} kalau sudah dihitung"""
    w = w or LEBAR_BBS; k = [("BESI", .19), ("JUMLAH", .27), ("METER", .27), ("KG", .27)] if w < 75 else [("BESI", .16), ("JUMLAH POTONGAN", .28), ("PANJANG (M)", .28), ("BERAT (KG)", .28)] if not stok else [("BESI", .12), ("JUMLAH POTONGAN", .2), ("PANJANG (M)", .18), ("BERAT (KG)", .18), ("BATANG 12 M", .17), ("SISA", .15)]
    with K.lapis("TEKS"), K.tag("judul tabel"): K.teks(judul_, x, y, H["sub"], "tl", b=True)
    y += 3.6; B = [[TANDA(d), ribu(q[0]), koma(q[1] / 1000), koma(q[2])] + ([ribu(stok[d][0]), koma(stok[d][1]) + "%"] if stok else []) for d, q in sorted(R.items(), reverse=True)]; J = [sum(q[i] for q in R.values()) for i in range(3)]; B.append(["TOTAL", ribu(J[0]), koma(J[1] / 1000), koma(J[2])] + ([ribu(sum(q[0] for q in stok.values())), ""] if stok else []))
    for i, b in enumerate([[q[0] for q in k]] + B):
        akhir = i in (0, len(B))
        with K.lapis("LANTAI"), K.tag("tabel rekap"): K.kotak(x, y, x + w, y + t, None, isi="#ececec" if i == 0 else "#ffffff")
        with K.lapis("NOTASI"), K.tag("tabel rekap"): K.kotak(x, y, x + w, y + t, G["bantu"])
        e = x
        for q, (_, f) in zip(b, k):
            _tulis(K, q, e + f * w / 2, y + t / 2, H["ukuran"], b=akhir or q == b[0])
            if e > x:
                with K.lapis("NOTASI"), K.tag("tabel rekap"): K.garis(e, y, e, y + t, G["bantu"])
            e += f * w
        y += t
    return y


def tulis_isi(isi): return " + ".join(str(L) if k == 1 else "%dX%d" % (k, L) for L, k in sorted(isi.items(), reverse=True))      # {3400: 3, 750: 1} jadi "3X3400 + 750"


def tabel_potong(K, X, y0, y1, w, blok, t=3.2, sela=.8):
    """daftar potong batang, ngalir dari kolom ke kolom. X: letak kiri tiap kolom, w: lebarnya. y0, y1: satu angka atau satu per kolom. blok: [dict(judul, pola = {diameter: [pola dari rencana_potong]}, nama = f(tahap) tulisan tahap asal sisa)].
    Baris putih = batang utuh, baris abu = dipotong dari sisa tahap sebelumnya. Angka sisa yang tebal = disimpan, dipakai tahap lain. Blok yang nyambung ke kolom sebelah judulnya diulang di atas: LANJUTAN. Hasil: (kolom terakhir, letak bawahnya)"""
    A = y0 if isinstance(y0, (list, tuple)) else [y0] * len(X); Z = y1 if isinstance(y1, (list, tuple)) else [y1] * len(X); h = H["kecil"]; k = [6.0, 8.4, w - 22.2, 7.8]; n = [0, A[0]]; b_ = h * 1.42
    def kotak_(y, tt, isi, pisah=True, dari=0):
        x = X[n[0]] + sum(k[:dari])
        with K.lapis("LANTAI"), K.tag("tabel potong"): K.kotak(x, y, X[n[0]] + w, y + tt, None, isi=isi)
        with K.lapis("NOTASI"), K.tag("tabel potong"): [K.garis(X[n[0]] + sum(k[:i]), y, X[n[0]] + sum(k[:i]), y + tt, G["bantu"]) for i in (range(dari, 5) if pisah else (0, 4))]
    def datar(y, dari=0, tipis=False):
        with K.lapis("NOTASI"), K.tag("tabel potong"): K.garis(X[n[0]] + sum(k[:dari]), y, X[n[0]] + w, y, G["arsir" if tipis else "bantu"], *(["#8a8a8a"] if tipis else []))
    def kepala():
        y = n[1]; kotak_(y, 5.6, "#ececec"); datar(y); datar(y + 5.6)
        for i, q in enumerate((["BESI"], ["JML", "BATANG"], ["ISI SATU BATANG (MM)"], ["SISA", "(MM)"])): [_tulis(K, v, X[n[0]] + sum(k[:i]) + k[i] / 2, y + 2.8 + (e - (len(q) - 1) / 2) * b_, h, b=True) for e, v in enumerate(q)]
        n[1] += 5.6
    def pindah(lanjut=None):
        n[0] += 1
        if n[0] >= len(X): raise ValueError("daftar potong nggak muat")
        n[1] = A[n[0]]; kepala()
        if lanjut: kotak_(n[1], 4.0, "#f6e4e2", False); datar(n[1]); _tulis(K, lanjut, X[n[0]] + .9, n[1] + 2, h, j="cl", b=True); n[1] += 4.0; datar(n[1])
    def baris_(p, nama):                                                       # tanda plus selalu di ujung baris, nggak pernah di awal
        o = [""]; T = tulis_isi(p["isi"]).split(" + ")
        for q in (["SISA %d (%s):" % (p["stok"], nama(p["dari"]))] if p["dari"] is not None else []) + [v + " +" for v in T[:-1]] + T[-1:]:
            if o[-1] and lebar(o[-1] + " " + q, h) > k[2] - 1.4: o.append(q)
            else: o[-1] = (o[-1] + " " + q).strip()
        return o
    tb = lambda q: max(t, len(q) * b_ + sela)
    kepala()
    for b in blok:
        D = [(d, [(p, baris_(p, b.get("nama", str))) for p in P]) for d, P in sorted(b["pola"].items(), reverse=True) if P]; jd = bungkus(b["judul"], w - 1.6, h * 1.05); tj = max(4.0, len(jd) * b_ + 1.2)
        if n[1] + tj + sum(tb(q) for _, q in D[0][1][:2]) > Z[n[0]]: pindah()
        kotak_(n[1], tj, "#f6e4e2", False); datar(n[1]); [_tulis(K, v, X[n[0]] + .9, n[1] + tj / 2 + (e - (len(jd) - 1) / 2) * b_, h, j="cl", b=True) for e, v in enumerate(jd)]; n[1] += tj; datar(n[1])
        for d, P in D:
            while P:
                m = 0; y = n[1]
                while m < len(P) and y + tb(P[m][1]) <= Z[n[0]] + .01: y += tb(P[m][1]); m += 1
                if m == 0 or (m == 1 and len(P) > 2): pindah(b.get("lanjut") or "LANJUTAN " + b["judul"].split(".")[0]); continue
                kotak_(n[1], y - n[1], "#ffffff"); _tulis(K, TANDA(d), X[n[0]] + k[0] / 2, n[1] + min(y - n[1], 9) / 2, H["ukuran"], b=True); y = n[1]
                for i, (p, q) in enumerate(P[:m]):
                    tt = tb(q)
                    if p["dari"] is not None: kotak_(y, tt, "#e9edf2", True, 1)
                    if i: datar(y, 1, True)
                    _tulis(K, str(p["n"]), X[n[0]] + k[0] + k[1] / 2, y + tt / 2, H["ukuran"], b=True); [_tulis(K, v, X[n[0]] + k[0] + k[1] + .8, y + tt / 2 + (e - (len(q) - 1) / 2) * b_, h, j="cl") for e, v in enumerate(q)]; _tulis(K, str(p["sisa"]), X[n[0]] + w - k[3] / 2, y + tt / 2, h, b=p["lanjut"] > 0)
                    K.catat("pola potong", d=d, n=p["n"], stok=p["stok"], isi=[[L, c] for L, c in p["isi"].items()], sisa=p["sisa"], tahap=str(p["tahap"]), dari=None if p["dari"] is None else str(p["dari"])); y += tt
                n[1] = y; P = P[m:]; datar(y)
    return n[0], n[1]


def denah_letak(K, x, y, skala, asx, asy, benda, kolom=(), judul_="LETAK BALOK", kotak=None, ket=None, longgar=0):
    """denah kecil buat nyari letak elemen di tabel. asx, asy: [(mm, nama)]. benda: [dict(k=(x0, y0, x1, y1), arah "X" atau "Y", teks, gelap=True kalau isinya gelap dan tulisannya sendiri nggak boleh di atasnya, dulu=True kalau tulisannya harus milih tempat paling awal)], kolom: [(x0, y0, x1, y1)] penumpu. Tulisannya nyari tempat sendiri, yang nggak dapat tempat dikasih garis tunjuk. longgar=1 buat benda kecil kayak kolom: tulisannya boleh geser sampai selebar tulisannya sendiri. Hasil: letak bawahnya"""
    h = H["kecil"]; f = 1 / skala; X = [q[0] for q in asx]; Y = [q[0] for q in asy]; kk = kotak or (min([b["k"][0] for b in benda] + X), min([b["k"][1] for b in benda] + Y), max([b["k"][2] for b in benda] + X), max([b["k"][3] for b in benda] + Y))
    with K.lapis("TEKS"), K.tag("judul tabel"): K.teks(judul_, x, y, H["sub"], "tl", b=True)
    if ket:
        with K.lapis("TEKS"), K.tag("judul tabel"): K.teks(ket, x + lebar(judul_, H["sub"]) * 1.05 + 2.5, y + H["sub"], h, "bl")
    rb = 2.1; ox, oy = x + rb - kk[0] * f, y + 3.6 + 2 * rb + 2.6 - kk[1] * f; px, py = lambda v: ox + v * f, lambda v: oy + v * f; kanan, atas, bawah_ = px(kk[2]) + 2.4, py(kk[1]) - 2.2, py(kk[3])
    with K.lapis("AS"), K.tag("as"):
        for v, _ in asx: K.garis(px(v), atas, px(v), bawah_ + 1, G["arsir"], "#9a9a9a", "as")
        for v, _ in asy: K.garis(px(kk[0]) - .4, py(v), kanan, py(v), G["arsir"], "#9a9a9a", "as")
    dekat = -9; T = []
    for v, n in asx:                                                       # as yang mepet digeser sedikit ke samping
        c = max(px(v), dekat + 2 * rb + .3); dekat = c
        with K.lapis("NOTASI"), K.tag("as"): K.bulat(c, atas - rb, rb, G["bantu"], "#000", "#fff")
        with K.lapis("TEKS"), K.tag("as"): K.teks(n, c, atas - rb, H["ukuran"], "cc", b=True)
    for v, n in asy:
        with K.lapis("NOTASI"), K.tag("as"): K.bulat(kanan + rb, py(v), rb, G["bantu"], "#000", "#fff")
        with K.lapis("TEKS"), K.tag("as"): K.teks(n, kanan + rb, py(v), H["ukuran"], "cc", b=True)
    R = [(px(b["k"][0]), py(b["k"][1]), px(b["k"][2]), py(b["k"][3])) for b in benda]; C = [(px(q[0]), py(q[1]), px(q[2]), py(q[3])) for q in kolom]
    tumpuk = lambda a, b, m=.12: max(0, min(a[2], b[2]) - max(a[0], b[0]) + m) * max(0, min(a[3], b[3]) - max(a[1], b[1]) + m) if min(a[2], b[2]) - max(a[0], b[0]) > -m and min(a[3], b[3]) - max(a[1], b[1]) > -m else 0
    batas_ = (px(kk[0]) - 1, atas + .3, kanan - .4, bawah_ + 3.4); U, N = [], []; kena = lambda p, q, k: _sm().kena_kotak(p, q, (k[0] - .15, k[1] - .15, k[2] + .15, k[3] + .15))
    for i in sorted(range(len(R)), key=lambda i: (not benda[i].get("dulu"), max(R[i][2] - R[i][0], R[i][3] - R[i][1]))):      # yang pendek milih duluan, sesudah yang ditandai dulu
        r, b = R[i], benda[i]; bt = b["teks"].split("\n"); w = max(lebar(q, h) for q in bt) + .3; ht = h + (len(bt) - 1) * h * 1.4; O = []; datar = b["arah"] == "X"; c = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); pj = (r[2] - r[0]) if datar else (r[3] - r[1]); tb = ((r[3] - r[1]) if datar else (r[2] - r[0])) / 2; pg = max(pj, longgar * w)
        sb = 0 if datar else 1; kelihatan = [u for u in (r[sb] + .5 + (pj - 1) * n / 24 for n in range(25)) if not any(a[0] - .3 <= p <= a[2] + .3 and a[1] - .3 <= q <= a[3] + .3 for p, q in [(u, c[1]) if datar else (c[0], u)] for a in R[i + 1:] + C)] if pj > 1 else []      # titik di sumbunya yang nggak ketutup benda lain yang digambar di atasnya
        for jauh in ([-tb - ht / 2] if 2 * tb >= ht + .3 else []) + [.25, .8, 1.5, 2.4, 3.4, 4.6, 6]:
            for g in (0, .12, -.12, .25, -.25, .4, -.4, .6, -.6, .8, -.8):
                for s_ in (-1, 1):
                    m = s_ * (tb + jauh + ht / 2); q = (c[0] + g * pg, c[1] + m) if datar else (c[0] + m, c[1] + g * pg); k = (q[0] - w / 2, q[1] - ht / 2, q[0] + w / 2, q[1] + ht / 2) if datar else (q[0] - ht / 2, q[1] - w / 2, q[0] + ht / 2, q[1] + w / 2); t = None
                    if jauh >= 1.5 or jauh > 0 and (min(k[sb + 2], r[sb + 2]) - max(k[sb], r[sb]) < .5 * min(w, pj) or not any(k[sb] <= u <= k[sb + 2] for u in kelihatan or [(max(k[sb], r[sb]) + min(k[sb + 2], r[sb + 2])) / 2])):      # garis tunjuk dari tepi tulisan ke bagian benda yang kelihatan. Tulisan yang berjejernya kurang dari separuh juga butuh, soalnya gampang disangka milik benda sebelah
                        v = [min(kelihatan, key=lambda u: abs(u - q[n])) if kelihatan and n == sb else min(max(q[n], r[n] + .5), r[n + 2] - .5) for n in (0, 1)]; t = ((min(max(v[0], k[0] + .8), k[2] - .8), k[3] + .1 if s_ < 0 else k[1] - .1), (v[0], c[1])) if datar else ((k[2] + .1 if s_ < 0 else k[0] - .1, min(max(v[1], k[1] + .8), k[3] - .8)), (c[0], v[1]))
                    O.append((q, k, max(jauh, 0) + abs(g) * 1.2 + (0 if abs(g) * pj + w / 2 <= pj / 2 + .4 else .8) + (0 if longgar else 1.6 * max(0, abs(g) * pj + w / 2 - max(pj, w) / 2 - .4)), t))      # tulisan yang keluar dari ujung bendanya sendiri gampang disangka milik benda sebelah
        def nilai(o): k, t = o[1], o[3]; return 60 * sum(tumpuk(k, q) for q in T) + 12 * sum(sebaris(k, q, h) for q in T) + 7 * sum(tumpuk(k, q) for n, q in enumerate(R) if n != i) + (60 * tumpuk(k, r) if b.get("gelap") else 0) + 9 * sum(tumpuk(k, q) for q in C) + o[2] + 40 * (k[0] < batas_[0] or k[1] < batas_[1] or k[2] > batas_[2] or k[3] > batas_[3]) + 30 * sum(kena(*q, k) for q in U) + (1.5 + 30 * sum(kena(*t, q) for q in T) if t else 0)
        o = min(O, key=nilai); T.append(o[1]); N.append((b["teks"], o[0], 0 if datar else 90, o[1])); U += [o[3]] if o[3] else []
    for *_, k in N:                                                        # garis as di belakang tulisan ditutup dulu, baru kotak elemennya, baru tulisannya
        if not any(tumpuk(k, q, 0) for q in R + C):
            with K.lapis("LANTAI"), K.tag("latar letak"): K.kotak(k[0], k[1] - .1, k[2], k[3] + .1, None, isi="#fff")
    for r, b in zip(R, benda):
        with K.lapis("LANTAI"), K.tag("letak"): K.kotak(*r, None, isi=b.get("isi", "#cfd5dd"))
        with K.lapis("NOTASI"), K.tag("letak"): K.kotak(*r, G["arsir"], "#6d7783")
    for c in C:
        with K.lapis("NOTASI"), K.tag("kolom letak"): K.kotak(*c, G["arsir"], "#4a4a4a", isi="#7d7d7d")
    for q in U:
        with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli(list(q), G["arsir"], "#444", tutup=False)
    for t, p, a, _ in N:
        t = t.split("\n")
        for i, q in enumerate(t):                                          # beberapa kode di satu tempat: ditumpuk baris per baris, yang tegak dari kiri ke kanan
            u = (i - (len(t) - 1) / 2) * h * 1.4
            with K.lapis("TEKS"), K.tag("letak"): K.teks(q, p[0] + (u if a else 0), p[1] + (0 if a else u), h, "cc", rot=a)
    return bawah_ + 3.4


def judul_bbs(K, x, y, nama, ket=None):
    """judul lembar BBS. Nggak ada skala, jadi di bawah garisnya ditulis keterangan"""
    with K.lapis("TEKS"), K.tag("judul"): K.teks(nama, x, y - 1.2, H["judul"], "bl", b=True)
    with K.lapis("NOTASI"), K.tag("judul"): K.garis(x, y, x + max(lebar(nama, H["judul"]) * 1.08, 40), y, G["kusen"])
    if ket:
        with K.lapis("TEKS"), K.tag("judul"): K.teks(ket, x, y + 2.7, H["label"], "cl")


def contoh_kolom(K, x, y, w, isi, judul_="SUSUNAN BESI KOLOM", t=50):
    """tampak besi kolom supaya nomor di tabel bisa dicari tempatnya. isi: satu atau dua dict(nama, bawah "bor", "stek", atau "stek lama", alas tulisan beton di bawah, atas tulisan balok di atas, ket {kunci: tulisan}).
    "stek lama": stek dari beton yang sudah dicor, digambar abu. Kunci ket: "terus", "kait", "sengkang", "bor", "stek", "tegak", "lewat" (ukuran lewatan stek). Yang nggak ditulis nggak ditunjuk. Nggak berskala. Hasil: letak bawahnya"""
    h = H["kecil"]; tl, ts = G["bantu"], "#6d7783"
    with K.lapis("TEKS"), K.tag("judul tabel"): K.teks(judul_, x, y, H["sub"], "tl", b=True)
    y += 5.3; wb = w / len(isi)
    for n, q in enumerate(isi):
        a = x + n * wb + 15; b = a + 8.6; kr = a - 15 + .2; m = (a + b) / 2; y1, y2, y3, y4 = y + 10, y + 17.5, y + t - 13.5, y + t - 5.5; bor = q["bawah"] == "bor"; lama = q["bawah"] == "stek lama"
        with K.lapis("LANTAI"), K.tag("beton contoh"):
            K.kotak(kr, y1, b + 7, y2, None, isi="#eceff2"); K.kotak(kr, y3, b + 7, y4, None, isi="#d3d6da" if bor or lama else "#eceff2"); K.kotak(a, y2, b, y3, None, isi="#f7f7f7")
        with K.lapis("NOTASI"), K.tag("beton contoh"):
            K.kotak(kr, y1, b + 7, y2, tl, ts); K.kotak(kr, y3, b + 7, y4, tl, ts)
            for v in (a, b): K.garis(v, y2, v, y3, tl, ts); K.garis(v, y + .8, v, y1, tl, ts)
        xa, xb = a + 1.7, b - 1.7; bw = y4 - 1.9 if bor else y3; _garis(K, [(xa, bw), (xa, y1 + 1.6), (xa - 5.6, y1 + 1.6)]); _garis(K, [(xb, bw), (xb, y + 2.4)])      # satu dikait ke balok, satu diterusin
        if not bor:
            for v in (xa + .75, xb - .75): _garis(K, [(v + (6.4 if v > m else -6.4), y4 - 1.7), (v, y4 - 1.7), (v, y3 - 11)], c="#6b7178" if lama else MERAH)
        if "lewat" in q["ket"]:                                            # ukuran panjang ikatan ke stek
            with K.lapis("DIMENSI"), K.tag("ukuran"):
                e = a - 3.2; K.garis(e, y3, e, y3 - 11, G["arsir"], "#444"); [K.garis(e - .9, v, e + .9, v, G["arsir"], "#444") for v in (y3, y3 - 11)]; [K.garis(e - .5, v + .5, e + .5, v - .5, G["bantu"], "#444") for v in (y3, y3 - 11)]
            for i, p in enumerate(bungkus(q["ket"]["lewat"], 10.4)[::-1]): _tulis(K, p, e - 1.3, y3 - 5.5 - i * h * 1.42 + (len(bungkus(q["ket"]["lewat"], 10.4)) - 1) / 2 * h * 1.42, j="cr")
        s = [y3 - 1.3 - i * 1.7 for i in range(4)] + [y3 - 9.9, y3 - 13.4][:1 if y3 - y2 < 24 else 2]; s += [v for v in (y2 + 1.3, y2 + 3, y2 + 4.7, y2 + 6.4) if v < s[-1] - 1.2] + [y1 + 3.4, y1 + 5.2]
        for v in s: _garis(K, [(a + 1.1, v), (b - 1.1, v)], G["tipis"] if "tipis" in G else G["bantu"])
        _tulis(K, q["nama"], kr, y - .6, H["ukuran"], j="cl", b=True); _tulis(K, q["atas"], kr + .6, y2 - 1.3, j="cl"); _tulis(K, q["alas"], kr + .6, y3 + 1.5, j="cl")
        P = {"terus": (xb, y + 4.6), "kait": (xa - 4.6, y1 + 1.6), "sengkang": (b - 1.1, y3 - 1.3), "bor": (xb, y4 - 2.9), "stek": (xb - .75, y3 - 9), "tegak": (xb, (y2 + y3) / 2 - 3)}; T = {"terus": y + 4.6, "kait": None, "tegak": (y2 + y3) / 2 - 3, "stek": y3 - 7.6, "sengkang": y3 - 1.3, "bor": y4 - 2.9}; r = b + 9.4; lw = x + (n + 1) * wb - r - 1.4; pakai = -99
        for k in ("terus", "kait", "tegak", "stek", "sengkang", "bor"):
            if k not in q["ket"]: continue
            L = bungkus(q["ket"][k], lw); tt = len(L) * h * 1.42
            if k == "kait": yy = max(y1 + 3.6, pakai + tt / 2 + .9)
            else: yy = max(T[k], pakai + tt / 2 + .9)
            for i, p in enumerate(L): _tulis(K, p, r + .6, yy + (i - (len(L) - 1) / 2) * h * 1.42, j="cl")
            with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli([(r, yy), P[k]] if k != "kait" else [(r, yy), (r - 1.6, yy), (r - 1.6, y1 - .9), (P[k][0], y1 - .9), P[k]], G["arsir"], "#444", tutup=False)
            pakai = yy + tt / 2
    return y + t - 4


def contoh_baca(K, x, y, w, a="F", b="E", d=13, judul_="CARA MEMBACA", ket=None):
    """gambar contoh satu besi dengan arti tiap tulisannya. ket: ganti tulisan {"huruf", "pita", "ujung"}, isi None kalau nggak dipakai. Hasil: letak bawahnya"""
    h = H["kecil"]
    with K.lapis("TEKS"), K.tag("judul tabel"): K.teks(judul_, x, y, H["sub"], "tl", b=True)
    kecil = w < 100; y += 3.6; xa, xb = (x + w * .37, x + w * .59) if kecil else (x + w * .37, x + w * .635); t = 9.6; ya = y + 3.2
    with K.lapis("LANTAI"), K.tag("penumpu"):
        for v in (xa, xb): K.kotak(v - 1.4, ya, v + 1.4, ya + t, None, isi=PITA)
    for v, s in ((xa, a), (xb, b)): _tulis(K, s, v, ya - 1.5, H["ukuran"] if len(s) < 3 else h, b=True, c="#5b6470")
    k = (xa - 1 - TEPI_BENTUK, ya + 1.2, xb + 1 + TEPI_BENTUK, ya + 6.9); gambar_besi(K, k, bentuk(d, [kaki90(d), 3300], [-90], (None, [180, ekor(d, 180)])), xa - 1, xb + 1); ym = (k[1] + k[3]) / 2 + (H["ukuran"] + .45 - 1.85) / 2; ki, ka = xa - 9.6, xb + 12
    q = {"huruf": "HURUF = AS", "pita": "PITA = KOLOM ATAU BALOK PENUMPU" if w * .37 > 48 else "PITA = PENUMPU BALOK", "ujung": "50 DARI TEPI JAUH PENUMPU", **(ket or {})}
    for t_, p, r, j in ((q["huruf"], (xa - max(2, lebar(a, h) / 2 + .7), ya - 1.5), ki, "cr"), ("KAKI, UKURAN LUAR" if kecil else "KAKI, DIUKUR DARI LUAR", (xa - 5.5, ym + .92), ki, "cr"), (q["pita"], (xa - 1.6, ya + t - 1.3), ki, "cr"), (("KAIT, EKOR LURUS %d" if kecil else "KAIT 180°, EKOR LURUS %d") % ekor(d, 180), (xb + 9.2, ym + .8), ka, "cl"), (q["ujung"], (xb + 1.6, ya + t - 1.3), ka, "cl")):
        if not t_: continue
        with K.lapis("TEKS"), K.tag("cara baca"): K.teks(t_, r, p[1], h, j)
        with K.lapis("NOTASI"), K.tag("tunjuk"): K.poli([(r + (.6 if j == "cr" else -.6), p[1]), p], G["arsir"], "#444", tutup=False)
    _tulis(K, "LUAR KE LUAR" if kecil else "PANJANG LUAR KE LUAR", (xa + xb) / 2, ym + 1.6)
    return ya + t
