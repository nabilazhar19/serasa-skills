# Logika konstruksi

Wajib dibaca sebelum memodel, menghitung struktur, menyusun MEP, menggambar, menghitung RAB, dan mengaudit, di proyek mana pun. Asalnya review Nabil 29–30 Des 2026: gambar kerja dapat 4 dari 10, dan sebagian besar salahnya bukan di gambar. Modelnya memang tidak bisa dibangun: dinding berhenti di plafon, tangga tidak punya beton, pipa berakhir di udara. Gambar cuma memperlihatkannya.

**Satu pertanyaan buat tiap benda: kalau tukang mulai besok pagi, bisa dikerjakan persis begini tanpa bertanya?** Jawabannya butuh lima hal: bahannya apa, ukurannya berapa, nempelnya ke mana, dipasang sesudah apa, dan airnya lari ke mana. Benda yang tidak bisa menjawab kelimanya belum selesai dimodel.

## Cara pakai

| Kapan | Yang dilakukan |
|---|---|
| Sebelum mulai | baca bagian "Semua disiplin" dan bagian disiplin yang mau dikerjakan |
| Waktu memodel | ikuti urutan lapangan: pondasi, sloof, kolom, balok dan plat, tangga, dinding dan latei, kusen, atap dan talang, pipa dan kabel, plafon, lantai, sanitair. Yang belakangan nempel ke yang sudah ada |
| Selesai satu bagian | `sync`, baca temuan pemeriksa, lalu lihat potongannya |
| Dapat koreksi | jalankan "Satu catatan berlaku ke semua" di bawah, baru perbaiki |

```bash
node ~/serasa-skills/skills/serasa-os/scripts/cek_logika.cjs "<proyek>/_serasa" --lihat
```

Yang sah dan sengaja tidak dilaporkan, supaya daftarnya berisi masalah betulan:

| Keadaan | Batasnya | Kenapa sah |
|---|---|---|
| Kepala dinding di bawah penutup atap | celah sampai 12 cm | tempat kasau C75 dan reng 30. Celahnya ditutup lisplang atau papan, dan itu digambar di detail atap |
| Dinding yang kepalanya ring balok | selisih muka atas sampai 6 cm | dindingnya sudah dipegang balok di situ |
| Papan decking | tumpuan beton dalam 40 cm | papannya memikul di antara tumpuan |
| Bangku, meja, dan kepala dinding rendah yang menyatu dengan dinding | sampai 75 cm dari lantai | bukan lantai yang diinjak |
| Kusen dan pintu akses yang duduk di satu muka dinding | 20 cm ke arah tebal dinding | bukaannya tetap di dinding itu |
| Bidang tanpa kode dan tanpa tebal | cuma kalau modelnya sudah berkode | gambar bantu. Dinding tanpa kode yang punya tebal tetap diperiksa |

Kasus sah yang baru ditambah di skrip berikut dua ujinya: yang sah lolos, dan pasangannya yang salah tetap ketangkap. Melonggarkan batas cuma supaya daftarnya kosong itu dilarang.

- `tahapan.py` menjalankannya sendiri tiap model berubah. Selama ada temuan, butir 1.15, 2.12, 2.13, dan 3.9 tidak lulus, jadi tahap sesudahnya ikut tertahan.
- Temuannya daftar buat dilihat, bukan vonis. Buka letaknya di model dulu.
- Yang memang disengaja dicatat atas nama orang yang memutuskan: `--boleh "dinding 2:867,1633" --oleh Rani --bukti "parapet jemuran"`. AI tidak bisa mengizinkan sendiri.
- Pemeriksa yang kosong belum berarti benar. Di tabel, **M** ketangkap mesin, **L** cuma ketahuan kalau dilihat lewat potongan.

## Semua disiplin

