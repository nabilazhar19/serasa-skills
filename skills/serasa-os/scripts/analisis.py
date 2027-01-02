#!/usr/bin/env python3
"""analisis.py: lembar kerja analisis wajib. Tiap barisnya satu benda nyata di proyek ini, pertanyaannya, dan jawabannya.

  analisis.py <folder _serasa> --tahap 2              susun atau perbarui lembar kerja tahap 2, cetak yang belum beres
  analisis.py <folder> --tahap 2 --semua              termasuk yang sudah beres
  analisis.py <folder> --isi jawaban.json --oleh nama isi jawaban, langsung diperiksa. Bentuknya di --contoh
  analisis.py <folder> --dibaca jawaban.json --oleh nama    pembaca kedua buat baris berisiko: {"S2 K1-L000-F4": "yang dihitung ulang dan hasilnya"}
  analisis.py <folder> --kabar "kolom K3 sudah dicor" --oleh Rani    kabar lapangan atau perubahan: tiap disiplin wajib menjawab akibatnya
  analisis.py <folder> --potong x=640                 gambar potongan model di letak itu (cm), buat dilihat
  analisis.py --cara S3 | --contoh | --dokumen        cara satu analisis | bentuk jawaban | cetak references/analisis-wajib.md

Kenapa ada: temuan paling mahal di Andara House (dinding tanpa penahan di atas delapan bukaan, kode kembar antar disiplin, besi yang tidak bisa
dimasukkan ke lubangnya, pipa buntu) ketahuan karena ada yang mikir, bukan karena ada aturannya. Skrip ini yang memilih bendanya dan menagih
jawabannya, jadi mikirnya tidak bergantung pada model atau effort yang dipakai. tahapan.py menolak menutup tahap selama ada baris kosong, basi, atau
temuannya belum dibereskan.
"""
import argparse, array, ast, base64, collections, datetime, hashlib, json, math, operator, os, re, shutil, subprocess, sys

BETON = ("plat", "balok", "sloof", "kolom", "pondasi", "ring", "latei", "tangga beton")
PIKUL = ("balok", "ring", "sloof", "latei")
BUKAAN = re.compile(r"^(P|J|JP|BV|G)\d")
TANGKI = re.compile(r"toren|tandon|tangki|septi[ck]|\bgwt\b|^PB-(TO|GWT|BIO)", re.I)
POMPA = re.compile(r"pompa|\bpump|^PB-PMP", re.I)
BAK = re.compile(r"^PB-BK(-|$)|bak ?kontrol|manhole", re.I)
TEBAL_BAK, SISA_BAK = 7.5, 2   # dinding bak kontrol dan sisa paling kecil di kiri kanan pipa, cm
VENT_JAUH, VENT_ATAP, VENT_BUKAAN = 305, 213, 91   # cm: 10 kaki, 7 kaki, 3 kaki dari UPC 906
LISTRIK_BESAR = re.compile(r"pompa|\bpump|^PB-PMP|^SN-WH|water ?heater|^E-AC|air ?cond|kompor|oven|charger", re.I)
TANAMAN = re.compile(r"planter|tanam|^ST-PT", re.I)

