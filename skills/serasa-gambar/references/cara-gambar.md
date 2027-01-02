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
- Letak ditulis dari as, dan arah ditulis KE ARAH AS 4. X, Y, UTARA, dan SELATAN cuma ada di komputer penggambar: di lapangan yang ada itu benang as dan meteran. Dicek otomatis (`letak_dari_as`).
- Muka tempat ukuran dimulai disebut bahannya: muka plester, muka keramik, muka granit, atau muka beton. Namanya dibaca dari data dinding itu, bukan diketik, karena satu dinding bisa keramik di bawah dan plester di atas.
- Dua level yang selisihnya ditulis harus pas sesudah dibulatkan. Lantai shower 13 di bawah lantai toilet -0.061 ditulis -0.074, bukan -0.075.
- Garis pipa kabel yang berhimpit boleh direnggangkan di denah supaya terbaca, dan itu ditulis. Lubang plat, titik naik, dan letak di kolom tetap di tempat sebenarnya, karena dipakai buat bekisting.
- Hollow, siku, dan pelat baja ditulis sampai tebalnya: HOLLOW 40X40X2, bukan HOLLOW 40X40. Tebalnya sama di semua lembar, karena itu yang dibeli. Dicek otomatis (`tebal_profil`).
- Keterangan bahan rata di satu kolom pinggir: `kolom_tunjuk` menyusunnya tanpa silang. Ujung tunjuknya titik di dalam bendanya.
- Tulisan tidak pernah duduk di atas garis penting. `latar=True` cuma buat tulisan di atas arsir, tidak boleh memutus pipa, dinding, atau kusen.
- Huruf kapital Arial Narrow, paling kecil 1,6 mm di kertas A3.
- Satu bahan satu ukuran di semua lembar. "Keramik 8 mm" di detail tidak boleh jadi "1 cm" di tabel.
- Tidak ada harga di gambar.

## Per jenis lembar

### Lembar umum

Daftar gambar (GN-0002) dan notasi (GN-0003) dipanggil dari `umum.py`: `daftar_gambar(KOP, [L, ...])` dan `notasi(KOP)`. Contoh di lembar notasi digambar pakai simbol yang sama dengan lembar lain, jadi simbol baru wajib ikut dijelaskan di situ. Sampul (GN-0001) dan daftar bahan (GN-0004) beda tiap proyek, belum ada fungsinya, dan digambar di skrip proyek menurut checklist `umum`. Kode bahan di denah, tampak, dan potongan pakai `kode_bahan(K, x, y, kode, ke)`: bentuknya ikut huruf depan kodenya, nomornya ikut RAB.

Foto sampul (GN-0001) diambil dari model pakai `sgk/script/sgk_sampul.rb`, bukan tangkapan layar:
- Foto depan: kamera datar setinggi mata orang (1,6 m dari jalan), 12 sampai 18 m dari muka bangunan, agak dari samping. Kamera datar bikin garis tegak bangunan tetap tegak. Fotonya dibuat tinggi, lalu dipotong 3:2: atasnya sisa langit sedikit, bawahnya berhenti di jalan, jadi pondasi dan tangki di bawah tanah tidak kelihatan.
- Mataharinya ikut arah utara proyek, jamnya dipilih waktu muka bangunan kena sinar. Bayangan di bidang tanah dimatikan.
- Ruang dalam pakai scene arsiteknya yang kameranya datar. Rooftop difoto dari udara, supaya bak tanaman, toren, dan skylight kelihatan semua.
- Tag struktur, pipa, kabel, dan benda yang ditunda dimatikan. Fotonya diambil ulang tiap model berubah.

### Denah

Yang lihat denah mau tahu letak kolom, jendela, dan pintu, **termasuk jendela boven di atas garis potong**. Denah bukan garis lurus dari SketchUp.

Urutan gambarnya, dari bawah ke atas kertas: yang kelihatan di lantai bawah lewat void (pucat), arsir lantai, perabot, tangga, dinding dan bukaan, sanitair dengan floor drain, tanda undakan dan arah miring, void dan shaft, nama ruang dan level, yang ada di atas garis potong (putus-putus dengan nama), kode kusen, as, rantai ukuran, tanda potongan dan detail, judul, utara.

