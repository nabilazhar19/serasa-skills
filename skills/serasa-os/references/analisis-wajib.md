# Analisis wajib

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

1. Lihat gambar potongannya, perbesar bagian yang ramai.
2. Pilih lima benda yang kepotong. Tiap benda dijawab: bahannya apa, ukurannya berapa, nempel ke mana, dipasang sesudah apa, dan airnya lari ke mana.
3. Bayangkan jadi tukang yang datang besok pagi. Apa yang bikin dia berhenti dan bertanya?
4. Tulis minimal satu hal yang janggal dan belum ada aturannya di logika-konstruksi.md. Kalau benar tidak ada, tulis apa saja yang sudah dicek sampai yakin.
5. Hal baru yang berlaku di proyek lain langsung masuk aturan: yang bisa diukur ke cek_logika.cjs atau periksa.py, yang cuma bisa dilihat ke tabel di logika-konstruksi.md.

## Siapa mengerjakan dengan effort berapa

Disetujui Nabil 31 Des 2026, dan diuji dulu di satu grup lembar proyek berikutnya sebelum jadi kebiasaan.

| Effort | Kerjaan |
|---|---|
| MAX | struktur, MEP, bentrok, semua baris di lembar kerja ini, dan penilaian lembar gambar |
| medium | yang sudah jadi skrip: mengeluarkan lembar, LayOut, PDF, dan mencocokkan angka |

Kalau sesi yang jalan effort-nya di bawah itu, baris struktur dan bentrok tetap wajib, tapi pembaca keduanya harus sesi effort MAX. Uji grup pertama: gambar pakai medium, dinilai pemeriksa yang sama, lalu hasilnya dibandingkan sebelum PA memutuskan.

## Tahap 1: arsitektur

Butir 1.17 di `tahapan.py`.

### A1. Penahan dinding di atas bukaan

**Penting waktu:** bukaan 90 cm atau lebih yang sisi atasnya tidak langsung ketemu balok atau plat.

1. Lihat potongan tegak di tengah bukaannya.
2. Ukur dinding dari atas kusen sampai bawah balok. Hitung beratnya per meter = tebal x tinggi x berat jenis (hebel 600, bata 1700, plester 2100 kg/m3).
3. Pilih penahannya: baloknya diturunkan, janggutan beton digantung ke balok, atau latei yang duduk minimal 150 mm di dua sisi. Bukaan yang rapat ke kolom biasanya tidak punya dudukan, jadi pakai janggutan.
4. Cek kusen tidak ikut memikul: sisakan celah isi di atasnya.
5. Modelkan, lalu catat di gambar kusen dan gambar struktur.

Wajib: jawab, bukti, hitung. Pernah kejadian: delapan bukaan di Andara tidak punya apa pun di antara kusen dan baloknya.

### A2. Landai atap dan penutupnya

**Penting waktu:** bidang atap yang miringnya di bawah 15 derajat.

1. Baca miringnya dari model: turun dibagi jarak mendatar.
2. Buka panduan pabrik penutupnya, tulis landai minimalnya beserta alamat halamannya.
3. Kurang landai berarti ganti penutup (membran bakar atau tempel) atau tegakkan atapnya. Jangan tambah lem.
4. Ikuti airnya sampai talang dan pipa turun, termasuk waktu lubangnya mampet.

Wajib: jawab, bukti. Pernah kejadian: atap 7 derajat sempat memakai sirap bitumen yang butuh 9,5 derajat.

### A3. Ujung yang menggantung

**Penting waktu:** plat, atap, atau kanopi menjorok lebih dari 90 cm dari tumpuan terakhirnya.

1. Sebut tumpuannya dan panjang yang menggantung (L).
2. Beban per meter q = berat sendiri + hidup (dak 1, atap 0,2 sampai 1 kN/m2) x jarak antar rusuk.
3. Momen = q x L^2 / 2. Beton: besi atas sampai masuk L di belakang tumpuan. Baja: tegangan = M / W, batasnya 160 MPa.
4. Lendutan ujung = q x L^4 / (8 x E x I), batasnya L/180.
5. Cek yang menarik ke belakang: siapa yang menahan supaya tidak menjungkit.