# ---------------------------------------------------------------- definisi
# (id, tahap, judul, kapan jadi penting, cara, pernah kejadian, opsi)
#   opsi: hitung = wajib ada hitungan yang bisa dihitung ulang · lihat = wajib ada gambar potongan · kedua = wajib dibaca orang atau sesi kedua · baru = wajib menulis hal yang belum ada aturannya
ANALISIS = [
 ("A1", 1, "Penahan dinding di atas bukaan", "bukaan 90 cm atau lebih yang sisi atasnya tidak langsung ketemu balok atau plat", [
  "Lihat potongan tegak di tengah bukaannya.", "Ukur dinding dari atas kusen sampai bawah balok. Hitung beratnya per meter = tebal x tinggi x berat jenis (hebel 600, bata 1700, plester 2100 kg/m3).",
  "Pilih penahannya: baloknya diturunkan, janggutan beton digantung ke balok, atau latei yang duduk minimal 150 mm di dua sisi. Bukaan yang rapat ke kolom biasanya tidak punya dudukan, jadi pakai janggutan.",
  "Cek kusen tidak ikut memikul: sisakan celah isi di atasnya.", "Modelkan, lalu catat di gambar kusen dan gambar struktur."],
  "delapan bukaan di Andara tidak punya apa pun di antara kusen dan baloknya", dict(hitung=1)),
 ("A2", 1, "Landai atap dan penutupnya", "bidang atap yang miringnya di bawah 15 derajat", [
  "Baca miringnya dari model: turun dibagi jarak mendatar.", "Buka panduan pabrik penutupnya, tulis landai minimalnya beserta alamat halamannya.", "Kurang landai berarti ganti penutup (membran bakar atau tempel) atau tegakkan atapnya. Jangan tambah lem.",
  "Ikuti airnya sampai talang dan pipa turun, termasuk waktu lubangnya mampet."], "atap 7 derajat sempat memakai sirap bitumen yang butuh 9,5 derajat", {}),
 ("A3", 1, "Ujung yang menggantung", "plat, atap, atau kanopi menjorok lebih dari 90 cm dari tumpuan terakhirnya", [
  "Sebut tumpuannya dan panjang yang menggantung (L).", "Beban per meter q = berat sendiri + hidup (dak 1, atap 0,2 sampai 1 kN/m2) x jarak antar rusuk.", "Momen = q x L^2 / 2. Beton: besi atas sampai masuk L di belakang tumpuan. Baja: tegangan = M / W, batasnya 160 MPa.",
  "Lendutan ujung = q x L^4 / (8 x E x I), batasnya L/180.", "Cek yang menarik ke belakang: siapa yang menahan supaya tidak menjungkit."], "atap depan menggantung tanpa batang yang menahannya, ketahuan waktu dihitung", dict(hitung=1, kedua=1)),
 ("A4", 1, "Alat cocok dengan gambar pabrik", "tiap tipe sanitair, tangki, pompa, AC, dan alat dapur", [
  "Buka gambar teknis pabriknya, simpan alamat atau berkasnya.", "Tulis tiga angka: ukuran badan, jarak titik pipa dari dinding JADI, dan ruang buat memasang dan merawatnya.", "Ukur yang sama di model. Beda lebih dari 10 mm berarti modelnya diperbaiki.",
  "Kalau pipanya sudah terpasang di lapangan, alatnya yang dicarikan tipe lain.", "Unit dalam AC: depannya bebas. Tidak di dalam lemari atau rak, dan tidak di balik kisi. Ruang samping dan atasnya ikut pabrik. Diputuskan waktu desain, sebelum lemarinya digambar."], "lubang kloset di model 387 mm dari dinding, tipenya butuh 470", dict(hitung=1)),
 ("A5", 1, "Jendela rendah dan tepi jatuh", "jendela yang sisi bawahnya kurang dari 80 cm dari lantai", [
  "Ukur dari lantai jadi: sisi bawah kaca, dan sisi bawah bagian yang bisa dibuka. Rak, dipan, atau meja rendah di depannya ikut dihitung, karena anak naik dari situ.", "Lihat di luarnya turun berapa: tanah, dak, bak tanaman, atau void.", "Kaca yang mulai kurang dari 80 cm dari lantai pakai tempered atau laminasi.",
  "Di lantai atas, bagian bukanya dibatasi 10 cm pakai kunci, dinaikkan, atau dipagar. Yang mana, itu keputusan PA karena mengubah cara jendelanya dipakai.", "Sekalian cek void, tangga, dan atap yang bisa dinaiki: pagarnya minimal 100 cm, celahnya kurang dari 10 cm, dan tidak ada pijakan di depannya."], "jendela geser kamar anak di lantai dua mulai 55 cm dari lantai, di depannya ada rak 40 cm", {}),
 ("A6", 1, "Daun yang digantung dan daun jungkit", "pintu geser, pintu lipat, gerbang, dan jendela yang lebih lebar dari 1,8 m", [
  "Tulis berat satu daun: luas kaca (m2) x tebal (mm) x 2,5 kg, ditambah rangkanya.", "Sebut jalan bebannya satu per satu: daun, roda, rel, rangka, gantungan, pelat, baut, beton. Tiap sambungan ditulis caranya. Baja ke aluminium pakai pelat dan baut, tidak bisa dilas.", "Dua batang yang sejajar saling disambung di tiap gantungan. Yang dipegang gantungan dan yang disekrup ke rel sering bukan batang yang sama.",
  "Kapasitas roda, troli, dan engsel dibandingkan dengan beban di titik itu, bukan berat daun dibagi rata. Sisihkan 1,3 kali.", "Daun yang buka ke atas atau ke bawah punya penahan: friction stay atau hak angin. Sudut bukanya ditulis."], "rel atas pintu lipat disekrup ke batang yang tidak disambung ke gantungannya, dan delapan tipe jendela jungkit tidak punya penahan waktu dibuka", dict(hitung=1)),
 ("A7", 1, "Bahan di model punya kode dan baris RAB", "selalu, satu baris tiap bahan di muka dinding, lantai, dan plafon yang luasnya lebih dari 1 m2", [
   "Sebut kode finishing bahan ini dan lembar tempat kodenya digambar. Satu bahan satu kode.", "Warna polos juga dijawab: cat, acian, atau memang belum dikasih bahan.", "Dianggap perabot? Tunjuk badannya di model. Warna di muka dinding yang tidak punya badan itu lapisan dinding, bukan perabot.",
   "Hitung selisihnya: luas di model dikurangi luas di baris RAB-nya. Beda lebih dari 10 persen harus ketemu sebabnya.", "Yang belum ada di gambar ditambahkan: kode, tebal, cara nempel, tepi atas, dan pertemuannya dengan plint dan kusen."],
  "lapisan kayu setinggi 500 mm di empat ruang lantai dua ada di model dan sudah dihitung di RAB, tapi tidak ada di satu lembar pun karena bahannya dikira warna perabot", dict(hitung=1)),
 ("S1", 2, "Jejak beban sampai tanah", "tandon, bak tanaman, tangga, dan kolom yang berdiri di balok", [
  "Hitung beratnya: air 1000, tanah basah 1800, beton 2400 kg/m3.", "Sebut urutan yang memikul: plat atau balok, lalu kolom, lalu pondasi, dengan kodenya.", "Buka struktur.json. Beban titik ditulis [nomor simpul, kN], beban dinding [nomor batang, tinggi m, panjang m]. Bebannya harus ada di situ dengan angka yang sama.", "Tidak ada atau beda jauh: masukkan, jalankan rangka_beton.py dan tulangan.cjs lagi."],
  "beban tandon dan bak tanaman sempat tidak ikut dihitung", dict(hitung=1, kedua=1)),
 ("S2", 2, "Hitungan tangan elemen terberat", "selalu, dan diulang tiap struktur berubah", [
  "Jangan buka hasil mesin dulu. Hitung dengan cara sendiri.", "Kolom: N = luas yang dipikul x jumlah lantai x q. Rumah dua lantai q total sekitar 10 sampai 12 kN/m2 per lantai, sudah termasuk dinding.", "Balok: M = q x L^2 / 8 kalau ujungnya bebas berputar, q x L^2 / 10 kalau menerus. Balok pinggir ditambah berat dinding di atasnya.",
  "Plat: M = q x Lx^2 / 10 per meter lebar. Besi perlu = M x 10^6 / (0,9 x fy x 0,9 x d) mm2 per meter.", "Tiang: beban kolom dibagi jumlah tiang, bandingkan dengan daya dukung dari sondir.", "Baru buka hasil mesin di tulangan.json, isinya besi dan rasio tiap tipe. Belum ada: jalankan node tulangan.cjs <folder _serasa> dulu, karena struktur.json cuma masukannya.", "Beda lebih dari 20 persen harus ketemu sebabnya, bukan dimaklumi. Ukuran penampang di struktur.json juga dicocokkan ke bendanya di model."],
  "hitungan lama lolos karena bebannya kurang, bukan karena strukturnya kuat", dict(hitung=1, kedua=1)),
 ("S3", 2, "Beton baru ketemu beton lama", "ada bagian yang sudah dicor atau rumah lama yang disambung", [
  "Tandai dulu mana yang sudah jadi. Ukuran dan besinya dari lapangan, bukan dari gambar.", "Stek lama: ada berapa batang, diameternya, panjang nongolnya. Panjang lewatannya dari tulangan.json, kira-kira 40 sampai 50 x diameter buat fy 400.", "Tidak ada stek: lubang bor + lem. Dalamnya mulai dari 16 x diameter, lalu dicek ke panduan lemnya karena jarak ke tepi beton ikut menentukan. Selimutnya minimal 30 mm + 0,06 x dalam lubang, atau 30 mm + 0,02 x dalam kalau bornya pakai penuntun lurus (besi di bawah D25, ETA-17/1056).", "Besi yang dilem dihitung sekuat lemnya di dalam segitu, bukan sampai leleh. Kaki sengkang D10 yang masuk 150 mm cuma dapat 4 sampai 6 kN, padahal hitungan biasa menganggapnya 23,6 kN. Geser dan sambungannya dihitung ulang pakai angka lem.", "Semua muka beton lama yang ketemu beton baru dikasarkan 6 mm, kolom juga, bukan cuma sloof.",
  "Gambar letak besi lama, lalu cek lubang barunya tidak kena. Besi lama tidak boleh dipotong.", "Cek bisa dikerjakan: ruang buat mesin bor kira-kira 350 mm + panjang mata bor, dan ruang gerak besinya minimal sepanjang yang harus masuk.", "Tulis urutannya: gali, cari besi lama, bor, bersihkan, lem, tunggu keras, rakit, bekisting, cor."],
  "sengkang U buat pembungkus sloof digambar rapi, padahal kakinya tidak bisa masuk karena ruang geraknya cuma 90 mm, dan hitungannya menganggap kaki yang cuma masuk 150 mm itu leleh penuh", dict(hitung=1, kedua=1)),
 ("S4", 2, "Urutan cor dan bekisting", "tiap lantai yang dicor, dan tiap dua balok yang jaraknya di bawah 200 mm", [
  "Sebut yang dicor bareng dan letak sambungan cornya (di sepertiga tengah bentang, bukan di tumpuan).", "Daftar yang harus tertanam sebelum cor: selongsong pipa, stek, angkur kusen, pipa kabel, dan kotak lampu. Tiap benda bernomor di lembar struktur elemen itu, bukan cuma di lembar listrik atau pipanya.", "Cek papan bekisting dan penggetar bisa masuk. Celah di bawah 200 mm: gabung jadi satu balok.", "Beton di atas plat yang sudah jadi (undakan, talang, dudukan kaca) ditulis kapan dicornya."],
  "dua balok berjarak 150 mm yang bekistingnya tidak bisa dibuka", {}),
 ("M1", 3, "Jejak air tiap alat", "tiap kloset, wastafel, sink, shower, mesin cuci, dan saringan lantai", [
  "Mulai dari alatnya. Sebut tiap ruas pipa sampai keluar persil, dengan kodenya.", "Miring: panjang mendatar x 2 persen (1 persen paling sedikit). Bandingkan dengan beda tinggi kedua ujungnya di model.", "Cek diameternya tidak mengecil ke hilir dan belokannya bisa dirojok.", "Vent: tiap kloset dan rangkaian panjang punya udara.", "Muka saringan lantai, taman, dan atap rata atau di bawah permukaan di sekelilingnya, dan di bawah ambang pintu terdekat.", "Berhenti di tengah atau naik ke hilir = temuan."],
  "satu cabang pipa kotor 1,16 m tidak ke mana-mana, buangan AC satu kamar menanjak, dan saringan taman 100 mm di atas tanah sehingga airnya baru masuk waktu sudah setinggi ambang pintu dapur", dict(hitung=1)),
 ("M2", 3, "Pipa muat di tempatnya", "pipa tegak dan pipa tanam Ø50 atau lebih", [
  "Sebut tempatnya: saf, dinding, kolom palsu, atau luar.", "Di dinding: tebal hebel - diameter luar - 2 x 20 mm penutup harus lebih dari nol. Hebel 100 cuma muat sampai pipa 2 inci.", "Pipa tidak boleh di dalam kolom beton dan tidak di luar dinding perimeter.", "Saf punya pintu periksa."],
  "pipa hujan 3 inci digambar di dalam dinding 150 yang hebelnya cuma 100", dict(hitung=1)),
 ("M3", 3, "Tangki di dalam tanah", "tangki, septic tank, atau bak yang sebagian besar badannya di bawah tanah", [
  "Pastikan serinya memang buat ditanam. Seri atas tanah penyok ditekan tanah.", "Daya apung waktu kosong dan air tanah penuh = volume x 1000 kg. Lawannya: berat tangki + beton pengikat + tanah di atasnya. Sisihkan 1,2 kali.", "Jarak ke pondasi dan sloof minimal selebar galian yang aman. Resapan septic tank ke sumur air bersih 10 m, ke bangunan 1,5 m, ke resapan air hujan 5 m (angka SNI 2398:2017 menurut detik.com, dokumen aslinya belum dibaca). Kurang dari itu ditanyakan ke PA.", "Lubang periksanya tidak di jalur roda, atau tutupnya kelas kendaraan.", "Kalau sudah tertanam, catat letak aslinya."],
  "tangki air hujan di RAB ternyata seri atas tanah", dict(hitung=1)),
 ("M4", 3, "Daya listrik barengan", "selalu", [
  "Pakai watt MASUK dari pelat nama alat, bukan watt keluaran motornya.", "Jumlahkan yang wajar menyala bersamaan, bagi 0,85 jadi VA.", "Bandingkan dengan daya PLN yang direncanakan. Lewat 80 persen berarti ditawarkan naik daya ke PA.", "Pompa, pemanas air, dan AC punya grup sendiri.", "Semua stop kontak biasa, alat dekat air, dan lampu kamar mandi lewat ELCB 30 mA. Lampu dan stop kontak beda ELCB, supaya satu bocor rumahnya tidak gelap semua."],
  "pompa ditulis 125 W, padahal watt masuknya 330, dan 20 stop kontak kamar tidak lewat ELCB", dict(hitung=1)),
 ("M5", 3, "Alat yang harus bisa dibuka", "alat, katup, atau sambungan yang ketutup plafon, dinding, atau meja", [
  "Daftar yang ketutup: stop kran, pompa, kotak sambung, exhaust, unit AC, filter, sambungan pemanas air.", "Tiap satu disebut lubang kontrolnya: letak, ukuran bersih, dan bahannya.", "Bayangkan tangan orang yang mengganti alatnya. Minimal 450 x 450 mm buat orang, 300 x 300 buat tangan.", "Alat di luar rumah: tukang servisnya naik lewat mana, berdiri di mana, dan tidak menginjak lembar atap."],
  "saf air tidak punya pintu periksa, dan tiga unit luar AC di atas skylight tidak punya tempat berdiri", {}),
 ("M6", 3, "Tangki yang diisi sendiri", "toren, tangki campuran, tangki hujan, dan bak yang diisi pompa atau pipa otomatis", [
  "Sebut ujung pipa isinya dan apa yang menghentikannya: pelampung, atau sakelar tinggi air ke pompanya.", "Pompa otomatis baru mati kalau pipanya tertutup. Ujung pipa terbuka berarti pompanya jalan terus.", "Peluap ada, minimal satu ukuran di atas pipa isi, dan airnya jatuh ke saringan lantai, bukan ke ruang.", "Ujung pipa isi di atas lubang peluap, supaya air tangki tidak tersedot balik ke air bersih.", "Tangki punya merek, tipe, dan isi liter, sama di denah, isometri, dan daftar bahan."],
  "tangki campuran pupuk di atap diisi pompa otomatis tanpa pelampung dan tanpa peluap, jadi pompanya jalan terus sampai toren habis", {}),
 ("M7", 3, "Pipa di dalam rongga bak kontrol", "bak kontrol yang pipanya kena tebal dinding bak, atau yang tidak dilewati pipa", [
  "Hitung rongganya: lebar luar bak dikurangi dua tebal dindingnya.", "Tiap pipa masuk dan keluar harus jatuh di rongga itu, sisa minimal 20 mm di kiri dan kanan pipa.", "Yang digeser yang belum tertanam. Kalau pipanya sudah ada, baknya yang pindah.", "Letak bak diukur dari as, dan letak tiap lubangnya diukur dari tepi bak, karena bak dicetak di luar galian."],
  "dua dari empat bak kontrol digambar dengan pipa menembus tebal dindingnya, karena letak bak disalin dari kotak pengganti", dict(hitung=1)),
 ("M8", 3, "Ujung vent jauh dari orang", "ujung vent yang dekat lantai atap yang dipakai orang, pintu, atau jendela", [
  "Ukur jarak mendatar dari ujung vent ke tepi lantai atap yang dipakai orang, pintu, jendela, dan ambilan udara.", "Kurang dari 3.050 mm: naikkan sampai 2.150 mm di atas lantai itu, atau 920 mm di atas bukaannya, atau geser ujungnya. Ini angka UPC 906; pasal yang sama di SNI 8153 belum dibaca.", "Menggeser ujung di bidang atap yang sama lebih dulu dicoba, karena tidak mengubah tampilan."],
  "ujung vent digambar 2,25 m dari tepi rooftop yang dipakai duduk, cuma 96 cm di atas lantainya", dict(hitung=1)),
 ("B1", 4, "Pasangan yang mesin tidak bisa putuskan", "tiap benda yang bukan padat atau tanpa kode, karena tidak ikut dicek mesin", [
  "Lihat pasangannya di potongan.", "Putuskan: tembus, menempel, atau cuma kotak batasnya yang bertumpuk.", "Bentrok diselesaikan ikut urutan prioritas: arsitektur, struktur, MEP. Yang di bawah yang mengalah."], "97 benda arsitektur tidak ikut dicek karena tidak padat", dict(lihat=1)),
 ("B2", 4, "Pipa menembus balok, plat, atau kolom", "tiap pipa yang kotaknya kena beton", [
  "Kolom: tidak boleh. Pindahkan pipanya.", "Balok, batas kerja Serasa: lubang paling besar sepertiga tinggi balok, letaknya di sepertiga tengah tinggi, dan minimal setinggi balok jauhnya dari muka tumpuan. Lewat dari itu, geser di penampang sisa dihitung atau pipanya pindah.", "Plat: selongsong dipasang sebelum cor, besi yang kepotong diganti di kiri kanannya.", "Beton yang sudah dicor: lubang baru dibor core, jangan dibobok."],
  "pipa hujan memotong balok tanpa selongsong", dict(kedua=1)),
 ("B3", 4, "Pipa rendah lawan plafon dan lampu", "pipa dan saluran mendatar paling rendah di tiap lantai", [
  "Ambil tinggi plafon ruangnya, tambah tebal rangkanya.", "Sisa = bawah pipa - (muka plafon + rangka). Pipa buangan dihitung di ujung hilirnya karena miring.", "Kurang dari nol: rangka dipotong di sekitar pipa kalau cuma beberapa sentimeter, kalau lebih pipanya pindah.", "Cek badan lampu tanam dan unit AC di bawah pipanya. Lampu tanam butuh 60 sampai 100 mm."],
  "13 ruas pipa ternyata menyelip di tebal rangka plafon", dict(hitung=1)),
 ("B4", 4, "Satu kode satu benda", "kode pendek yang sama dipakai dua jenis benda", [
  "Bayangkan mandor bilang kode itu lewat telepon. Kalau bisa ketuker, ganti salah satu.", "Yang diganti yang lebih jarang disebut. Tambahkan ke tabel singkatan.", "Ganti di sumber datanya, lalu gambar ulang semua lembar yang memakainya."], "P1 dipakai buat pintu dan pile cap", {}),
 ("B5", 4, "Titik listrik, AC, dan saklar lawan bukaan", "titik yang letaknya kena kusen, kaca, gorden, atau bukaan pintu", [
  "Lihat dari dalam ruang: titiknya di dinding atau di kusen.", "Saklar di sisi kunci pintu, bukan sisi engsel.", "Unit AC tidak di atas kusen yang tidak menyisakan 150 mm, dan tidak meniup langsung ke tempat tidur."], "tiga titik lampu letaknya pas di bidang bukaan pintu dan gerbang", {}),
 ("B6", 4, "Bisa dibawa masuk, dipasang, dan dirawat", "kusen lebih lebar dari 2,4 m, tangki, tandon, dan unit luar AC", [
  "Jalan masuknya: gerbang, lorong, tangga. Bandingkan ukurannya.", "Kapan masuknya: sebelum atau sesudah dinding dan atap.", "Sesudah terpasang: orang bisa berdiri di mana buat merawatnya, dan airnya ke mana kalau bocor."], "unit AC ditaruh di dalam lemari, ruang sampingnya kurang dari yang diminta pabrik", dict(hitung=1)),
 ("B7", 4, "Angkur dan sekrup lawan besi", "kusen yang nempel ke kolom, dan semua yang digantung atau dibaut ke beton", [
  "Tulis letak besinya dari dua muka beton: selimut + sengkang + setengah besi utama. Kolom kecil biasanya 53 sampai 57 mm.", "Tulis letak lubang bor dari muka yang sama, dan dalamnya. Jarak as ke as minimal setengah besi + setengah bor + 5 mm. Kurang dari itu lubangnya digeser ke tengah dua besi.", "Jarak ke tepi beton minimal sepanjang plugnya, S8 berarti 40 mm. Di hebel minimal 50 mm dari tepi.",
  "Di bawah balok dan plat: bor lebih dalam dari selimut berarti harus jatuh di antara dua besi.", "Kepala sekrup jatuh di dalam profil kusen, bukan di celah sealant.", "Satu lubang yang salah dicek di semua tipe yang caranya sama."], "sekrup kusen di tujuh sisi kolom segaris dengan besi pojoknya, dan baut gantungan pintu geser mentok besi utama balok", dict(hitung=1)),
 ("K1", 1, "Keliling bebas arsitektur", "selalu: tangga, ruang basah, bukaan terbesar, dan fasad", None, "", dict(lihat=1, baru=1)),
 ("K2", 2, "Keliling bebas struktur", "selalu: pondasi terberat, tangga, ujung yang menggantung, dan pertemuan balok paling ramai", None, "", dict(lihat=1, baru=1)),
 ("K3", 3, "Keliling bebas MEP", "selalu: ruang basah, tangki, dan tempat pipa paling ramai", None, "", dict(lihat=1, baru=1)),
 ("K4", 4, "Keliling bebas gabungan", "selalu: titik yang paling banyak disiplinnya", None, "", dict(lihat=1, baru=1, kedua=1)),
]
KELILING = ["Lihat gambar potongannya, perbesar bagian yang ramai.", "Pilih lima benda yang kepotong. Tiap benda dijawab: bahannya apa, ukurannya berapa, nempel ke mana, dipasang sesudah apa, dan airnya lari ke mana.",
  "Bayangkan jadi tukang yang datang besok pagi. Apa yang bikin dia berhenti dan bertanya?", "Tulis minimal satu hal yang janggal dan belum ada aturannya di logika-konstruksi.md. Kalau benar tidak ada, tulis apa saja yang sudah dicek sampai yakin.",
  "Hal baru yang berlaku di proyek lain langsung masuk aturan: yang bisa diukur ke cek_logika.cjs atau periksa.py, yang cuma bisa dilihat ke tabel di logika-konstruksi.md."]
