# Analisa harga di tab Audit

Buat analisa **Audit B untuk setiap kode tipe kusen, pintu dan jendela**, termasuk tipe yang memiliki padanan AHS. Rinci dimensi, kuantitas dan satuan komponen, hardware, finishing dan upah sesuai lingkup. Gunakan Audit A untuk analisa proyek selain bukaan, misalnya untuk roster, grating, railing, paket khusus, dan rincian pembentuk harga dari baris pending yang sudah dibahas.

Pakai tarif AHS yang sepadan terlebih dahulu dan cari pembanding pasar untuk komponen tanpa padanan. Jika memakai tarif paket dari AHS atau penawaran pemasok, catat sumber, satuan tagih dan rincian yang sudah tercakup di Audit. Kenakan tarif paket satu kali.

## Cari padanan AHS Serasa

1. Mulai dari tab `AHS` di workbook RAB, sumber dropdown **F · Spec**. Baca uraian, kategori, satuan, harga dan kode (A:E). Cari dengan nama pekerjaan, sinonim, metode, kategori, satuan, atau kode yang sudah dikenal. Jika istilah proyek berbeda, cari kata inti di katalog. Nama baris di B atau hasil dari proyek lain hanya petunjuk pencarian.
2. Cocokkan fungsi, spesifikasi, metode, satuan, dan cakupan tarif. Jika ada padanan untuk seluruh baris standar, pakai tipe `ahs` dengan uraian persis dari AHS A di F. Jaga dropdown aktif serta VLOOKUP E (kode), G (satuan), dan I (harga). Uraian proyek tetap di B dan keterangan lokasi atau metode tambahan di C atau Audit. Periksa bahwa baris masuk **Audit C · Item AHS yang terpakai**. Untuk harga pengganti yang sudah disetujui pengguna, pertahankan identitas AHS di F dan tautkan tarif pengganti sesuai aturan kroscek harga.
3. Jika padanan tersedia di tab AHS tetapi belum muncul di dropdown, periksa sumber/rentang validasi dan perbaiki pada baris yang dikerjakan agar mencakup uraian resmi tersebut. Saat mengaudit RAB lama, kroscek baris dengan Spec ketik manual, kode lokal atau harga ketik langsung, terutama Bab II. Jika padanan ditemukan, pindahkan ke dropdown dalam lingkup revisi dan pertahankan volume serta rujukan ukurnya.
4. Buat analisa proyek baru di Audit hanya bila pencarian AHS yang bisa diverifikasi tidak menemukan padanan lengkap. Catat istilah/kode yang sudah dicek dan alasan kandidat tidak cocok. Gunakan kembali AHS untuk komponen yang sepadan melalui `AHS:<uraian persis>`. Riset harga pasar hanya untuk komponen yang belum tercakup, lalu beri kode proyek pada paket analisa. Jika katalog belum bisa diperiksa, tandai harga menunggu verifikasi AHS dan lanjutkan bagian yang sudah terukur.

## Kode analisa proyek

- Untuk setiap analisa harga baru, gunakan format `<KODE-PROYEK>-<KELOMPOK>-<ITEM>` dengan huruf kapital, angka bila diperlukan, dan tanda hubung. Ambil kode proyek dari konvensi proyek atau awalan yang sudah dipakai di Audit. Jika belum ada, gunakan singkatan nama proyek yang mudah dikenali dan catat di Audit untuk pemakaian konsisten.
- Contoh `JRM-BT-PED` untuk beton bertulang pedestal dan `JRM-PREP-MOB` untuk mobilisasi. Untuk analisa bukaan baru, pakai awalan proyek juga, misalnya `JRM-KSN-P01`.
- Periksa kode di Audit dan RAB sebelum menambahnya. Pakai ulang kode yang analisa, satuan, spek dan cakupannya sama. Untuk analisa berbeda, tambahkan pembeda pada bagian akhir, misalnya varian spek atau dimensi bila menghasilkan paket harga berbeda. Pertahankan kode AHS resmi sebagai identitas sumber dan kode proyek yang sudah tertaut. Pakai satu kode proyek yang sama pada baris analisa dan baris RAB pemakainya.