Wajib: jawab, bukti, hitung, dibaca orang atau sesi kedua. Pernah kejadian: atap depan menggantung tanpa batang yang menahannya, ketahuan waktu dihitung.

### A4. Alat cocok dengan gambar pabrik

**Penting waktu:** tiap tipe sanitair, tangki, pompa, AC, dan alat dapur.

1. Buka gambar teknis pabriknya, simpan alamat atau berkasnya.
2. Tulis tiga angka: ukuran badan, jarak titik pipa dari dinding JADI, dan ruang buat memasang dan merawatnya.
3. Ukur yang sama di model. Beda lebih dari 10 mm berarti modelnya diperbaiki.
4. Kalau pipanya sudah terpasang di lapangan, alatnya yang dicarikan tipe lain.
5. Unit dalam AC: depannya bebas. Tidak di dalam lemari atau rak, dan tidak di balik kisi. Ruang samping dan atasnya ikut pabrik. Diputuskan waktu desain, sebelum lemarinya digambar.

Wajib: jawab, bukti, hitung. Pernah kejadian: lubang kloset di model 387 mm dari dinding, tipenya butuh 470.

### A5. Jendela rendah dan tepi jatuh

**Penting waktu:** jendela yang sisi bawahnya kurang dari 80 cm dari lantai.

1. Ukur dari lantai jadi: sisi bawah kaca, dan sisi bawah bagian yang bisa dibuka. Rak, dipan, atau meja rendah di depannya ikut dihitung, karena anak naik dari situ.
2. Lihat di luarnya turun berapa: tanah, dak, bak tanaman, atau void.
3. Kaca yang mulai kurang dari 80 cm dari lantai pakai tempered atau laminasi.
4. Di lantai atas, bagian bukanya dibatasi 10 cm pakai kunci, dinaikkan, atau dipagar. Yang mana, itu keputusan PA karena mengubah cara jendelanya dipakai.
5. Sekalian cek void, tangga, dan atap yang bisa dinaiki: pagarnya minimal 100 cm, celahnya kurang dari 10 cm, dan tidak ada pijakan di depannya.

Wajib: jawab, bukti. Pernah kejadian: jendela geser kamar anak di lantai dua mulai 55 cm dari lantai, di depannya ada rak 40 cm.

### A6. Daun yang digantung dan daun jungkit

**Penting waktu:** pintu geser, pintu lipat, gerbang, dan jendela yang lebih lebar dari 1,8 m.

1. Tulis berat satu daun: luas kaca (m2) x tebal (mm) x 2,5 kg, ditambah rangkanya.
2. Sebut jalan bebannya satu per satu: daun, roda, rel, rangka, gantungan, pelat, baut, beton. Tiap sambungan ditulis caranya. Baja ke aluminium pakai pelat dan baut, tidak bisa dilas.
3. Dua batang yang sejajar saling disambung di tiap gantungan. Yang dipegang gantungan dan yang disekrup ke rel sering bukan batang yang sama.
4. Kapasitas roda, troli, dan engsel dibandingkan dengan beban di titik itu, bukan berat daun dibagi rata. Sisihkan 1,3 kali.
5. Daun yang buka ke atas atau ke bawah punya penahan: friction stay atau hak angin. Sudut bukanya ditulis.

Wajib: jawab, bukti, hitung. Pernah kejadian: rel atas pintu lipat disekrup ke batang yang tidak disambung ke gantungannya, dan delapan tipe jendela jungkit tidak punya penahan waktu dibuka.

### A7. Bahan di model punya kode dan baris RAB

**Penting waktu:** selalu, satu baris tiap bahan di muka dinding, lantai, dan plafon yang luasnya lebih dari 1 m2.