DEF = {a[0]: dict(id=a[0], tahap=a[1], judul=a[2], kapan=a[3], cara=a[4] or KELILING, pernah=a[5], **{k: bool(a[6].get(k)) for k in ("hitung", "lihat", "kedua", "baru")}) for a in ANALISIS}
BUTIR = {1: "1.17", 2: "2.14", 3: "3.11", 4: "4.5"}   # butir otomatis di tahapan.py

# ---------------------------------------------------------------- data
def rd(d, n):
    try: return json.load(open(os.path.join(d, n), encoding="utf-8"))
    except (OSError, ValueError): return None


class Data:
    def __init__(s, d):
        s.d = d; s.E = [e for e in rd(d, "viewport/elemen.json") or [] if e and e.get("b")]; s.st = rd(d, "struktur.json") or {}; s.tl = rd(d, "tulangan.json") or {}
        s.qa = (rd(d, "project.json") or {}).get("qa") or {}; s.punya = (rd(d, "tahapan.json") or {}).get("punya") or []; s.kartu = rd(d, "kartu.json") or {}
        s.fase = {e.get("kode"): e.get("fase") for e in (rd(d, "model_elements.json") or {}).get("elements") or [] if e.get("fase")}
        s.nama = [n for n in (rd(d, "ruang.json") or {}).get("nama") or [] if len(n) >= 4]; s.c = collections.defaultdict(list)
        for e in s.E: e.setdefault("c", ""); s.c[e["c"]].append(e)
        s.Z = []
        for c in ("plat", "lantai"):   # plat beton dulu. Lantai jadi sering satu grup besar yang kotaknya ikut undakan dan bibir, jadi cuma buat lantai yang tidak punya plat
            L = collections.Counter()
            for e in s.c[c]: L[round(e["b"][5])] += luas(e["b"])
            for z, a in L.most_common():   # satu lantai = kelompok level yang luasnya paling besar dalam radius 1,2 m
                if a > 8e4 and all(abs(z - q) > 120 for q in s.Z): s.Z.append(z)
        s.Z = sorted(s.Z) or [0]

    def lt(s, z): return max([i for i, q in enumerate(s.Z) if z > q - 60] or [0])
    def ruang(s, x, y, z):
        n = [q for q in s.nama if len(q) < 4 or q[3] == s.lt(z)]; q = min(n, key=lambda q: math.hypot(q[1] - x, q[2] - y), default=None)
        return q[0] if q and math.hypot(q[1] - x, q[2] - y) < 350 else ""


def luas(b): return max(0, b[3] - b[0]) * max(0, b[4] - b[1])
def tgh(b): return (b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2
def kena(a, b, s=0): return a[0] < b[3] + s and b[0] < a[3] + s and a[1] < b[4] + s and b[1] < a[4] + s
def kode(e): return str(e.get("k") or e.get("n") or "?").split(" · ")[0]
def tipe(e): return str(e.get("t") or "")
def cocok(rx, e): return any(rx.search(str(e.get(k) or "")) for k in ("t", "k", "n"))
def cap(x): return hashlib.md5(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]
def m(v): return ("%.2f" % (v / 100)).replace(".", ",")
def letak(D, b): x, y, z = tgh(b); r = D.ruang(x, y, b[2]); return "%sx %d, y %d, z %s sampai %s m (lantai %d)" % (r + ", " if r else "", x, y, m(b[2]), m(b[5]), D.lt(b[2]) + 1)
def baris(a, benda, letak, tanya, isi, **k): return dict(id="%s %s" % (a, benda), analisis=a, benda=benda, letak=letak, tanya=tanya, sidik=cap([isi, tanya]), **k)
def kotak(L): return [[round(v) for v in e["b"]] for e in L]
def praktis(e): return bool(re.match(r"^K-?K[PK]", tipe(e)))   # kolom praktis dan kaki kolom, bukan kolom struktur
def jarak(a, b): return math.hypot(max(b[0] - a[3], 0, a[0] - b[3]), max(b[1] - a[4], 0, a[1] - b[4]))


# ---------------------------------------------------------------- pemilih benda: satu fungsi per analisis
def puncak(D, e):
    """atas susunan kusen yang bertumpuk. Boven di atas jendela juga bukaan, jadi dinding yang tersisa dihitung dari atasnya"""
    b = list(e["b"])
    while True:
        n = [k["b"][5] for k in D.c["kusen"] if k is not e and BUKAAN.match(tipe(k)) and kena(k["b"], b, 3) and b[2] + 20 < k["b"][2] < b[5] + 15 and k["b"][5] > b[5] + 5]
        if not n: return b[5]
        b[5] = max(n)


def c_a1(D):
    K = [e for c in ("balok", "ring", "latei", "plat") for e in D.c[c]]; G = {}; lebar = lambda b: max(b[3] - b[0], b[4] - b[1])
    for e in D.c["kusen"]:
        b = e["b"]; w = max(b[3] - b[0], b[4] - b[1])
        if not BUKAAN.match(tipe(e)) or w < 90 or b[5] - b[2] < 40: continue
        a = puncak(D, e)
        if any(k is not e and BUKAAN.match(tipe(k)) and lebar(k["b"]) >= 90 and k["b"][2] < b[2] - 20 and kena(k["b"], b, 3) and puncak(D, k) == a for k in D.c["kusen"]): continue   # boven ikut baris jendela di bawahnya
        q = 0 if b[3] - b[0] > b[4] - b[1] else 1; pas = lambda k: min(k["b"][q + 3], b[q + 3]) - max(k["b"][q], b[q]) > .8 * w
        A = sorted([k for k in K if kena(k["b"], b, 3) and k["b"][2] > a - 15 and pas(k)], key=lambda k: k["b"][2]); c = A[0]["b"][2] - a if A else None
        if c is not None and c <= 8: continue
        G.setdefault((tipe(e), None if c is None else round(c / 5)), []).append((e, A[0] if A else None, c, a))
    for (t, _), L in sorted(G.items(), key=str):
        e, k, c, a = L[0]; b = e["b"]
        yield baris("A1", "+".join(kode(x[0]) for x in L[:6]), letak(D, b), "Bukaan %s lebar %s m. %s Siapa yang menahan dinding di atasnya?" % (t, m(max(b[3] - b[0], b[4] - b[1])), "%s terdekat %s, %d cm di atas %s." % ("Plat" if k["c"] == "plat" else "Balok", kode(k), c, "boven-nya" if a > b[5] + 5 else "kusen") if k else "Tidak ada balok atau plat yang pas di atasnya."), kotak(x[0] for x in L))


def c_a2(D):
    G = collections.defaultdict(list)
    for e, der in miring(D):
        if .4 < der < 15: G[(tipe(e) or kode(e), round(der))].append(e)
    for (t, r), L in sorted(G.items()): yield baris("A2", "%s %d derajat" % (t, r), letak(D, L[0]["b"]), "Bidang %s miringnya %d derajat. Penutup apa yang boleh dipakai selandai itu menurut pabriknya, dan airnya lari ke mana?" % (t, r), kotak(L))


def selubung(P):
    """garis keliling luar (cembung) dari sekumpulan titik"""
    P = sorted(set(P))
    def sisi(Q):
        o = []
        for p in Q:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (p[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (p[0] - o[-2][0]) <= 0: o.pop()
            o.append(p)
        return o[:-1]
    return P if len(P) < 3 else sisi(P) + sisi(P[::-1])


def di_luar(p, H):
    """jarak titik ke garis keliling, 0 kalau titiknya di dalam"""
    o, dalam = [], len(H) > 2
    for a, b in zip(H, H[1:] + H[:1]):
        ux, uy = b[0] - a[0], b[1] - a[1]; k = max(0, min(1, ((p[0] - a[0]) * ux + (p[1] - a[1]) * uy) / (ux * ux + uy * uy or 1)))
        if ux * (p[1] - a[1]) - uy * (p[0] - a[0]) < 0: dalam = False
        o.append(math.hypot(a[0] + k * ux - p[0], a[1] + k * uy - p[1]))
    return 0 if dalam else min(o)


def ruas(p, a, b):
    """jarak titik ke ruas garis di denah"""
    ux, uy = b[0] - a[0], b[1] - a[1]; k = max(0, min(1, ((p[0] - a[0]) * ux + (p[1] - a[1]) * uy) / (ux * ux + uy * uy or 1))); return math.hypot(a[0] + k * ux - p[0], a[1] + k * uy - p[1])


def tepi_atap(D, e):
    """(jarak, x, y, z) tepi bebas atap yang paling jauh dari dinding, balok, atau kolom. Bubungan dan lembah bukan tepi bebas, dan rangka atap tidak dihitung tumpuan karena ikut menjorok"""
    G, o = collections.defaultdict(list), None
    for s in segitiga(D, e):
        u, v = [s[1][i] - s[0][i] for i in range(3)], [s[2][i] - s[0][i] for i in range(3)]; n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); q = math.hypot(*n)
        if q > 1 and abs(n[2]) / q > .3: n = [w / q * (1 if n[2] > 0 else -1) for w in n]; G[tuple(round(w, 2) for w in n)].append(s)
    T = {}   # tiap bidang: ruas yang cuma dipakai satu segitiga
    for k, L in G.items():
        r = collections.Counter(tuple(sorted((tuple(round(w) for w in s[i]), tuple(round(w) for w in s[i - 1])))) for s in L for i in range(3)); T[k] = [a for a, c in r.items() if c == 1]
    B = [k["b"] for c in ("kolom", "tiang", *PIKUL) for k in D.c[c]]; W = [(s[i], s[i - 1]) for k in (D.c["dinding"] if G else ()) if kode(k) != kode(e) for s in segitiga(D, k) for i in range(3)]
    for k, L in T.items():
        lain = [r for q, M in T.items() if q != k for r in M]; h = math.hypot(k[0], k[1])
        def lepas(p):   # jarak ke tumpuan, 0 kalau titiknya di bubungan atau lembah
            x, y, z = p
            if any(ruas((x, y), c, d) < 5 and min(c[2], d[2]) - 25 < z < max(c[2], d[2]) + 25 for c, d in lain): return 0, x, y, z
            return min([jarak([x, y, 0, x, y, 0], q) for q in B if q[5] > z - 60 and q[2] < z + 30] + [ruas((x, y), c, d) for c, d in W if max(c[2], d[2]) > z - 60 and min(c[2], d[2]) < z + 30], default=0), x, y, z
        for a, b in L:
            if math.dist(a, b) < 30: continue
            u = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; ikut = abs((b[0] - a[0]) * k[0] + (b[1] - a[1]) * k[1]) / u / h > .7 if h > .02 else None; tengah = lepas([(a[i] + b[i]) / 2 for i in range(3)]); ujung = max(lepas(a), lepas(b))
            n = ujung if ikut else tengah if ikut is False else min(tengah, ujung)   # tepi searah kemiringan = usuk, dilihat ujungnya. Tepi melintang = ujung semua usuk, dilihat tengahnya
            if not o or n[0] > o[0]: o = n
    return o


def c_a3(D):
    for e in D.c["atap"]:
        o = tepi_atap(D, e)
        if o and o[0] > 90: yield baris("A3", kode(e), letak(D, e["b"]), "Tepi atap di (%d, %d), z %s m, jaraknya %s m dari dinding, balok, atau kolom terdekat. Rangkanya kuat menahan itu, dan turunnya berapa mm?" % (o[1], o[2], m(o[3]), m(o[0])), kotak([e]))
    for e in D.c["plat"] + D.c["ring"]:
        b = e["b"]
        if luas(b) < 5e3: continue
        P = [k["b"] for c in ("kolom", "tiang", *PIKUL) for k in D.c[c] if k is not e and kena(k["b"], b, 5) and k["b"][5] > b[2] - 45 and k["b"][2] < b[5]]
        if not P: yield baris("A3", kode(e), letak(D, b), "%s tidak punya balok atau kolom yang ketemu di bawahnya. Dipikul apa?" % kode(e), kotak([e])); continue
        H = selubung([(q[i], q[j]) for q in P for i in (0, 3) for j in (1, 4)]); T = {(round(x), round(y)) for s in segitiga(D, e) for x, y, _ in s} or {(b[i], b[j]) for i in (0, 3) for j in (1, 4)}
        n, x, y = max((di_luar(q, H), *q) for q in T)
        if n > 90: yield baris("A3", kode(e), letak(D, b), "%s menjorok %s m dari garis tumpuan terluarnya, ujungnya di (%d, %d). Rangka atau besinya kuat menahan itu, dan turunnya berapa mm?" % (kode(e), m(n), x, y), kotak([e]))


def c_a4(D):
    G = collections.defaultdict(list)
    for e in D.E:
        if e["c"] == "sanitair" or cocok(TANGKI, e) or cocok(LISTRIK_BESAR, e): G[tipe(e) or kode(e)].append(e)
    for t, L in sorted(G.items()): b = L[0]["b"]; yield baris("A4", t, "%d buah, yang pertama %s" % (len(L), letak(D, b)), "%s di model %d x %d x %d mm. Produknya apa, dan ukuran badan, titik pipa, serta ruang servisnya cocok dengan gambar pabrik?" % (L[0].get("n") or t, *[round((b[i + 3] - b[i]) * 10) for i in range(3)]), kotak(L))


def c_a5(D):
    G = collections.defaultdict(list)
    for e in D.c["kusen"]:
        b = e["b"]; l = D.lt(b[2]); h = b[2] - D.Z[l]
        if re.match(r"^J\d", tipe(e)) and -20 < h < 80 and max(b[3] - b[0], b[4] - b[1]) > 30 and b[5] - b[2] > 40: G[(tipe(e), l)].append((e, h))
    for (t, l), L in sorted(G.items()): e, h = L[0]; yield baris("A5", "%s lantai %d" % (t, l + 1), letak(D, e["b"]), "Jendela %s mulai sekitar %d cm dari plat lantai %d. Dari lantai jadinya, bagian bukanya mulai berapa, di depannya ada pijakan atau tidak, di luarnya turun berapa, dan kacanya apa?" % (t, round(h), l + 1), kotak(x[0] for x in L))


def c_a6(D):
    G = collections.defaultdict(list)
    for e in D.c["kusen"]:
        b = e["b"]; w = max(b[3] - b[0], b[4] - b[1])
        if BUKAAN.match(tipe(e)) and b[5] - b[2] > 40 and (re.match(r"^(JP|G)\d", tipe(e)) and w > 90 or w > 180): G[tipe(e)].append((e, w))
    for t, L in sorted(G.items()): w = max(x[1] for x in L); yield baris("A6", t, "%d buah, yang pertama %s" % (len(L), letak(D, L[0][0]["b"])), "%s lebarnya %d mm. Daunnya digantung, bertumpu di rel bawah, atau jungkit? Berat satu daunnya berapa, dan bebannya lewat apa saja sampai beton?" % (t, w * 10), kotak(x[0] for x in L))


def c_a7(D):
    """satu baris tiap bahan per bagian. Skrip tidak menebak mana yang finishing, justru tebakan itu yang dulu salah"""
    G = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 1e9, -1e9]))
    for c, n, datar in (("dinding", "dinding", 0), ("lantai", "lantai", 1), ("keramik", "lantai", 1), ("plafon", "plafon", 1)):
        for e in D.c[c]:
            for b, (p, q, r) in bahan(D, e):
                u, v = [q[i] - p[i] for i in range(3)], [r[i] - p[i] for i in range(3)]; w = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); a = math.hypot(*w)
                if a < 1 or (abs(w[2]) / a > .7) != bool(datar): continue
                z = p[2], q[2], r[2]; l = D.lt(min(z)); g = G[n, b][l]; g[0] += a / 2e4; g[1] = min(g[1], min(z) - D.Z[l]); g[2] = max(g[2], max(z) - D.Z[l])
    for (n, b), L in sorted(G.items()):
        s = sum(g[0] for g in L.values())
        if s < 1: continue
        yield baris("A7", "%s: %s" % (n, b), "; ".join("lantai %d: %s m2, %d sampai %d cm dari plat" % (l + 1, m(g[0] * 100), round(g[1]), round(g[2])) for l, g in sorted(L.items()) if g[0] > .2), "Bahan %s ada di muka %s, %s m2 di model (dua muka dinding dihitung masing-masing). Kode finishing-nya apa, di lembar mana, dan di RAB berapa m2?" % (b, n, m(s * 100)), [n, b, round(s)])


