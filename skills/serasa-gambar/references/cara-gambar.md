# Cara gambar kerja Serasa

Wajib dibaca sebelum menggambar satu lembar pun, di proyek mana pun. Asalnya review Nabil 29 Des 2026: set gambar yang dibuat dari irisan model dapat **4 dari 10**, dan gayanya diluruskan Nabil lewat delapan lembar contoh sehari sesudahnya. Lembar di [`contoh/`](../contoh) itu patokannya. Lembar baru dijejerkan ke situ, dan harus kelihatan digambar tangan yang sama.

Pembagiannya: **kenapa dan caranya** di sini, **isi wajib tiap lembar** di [`sgk/checklist.json`](../sgk/checklist.json), **angka** (tebal garis, huruf, warna) di [`sgk/standar.json`](../sgk/standar.json), **bentuk tiap benda** di [`scripts/simbol.py`](../scripts/simbol.py). Tidak ada yang ditulis dua kali.

## Gambar itu perintah kerja

Yang baca tukang di lapangan, sambil berdiri, dari kertas A3 yang sudah kelipat. Tiap lembar menjawab lima hal: ini apa, bahannya apa, ukurannya berapa, nempelnya ke mana, dan dikerjakan sesudah apa. Yang tidak digambar artinya keputusannya dilempar ke tukang.

1. **Model cuma sumber ukuran.** Irisan model tidak pernah langsung jadi gambar. Irisan bilang di mana bendanya, gambar menjelaskan itu benda apa. Kolom, jendela boven di atas garis potong, plester, dan arah buka pintu tidak kelihatan di irisan, tapi wajib ada di gambar.
2. **Yang digambar ada namanya, yang ada namanya digambar.** Garis yang tidak bisa dijawab "ini apa?" dihapus atau dijelaskan.
3. **Dari umum ke detail.** Denah menunjuk potongan, potongan menunjuk detail, dan nomor yang ditunjuk benar-benar ada.
4. **Sambungan lebih penting dari benda.** Bocor, retak, dan salah pasang selalu kejadian di pertemuan dua bahan. Tiap pertemuan yang beda dari biasanya punya detail.
5. **Tidak bisa dibangun berarti tidak lolos,** serapi apa pun gambarnya.
6. **Satu catatan berlaku ke semua.** Kalau satu pintu salah, semua pintu di semua lembar dan di model dicek. Yang diperbaiki polanya di `simbol.py`, bukan satu titik yang dilingkari.

## Urutan kerja