1. Sebut kode finishing bahan ini dan lembar tempat kodenya digambar. Satu bahan satu kode.
2. Warna polos juga dijawab: cat, acian, atau memang belum dikasih bahan.
3. Dianggap perabot? Tunjuk badannya di model. Warna di muka dinding yang tidak punya badan itu lapisan dinding, bukan perabot.
4. Hitung selisihnya: luas di model dikurangi luas di baris RAB-nya. Beda lebih dari 10 persen harus ketemu sebabnya.
5. Yang belum ada di gambar ditambahkan: kode, tebal, cara nempel, tepi atas, dan pertemuannya dengan plint dan kusen.

Wajib: jawab, bukti, hitung. Pernah kejadian: lapisan kayu setinggi 500 mm di empat ruang lantai dua ada di model dan sudah dihitung di RAB, tapi tidak ada di satu lembar pun karena bahannya dikira warna perabot.

### K1. Keliling bebas arsitektur

**Penting waktu:** selalu: tangga, ruang basah, bukaan terbesar, dan fasad.

Caranya di "Keliling bebas" di atas.

Wajib: jawab, bukti, baru.

## Tahap 2: struktur

Butir 2.14 di `tahapan.py`.

### S1. Jejak beban sampai tanah

**Penting waktu:** tandon, bak tanaman, tangga, dan kolom yang berdiri di balok.

1. Hitung beratnya: air 1000, tanah basah 1800, beton 2400 kg/m3.
2. Sebut urutan yang memikul: plat atau balok, lalu kolom, lalu pondasi, dengan kodenya.
3. Buka struktur.json. Beban titik ditulis [nomor simpul, kN], beban dinding [nomor batang, tinggi m, panjang m]. Bebannya harus ada di situ dengan angka yang sama.
4. Tidak ada atau beda jauh: masukkan, jalankan rangka_beton.py dan tulangan.cjs lagi.

Wajib: jawab, bukti, hitung, dibaca orang atau sesi kedua. Pernah kejadian: beban tandon dan bak tanaman sempat tidak ikut dihitung.

### S2. Hitungan tangan elemen terberat

**Penting waktu:** selalu, dan diulang tiap struktur berubah.

1. Jangan buka hasil mesin dulu. Hitung dengan cara sendiri.
2. Kolom: N = luas yang dipikul x jumlah lantai x q. Rumah dua lantai q total sekitar 10 sampai 12 kN/m2 per lantai, sudah termasuk dinding.
3. Balok: M = q x L^2 / 8 kalau ujungnya bebas berputar, q x L^2 / 10 kalau menerus. Balok pinggir ditambah berat dinding di atasnya.
4. Plat: M = q x Lx^2 / 10 per meter lebar. Besi perlu = M x 10^6 / (0,9 x fy x 0,9 x d) mm2 per meter.
5. Tiang: beban kolom dibagi jumlah tiang, bandingkan dengan daya dukung dari sondir.
6. Baru buka hasil mesin di tulangan.json, isinya besi dan rasio tiap tipe. Belum ada: jalankan node tulangan.cjs <folder _serasa> dulu, karena struktur.json cuma masukannya.
7. Beda lebih dari 20 persen harus ketemu sebabnya, bukan dimaklumi. Ukuran penampang di struktur.json juga dicocokkan ke bendanya di model.

Wajib: jawab, bukti, hitung, dibaca orang atau sesi kedua. Pernah kejadian: hitungan lama lolos karena bebannya kurang, bukan karena strukturnya kuat.

### S3. Beton baru ketemu beton lama

**Penting waktu:** ada bagian yang sudah dicor atau rumah lama yang disambung.