def berat_isi(e):
    """(berat kg, sebutannya) benda yang namanya menyebut tangki atau toren. Bahannya dari nama: umpak dan plat beton, menara dan seling baja, sisanya tangki berisi air"""
    v, n = e.get("v") or 0, "%s %s" % (tipe(e), e.get("n") or "")
    if re.search(r"umpak|dudukan|\bplat\b|\bbak\b|beton|grout", n, re.I): return v * 2400, "betonnya"
    if re.search(r"menara|rangka|seling|sabuk|baja|besi|siku|kasa", n, re.I): return v * 7850, "bajanya"
    return v * 1000, "isi penuh"


def c_s1(D):
    P = [k for c in ("kolom", "pondasi", "tiang", "sloof") for k in D.c[c]]; G = collections.defaultdict(list)
    for e in D.E:
        b = e["b"]
        if cocok(TANGKI, e) and b[2] > 50:
            kg, apa = berat_isi(e)
            if kg >= 10: yield baris("S1", kode(e), letak(D, b), "%s %s kira-kira %d kg. Dipikul apa sampai tanah, dan bebannya sudah ada di struktur.json?" % (kode(e), apa, kg), kotak([e]))
        elif cocok(TANAMAN, e) and b[2] > 50 and (e.get("v") or 0) > .1: yield baris("S1", kode(e), letak(D, b), "%s kalau tanahnya basah kira-kira %d kg. Dipikul apa sampai tanah, dan bebannya sudah ada di struktur.json?" % (kode(e), e["v"] * 1800), kotak([e]))
    for e in D.c["tangga beton"] + ([] if D.c["tangga beton"] else D.c["tangga"]): yield baris("S1", kode(e), letak(D, e["b"]), "Tangga %s: ujung atas dan bawahnya duduk di balok mana, dan berapa reaksinya?" % kode(e), kotak([e]))
    for e in D.c["kolom"]:
        b = e["b"]; z = b[2]
        if any(k is not e and kena(k["b"], b, 1) and k["b"][2] < z - 5 and k["b"][5] > z - 70 for k in P if k["c"] != "sloof"): continue
        K = [k for k in D.c["balok"] + D.c["ring"] if kena(k["b"], b) and abs(k["b"][5] - z) < 25]
        if K: G[kode(K[0]) if not praktis(e) else ""].append(e)
    if G.get(""): L = G.pop(""); yield baris("S1", "kolom praktis di atas balok", "%d buah: %s" % (len(L), ", ".join(kode(e) for e in L[:10])), "Kolom praktis ini berdiri di balok atau plat. Dinding yang diikatnya setinggi berapa, dan ada yang ternyata memikul atap atau lantai di atasnya?", kotak(L))
    for k, L in sorted(G.items()): yield baris("S1", "kolom di " + k, letak(D, L[0]["b"]), "Kolom %s berdiri di balok %s, bukan di kolom. Beban kolomnya berapa, dan baloknya dihitung dengan beban itu?" % (", ".join(kode(e) for e in L[:6]), k), kotak(L))


def bentang(D, e):
    """jarak bersih terpanjang antar tumpuan balok ini, cm. Tumpuan: kolom, atau balok melintang yang sama atau lebih dalam. Ujung tanpa tumpuan dihitung sampai ujung baloknya"""
    b = e["b"]; q = 0 if b[3] - b[0] > b[4] - b[1] else 1; p, o = b[q], 0; lintang = lambda k: k[q + 3] - k[q] < k[4 - q] - k[1 - q]
    T = [k["b"] for k in D.c["kolom"] if not praktis(k) and k["b"][2] < b[2] and k["b"][5] > b[2] - 10] + [k["b"] for c in PIKUL for k in D.c[c] if k is not e and lintang(k["b"]) and k["b"][2] <= b[2] + 1 and k["b"][5] > b[2]]
    for k in sorted((k for k in T if kena(k, b, 2)), key=lambda k: k[q]): o = max(o, k[q] - p); p = max(p, k[q + 3])
    return max(o, b[q + 3] - p)


def c_s2(D):
    s = D.st; pj = [e for e in D.c["balok"] + D.c["ring"] if e["b"][5] - e["b"][2] > 12]; u = lambda e: max(e["b"][3] - e["b"][0], e["b"][4] - e["b"][1])
    if pj: e = max(pj, key=lambda e: (bentang(D, e), u(e))); b = e["b"]; yield baris("S2", "balok " + kode(e), letak(D, b), "Bentang terpanjang ada di balok %s, %s m bersih antar tumpuan (panjang bendanya %s m), ukuran %d x %d mm. Momen dan besi bawahnya berapa menurut hitungan tangan, dan berapa menurut mesin?" % (kode(e), m(bentang(D, e)), m(u(e)), round(min(b[3] - b[0], b[4] - b[1]) * 10), round((b[5] - b[2]) * 10)), kotak([e]))
    P = sorted(s.get("panel") or [], key=lambda p: -min(p.get("lx") or 0, p.get("ly") or 0))[:1]
    for p in P: yield baris("S2", "plat " + p["n"], "%s x %s m" % (p["lx"], p["ly"]), "Panel plat terbesar %s. Momen per meter dan jarak besinya berapa menurut hitungan tangan, dan berapa menurut mesin?" % p["n"], p)
    K = [e for e in D.c["kolom"] if e["b"][2] < D.Z[0] + 60 and e["b"][5] - e["b"][2] > 150 and not praktis(e)]
    if K:
        def pikul(e):   # luas pikul kasar: titik 50 cm yang paling dekat ke kolom ini
            return n.get(id(e), 0) * .25
        x0, y0, x1, y1 = (f(e["b"][i] for e in K) for f, i in ((min, 0), (min, 1), (max, 3), (max, 4))); n = collections.Counter()
        for i in range(int((x1 - x0) / 50) + 1):
            for j in range(int((y1 - y0) / 50) + 1):
                p = (x0 + i * 50, y0 + j * 50); n[id(min(K, key=lambda e: math.hypot(tgh(e["b"])[0] - p[0], tgh(e["b"])[1] - p[1])))] += 1
        e = max(K, key=pikul); yield baris("S2", "kolom " + kode(e), letak(D, e["b"]), "Kolom %s memikul lantai paling luas, kira-kira %s m2 tiap lantai. Bebannya di kaki berapa menurut hitungan tangan, dan berapa menurut mesin?" % (kode(e), ("%.1f" % pikul(e)).replace(".", ",")), kotak([e]))
    F = [p for p in (s.get("pondasi_el") or {}).values() if p.get("tiang") or p.get("jenis")]
    if F: f = min(F, key=lambda p: (p.get("tiang") or 1) * (p.get("kap") or 1e9)); yield baris("S2", "pondasi " + f["k"], "%s, %s tiang, daya dukung %s kN per tiang" % (f.get("tipe"), f.get("tiang") or "-", f.get("kap") or "belum ada"), "Pondasi paling kecil dayanya, %s. Beban kolom di atasnya berapa menurut hitungan tangan, dan sisanya berapa persen?" % f["k"], f)
    if not (pj or P or K or F): yield baris("S2", "belum ada rangka", "-", "struktur.json belum ada. Jalankan rangka_beton.py dulu, baru hitung tangan.", 0)


