# Kubikasi beton dan harga beton bertulang terpasang

Gunakan tab `Kubikasi Beton` jika struktur didukung model atau data volume proyek yang dapat ditelusuri. Untuk struktur yang masih skematik, catat basis ukur dan asumsi pembesian/bekisting di Audit. Ukuran konstruksi dan perubahan kapasitas mengikuti detail struktur yang disetujui.

## Volume dan pengelompokan

- Urutkan RAB per elevasi fisik: pondasi atau underground, level masing-masing, antara lantai untuk tangga bila ada, lalu dak/atap. Di dalam setiap elevasi, kelompokkan jenis elemen sesuai urutan RAB. Buat satu baris per dimensi atau paket spesifikasi. Bored pile memakai diameter dan jumlah titik, pile cap memakai panjang × lebar × tebal, kolom dan balok memakai penampang, dan pelat memakai tebal.
- Gunakan kolom **Elevasi**, **Jenis elemen**, **Dimensi**, **Jumlah**, **Bruto model (m³)**, **Koreksi irisan**, **Neto RAB (m³)**, dan **Dasar pengukuran**. Bruto berasal dari solid yang diperiksa lewat SerasaRAB atau rumus dimensi yang ditelusuri ke sumber. Hitung satu kali setiap elemen fisik, termasuk saat model koordinasi menampilkan instans struktur yang sama lebih dari sekali.
- Di setiap baris detail struktur yang berasal dari 3D, isi kolom **Ruang (C)** dengan `N elemen model` untuk kelompok jenis, dimensi dan elevasi pada baris itu, seperti `4 elemen model` untuk kolom pedestal 15 × 30 cm. Untuk borepile tulis `N titik`, lalu datum, kedalaman atau keterangan cor kepala bila relevan. Gunakan jumlah dari model terverifikasi yang sama dengan kolom Jumlah di Kubikasi Beton. Jika satu baris menggabungkan beberapa kelompok sumber, jumlahkan elemen fisik yang unik dan tautkan rincian sumbernya. Untuk baris berbasis DED atau volume pending, sebutkan sumber atau status yang sebenarnya.
- Beri satu pemilik volume per sambungan seperti pile cap–pedestal, sloof–kolom, balok–kolom atau balok–pelat. Kurangi irisan dengan ukuran yang dapat dipertanggungjawabkan. Bila model sudah dipisah di muka sambungan, hitung kembali bruto aktif dan rekonsiliasikan allowance lama. Hitung hanya sisa koreksi yang belum tercakup dalam geometri baru. Pisahkan volume bruto, koreksi, dan neto agar efek revisi terlihat.
- Bored pile normal = Σ `PI() × (diameter/2)² × panjang bersih shaft`. Ambil titik, datum dan panjang dari sumber yang sama dengan Neraca Tanah. Jika tambahan cor kepala untuk bobokan termasuk biaya beton, tautkan kuantitas tambahan itu ke baris bobokan dalam Neraca Tanah. Pisahkan panjang jasa bor dari m³ beton. Kuantitas pekerjaan tanah memakai bagian struktur yang benar-benar mengisi galian.
- Tautkan H di setiap baris beton ke neto Kubikasi Beton dan I ke harga paket di Audit. Untuk lantai kerja, pilih satuan dan harga sendiri bila lingkupnya terpisah. Setelah dimensi, elevasi, atau jumlah berubah, baca model dan Sheet live lalu telusuri perubahan ke kebutuhan tanah, analisa biaya, rekap dan semua versi RAB yang memakai data bersama.

## Analisa harga satuan per m³

Paket standar di RAB berisi beton dan pengecoran, tulangan, bekisting, dan curing dalam satu harga per m³. Tampilkan mutu beton dan kelas tulangan di Spec. Gunakan mutu yang ditetapkan proyek, misalnya TS420 dan TP280 bila itu spesifikasi yang disetujui. Rincian semua komponen tetap terlihat di Audit. Pisahkan pekerjaan yang tidak termasuk paket bila lingkupnya nyata, misalnya pembobokan kepala, dan tandai jasa bor yang sudah termasuk dalam harga terpasang.

| Komponen | Dasar harga dan koefisien |
|---|---|
| Beton dan pengecoran | Harga AHS atau penawaran dengan mutu, metode, alat, cakupan suplai dan satuan yang sesuai. Bandingkan harga material ready-mix setelah menambah biaya pelaksanaan yang belum termasuk. |
| Tulangan | Utamakan daftar pembesian atau detail diameter, jumlah, spasi dan panjang, termasuk kait, sambungan dan susut yang berlaku. Jika detail belum ada, catat koefisien kg/m³ sebagai estimasi per jenis elemen. Konversi harga pembelian per batang ke Rp/kg dari panjang batang dan berat nominal per meter. Hitung kawat bendrat serta upah potong, rakit dan pasang bila di luar tarif komponen. |
| Bekisting | Luas bidang kontak yang membutuhkan cetakan ÷ neto volume paket. Sesuaikan bidang menurut jenis elemen, muka bebas, sambungan, dan metode pengecoran. Rinci panel, rangka, penyangga, paku, minyak, upah pasang-bongkar, dan pemakaian ulang. Catat target siklus dan produktivitas sebagai asumsi tender sampai didukung metode atau penawaran setara. |
| Perawatan beton | Alokasikan tenaga kerja, bahan dan alat curing sesuai metode dan periode perawatan yang dianggarkan. Periksa apakah komponen anggaran lain sudah menanggung alat bantu, perlindungan atau air kerja. |
| Bored pile | Tautkan tarif jasa per meter lari × panjang jasa bersih. Jika paket dijual per m³, bagi biaya jasa total dengan m³ beton yang dibayar paket untuk memperoleh komponen jasa per m³. Hitung mutu beton, besi utama, sengkang, dewatering, pengecoran dan curing menurut spesifikasi dan lingkup tarif. |

Gunakan `Σ(koefisien × harga komponen)` sebagai harga satuan di Audit dan `volume neto × harga satuan` untuk biaya RAB. Jika satu kelompok tarif dipakai beberapa dimensi, gunakan volume, luas kontak, dan berat gabungan yang konsisten. Pisahkan analisa untuk dimensi atau metode yang punya perbedaan biaya material. Pengurangan volume duplikat pada sambungan tidak mengubah kebutuhan tulangan yang belum direvisi detail strukturnya. Jika anggaran berat tetap, hitung ulang kg/m³ dari berat total semula dan volume neto baru.

## Pemeriksaan

- Cocokkan angka jumlah pada C, bruto, koreksi dan neto antar model, Kubikasi Beton, serta baris RAB. Periksa pondasi, sambungan, jenis elevasi dan dimensi yang sama untuk potensi hitung ganda. Cocokkan jumlah titik borepile dengan daftar titik yang sama di Bab II dan Neraca Tanah.
- Periksa total paket beton dan urutan item dari RAB ke Audit. Besi, bekisting, dan curing dalam paket hanya dibayar sekali.
- Pisahkan penghematan kuantitas dari perubahan tarif pemasok, metode kerja, atau spek. Bila pengguna meminta efisiensi, periksa biaya dominan dan komponen harga yang bisa dinormalisasi sebelum mengusulkan perubahan dimensi struktur. Tandai analisa penampang atau kapasitas sebagai pekerjaan desain terpisah bila data belum cukup.