1. Tandai dulu mana yang sudah jadi. Ukuran dan besinya dari lapangan, bukan dari gambar.
2. Stek lama: ada berapa batang, diameternya, panjang nongolnya. Panjang lewatannya dari tulangan.json, kira-kira 40 sampai 50 x diameter buat fy 400.
3. Tidak ada stek: lubang bor + lem. Dalamnya mulai dari 16 x diameter, lalu dicek ke panduan lemnya karena jarak ke tepi beton ikut menentukan. Selimutnya minimal 30 mm + 0,06 x dalam lubang, atau 30 mm + 0,02 x dalam kalau bornya pakai penuntun lurus (besi di bawah D25, ETA-17/1056).
4. Besi yang dilem dihitung sekuat lemnya di dalam segitu, bukan sampai leleh. Kaki sengkang D10 yang masuk 150 mm cuma dapat 4 sampai 6 kN, padahal hitungan biasa menganggapnya 23,6 kN. Geser dan sambungannya dihitung ulang pakai angka lem.
5. Semua muka beton lama yang ketemu beton baru dikasarkan 6 mm, kolom juga, bukan cuma sloof.
6. Gambar letak besi lama, lalu cek lubang barunya tidak kena. Besi lama tidak boleh dipotong.
7. Cek bisa dikerjakan: ruang buat mesin bor kira-kira 350 mm + panjang mata bor, dan ruang gerak besinya minimal sepanjang yang harus masuk.
8. Tulis urutannya: gali, cari besi lama, bor, bersihkan, lem, tunggu keras, rakit, bekisting, cor.

Wajib: jawab, bukti, hitung, dibaca orang atau sesi kedua. Pernah kejadian: sengkang U buat pembungkus sloof digambar rapi, padahal kakinya tidak bisa masuk karena ruang geraknya cuma 90 mm, dan hitungannya menganggap kaki yang cuma masuk 150 mm itu leleh penuh.

### S4. Urutan cor dan bekisting

**Penting waktu:** tiap lantai yang dicor, dan tiap dua balok yang jaraknya di bawah 200 mm.

1. Sebut yang dicor bareng dan letak sambungan cornya (di sepertiga tengah bentang, bukan di tumpuan).
2. Daftar yang harus tertanam sebelum cor: selongsong pipa, stek, angkur kusen, pipa kabel, dan kotak lampu. Tiap benda bernomor di lembar struktur elemen itu, bukan cuma di lembar listrik atau pipanya.
3. Cek papan bekisting dan penggetar bisa masuk. Celah di bawah 200 mm: gabung jadi satu balok.
4. Beton di atas plat yang sudah jadi (undakan, talang, dudukan kaca) ditulis kapan dicornya.

Wajib: jawab, bukti. Pernah kejadian: dua balok berjarak 150 mm yang bekistingnya tidak bisa dibuka.

### K2. Keliling bebas struktur

**Penting waktu:** selalu: pondasi terberat, tangga, ujung yang menggantung, dan pertemuan balok paling ramai.

Caranya di "Keliling bebas" di atas.

Wajib: jawab, bukti, baru.

## Tahap 3: MEP

Butir 3.11 di `tahapan.py`.

### M1. Jejak air tiap alat

**Penting waktu:** tiap kloset, wastafel, sink, shower, mesin cuci, dan saringan lantai.

1. Mulai dari alatnya. Sebut tiap ruas pipa sampai keluar persil, dengan kodenya.
2. Miring: panjang mendatar x 2 persen (1 persen paling sedikit). Bandingkan dengan beda tinggi kedua ujungnya di model.
3. Cek diameternya tidak mengecil ke hilir dan belokannya bisa dirojok.
4. Vent: tiap kloset dan rangkaian panjang punya udara.
5. Muka saringan lantai, taman, dan atap rata atau di bawah permukaan di sekelilingnya, dan di bawah ambang pintu terdekat.
6. Berhenti di tengah atau naik ke hilir = temuan.

Wajib: jawab, bukti, hitung. Pernah kejadian: satu cabang pipa kotor 1,16 m tidak ke mana-mana, buangan AC satu kamar menanjak, dan saringan taman 100 mm di atas tanah sehingga airnya baru masuk waktu sudah setinggi ambang pintu dapur.