def ukuran(e):
    a, b = sorted((e["b"][i + 3] - e["b"][i]) * 10 for i in (0, 1)); return "kaki kolom" if re.match(r"^K-?KK", tipe(e)) else "praktis" if praktis(e) else "%d x %d sampai %d" % (round(a), b // 200 * 200, b // 200 * 200 + 200)


def c_s3(D):
    lama = {k for k, f in D.fase.items() if re.search(r"eksis|lama|jadi", str(f), re.I)}
    if not (lama or {"bangun", "renovasi"} & set(D.punya)): return
    if not lama: yield baris("S3", "tandai yang sudah jadi", "seluruh model", "Proyek ini sudah mulai dibangun, tapi belum ada elemen yang diberi fase eksisting. Bagian mana yang sudah dicor atau terpasang?", 0)
    G = collections.defaultdict(list); T = [e for c in ("pondasi", "sloof") for e in D.c[c]] if not lama else [e for e in D.E if kode(e) in lama and e["c"] in BETON]
    for e in [e for c in ("kolom", "balok", "plat") for e in D.c[c] if kode(e) not in lama]:
        n = [k for k in T if kena(k["b"], e["b"], 2) and k["b"][5] > e["b"][2] - 12 and k["b"][2] < e["b"][5] + 12]
        if n and (lama or e["c"] == "kolom"): G[(e["c"], ukuran(e) if e["c"] == "kolom" else tipe(e))].append((e, n[0]))
    for (c, u), L in sorted(G.items(), key=str): yield baris("S3", "%s %s" % (c, u), "%d buah: %s" % (len(L), ", ".join(kode(e) for e, _ in L[:8])), "%s ini ketemu beton lama (%s). Disambung pakai stek lama atau lubang bor, panjang lewatannya berapa, dan besinya bisa dimasukkan atau tidak?" % (c.capitalize(), kode(L[0][1])), kotak(e for e, _ in L))


def c_s4(D):
    for i, z in enumerate(D.Z):
        L = [e for c in ("plat", "balok", "ring", "sloof") for e in D.c[c] if abs(e["b"][5] - z) < 45]
        if L: yield baris("S4", "lantai %d" % (i + 1), "z %s m" % m(z), "%d plat, balok, dan sloof di ketinggian ini. Mana yang dicor bareng, sambungan cornya di mana, dan apa saja yang harus tertanam dulu?" % len(L), kotak(L))
    B = D.c["balok"] + D.c["ring"]
    for i, a in enumerate(B):
        for b in B[i + 1:]:
            p, q = a["b"], b["b"]
            for s in (0, 1):
                if p[s + 3] - p[s] < 100 or q[s + 3] - q[s] < 100 or p[4 - s] - p[1 - s] > 60 or q[4 - s] - q[1 - s] > 60: continue
                g = max(q[1 - s] - p[4 - s], p[1 - s] - q[4 - s]); n = min(p[s + 3], q[s + 3]) - max(p[s], q[s])
                if 1 < g < 20 and n > 80 and min(p[5], q[5]) - max(p[2], q[2]) > 8: yield baris("S4", "%s dan %s" % (kode(a), kode(b)), letak(D, p), "Dua balok sejajar berjarak %d mm sepanjang %s m. Papan bekistingnya dibuka lewat mana?" % (round(g * 10), m(n)), kotak([a, b]))


def c_m1(D):
    A = [e for e in D.c["sanitair"] if not re.match(r"^SN-(CM|HD|WH|JW)", tipe(e))] + [e for e in D.E if re.search(r"floor ?drain|roof ?drain|^PB-(FD|RD)|mesin cuci", " ".join(str(e.get(k) or "") for k in ("t", "n")), re.I)]
    for e in A:
        hujan = bool(re.search(r"RD|roof", "%s %s" % (tipe(e), e.get("n")), re.I)); B = [p for p in D.c["plumbing"] if str(p.get("sys")) in (("air-hujan",) if hujan else ("air-kotor", "air-bekas"))]
        q = min(B, key=lambda p: math.hypot(jarak(p["b"], e["b"]), max(p["b"][2] - e["b"][2], 0, e["b"][2] - p["b"][5])), default=None)
        yield baris("M1", kode(e), letak(D, e["b"]), "Buangan %s (%s) keluar persil lewat mana? %s" % (kode(e), e.get("n") or tipe(e), "Pipa buangan terdekat di model %s, jaraknya %d cm." % (kode(q), jarak(q["b"], e["b"])) if q else "Belum ada pipa buangan di model."), kotak([e] + ([q] if q else [])))


def c_m2(D):
    G = collections.defaultdict(list)
    for e in D.c["plumbing"]:
        b = e["b"]; w = min(b[3] - b[0], b[4] - b[1])
        if b[5] - b[2] > 80 and b[5] - b[2] > 2 * max(b[3] - b[0], b[4] - b[1]) and w >= 4.8: G[(round(w * 10), D.lt(b[2]))].append(e)
    for (w, l), L in sorted(G.items()): yield baris("M2", "tegak %d mm lantai %d" % (w, l + 1), "; ".join("%s (%d, %d)" % (kode(e), *tgh(e["b"])[:2]) for e in L[:10]), "%d pipa tegak diameter luar %d mm. Tiap batang ada di saf, dinding setebal berapa, atau kolom palsu, dan sisanya berapa mm?" % (len(L), w), kotak(L))


def c_m3(D):
    P = D.c["pondasi"] + D.c["sloof"]
    for e in D.E:
        b = e["b"]
        if (e.get("v") or 0) < .05 or not (cocok(TANGKI, e) or cocok(re.compile(r"bak|resapan", re.I), e)) or tgh(b)[2] > min(0, D.Z[0]) - 5: continue
        q = min(P, key=lambda p: jarak(p["b"], b), default=None); yield baris("M3", kode(e), letak(D, b), "%s ada di dalam tanah, isinya kira-kira %d liter. %s Serinya buat ditanam, tidak ngambang waktu kosong, dan jaraknya aman?" % (kode(e), (e.get("v") or 0) * 1000, "Beton terdekat %s, jaraknya %d mm." % (kode(q), jarak(q["b"], b) * 10) if q else ""), kotak([e] + ([q] if q else [])))


def c_m4(D):
    n = collections.Counter(tipe(e) or kode(e) for e in D.E if cocok(LISTRIK_BESAR, e)); yield baris("M4", "beban seluruh rumah", ", ".join("%s %d" % x for x in sorted(n.items())) or "belum ada alat besar di model", "Berapa VA yang wajar menyala bersamaan, dan cukup tidak dengan daya PLN-nya?", sorted(n.items()))


def c_m5(D):
    n = collections.Counter(tipe(e) or kode(e) for e in D.E if cocok(POMPA, e) or cocok(re.compile(r"stop ?kran|katup|valve|filter|exhaust|kotak ?sambung|^E-ACIN|^SN-WH|box ?mcb|panel", re.I), e)); yield baris("M5", "alat yang harus dirawat", ", ".join("%s %d" % x for x in sorted(n.items())) or "belum ada alatnya di model", "Mana yang ketutup plafon, dinding, atau meja, dan lubang kontrolnya di mana?", sorted(n.items()))


def c_m6(D):
    """tangki yang diisi sendiri: berhentinya pakai apa, dan kalau gagal airnya ke mana"""
    for e in D.E:
        if not cocok(TANGKI, e) or cocok(re.compile(r"septi|^PB-BIO|bak kepala|dudukan|tutup", re.I), e) or (e.get("v") or 0) < .05: continue
        q = min((p for p in D.E if cocok(POMPA, p) and not re.search("tutup|landasan|dudukan|alas", str(p.get("n")), re.I)), key=lambda p: jarak(p["b"], e["b"]), default=None)
        yield baris("M6", kode(e), letak(D, e["b"]), "%s isinya kira-kira %d liter. Diisi dari mana, berhenti sendiri pakai apa, dan kalau pelampungnya macet airnya luber ke mana?%s" % (kode(e), (e.get("v") or 0) * 1000, " Pompa terdekat %s, jaraknya %d cm." % (kode(q), jarak(q["b"], e["b"])) if q else ""), kotak([e] + ([q] if q else [])))


def c_m7(D):
    """pipa yang menyentuh bak kontrol harus jatuh di rongganya, bukan di tebal dindingnya"""
    for e in D.E:
        if not cocok(BAK, e): continue
        b = e["b"]; kena_, n = [], 0
        for p in D.c["plumbing"]:
            q = p["b"]; u = [q[i + 3] - q[i] for i in (0, 1)]; s = 0 if u[0] >= u[1] else 1; o = 1 - s
            if p is e or cocok(BAK, p) or str(p.get("sys")) not in ("air-bekas", "air-kotor", "air-hujan") or max(u) < 1.5 * min(u) or min(min(b[i + 3], q[i + 3]) - max(b[i], q[i]) for i in range(3)) < -2: continue
            n += 1; sisa = min(q[o] - b[o] - TEBAL_BAK, b[o + 3] - TEBAL_BAK - q[o + 3])
            if sisa < SISA_BAK: kena_.append((p, sisa))
        if kena_: yield baris("M7", kode(e), letak(D, b), "Rongga %s kira-kira %d x %d mm (dinding dianggap %d). %s. Yang digeser baknya atau pipanya?" % (kode(e), *((b[i + 3] - b[i] - 2 * TEBAL_BAK) * 10 for i in (0, 1)), TEBAL_BAK * 10, "; ".join("%s %s" % (kode(p), "masuk tebal dinding %d mm" % (-s * 10) if s < 0 else "sisanya cuma %d mm" % (s * 10)) for p, s in kena_)), kotak([e] + [p for p, _ in kena_]))
        elif not n: yield baris("M7", kode(e), letak(D, b), "%s tidak dilewati pipa mendatar mana pun di model. Pipa masuk dan keluarnya yang mana?" % kode(e), kotak([e]))


def c_m8(D):
    """ujung vent: pipa tegak yang atasnya tidak disambung vent lain"""
    V = [p for p in D.c["plumbing"] if str(p.get("sys")) == "vent"]
    for p in V:
        b = p["b"]
        if b[5] - b[2] < 20 or b[5] - b[2] < 2 * max(b[3] - b[0], b[4] - b[1]) or any(q is not p and q["b"][5] > b[5] - 3 and q["b"][2] < b[5] + 5 and jarak(q["b"], b) < 2 for q in V): continue
        L = [(jarak(q["b"], b), b[5] - q["b"][5], "lantai", q) for q in D.c["plat"] + D.c["lantai"] if luas(q["b"]) > 4 and q["b"][5] - q["b"][2] < 60 and 0 < b[5] - q["b"][5] < VENT_ATAP]
        L += [(jarak(q["b"], b), b[5] - q["b"][5], "bukaan", q) for q in D.c["kusen"] if BUKAAN.match(tipe(q)) and q["b"][2] < b[5] and b[5] - q["b"][5] < VENT_BUKAAN]
        L = sorted((x for x in L if 0 <= x[0] < VENT_JAUH), key=lambda x: x[0])[:4]
        if L: yield baris("M8", kode(p), letak(D, b), "Ujung vent %s di %s m. Yang dekat: %s. Lantai itu dipakai orang, dan ujungnya digeser atau dinaikkan?" % (kode(p), m(b[5]), "; ".join("%s %s, mendatar %d cm, ujungnya %d cm %s" % (j, kode(q), d, abs(z), "di atasnya" if z >= 0 else "di bawah atasnya") for d, z, j, q in L)), kotak([p] + [x[3] for x in L]))


def c_b1(D):
    L = D.qa.get("perlu_dilihat") or []; c = D.qa.get("bentrok_cakupan") or {}
    for i, x in enumerate(L if isinstance(L, list) else []): s = x if isinstance(x, str) else " dan ".join(str(x.get(k)) for k in ("a", "b") if x.get(k) is not None) or json.dumps(x, ensure_ascii=False)[:90]; yield baris("B1", s[:80], str(x.get("letak") or "-") if isinstance(x, dict) else "-", "Pasangan ini belum pasti menurut mesin. Beneran bentrok atau tidak?", x)
    for k, n in sorted((c.get("tidak_solid") or {}).items()):
        if n: yield baris("B1", "%s yang tidak padat" % k, "%d benda" % n, "%d benda %s tidak ikut dicek mesin karena tidak padat. Yang mana saja yang berdekatan dengan disiplin lain, dan ada yang bentrok?" % (n, k), [k, n])
    if not c: yield baris("B1", "cek bentrok belum jalan", "-", "Laporan QA belum ada. Jalankan `cek` di plugin dulu.", 0)


def c_b2(D):
    G = collections.defaultdict(list); aman = []
    for p in D.c["plumbing"]:
        b = p["b"]; dd = sorted(b[i + 3] - b[i] for i in range(3)); d = dd[1]
        if dd[2] < 3 or d > 25: continue
        for c in ("kolom", "balok", "ring", "sloof"):
            for k in D.c[c]:
                q = k["b"]; t = [min(b[i + 3], q[i + 3]) - max(b[i], q[i]) for i in range(3)]
                if min(t) < 1: continue
                h = q[5] - q[2]; z = tgh(b)[2]; s = 0 if q[3] - q[0] > q[4] - q[1] else 1; u = min(tgh(b)[s] - q[s], q[s + 3] - tgh(b)[s]); sebab = []
                if c == "kolom": sebab = ["di dalam kolom"]
                elif t[s] > 25: sebab = ["rebah sepanjang %d cm di dalam balok" % t[s]]
                else:
                    if d > h / 3: sebab.append("diameternya lebih dari sepertiga tinggi balok")
                    if not q[2] + h / 3 - 1 <= z <= q[5] - h / 3 + 1: sebab.append("tidak di sepertiga tengah tinggi")
                    if u < h: sebab.append("cuma %d cm dari ujung balok" % u)
                if sebab: G[(kode(k), ", ".join(sebab))].append(p)
                else: aman.append((kode(p), kode(k)))
    for (k, s), L in sorted(G.items()): yield baris("B2", "%s di %s" % ("+".join(kode(p) for p in L[:3]) + (" dan %d lagi" % (len(L) - 3) if len(L) > 3 else ""), k), letak(D, L[0]["b"]), "Pipa ini kena %s: %s. Dipindah, dikasih selongsong, atau dihitung?" % (k, s), kotak(L))
    if aman: yield baris("B2", "tembusan yang letaknya wajar", "%d tembusan" % len(aman), "%d pipa lain lewat balok di letak yang wajar. Selongsongnya sudah ada di gambar cor dan besinya tidak kena?" % len(aman), sorted(aman))


def c_b3(D):
    for l in range(len(D.Z)):
        P = [e for e in D.c["plumbing"] if max([i for i, q in enumerate(D.Z) if e["b"][2] > q + 100] or [-1]) == l and e["b"][2] > D.Z[l] + 180 and e["b"][5] - e["b"][2] < 30 and max(e["b"][3] - e["b"][0], e["b"][4] - e["b"][1]) > 40]; P.sort(key=lambda e: e["b"][2])
        if P: yield baris("B3", "lantai %d" % (l + 1), "; ".join("%s z %s" % (kode(e), m(e["b"][2])) for e in P[:12]), "%d pipa mendatar di atas plafon lantai ini, yang tertulis 12 paling rendah. Sisa ruangnya ke rangka plafon dan lampu berapa mm di tiap ruang?" % len(P), kotak(P))


def c_b4(D):
    G = collections.defaultdict(lambda: collections.defaultdict(set))
    for e in D.E:
        t = tipe(e)
        if t: G[t.split("-")[-1] if re.match(r"^[A-Z]{1,3}-?[A-Z]*\d", t) or "-" in t else t][e["c"] if e["c"] != "plumbing" else "pipa"].add(t)
    for k, J in sorted(G.items()):
        if len(J) > 1 and re.match(r"^[A-Z]{1,3}\d", k) and len({t for v in J.values() for t in v}) > 1: yield baris("B4", k, "; ".join("%s: %s" % (c, ", ".join(sorted(v)[:3])) for c, v in sorted(J.items())), "Kode pendek %s dipakai %d jenis benda. Di gambar dan di lapangan bakal ketuker tidak?" % (k, len(J)), sorted((c, sorted(v)) for c, v in J.items()))
    yield baris("B4", "tabel singkatan", "GN-0003 atau lembar notasi", "Kumpulkan semua huruf depan kode di gambar arsitektur, struktur, dan MEP. Ada yang sama buat dua benda?", 0)


def c_b5(D):
    G = collections.defaultdict(list)
    for e in D.c["listrik"]:
        b = e["b"]
        if max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) > 130 or re.match(r"^E-KB", tipe(e)): continue
        for k in D.c["kusen"]:
            q = k["b"]; x, y, z = tgh(b)
            if BUKAAN.match(tipe(k)) and q[0] - 6 < x < q[3] + 6 and q[1] - 6 < y < q[4] + 6 and q[2] < z < q[5] + 5: G[kode(k)].append(e); break
    for k, L in sorted(G.items()): yield baris("B5", "%s di %s" % ("+".join(kode(e) for e in L[:4]), k), letak(D, L[0]["b"]), "Titik ini letaknya di bidang bukaan %s. Nempel di apa?" % k, kotak(L))


