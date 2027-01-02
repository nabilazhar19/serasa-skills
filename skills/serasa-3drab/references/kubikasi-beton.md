# Kubikasi beton dan empat subitem FRS


Gunakan tab `Kubikasi Beton` jika struktur didukung model atau data volume proyek yang dapat ditelusuri. Untuk struktur yang masih skematik, catat basis ukur dan asumsi pembesian/bekisting di Audit. Ukuran konstruksi dan perubahan kapasitas mengikuti detail struktur yang disetujui.

## Volume dan pengelompokan

- Urutkan RAB per elevasi fisik: pondasi atau underground, level masing-masing, antara lantai untuk tangga bila ada, lalu dak/atap. Di dalam setiap elevasi, kelompokkan jenis elemen sesuai urutan RAB. Buat satu kelompok per tipe, dimensi, elevasi dan spesifikasi, dengan rincian tiap elemen fisik yang dapat ditelusuri. Bored pile memakai diameter dan jumlah titik, pile cap memakai panjang × lebar × tebal, kolom dan balok memakai penampang, dan pelat memakai tebal.
- Gunakan kolom **Elevasi**, **Jenis elemen**, **Dimensi**, **Jumlah**, **Bruto model (m³)**, **Koreksi irisan**, **Neto RAB (m³)**, dan **Dasar pengukuran**. Bruto berasal dari solid yang diperiksa lewat SerasaRAB atau rumus dimensi yang ditelusuri ke sumber. Hitung satu kali setiap elemen fisik, termasuk saat model koordinasi menampilkan instans struktur yang sama lebih dari sekali.
- Di setiap baris detail struktur yang berasal dari 3D, isi kolom **Ruang (C)** dengan `N elemen model` untuk kelompok jenis, dimensi dan elevasi pada baris itu, seperti `4 elemen model` untuk kolom pedestal 15 × 30 cm. Untuk borepile tulis `N titik`, lalu datum, kedalaman atau keterangan cor kepala bila relevan. Gunakan jumlah dari model terverifikasi yang sama dengan kolom Jumlah di Kubikasi Beton. Jika satu baris menggabungkan beberapa kelompok sumber, jumlahkan elemen fisik yang unik dan tautkan rincian sumbernya. Untuk baris berbasis DED atau volume pending, sebutkan sumber atau status yang sebenarnya.
- Beri satu pemilik volume per sambungan seperti pile cap–pedestal, sloof–kolom, balok–kolom atau balok–pelat. Kurangi irisan dengan ukuran yang dapat dipertanggungjawabkan. Bila model sudah dipisah di muka sambungan, hitung kembali bruto aktif dan rekonsiliasikan allowance lama. Hitung hanya sisa koreksi yang belum tercakup dalam geometri baru. Pisahkan volume bruto, koreksi, dan neto agar efek revisi terlihat.
- Bored pile normal = Σ `PI() × (diameter/2)² × panjang bersih shaft`. Ambil titik, datum dan panjang dari sumber yang sama dengan Neraca Tanah. Jika tambahan cor kepala untuk bobokan termasuk biaya beton, tautkan kuantitas tambahan itu ke baris bobokan dalam Neraca Tanah. Pisahkan panjang jasa bor dari m³ beton. Kuantitas pekerjaan tanah memakai bagian struktur yang benar-benar mengisi galian.

## Sumber struktur

1. Dengan gambar struktur, baca denah fondasi, tiap lantai, potongan, detail sambungan, tabel tipe dan daftar pembengkokan besi (BBS). Catat revisi, lembar dan as. Cocokkan setiap elemen dari fondasi, sloof, kolom, balok, pelat, tangga sampai dak dengan geometri yang dapat diukur. Selisih belum diputuskan dicatat. Hindari menjumlah gambar, model dan BBS sebagai objek berbeda.
2. Tanpa gambar atau untuk bagian yang belum lengkap, panggil `$serasa-strfast`. Gunakan data denah, potongan dan ukuran terverifikasi. Susun register skematik tumpuan, dimensi, bentang, elevasi, kontak dan konflik. Untuk portal yang didukung, pakai hasil `SerasaStrFast.check` v2. RAB saja tidak memerlukan edit SKP. Jika StrFast tidak tersedia, gunakan tabel koordinasi dari sumber terukur dan nyatakan keterbatasannya. Jangan memakai rasio balok sebagai dasar diameter tulangan.
3. Per elemen tentukan volume bruto, kepemilikan irisan, volume neto, sisi cetakan dan dua jenis tulangan. Kuantitas skematik diberi H kuning. Ketika gambar tersedia kemudian, ganti basis elemen yang sama dan rekonsiliasi semua rumus, termasuk tanah dan rekap. Jangan menambah duplikat.

## Empat subitem di Bab III