## Bentuk di input (`audit[]`)
```json
{"code": "JRM-KSN-P01", "group": "kusen", "sat": "unit",
 "name": "Pintu rangka aluminium 4 inci, kaca tempered 6 mm, 1 daun; 90,0 × 240,0 cm",
 "note": "Ukuran dari model (bbox kusen), daun menghadap Koridor",
 "dimension_recipe": {"kind": "strip", "params": {"panels": 1, "frame": 0.04, "glazed": true}},
 "dimensions": {"w": 0.9, "h": 2.4},
 "components": [
   {"name": "Kusen aluminium powder coat 4 inci; 5,70 m + susut 5%", "name_template": "Kusen aluminium powder coat 4 inci; {frame_m:.2f} m + susut 5%",
    "sat": "m1", "formula": "frame_m*1.05", "koef": 5.98, "price": 69000,
    "src": "Platinum Aluminium • 13-11-2026", "price_status": "market_reference", "url": "https://…"},
   {"name": "Engsel stainless 4 inci, 3 buah per daun", "sat": "buah", "formula": "3*panels", "koef": 3, "price": 85000,
    "src": "Estimasi anggaran • 13-11-2026", "price_status": "estimated"},
   {"name": "Upah pasang kusen + daun", "sat": "m2", "formula": "area", "koef": 2.16, "price": 175000,
    "src": "AHS:Pemasangan … (bila ada) / estimasi", "price_status": "estimated"}
 ]}
```
- `price` berisi nilai rupiah per satuan komponen atau `"AHS:<uraian AHS persis>"` untuk mengambil tarif AHS live. Gunakan tarif AHS final sesuai satuan pada tab AHS.
- `src` = sumber + tanggal; `url` bila ada (jadi tautan di kolom Sumber). `price_status`: `ahs` | `supplier` | `market_reference` | `estimated`.
- `formula` + `dimension_recipe` → koefisien dihitung ulang otomatis saat ukuran bukaan di SKP berubah (viewport,
  `core/analysis.py`). Parameter: `w h area frame_m seal_m panels leaf_w leaf_h leaf_m glass_w glass_h glass_area glass_m
  bill_glass_area glass_panels infill_area infill_m` (+ `_mm` untuk ukuran). Rumus hanya `+ - * / min max ceil`.
- `kind`: `strip` (pintu/jendela berangka daun; `glazed` = berkaca), `slide` (geser; `overlap`, `leaf_w_override`),
  `fixed` (kaca mati berkusen), `frameless` (kaca tanpa kusen daun).
- Kode tipe dipakai bersama untuk bukaan yang ukuran, konfigurasi, bahan, finishing dan paket hardwarenya identik. Pisahkan kode saat ukuran atau spesifikasi paket berubah dan periksa rujukan pasangannya pada revisi.

## Komponen minimum per jenis
| jenis | komponen (urut) |
|---|---|
| Pintu kayu swing | kusen kayu (m³ atau m1 profil), daun (panel/solid core, m² atau unit), engsel sesuai kebutuhan daun, handle, kunci, silinder, door stop, cat/politur (m²), sekrup dan angkur, upah kusen dan daun |
| Pintu/jendela aluminium swing/casement | kusen aluminium (m1), profil daun (m1), kaca per lembar dan tepi yang diproses, lis/U-channel, karet sesuai sisi, engsel, handle dan kunci sesuai daun, sealant, backer rod, sekrup, angkur, upah |
| Pintu/jendela geser | kusen + rel atas/bawah, profil daun, roda 2/daun, kaca, karet & sikat, kunci geser, sealant, angkur, upah |
| Kaca mati / etalase | kusen, kaca (tebal & jenis), gosok tepi, lis, karet, sealant, angkur, upah |
| Kaca frameless swing | kaca sesuai tebal, jenis dan detail proyek, floor hinge/patch fitting, handle tarik, kunci lantai, sealant, upah |
| Pintu kamuflase panel atau roster | daun per set, material penutup dan rangka pendukung, hardware sesuai mekanisme, dimensi dan berat daun, finishing kedua sisi jika ada, serta fabrikasi dan pemasangan |
| Roster | modul roster (buah = luas ÷ luas modul, susut 5%), adukan, plester/aci tepi bila ada, upah per m² |
| Grating / railing baja | baja (kg dari m² × kg/m² atau m1 × kg/m1), cat dasar + finish, angkur/baut, las & fabrikasi, upah pasang |

