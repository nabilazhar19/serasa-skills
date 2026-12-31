#!/usr/bin/env python3
"""tahapan.py: checklist 7 tahap perencanaan. Menilai data proyek, menyebut posisi sekarang, dan satu langkah berikutnya.

  tahapan.py <folder _serasa>                                   posisi, butir yang belum lulus, satu pertanyaan atau langkah
  tahapan.py <folder> --mulai denah,skp,ded                     catat bahan yang sudah ada waktu proyek masuk (pilihan di bawah)
  tahapan.py <folder> --lulus 1.3,1.4 --oleh Rani --bukti "..." tandai butir lulus; --bukti berisi apa yang dicek dan hasilnya
  tahapan.py <folder> --gagal 3.5 --oleh AI --bukti "..."       catat temuan yang belum beres
  tahapan.py <folder> --tidak-perlu 2.6 --oleh Rani --bukti "alasan"
  tahapan.py <folder> --tunda 1.10 --oleh Rani --bukti "alasan"  lanjut dulu, butirnya tetap jadi utang sampai sebelum gambar kerja
  tahapan.py <folder> --semua                                   seluruh checklist
  tahapan.py --dokumen                                          cetak references/tahapan.md

Bahan: denah, skp, dwg, ded, struktur, mep, rab, bangun (sedang atau sudah dibangun), renovasi. Boleh kosong: --mulai ""

Aturan: butir "otomatis" dinilai dari data, tidak bisa ditandai tangan. Butir tidak bisa ditandai lulus selama tahap sebelumnya
belum lulus atau ditunda atas nama orang. Semua yang ditunda harus beres sebelum tahap 5, karena gambar kerja dipakai membangun.
Kalau elemen disiplin yang dipakai butir itu berubah di model, butirnya minta dicek ulang.
Butir 1.15, 2.12, 2.13, dan 3.9 memakai cek_logika.cjs, yang dijalankan sendiri dari sini tiap modelnya berubah.
Butir 1.17, 2.14, 3.11, dan 4.5 membaca lembar kerja analisis.py: hal yang belum ada aturannya, hitungan tangan, dan bentrok yang harus dilihat orang.
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys

BAHAN = ("denah", "skp", "dwg", "ded", "struktur", "mep", "rab", "bangun", "renovasi")
STR_RX = re.compile(r"^(K\d|K-|B\d|B-|BL-|RB-|SL-|PL-|TG-|PD-|BP)")
SISTEM = {"air-bersih": "air bersih", "air-bekas": "air bekas", "air-kotor": "air kotor", "air-hujan": "air hujan", "vent": "vent", "kabel-stop": "kabel stopkontak", "kabel-lampu": "kabel lampu", "titik": "titik listrik"}

# ---------------------------------------------------------------- definisi
# butir: (id, jenis, judul, syarat lulus, pertanyaan ke PA | langkah AI, opsi)
#   jenis: otomatis = dinilai skrip · ai = dikerjakan dan dibuktikan AI · pa = keputusan PA/arsitek
#   opsi: bila = cuma ada kalau bahan itu ada; tanpa = cuma ada kalau bahan itu tidak ada; lewat = boleh "tidak perlu"; opsional = ditawarkan, tidak ikut dihitung dan tidak menahan tahap
TAHAP = [
 (1, "Validasi denah dan 3D arsitektur", "SKP arsitektur dan denah", "model ARS berkode, beda denah dan 3D nol, analisis lingkungan kalau dipakai", "ARS", [
  ("1.1", "pa", "Data dasar proyek", "lokasi, fungsi, jumlah lantai, penanggung jawab, dan target biaya tercatat di kartu", "Lokasinya di mana, berapa lantai, dan siapa penanggung jawab tiap bagiannya?", {}),
  ("1.2", "ai", "Model 3D dibuat dari bahan yang ada", "semua lantai di denah atau brief sudah jadi model berkode", "Bangun model sederhana berkode dari denah. Ukuran yang tidak tertulis ditanyakan, jangan diukur dari gambar.", {"tanpa": "skp"}),
  ("1.3", "ai", "Denah per lantai diambil dari 3D", "tiap lantai punya denah dari model dan PA mengenali semua ruangnya", "Potong model per lantai jadi denah, tunjukkan ke PA.", {"tanpa": "denah"}),
  ("1.4", "ai", "DWG dibaca per layer", "layer dinding, kusen, dan as sudah dipetakan; skala dicek ke satu ukuran tertulis", "Petakan layer DWG dan cek skalanya.", {"bila": "dwg"}),
  ("1.5", "ai", "DED lama dibandingkan dengan 3D", "tiap beda DED dan 3D tercatat beserta mana yang dipakai", "Audit DED per lembar terhadap model. DED jadi pembanding, bukan sumber.", {"bila": "ded"}),
  ("1.6", "ai", "Bagian yang sudah dibangun dicatat", "elemen yang sudah jadi diberi fase eksisting dan ukurannya dikunci", "Tanya bagian mana yang sudah jadi di lapangan, lalu tandai di model.", {"bila": "bangun"}),
  ("1.7", "ai", "Elemen lama, bongkar, dan baru dipisah", "semua elemen punya atribut fase", "Beri fase eksisting, bongkar, atau baru ke tiap elemen.", {"bila": "renovasi"}),
  ("1.8", "otomatis", "Semua elemen berkode", "0 elemen tanpa kode dan 0 kode ganda di QA", "Jalankan `kode`, `sync`, lalu `cek`.", {}),
  ("1.9", "ai", "Denah dan 3D cocok", "ruang, ukuran, bukaan, dan tangga di denah sama dengan model; beda = 0 atau sudah diputuskan", "Bandingkan denah dan model per ruang, tanyakan tiap beda.", {}),
  ("1.14", "ai", "Nama ruang", "semua ruang yang kebaca dari model punya nama; nama ikut denah, yang tidak ada di denah pakai usulan AI", "Isi nama ruang dari denah, lalu beri nama usulan buat sisanya tanpa bertanya. Sebutkan ke PA nama mana yang usulan.", {}),
  ("1.10", "ai", "As, level, tangga, dan tinggi bebas", "as dan level dikunci; injakan tangga nyaman (2R+T 60-65 cm, tanjakan maks 18 cm); tinggi bebas minimal 2,0 m", "Cek as, level, dan tangga di model.", {}),
  ("1.11", "ai", "Tebal dinding dan kolom rata", "tebal hebel, plester, dan aci dihitung dari lebar kolom; kolom tidak menonjol", "Hitung susunan lapisan dinding per lantai dari lebar kolom.", {}),
  ("1.15", "otomatis", "Kusen dimodel sekali", "tidak ada pintu atau jendela yang dihitung dua kali, misalnya versi terbuka dan tertutup", "Pilih satu versi yang dihitung, pindahkan yang satu lagi ke tag tanpa kode.", {}),
  ("1.16", "ai", "Arsitektur bisa dibangun", "model sudah dilihat lewat potongan di tangga, toilet, talang, fasad, dan plafon: atap bertemu pas di nok dan jurai, talang dan penutupnya ada, plafon punya rangka, penggantung, dan tepi, toilet dan ruang luar turun 50 mm, shower lebih rendah lagi, dan sanitairnya muat menurut gambar pabrik", "Potong model di titik-titik itu, bandingkan satu per satu dengan logika konstruksi. Yang belum ada dimodelkan sekarang, jangan ditunda ke gambar.", {}),
  ("1.17", "otomatis", "Analisis wajib arsitektur", "tiap baris di lembar kerja analisis.py tahap 1 dijawab dengan angka dan bukti, temuannya sudah dibereskan, dan titik kelilingnya sudah dilihat di potongan", "Jalankan analisis.py --tahap 1, jawab barisnya satu per satu.", {}),
  ("1.12", "pa", "Arsitektur dikunci", "PA menyatakan denah dan 3D ini yang dipakai", "Denah dan 3D ini sudah final buat lanjut ke struktur?", {}),
  ("1.13", "ai", "Analisis lingkungan", "matahari, suhu, cahaya, dan angin dihitung dari model arsitektur saja tanpa tag struktur dan MEP, tidak ada ruang yang bocor, dan ruang yang panas, gelap, atau pengap sudah ditunjukkan ke PA", "Jalankan serasa-env dari model arsitektur. Tag STR dan MEP masuk exclude_tags. Pelat yang jadi satu-satunya lantai atau atap tetap diikutkan supaya ruangnya tertutup. Tunjukkan temuannya ke PA; kalau desain berubah, butir arsitektur dicek ulang.", {"lewat": True, "opsional": True}),
 ]),
 (2, "Struktur", "model ARS yang sudah lulus, mutu bahan, lokasi, data tanah", "model STR, struktur.json, tulangan.json", "STR", [
  ("2.1", "ai", "Struktur lama diaudit", "tiap beda antara struktur lama, model, dan hitungan baru tercatat", "Baca tabel tipe dan denah struktur lama ke struktur_ded.json, bandingkan dengan hitungan.", {"bila": "struktur"}),
  ("2.10", "ai", "Kondisi lapangan jelas", "bagian yang sudah dibangun, ukurannya, dan bedanya dengan gambar dan model diambil dari catatan terakhir atau dijawab orang yang tahu; hitungan memakai yang di lapangan", "Baca dulu catatan lapangan terakhir. Yang belum tercatat ditanyakan sekali: bagian mana yang sudah dibangun, dan ada yang beda dari gambar?", {"bila": "bangun"}),
  ("2.2", "otomatis", "Data hitungan lengkap", "mutu beton, mutu besi, selimut, Ss, S1, dan kelas tanah terisi", "Mutu beton dan besinya berapa, dan ada laporan tanah atau sondir?", {}),
  ("2.3", "otomatis", "Rangka lengkap di model", "pondasi, sloof, kolom, balok, dan pelat ada di model", "Susun kolom di titik yang tertutup dinding, balok mengikuti bentang, sampai pondasi.", {}),
  ("2.4", "otomatis", "Rangka tersambung", "struktur.json cocok dengan model sekarang dan tidak ada elemen lepas", "Jalankan rangka_beton.py, sambungkan elemen yang lepas.", {}),
  ("2.5", "otomatis", "Kekuatan dan tulangan", "tulangan.cjs menyatakan semua kolom, balok, sloof, pelat, lendutan, simpangan, dan tiang lulus", "Jalankan tulangan.cjs. Yang gagal dicarikan letak atau bentuk yang tidak mengganggu arsitektur dulu, baru diperbesar, lalu ulangi.", {"kecuali": True}),
  ("2.6", "ai", "Rangka atap", "rangka tertutup segitiga, semua batang bertemu di buhul, penyaluran ke kolom atau ring balok jelas", "Modelkan rangka atap dan tumpuannya.", {"lewat": True}),
  ("2.7", "otomatis", "Pondasi dan tangga", "tulangan.cjs menyatakan semua pile cap, tiang, telapak, dan tangga lulus, dan tidak ada data yang masih ditanyakan", "Jawab yang ditanyakan tulangan.cjs, perbesar yang gagal, lalu hitung ulang.", {"kecuali": True}),
  ("2.8", "ai", "Struktur cocok dengan arsitektur", "tidak ada kolom atau balok yang memotong bukaan, tangga, atau tinggi bebas", "Cek struktur terhadap bukaan dan ruang di 3D.", {}),
  ("2.12", "otomatis", "Dinding, lantai, dan tangga menyatu dengan beton", "dinding naik dari beton sampai balok, plat, atau atap; semua yang diinjak punya beton di bawahnya; beton yang dicor bareng tidak bercelah", "Perbaiki di model menurut daftar temuannya, lalu sync. Yang memang disengaja dicatat atas nama PA.", {}),
  ("2.13", "otomatis", "Variasi besi dibatasi", "ukuran beton yang sama paling banyak punya tiga macam besi", "Samakan besi elemen yang mirip ke yang lebih kuat, lalu hitung ulang.", {}),
  ("2.14", "otomatis", "Analisis wajib struktur", "jejak beban, hitungan tangan, sambungan ke beton lama, ujung yang menggantung, dan urutan cor dijawab di lembar kerja analisis.py tahap 2, dan baris berisikonya dibaca sesi kedua", "Jalankan analisis.py --tahap 2 dengan effort tertinggi, jawab barisnya satu per satu.", {}),
  ("2.9", "ai", "Bagian yang belum dihitung otomatis", "yang tertulis di belum_dihitung di tulangan.json dihitung terpisah atau dinyatakan tidak ada, hitungannya disimpan", "Hitung yang ada di daftar belum_dihitung di tulangan.json dan simpan hitungannya.", {}),
  ("2.11", "ai", "Hasil lolos dua hitungan terpisah", "daftar beban dicocokkan ulang ke model (dinding, tangga, tandon, tanaman, atap), lalu elemen paling berat dan tiap jenis tumpuan dihitung ulang dengan cara yang tidak memakai mesin yang sama; bedanya kecil atau sebabnya sudah diketahui", "Cocokkan daftar beban ke model dulu, karena dua hitungan dengan daftar yang sama bisa sama-sama salah. Lalu hitung ulang dengan cara lain sebelum rencana struktur ditunjukkan ke PA. Kalau hasilnya beda, cari sebabnya dulu.", {}),
 ]),
 (3, "MEP", "model ARS dan STR yang sudah lulus, titik yang diinginkan arsitek", "model MEP dengan sistem dan diameter", "MEP", [
  ("3.1", "pa", "Titik dan kebutuhan", "posisi sanitair, lampu, saklar, stopkontak, AC, pompa, toren, dan shaft disetujui", "Titik lampu, stopkontak, AC, dan sanitairnya sudah sesuai mau lu? Shaft-nya di mana?", {}),
  ("3.2", "ai", "MEP lama diaudit", "jumlah dan letak alat, urutan sistem, arah aliran, dan ukuran di diagram lama sudah dibandingkan dengan kebutuhan dan model; tiap beda tercatat", "Baca diagram sistemnya sebelum memodel, bukan cuma denahnya: hitung alatnya (pompa, tangki, panel), ikuti alirannya, lalu bandingkan dengan kebutuhan bangunan.", {"bila": "mep"}),
  ("3.3", "otomatis", "Semua sistem ada", "air bersih, air bekas, air kotor, air hujan, vent, kabel stopkontak, kabel lampu, dan titik listrik ada di model", "Modelkan sistem yang belum ada.", {}),
  ("3.4", "otomatis", "Diameter terisi", "semua ruas pipa punya diameter", "Isi atribut D di tiap ruas pipa.", {}),
  ("3.5", "ai", "Ukuran sesuai kebutuhan", "diameter, kemiringan, daya, dan jumlah grup dihitung dari beban alat", "Hitung kebutuhan air, buangan, dan listrik, cocokkan dengan ukuran di model.", {}),
  ("3.6", "ai", "Jalur dan titik sesuai aturan", "lewat shaft, plafon, atau tertanam di dinding; tidak menembus kolom, tidak melayang, tidak di luar dinding perimeter; level dan susunan titik sama dengan gambar dan enak dilihat di 3D", "Periksa tiap jalur dan titik di model terhadap gambar, ambil screenshot sebelum bilang beres.", {}),
  ("3.7", "ai", "Jalur tersambung", "tiap titik tersambung sampai sumber atau pembuangannya, arah alirannya benar, dan pipa buangan miring ke arah buang", "Telusuri tiap titik sampai ujung sistemnya, cek arah aliran dan beda tinggi kedua ujung pipa buangan.", {}),
  ("3.9", "otomatis", "Ujung pipa, saringan, dan alat gantung", "tiap ujung pipa berakhir di kran, alat, floor drain, roof drain, bak kontrol, atau saluran kota; floor drain ada di sudut dan dekat sanitairnya; tiap dak, talang, dan atap datar punya roof drain; ujung vent cukup tinggi; lampu, kipas, dan alat yang menggantung punya kode", "Perbaiki di model menurut daftar temuannya. Floor drain dan roof drain dimodel sebagai benda, bukan cuma ujung pipa. Benda tanpa kode tidak masuk gambar, beban listrik, dan RAB.", {}),
  ("3.10", "ai", "Titik pipa ikut gambar pabrik", "jarak lubang kloset ke dinding jadi, tinggi titik air, dan ukuran meja cocok dengan gambar teknis alat yang dipakai", "Buka gambar teknis pabrik tiap alat, lalu cocokkan jaraknya di model. Produk yang belum dipilih diisi yang setara dulu, dengan sumber dan tanggalnya, lalu disebutkan ke PA.", {}),
  ("3.11", "otomatis", "Analisis wajib MEP", "jejak air tiap alat, tempat pipa, tangki dalam tanah, daya listrik, dan lubang kontrol dijawab di lembar kerja analisis.py tahap 3", "Jalankan analisis.py --tahap 3 dengan effort tertinggi, jawab barisnya satu per satu.", {}),
  ("3.8", "pa", "MEP diterima", "PA sudah melihat jalurnya di 3D, atau sudah bilang cukup melihatnya di gambar kerja", "Jalur MEP-nya mau lu lihat di 3D, atau cukup di gambar kerja nanti?", {}),
 ]),
 (4, "Cek bentrok semua disiplin", "model ARS, STR, dan MEP yang sudah lulus", "daftar bentrok nol", "*", [
  ("4.1", "otomatis", "Bentrok nol", "QA memeriksa STR, ARS, dan MEP, semua pasangan sempat dicek, dan tidak ada bentrok tersisa", "Isi clash_disiplin \"STR|ARS|MEP\" di serasa.json, jalankan `cek`, bereskan temuannya.", {}),
  ("4.2", "ai", "Tembusan diperiksa", "tiap pipa yang menembus balok atau pelat punya posisi dan selongsong yang aman", "Daftar tembusan pipa di balok dan pelat, cek satu per satu.", {"lewat": True}),
  ("4.3", "ai", "Elemen yang tidak bisa dicek otomatis", "tiap pasangan yang belum pasti sudah dilihat di 3D dan diputuskan bentrok atau bukan, termasuk kusen, kaca, AC, dan alat tanpa kode", "Buka daftar perlu_dilihat di laporan QA dan lihat satu per satu di model. Jangan melaporkan bentrok nol sebelum daftar ini habis.", {}),
  ("4.5", "otomatis", "Analisis wajib bentrok", "pasangan yang mesin tidak bisa putuskan, tembusan balok, pipa rendah, kode kembar, dan cara memasangnya dijawab di lembar kerja analisis.py tahap 4, dan baris berisikonya dibaca sesi kedua", "Jalankan analisis.py --tahap 4 dengan effort tertinggi, jawab barisnya satu per satu.", {}),
  ("4.4", "pa", "Hasil gabungan diterima", "PA sudah melihat model gabungan, atau sudah bilang cukup melihatnya di gambar kerja", "Model gabungannya mau lu lihat dulu, atau langsung dibikin gambar kerjanya?", {}),
 ]),
 (5, "Gambar kerja dan detail", "model gabungan yang sudah lulus", "PDF gambar kerja", "*", [
  ("5.1", "ai", "Lembar arsitektur", "semua lembar arsitektur di daftar gambar ada: situasi, denah, atap, tampak, potongan, dinding, lantai, plafon, toilet, dapur, tangga, kusen, fasad, produk, dan detailnya", "Gambar ulang dari ukuran di model dengan pustaka gambar Serasa. Irisan model yang dirapikan tidak dipakai. Jenis lembar yang belum ada contohnya digambar satu dulu dan tampil di halaman progres, lalu koreksinya dipakai di semua lembar sejenis.", {}),
  ("5.2", "ai", "Lembar struktur", "denah tiap level, pondasi, detail penulangan, dan daftar potong bengkok besi (BBS) sama dengan tulangan.json; tabel tipenya di lembar yang sama", "Gambar lembar struktur, cocokkan tiap tipe dengan tulangan.json.", {}),
  ("5.3", "ai", "Lembar MEP", "denah air, buangan, dan listrik per lantai sama dengan model, dan tiap sistem punya isometri atau diagramnya", "Gambar lembar MEP di atas denah pucat, satu sistem satu warna.", {}),
  ("5.4", "pa", "Detail khusus", "detail yang butuh keputusan arsitek (fasad, kanopi, sambungan) sudah masuk model dan gambar", "Ada detail khusus yang mau lu kembangin sendiri, misalnya fasad atau kanopi?", {"lewat": True}),
  ("5.5", "otomatis", "Gambar lulus pemeriksa", "semua lembar lulus pemeriksa gambar, nilai gampang dipahami dan cocok teknis masing-masing minimal 8 dari 10 dari penilai yang bukan penggambarnya, semua isi wajib terjawab, dan gambarnya dari model yang sekarang", "Jalankan pemeriksa gambar sampai kosong, minta dinilai sesi lain yang cuma dikasih gambarnya, jawab semua isi wajib, lalu kirim sebagai set lengkap.", {}),
  ("5.6", "pa", "Gambar diterima", "PA sudah memeriksa PDF", "Gambar kerjanya sudah oke?", {}),
 ]),
 (6, "Finalisasi model, spek, dan tampilan", "gambar kerja yang sudah diterima", "model terkunci dan spek lengkap", "*", [
  ("6.1", "otomatis", "Semua tipe punya spek", "tidak ada tipe di model yang belum ada di katalog", "Lengkapi katalog tipe yang disebut `tanya.py bolong`.", {}),
  ("6.2", "ai", "Model, gambar, dan spek cocok", "jumlah bukaan, tipe, dan spek sama di model dan gambar", "Jalankan `selisih` antara model dan gambar.", {}),
  ("6.3", "ai", "Tampilan viewport", "warna, label, dan lapisan benar; tampilan lapangan tanpa harga", "Terbitkan, buka tiap tampilan, cek hasilnya.", {}),
  ("6.4", "pa", "Desain teknis dikunci", "PA menyatakan model dan spek terkunci", "Model dan spek ini dikunci buat dihitung RAB-nya?", {}),
 ]),
 (7, "RAB final", "model dan spek yang sudah dikunci", "RAB AHS lengkap", "*", [
  ("7.1", "ai", "RAB lama diaudit", "beda uraian dan volume terhadap model tercatat; RAB lama cuma pembanding", "Bandingkan RAB lama dengan volume model.", {"bila": "rab"}),
  ("7.2", "otomatis", "RAB lengkap", "RAB ada, semua tipe punya baris, dan tidak ada baris asumsi", "Jalankan `rab`, lengkapi baris yang asumsi atau belum ada.", {}),
  ("7.5", "ai", "Harga masih berlaku", "tiap harga punya sumber dan tanggal; yang lebih tua dari 3 bulan sudah diperbarui atau ditandai", "Cek sumber dan tanggal tiap harga, perbarui yang lebih tua dari 3 bulan.", {}),
  ("7.3", "ai", "Volume cocok dengan model", "tiap baris dilacak ke benda di model yang benar-benar diukurnya, dan selisih volume utama dan besi maks 2% atau alasannya tercatat", "Buka benda yang diukur tiap baris dan pastikan itu memang barang yang ditulis di uraiannya, jangan percaya nama elemennya. Lalu cocokkan volume dan besinya.", {}),
  ("7.4", "pa", "RAB diterima", "PA sudah memeriksa; fee desain tidak dicampur", "RAB finalnya sudah oke?", {}),
 ]),
]


def rd(d, n):
    try: return json.load(open(os.path.join(d, n), encoding="utf-8"))
    except (OSError, ValueError): return None


def cap(x): return hashlib.md5(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def sidik_struktur(E):
    """sidik jari elemen struktur di viewport/elemen.json: berubah kalau ada elemen struktur yang ditambah, dihapus, digeser, atau diganti ukurannya"""
    return cap(sorted([str(e.get("t")), [round(v) for v in e.get("b") or []]] for e in E if STR_RX.match(str(e.get("t") or ""))))


def disiplin(e):
    x = str(e.get("disiplin") or "").upper()[:3]
    return x if x in ("STR", "MEP") else "ARS"


SINI = os.path.dirname(os.path.abspath(__file__))
if SINI not in sys.path: sys.path.insert(0, SINI)


def sidik_logika(d):
    """rumusnya sama dengan sidik di cek_logika.cjs"""
    b = b""
    for f in ("viewport/elemen.json", "struktur.json", "ruang.json", "logika_boleh.json"):
        if os.path.exists(os.path.join(d, f)): b += open(os.path.join(d, f), "rb").read()
    return hashlib.md5(b).hexdigest()[:12]


def sidik_model(d):
    """dicatat kirim() di serasa-gambar waktu gambarnya lulus"""
    try: return hashlib.md5(open(os.path.join(d, "viewport", "elemen.json"), "rb").read()).hexdigest()[:12]
    except OSError: return None


def logika(d):
    """temuan cek_logika.cjs untuk data yang sekarang. Kalau basi atau belum ada, dijalankan di sini, supaya tidak ada yang bisa lupa"""
    s = sidik_logika(d); skrip = next((p for p in (os.path.join(SINI, "cek_logika.cjs"), os.path.expanduser("~/serasa-skills/skills/serasa-os/scripts/cek_logika.cjs")) if os.path.exists(p) and os.path.exists(os.path.join(os.path.dirname(p), "..", "..", "..", "web", "src", "ruang.js"))), None)
    segar = lambda j: j and j.get("sidik") == s and (not skrip or j.get("skrip") in (None, hashlib.md5(open(skrip, "rb").read()).hexdigest()[:12]))
    j = rd(d, "logika.json")
    if segar(j): return j
    node = shutil.which("node") or next((p for p in ("/opt/homebrew/bin/node", "/usr/local/bin/node") if os.path.exists(p)), None)
    if not (skrip and node and os.path.exists(os.path.join(d, "viewport", "model.json"))): return None
    try: subprocess.run([node, skrip, d], capture_output=True, timeout=180)
    except (OSError, subprocess.SubprocessError): return None
    j = rd(d, "logika.json"); return j if segar(j) else None


class Data:
    def __init__(s, d):
        s.p = rd(d, "project.json") or {}; me = rd(d, "model_elements.json") or {}; s.E = me.get("elements") or s.p.get("elemen") or []
        s.qa = s.p.get("qa") or {}; s.rab = rd(d, "rab.json") or {}; s.st = rd(d, "struktur.json"); s.tl = rd(d, "tulangan.json"); s.ve = rd(d, "viewport/elemen.json") or []
        s.dasar = rd(d, "struktur_ded.json") or rd(d, "struktur_desain.json")
        s.per = {k: [e for e in s.E if disiplin(e) == k] for k in ("ARS", "STR", "MEP")}
        f = lambda e: [e.get("kode"), e.get("tipe"), [round(v) for v in e.get("bbox") or []], round(e.get("vol") or 0, 3), e.get("sys"), e.get("D")]
        s.sidik = {k: cap(sorted(json.dumps(f(e)) for e in v)) for k, v in s.per.items()}
        s.sidik["*"] = cap(s.sidik); s.d = d; s._lg = 0

    @property
    def lg(s):
        if s._lg == 0: s._lg = logika(s.d)
        return s._lg


# ---------------------------------------------------------------- penilaian otomatis: (True lulus | False gagal | None belum ada data, keterangan)
def a_kode(D):
    if not D.E: return None, "belum ada hasil sync"
    if "tanpa_kode_n" not in D.qa: return None, "QA belum dijalankan"
    n, g = D.qa.get("tanpa_kode_n") or 0, D.qa.get("kode_ganda") or []
    return not n and not g, f"{n} elemen tanpa kode, {len(g)} kode ganda"


def a_data(D):
    s = D.dasar
    if not s: return None, "struktur_desain.json atau struktur_ded.json belum ada"
    b, l = s.get("bahan") or {}, s.get("lokasi") or {}; l = {str(k).lower(): v for k, v in l.items()}
    k = [n for k, n in (("fc", "mutu beton"), ("fy", "mutu besi ulir"), ("fys", "mutu besi polos"), ("selimut", "selimut beton")) if not b.get(k)] + [n for k, n in (("ss", "Ss"), ("s1", "S1"), ("situs", "kelas tanah")) if l.get(k) in (None, "") and (s.get("beban") or {}).get(k) in (None, "")]
    return not k, "belum ada: " + ", ".join(k) if k else "lengkap"


def a_rangka(D):
    if not D.ve and not D.per["STR"]: return None, "belum ada elemen struktur"
    t = [str(e.get("t") or "") for e in D.ve] or [str(e.get("tipe") or "") for e in D.per["STR"]]
    k = [n for n, rx in (("pondasi", r"^(PD|BP)"), ("sloof", r"^SL"), ("kolom", r"^K(\d|-)"), ("balok", r"^(B|BL|RB)-?\d")) if not any(re.match(rx, x) for x in t)]
    lantai = {e.get("lv") or e.get("level") for e in D.ve or D.E if re.match(r"^K(\d|-)", str(e.get("t") or e.get("tipe") or ""))}
    if len(lantai) > 1 and not any(x.startswith("PL") for x in t): k.append("pelat lantai")
    return not k, "belum ada: " + ", ".join(k) if k else "lengkap"


def a_sambung(D):
    if not D.st: return None, "struktur.json belum ada"
    if not D.st.get("sidik") or D.st["sidik"] != sidik_struktur(D.ve): return False, "struktur.json bukan dari model yang sekarang"
    c = [x for x in D.st.get("catatan") or [] if re.search(r"tidak tersambung|tidak dekat|tidak masuk", x)]
    return not c, "; ".join(c)[:300] if c else f"{len(D.st.get('batang') or [])} batang tersambung"


def a_tulangan(D):
    t = D.tl
    if not t: return None, "tulangan.json belum ada"
    if not D.st or not t.get("sidik") or t["sidik"] != D.st.get("sidik") or t["sidik"] != sidik_struktur(D.ve): return False, "hitungan tulangan bukan dari model yang sekarang"
    g = [k for k, h in (t.get("elemen") or {}).items() if not h.get("lulus")] + (["pelat"] if (t.get("pelat") or {}).get("gagal") else []) + [u[0] for u in t.get("umum") or []]
    return bool(t.get("lulus")), f"{len(g)} belum lulus: " + ", ".join(g[:8]) if g else f"{len(t.get('elemen') or {})} tipe lulus, rangka {t.get('sistem')}"


def a_bawah(D):
    r, k = a_tulangan(D)
    if r is None or "bukan dari model" in k: return r, k
    b = D.tl.get("bawah")
    if not b: return None, "pondasi dan tangga belum dihitung, jalankan tulangan.cjs terbaru"
    g = [n for x in ("pondasi", "tangga") for n, h in (b.get(x) or {}).items() if not h.get("lulus")]; t = b.get("tanya") or []
    return bool(b.get("lulus")), "; ".join(([f"belum lulus: {', '.join(g[:8])}"] if g else []) + t[:3]) or f"{len(b.get('pondasi') or {})} tipe pondasi, {len(b.get('tangga') or {})} tangga"


def a_sistem(D):
    m = D.per["MEP"]
    if not m: return None, "belum ada elemen MEP"
    ada = {str(e.get("sys")) for e in m}; umum = "kabel" in ada   # sys "kabel" = kabel yang belum dibedakan stopkontak atau lampu
    k = [n for s, n in SISTEM.items() if s not in ada and not (umum and s.startswith("kabel-"))]
    return not k, "belum ada: " + ", ".join(k) if k else "lengkap"


# alat yang ikut sistem air tapi bukan ruas pipa: dikenali dari kode tipe atau namanya, bukan ditebak dari bentuk
ALAT_KODE, ALAT_NAMA = re.compile(r"^(BK|ST|TO|PJ|SR|SU)-?\d", re.I), re.compile(r"tangki|toren|tandon|septi[ck]|bak[ _-]?kontrol|filter|pompa|\bpump|resapan|biopori|roof ?drain|floor ?drain|water ?heater|grease ?trap", re.I)


def alat(e): return not e.get("D") and bool(ALAT_KODE.match(str(e.get("tipe") or "")) or any(ALAT_NAMA.search(str(e.get(k) or "")) for k in ("tipe", "nama", "kode", "tag")))


def a_diameter(D):
    p = [e for e in D.per["MEP"] if str(e.get("sys") or "").startswith(("air", "vent", "luapan")) and e.get("sys") != "titik-air"]; a = [e for e in p if alat(e)]; p = [e for e in p if not alat(e)]
    if not p: return None, "belum ada pipa"
    k = [str(e.get("kode") or e.get("nama") or "tanpa kode") for e in p if not e.get("D")]
    return not k, f"{len(k)} dari {len(p)} ruas tanpa diameter" + (": " + ", ".join(k[:8]) if k else "") + (f"; {len(a)} alat bukan pipa, tidak dihitung" if a else "")


def a_bentrok(D):
    c = D.qa.get("bentrok_cakupan")
    if not isinstance(D.qa.get("bentrok"), list): return None, "cek bentrok belum dijalankan"
    if not c: return None, "laporan QA belum mencatat disiplin yang diperiksa, jalankan `cek` lagi dengan plugin terbaru"
    k = [x for x in ("STR", "ARS", "MEP") if not (c.get("diperiksa") or {}).get(x)]
    if k: return False, "belum ikut diperiksa: " + ", ".join(k)
    if c.get("dicek", 0) < c.get("pasangan", 0): return False, f"baru {c['dicek']} dari {c['pasangan']} pasangan, naikkan qa.clash_maks"
    n = len(D.qa["bentrok"]); s = c.get("perlu_dilihat")
    return not n, f"{n} bentrok antar benda solid" + (f"; {s} pasangan lain belum pasti dan harus dilihat di 3D (butir 4.3)" if s else "" if s == 0 else "; benda yang bukan solid atau tanpa kode belum ikut dicek, perbarui plugin")


def a_katalog(D):
    if not D.p: return None, "belum ada hasil sync"
    k = D.p.get("tipe_tanpa_katalog") or []; return not k, f"{len(k)} tipe tanpa spek" + (": " + ", ".join(k[:8]) if k else "")


def a_rab(D):
    r = D.p.get("rab") or {}
    if not r.get("total"):                      # RAB yang disusun lewat Sheet tersimpan di rab.json, bukan di project.json
        if not D.rab.get("total"): return None, "RAB belum ada"
        b, t = D.rab.get("baris") or [], len(D.rab.get("tunggu") or []); a = sum(bool(x.get("asumsi")) or x.get("st") == "taksir" for x in b)
        if not b: return False, "rab.json tidak punya baris"
        return not t and not a, f"{len(b)} baris di rab.json, {t} belum ada harga, {a} volume taksiran. Cakupan per tipe belum bisa dicek dari rab.json"
    i = [x for b in r.get("bab") or [] for x in b.get("items") or []]; a, k = sum(bool(x.get("asumsi")) for x in i), D.p.get("tipe_tanpa_rab") or []
    return not a and not k, f"{a} baris asumsi, {len(k)} tipe tanpa baris RAB"


# sebutan temuan cek_logika di checklist
LOGIKA = {"beton": "lantai atau tangga tanpa beton", "dinding": "dinding tidak sampai balok atau plat", "ngambang": "dinding ngambang", "alas": "lantai yang dindingnya mulai di atas keramik", "celah": "beton bercelah", "fd": "masalah floor drain", "rd": "masalah roof drain", "pipa": "ujung pipa tanpa sambungan", "vent": "ujung vent kurang tinggi", "besi": "ukuran beton dengan besi lebih dari 3 macam", "ganda": "kusen dimodel dua kali", "gantung": "benda menggantung tanpa kode"}


def a_logika(*jenis):
    def f(D):
        if not D.lg: return None, "model belum diperiksa logika konstruksinya"
        t = [x for x in D.lg.get("temuan") or [] if x.get("jenis") in jenis]; b = [x for x in t if not x.get("boleh")]; n = {j: sum(x["jenis"] == j for x in b) for j in jenis}
        k = ", ".join(f"{v} {LOGIKA[j]}" for j, v in n.items() if v) or "tidak ada temuan"; c = "; ".join(f"{x['ruang'] + ': ' if x.get('ruang') else ''}{x['ket']}" for x in b[:3])
        return not b, k + (f". Yang pertama: {c}" if c else "") + (f". {len(t) - len(b)} lagi sengaja begitu atas nama orangnya" if len(t) > len(b) else "")
    return f


def a_gambar(D):
    g = rd(D.d, "periksa_gambar.json")
    if not g: return None, "set gambar belum dikirim lewat pemeriksa"
    L = g.get("lembar") or []
    if not g.get("lulus"): return False, f"{len(L)} lembar masih draf, belum lulus pemeriksa"
    if not g.get("lengkap"): return False, f"baru {len(L)} lembar yang dikirim, belum satu set lengkap"
    if D.ve and g.get("sidik") != sidik_model(D.d): return False, "model berubah sesudah gambarnya dikirim, cek lagi lembar yang kena"
    return True, f"{len(L)} lembar lulus, nilai terendah {min([min(x.get('paham', 0), x.get('teknis', 0)) for x in L] or [0])} dari 10"


def a_analisis(n):
    def f(D):
        import analisis; return analisis.nilai(D.d, n)
    return f


OTOMATIS = {"1.17": a_analisis(1), "2.14": a_analisis(2), "3.11": a_analisis(3), "4.5": a_analisis(4), "1.8": a_kode, "1.15": a_logika("ganda"), "2.12": a_logika("beton", "dinding", "ngambang", "alas", "celah"), "2.13": a_logika("besi"), "3.9": a_logika("pipa", "fd", "rd", "vent", "gantung"), "5.5": a_gambar, "2.2": a_data, "2.3": a_rangka, "2.4": a_sambung, "2.5": a_tulangan, "2.7": a_bawah, "3.3": a_sistem, "3.4": a_diameter, "4.1": a_bentrok, "6.1": a_katalog, "7.2": a_rab}
BATAS_TUNDA = 5   # butir yang ditunda harus beres sebelum tahap ini
LEWAT_QA = {"1.8": "ARS", "4.1": "*"}   # butir yang membaca laporan QA -> disiplin yang tidak boleh berubah sesudahnya


# ---------------------------------------------------------------- nilai
def butir_proyek(punya):
    """definisi yang berlaku untuk bahan proyek ini"""
    ada = lambda o: ("bila" not in o or o["bila"] in punya) and ("tanpa" not in o or o["tanpa"] not in punya)
    return [(n, nama, ma, kl, ds, [b for b in bt if ada(b[5])]) for n, nama, ma, kl, ds, bt in TAHAP]


def wajib(B): return [x for x in B if not x["opsional"]]


def nilai(d, S=None):
    S = S or rd(d, "tahapan.json") or {}
    D = Data(d); T = []; buka = bersih = True; q = S.get("qa") or {}
    if D.qa.get("waktu") and q.get("waktu") != D.qa["waktu"]: q = S["qa"] = dict(waktu=D.qa["waktu"], sidik=D.sidik)   # model waktu QA terakhir dijalankan
    for n, nama, ma, kl, ds, bt in butir_proyek(S.get("punya") or []):
        B = []
        for i, jenis, judul, syarat, langkah, o in bt:
            c = (S.get("butir") or {}).get(i) or {}; x = dict(id=i, jenis=jenis, judul=judul, syarat=syarat, langkah=langkah, status="belum", ket="", opsional=bool(o.get("opsional")))
            if jenis == "otomatis":
                r, x["ket"] = OTOMATIS[i](D)
                if i in LEWAT_QA and r is not None and q and q["sidik"][LEWAT_QA[i]] != D.sidik[LEWAT_QA[i]]: r, x["ket"] = None, "model berubah sejak QA terakhir, jalankan `cek` lagi"
                x["status"] = "belum" if r is None else "lulus" if r else "gagal"
                if x["status"] != "lulus" and c.get("status") == "ditunda": x.update(status="ditunda", ket=f"{x['ket']}. Ditunda oleh {c['oleh']}: {c['bukti']}")
                if x["status"] != "lulus" and c.get("status") == "tidak_perlu": x.update(status="pengecualian", ket=f"{x['ket']}. Pengecualian oleh {c['oleh']}: {c['bukti']}")
            elif c:
                x.update(status=c["status"], ket=f"{c.get('bukti', '')} ({c.get('oleh')}, {c.get('tgl')})")
                if c["status"] == "lulus" and c.get("sidik") != D.sidik[ds]: x.update(status="cek_ulang", ket="model berubah sejak dicek: " + x["ket"])
            x["ok"] = x["status"] in ("lulus", "tidak_perlu", "pengecualian"); B.append(x)
        if n == BATAS_TUNDA: buka = buka and bersih
        sip = all(x["ok"] for x in wajib(B)); bersih = bersih and sip
        T.append(dict(tahap=n, nama=nama, masukan=ma, keluaran=kl, butir=B, lulus=bersih and buka, siap=buka)); buka = buka and all(x["ok"] or x["status"] == "ditunda" for x in wajib(B))
    # posisi = tahap pertama yang masih punya kerjaan; kalau tinggal utang yang ditunda, balik ke tahap utang itu
    sisa = lambda t: any(not x["ok"] and x["status"] != "ditunda" for x in wajib(t["butir"]))
    kini = next((t for t in T if t["tahap"] < BATAS_TUNDA and sisa(t)), None) or next((t for t in T if not t["lulus"]), None)
    # tahap sesudah posisi sekarang yang sudah ada isinya: dikerjakan duluan, belum sah
    lompat = [t for t in T if kini and t["tahap"] > kini["tahap"] and any(x["status"] not in ("belum",) for x in t["butir"])]
    return S, D, T, kini, lompat


# dashboard dibaca orang: nama perintah dan berkas diganti bahasa biasa. Checklist di terminal tetap memakai yang asli.
AWAM = {
 "1.17": "Jawab lembar analisis arsitektur satu per satu, dengan angka dan buktinya.",
 "2.14": "Jawab lembar analisis struktur satu per satu, dengan angka dan buktinya.",
 "3.11": "Jawab lembar analisis MEP satu per satu, dengan angka dan buktinya.",
 "4.5": "Jawab lembar analisis bentrok satu per satu, dengan angka dan buktinya.",
 "1.8": "Beri kode ke elemen yang belum punya, lalu periksa ulang modelnya.",
 "1.13": "Hitung matahari, suhu, cahaya, dan angin dari model arsitektur saja, tanpa struktur dan MEP.",
 "2.1": "Baca tabel tipe dan denah struktur lama, lalu bandingkan dengan hitungan baru.",
 "2.4": "Susun rangka dari model, lalu sambungkan elemen yang lepas.",
 "2.5": "Hitung ulang kekuatan dan tulangan. Yang gagal diperbesar atau dibantu balok dan kolom tambahan.",
 "2.7": "Lengkapi data yang ditanyakan, perbesar yang gagal, lalu hitung ulang.",
 "2.9": "Hitung terpisah bagian yang belum tercakup hitungan otomatis, lalu simpan hasilnya.",
 "2.12": "Perbaiki di model menurut daftar temuannya, lalu kirim ulang datanya. Yang memang disengaja dicatat atas nama PA.",
 "3.4": "Isi diameter di tiap ruas pipa.",
 "4.1": "Periksa bentrok struktur, arsitektur, dan MEP sekaligus, lalu bereskan temuannya.",
 "4.3": "Cek elemen yang tidak bisa diperiksa otomatis lewat potongan 3D.",
 "5.2": "Gambar lembar struktur, cocokkan tiap tipe dengan hasil hitungan tulangan.",
 "6.1": "Lengkapi spek tipe yang belum ada di katalog.",
 "6.2": "Bandingkan model dengan gambar kerja, lalu bereskan selisihnya.",
 "7.2": "Hitung RAB, lalu lengkapi baris yang masih asumsi atau belum ada.",
}
BIASA = [(" di lembar kerja analisis.py tahap 1", " di lembar analisisnya"), (", jalankan analisis.py --tahap 1", ""), (" di lembar kerja analisis.py tahap 2", " di lembar analisisnya"), (", jalankan analisis.py --tahap 2", ""), (" di lembar kerja analisis.py tahap 3", " di lembar analisisnya"), (", jalankan analisis.py --tahap 3", ""), (" di lembar kerja analisis.py tahap 4", " di lembar analisisnya"), (", jalankan analisis.py --tahap 4", ""), (", lalu catat lewat --bersih", ""), ("struktur_desain.json atau struktur_ded.json", "data bahan dan lokasi"), ("struktur.json, tulangan.json", "hitungan rangka dan tulangan"), ("struktur.json", "hitungan rangka"), ("tulangan.json", "hitungan tulangan"), ("tulangan.cjs terbaru", "hitungan terbaru"), ("tulangan.cjs", "hitungan"), ("belum_dihitung", "daftar yang belum dihitung"),
         ("jalankan `cek` lagi dengan plugin terbaru", "periksa ulang dengan plugin terbaru"), ("jalankan `cek` lagi", "periksa ulang"), (", naikkan qa.clash_maks", ""), ("QA", "pemeriksaan model"), ("model ARS, STR, dan MEP", "model arsitektur, struktur, dan MEP"), ("ARS dan STR", "arsitektur dan struktur"), ("STR, ARS, dan MEP", "struktur, arsitektur, dan MEP"), ("model ARS", "model arsitektur"), ("model STR", "model struktur")]


def biasa(x):
    for a, b in BIASA: x = x.replace(a, b)
    return x


def papan(d):
    """isi dashboard perencanaan di viewport: semua tahap dan butir yang berlaku, dinilai saat ini, tanpa data mentah"""
    S, D, T, kini, _ = nilai(d); b = berikut(kini) if "punya" in S else None
    return dict(versi=1, dinilai=datetime.datetime.now().astimezone().isoformat(timespec="minutes"), punya=S.get("punya"), kini=kini and kini["tahap"], berikut=b and b["id"], batas_tunda=BATAS_TUNDA,
                tahap=[dict(n=t["tahap"], nama=t["nama"], masukan=biasa(t["masukan"]), keluaran=biasa(t["keluaran"]), lulus=t["lulus"], siap=t["siap"], butir=[dict({k: x[k] for k in ("id", "jenis", "judul", "status", "ok", "opsional")}, syarat=biasa(x["syarat"]), langkah=AWAM.get(x["id"], x["langkah"]), ket=biasa(x["ket"])) for x in t["butir"]]) for t in T])


def papan_ringkas(P):
    """baris proyek di halaman depan"""
    B = [x for t in P["tahap"] for x in wajib(t["butir"])]; t = next((t for t in P["tahap"] if t["n"] == P["kini"]), None); b = next((x for x in B if x["id"] == P["berikut"]), None)
    return dict(dicatat=P["punya"] is not None, kini=P["kini"], nama=t and t["nama"], per=[[sum(x["ok"] for x in wajib(t["butir"])), len(wajib(t["butir"])), t["lulus"]] for t in P["tahap"]],
                berikut=b and dict(id=b["id"], jenis=b["jenis"], judul=b["judul"], langkah=b["langkah"]), gagal=sum(x["status"] == "gagal" for x in (t["butir"] if t else [])), ditunda=sum(x["status"] == "ditunda" for x in B))


def ringkas(T, kini):
    hit = lambda t: dict(tahap=t["tahap"], nama=t["nama"], lulus=sum(x["ok"] for x in wajib(t["butir"])), butir=len(wajib(t["butir"])))
    return dict(**(hit(kini) if kini else dict(tahap=None)), per=[dict(hit(t), sah=t["lulus"], belum=[dict(id=x["id"], judul=x["judul"], status=x["status"], ket=x["ket"][:160]) for x in wajib(t["butir"]) if not x["ok"]]) for t in T])


def simpan(d, S, T, kini):
    S["versi"] = 1; S["ringkas"] = ringkas(T, kini); f = os.path.join(d, "tahapan.json")
    json.dump(S, open(f + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(f + ".tmp", f)


def berikut(kini):
    """satu langkah: temuan gagal dulu, lalu sesuai urutan checklist"""
    if not kini: return None
    B = [x for x in wajib(kini["butir"]) if not x["ok"]]
    return next((x for x in B if x["status"] in ("gagal", "cek_ulang")), None) or next((x for x in B if x["status"] != "ditunda"), B[0])


TANDA = {"lulus": "✓", "tidak_perlu": "–", "pengecualian": "!", "gagal": "✗", "cek_ulang": "↻", "ditunda": "→", "belum": "○"}


def teks(S, T, kini, lompat, semua=False):
    if "punya" not in S: return "Bahan awal proyek belum dicatat. Tanyakan ke PA: yang sudah ada apa saja, dari denah, SKP, DWG, DED, struktur, MEP, RAB, dan apakah sudah dibangun? Lalu jalankan --mulai."
    o = [f"Tahap {kini['tahap']} dari 7: {kini['nama']}, {sum(x['ok'] for x in wajib(kini['butir']))} dari {len(wajib(kini['butir']))} butir lulus" if kini else "Semua tahap perencanaan lulus"]
    for t in T:
        if semua or t is kini:
            if semua: o.append(f"\n{t['tahap']}. {t['nama']}" + (" · lulus" if t["lulus"] else ""))
            o += [f" {TANDA[x['status']]} {x['id']} {x['judul']}" + (f": {x['ket']}" if x["ket"] else "") for x in t["butir"] if semua or not x["ok"] and not x["opsional"]]
    o += [f"! {x['id']} {x['judul']}: {x['ket']}" for t in T for x in t["butir"] if x["status"] == "pengecualian" and not semua]
    u = [x["id"] for t in T for x in t["butir"] if x["status"] == "ditunda"]
    if u: o.append(f"Ditunda, harus beres sebelum tahap {BATAS_TUNDA}: " + ", ".join(u))
    for t in lompat: o.append(f"Dikerjakan duluan, belum sah: tahap {t['tahap']} {t['nama']} ({sum(x['ok'] for x in t['butir'])}/{len(t['butir'])})")
    p = [x for t in T if t["lulus"] or not wajib([y for y in t["butir"] if not y["ok"]]) for x in t["butir"] if x["opsional"] and not x["ok"]]
    if p: o.append("Opsional, tawarkan sekali: " + ", ".join(f"[{x['id']}] {x['judul']}" + (f" ({x['ket']})" if x["ket"] else "") for x in p) + ". Kalau PA nggak mau, catat --tidak-perlu atas nama dia")
    b = berikut(kini)
    if b: o.append(("Tanya PA: " if b["jenis"] == "pa" else "Langkah berikutnya: ") + f"[{b['id']}] {b['langkah']}")
    return "\n".join(o)


def tandai(d, ids, status, oleh, bukti):
    if not (oleh or "").strip() or not (bukti or "").strip(): sys.exit("--oleh dan --bukti wajib diisi")
    S, D, T, kini, _ = nilai(d)
    if "punya" not in S: sys.exit("jalankan --mulai dulu")
    peta = {x["id"]: (t, x) for t in T for x in t["butir"]}; opsi = {b[0]: b[5] for t in TAHAP for b in t[5]}; ds = {t[0]: t[4] for t in TAHAP}
    for i in ids:
        if i not in peta: sys.exit(f"butir {i} tidak ada di proyek ini")
        t, x = peta[i]
        if status == "lulus" and x["jenis"] == "otomatis": sys.exit(f"{i} dinilai dari data, tidak bisa ditandai: {x['ket']}")
        if status == "tidak_perlu" and not (opsi[i].get("lewat") or opsi[i].get("kecuali")): sys.exit(f"{i} {x['judul']} wajib, tidak bisa dilewati")
        if status == "ditunda" and x["opsional"]: sys.exit(f"{i} opsional, tidak menahan apa pun. Kalau tidak dipakai, pakai --tidak-perlu")
        if status == "ditunda" and t["tahap"] >= BATAS_TUNDA: sys.exit(f"{i} tidak bisa ditunda: mulai tahap {BATAS_TUNDA} semuanya harus beres")
        if status in ("tidak_perlu", "ditunda") and oleh.strip().lower() in ("ai", "claude", "codex"): sys.exit("melewati atau menunda butir harus atas nama orang yang memutuskan")
        if status == "lulus" and x["jenis"] == "pa" and oleh.strip().lower() in ("ai", "claude", "codex"): sys.exit(f"{i} keputusan PA, isi --oleh dengan nama orangnya")
        if status != "gagal" and not t["siap"]: sys.exit(f"{i} belum bisa ditandai: tahap {kini['tahap']} {kini['nama']} belum lulus. Butir yang belum: " + ", ".join(b["id"] for b in kini["butir"] if not b["ok"]) + ". Kalau PA mau lanjut dulu, pakai --tunda atas nama dia")
    for i in ids: S.setdefault("butir", {})[i] = dict(status=status, oleh=oleh.strip(), tgl=datetime.date.today().isoformat(), bukti=bukti.strip()[:400], sidik=D.sidik[ds[peta[i][0]["tahap"]]])
    return S


def dokumen():
    J = {"otomatis": "skrip", "ai": "AI", "pa": "PA"}
    o = ["# Checklist 7 tahap perencanaan", "", "File ini dicetak dari `scripts/tahapan.py --dokumen`. Ubah isinya di skrip, bukan di sini.", "",
         "- Dinilai **skrip**: dari data proyek, tidak bisa ditandai tangan. **AI**: dikerjakan AI, wajib ada bukti. **PA**: keputusan orang, ditanyakan satu per satu.",
         "- Tahap berikutnya belum bisa ditandai lulus selama tahap sebelumnya belum lulus atau ditunda. Kalau pengguna minta hasil dari tahap yang lebih jauh, kerjakan, tapi sebut bahwa hasilnya belum sah dan butir mana yang kurang.",
         f"- Boleh lanjut dulu: PA bisa menunda butir tahap 1-{BATAS_TUNDA - 1} atas namanya dengan alasan (`--tunda`). Tahap berikutnya terbuka, tapi butirnya tetap tampil sebagai utang dan semuanya harus beres sebelum tahap {BATAS_TUNDA}, karena gambar kerja dipakai membangun.",
         "- Analisis lingkungan opsional: ditawarkan sekali sesudah arsitektur dikunci, tidak menahan tahap, dan boleh dilewati. Modelnya arsitektur saja. Perubahan struktur atau MEP tidak membuka lagi butirnya, perubahan arsitektur iya.",
         "- Model berubah: butir yang memakai disiplin itu minta dicek ulang.",
         "- Struktur tidak menunggu persetujuan orang; yang menentukan lulus adalah hitungannya. Butir 2.5 dan 2.7 cuma bisa dikecualikan atas nama orang yang memutuskan, dan pengecualiannya terus ditampilkan.", ""]
    for n, nama, ma, kl, _, bt in TAHAP:
        o += [f"## {n}. {nama}", "", f"Masukan: {ma}. Hasil: {kl}.", "", "| Butir | Dinilai | Lulus kalau | Langkah atau pertanyaan |", "|---|---|---|---|"]
        o += [f"| {i} {ju}" + (f" (kalau ada {q['bila']})" if "bila" in q else f" (kalau belum ada {q['tanpa']})" if "tanpa" in q else " (opsional)" if "opsional" in q else "") + f" | {J[je]} | {sy} | {la} |" for i, je, ju, sy, la, q in bt] + [""]
    return "\n".join(o).rstrip() + "\n"


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("data", nargs="?"); a.add_argument("--mulai"); a.add_argument("--lulus"); a.add_argument("--gagal"); a.add_argument("--tidak-perlu", dest="tidak_perlu"); a.add_argument("--tunda", dest="ditunda"); a.add_argument("--oleh"); a.add_argument("--bukti"); a.add_argument("--semua", action="store_true"); a.add_argument("--dokumen", action="store_true"); o = a.parse_args()
    if o.dokumen: sys.stdout.write(dokumen()); sys.exit()
    if not o.data or not os.path.isdir(o.data): sys.exit("folder _serasa tidak ada")
    S = rd(o.data, "tahapan.json") or {}
    if o.mulai is not None:
        p = [x.strip() for x in o.mulai.split(",") if x.strip()]; salah = [x for x in p if x not in BAHAN]
        if salah: sys.exit(f"bahan tidak dikenal: {', '.join(salah)}. Pilihan: {', '.join(BAHAN)}")
        S["punya"] = p; json.dump(S, open(os.path.join(o.data, "tahapan.json"), "w", encoding="utf-8"), ensure_ascii=False)
    for st in ("lulus", "gagal", "tidak_perlu", "ditunda"):
        v = getattr(o, st)
        if v: S = tandai(o.data, [x.strip() for x in v.split(",")], st, o.oleh, o.bukti); json.dump(S, open(os.path.join(o.data, "tahapan.json"), "w", encoding="utf-8"), ensure_ascii=False)
    S, D, T, kini, lompat = nilai(o.data)
    if "punya" in S: simpan(o.data, S, T, kini)
    print(teks(S, T, kini, lompat, o.semua))