def c_b6(D):
    G = collections.defaultdict(list)
    for e in D.E:
        b = e["b"]; w = max(b[3] - b[0], b[4] - b[1])
        if e["c"] == "kusen" and BUKAAN.match(tipe(e)) and w > 240 or cocok(TANGKI, e) or re.match(r"^E-ACOUT", tipe(e)): G[tipe(e) or kode(e)].append(e)
    for t, L in sorted(G.items()): b = L[0]["b"]; yield baris("B6", t, "%d buah, yang pertama %s" % (len(L), letak(D, b)), "%s ukurannya %d x %d x %d mm. Masuknya lewat mana, kapan, dan orang yang merawatnya berdiri di mana?" % (L[0].get("n") or t, *[round((b[i + 3] - b[i]) * 10) for i in range(3)]), kotak(L))


def c_b7(D):
    """kusen yang nempel ke kolom: satu baris per tipe kusen, kolomnya disebut semua"""
    G = collections.defaultdict(list)
    for e in D.c["kusen"]:
        for k in D.c["kolom"] if BUKAAN.match(tipe(e)) else ():
            if jarak(k["b"], e["b"]) < 4 and min(k["b"][5], e["b"][5]) - max(k["b"][2], e["b"][2]) > 40: G[tipe(e)].append((e, k))
    for t, L in sorted(G.items()):
        K = sorted({(tipe(k), *sorted(round((k["b"][i + 3] - k["b"][i]) * 10) for i in (0, 1))) for _, k in L})
        yield baris("B7", t, "%d pertemuan, yang pertama %s" % (len(L), letak(D, L[0][0]["b"])), "Kusen %s disekrup ke kolom %s. Lubangnya berapa mm dari muka kolom, sedalam apa, dan besi pojoknya di mana?" % (t, ", ".join("%s %d x %d" % k for k in K[:8])), kotak(x for q in L for x in q))


# ---------------------------------------------------------------- bentuk asli dan potongan
def jala(D):
    """isi viewport/model.json, dibuka sekali"""
    if not hasattr(D, "_j"):
        j = rd(D.d, "viewport/model.json"); D._j = None
        if j:
            b = base64.b64decode(j["b"]); p, x = array.array("h"), array.array("H"); p.frombytes(b[:j["np"]]); x.frombytes(b[j["np"]:])
            if sys.byteorder == "big": p.byteswap(); x.byteswap()
            c = collections.defaultdict(list); pv = pi = 0
            for i, mt, nv, ni in j["ch"]: c[i].append((pv * 3, pi, ni, mt)); pv += nv; pi += ni
            D._j = p, x, j["o"], j["u"], c, [str(q.get("n") or "tanpa bahan").strip() for q in j.get("mats") or []]
    return D._j


def bahan(D, e):
    """(nama bahan, segitiga) tiap muka benda ini"""
    J = jala(D)
    if not J: return
    p, x, o, u, c, N = J
    for pv, pi, ni, mt in c.get(e.get("i"), ()):
        for k in range(pi, pi + ni, 3): yield N[mt] if mt < len(N) else "tanpa bahan", [tuple(o[q] + p[pv + x[k + a] * 3 + q] * u for q in range(3)) for a in range(3)]


def segitiga(D, e):
    for _, s in bahan(D, e): yield s


def miring(D):
    """(elemen atap, derajat) tiap kemiringan yang luasnya lebih dari seperenam bidangnya"""
    for e in D.c["atap"]:
        L = collections.defaultdict(float)
        for a, b, c in segitiga(D, e):
            u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]; n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); g = math.hypot(*n)
            if g > 1 and abs(n[2]) / g > .3: L[round(math.degrees(math.acos(min(1, abs(n[2]) / g))))] += g
        for der, w in L.items():
            if w > sum(L.values()) / 6: yield e, der


WARNA = {**dict.fromkeys(BETON, "#c0392b"), "dinding": "#444", "keramik": "#b08d57", "lantai": "#b08d57", "atap": "#6b4f9a", "rangka": "#6b4f9a", "tangga": "#8c6d3f", "tiang": "#7a5230", "kusen": "#2e86ab", "sanitair": "#148f77", "plumbing": "#1f5fd0", "listrik": "#e08e0b", "perabot": "#bbb"}
AIR = {"air-kotor": "#6e3b12", "air-bekas": "#a0651f", "air-hujan": "#2aa5d8", "air-bersih": "#1f5fd0", "air-panas": "#d62d2d"}