### M2. Pipa muat di tempatnya

**Penting waktu:** pipa tegak dan pipa tanam Ø50 atau lebih.

1. Sebut tempatnya: saf, dinding, kolom palsu, atau luar.
2. Di dinding: tebal hebel - diameter luar - 2 x 20 mm penutup harus lebih dari nol. Hebel 100 cuma muat sampai pipa 2 inci.
3. Pipa tidak boleh di dalam kolom beton dan tidak di luar dinding perimeter.
4. Saf punya pintu periksa.

Wajib: jawab, bukti, hitung. Pernah kejadian: pipa hujan 3 inci digambar di dalam dinding 150 yang hebelnya cuma 100.

### M3. Tangki di dalam tanah

**Penting waktu:** tangki, septic tank, atau bak yang sebagian besar badannya di bawah tanah.

1. Pastikan serinya memang buat ditanam. Seri atas tanah penyok ditekan tanah.
2. Daya apung waktu kosong dan air tanah penuh = volume x 1000 kg. Lawannya: berat tangki + beton pengikat + tanah di atasnya. Sisihkan 1,2 kali.
3. Jarak ke pondasi dan sloof minimal selebar galian yang aman. Resapan septic tank ke sumur air bersih 10 m, ke bangunan 1,5 m, ke resapan air hujan 5 m (angka SNI 2398:2017 menurut detik.com, dokumen aslinya belum dibaca). Kurang dari itu ditanyakan ke PA.
4. Lubang periksanya tidak di jalur roda, atau tutupnya kelas kendaraan.
5. Kalau sudah tertanam, catat letak aslinya.

Wajib: jawab, bukti, hitung. Pernah kejadian: tangki air hujan di RAB ternyata seri atas tanah.

### M4. Daya listrik barengan

**Penting waktu:** selalu.

1. Pakai watt MASUK dari pelat nama alat, bukan watt keluaran motornya.
2. Jumlahkan yang wajar menyala bersamaan, bagi 0,85 jadi VA.
3. Bandingkan dengan daya PLN yang direncanakan. Lewat 80 persen berarti ditawarkan naik daya ke PA.
4. Pompa, pemanas air, dan AC punya grup sendiri.
5. Semua stop kontak biasa, alat dekat air, dan lampu kamar mandi lewat ELCB 30 mA. Lampu dan stop kontak beda ELCB, supaya satu bocor rumahnya tidak gelap semua.

Wajib: jawab, bukti, hitung. Pernah kejadian: pompa ditulis 125 W, padahal watt masuknya 330, dan 20 stop kontak kamar tidak lewat ELCB.

### M5. Alat yang harus bisa dibuka

**Penting waktu:** alat, katup, atau sambungan yang ketutup plafon, dinding, atau meja.

1. Daftar yang ketutup: stop kran, pompa, kotak sambung, exhaust, unit AC, filter, sambungan pemanas air.
2. Tiap satu disebut lubang kontrolnya: letak, ukuran bersih, dan bahannya.
3. Bayangkan tangan orang yang mengganti alatnya. Minimal 450 x 450 mm buat orang, 300 x 300 buat tangan.
4. Alat di luar rumah: tukang servisnya naik lewat mana, berdiri di mana, dan tidak menginjak lembar atap.

Wajib: jawab, bukti. Pernah kejadian: saf air tidak punya pintu periksa, dan tiga unit luar AC di atas skylight tidak punya tempat berdiri.

### M6. Tangki yang diisi sendiri

**Penting waktu:** toren, tangki campuran, tangki hujan, dan bak yang diisi pompa atau pipa otomatis.