1. Kumpulkan angka dari sumbernya: model (`elemen.json`), hitungan struktur, RAB, dan gambar pabrik untuk produk. Ukuran dan keputusan desain yang tidak ada ditanyakan atau ditulis MENUNGGU PUTUSAN, jangan dikarang. Produk yang belum dipilih diisi yang setara dulu (bagian [Produk](#produk)).
2. Buat satu skrip per proyek, bentuknya sama persis dengan [`contoh/rumah_contoh.py`](../contoh/rumah_contoh.py): data di atas (as, dinding, kolom, bukaan, garis atap, tangga), fungsi per lembar di bawah. Satu ukuran cuma ditulis sekali dan dipakai semua lembar.
3. Gambar lembarnya pakai fungsi di `simbol.py`. Benda yang belum ada di situ **ditambah ke `simbol.py` dulu**, bukan digambar di lembar proyek. Lembar yang isinya sama di semua proyek dipanggil dari `umum.py`.
4. Buka PNG-nya. Lihat utuh dulu dari kecil, baru dibesarkan per bagian. Perbaiki sampai tidak ada yang mengganjal.
5. Jalankan pemeriksa. Beres semua, baru minta dinilai (bagian [Dua nilai](#dua-nilai)).
6. `kirim(..., lengkap=True, proyek="<_serasa>")` ke LayOut, buka PDF-nya, lihat sekali lagi. Yang dicetak PDF itu, bukan PNG. `proyek` mencatat hasil gerbangnya ke `periksa_gambar.json`, yang dibaca checklist 7 tahap di butir 5.5.

### Dikerjakan bareng

Set rumah dua lantai lebih dari seratus lembar, jadi yang bisa paralel diparalelkan (permintaan Nabil, 30 Des 2026).

- **Data bangunan dikunci dulu**, baru dibagi: as, level, dinding, kolom, bukaan, tangga, dan garis atap ada di satu berkas. Semua jalur membaca berkas itu. Kalau ada yang harus berubah, diubah sekali di situ lalu semua lembar yang memakainya digambar ulang.
- Satu jalur per disiplin: arsitektur, struktur, MEP. Dua jalur tidak pernah menulis berkas yang sama. Simbol baru ditambah ke `simbol.py` oleh satu jalur dalam satu waktu.
- Yang menilai selalu sesi lain, bukan salah satu penggambarnya.
- Nabil melihat hasilnya di **satu halaman progres**: tiap lembar ada nomor, judul, status, dan gambarnya, diperbarui tiap ada lembar yang keluar. Statusnya ditulis apa adanya: belum digambar, digambar, dinilai, atau lulus. Komentarnya di satu lembar berlaku ke semua lembar.

## Skala menentukan isi

Detail yang muncul terlalu cepat bikin gambar gelap, yang telat bikin tukang bertanya.

| Skala | Dipakai buat | Mulai kelihatan di sini | Belum digambar |
|---|---|---|---|
| 1:100 | situasi, tampak samping | bentuk, bukaan, kode bahan | lapisan |
| 1:50 | denah, atap, tampak, potongan, MEP | hebel diarsir dan garis plester, kusen, perabot, rangka atap putus-putus | rangka plafon (isinya abu-abu tipis tanpa garis), besi |
| 1:25 | toilet, tangga, dapur | besi di dalam beton, nat ubin, titik pipa | sekrup |
| 1:20 | potongan prinsip | rangka plafon, penggantung, isi panggung, tiap lapisan | karet dan sealant |
| 1:10 | talang, sambungan, janggutan | perekat, kedap air, kait dan panjang besi, sealant | alur kecil |
| 1:5 | injakan, kusen, dudukan | hidung, karet, sekrup, celah | - |

Satu lantai satu lembar A3. Kalau 1:50 tidak muat, denahnya diputar mendatar, bukan dikecilkan.

## Aturan di semua lembar

### Garis punya peringkat

Mata membaca yang tebal duluan, jadi tebal garis itu urutan pentingnya. Tebalnya cuma boleh dari `standar.json`, dan dipilih dari **apa yang terjadi pada bendanya**, bukan dari selera.

| Yang terjadi | Kunci | mm |
|---|---|---|
| muka tanah, garis luar tampak | `tanah` | 0,70 |
| beton dan dinding kepotong | `potong` | 0,50 |
| benda kecil kepotong, kusen, besi | `potong_kecil` `kusen` `besi` | 0,35 |
| kelihatan, tidak kepotong | `lihat` | 0,25 |
| lebih jauh, tanda, bingkai detail | `sedang` | 0,18 |
| ukuran, as, garis tunjuk, perabot, plester | `bantu` | 0,13 |
| arsir, nat, daun | `arsir` | 0,09 abu-abu |

- Garis nyambung dari ujung ke ujung. Yang patah-patah karena irisan model digambar ulang utuh.
- Yang jauh lebih tipis dan lebih pucat. Lantai bawah di denah atap paling tipis, tapi tetap utuh.
- Putus-putus artinya **ada di atas atau di balik**, tidak pernah dipakai buat hiasan.

### Latar kalah dari yang dijelaskan

Tiap lembar punya satu pokok. Sisanya konteks: perabot, taman, mobil, panggung, dan ruang di belakang digambar lengkap tapi pucat. Dihilangkan bukan pilihan, karena perabot dipakai mengecek jalan orang, bukaan pintu, lampu, dan stop kontak. Panggung kayu termasuk interior, jadi ikut yang paling tipis.

### Lubang, bidang, dan kaca

- Void disilang putus-putus dari sudut ke sudut lubang yang benar-benar bolong, tulisannya pas di titik silang: `void`. Shaft disilang penuh dan pipanya kelihatan: `shaft`.
- Tiap bidang punya arsir bahannya: `lantai_denah`, `taman`, `koral`, `bidang_atap`. Bidang kosong tanpa nama selalu bikin orang bertanya.
- Kaca biru pucat dengan arsir miring tipis, di denah atap, tampak, dan potongan: `skylight`, `kaca_depan`, `sekat_kaca`.

### Beton satu bentuk

Plat, balok, tangga, bordes, sloof, dan talang yang dicor bareng masuk **satu** panggilan `beton(v, [...])`, keluarnya satu bidang abu-abu tanpa garis di tengah. Garis di tengah beton cuma boleh kalau memang ada sambungan cor, digambar `sambungan_cor` dan ditulis. Mulai 1:25 besinya ikut digambar: `besi`, `besi_titik`, `sengkang`, `kode_besi`, `tabel_besi`. Besi selalu di dalam beton dengan selimutnya, dan ujungnya masuk ke beton di sebelahnya.

### Beda level

Tiap pertemuan dua lantai yang tingginya beda dapat `undakan` dengan angkanya, dan arah turunnya benar. Toilet dan ruang luar turun 50 mm, shower turun 30 mm lagi. Tiap ruang ditulis dua level lewat `ruang`: lantai jadi (FFL) dan beton (SFL), karena tukang cor dan tukang keramik butuh angka yang beda.

### Air

Air selalu punya jalan keluar yang kebaca di gambar, dari titik jatuhnya sampai keluar rumah.
- Panah `arah_air` di tiap bidang atap, talang, dak, **dan skylight**. Lantai basah pakai `miring`.
- Floor drain di **sudut** ruang dan dekat sanitairnya, tidak pernah di tengah: `fd(v, x, y, sudut)`. Shower dan kloset masing-masing punya yang dekat.
- Roof drain `rd` di titik terendah, dengan peluap. Bibir luar talang lebih rendah dari sisi dalamnya, jadi kalau mampet airnya jatuh ke luar, bukan ke rumah.
- Kedap air biru (`kedap_air`) digambar menerus, dilipat naik ke dinding dan masuk ke leher drain.

### Ukuran, keterangan, dan huruf

- Rantai ukuran dari benda ke luar: bukaan, as, total. Jaraknya 6,5 mm, atau 7,5 mm kalau rantai sebelahnya punya angka sempit yang terdorong keluar. Jumlahnya harus pas.
- Ukuran diikat ke as, bukan ke benda yang bisa geser.
- Keterangan bahan rata di satu kolom pinggir: `kolom_tunjuk` menyusunnya tanpa silang. Ujung tunjuknya titik di dalam bendanya.
- Tulisan tidak pernah duduk di atas garis penting. `latar=True` cuma buat tulisan di atas arsir, tidak boleh memutus pipa, dinding, atau kusen.
- Huruf kapital Arial Narrow, paling kecil 1,6 mm di kertas A3.
- Satu bahan satu ukuran di semua lembar. "Keramik 8 mm" di detail tidak boleh jadi "1 cm" di tabel.
- Tidak ada harga di gambar.

## Per jenis lembar

### Lembar umum

Daftar gambar (GN-0002) dan notasi (GN-0003) dipanggil dari `umum.py`: `daftar_gambar(KOP, [L, ...])` dan `notasi(KOP)`. Contoh di lembar notasi digambar pakai simbol yang sama dengan lembar lain, jadi simbol baru wajib ikut dijelaskan di situ. Sampul (GN-0001) dan daftar bahan (GN-0004) beda tiap proyek, belum ada fungsinya, dan digambar di skrip proyek menurut checklist `umum`. Kode bahan di denah, tampak, dan potongan pakai `kode_bahan(K, x, y, kode, ke)`: bentuknya ikut huruf depan kodenya, nomornya ikut RAB.

### Denah

Yang lihat denah mau tahu letak kolom, jendela, dan pintu, **termasuk jendela boven di atas garis potong**. Denah bukan garis lurus dari SketchUp.

Urutan gambarnya, dari bawah ke atas kertas: yang kelihatan di lantai bawah lewat void (pucat), arsir lantai, perabot, tangga, dinding dan bukaan, sanitair dengan floor drain, tanda undakan dan arah miring, void dan shaft, nama ruang dan level, yang ada di atas garis potong (putus-putus dengan nama), kode kusen, as, rantai ukuran, tanda potongan dan detail, judul, utara.

- **Dinding** `dinding_denah`: hebel diarsir di tengah, garis plester tipis kelihatan di dua sisi, juga di 1:50 dan 1:75. Garis luarnya utuh.
- **Kolom** abu-abu solid dengan kodenya (`kode_kolom`). Balok di atas potongan tidak pernah diisi abu-abu, karena kebaca kolom.
- **Pintu** `bukaan_denah`: kusen lengkap, daun terbuka 90°, busur tipis sampai kusen lawan. **Bukaannya kosong**: garis di antara dua kusen kebaca seperti dinding. Pintu geser punya rel, arah, dan posisi tutup.
- **Jendela** ada kode dan tinggi ambang. Boven digambar putus-putus dengan tinggi ambangnya: `kode_kusen(..., ket=...)`.
- **Sanitair** pakai simbol bersih ukuran pabrik, dengan kode ke lembar produk.
- **Tangga** punya nomor tiap anak tangga, NAIK atau TURUN, dan garis potong.

### Denah atap

Tiap bidang: arah air, kemiringan, level di ujung bawah dan atas. Garis lipatan, nok, dan lisplang ketemu di sudut yang sama. Rangka di bawah penutup atap ikut kelihatan sebagai garis putus tipis (`struktur_bawah`). Talang digambar dasarnya, dengan level, arah miring, roof drain, dan pipa turunnya. Talang plat di fasad digambar **penutup galvalumnya**; rangka di dalamnya cuma muncul di potongan dan detail.

### Tampak

Kedalaman datang dari tebal garis dan bayangan: bidang paling depan paling tebal, makin jauh makin tipis dan pucat, bayangan 45° dari kiri atas sepanjang majunya bidang. Kaca diarsir, bahan diarsir, pohon dan orang ikut sebagai pembanding.

### Potongan

- Letak garis potong dipilih, bukan asal di tengah: lewat tangga, toilet, dan talang, **tidak lewat kolom** dan tidak membelah balok memanjang.
- Dinding naik sampai bawah balok atau plat dan duduk langsung di beton: `dinding_potong`.
- Isi plafon di 1:50 cukup abu-abu tipis tanpa garis. Rangka hollow dan penggantungnya digambar mulai 1:20: `plafon` memilih sendiri dari skalanya.
- Di bawah lantai ada lantai kerja, pasir, urugan, dan tanah: `lapis_bawah`, `tanah`, `muka_tanah`.
- Atap digambar berlapis lewat `atap_lapis`, jadi patahannya nyambung di semua lapisan.
- Level dan as di pinggir, keterangan di kolom kanan, nama ruang dengan tinggi plafonnya.

### Toilet

Satu toilet satu lembar: denah, plafon, pola lantai, empat dinding. Titik mulai ubin di lantai dan dinding ditentukan supaya natnya ketemu di sudut. Titik pipa diukur dari **dinding jadi**. Barangnya dicek muat: jarak pipa kloset, dalam meja wastafel, dan jangkauan kran ke lubang bak.

### Tangga

Satu data `Tangga` dipakai denah, potongan, besi, dan tabel levelnya. Beton dan bahan jadi dibedakan: tanjakan cor pertama dan terakhir beda dari yang lain supaya sesudah dipasang bahan jadi semuanya sama tinggi. Besi bawah tangga dan besi bawah bordes **saling silang** di lipatan, tidak ditekuk mengikuti sudut dalam. Tegakan dipasang duluan sampai ke belakang tepi injakan.

### Detail

Tiap detail punya: letaknya (`key_plan` atau `tanda_detail` di lembar induk), semua lapisan dari luar ke dalam, cara nempelnya, ukuran, dan jalan airnya. Detail bukan potongan yang dibesarkan, isinya bertambah sesuai skalanya.

### Produk

Bentuk dan ukuran dari gambar teknis pabrik, sumbernya ditulis di lembar. Isinya kode, merek, tipe, warna, jumlah, ruang, titik air, titik buangan, dan yang ikut dibeli.

Barang yang belum dipilih tidak dibiarkan kosong. Pilihkan yang setara: kelasnya sama dengan barang lain di RAB, masih dijual, dan **muat** menurut gambar pabriknya. Sumber, harga, dan tanggalnya dicatat di daftar pilihan buat Nabil, bukan di gambar. Dia boleh menggantinya kapan saja, dan RAB baru diubah sesudah diizinkan (Nabil, 30 Des 2026). MENUNGGU PUTUSAN cuma dipakai kalau padanannya memang belum ketemu.

### Struktur

Dua versi di satu lembar: bersih, dan di atas denah arsitektur pucat. Tiap elemen punya kode, ukuran, level atas, dan jarak ke as, dengan tabel tipenya di lembar yang sama. Ukuran beton yang sama paling banyak tiga macam besi, karena tukang merakitnya per kelompok. Balok dibagi tumpuan dan lapangan.

### BBS (daftar potong dan bengkok besi)

Yang membaca tukang besi dan orang yang belanja. Urutannya ikut **tahap cor**, jadi besi bisa dipesan dan dirakit bertahap. Yang sudah dicor tetap ditulis, ditandai, dan tidak ikut dipesan. Isinya tabel, jadi kopnya tanpa skala dan jenisnya `str_bbs`.

| Kolom | Isinya |
|---|---|
| Elemen | kode dan jumlah elemennya |
| No besi | sama dengan jadwal, potongan, detail, dan label ikatannya di lapangan |
| Bentuk | digambar di baris itu juga. Tiap sisi diukur dari luar ke luar, sudut dan panjang kaitnya ditulis |
| Besi | diameter, polos atau ulir |
| Jumlah | per elemen, jumlah elemen, dan total |
| Panjang potong | sudah termasuk tekukan, kait, lewatan, dan bagian yang masuk ke beton sebelah |
| Berat | panjang total dikali kg per meter |

- Jumlah dan diameternya dari `tulangan.json`, bukan diketik. Kait dan lewatan dari fungsi `kait` dan `lewatan` di `tulangan.cjs`, supaya sama dengan yang dihitung. Sengkang dihitung terpisah buat tumpuan dan lapangan, di bentang bersih antar muka kolom.
- Cara menghitung panjang potong dipilih sekali, ditulis di lembar BBS pertama, dan dipakai di semua baris. `tabel_besi` di `simbol.py` cukup buat tabel kecil di lembar detail. Panjangnya cuma jumlah sisi luar, jadi buat BBS koreksi tekukannya masih harus ditambah.
- Batang pabrik 12 m. Yang lebih panjang disambung, letak sambungannya ditulis, dan tidak ngumpul di satu titik.
- **Jumlah batang yang dibeli dihitung dari daftar potong**, yaitu satu batang 12 m dipotong jadi apa saja dan sisanya berapa. Berat total dibagi berat satu batang hampir selalu kurang, karena sisa potongan tidak bisa disambung jadi batang utuh. Di [contoh Structville](https://structville.com/2018/12/propriety-of-bending-schedules-for-construction-purposes.html), 13 batang menurut berat ternyata 16 waktu dipotong.
- Berat totalnya dibandingkan ke besi di RAB. Beda lebih dari 2% dilaporkan dulu.

Berat per meter dari [RSNI3 2052:2024](https://bsn.go.id/uploads/attachment/rsni3_2052-2024_siap_jp.pdf), rancangan SNI baja tulangan. P besi polos, S besi sirip (ulir): P6 0,222 · P8 dan S8 0,395 · P10 dan S10 0,617 · P12 0,888 · S13 1,042 · P16 dan S16 1,578 · S19 2,226 · S22 2,984 · S25 3,853 · S29 5,185 · S32 6,313.

Diameter tekukan: sengkang sampai D16 4db, besi utama sampai D25 6db, dan ujung kait 135° diteruskan 6db, paling pendek 75 mm. Angka tekukan ini dari ACI 318-14 dan **belum dicocokkan ke SNI 2847**. Cocokkan dulu sebelum ditulis di lembar standar.

Belum ada butir BBS yang dicek mesin. Begitu pembuatnya mencatat data tiap baris, BB01, BB03 sampai BB06, panjang di BB07, dan BB09 sampai BB11 bisa dicek. Gambar bentuk (BB02), urutan cor (BB08), dan tanda revisi (BB12) tetap dilihat mata.

### MEP

Denah arsitektur lengkap dengan perabotnya jadi latar pucat. Satu sistem satu warna, sama di denah, isometri, dan legenda. Tinggi pasang ditulis dari lantai ruangnya. Pipa digambar di lantai yang dilayani. Tiap sistem pipa dan AC punya isometri: ukuran, arah alir, katup, dan nama alat. Listrik punya diagram satu garis.

### Yang belum ada simbolnya

Bayangan tampak, isometri pipa, diagram satu garis, tampak dan potongan kusen, denah rangka atap berwarna, denah plafon, potongan pondasi, dan BBS belum punya lembar contoh, dan waktu ini ditulis (30 Des 2026) belum punya fungsi di `simbol.py`. Lembar pertama yang butuh itu menambah fungsinya di `simbol.py` dan digambar **satu dulu**, dinilai, lalu tampil di halaman progres. Kerjanya tidak berhenti menunggu Nabil, tapi begitu dia komentar, koreksinya masuk ke fungsinya dan semua lembar sejenis digambar ulang. Yang disetujui masuk ke `contoh/`.

## Salah dan benar

Yang pernah kejadian. Kolom terakhir nama aturan yang menangkapnya di `periksa.py`; tanda strip berarti cuma ketahuan kalau dilihat.

| Yang salah | Dibaca orang sebagai | Yang benar | Penangkap |
|---|---|---|---|
| Garis menutup bukaan pintu | dinding | bukaan kosong, busur dan daun saja | `pintu_kosong` |
| Dinding satu arsir penuh | beton, atau tidak tahu bahannya | hebel diarsir, plester polos di dua sisi | `dinding_lapis` |
| Tiga kolom rapat dan pintu besi digambar sama | dinding menebal | kolom abu solid berkode, pintu besi bernama | `kode_kolom` |
| Balok ring kepotong diisi abu-abu di denah | kolom baru | garis putus tipis dengan nama | - |
| Denah kepotong di balok ambang | dinding beton tebal | jendelanya yang digambar, plus tinggi ambang | `kode_bukaan` |
| Void kosong, atau silangnya tidak ke sudut | lantai biasa | silang dari sudut ke sudut, nama di tengah | `lubang` |
| Beda lantai cuma lewat angka level | rata | tanda undakan dan angka bedanya | `undakan` |
| Floor drain di tengah lantai | mengganggu ubin dan kaki | di sudut, dekat sanitairnya | `fd_sudut` |
| Plat, balok, dan tangga tiga kotak | tiga kali cor | satu bentuk abu-abu | `beton_menyatu` |
| Besi keluar dari betonnya | salah hitung | besi di dalam selimut, masuk ke balok | - |
| Dinding berhenti setinggi plafon | ada celah di atasnya | naik sampai bawah balok | `dinding_nempel` |
| Rangka plafon digambar penuh di 1:50 | gambar gelap | isi abu-abu tipis tanpa garis | - |
| Potongan lewat kolom | dinding beton setinggi lantai | garis potong digeser | `potongan_kolom` |
| Skylight tanpa arah air | airnya menggenang | panah arah air dan kemiringannya | `arah_air` |
| Atap tanpa rangka di denah | tidak tahu yang menumpu | kuda-kuda putus-putus pucat | `struktur_atap` |
| Rangka talang fasad kelihatan dari atas | talang belum ditutup | penutup galvalumnya yang digambar | - |
| Label duduk di atas pipa atau dinding | garisnya putus | label digeser ke samping | `numpuk` |
| Tinggi stop kontak ditulis dari Lantai 1 | tukang menghitung sendiri | dari lantai ruangnya | - |
| Skala di kop beda dari gambarnya | ukuran salah diukur | skala diambil dari `Pandang` | `skala` |
| Kloset di denah Lantai 2, di tabel Lantai 1 | salah satunya bohong | tabel dicocokkan ke denah | `kode_tabel` |
| Tegakan 1 cm di sini, 8 mm di sana | beli yang mana? | satu bahan satu ukuran | `spek` |

## Dua nilai

Nabil menilai gambar dari dua sisi: **gampang dipahami** dan **cocok teknis**. Tiap lembar dapat dua-duanya, masing-masing lima pertanyaan bernilai 0 sampai 2. Di bawah 8, atau ada satu nol, lembarnya tidak keluar.

```bash
python3 scripts/periksa.py pertanyaan     # sepuluh pertanyaannya
```

- Dinilai **sesudah gambarnya dilihat**, bukan dari ingatan waktu menggambar. Gambar berubah sedikit pun, nilainya hangus.
- Yang menilai **bukan yang menggambar**. Buka sesi atau agen terpisah, kasih PNG atau PDF-nya, sepuluh pertanyaan, dan checklist. Jangan kasih ceritanya. Yang menggambar sudah tahu maksudnya, jadi tidak bisa melihat yang tidak jelas.
- Cara menilainya: lihat utuh 5 detik, tulis apa yang kebaca. Terus pura-pura jadi tukang yang mau mengerjakan satu bagian: tandai tiap kali harus menebak. Terakhir jejerkan ke lembar contoh.
- Alasannya ditulis di kolom `alasan`, termasuk kenapa ada yang tidak penuh. Nilai penuh semua di lembar pertama hampir pasti bohong.
- Lembar buat lapangan (set penuh, `lengkap=True`) ditolak kalau yang menilai penggambarnya sendiri.

## Sumber

Aturan di atas gabungan koreksi Nabil dan standar ini. Kalau bentrok, koreksi Nabil yang menang.

- [Standar Kelengkapan Gambar Arsitektur, PUPR 2021](https://iai-jatim.com/wp-content/uploads/2023/11/Standar-Kelengkapan-Gambar-Arsitektur-PUPR-2021.pdf): isi tiap gambar, potongan tidak lewat kolom, denah plafon dengan titik lampu.
- [ISO 128-23](https://law.resource.org/pub/in/bis/S01/is.10714.23.2006.pdf): tebal garis 1 : 2 : 4, batas antar bahan digambar, silang artinya lubang.
- [ISO 7519:2025, bagian gratis](https://cdn.standards.iteh.ai/samples/89718/3807035b2f954bc98668456e679dc0ce/ISO-7519-2025.pdf): satu gambar satu tujuan, legenda, dan key plan.
- [A/E/C CAD Standard, Amerika](https://erdc-library.erdc.dren.mil/server/api/core/bitstreams/451ab298-c17b-4154-8047-20fab3d2b4c0/content): arsir 0,18, ukuran 0,25, benda 0,35, kepotong 0,50.
- [Kriteria gambar MLIT, Jepang](https://www.mlit.go.jp/common/001157950.pdf): potongan dinding penuh 1:30 atau 1:50, simbol void dan roof drain.
- [Gambar gabungan Nikken Sekkei 2023](https://www.nikken.co.jp/ja/insights/expertise/supervision/nnvd880000009r32-att/sogozu.pdf): arsitektur, struktur, dan MEP ditumpuk, warna per bidang.
- [Panduan mutu AIA](https://www.aia.org/sites/default/files/2025-12/AIA_BestPractices_Qualitycontrol-Preparationofworking.pdf): dicek orang yang tidak ikut menggambar.
- Set gambar Serasa sendiri yang paling bagus. Daftarnya dan apa yang diambil dari tiap set ada di `_serasa_standar_gambar/PATOKAN.md` di folder kantor, bukan di sini, karena repo ini bisa dibaca umum.