def potong(D, sumbu, di, nama, kotak=None):
    """potongan model jadi PNG: garis per benda, warna per bahan, kode, level, dan mistar 1 m. Balik nama berkasnya, atau None kalau bentuk aslinya belum ada"""
    s = "xyz".index(sumbu); a, b = [q for q in (0, 1, 2) if q != s]; G = []
    if not jala(D): return None
    for e in D.E:
        q = e["b"]
        if not q[s] <= di <= q[s + 3] or kotak and (q[a + 3] < kotak[0] or q[a] > kotak[2] or q[b + 3] < kotak[1] or q[b] > kotak[3]): continue
        L = []
        for t in segitiga(D, e):
            h = [v[s] - di for v in t]
            if (h[0] > 0) == (h[1] > 0) == (h[2] > 0): continue
            p = [tuple(t[i][k] + (t[j][k] - t[i][k]) * h[i] / (h[i] - h[j]) for k in (a, b)) for i, j in ((0, 1), (1, 2), (2, 0)) if (h[i] > 0) != (h[j] > 0)]
            if len(p) == 2: L.append(p)
        if L: G.append((e, L))
    if not G: return None
    U = [v[0] for _, L in G for p in L for v in p]; V = [v[1] for _, L in G for p in L for v in p]; k = kotak or (min(U) - 40, min(V) - 40, max(U) + 40, max(V) + 40); w, h = k[2] - k[0], k[3] - k[1]; f = 1500 / max(w, h); X = lambda u: (u - k[0]) * f + 60; Y = lambda v: (k[3] - v) * f + 30; W, H = round(w * f + 90), round(h * f + 70); N = max(W, H); ox, oy = (N - W) // 2, (N - H) // 2   # kanvas bujur sangkar: qlmanage memotong yang bukan bujur sangkar
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="%d %d %d %d" width="%d" height="%d" font-family="Arial"><rect x="%d" y="%d" width="%d" height="%d" fill="#fff"/><clipPath id="k"><rect x="60" y="30" width="%d" height="%d"/></clipPath><g clip-path="url(#k)">' % (-ox, -oy, N, N, N, N, -ox, -oy, N, N, w * f, h * f)]; T = []
    for e, L in sorted(G, key=lambda g: g[0]["c"] in BETON or g[0]["c"] == "plumbing"):
        c = AIR.get(str(e.get("sys")), WARNA.get(e["c"], "#999")); o.append('<path d="%s" stroke="%s" stroke-width="%s" fill="none"/>' % ("".join("M%.1f %.1fL%.1f %.1f" % (X(p[0][0]), Y(p[0][1]), X(p[1][0]), Y(p[1][1])) for p in L), c, 2.2 if e["c"] in BETON else 1.2))
        u, v = [sum(q[i] for p in L for q in p) / len(L) / 2 for i in (0, 1)]
        if tipe(e) and k[0] < u < k[2] and k[1] < v < k[3] and not any(abs(X(u) - x) < 74 and abs(Y(v) - y) < 11 for x, y in T): T.append((X(u), Y(v))); o.append('<text x="%.0f" y="%.0f" font-size="10" fill="%s" stroke="#fff" stroke-width="2.5" paint-order="stroke" text-anchor="middle">%s</text>' % (X(u), Y(v), c, kode(e).replace("&", "")))
    o.append("</g>")
    for i in range(math.ceil(k[0] / 100), int(k[2] // 100) + 1): o.append('<path d="M%.1f %.1fv8" stroke="#000"/><text x="%.1f" y="%.1f" font-size="11" text-anchor="middle">%s</text>' % (X(i * 100), h * f + 30, X(i * 100), h * f + 50, i))
    for z in (D.Z if b == 2 else ()):
        if k[1] < z < k[3]: o.append('<path d="M60 %.1fh%.0f" stroke="#080" stroke-dasharray="8 5" stroke-width=".7"/><text x="2" y="%.1f" font-size="12" fill="#080">%s</text>' % (Y(z), w * f, Y(z) + 4, m(z)))
    o.append('<text x="60" y="20" font-size="14">Potongan %s = %d cm. Mendatar: %s dalam meter. Merah beton, abu dinding, biru air, cokelat buangan, jingga listrik</text></svg>' % (sumbu, di, "xyz"[a])); os.makedirs(os.path.dirname(nama), exist_ok=True); open(nama + ".svg", "w", encoding="utf-8").write("".join(o))
    try:
        if shutil.which("qlmanage"):
            subprocess.run(["qlmanage", "-t", "-s", str(N), "-o", os.path.dirname(nama), nama + ".svg"], capture_output=True, timeout=60, check=True); subprocess.run(["sips", "-c", str(H), str(W), nama + ".svg.png", "--out", nama + ".png"], capture_output=True, check=True); os.remove(nama + ".svg.png")
        else: subprocess.run(["node", "-e", "const{chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:%d,height:%d}});await p.setContent('<style>*{margin:0}</style>'+require('fs').readFileSync(process.argv[1],'utf8'));await p.screenshot({path:process.argv[2],clip:{x:%d,y:%d,width:%d,height:%d}});await b.close()})()" % (N, N, ox, oy, W, H), nama + ".svg", nama + ".png"], capture_output=True, timeout=90, check=True)
        os.remove(nama + ".svg"); return nama + ".png"
    except (OSError, subprocess.SubprocessError): return nama + ".svg"


# ---------------------------------------------------------------- titik keliling
def ramai(D, L, n, petak=100):
    """n titik (x, y, lantai) yang jenis bendanya paling banyak, berjauhan minimal 2,5 m"""
    H = collections.defaultdict(collections.Counter)
    for e, j in L:
        b = e["b"]
        if luas(b) > 6e4: continue
        for i in range(int(b[0] // petak), int(b[3] // petak) + 1):
            for k in range(int(b[1] // petak), int(b[4] // petak) + 1): H[(i, k, D.lt(b[2]))][j] += 1
    o = []
    for (i, k, l), c in sorted(H.items(), key=lambda q: (-len(q[1]), -sum(min(v, 6) for v in q[1].values()), q[0])):
        x, y = (i + .5) * petak, (k + .5) * petak
        if all(math.hypot(x - a, y - b) > 250 or l != q for a, b, q in o): o.append((x, y, l))
        if len(o) == n: break
    return o


def bersih(D, s, v, b=None):
    """geser letak potongan sampai tidak lewat kolom, karena potongan yang lewat kolom menutupi isinya. b: benda yang harus tetap kepotong"""
    K = [k["b"] for k in D.c["kolom"]]
    return min((v + g for g in range(-60, 61, 5) if not g or not b or b[s] + 5 < v + g < b[s + 3] - 5), key=lambda q: (sum(k[s] < q < k[s + 3] for k in K) * 40 + abs(q - v)))


def titik(D, n):
    """(nama, sumbu, letak, kotak) titik potongan tahap n"""
    zb, za = D.Z[0], max([e["b"][5] for e in D.E if e["c"] in BETON] or [600]); o = []; j = lambda b, s, nm, z0, z1, l=320: o.append((nm, "xy"[s], bersih(D, s, tgh(b)[s], b), (tgh(b)[1 - s] - l, z0, tgh(b)[1 - s] + l, z1)))
    basah = []
    for e in sorted(D.c["sanitair"], key=lambda e: not re.search(r"^SN-K|kloset|closet", tipe(e) + str(e.get("n")), re.I)):
        if all(jarak(e["b"], q["b"]) > 200 or D.lt(e["b"][2] - 100) != D.lt(q["b"][2] - 100) for q in basah): basah.append(e)
    tangga = D.c["tangga beton"] or D.c["tangga"]; buka = max((e for e in D.c["kusen"] if BUKAAN.match(tipe(e))), key=lambda e: max(e["b"][3] - e["b"][0], e["b"][4] - e["b"][1]), default=None); arah = lambda b: 0 if b[3] - b[0] > b[4] - b[1] else 1
    if n in (1, 2):
        for e in tangga[:2]: j(e["b"], 1 - arah(e["b"]), "tangga " + kode(e), e["b"][2] - 80, e["b"][5] + 120, 420)
    if n in (1, 3):
        for e in basah[:5]: j(e["b"], n // 3, "ruang basah " + kode(e) + (" dekat " + r if (r := D.ruang(*tgh(e["b"])[:2], e["b"][2])) else ""), e["b"][2] - 130, e["b"][2] + 330)
    if n == 1:
        if buka: j(buka["b"], arah(buka["b"]), "bukaan terbesar " + kode(buka), buka["b"][2] - 80, buka["b"][5] + 150)
        S = [e["b"] for e in D.E if e["c"] in ("plat", "dinding")]
        if S:
            b = [min(q[i] for q in S) for i in range(3)] + [max(q[i] for q in S) for i in (3, 4, 5)]
            for s in (0, 1): o.append(("memanjang" if (b[3] - b[0] > b[4] - b[1]) == bool(s) else "melintang", "xy"[s], bersih(D, s, tgh(b)[s]), None))
    if n == 2:
        K = [e for e in D.c["kolom"] if e["b"][2] < zb + 60]
        if K: e = max(K, key=lambda e: (e["b"][3] - e["b"][0]) * (e["b"][4] - e["b"][1])); b = e["b"]; o.append(("pondasi " + kode(e), "x", tgh(b)[0], (tgh(b)[1] - 250, zb - 260, tgh(b)[1] + 250, zb + 150)))
        for r in list(c_a3(D))[:3]: e = next((e for e in D.E if kode(e) == r["benda"]), None); e and j(e["b"], 1 - arah(e["b"]), "ujung " + r["benda"], e["b"][2] - 150, e["b"][5] + 150, 450)
        for x, y, l in ramai(D, [(e, kode(e)) for e in D.c["balok"] + D.c["ring"]], 2): o.append(("pertemuan balok (%d, %d) lantai %d" % (x, y, l + 1), "x", x, (y - 250, D.Z[l] - 130, y + 250, D.Z[l] + 130)))
    if n == 3:
        for e in sorted({tipe(e) or kode(e): e for e in D.E if cocok(TANGKI, e) and (e.get("v") or 0) > .1}.values(), key=lambda e: e["b"][2])[:4]: j(e["b"], 0, "tangki " + kode(e), e["b"][2] - 80, e["b"][5] + 130)
        for x, y, l in ramai(D, [(e, e.get("sys")) for e in D.c["plumbing"]], 3): o.append(("pipa ramai (%d, %d) lantai %d" % (x, y, l + 1), "y", y, (x - 300, D.Z[l] - 130, x + 300, D.Z[l] + 330)))
    if n == 4:
        for x, y, l in ramai(D, [(e, "STR" if e["c"] in BETON else e["c"] if e["c"] != "plumbing" else e.get("sys")) for e in D.E], 6): o.append(("gabungan (%d, %d) lantai %d" % (x, y, l + 1), "x", x, (y - 300, D.Z[l] - 130, y + 300, D.Z[l] + 330)))
    return o


def c_keliling(n):
    def f(D):
        for nm, s, v, k in titik(D, n):
            i = "xyz".index(s); isi = sorted([kode(e), *(round(q) for q in e["b"])] for e in D.E if e["b"][i] <= v <= e["b"][i + 3] and (not k or e["b"][4 - i if i < 2 else 3] > k[0] and e["b"][1 - i] < k[2] and e["b"][5] > k[1] and e["b"][2] < k[3]))
            yield baris("K%d" % n, nm, "potongan %s = %d cm" % (s, v), "Lihat potongan di %s. Apa yang bikin tukang berhenti dan bertanya di sini?" % nm, isi, potong=dict(sumbu=s, di=round(v), kotak=k and [round(q) for q in k]))
    return f


PILIH = dict(A1=c_a1, A2=c_a2, A3=c_a3, A4=c_a4, A5=c_a5, A6=c_a6, A7=c_a7, S1=c_s1, S2=c_s2, S3=c_s3, S4=c_s4, M1=c_m1, M2=c_m2, M3=c_m3, M4=c_m4, M5=c_m5, M6=c_m6, M7=c_m7, M8=c_m8, B1=c_b1, B2=c_b2, B3=c_b3, B4=c_b4, B5=c_b5, B6=c_b6, B7=c_b7, K1=c_keliling(1), K2=c_keliling(2), K3=c_keliling(3), K4=c_keliling(4))

# ---------------------------------------------------------------- memeriksa jawaban
OP = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}
SATUAN = re.compile(r"(?<=[\d)])\s*(kn/m2|kn/m|knm|kn|mpa|kg/cm2|kg/m3|kg/m2|kg/m|kgm|kg|mm2|mm|cm3|cm2|cm|m3|m2|m|liter|l/menit|l|watt|w|kva|va|a|persen|%|buah|btg|batang)(?![\w(])", re.I)
NGASAL = re.compile(r"^\W*(aman|ok(e|ay)?|sudah (dicek|sesuai|benar|aman)|udah|sesuai|tidak ada masalah|n/?a|-|lihat (model|gambar))\W*$", re.I)


def angka(t):
    """nilai satu ruas hitungan. Koma desimal boleh, satuan dibuang, x berarti kali"""
    t = re.sub(r"(?<=\d),(?=\d)", ".", t.strip()); t = SATUAN.sub("", t); t = re.sub(r"(?<=[\d)\s])[x×](?=[\s\d(])", "*", t).replace("^", "**").replace("²", "**2").replace("√", "sqrt")
    def h(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OP and not (isinstance(n.op, ast.Pow) and abs(h(n.right)) > 8): return OP[type(n.op)](h(n.left), h(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in OP: return OP[type(n.op)](h(n.operand))
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("sqrt", "min", "max"): return getattr(math, n.func.id, None)(*map(h, n.args)) if n.func.id == "sqrt" else (min if n.func.id == "min" else max)(map(h, n.args))
        if isinstance(n, ast.Name) and n.id == "pi": return math.pi
        raise ValueError(t)
    return h(ast.parse(t.strip(), mode="eval").body)


RENCANA = re.compile(r"\bbelum (di|ada|selesai)|^\W*(usul|rencana|nanti|akan|tanya)\b|\bmenunggu\b|\btodo\b", re.I); AI_ = re.compile(r"\bkata (ai|claude|gpt|gemini|model|agen|agent|sesi|subagen)\b", re.I)


def cek_hitung(t):
    """hitungan ditulis "3,2 x 2,8 x 165 = 1478; 1478 / 100 = 14,8". Tiap tanda sama dengan dihitung ulang di sini"""
    S = [q for q in re.split(r"[;\n]", str(t or "")) if "=" in q]
    if not S: return "hitungannya belum ada. Contoh: 3,2 x 2,8 x 165 = 1478"
    if not any(re.search(r"[\d)]\s*([x×*/+^-]|\*\*)\s*[\d(]", SATUAN.sub("", q.split("=")[0])) for q in S): return "hitungannya cuma menyalin hasil. Tulis angka yang dikali atau dijumlah"
    for q in S:
        R = [r.split(":")[-1] for r in q.split("=")]
        try: v = [angka(r) for r in R]
        except (ValueError, SyntaxError, TypeError, ZeroDivisionError, OverflowError): return "hitungan %r tidak kebaca. Pakai angka, x / + - ( ), dan tanda sama dengan, kalimatnya di kolom jawab" % q.strip()[:70]
        for a, b in zip(v, v[1:]):
            if abs(a - b) > max(.02 * abs(b), .06): return "hitungan %r salah: ruas kirinya %s" % (q.strip()[:70], ("%.4g" % a).replace(".", ","))


def cek_bukti(D, t):
    t = str(t or ""); P = [os.path.join(q, w.strip(" .,")) for w in re.split(r"[;\n]|, ", t) for q in (D.d, os.path.dirname(os.path.abspath(D.d)), "")]
    return bool(re.search(r"https?://\S+\.\S+", t) or any(len(p) > 4 and os.path.isfile(os.path.expanduser(p)) for p in P) or any(k in t for k in {kode(e) for e in D.E if tipe(e)}) or re.search(r"\bkata [A-Z]\w+.*\d", t))


def cek(D, r, j, semua):
    """apa yang kurang dari jawaban j buat baris r. Kosong berarti beres"""
    if not j: return ["belum dijawab"]
    f = DEF.get(r["analisis"], {}); t = str(j.get("jawab") or "").strip(); K = []
    if NGASAL.match(t) or len(t) < (150 if f.get("baru") else 40): K.append("jawabannya kependekan. Sebut bendanya, angkanya, dan alasannya" + (", buat lima benda" if f.get("baru") else ""))
    elif not re.search(r"\d", t): K.append("jawabannya tidak menyebut satu angka atau kode pun")
    if sum(str(x.get("jawab") or "").strip().lower() == t.lower() for x in semua) > 2 and t: K.append("kalimat yang sama dipakai di lebih dari dua baris. Tiap benda dijawab sendiri")
    if f.get("hitung"): h = cek_hitung(j.get("hitung")); h and K.append(h)
    if f.get("lihat"):
        g = str(j.get("bukti") or r.get("gambar") or ""); p = [q for q in (os.path.join(D.d, g), os.path.expanduser(g)) if g and os.path.isfile(q)]
        if not p: K.append("bukti gambarnya belum ada. Pakai --potong, lihat gambarnya, lalu tulis nama berkasnya di bukti")
    elif not cek_bukti(D, j.get("bukti")): K.append("buktinya belum jelas. Isi kode elemen di model, berkas yang ada, alamat halaman pabrik, atau \"kata <nama> <tanggal>\"")
    if f.get("baru") and len(str(j.get("baru") or "").strip()) < 40: K.append("hal yang belum ada aturannya belum ditulis. Kalau tidak ada, sebutkan apa saja yang sudah dicek")
    if j.get("temuan"):
        h = str(j.get("selesai") or "").strip()
        if len(str(j.get("tindak") or "").strip()) < 20: K.append("temuannya belum dibereskan: %s" % str(j["temuan"])[:90])
        elif len(h) < 20 or RENCANA.search(h) or not (re.search(r"\d", h) and not AI_.search(h)): K.append("temuannya belum dibereskan, baru rencana: %s. Isi selesai kalau sudah: apa yang berubah dan ukurannya sekarang, atau \"kata <nama> <tanggal>\" kalau PA memutuskan dibiarkan" % str(j["temuan"])[:90])
    if f.get("kedua") and not K:
        q = j.get("dibaca") or {}
        if len(str(q.get("hasil") or "").strip()) < 20: K.append("belum dibaca orang atau sesi kedua")
        elif str(q.get("oleh")).strip().lower() == str(j.get("oleh")).strip().lower(): K.append("pembaca keduanya orang yang sama dengan yang menjawab")
    if j.get("sidik") and j["sidik"] != r["sidik"]: K.insert(0, "bendanya berubah sejak dijawab, jawab lagi")
    return K


# ---------------------------------------------------------------- lembar kerja
def susun(d, n, gambar=False):
    D = Data(d); S = rd(d, "analisis.json") or {}; J = S.setdefault("jawab", {}); B = []; pakai = set()
    for a, f in DEF.items():
        if f["tahap"] != n: continue
        for r in PILIH[a](D):
            while r["id"] in pakai: r["id"] += "'"
            pakai.add(r["id"]); B.append(r)
    for k in S.get("kabar") or []: B.append(dict(id="KB %d.%d" % (k["n"], n), analisis="KB", benda="kabar", letak="%s, %s" % (k["oleh"], k["tgl"]), tanya="Kabar: \"%s\". Apa yang berubah di %s gara-gara itu? Sebut elemennya, atau kenapa tidak ada." % (k["teks"], ("arsitektur", "struktur", "MEP", "bentrok antar disiplin")[n - 1]), sidik=cap(k["teks"])))
    for r in B:
        if "potong" in r:
            r["gambar"] = "analisis/%s %s.png" % (re.sub(r"[^\w-]+", "_", r["id"]).strip("_"), r["sidik"]); p = os.path.join(d, r["gambar"])
            if gambar and not os.path.isfile(p): potong(D, r["potong"]["sumbu"], r["potong"]["di"], p[:-4], r["potong"]["kotak"])
    semua = list(J.values())
    for r in B: r["kurang"] = cek(D, r, J.get(r["id"]), semua)
    return D, S, B


def nilai(d, n):
    """buat tahapan.py: (True beres | False belum | None belum disusun, keterangan)"""
    S = rd(d, "analisis.json") or {}
    if str(n) not in (S.get("disusun") or {}): return None, "analisis wajib belum disusun, jalankan analisis.py --tahap %d" % n
    D, S, B = susun(d, n); k = [r for r in B if r["kurang"]]; t = [r["id"] for r in B if any(x.startswith("temuannya") for x in r["kurang"])]
    if not k and n < 5 and not any((S["jawab"].get(r["id"]) or {}).get("temuan") for r in B) and len(B) > 7 and not (S.get("bersih") or {}).get(str(n)): return False, "%d baris dijawab tanpa satu temuan pun. Suruh sesi lain membaca ulang tiga baris yang paling berisiko, lalu catat lewat --bersih" % len(B)
    return not k, "%d dari %d baris beres" % (len(B) - len(k), len(B)) + (", %d temuan belum dibereskan" % len(t) if t else "") + (". Yang pertama: %s, %s" % (k[0]["id"], k[0]["kurang"][0]) if k else "")


def simpan(d, S):
    p = os.path.join(d, "analisis.json"); json.dump(S, open(p + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".tmp", p)


def cara(a):
    f = DEF[a]; return "[%s] %s\n  Penting waktu: %s\n  Cara:\n%s%s\n  Wajib diisi: jawab, bukti%s" % (a, f["judul"], f["kapan"], "\n".join("   %d. %s" % (i + 1, x) for i, x in enumerate(f["cara"])), "\n  Pernah kejadian: %s" % f["pernah"] if f["pernah"] else "", (", hitung" if f["hitung"] else "") + (", baru" if f["baru"] else "") + (", lalu dibaca orang atau sesi kedua" if f["kedua"] else ""))


def cetak(B, semua=False, maks=12):
    k = [r for r in B if r["kurang"]]; o = ["%d baris: %d beres, %d belum" % (len(B), len(B) - len(k), len(k))]; akhir = None
    for r in (B if semua else k[:maks]):
        if r["analisis"] != akhir: akhir = r["analisis"]; o += ["", cara(akhir) if akhir in DEF else "[KB] Kabar lapangan atau perubahan\n  Wajib diisi: jawab, bukti"]
        o += ["", "  %s %s" % ("✗" if r["kurang"] else "✓", r["id"]), "    letak : " + r["letak"], "    tanya : " + r["tanya"]] + (["    gambar: " + r["gambar"]] if r.get("gambar") else []) + (["    kurang: " + "; ".join(r["kurang"])] if r["kurang"] else [])
    if not semua and len(k) > maks: o += ["", "%d baris lagi. Isi yang ini dulu, lalu jalankan lagi." % (len(k) - maks)]
    return "\n".join(o)


CONTOH = {"S1 PB-TO-L900-E2": {"jawab": "Tandon 1.038 kg duduk di plat S-1 L+900, turun ke balok B1-L900-E2 lalu kolom K2-L630-E2 sampai pile cap P1. Di struktur.json bebannya 1,96 kN di simpul 416, harusnya 10,2 kN.", "hitung": "1,038 x 1000 = 1038 kg; 1038 x 9,81 / 1000 = 10,2 kN", "bukti": "struktur.json; PB-TO-L900-E2", "temuan": "beban tandon kurang 8,2 kN", "tindak": "beban di simpul 416 diganti, tulangan.cjs dijalankan lagi", "selesai": "simpul 416 sekarang 10,2 kN, tulangan.cjs lulus semua, rasio tertinggi 0,71"},
          "K3 ruang basah Toilet lantai 1": {"jawab": "lima benda, masing-masing: bahan, ukuran, nempel ke mana, dipasang sesudah apa, airnya ke mana ...", "bukti": "analisis/K3_ruang_basah_Toilet_lantai_1 0a1b2c3d4e.png", "baru": "hal yang janggal dan belum ada aturannya, atau apa saja yang sudah dicek sampai yakin tidak ada"}}


def dokumen():
    N = {1: "arsitektur", 2: "struktur", 3: "MEP", 4: "bentrok dan gabungan"}; o = [KEPALA.rstrip()]
    for n in N:
        o += ["", "## Tahap %d: %s" % (n, N[n]), "", "Butir %s di `tahapan.py`." % BUTIR[n]]
        for a, f in DEF.items():
            if f["tahap"] != n: continue
            w = ["jawab", "bukti"] + [x for x in ("hitung", "baru") if f[x]]; o += ["", "### %s. %s" % (a, f["judul"]), "", "**Penting waktu:** %s." % f["kapan"], ""]
            o += (["Caranya di \"Keliling bebas\" di atas."] if f["cara"] is KELILING else ["%d. %s" % (i + 1, x) for i, x in enumerate(f["cara"])]) + ["", "Wajib: %s%s.%s" % (", ".join(w), ", dibaca orang atau sesi kedua" if f["kedua"] else "", " Pernah kejadian: %s." % f["pernah"] if f["pernah"] else "")]
    return "\n".join(o) + "\n"


KEPALA = """# Analisis wajib

File ini dicetak dari `scripts/analisis.py --dokumen`. Ubah isinya di skrip, bukan di sini.

Asalnya permintaan Nabil 31 Des 2026: tiap model AI harus tahu dan harus mengerjakan analisis yang belum ada aturannya, tahu kapan itu jadi penting, dan tahu caranya. Hal yang sama berlaku buat hitungan struktur dan cek bentrok antar disiplin. Aturan di `logika-konstruksi.md` menangkap kesalahan yang sudah pernah kejadian. Lembar kerja ini buat yang belum.

## Cara pakai

```bash
S=~/serasa-skills/skills/serasa-os/scripts/analisis.py
python3 $S "<proyek>/_serasa" --tahap 2              # daftar bendanya, caranya, dan yang belum dijawab
python3 $S "<proyek>/_serasa" --isi jawaban.json --oleh "sesi struktur"
python3 $S "<proyek>/_serasa" --dibaca cek.json --oleh "sesi pemeriksa"
```

1. Skrip memilih bendanya dari model. Yang mengerjakan tidak boleh menambah alasan buat melewati satu baris. Barisnya hilang sendiri kalau bendanya memang sudah tidak ada.
2. Tiap baris dijawab sendiri: angkanya, sumbernya, dan temuannya kalau ada. Jawaban "aman" atau "sudah dicek" ditolak. Hitungan dihitung ulang sama skrip.
3. Temuan ditulis di `temuan`, rencananya di `tindak`. Barisnya baru beres kalau `selesai` terisi: apa yang sudah berubah dan ukurannya sekarang. Rencana atau usul tidak menutup baris. Yang mengubah desain ditanyakan ke PA dulu, dan kalau PA memutuskan dibiarkan, `selesai` diisi `kata <nama> <tanggal>: <keputusannya>`.
4. Sebelum menjawab, cocokkan kode ke ukuran bendanya. Kode yang tertukar bikin analisisnya salah arah: 31 Des 2026 pemanas air 37 liter di atas kloset terbaca sebagai kepala shower karena kodenya tertukar.
5. Baris bertanda pembaca kedua dibuka sesi lain yang cuma dapat model dan pertanyaannya, tanpa jawaban yang pertama. Dia menghitung sendiri, baru dibandingkan.
6. `tahapan.py` menolak menutup tahap selama ada baris kosong, basi, atau temuannya belum dibereskan. Semua baris tanpa satu temuan pun juga dianggap mencurigakan dan minta dibaca ulang.

## Kapan dikerjakan

| Kejadian | Yang jalan |
|---|---|
| Sebelum memutuskan bentuk atau letak yang susah dibalik (tumpuan, saf, letak tangki, jenis atap) | baca dulu analisis yang kena, supaya tidak salah dari awal |
| Bagian model selesai, sebelum tahapnya ditutup | `--tahap n`, semua baris |
| Model berubah | baris yang bendanya berubah kebuka lagi sendiri |
| Ada kabar dari lapangan, produk ganti, atau PA mengubah sesuatu | `--kabar "..." --oleh <nama>`, tiap disiplin menjawab akibatnya |
| Tidak ketemu di aturan mana pun, atau ragu | berhenti di situ, kerjakan seperti "Keliling bebas", lalu tulis aturannya |

Tanda sebuah hal butuh dipikirkan dalam, walaupun tidak ada barisnya: tidak bisa dibatalkan sesudah dicor atau ditanam, dua disiplin ketemu di situ, ukurannya pas-pasan (sisa di bawah 20 mm), dikerjakan orang di tempat sempit, atau baru pertama kali dibuat Serasa.

## Keliling bebas

Buat menemukan hal yang belum ada aturannya. Skrip memilih titik potongannya dan membuatkan gambarnya di `_serasa/analisis/`.

""" + "\n".join("%d. %s" % (i + 1, x) for i, x in enumerate(KELILING)) + """

## Siapa mengerjakan dengan effort berapa

Disetujui Nabil 31 Des 2026, dan diuji dulu di satu grup lembar proyek berikutnya sebelum jadi kebiasaan.

| Effort | Kerjaan |
|---|---|
| MAX | struktur, MEP, bentrok, semua baris di lembar kerja ini, dan penilaian lembar gambar |
| medium | yang sudah jadi skrip: mengeluarkan lembar, LayOut, PDF, dan mencocokkan angka |

Kalau sesi yang jalan effort-nya di bawah itu, baris struktur dan bentrok tetap wajib, tapi pembaca keduanya harus sesi effort MAX. Uji grup pertama: gambar pakai medium, dinilai pemeriksa yang sama, lalu hasilnya dibandingkan sebelum PA memutuskan.
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("folder", nargs="?"); p.add_argument("--tahap", type=int, choices=[1, 2, 3, 4]); p.add_argument("--semua", action="store_true"); p.add_argument("--isi"); p.add_argument("--dibaca"); p.add_argument("--kabar"); p.add_argument("--bersih", metavar="BUKTI", help="hasil baca ulang kalau satu tahap tidak punya temuan sama sekali"); p.add_argument("--oleh"); p.add_argument("--potong"); p.add_argument("--cara", choices=list(DEF)); p.add_argument("--contoh", action="store_true"); p.add_argument("--dokumen", action="store_true"); a = p.parse_args()
    if a.dokumen: return print(dokumen(), end="")
    if a.contoh: return print(json.dumps(CONTOH, ensure_ascii=False, indent=1))
    if a.cara: return print(cara(a.cara))
    if not a.folder or not os.path.isdir(a.folder): p.error("folder _serasa-nya mana?")
    d = a.folder; tgl = datetime.date.today().isoformat(); S = rd(d, "analisis.json") or {}
    if (a.isi or a.dibaca or a.kabar or a.bersih) and not (a.oleh or "").strip(): p.error("tulis --oleh, siapa yang menjawab")
    if a.potong:
        q = re.match(r"^([xyz])=(-?[\d.]+)$", a.potong)
        if not q: p.error("contoh: --potong x=640")
        return print(potong(Data(d), q[1], float(q[2]), os.path.join(d, "analisis", "potong_%s%s" % (q[1], q[2]))) or "tidak ada benda di letak itu, atau viewport/model.json belum ada")
    if a.kabar: S.setdefault("kabar", []).append(dict(n=len(S.get("kabar") or []) + 1, teks=a.kabar, oleh=a.oleh, tgl=tgl)); simpan(d, S); return print("Kabar dicatat. Tiap tahap sekarang punya satu baris KB yang wajib dijawab.")
    if a.bersih:
        if not a.tahap or len(a.bersih) < 40: p.error("pakai --tahap n dan tulis baris mana yang dibaca ulang, minimal 40 huruf")
        S.setdefault("bersih", {})[str(a.tahap)] = dict(oleh=a.oleh, bukti=a.bersih, tgl=tgl); simpan(d, S)
    if a.isi or a.dibaca:
        try: q = json.load(open(a.isi or a.dibaca, encoding="utf-8"))
        except (OSError, ValueError) as e: return print("berkas jawabannya tidak kebaca: %s" % e) or 1
        T = {r["id"]: r for n in (1, 2, 3, 4) if a.tahap in (None, n) for r in susun(d, n)[2]}; asing = [k for k in q if k not in T]
        for k, v in q.items():
            if k in asing: continue
            if a.isi: S.setdefault("jawab", {})[k] = {**{x: v.get(x) for x in ("jawab", "hitung", "bukti", "temuan", "tindak", "selesai", "baru") if v.get(x)}, "oleh": a.oleh, "tgl": tgl, "sidik": T[k]["sidik"]}
            elif k in (S.get("jawab") or {}): S["jawab"][k]["dibaca"] = dict(hasil=v if isinstance(v, str) else v.get("hasil"), oleh=a.oleh, tgl=tgl)
        simpan(d, S); D = Data(d); semua = list((S.get("jawab") or {}).values()); buruk = 0
        for k in q:
            if k in asing: continue
            c = cek(D, T[k], S["jawab"].get(k), semua); buruk += bool(c); print("%s %s%s" % ("✗" if c else "✓", k, ": " + "; ".join(c) if c else ""))
        if asing: print("Tidak ada di lembar kerja, jadi tidak dicatat: " + ", ".join(asing))
        return 1 if buruk or asing else 0
    if not a.tahap: p.error("tahap berapa? --tahap 1 sampai 4")
    D, S, B = susun(d, a.tahap, gambar=True); S.setdefault("disusun", {})[str(a.tahap)] = tgl; simpan(d, S); print("ANALISIS WAJIB TAHAP %d · %s" % (a.tahap, cetak(B, a.semua))); return 1 if any(r["kurang"] for r in B) else 0


if __name__ == "__main__": sys.exit(main())
