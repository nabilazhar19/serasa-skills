# Pemeriksaan FRS 2.6.1

Jalankan pada pekerjaan yang masuk lingkup. Untuk revisi, mulai dari data live dan keputusan terakhir. Lakukan pengecekan pada zona terdampak dan turunannya.

## Sumur air bersih

Petakan tepi tangki septik, resapan limbah, jamban, sumber pencemar lain termasuk di lahan sebelah bila diketahui. Saring kandidat menurut batas lahan, akses alat dan perawatan, pondasi, utilitas, potensi genangan dan kondisi hidrogeologi. Ukur jarak horizontal bersih ke tepi terdekat setiap sumber dengan dasar ukur yang konsisten. Jangan memakai panjang pipa.

Untuk tiap kandidat gunakan jarak terkecil ke semua sumber. Pilih nilai terbesar di antara kandidat yang layak. Usahakan minimal **10 m** terhadap setiap sumber. Cek sudut, tepi, dan lokasi di antara beberapa sumber agar alternatif terjauh tidak terlewat. Bila tidak tercapai setelah mengecek seluruh area layak, pilih titik terjauh untuk anggaran skematik. Tulis jarak aktual, kekurangan terhadap target, alasan, alternatif dan kebutuhan verifikasi sanitasi. Jangan menyatakan titik itu aman untuk dibor. Cek opsi memindahkan sistem limbah atau sumber air lain sebelum pelaksanaan. Tanpa skala atau lokasi septik, mintakan datanya dan jangan klaim jarak aman. Hitung ulang trase pipa, kabel, pompa dan galian dari titik terpilih.