| Aturan | Pernah kejadian | Cek |
|---|---|---|
| Tidak ada kulit kosong. Yang punya tebal di lapangan punya tebal dan isi di model | lantai gudang, bordes, dan dak cuma muka tipis | M |
| Tiap benda nempel ke benda lain, atau penggantung dan penyangganya ikut dimodel | plafon berupa papan melayang | L |
| Satu benda dimodel satu kali. Dua benda padat tidak makan tempat yang sama | pintu terbuka dan tertutup dua-duanya terhitung, bidang atap saling tembus | M, L |
| Satu bahan dan satu produk punya satu ukuran di model, gambar, dan RAB | enam tipe pintu ukurannya beda di RAB, DED, dan model | L |
| Ukuran alat dan titik pipanya dari gambar teknis pabrik, bukan dari komponen 3D Warehouse | lubang kloset 395 mm dari dinding jadi, padahal tipenya butuh 470 | L |
| Kode sesuai bendanya. Cocokkan ukuran dan letaknya, jangan percaya nama | kode shower dan pemanas air tertukar di dua toilet. Kanopi baja berkode tangga, jadi sempat dihitung sebagai plat beton | L |
| Satu kode cuma buat satu benda di semua disiplin. Sebelum kode baru dipakai, dicari dulu di lembar struktur, pipa, listrik, dan kusen | T1 dipakai tiang kanopi di 9 lembar dan pipa tegak air kotor di 12 lembar | L |
| Lubang yang ada di model (shaft, panel periksa, dinding) punya kode, ukuran, tutup, dan latei di gambar | lubang 600x800 di shaft lantai 2 ada di model, tapi panel dan lateinya tidak ada di lembar mana pun | L |
| Benda yang kelihatan di model atau di DED lama muncul paling sedikit di satu lembar gambar | 14 batu alam di bibir kolam ada di model, tapi tidak ada di satu lembar pun | L |
| Sesudah model diubah, luas dan volume tiap bahan per benda dibandingkan dengan sebelumnya | dua muka lantai jadi satu waktu dipotong ulang, luas bahannya ikut berubah | L |
| Produk yang belum dipilih diisi yang setara dulu, dicek muat dari gambar pabriknya, lalu disebutkan ke PA. Keputusan desain yang belum ada ditulis MENUNGGU PUTUSAN dan ditanyakan | merek kran dan tipe kunci baru ketahuan kosong waktu digambar | L |

## Arsitektur

