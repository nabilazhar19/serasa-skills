# Neraca Tanah untuk Bab II

Gunakan satu tab `Neraca Tanah` per lingkup pengadaan dan timbunan yang berbagi persediaan tanah. Pisahkan ukuran sumber, asumsi, dan hasil rumus. Tautkan volume pekerjaan pada RAB ke neraca. Tulis sumber per kelompok atau segmen, misalnya model struktur, kubikasi beton, trase DED, survei elevasi, atau arahan pengguna.

## Susunan Bab II

Tampilkan tiga baris judul subbab berikut di kolom B dengan urutan JRM. Pertahankan ketiganya sebagai bagian dari format Bab II, termasuk jika suatu kelompok tidak menimbulkan biaya pada proyek tersebut.

| Judul subbab | Urutan baris pekerjaan |
|---|---|
| Galian | Galian bored pile (pengeboran), galian pile cap, galian sloof, galian parit pipa atau galian lain sesuai proyek, lalu pembobokan kepala bored pile setiap ada borepile. |
| Urugan, pemadatan, dan pembuangan tanah | Urugan kembali dari tanah eksisting, urugan peninggian dari tanah eksisting, lalu urugan peninggian dari hasil bobokan bila dapat dipakai. |
| Datangkan tanah baru | Datangkan tanah baru untuk urugan kembali, lalu untuk peninggian lantai. Setelah kedua baris ini, tampilkan Pemadatan urugan dan Buang tanah galian sebagai dua baris penutup Bab II, tanpa menambah judul subbab. |

Di kolom Ruang (C) baris galian borepile, cantumkan `N titik` untuk kelompok diameter, kedalaman atau zona yang dihitung, diikuti datum atau dasar panjang bila relevan. Baris pembobokan menyebut `N kepala bored pile` di C. Ambil jumlah titik dari sumber yang sama dengan baris borepile Bab III. Jika jumlah kepala yang dibobok berbeda, jelaskan bagian yang dibobok di Audit.

## Pilih AHS pekerjaan tanah dari dropdown