1. Sebut ujung pipa isinya dan apa yang menghentikannya: pelampung, atau sakelar tinggi air ke pompanya.
2. Pompa otomatis baru mati kalau pipanya tertutup. Ujung pipa terbuka berarti pompanya jalan terus.
3. Peluap ada, minimal satu ukuran di atas pipa isi, dan airnya jatuh ke saringan lantai, bukan ke ruang.
4. Ujung pipa isi di atas lubang peluap, supaya air tangki tidak tersedot balik ke air bersih.
5. Tangki punya merek, tipe, dan isi liter, sama di denah, isometri, dan daftar bahan.

Wajib: jawab, bukti. Pernah kejadian: tangki campuran pupuk di atap diisi pompa otomatis tanpa pelampung dan tanpa peluap, jadi pompanya jalan terus sampai toren habis.

### M7. Pipa di dalam rongga bak kontrol

**Penting waktu:** bak kontrol yang pipanya kena tebal dinding bak, atau yang tidak dilewati pipa.

1. Hitung rongganya: lebar luar bak dikurangi dua tebal dindingnya.
2. Tiap pipa masuk dan keluar harus jatuh di rongga itu, sisa minimal 20 mm di kiri dan kanan pipa.
3. Yang digeser yang belum tertanam. Kalau pipanya sudah ada, baknya yang pindah.
4. Letak bak diukur dari as, dan letak tiap lubangnya diukur dari tepi bak, karena bak dicetak di luar galian.

Wajib: jawab, bukti, hitung. Pernah kejadian: dua dari empat bak kontrol digambar dengan pipa menembus tebal dindingnya, karena letak bak disalin dari kotak pengganti.

### M8. Ujung vent jauh dari orang

**Penting waktu:** ujung vent yang dekat lantai atap yang dipakai orang, pintu, atau jendela.

1. Ukur jarak mendatar dari ujung vent ke tepi lantai atap yang dipakai orang, pintu, jendela, dan ambilan udara.
2. Kurang dari 3.050 mm: naikkan sampai 2.150 mm di atas lantai itu, atau 920 mm di atas bukaannya, atau geser ujungnya. Ini angka UPC 906; pasal yang sama di SNI 8153 belum dibaca.
3. Menggeser ujung di bidang atap yang sama lebih dulu dicoba, karena tidak mengubah tampilan.

Wajib: jawab, bukti, hitung. Pernah kejadian: ujung vent digambar 2,25 m dari tepi rooftop yang dipakai duduk, cuma 96 cm di atas lantainya.

### K3. Keliling bebas MEP

**Penting waktu:** selalu: ruang basah, tangki, dan tempat pipa paling ramai.

Caranya di "Keliling bebas" di atas.

Wajib: jawab, bukti, baru.

## Tahap 4: bentrok dan gabungan

Butir 4.5 di `tahapan.py`.

### B1. Pasangan yang mesin tidak bisa putuskan

**Penting waktu:** tiap benda yang bukan padat atau tanpa kode, karena tidak ikut dicek mesin.

1. Lihat pasangannya di potongan.
2. Putuskan: tembus, menempel, atau cuma kotak batasnya yang bertumpuk.
3. Bentrok diselesaikan ikut urutan prioritas: arsitektur, struktur, MEP. Yang di bawah yang mengalah.

Wajib: jawab, bukti. Pernah kejadian: 97 benda arsitektur tidak ikut dicek karena tidak padat.

### B2. Pipa menembus balok, plat, atau kolom

**Penting waktu:** tiap pipa yang kotaknya kena beton.

1. Kolom: tidak boleh. Pindahkan pipanya.
2. Balok, batas kerja Serasa: lubang paling besar sepertiga tinggi balok, letaknya di sepertiga tengah tinggi, dan minimal setinggi balok jauhnya dari muka tumpuan. Lewat dari itu, geser di penampang sisa dihitung atau pipanya pindah.
3. Plat: selongsong dipasang sebelum cor, besi yang kepotong diganti di kiri kanannya.
4. Beton yang sudah dicor: lubang baru dibor core, jangan dibobok.

Wajib: jawab, bukti, dibaca orang atau sesi kedua. Pernah kejadian: pipa hujan memotong balok tanpa selongsong.