| Aturan | Pernah kejadian | Cek |
|---|---|---|
| Dinding naik sampai bawah balok, plat, atau atap. Plafon yang nempel ke dinding, bukan dinding yang berhenti di plafon. Celah pasang di atas hebel diisi menurut panduan pabriknya, di model dindingnya tetap sampai | hampir 60 m dinding berhenti setinggi plafon, dan sekitar 12% luas dinding tidak terhitung | M |
| Dinding mulai dari atas beton. Lantai jadi dan plint dipasang sesudahnya | 58 m dinding duduk di atas keramik | M |
| Dinding tidak menggantung. Di atas bukaan ada latei atau balok yang menumpu di dua sisinya | dinding mulai 15 dan 20 cm di atas baloknya | M, L |
| Tebal dinding = hebel + plester dua sisi, dihitung dari lebar kolom supaya mukanya rata | | L |
| Toilet dan ruang luar turun 50 mm, shower turun 30 mm lagi. **Betonnya** ikut turun, bukan cuma keramiknya | plat dicor rata, sisanya diharap beres dari tebal keramik | L |
| Bidang atap bertemu pas: nok, jurai, dan lisplang dipotong serong dan ketemu di satu sudut, di semua lapisan | kotak-kotak atap ditumpuk, ujung genteng lewat dari tepi | L |
| Talang lengkap: dasar beton atau plat, bibir, miring, roof drain, pipa turun, dan penutupnya. Bibir luar lebih rendah dari sisi dalam, jadi waktu mampet airnya jatuh ke luar | rangka hollow talang kelihatan karena penutup galvalumnya tidak pernah dimodel | M, L |
| Plafon punya rangka, penggantung, tepi (janggutan atau celah bayangan), dan level. Ruang di atasnya cukup buat balok dan pipa | | L |
| Jumlah engsel ikut tinggi daun: sampai 1,52 m dua, 2,29 m tiga, 3,05 m empat ([McKinney](https://sweets.construction.com/swts_content_files/151590/P135560.htm)) | jumlah engsel pintu tinggi tidak pernah ditulis di gambar maupun RAB | L |
| Barang sanitair muat di tempatnya, termasuk penjepit dan tangan orang yang memasang | meja wastafel dalamnya 500, wastafelnya butuh 522 | L |
| Celah di pagar tangga, void, dan balkon paling besar 100 mm: di antara jeruji, di bawah rel bawah, dan di samping. Segitiga antara injakan dan rel bawah paling besar 150. Pembandingnya [IRC dari Boulder County](https://bouldercounty.gov/property-and-land/land-use/building/building-publications/residential-stairways-handrails-ramps-and-guards-b32/), pasal SNI-nya belum ketemu, jadi kalau desainnya lebih lebar ditanyakan ke PA | celah 200 di bawah kaca pagar void, di lantai yang ada dua kamar anaknya | L |

## Struktur

| Aturan | Pernah kejadian | Cek |
|---|---|---|
| Semua yang diinjak punya beton di bawahnya: lantai gudang, bordes, dak, dasar talang | delapan tempat, dari gudang sampai dak tangga | M |
| Tangga itu beton: plat miring, anak tangga, dan bordes jadi satu dengan balok di bawah dan di atasnya | tangga dua lantai cuma keramik, sekitar 3 m³ beton tidak terhitung | M |
| Beton yang dicor bareng bertemu pas, tanpa celah dan tanpa tumpang tindih | kolom dan plat berjarak 3 dan 5,5 cm | M |
| Dua balok sejajar yang hampir menempel digabung. Bekisting dan penggetar harus bisa masuk di antaranya | dua balok berjarak 15 cm, tingginya beda | L |
| Ukuran beton yang sama paling banyak tiga macam besi, karena tukang merakitnya per kelompok. Yang mirip ikut yang lebih kuat | 11 ukuran punya 4 sampai 11 macam | M |
| Besi selalu di dalam beton dengan selimutnya, dan ujungnya masuk ke beton sebelah. Di lipatan tangga, besi bawah kedua sisi saling silang | besi bawah tangga digambar di luar betonnya | L |
| Selimut balok, kolom, dan sloof 40 sampai sisi luar sengkang, plat dan tangga 20 sampai 25. Celah bersih besi sebaris minimal 25, dan tidak kurang dari diameternya (SNI 2847:2019 pasal 25.2.1). Yang tidak muat sebaris dilapis menempel di besi pojoknya, bukan dijejer | lembar contoh menjejer tiga D13 di balok selebar 150: celahnya 22,5 dan selimutnya cuma 25 | L |
| Tiap tekukan sengkang melingkari satu besi memanjang (SNI 2847:2019 pasal 25.7.1.2). Kalau stek atau pelat tanam menabrak besi pojok balok, steknya yang pindah lalu dihitung ulang, besi pojoknya tetap | besi atas balok di lembar contoh sempat diturunkan ke bawah besi pojok demi stek railing, jadi satu pojok sengkangnya kosong | L |
| Tanjakan cor pertama dan terakhir beda dari yang lain, supaya sesudah bahan jadi dipasang semuanya sama tinggi | | L |
| Letak sambungan cor, sparing pipa, dan stek ditentukan sebelum cor. Pipa tidak lewat kolom | | L |
| Besi yang dilem ke beton lama dihitung sekuat lemnya di dalam segitu, bukan sampai leleh. Selimutnya ikut dalam lubangnya: 30 mm + 0,06 x dalam, atau 0,02 x kalau bornya pakai penuntun lurus ([ETA-17/1056, tabel B5.1](https://www.dibt.de/pdf_storage/2020/ETA-17!1056(8.06.01-80!20)e.pdf)) | kaki sengkang pembungkus sloof masuk 150 mm dianggap leleh, padahal cuma dapat seperempatnya | L |
| Kaki tiang railing dihitung: 0,89 kN di pegangan, ke segala arah ([AISC](https://www.aisc.org/globalassets/modern-steel/archives/2009/02/2009v02_holding_on.pdf)). Kalau betonnya belum dicor, pakai pelat tanam dengan stek yang ikut dicor, dan steknya dicocokkan dulu ke besi tepi | dua dynabolt M8 di pelat 100x100 ketarik 11,5 kN tiap baut, lebih dari kuatnya | L |
| Jarak dynabolt ikut lembar data pabriknya. M8 masuk 45, minimal 70 dari tepi beton dan 135 antar angkur. M10 masuk 50, minimal 75 dan 150 ([Ramset Dynabolt Plus](https://assets.cef.co.uk/downloads/pdg/ramset_dynabolt_plus_datasheet/ramset_dynabolt_plus_datasheet.pdf), beton 32 MPa). Lebih rapat dari itu kuatnya berkurang dan harus dihitung | dynabolt siku talang di lembar contoh cuma 60 dari tepi beton | L |
| Lebar bersih tangga diukur dari muka dalam pegangan, bukan dari tepi beton: paling sempit 800 kalau pegangannya di satu sisi, 690 kalau di dua sisi ([ringkasan IRC 2021 dari Boulder County](https://bouldercounty.gov/property-and-land/land-use/building/building-publications/residential-stairways-handrails-ramps-and-guards-b32/)). Tiang railing berdiri rata tepi beton di atas pelat tanam, tidak masuk ke tengah injakan | tiang di lembar contoh berdiri 95 dari tepi, jadi tangga selebar 840 tinggal 610 | L |
| Stek yang berdiri di beton yang belum dicor ikut dicor. Bor dan lem cuma buat beton yang sudah jadi, sesudah letak besi di bawahnya diketahui | stek tiang meja ditulis dilem, padahal besi atas baloknya cuma 56 mm dari muka | L |
| Sebelum beton lama dibor, selimut besi utamanya diukur, dan batas berhentinya ditulis di gambar | sisa jarak bor ke besi kolom lama tinggal 1 mm | L |
| Lubang bor di antara besi lama: sisa bersih ke besi utama dihitung dari diameter lubangnya, minimal 6 mm tiap sisi dan bornya pakai dudukan. Kalau kurang, besinya dikecilkan dulu | lubang Ø20 buat D16 di antara dua besi sloof menyisakan 4 mm, diganti D13 di Ø16 | L |
| Puncak kolom lama diukur sebelum besi balok dipotong, dan tinggi paling atas yang boleh ditulis di lembar | puncak kolom lama 50 mm lebih tinggi dari muka bawah balok baru, jadi besinya tidak bisa masuk | L |
| Dua balok sejajar yang sengaja tidak digabung punya catatan cara memasang dan membuka papan di celahnya | celah 150 di dua tempat, papannya cuma bisa keluar ke bawah | L |
| Sebelum menggali di sebelah beton lama, dipastikan dulu beton itu duduk di tanah atau di tiang. Batas dalam galiannya ditulis di lembar | | L |
| Dua lubang plat yang sisa betonnya kurang dari 50 mm dihitung satu lubang, besi tepinya mengelilingi dua-duanya | selongsong freon dan pipa air berjarak 1,6 mm | L |
| Yang harus ada sebelum cor ditulis di lembar beton yang dicor, lengkap letaknya dari as: pelat tanam, stek, selongsong, pipa kabel, dop | kaki railing dan kaki gerbang cuma ada di lembar bendanya | L |
| Latei duduk di hebel utuh di dua sisinya dan tidak kena pipa di atas bukaan. Lubang akses ikut dicek | dua pipa menembus latei di atas panel akses | L |
| Struktur yang mengganggu ruang, tangga, atau bukaan mengalah duluan ("Prioritas rancangan" di `aturan.md`) | kolom berdiri di jalur tangga | L |

### Hitungan struktur

Berlaku tiap kali hitungan dibuat, dibuka lagi, atau gambarnya berubah. Semua kejadiannya dari Andara, 2 Jan 2027: rangkanya lolos, tapi cek sambungannya memakai beban yang salah.

| Aturan | Pernah kejadian | Cek |
|---|---|---|
| Hitungan lama baru boleh dipakai lagi kalau berat total dan gaya geser dasarnya keluar sama dengan catatannya. Pengali bebannya disimpan bersama hitungannya | sambungan dicek dengan dinding 0,9 kN/m², padahal rangkanya dirancang dengan 1,7 | L |
| Sesudah gambar final, berat mati dijumlah ulang lapis per lapis dari gambarnya, lalu dibandingkan ke daftar beban. Tiap plat yang digambar harus ada bebannya | satu plat gudang belum pernah masuk, dinding roster nempel di balok yang salah, kanopi baja dihitung seperti plat beton. Selisihnya 2,6% berat rumah | L |
| Dinding dan pasangan buat beban dipilih dari kode benda, bukan dari nama bahan atau grup, dan dihitung ulang tiap model berubah | beberapa dinding baru tidak ikut karena namanya beda | L |
| Sambungan dicek dengan model yang sama dengan batangnya: tiang yang turun sesuai sondir, semua kondisi tanah, dan ujung yang melentur karena besinya mulur | ukuran lolos di satu model, steknya dicek di model lain | L |
| Momen dicek di muka tumpuan, bukan di titik simpul. Tunggul lama di bawah kolom baru dicek dengan besinya sendiri | | L |
| Beton baru yang ditempel ke beton lama dicek juga di tempat tempelannya berhenti. Di situ yang bekerja cuma beton lama, dengan lebar, tinggi, dan lengannya sendiri | ujung sloof dekat pipa lama dihitung kuat 39 kNm, aslinya 37 | L |
| Besi dan beton tambahan tidak berhenti di tempat momennya paling besar. Daerah besi sloof lama diukur dari muka kolom **lama**, karena di bawah kolom yang dilebarkan tidak ada beton baru | pembungkus sloof berhenti tepat di muka kolom yang baru, besi bawahnya terpakai 82%. Diteruskan 500 mm, jadi 39% | L |
| Kolom yang berhenti di bawah balok bukan tumpuannya. Bentang, daerah sengkang rapat, dan label balok diukur di antara dua tumpuan yang benar-benar memikul | bentang balok induk tertulis 5.025, aslinya 6.075 | L |
| Tangga beton yang menyatu dengan rangka ikut menahan gempa seperti batang miring. Rangkanya dihitung dengan dan tanpa tangga, lalu ditentukan balok mana yang boleh leleh duluan. Kaki tangganya tidak dikakukan: sengkang balok itu dirapatkan, dan ruasnya dikasih ganjal yang tidak menyatu | balok pendek di kaki tangga kelebihan geser dan lentur 1,2 sampai 1,6 begitu tangganya ikut dihitung | L |
| Beban rangka baja (kanopi, menara, atap) dibagi ke **semua** tumpuannya, lalu jumlah reaksinya disamakan dengan beban totalnya | kanopi carport cuma dititipkan ke balok belakang, bagian yang turun lewat tiang depannya tidak pernah masuk | L |
| Usul perbaikan dari pembaca kedua dihitung dulu di model yang lengkap sebelum masuk gambar | usul menebalkan balok di kaki tangga malah membuat kolom di sebelahnya lewat batas | L |
| Puncak kolom dicek dari besi yang betul-betul tertahan di baloknya, dan dua arah sekaligus | kaitnya cuma masuk setengah, kuatnya dihitung penuh | L |
| Ujung balok yang kaitnya pendek dicek dua kali: beban sehari-hari tidak boleh mulur, waktu gempa mulurnya dibatasi dan dimasukkan ke model. Selimut samping dihitung per batang, tinggi efektifnya dari semua lapis besi | | L |
| Ujung balok yang besinya tidak bisa masuk ke penumpunya dikasih besi pengganti yang masuk kolom. Kalau dihitung sebagai engsel, kolom di sebelahnya dicek lagi | ujung yang dijadikan engsel bikin kolom kecil di sebelahnya lewat batas | L |
| Jarak sengkang paling jauh setengah tinggi efektif di semua tempat yang butuh sengkang. `tulangan.cjs` membatasinya sendiri; tabel besi yang disusun tangan wajib dicek lagi | sepuluh balok setinggi 200 dan 250 sengkangnya 150 | L |
| Tiap besi kolom atau balok ganti, susunan besi di pertemuannya dicek ulang. Dua kait berhadapan yang tidak muat: yang momennya kecil diputar ke luar dan dihitung sebagai besi lurus | | L |
| Besi tambahan di plat dicek juga ke besi balok yang melintang di situ | dua kait tegak menembus besi atas balok | L |
| Beban hidup waktu gempa boleh setengah, asal paling besar 4,8 kN/m² dan bukan garasi atau tempat orang berkumpul ([IBC 2018 pasal 1605.2](https://up.codes/s/load-combinations-using-strength-design-or-load-and-resistance-factor-design)). Di `struktur.json`: `beban.Le` | | L |

## MEP

Yang ditelusuri selalu perjalanan airnya, dari titik jatuh sampai keluar persil.

| Aturan | Pernah kejadian | Cek |
|---|---|---|
| Tiap ujung pipa berakhir di benda: kran, alat, floor drain, roof drain, bak kontrol, septic tank, sumur resapan, atau saluran kota | cabang pipa kotor 1,16 m yang tidak ke mana-mana, dua ruas pipa hujan tidak ketemu, keluaran ke jalan tanpa saluran | M |
| Pipa buangan miring 2%. Kalau cuma bisa 1%, kapasitasnya dikali 0,8 (SNI 8153:2015, Tabel 11) | pipa buangan datar | L |
| Floor drain di **sudut** kamar mandi, paling jauh 30 cm dari dua dinding dan 90 cm dari sanitairnya. Shower dan kloset masing-masing punya. Lantainya miring ke situ | sudutnya dipakai pipa wastafel, jadi saringannya bergeser ke bawah meja | M |
| Saringan floor drain minimal Ø80 dan perangkap airnya 5,5 sampai 10 cm (SNI 8153:2015, 6.4). Pipa dan perangkapnya boleh 2 inci (Tabel 10). Kalau leher angsanya tidak muat di bawah plat, ditulis di gambar bau ditahan pakai apa | leher angsa 3 inci menabrak rangka plafon ruang di bawahnya, 2 inci muat | L |
| Tiap dak, talang, dan bak tanaman yang menampung air punya roof drain di titik terendah, dan peluap kira-kira 50 mm di atasnya buat waktu mampet ([IIBEC](https://iibec.org/publication-post/key-considerations-for-roof-drainage-design/)) | RAB menghitung 4 roof drain, model punya 28 ujung pipa hujan | M, L |
| Floor drain dan roof drain dimodel sebagai benda, bukan cuma ujung pipa, supaya jumlahnya terhitung | jumlah di RAB dan model beda karena bendanya tidak ada | M |
| Vent berakhir 15 cm di atas atap, atau 200 cm kalau atapnya dipakai orang, dan 3 m dari bukaan atau 60 cm di atasnya (SNI 8153:2015, 6.13.2) | | M, L |
| Tinggi stopkontak, saklar, dan kran diukur dari lantai jadi ruangnya sendiri | tinggi lantai 2 ditulis dari lantai 1 | L |
| Titik lampu dan AC dicek ke rangka plafon dan balok, dan alat di atas plafon punya lubang kontrol | | L |
| Lampu, kipas, AC, dan alat yang menggantung punya kode sendiri. Tanpa kode, bendanya kelihatan di 3D tapi hilang dari gambar, beban listrik, dan RAB | kipas plafon ada di model tanpa kode, jadi tidak ada di denah lampu dan RAB | M |
| Kode cocok dengan bentuk dan ukuran bendanya. Kepala shower di dalam area shower, bukan di atas kloset | kode shower dan pemanas air tertukar di dua toilet, jadi pemanas di atas kloset terbaca sebagai kepala shower | L |
| Kipas plafon digantung ke beton, dan balingnya minimal 2,3 m dari lantai jadi ([buku pasang MT.EDMA](https://www.mtedma.com/assets/file/GENERAL-FAN-SF-M-172-INDONESIA.pdf)). Rangkanya digambar | kipas di model tidak punya gantungan | L |
| Pipa atau kabel yang baru muncul di lembar detail tetap dicek ke beton di model, termasuk pembungkus dan plat yang belum dicor | selongsong kabel pompa kolam digambar lewat di dalam pembungkus sloof | L |
| Kabel yang menyeberang rangka baja atau bibir beton punya jalur di gambar, lengkap lubang dan selongsongnya. Dicek ke reng, braket reng, dan baut, bukan cuma ke batang besarnya. Lubang di baja dibor sebelum cat dasar | kabel lampu kanopi menabrak sembilan batang hollow, dan selongsong di betonnya belum ada | L |
| Air hujan dari bak tanaman, talang, atau floor drain yang masuk ke jalur air bekas atau bak kontrol air kotor punya penahan bau di hulunya, lengkap dengan cara membersihkannya | dua drain bak tanaman dan talang kanopi masuk ke jalur kotor tanpa penahan bau | L |
| Ujung pipa yang dikasih katup lidah masuk ke bak cukup jauh supaya lidahnya bebas dari dinding, apalagi kalau pipanya masuk miring. Jaraknya ditulis | katup selebar 104 di pipa 45 derajat masih 33 di dalam dinding bak | L |
| Filter air punya pipa buangan cuci sendiri dari katupnya. Ujungnya terbuka di atas drain dan tidak pernah disambung ke pipa air bersih | dua filter di rooftop tidak punya tempat membuang air cucinya | L |
| Driver, adaptor, dan doos tidak dipasang di bawah pipa air | lima adaptor LED persis di bawah pipa air | L |
| Pipa tegak di dinding hebel 100 dipasang sambil hebelnya naik, bukan dibobok belakangan. Itu ditulis di lembar pipanya | pipa 3 inci di dinding 100 cuma ditulis di satu dari tiga lembar | L |
| Pipa kecil di rongga atap ikut arah kasau dulu, baru menyeberang di tempat kasaunya paling tinggi. Kasau dan kuda-kuda tidak dilubangi | buangan AC menembus badan kasau dan plafon GRC tanpa pernah digambar | L |
| Lampu di samping injakan dicek ke balok di atasnya, bukan cuma ke injakannya | lampu injakan kena sisi bawah balok 7 mm | L |
| Pipa dan freon tidak lewat di titik kasau atau kuda-kuda bertumpu di balok | freon Ø52 di dalam tebal atap, persis di tumpuan rusuknya | M, L |
| Pipa kabel di tangga lewat di belakang kaki besi anak tangga, dan di kolom tidak makan tempat besi. Letaknya digambar di lembar yang dicor | empat pipa kabel jatuh pas di kaki besi anak tangga | L |
| Pipa dan kabel yang naik di dinding dipasang sebelum dinding itu ditutup, dan urutannya ditulis. Yang naik di rongga dua dinding dipasang sebelum dinding keduanya | pipa kabel pompa naik di rongga dinding depan yang dibangun paling akhir | L |
| Pipa air diuji tekan sebelum ditutup plester, adukan, atau beton. Tekanan dan lamanya ditulis di lembar pipa | urutannya tidak ada di lembar mana pun | L |
| Alat yang ditunda dapat pipa kabel dan kawat penarik. Kabelnya dipasang bareng alatnya, jadi tidak ada ujung hidup yang menganggur | kabel pompa yang ditunda menumpang sirkuit yang menyala | L |
| Isolasi pipa yang lewat di adukan lantai dihitung di tebal lantainya | freon berisolasi lebih tebal dari adukannya | L |
| Unit dalam AC depannya bebas: tidak di dalam lemari atau rak, tidak di balik kisi. Ruang samping dan atasnya ikut pabrik. Diputuskan waktu desain, sebelum lemarinya digambar (Nabil, 31 Des 2026, buat proyek berikutnya) | dua unit di balik kisi kayu, ruang sampingnya 94 mm padahal pabrik minta 120 | L |

SNI 8153:2015 dibaca dari [salinan pindaian di archive.org](https://archive.org/details/SNI81532015SistemPlambingPadaBangunanGedung). Sebelum angkanya dikutip ke gambar atau laporan, cocokkan sekali lagi ke halaman aslinya.

## RAB

| Aturan | Pernah kejadian |
|---|---|
| Benda yang diukur tiap baris dibuka di model sebelum volumenya dipercaya. Nama elemen bukan bukti | baris "tangga beton bertulang" ternyata mengukur rangka baja kanopi, jadi betonnya kurang dan rangkanya salah harga |
| Kesalahan model menular ke volume. Dinding pendek, tangga tanpa beton, dan benda ganda dibereskan di model, bukan dikoreksi di Sheet | |
| Yang kelihatan di model atau gambar tapi tidak punya baris dicatat dan ditanyakan | kran, cermin, kaca shower, dan penutup talang tidak ada barisnya |
| Jumlahnya ikut benda di model, bukan ketikan lama | floor drain 7 di RAB, 5 di model |

## Cara audit

Urutannya tetap. Laporan "sudah dicek" harus menyebut langkah mana yang dijalankan.

1. **Mesin.** `cek_logika.cjs`, cek bentrok, dan `tahapan.py`. Beres dulu, baru langkah berikutnya.
2. **Potongan.** Lihat model lewat irisan, bukan dari luar dan bukan dari kotak batasnya. Paling sedikit: satu di tiap tangga, tiap toilet, talang dan fasad, satu melintang dan satu memanjang yang tidak lewat kolom, dan satu mendatar 1 m di atas tiap lantai. Tiap benda yang kepotong dijawab lima pertanyaan di atas.
3. **Jejak air.** Pilih tiap kran, shower, kloset, dan bidang atap, ikuti pipanya sampai keluar persil. Berhenti di tengah berarti temuan.
4. **Jejak beban.** Tiap dinding, lantai, tangga, tandon, dan bak tanaman diikuti sampai ke tanah: dipikul apa, lalu apa.
5. **Jejak rupiah.** Tiap baris RAB dibuka bendanya di model, dan tiap benda di model dicari barisnya.
6. **Jejak gambar.** Kode, ukuran, dan level yang sama dibandingkan di denah, potongan, detail, tabel, model, dan RAB.

7. **Analisis wajib.** `analisis.py --tahap n` buat tahap yang sedang dikerjakan. Langkah 2 sampai 4 di atas dijawab di lembar kerjanya, per benda, jadi tidak ada yang bisa dilewati. Caranya di `analisis-wajib.md`.

Temuan ditulis per sebab, bukan per titik: letaknya di mana saja, apa yang salah, akibatnya di lapangan, dan cara membetulkannya.

### Yang dibetulkan sendiri dan yang ditanyakan

Nabil tidak memeriksa temuan model satu per satu (30 Des 2026). AI yang memastikan teknisnya benar, dan dia melihat hasilnya di gambar kerja.

| Perbaikan | Caranya |
|---|---|
| Teknis di model: dinding kurang tinggi, plat dan beton tangga yang hilang, celah beton, pipa buntu, saringan yang belum ada, benda ganda | Salin SKP-nya dulu, betulkan, `Serasa.sync(push: false)`, jalankan pemeriksa lagi, ulangi sampai bersih. Sesudah itu lapor beberapa baris: apa yang berubah dan di mana |
| Mengubah desain: yang kelihatan orang, ukuran ruang dan bukaan, atau cara ruangnya dipakai | Tanya PA dulu, dengan pilihan dan akibatnya |
| RAB dan DED lama | Tetap menunggu izin. Akibat perbaikan model ke volume dan harga dicatat dan dilaporkan. `sync` biasa langsung menulis ke Sheet RAB kalau proyeknya sudah tersambung, makanya di atas dipakai `push: false` |

Pemeriksa yang sudah kosong diulang sekali lagi lewat potongan (langkah 2), karena mesin cuma menangkap yang bertanda **M**.

### Satu catatan berlaku ke semua

Kalau PA menandai satu hal, jawab empat ini sebelum membetulkan apa pun:

1. Aturan mana yang dilanggar?
2. Di mana lagi kejadiannya: lembar lain, lantai lain, model, struktur, MEP, dan RAB?
3. Kenapa bisa lolos?
4. Pagar apa yang ditambah? Yang bisa diukur masuk `cek_logika.cjs` atau `periksa.py` berikut kasus ujinya, yang cuma bisa dilihat masuk tabel di atas dan `checklist.json`.

Baru semuanya dibetulkan sekaligus. Membetulkan titik yang dilingkari saja berarti catatannya belum dikerjakan.

## Kode tambahan

| Kode | Benda |
|---|---|
| `PB-FD` | floor drain |
| `PB-RD` | roof drain |
| `PB-SK` | sambungan ke saluran kota |
| `TG-B…` | beton tangga: plat miring, anak tangga, dan bordes. Bahan jadinya tetap kode lantai |

Pintu yang dimodel terbuka buat tampilan ditaruh di tag tanpa kode, supaya tidak ikut dihitung.

## Menambah aturan

Aturan baru dari Nabil masuk ke tabel di sini, dan kalau bisa diukur, jadi pemeriksaan di `cek_logika.cjs` dengan satu kasus benar dan satu kasus salah di `tests/test_logika.cjs`. Aturan yang cuma ditulis tanpa pagar sudah terbukti kelupaan.