- **Dinding** `dinding_denah`: hebel diarsir di tengah, garis plester tipis kelihatan di dua sisi, juga di 1:50 dan 1:75. Garis luarnya utuh.
- **Kolom** abu-abu solid dengan kodenya (`kode_kolom`). Balok di atas potongan tidak pernah diisi abu-abu, karena kebaca kolom.
- **Pintu** `bukaan_denah`: kusen lengkap, daun terbuka 90°, busur tipis sampai kusen lawan. **Bukaannya kosong**: garis di antara dua kusen kebaca seperti dinding. Pintu geser punya rel, arah, dan posisi tutup.
- **Jendela** ada kode dan tinggi ambang. Boven digambar putus-putus dengan tinggi ambangnya: `kode_kusen(..., ket=...)`.
- **Sanitair** pakai simbol bersih ukuran pabrik, dengan kode ke lembar produk.
- **Tangga** punya nomor tiap anak tangga, NAIK atau TURUN, dan garis potong.
- **Yang ketutup lantai atau tanah** (sloof, pipa, tutup bak di bawah lapisan) digambar putus-putus dengan kodenya. Garis penuh artinya kelihatan dari atas.
- **Dua dinding yang nempel** digambar dua, lengkap dengan tebal masing-masing. Satu blok tebal bikin tukang masang satu dinding.
- **Dinding batas yang ketutup rumah sebelah** digambar tanpa plester di sisi luarnya, lewat `polos=` di `dinding_denah` dan `dinding_potong`. Sisi itu tidak bisa diplester atau dicat, jadi tidak ikut dihitung. Celah di atasnya ditutup flashing, dan batasnya ikut tinggi rumah sebelah per ruas. Tinggi itu dicari dulu dari foto lapangan dan gambar pengembang, sumbernya ditulis. BELUM DIUKUR cuma kalau dua-duanya tidak ada.
- **Bahan dinding dibaca dari model, bukan dari daftar lama.** Cetak semua bahan yang nempel di muka dinding, terus cocokin satu-satu ke kode dan ke RAB. Di Andara, lapisan kayu setinggi 500 di kamar anak nggak masuk gambar sama sekali karena bahannya dikira perabot, padahal RAB udah ngitung.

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

Dua pertanyaan yang bikin toilet salah pasang:

- **"Dinding jadi" itu muka yang mana?** Plester dan keramik beda 15 mm. Alat sanitair diukur dari muka keramik, karena pabrik mintanya begitu. Lubang di plat diukur dari as, karena waktu bekisting dipasang dindingnya belum ada. Tiap tabel nyebut acuannya.
- **Di belakangnya ada apa?** Pemanas, meja, cermin, dan kaca shower digantung di dinding yang isinya pipa, kabel, kadang kolom. Gambar yang di belakang itu di tampak yang sama, terus tulis letak lubang bornya.

### Tangga

Satu data `Tangga` dipakai denah, potongan, besi, dan tabel levelnya. Beton dan bahan jadi dibedakan: tanjakan cor pertama dan terakhir beda dari yang lain supaya sesudah dipasang bahan jadi semuanya sama tinggi. Besi bawah tangga dan besi bawah bordes **saling silang** di lipatan, tidak ditekuk mengikuti sudut dalam. Tegakan dipasang duluan sampai ke belakang tepi injakan.

Railing kaca punya dua ukuran di tabelnya, lubang rangka dan kaca. Kacanya dipesan sesudah rangkanya diukur di lapangan, karena kaca tempered nggak bisa dipotong ulang.

### Detail

Tiap detail punya: letaknya (`key_plan` atau `tanda_detail` di lembar induk), semua lapisan dari luar ke dalam, cara nempelnya, ukuran, dan jalan airnya. Detail bukan potongan yang dibesarkan, isinya bertambah sesuai skalanya.

### Pintu dan jendela

Dua orang yang baca: tukang batu nyisain bukaan, bengkel motong profil dan kaca. Jadi yang diuji bukan cuma bentuk akhirnya, tapi apa barangnya bisa dibeli, dipotong, dimasukin, dan dipasang.