### B3. Pipa rendah lawan plafon dan lampu

**Penting waktu:** pipa dan saluran mendatar paling rendah di tiap lantai.

1. Ambil tinggi plafon ruangnya, tambah tebal rangkanya.
2. Sisa = bawah pipa - (muka plafon + rangka). Pipa buangan dihitung di ujung hilirnya karena miring.
3. Kurang dari nol: rangka dipotong di sekitar pipa kalau cuma beberapa sentimeter, kalau lebih pipanya pindah.
4. Cek badan lampu tanam dan unit AC di bawah pipanya. Lampu tanam butuh 60 sampai 100 mm.

Wajib: jawab, bukti, hitung. Pernah kejadian: 13 ruas pipa ternyata menyelip di tebal rangka plafon.

### B4. Satu kode satu benda

**Penting waktu:** kode pendek yang sama dipakai dua jenis benda.

1. Bayangkan mandor bilang kode itu lewat telepon. Kalau bisa ketuker, ganti salah satu.
2. Yang diganti yang lebih jarang disebut. Tambahkan ke tabel singkatan.
3. Ganti di sumber datanya, lalu gambar ulang semua lembar yang memakainya.

Wajib: jawab, bukti. Pernah kejadian: P1 dipakai buat pintu dan pile cap.

### B5. Titik listrik, AC, dan saklar lawan bukaan

**Penting waktu:** titik yang letaknya kena kusen, kaca, gorden, atau bukaan pintu.

1. Lihat dari dalam ruang: titiknya di dinding atau di kusen.
2. Saklar di sisi kunci pintu, bukan sisi engsel.
3. Unit AC tidak di atas kusen yang tidak menyisakan 150 mm, dan tidak meniup langsung ke tempat tidur.

Wajib: jawab, bukti. Pernah kejadian: tiga titik lampu letaknya pas di bidang bukaan pintu dan gerbang.

### B6. Bisa dibawa masuk, dipasang, dan dirawat

**Penting waktu:** kusen lebih lebar dari 2,4 m, tangki, tandon, dan unit luar AC.

1. Jalan masuknya: gerbang, lorong, tangga. Bandingkan ukurannya.
2. Kapan masuknya: sebelum atau sesudah dinding dan atap.
3. Sesudah terpasang: orang bisa berdiri di mana buat merawatnya, dan airnya ke mana kalau bocor.

Wajib: jawab, bukti, hitung. Pernah kejadian: unit AC ditaruh di dalam lemari, ruang sampingnya kurang dari yang diminta pabrik.

### B7. Angkur dan sekrup lawan besi

**Penting waktu:** kusen yang nempel ke kolom, dan semua yang digantung atau dibaut ke beton.

1. Tulis letak besinya dari dua muka beton: selimut + sengkang + setengah besi utama. Kolom kecil biasanya 53 sampai 57 mm.
2. Tulis letak lubang bor dari muka yang sama, dan dalamnya. Jarak as ke as minimal setengah besi + setengah bor + 5 mm. Kurang dari itu lubangnya digeser ke tengah dua besi.
3. Jarak ke tepi beton minimal sepanjang plugnya, S8 berarti 40 mm. Di hebel minimal 50 mm dari tepi.
4. Di bawah balok dan plat: bor lebih dalam dari selimut berarti harus jatuh di antara dua besi.
5. Kepala sekrup jatuh di dalam profil kusen, bukan di celah sealant.
6. Satu lubang yang salah dicek di semua tipe yang caranya sama.

Wajib: jawab, bukti, hitung. Pernah kejadian: sekrup kusen di tujuh sisi kolom segaris dengan besi pojoknya, dan baut gantungan pintu geser mentok besi utama balok.

### K4. Keliling bebas gabungan

**Penting waktu:** selalu: titik yang paling banyak disiplinnya.

Caranya di "Keliling bebas" di atas.

Wajib: jawab, bukti, baru, dibaca orang atau sesi kedua.