1. Ukur **lubang** untuk pengurang dinding, **ukuran luar kusen** untuk profil utama, dan **ukuran daun atau panel bersih** untuk profil daun, kaca, panel dan perlengkapannya. Catat ukuran, jumlah daun/bidang, tipe bukaan, lokasi, elevasi serta bahan dan finishing pada Audit tipe.
2. Hitung profil dari sisi yang ada dan pembagi. Hitung rel dari panjang bentang dan susunan rel. Untuk sliding atau salipan perhitungkan overlap, lebar panel, segmen tetap dan panel bergerak. Hitung kaca `jumlah panel × lebar bersih × tinggi bersih` per ukuran, termasuk tepi yang diproses. Terapkan minimum tagihan kaca, susut atau potongan profil berdasarkan pemasok atau metode yang dicatat.
3. Hitung hardware **per daun atau set** sesuai mekanisme. Anggarkan dudukan/pengikat, sealant, upah fabrikasi, pemasangan dan finishing dalam paket sesuai lingkup. Untuk beberapa bidang yang sengaja dipesan sebagai satu set, uraikan komponennya di Audit dan hitung set sekali di RAB.
4. Keliling perapihan openingan diukur pada sisi yang benar-benar dikerjakan dan dicatat per elevasi. Untuk bukaan dengan dua jamb dan kepala, panjangnya `2 × tinggi + lebar`. Untuk empat sisi, `2 × (tinggi + lebar)`. Aplikasi ke lebar reveal yang disepakati, perhitungkan sudutan dan profil/tali air yang relevan. Pisahkan paket openingan dari plester/aci muka dinding. Jika lebar, bahan dan metode sama, gunakan satu harga satuan untuk lingkup yang sama. Acuan lebar 15 cm di JRM berlaku saat ditetapkan untuk proyek.

## Harga dan kroscek pasar
Kelas spek **menengah, mengikuti desain** (material yang terlihat di model/render atau disebut pengguna). Jangan memilih spek
atau merek termurah demi angka kecil; harga pasar wajar dari supplier/distributor resmi, bukan harga promo terendah.
Total yang di bawah rentang Rp/m² wajar ([cakupan](cakupan.md)) adalah tanda spek terlalu murah atau objek terlewat.

1. Lakukan [pencarian AHS Serasa](#cari-padanan-ahs-serasa) dahulu. Pakai `"AHS:<uraian>"` untuk komponen yang sepadan. Simpan kode dan tarif sumber untuk penelusuran.
2. Jika padanan AHS tidak tersedia atau kurang tepat, riset harga untuk komponen yang diperlukan. Cantumkan nama pemasok, tautan atau referensi penawaran, tanggal cek, lokasi dan satuan asli pada kolom Sumber di Audit. Samakan ukuran kemasan, panjang batang, jumlah isi, mutu, harga kirim, pajak, susut, alat, upah dan lingkup pemasangan sebelum membandingkan. Misalnya harga besi per batang dikonversi ke Rp/kg dengan panjang batang terverifikasi × berat kg/m. Tandai asumsi panjang atau mutu yang belum pasti.
3. Susun harga terpasang dari `Σ(koefisien × tarif komponen)`. Beri status penawaran supplier, pembanding pasar, atau estimasi anggaran. Gunakan harga historis proyek dengan tanggal transaksi dan kondisi pembelian. Untuk pekerjaan tanpa pembanding cukup, catat keterbatasan dan dasar estimasinya. Asumsi spesifikasi yang material masuk `note` dan dilaporkan bersama dampak biayanya.
4. Saat diminta kroscek seluruh harga, kelompokkan baris berulang berdasarkan kode, satuan, harga dan lingkup. Periksa kesesuaian dengan AHS atau Audit di setiap versi RAB. Bandingkan dengan rujukan pasar setara, tandai indikasi mahal, dan beri status tersendiri untuk harga yang belum punya pembanding setara. Catat baris pemakai, selisih biaya, fase jika ada, serta apakah pembanding hanya bahan, hanya upah, atau harga lengkap. Pisahkan harga pasar terverifikasi dari harga target tender.
5. Saat pengguna meminta menerapkan harga usulan, masukkan tarif proyek ke Audit dan tautkan I RAB ke tarif itu. Jika spek dan lingkup masih sama, pertahankan kode, uraian, dan validasi AHS sebagai identitas serta rekam tarif AHS sebelumnya untuk pembanding. Jika spek atau lingkup berubah, pilih AHS lain yang cocok atau tetapkan kode analisa baru. Perbarui status di kroscek harga bila tab tersebut digunakan.

## Tab Audit
Builder menulis: Kode | Uraian / Komponen | Satuan | Koef | Harga Komponen | Jumlah (=D×E) | Sumber | Harga Satuan (=SUM) |
Dipakai di RAB (rentang baris, mis. `RAB: F512:F530`). Harga satuan di RAB merujuk sel Harga Satuan analisa.