Rujukan untuk sumur gali ada di [pedoman PUPR, bagian Pekerjaan Sumur](https://jdih.pu.go.id/internal/assets/assets/produk/PermenPUPR/2026/09/2026pmpu20.pdf#page=174). Periksa persyaratan setempat dan jenis sumur. Angka 10 m adalah target koordinasi FRS untuk sumur air bersih secara umum.

## Material sampai pengguna menentukan pilihan

- Periksa arahan pengguna terbaru per ruang, jadwal bahan, gambar AutoCAD, PDF, catatan dan model. Bila sumber bertentangan dan belum ada keputusan, catat alternatif atau minta penyelesaian. Tekstur render saja belum menentukan jenis bahan.
- Bila spesifikasi belum tersedia, usulkan kelas menengah sesuai fungsi, paparan dan desain. Sebutkan jenis, mutu, ukuran atau ketebalan, tampilan, sistem pemasangan, lapisan, aksesori dan batas paket yang relevan. Cari AHS setara atau susun analisa terperinci. Tampilkan di Spec dan/atau uraian serta Audit E. Jangan menulis merek sebagai keputusan pemilik tanpa arahan.
- Isi [field usulan](input-format.md#material-frs) pada baris sumber. Ungu muda muncul di RAB dan viewport. Volume yang tetap terukur tidak menjadi estimasi. Bila volume belum diketahui, beri rincian material di Audit dan pertahankan pending. Bila hanya harga belum ada, pertahankan kuantitas dan penanda harga di I.
- Saat ada prompt seperti “pakai granit matte 60×60 untuk teras”, ubah hanya teras, termasuk bila pengguna menyetujui usulan yang sama. Jika sebelumnya satu baris mencakup beberapa ruang, pisahkan dulu dan rekonsiliasi jumlah volume. Hapus `material_proposal` untuk bahan tersebut, simpan keputusan dan cakupannya di register, perbarui AHS/analisa, turunan dan rekap. Usulan lain tetap ungu. Jangan anggap jawaban tentang ukuran atau harga sebagai keputusan bahan.
- Lakukan Push patch meskipun F sama, karena status bisa berubah tanpa perubahan angka. Aturan bersyarat FRS hanya melapisi warna dasar. Cek Audit E, format bersyarat, status H/I, validasi dan warna bab sesudahnya. Pertahankan koreksi manual melalui [alur revisi](incremental-edit.md). Jika masih ada catatan manual yang belum direkonsiliasi, jangan menimpa Audit.

## Akses dan perlengkapan fungsional

Telusuri inventaris dan gambar, termasuk grup bertingkat tanpa nama. Masukkan tangga monyet, tangga putar, tangga servis, akses toren, bordes, catwalk, penutup akses, dudukan peralatan dan objek fungsional lain. Ukur panjang aktual mengikuti lintasan, jumlah anak tangga, kolom pusat, rangka, pijakan, pengaman, pegangan, sambungan, angkur, finishing dan pemasangan sesuai tipenya. Buat rincian bahan, satuan dan lokasi. Jika sudah termasuk paket, rujuk baris pemilik. Jika ukuran masih kurang, buat baris pending yang tetap terlihat. Periksa pengecualian terhadap lingkup pengguna. Hindari menghitung bagian tangga beton dua kali di Bab III dan arsitektur.

## Daya listrik tiap rumah

Buat tabel beban di Audit atau tab pendamping. Satu baris per kelompok perangkat fisik sejenis per rumah dan ruang, berisi fungsi, sumber, jumlah, VA per unit atau W listrik masukan dan faktor daya, subtotal VA, status perkiraan serta lingkup pengadaan. Cocokkan MEP, RAB, denah dan penggunaan ruang. Pertimbangkan lampu, AC, exhaust, pompa, pemanas air, kompor listrik, oven, kulkas, mesin cuci, elektronik, jaringan, CCTV, motor gerbang dan kebutuhan khusus bila relevan. Perangkat yang dibeli penghuni tetap menyumbang beban meski pengadaannya di luar RAB.

Gunakan satu ID fisik untuk perangkat yang muncul di beberapa sumber. Titik suplai, kabel, panel, stopkontak dan perangkat di ujungnya jangan dihitung sebagai beban ganda. Pisahkan alokasi stopkontak umum di luar alat yang sudah dicatat. Untuk PoE, hitung input sumber pusat atau total perangkat dengan rugi yang didukung data. Gunakan VA pelat nama atau W masukan dibagi faktor daya yang bersumber. Untuk kebutuhan tersirat dari fungsi ruang, catat spesifikasi pembanding, kuantitas dan sumber sebagai estimasi. Jika belum ada dasar yang layak, tampilkan subtotal diketahui dan data kurang.

Subtotal VA = jumlah × VA/unit. Jumlahkan sekali per rumah, lalu gunakan `=SUM(rentang_subtotal_VA)*65%` dengan penjaga data kosong. Contoh 1.800 VA menghasilkan 1.170 VA. Jangan mengalikan faktor keragaman dua kali. Pisahkan fasilitas bersama dan alokasi yang didukung data. Tampilkan daya eksisting, hasil 65%, cadangan tambahan bila diminta, lalu kelas layanan tersedia yang mencukupi saat dicek. Jangan menurunkan daya eksisting otomatis. Faktor 65% merupakan acuan estimasi anggaran pengguna. Periksa beban yang wajib menyala bersamaan, arus awal motor, fase, panel, penghantar dan proteksi sebelum menetapkan instalasi.

## Register dan uji offline

Salin hanya bagian relevan dari [contoh data uji](../examples/frs.json) ke `_serasa_tools/work/frs.json`. Masukan berupa rekap hasil ukur dan dokumen. Ekstraksi SKP tetap lewat SerasaRAB. Gunakan Python 3.8+ tanpa dependensi tambahan.

```sh
python3 scripts/frs.py /path/_serasa_tools/work/frs.json
python3 scripts/frs.py /path/_serasa_tools/work/frs.json --strfast /path/_serasa_tools/work/portal-check.json
```

- `earth` memuat referensi `topography` atau jawaban `datum`. Bila keduanya belum ada, **tanyakan** acuan yang keluar di `ask`, lalu ikuti [Neraca Tanah](neraca-tanah.md). Pertanyaan ini berlaku saat mengerjakan proyek.
- `wells` membandingkan kandidat yang diberi `feasible: true` dan jarak terukur ke sumber yang sama. Periksa kelengkapan kandidat dan sumber secara terpisah.
- Gabungkan sumber untuk ID yang sama sebelum memasukkan `loads`. Tinjau `missing` dan beban perkiraan. `functional` memerlukan `rab_row`, `included_in` atau `excluded_by_user` yang jelas. Selesaikan semua entri `uncovered`.
- [Struktur](kubikasi-beton.md) menerima register berbasis DED atau StrFast. Hasil berisi empat kuantitas per ID. Rekonsiliasi, pindahkan ke Kubikasi Beton, buat baris builder dan tautkan formula Sheet sesudah posisi final. Skrip hanya menghasilkan JSON, tidak mengirim data.