- **Satu data, satu fungsi.** Bukaan kasar, bukaan jadi, kusen, daun, dan kaca dihitung dari satu tabel tipe. Pemeriksa di modulnya bikin lembar gagal kalau jumlahnya meleset 1 mm.
- **Profil ikut yang dijual.** Profil 4 inci itu 44,5 x 101,6. Di detail, lebar profil dan celah sealant punya angka sendiri-sendiri. Andara dulu nulis 50 padahal isinya 45 ditambah sealant 5, jadi semua daun ayun bakal mentok.
- **Daun geser harus bisa dimasukin.** Daun diangkat ke alur atas, terus diturunin ke rel. Sisa ruang di atas daun harus lebih besar dari dalamnya daun masuk ke alur bawah.
- **Kaca punya ukuran potong.** Tulis rumusnya sekali di lembar detail: kaca daun, kaca mati berlis, dan kaca tanpa rangka. Kaca tempered nggak bisa dipotong ulang.
- **Yang dibeli punya kapasitas.** Berat daun dihitung dari luas kaca, terus roda, troli, dan engsel ditulis bebannya. Sikat, penahan ujung, pengunci daun mati, dan bingkai kasa masuk tabel.
- **Arahnya satu.** Sisi engsel, sisi buka, alur daun, dan ambang diambil dari data yang sama buat denah, jadwal, tampak, dan detail. Tampak dari luar itu cerminan dari dalam.
- **Sekitarnya ikut dicek.** Hebel, janggutan, gantungan rel, dan pipa di atas kusen sering rebutan tempat. Tulis siapa yang dipasang duluan.
- **Bukaan sebelah ikut digambar.** Pintu atau jendela lain yang mulai di kolom yang sama digambar kusennya, bukan dinding penuh. Arsir hebel dibaca tukang batu sebagai perintah masang hebel.
- **Sekrup lawan besi.** As besi pojok kolom ada sekitar 55 dari muka beton, persis di tempat orang biasa nyekrup kusen. Letak sekrup dihitung dari data besinya: minimal 10 dari muka besi, minimal sepanjang plug dari tepi beton (Fischer S8 itu 40), dan di hebel minimal 47 dari tepi. Ukurannya ditulis di denah kusennya. Yang dihitung tepi lubangnya, bukan ulirnya: dynabolt M8 dibor 10, M10 dibor 12, M12 dibor 16 ([tabel Ramset](https://cdn.ramset.com.au/?p=637)). Angkur baji dibor sama dengan ulirnya. Dua barang itu beda, jadi namanya tidak boleh ditukar.
- **Daun gantung diikutin bebannya sampai beton.** Tunjuk tiap sambungan: daun ke rel, rel ke rangka, rangka ke gantungan, gantungan ke balok. Yang putus di satu titik aja udah salah. Baja ke aluminium dibaut lewat pelat, bukan dilas.
- **Daun jungkit punya penahan.** Engsel sama knip doang bikin daunnya jatuh nutup sendiri. Tulis tipe, jumlah, dan bukaannya.

### Produk

Bentuk dan ukuran dari gambar teknis pabrik, sumbernya ditulis di lembar. Isinya kode, merek, tipe, warna, jumlah, ruang, titik air, titik buangan, dan yang ikut dibeli.

Barang yang belum dipilih tidak dibiarkan kosong. Pilihkan yang setara: kelasnya sama dengan barang lain di RAB, masih dijual, dan **muat** menurut gambar pabriknya. Sumber, harga, dan tanggalnya dicatat di daftar pilihan buat Nabil, bukan di gambar. Dia boleh menggantinya kapan saja, dan RAB baru diubah sesudah diizinkan (Nabil, 30 Des 2026). MENUNGGU PUTUSAN cuma dipakai kalau padanannya memang belum ketemu.

### Struktur

Dua versi di satu lembar: bersih, dan di atas denah arsitektur pucat. Tiap elemen punya kode, ukuran, level atas, dan jarak ke as, dengan tabel tipenya di lembar yang sama. Ukuran beton yang sama paling banyak tiga macam besi, karena tukang merakitnya per kelompok. Balok dibagi tumpuan dan lapangan.

Kalau beton baru ditempel ke beton lama (bungkus sloof, tambah kolom, sambung plat), mandornya butuh enam jawaban di lembar itu juga:

- **Giliran.** Ruas mana yang dibuka duluan, dan beton sebelahnya sudah umur berapa hari. Nomornya ditulis di denah.
- **Galian.** Lebar, dalam, dan apa yang lewat di bawahnya. Pipa yang sudah terpasang digambar dengan levelnya dan cara galinya.
- **Bor.** Orangnya masuk dari mana, diameter, dalam, jarak ke tepi, dan jarak ke lubang lain. Dua lubang tidak boleh saling motong.
- **Lem.** Berapa kali ditiup dan disikat, diisi sampai mana, dan ditunggu berapa lama. Angkanya dari lembar pabrik, bukan dari kebiasaan.
- **Besi.** Tinggi pasang tiap sengkang kalau jaraknya tidak rata, dan bisa dimasukkan dari sisi itu atau tidak.
- **Cor.** Kerikil paling besar, dituang lewat mana, dan kapan bekistingnya dibuka.

Bekisting sisi luar yang mepet rumah sebelah digambar sendiri: lebar celah paling sempitnya, papannya dimasukkan dan dicabut dari mana, ditahan pakai apa, dan tinggi sekali cor. Kalau celahnya lebih sempit dari itu, ditulis papan yang ditinggal di situ. Beton basah tidak pernah ditahan ke dinding tetangga.

Sesudah besi atau tipenya ganti, semua tulisan yang menyebutnya ikut dicek. Ini yang lolos dari mata di Andara (2 Jan 2027):

- Tipe dan kode di catatan dibaca dari data elemennya. Yang diketik tetap tipe lama: catatannya menulis balok B25-A, padahal balok di situ sudah B25-D.
- Tabel di program menunjuk kode elemen (`B2-L330-E4-2`), bukan nomor urut besi (`B25-D.1`). Nomor urut bergeser tiap ada tipe baru.
- Satu kode yang ditulis buat beberapa balok ("4 SISI") cuma boleh kalau semua baloknya masih satu tipe.
- Kode yang tidak muat di badan baloknya ditaruh paling dekat ke balok itu, dan dikasih garis penunjuk kalau kurang dari separuhnya sejajar dengan baloknya (`denah_letak` di `bbs.py` sudah begitu). Belum bisa juga: denahnya dibesarkan.
- Jadwal tipe menyebut juga elemen yang besinya beda dari tipenya: besi tambahan di satu ujung, atau kolom pendek yang besinya lebih kecil.
- Angka hitungan di catatan dibaca dari hasil cek yang terakhir. Lembarnya menolak digambar kalau tabel besinya lebih baru dari hasil itu.
- Benda yang baru ditambah ke gambar (batu taman, tanaman, perabot) dicek ke lampu, kabel, dan pipa yang sudah ada di situ. Satu lampu taman sempat berdiri di tengah batu alam.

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

Isi BBS dicek mesin lewat fungsi di `bbs.py`, dipanggil dari modul BBS proyeknya sebelum lembarnya digambar. Semua mengembalikan daftar kosong kalau benar:

| Fungsi | Yang ditangkap |
|---|---|
| `cek_jumlah_sengkang` | jumlah sengkang tidak pas dengan tinggi kolom atau bentang baloknya |
| `cek_keluar_beton` | besi nembus muka beton atau selimutnya kurang |
| `cek_stek` | stek tidak muat di kolomnya, atau kurang panjang buat lewatan |
| `cek_tahap` | besi masuk ke beton yang waktu itu sudah keras |
| `cek_sama` | satu benda punya dua angka di dua lembar |
| `cek_nomor` | satu nomor besi dipakai dua bentuk |
| `cek_lurus`, `cek_panjang` | panjang di gambar, di kolom potong, dan di total tidak sama |
| `kait_bentrok`, `kaki_bersusun` | kait dan kaki besi di satu ujung balok saling tembus |

Gambar bentuk (BB02), urutan cor (BB08), dan tanda revisi (BB12) tetap dilihat mata. Butir BBS di checklist tetap dijawab satu per satu, karena fungsi di atas cuma jalan kalau dipanggil.

### MEP

Denah arsitektur lengkap dengan perabotnya jadi latar pucat. Satu sistem satu warna, sama di denah, isometri, dan legenda. Tinggi pasang ditulis dari lantai ruangnya. Pipa digambar di lantai yang dilayani. Ujung pipa harus jatuh di rongga bak kontrolnya, bukan di dinding bak, jadi bak dan lubangnya diukur dari as yang sama. Tangki yang ngisi sendiri digambar lengkap sama pelampung dan peluapnya. Ujung vent dikasih jarak ke rooftop yang dipakai, pintu, dan jendela. Tiap sistem pipa dan AC punya isometri: ukuran, arah alir, katup, dan nama alat. Listrik punya diagram satu garis.

**Kelas pipa** ditentukan dari letak tiap ruas. Pipa bertekanan selalu AW. Pipa buangan, air hujan, dan vent yang ketanam di dinding, plat, atau tanah pakai AW, yang kegantung bebas boleh D. Yang dilihat letak ruasnya, bukan cuma tingginya, karena pipa di atas plafon bisa saja masuk ke dinding. Label, tabel panjang, dan catatannya dihitung dari data yang sama.

**Yang ditunda pemilik** tetap digambar, supaya tempatnya tidak dipakai benda lain. Tandanya kotak merah di kop (`Lembar.catatan_kop`, isinya dari `catatan_kop.json` di folder gambar): apa yang belum dipasang, pipa mana yang ditanam sekarang dan ujungnya ditutup, dan sambungan sementaranya lengkap dengan ukuran, kemiringan, dan kapan dilepas. Tanpa sambungan sementara, air yang tadinya lewat alat itu tidak punya jalan. Kotak yang sama, warna hitam, dipakai buat barang yang digambar tapi di luar RAB.

### Fungsinya di mana

Sebelum menggambar satu jenis lembar, buka modulnya dan baca keterangan fungsinya. Jangan menggambar ulang benda yang sudah ada fungsinya. Semua modul ini umum, tidak menyimpan data proyek.

| Lembar | Modul di `scripts/` | Isinya |
|---|---|---|
| semua | `simbol.py`, `umum.py` | dinding, kolom, bukaan, tangga, ukuran, keterangan, judul, tabel, daftar gambar, notasi |
| rooftop, atap, rencana tapak | `simbol_denah.py` | toren, menara, panel surya, peluap, bak kontrol, selokan, batas tanah, foto sampul |
| detail atap, talang, skylight | `simbol_atap.py` | rangka hollow, membran, flashing, lisplang, saringan talang, penutup nok |
| tampak, potongan, potongan prinsip | `simbol_tampak.py` | bayangan, perabot dan mobil pucat, beton satu bentuk, daftar nomor, railing, tanah |
| tangga, railing, pekerjaan luar | `simbol_tangga.py` | tangga berbordes, kaca dan rangkanya, roster, talang rangka hollow, bata tempel |
| pola lantai, plafon, lampu | `simbol_plafon.py` | rantai ubin, plint, lampu per jenis, gantungan, lubang akses, kotak gorden |
| kusen, pintu, jendela | `simbol_kusen.py` | tampak, irisan, dan potongan 1:25, detail 1:5, engsel, kunci, rel, kaca, angkur |
| toilet, dapur | `simbol_basah.py` | sanitair ukuran pabrik dari atas, depan, dan samping, titik pipa, kedap air, bak cuci |
| pondasi, beton lama | `simbol_pondasi.py` | tiang, pile cap, besi lama, lubang bor, urutan kerja |
| denah struktur | `simbol_struktur.py` | kolom, balok, plat, sloof, selongsong, batas cor, dan penempat kodenya |
| jadwal dan detail struktur | `simbol_struktur_detail.py` | penampang, kait dan lewatan ukuran asli, gantungan, baut tanam |
| BBS | `bbs.py` | bentuk bengkok, panjang potong, rencana potong batang 12 m, tabelnya |
| pipa | `simbol_pipa.py`, `simbol_pipa_iso.py` | jaringan berwarna, label ruas, katup, pompa, tangki tanam, isometri |
| listrik dan AC | `simbol_listrik.py` | saklar per tuas, stop kontak, panel, garis saklar, pipa AC, diagram satu garis |

Yang belum ada ditambah ke modul jenisnya, bukan digambar di skrip proyek. Lembar pertama yang memakainya digambar **satu dulu**, dinilai, baru dipakai di lembar lain. Kerjanya tidak berhenti menunggu Nabil. Begitu dia komentar, koreksinya masuk ke fungsinya dan semua lembar sejenis ikut berubah. Simbol yang muncul di denah juga masuk ke lembar notasi (`umum.notasi()`), atau didaftarkan di `TANPA_NOTASI` kalau bentuknya sudah menjelaskan diri.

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
| S1 saklar dan S1 plat di satu set | yang mana? | satu kode satu benda di semua disiplin | `kode_ganda` |
| Rujukan 3 / AR-1115, padahal di AR-1115 tidak ada gambar nomor 3 | bolak-balik nyari, lalu menebak | nomor gambarnya dicek ke lembar tujuannya | `rujukan` |
| Kode yang belum dapat tempat cuma tercetak di layar | bendanya lupa digambar | dicarikan tempat, atau gambarnya dibesarkan | `peringatan` |
| Angka 150 dan 200 lebih rapat dari satu spasi | 150200 | jaraknya minimal satu spasi | `numpuk` |
| Angka 285 tepat di garis injakan | 285 kecoret, dikira 265 atau 235 | garis tipis ditutup kotak putih sama alat gambarnya. Garis potongan, pipa, atau rantai lain: rantainya digeser ke tempat kosong | `numpuk` |
| Dinding yang ketutup rumah sebelah digambar berplester di luar | memlester celah yang tangannya tidak masuk | sisi itu polos, celahnya ditutup flashing | dilihat |
| Denah detail pintu: dinding penuh di balik kolom, padahal di situ mulai jendela lain | pasang hebel di situ | kusen bukaan sebelah ikut digambar | dilihat |
| Alat yang ditunda digambar seperti yang lain | langsung dikerjakan, besinya kebeli | kotak DITUNDA di kop, lengkap dengan sambungan sementaranya | dilihat |
| Semua pipa hujan ditulis AW | beli pipa tekanan buat pipa yang cuma menggantung | kelasnya dihitung dari letak tiap ruas | dilihat |
| Garis kedap air digambar di atas adukan miring | lapisannya keinjak dan kegores waktu menanam | di atas plat, di bawah adukan, naik di balik plester pelindung | dilihat |
| Tabel penuh singkatan | harus buka lembar lain buat baca | kepala kolom ditulis lengkap, singkatan dijelasin di lembar itu juga | dilihat |

## Dua nilai

Nabil menilai gambar dari dua sisi: **gampang dipahami** dan **cocok teknis**. Tiap lembar dapat dua-duanya, masing-masing lima pertanyaan bernilai 0 sampai 2. Di bawah 8, atau ada satu nol, lembarnya tidak keluar.

```bash
python3 scripts/periksa.py pertanyaan     # sepuluh pertanyaannya
python3 scripts/nilai.py sidik AR-0201    # sidik gambarnya, dijalankan dari folder gambar proyek
python3 scripts/nilai.py catat keluar/nilai_denah.json
python3 scripts/nilai.py rekap            # yang belum dinilai, berubah sesudah dinilai, dan belum lolos
```

Satu berkas nilai satu penilai, supaya beberapa penilai bisa jalan bersamaan. Yang menggabungkan cuma pengaturnya, lewat `catat`.

- Dinilai **sesudah gambarnya dilihat**, bukan dari ingatan waktu menggambar. Gambar berubah sedikit pun, nilainya hangus.
- Yang menilai **bukan yang menggambar**. Buka sesi atau agen terpisah, kasih PNG atau PDF-nya, sepuluh pertanyaan, dan checklist. Jangan kasih ceritanya. Yang menggambar sudah tahu maksudnya, jadi tidak bisa melihat yang tidak jelas.
- Cara menilainya: lihat utuh 5 detik, tulis apa yang kebaca. Terus pura-pura jadi tukang yang mau mengerjakan satu bagian: tandai tiap kali harus menebak. Terakhir jejerkan ke lembar contoh.
- Alasannya ditulis di kolom `alasan`, termasuk kenapa ada yang tidak penuh. Nilai penuh semua di lembar pertama hampir pasti bohong.
- Tiap angka di bawah 2 punya sebabnya di kolom `salah`: di mana, apa, dan harusnya bagaimana. Yang bikin tukang salah pasang atau harus bertanya ditandai `wajib`. Selama ada yang wajib, lembarnya belum lolos walau angkanya cukup.
- Yang sudah diputuskan PA atau pengatur bukan salah gambar. Penilai membaca daftar putusannya sesudah melihat gambarnya, bukan sebelumnya.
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