Cari setiap baris Bab II di [AHS Serasa sumber dropdown](analisa.md#cari-padanan-ahs-serasa) sebelum membuat analisa. Istilah RAB seperti “Galian pile cap” tetap tampil di B, sementara F berisi uraian AHS persis. Pilih tarif sesuai dasar ukur dan lingkup kerja berikut.

| Pekerjaan RAB | Cari di AHS dan cocokkan |
|---|---|
| Galian pile cap, sloof, parit pipa | `penggalian`, `galian tanah biasa`, atau jenis tanah yang relevan. Cocokkan rentang kedalaman dan volume serta metode manual, semi mekanis, atau mekanis. |
| Pengeboran dan pembobokan kepala borepile | `pengeboran`, `bored pile`, `pembobokan`, dan `pembongkaran beton`. Cocokkan diameter, tanah, metode, dan satuan. Cari tarif bobok per titik terlebih dahulu, lalu per m³ bila cakupannya sesuai. |
| Urugan dari tanah eksisting dan peninggian | `urugan kembali`, `urugan dari hasil galian`, `pengurugan` atau `penghamparan`. Cocokkan asal material, alat dan cakupan pemadatan. |
| Datangkan tanah baru | `urugan tanah biasa`, `timbunan`, `pengadaan` dan `penghamparan`. Periksa apakah tarif mencakup suplai, angkut, hampar, atau pemadatan. |
| Pemadatan dan buang tanah | `pemadatan tanah`, `stamper`, `timbris`, `angkut tanah`, dan `pembuangan`. Cocokkan alat, tebal lapis, satuan, basis volume dan jarak angkut yang dicakup. |

Gunakan satuan tagih yang diambil dari AHS di G. Tautkan H ke kuantitas Neraca Tanah yang sepadan, dengan konversi terdokumentasi jika diperlukan. Volume galian fondasi yang berbeda dapat memakai uraian AHS sama jika metode, satuan dan cakupannya sama. Saat verifikasi, cocokkan dropdown F, rumus E/G/I, serta volume dan biaya di Audit C.

## Galian dan rongga urugan kembali

Bila survei topografi tidak tersedia, cek dahulu keputusan datum dalam prompt atau catatan proyek. Jika belum dijawab, tanyakan “Patokan ±0,00 tanah eksisting di titik mana, dan berapa selisihnya terhadap ±0,00 lantai rencana?” Catat lokasi fisik, elevasi relatif, satuan, arah positif, sumber dan zona. Jangan otomatis menyamakan tanah dengan as jalan, origin model atau lantai jadi. Satu patokan belum membuktikan semua zona datar. Sebelum jelas, kosongkan hanya galian, timbunan, angkutan dan koreksi tertanam yang bergantung padanya. Lanjutkan hitungan independen. Saat dijawab, perbarui seluruh turunan dan saldo.

Tentukan muka tanah eksisting per zona dan elevasi dasar galian. Ukur dimensi galian dari geometri elemen dan kelonggaran aktual. Pisahkan kelompok berikut.

| Galian | Dasar hitung |
|---|---|
| Bored pile | Catat datum, elevasi ujung tiang, dasar lubang pile cap, diameter, dan jumlah titik. Bila pengeboran mengikuti galian terbuka, panjang bor bersih tiap titik = jarak vertikal dari dasar lubang pile cap ke ujung tiang. Jika datum proyek berupa level awal jalan, hitung masing-masing elevasi dari datum yang sama. Tanah hasil bor dalam **m³ di tempat** = Σ `PI() × (diameter/2)² × panjang bor bersih`. Simpan panjang jasa dalam **m lari**. Keluarkan volume terbuka yang sudah masuk galian pile cap. Bila jasa bor sudah masuk paket bored pile, catat volumenya di neraca dan tagihkan dalam paket itu. |
| Pile cap | Jumlahkan `(panjang + kelonggaran kedua sisi) × (lebar + kelonggaran kedua sisi) × kedalaman` tiap lubang. Kedalaman berasal dari tanah eksisting ke dasar galian. Pakai profil galian aktual bila sisi lubang miring atau bertangga. |
| Sloof | Jumlahkan panjang × lebar galian × kedalaman per segmen. Kurangi bagian yang sudah masuk lubang pile cap dan irisan pada pertemuan jalur. |
| Parit pipa dan utilitas | Ukur panjang trase horizontal pada DED per ukuran pipa dan segmen. Lebar dan elevasi mengikuti arahan atau metode. Contoh JRM memakai lebar sesuai diameter luar pipa dan dasar parit 0,40 m di bawah muka bawah sloof. Kurangi irisan dengan galian yang telah dihitung. |
| Sumur resapan dan lubang utilitas lain | Gunakan diameter galian dan kedalaman yang disetujui. Catat semua hasil galian di neraca, termasuk galian yang ongkosnya sudah tercakup paket pekerjaan lain. |

Untuk tiap rongga, **urugan kembali = MAX(0; galian bersih − volume yang benar-benar mengisi rongga)**. Isi permanen dapat berupa pile cap, bagian pedestal dan sloof yang tertanam, lantai kerja, pipa berdasarkan diameter luar, bedding non-tanah, buis dan media sumur. Ambil kubikasi struktur bersih setelah koreksi irisan dan hitung bagian beton yang berada di dalam galian saja. Lubang bor yang penuh beton tidak menambah kebutuhan urugan kembali. Pisahkan rongga per jenis atau zona agar komponen di satu tempat tidak mengurangi kebutuhan zona lain.

Jika metode galian masih ditautkan ke penampang bruto struktur sebelum rekonsiliasi sambungan, simpan bruto awal atau pakai langsung kubikasi neto bagian tertanam yang sepadan. Pengurangan irisan pada solid model mengubah pembagi bila memakai rasio neto/bruto lama. Jaga datum, zona, satuan, dan cakupan galian konsisten sebelum menghitung kembali urugan.

## Peninggian lantai dan hasil bobokan

Hitung per zona dari luas bersih yang ditinggikan dan selisih elevasi muka tanah eksisting ke lantai jadi. Kurangi tebal lapisan non-uruk, seperti pelat dan susunan finishing. Kurangi isi permanen yang mengambil volume pada zona peninggian jika belum tercakup oleh koreksi area atau tebal. Peninggian = Σ `luas zona × tebal uruk bersih` setelah koreksi. Gunakan elevasi proyek untuk ruang dalam, foyer, atau zona lain. Kenaikan bruto 850 mm di JRM merupakan contoh input proyek yang hanya berlaku pada lingkup tersebut.

Pisahkan pembobokan kepala bored pile. Volume beton bobok = Σ `PI() × (diameter/2)² × tinggi aktual kepala yang dibobok`. Pakai harga per titik bila tersedia AHS yang tepat, atau gunakan kubik beton dengan AHS pembongkaran yang sesuai. Catat material bobok terpisah dari tanah. Kreditkan ke peninggian lantai hanya sebesar volume yang cocok dipakai setelah pemilahan dan konversi ke volume terpasang, maksimal kebutuhan peninggian. Tampilkan sisa puing pada kelompok penanganan yang sesuai.

## Alokasi tanah eksisting, tanah baru dan pembuangan

1. Rekap **galian di tempat** per sumber. Masukkan fraksi tanah layak pakai secara terpisah untuk galian biasa, hasil bor dan material lain. Gunakan kondisi lapangan atau asumsi yang ditandai. Tanah eksisting yang layak dipakai kembali diprioritaskan sebelum tanah baru.
2. Samakan basis volume untuk alokasi. Konversi tanah layak di tempat ke volume setara padat sesuai sumber dan pemadatan. Kebutuhan rongga serta peninggian dinyatakan pada kondisi terpasang. Catat faktor bila dipakai. Faktor 1,00 hanya digunakan sebagai asumsi yang terlihat jika data konversi belum tersedia. Konversi ke volume lepas baru dilakukan pada perhitungan angkut.
3. Alokasikan tanah layak ke urugan kembali sesuai kebutuhan aktual, termasuk rongga dari pekerjaan paket yang memakai stok bersama. Gunakan sisanya untuk peninggian setelah mengurangi kredit hasil bobokan. Dalam basis volume yang sama, urugan dari tanah eksisting = `MIN(stok layak tersedia; kebutuhan tahap)`. Kurangi stok sebelum mengalokasikan tahap berikutnya.
4. Pada akhir alokasi, untuk kebutuhan yang dapat dipenuhi dari stok bersama, tetapkan saldo = `stok layak − kebutuhan tanah setelah kredit bobokan`. **Datangkan tanah baru = `MAX(0; −saldo)`** dan **tanah layak berlebih = `MAX(0; saldo)`**. Rinci asal kebutuhan tanah baru per tahap. Kedua angka saling eksklusif untuk stok tanah layak yang sama. Jika tanah baru diperlukan bersamaan dengan pembuangan tanah tidak layak, buktikan klasifikasi dan pisahkan volume serta alasannya. Jangan membuang tanah layak yang masih dapat memenuhi kebutuhan urugan.
5. **Buang tanah** = tanah layak berlebih yang benar-benar dikirim keluar + tanah tidak layak yang perlu dibuang. Simpan alokasi per sumber dalam m³ di tempat. Kalikan volume yang dikirim dengan faktor lepas per jenis tanah untuk mendapatkan m³ angkut. Catat penggunaan lain atau stok yang disimpan jika lingkup menetapkannya. Pakai jarak dan satuan angkut yang cocok dengan AHS atau penawaran.

Ikuti [susunan Bab II](#susunan-bab-ii). Judul pekerjaan harus menyebut sumber atau tujuan pekerjaannya. Gunakan pemadatan terpisah bila tarif urugan belum mencakupnya. Galian, urugan atau pemadatan yang sudah tercakup paket tetap masuk neraca volume dan dibayar sekali.

## Pemadatan

- Pakai volume **urugan terpasang** pada bagian yang wajib dipadatkan, yaitu urugan kembali lubang fondasi/parit dan peninggian lantai setelah dikurangi lapisan yang bukan tanah. Jumlahkan material eksisting, material baru, serta hasil bobok yang layak dan memang dipadatkan dengan metode tersebut. Untuk material bobok dengan metode lain, hitung sendiri sesuai lingkup yang disetujui.
- Pisahkan cakupan pemadatan yang sudah menjadi bagian paket, misalnya urugan celah sumur resapan. Untuk AHS per m³, gunakan volume terpasang yang menjadi cakupan. Jika AHS memakai m² per lapis, konversi memakai tebal tiap lapis dan luas zona pada tiap lintasan yang dibayar. Gunakan tebal lapis, alat, dan target kepadatan dari metode kerja proyek. Faktor tanah lepas untuk angkut hanya dipakai pada jumlah yang diangkut.
- Tautkan H baris pemadatan ke total cakupannya di Neraca Tanah. Jika tarif pengadaan tanah baru mencakup penghamparan, catat komponennya di Audit. Neraca tetap memakai satu basis volume yang sama, termasuk bila harga material terkirim perlu dikonversi dari m³ lepas ke m³ terpasang.

## Cek sebelum menyelesaikan RAB

- **Cek galian di tempat:** galian total = tanah digunakan kembali + tanah disimpan/dialokasikan untuk penggunaan lain + tanah layak yang dibuang + tanah tidak layak yang dibuang atau ditangani sesuai lingkup. Konversikan pemakaian kembali ke basis di tempat sebelum penjumlahan ini.
- **Cek kebutuhan urugan terpasang:** kebutuhan kembali + kebutuhan peninggian = tanah eksisting yang terpasang + tanah baru yang terpasang + hasil bobokan terpasang. Sertakan urugan yang tercakup paket dalam kedua sisi persamaan.
- Selisih kedua cek harus nol dalam toleransi pembulatan. Tahan presisi angka sampai hasil akhir dan uji kondisi stok kurang serta stok berlebih. Laporkan volume terpasang dan volume angkut dengan satuannya masing-masing.
- Contoh uji satu stok bersama pada basis terpasang. Untuk kebutuhan 10 m³, stok layak 7 m³ menghasilkan pengadaan 3 m³ dan tanpa kelebihan. Stok layak 12 m³ menghasilkan sisa 2 m³ dan tanpa pengadaan. Jika stok 7 m³ disertai 1 m³ tanah tidak layak, pengadaan 3 m³ dan pembuangan tanah tidak layak 1 m³ dapat muncul bersama. Hitung faktor angkut setelah saldo di tempat cocok.