Simpan satu entri per ID fisik di register lokal. Di Kubikasi Beton tambahkan luas kontak neto, kg ulir, kg polos dan rujukan BBS. Di RAB gunakan judul kelompok yang memuat tipe, dimensi dan lokasi, lalu empat baris berikut secara berurutan. Bila beberapa elemen identik dikelompokkan, jumlahkan nilai dari ID unik per komponen dan pertahankan rincian tiap elemen. Kolom H mengacu kuantitas komponen masing-masing. Ambil I dari AHS sesuai satuan atau sel analisa Audit, J = H × I. Jumlahkan J sekali, tanpa harga tambahan di judul.

| Baris | Satuan | Dasar kuantitas dan cakupan harga |
|---|---|---|
| Bekisting | m² | Luas kontak aktual cetakan. Kolom persegi panjang empat sisi = 2(b+h) × tinggi. Balok dua sisi dan alas = (tinggi sisi kiri + tinggi sisi kanan + lebar bawah) × panjang bersih. Pelat memakai soffit bersih ditambah tepi yang dicetak. Kurangi kontak yang tidak dicetak, muka bersama, bukaan atau cor langsung tanah sesuai metode. Cek panel, perancah, siklus pakai, upah pasang dan bongkar dalam harga. |
| Besi ulir | kg | Kelompokkan menurut jenis dan diameter dari detail. Jumlahkan banyak batang × panjang potong per batang × berat nominal per meter. Pakai panjang dengan kait, tekukan, penyaluran dan sambungan sesuai detail sekali. |
| Besi polos | kg | Hitung dengan cara yang sama untuk batang polos terverifikasi. Jangan otomatis menganggap semua sengkang polos atau semua batang pokok ulir. Periksa bendrat, kehilangan, upah potong, rakit dan pasang agar teralokasi sekali. |
| Beton saja | m³ | Beton neto sesuai mutu dan metode. Gunakan harga beton tanpa besi dan bekisting. Periksa apakah pengangkutan, alat, cor dan curing sudah masuk. Tunjukkan alokasi pelaksanaan di analisa tanpa tagihan ganda. |

Di luar empat komponen, jasa bor dan bobokan dilacak ke pekerjaan yang memang menanggungnya. Jika hanya ada penawaran gabungan, minta rincian atau buat analisa komponen sepadan. Jangan menambahkan harga gabungan atau membagi rata. Pertahankan biaya paket lama sebagai pembanding non-tagih. Bandingkan jumlah empat biaya dengan cakupan setara.

Jika BBS belum ada, gunakan koefisien terpisah kg/m³ per jenis elemen dan jenis besi hanya bila ada acuan pembanding yang bisa ditelusuri. Tandai estimasi dan sumbernya. Jangan membagi koefisien gabungan secara sembarang. Bagian yang belum punya dasar tetap pending sendiri. Jika jenis besi atau bekisting dipastikan tidak dipakai, jelaskan alasan dan tampilkan nol terverifikasi tanpa biaya, bukan nol karena kurang data. Berat dari BBS tidak berubah otomatis karena koreksi irisan beton. Verifikasi desain struktur dan detail konstruksi terpisah.

## Register untuk frs.py

Ikuti [contoh](../examples/frs.json). Satu baris `structure` per elemen ber-ID unik dengan `source` dan `basis` bernilai `DED` atau `StrFast`. Isi `gross_m3` dan `overlap_m3`, `faces_m2` dan `excluded_m2`. Pengurang nol harus didukung pengecekan kontak. Isi `ulir` dan `polos` masing-masing dengan daftar potong `qty, cut_m, kg_m` atau objek `{"kg_m3":90,"source":"rujukan contoh"}` jika benar-benar didukung. Catat diameter, mutu dan rujukan di register. Pakai `estimates` berupa daftar nama komponen estimasi tambahan. Nilai hilang tetap pending. Daftar kosong berarti nihil terverifikasi, lengkapi misalnya `"none":{"polos":"BBS hanya mencantumkan ulir"}`.

Contoh pemeriksaan offline di folder kerja, dengan `STRFAST` menunjuk folder [skill pendamping versi 2](../INSTALL-MANUAL.md#instalasi). Gunakan frame terverifikasi proyek dan simpan laporan hanya setelah perintah berhasil.

```sh
ruby "$STRFAST/scripts/strfast_sketchup.rb" frame.json > portal-check.json
```

Untuk `--strfast` gunakan JSON keluaran check portal versi 2, tanpa mengubah koordinat. Cocokkan semua ID `placement` dengan entri `basis: "StrFast"`. Jangan isi ulang `gross_m3` atau `faces_m2` untuk ID ini. Modul menghitung prisma dari daftar dimensi portal, lalu mengurangi `overlap_m3` dan `excluded_m2` yang tetap wajib diisi. Periksa khusus sambungan balok–pelat dan kolom–balok. Hasil awal mengasumsikan tiga sisi balok dan empat sisi kolom. Untuk sistem dengan muka tambahan, gunakan tabel kontak lengkap tanpa opsi portal. Pastikan pelat, pondasi, tangga, kanopi dan elemen lain di luar portal tetap memiliki entri sendiri.
