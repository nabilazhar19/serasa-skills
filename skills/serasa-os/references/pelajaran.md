# Pelajaran dari proyek sebelumnya

Hal yang sudah pernah salah atau makan waktu. Baca sebelum menyentuh SketchUp, LayOut, gambar kerja, data model manual, atau Cloudflare.

## SketchUp dan LayOut
- `Sketchup.open_file` saat tidak ada model terbuka pernah menutup SketchUp di Mac Nabil (16 Des 2026). Untuk uji, impor SKP ke model kosong yang sudah terbuka: `definitions.load` + `add_instance` + `explode`.
- `Sketchup::Model#save_copy` gagal pada model yang belum pernah disimpan ("Model must be saved before copying").
- Operasi tulis hanya di model aktif. `ObjectSpace` membuat SketchUp crash saat ada model tertutup. Uji multi-model ada di `serasa-core/tests/test_multimodel.rb`.
- Ruby LayOut hanya bisa export PDF, JPG, dan PNG. DWG/DXF lewat menu File › Export.
- Viewport LayOut bergeser ke pusat kamera scene saat dijangkar. Buat ulang viewport dengan bingkai lebih besar. `Layout::Group` tidak punya `layer_instance`; periksa anak-anaknya.
- Kode plugin diperiksa sintaksnya di Ruby 2.7, 3.2, dan 3.4 (SketchUp 2021, 2024, 2027).
- LayOut dari skrip dikerjakan satu lembar tiap giliran timer (`SGKLembar.buat`, lalu tanya `SGKLembar.kabar`). Sekali jalan untuk banyak lembar bikin SketchUp kelihatan mati dan panggilan MCP-nya putus (31 Des 2026).
- SketchUp yang tidak menjawab belum tentu macet. Tunggu dan lihat pemakaian prosesornya dulu, bisa jadi masih menyelesaikan perintah terakhir. Jangan pernah dimatikan dari luar, pekerjaan yang belum disimpan milik orangnya (31 Des 2026).
- Sebelum mengerjakan model, cek lagi file yang terbuka. Pemiliknya bisa pindah proyek di tengah hari (31 Des 2026).
- MCP SketchUp: panggilan pertama tiap sesi kadang "Method not found", ulangi sekali. Batas waktu bawaan 15 detik; kerja berat dijalankan di belakang lalu dipantau.

## Model manual
- Di model manual, 95% grup bernama otomatis (Group#505) dan 78% objek hanya di Layer0. Nama dan tag cuma bukti tambahan; kenali elemen dari bentuk, ukuran, dan posisi.
- Dinding L, U, dan miring: sisi terkecil kotak batas bukan tebal. `tipe_qty.py` (serasa-3drab 2.9) memakai tebal dari tipe kalau isi kotaknya di bawah 85%, atau muka tegak/2 kalau tipenya belum ada. Sebelumnya 74 m² terbaca 7,8 m² di JRM.
- Lantai sering dimodel sebagai balok setebal 30–65 cm. Tebal pelat diambil dari struktur, bukan dari model arsitektur.
- Komponen yang dipakai berulang: kode dihitung dari posisi saat sync, tidak disimpan di komponen.

## MEP dan membaca DED (Andara, 21–22 Des 2026)
- Garis pipa dan kabel DED ditarik lurus ke 3D dengan satu tinggi per lantai. Hasilnya pipa jalan di luar fasad dan kabel lewat di atas carport dan void. Garis DED cuma petunjuk titik dan hubungan; jalurnya disusun ulang menurut aturan MEP di `aturan.md`.
- Jalur yang melayang sempat ditambal 179 penggantung. Yang salah jalurnya, jadi rutenya yang dibenerin, bukan ditambah penyangga.
- Tanda silang simbol lampu terbaca sebagai LED strip (132 potongan), garis panah ke panel terbaca sebagai kabel. Hasil baca vektor DED ditimpa dulu ke gambar aslinya sebelum masuk model.
- Perbaikan model pernah dilaporkan beres padahal kabelnya masih melayang. Sebelum lapor, ambil screenshot SKP dari beberapa sisi dan cek semua objek sejenis, jangan cuma mengandalkan skrip.
- Pernah bilang shaft tidak ada, padahal ada di DED P101–P102 dan ruangnya ada di model. Cek DED dan model sebelum bilang sesuatu tidak ada.
- Posisi objek di dalam grup bersarang sempat salah terbaca, sehingga satu pipa yang menembus kolom lolos dari cek bentrok. Hitung posisi dengan transformasi semua induknya.
- `clash_check` bawaannya cuma memeriksa `STR|ARS`. Isi `"clash_disiplin": "STR|ARS|MEP"` di bagian `qa` pada `serasa.json` supaya MEP ikut. Irisannya berhenti di 400 pasangan pertama (`qa.clash_maks`). `bentrok_cakupan` di laporan QA menyebut apa yang benar-benar diperiksa.
- Di Andara dilaporkan sisa 2 bentrok, padahal stopkontak menabrak kusen dan kaca karena bendanya tanpa kode atau bukan solid (29 Des 2026). Sejak plugin 0.8 benda seperti itu keluar di `perlu_dilihat`, dibandingkan lewat kotak batasnya. Itu daftar untuk dilihat, bukan jumlah bentrok.
- Kipas plafon ada di model, tapi komponennya tanpa kode, jadi hilang dari denah lampu, beban listrik, dan RAB. Baru ketahuan waktu fotonya dilihat sesudah semua lembar listrik jadi (31 Des 2026). Sekarang `cek_logika.cjs` mencari benda tanpa kode yang menggantung. Sebelum menggambar, buka juga daftar benda tanpa kode dan cocokkan ke foto 3D tiap ruang.
- Pompa di model cuma 1 padahal diagram DED 5, pipa buangan datar, dan dua aliran terbalik. Semuanya kelihatan dari diagram sistem kalau dibaca sebelum memodel. (Andara, 29 Des 2026)

## Gambar kerja (rev0 Andara, 29-30 Des 2026)
- Lima puluh lembar dibuat langsung dari irisan model dan dinilai Nabil 4 dari 10. Irisan cuma bilang letak bendanya, jadi kolom, boven, plester, dan arah buka pintu tidak kebaca. Sekarang model cuma sumber ukuran, dan semua benda digambar lewat `serasa-gambar/scripts/simbol.py`.
- Acuannya cuma satu set gambar lama dan garisnya kelewat tipis, padahal DED lama proyek itu sudah punya detail buat hampir semua yang dia tandai. Sebelum menggambar, buka DED lamanya dan set Serasa terbaik. Tebal garis sekarang dikunci di `standar.json` dan dicek mesin.
- Set itu dikirim tanpa ada yang melihatnya selain pembuatnya. Sekarang tiap lembar butuh dua nilai dari penilai yang bukan penggambarnya, dan butir 5.5 menahan set yang belum lulus.
- Sebagian besar salahnya di model, bukan di gambar: dinding berhenti setinggi plafon, tangga tanpa beton, pipa berakhir di udara, kusen terhitung dua kali. Sekarang `cek_logika.cjs` jalan sendiri tiap model berubah dan tahapnya tertahan selama ada temuan.
- Tinggi dinding dibaca dari muka tegaknya. Dinding di model arsitek sering tidak punya muka atas dan bawah, jadi versi pertama pemeriksa yang membaca muka mendatar penuh alarm palsu.
- Baris RAB "tangga beton bertulang" ternyata mengukur rangka baja kanopi, karena yang dipercaya nama elemennya. Buka benda yang diukur tiap baris di model (butir 7.3).
- Kode shower dan pemanas air tertukar di dua toilet. Cocokkan ukuran dan letaknya sebelum memakai kode dari model.
- Lembar contoh yang masing-masing kelihatan benar ternyata saling bertentangan: tegakan tangga 1 cm di detail dan 8 mm di tabel, kloset digambar di lantai 2 dan ditulis di lantai 1. Sekarang aturan `spek` dan `kode_tabel` di `periksa.py` membandingkan antar lembar.
- Delapan lembar contoh dinilai pembuatnya sendiri dan hampir semuanya dapat 10. Pemeriksa lain menemukan 24 catatan wajib di situ, empat di antaranya berbahaya: tiang railing di tengah injakan, tiangnya terlalu lemah, angkur yang penjualnya tidak ketemu di Indonesia, dan balok yang besinya tidak muat (2 Jan 2027). Contoh yang mau ditiru proyek lain dinilai orang lain dulu, sama seperti set lapangan. Sejak 2 Jan 2027 kesepuluh lembarnya sudah dibetulkan dan dicek ulang.
- Checklist sempat bisa dilewati dengan jawaban "tidak ada: belum sempat". Sekarang alasan seperti itu ditolak. Yang belum dikerjakan ditulis `nanti:` dan menahan set lengkap.
- Barang dicek muat sebelum dipilih. Meja wastafel pernah dalamnya 500 mm padahal wastafelnya butuh 522, dan lubang kloset 395 mm dari dinding padahal tipenya minta 470.
- Sempat menyarankan jumlah tipe kolom dan balok dipangkas mendekati DED lama. Ukurannya salah: yang bikin tukang bingung macam besi di ukuran beton yang sama. Batasnya tiga macam per ukuran, disamakan ke yang lebih kuat (butir 2.13).
- Jumlah batang besi yang dibeli dihitung dari daftar potong, bukan dari berat BBS. Sisa potongan tidak bisa disambung jadi batang utuh, jadi hitungan berat hampir selalu kurang. Contoh dan angkanya di `cara-gambar.md`, bagian BBS.
- `Serasa.sync` biasa menulis ke Sheet RAB kalau proyeknya sudah tersambung. Waktu membetulkan model tanpa izin mengubah RAB, pakai `Serasa.sync(push: false)`.

## Struktur
- Kolom tipis bisa gagal karena melengkung walaupun hitungan tekan dan lentur biasanya lolos. Andara (23 Des 2026): rencana versi 2 dihitung tanpa kelangsingan, jadi risikonya belum kebaca. Sekarang tab Struktur dan `tulangan.cjs` memakai hitungan yang sama (`Rangka.langsing`).
- Rumus kelangsingan per kolom cuma saringan awal. Kolom yang lewat batas 1,4 diperiksa ulang dengan tekuk rangka penuh (`Rangka.tekukRangka`), dan pembesaran momennya diambil dari situ. Di Andara (23 Des 2026) saringan menyebut lima kolom tertekuk, padahal rangka penuh tidak. Sebabnya dua: balok melintang dianggap tidak menahan apa pun, dan tekan terbesar satu potongan pendek dipakai untuk seluruh tinggi.
- Pelat boleh dianggap mengikat gerakan kolom selantai waktu gempa, asal bentuknya asli. Di Andara versi 3 (23 Des 2026) pelat diganti batang pengaku dari kotak luar panel: pengakunya menyeberang void dan tangga, ikut membantu beban gravitasi, dan gaya tarik baloknya tidak dicek, sehingga hasilnya 0 merah. Dengan bentuk asli yang dianggap retak, masih ada elemen di atas 100%. Sekarang `Rangka.diafragma` memakai `petak` dari `rangka_beton.py`, lentur tegak balok akibat beban gravitasi diambil dari rangka tanpa pelat, dan tarik di balok ikut dicek.
- Balok yang menumpang di atas balok lain (upstand) disambung di tinggi aslinya. Kalau disatukan, garis balok di bawahnya ikut patah dan hasilnya palsu. Celah kolom pendek di antara dua balok seperti ini kena geser besar: cor menyatu atau hitung sebagai kolom pendek.
- Cek as kolom terhadap as tiang di setiap pile cap. Selama tumpuan ditaruh tepat di bawah kolom, momen akibat geseran tidak kebaca dan rencana kelihatan aman. Dua kolom di satu cap satu tiang juga tidak boleh diberi dua tumpuan terpisah. Kalau gambarnya janggal, pastikan ke lapangan sebelum menghitung lama: di Andara gambar dan model menunjukkan geser, lapangannya tidak.
- Besi yang masuk ke beton lama digambar sekaligus cara memasangnya: ruang buat mesin bor, ruang gerak besinya, dan letak besi lama. Sengkang U pembungkus sloof di Andara sempat digambar rapi, padahal kakinya butuh turun 150 mm dan ruangnya cuma 90 mm (31 Des 2026).
- Kolom baru yang sudah punya stek di sloof disambung ke stek itu. Lubang bor baru buat kolom hampir selalu kena besi atas sloofnya. Tanya dulu ke lapangan steknya ada atau tidak sebelum menggambar lubang bor (31 Des 2026).
- Kaki sengkang yang dilem 150 mm ke sloof lama dapat 4 sampai 6 kN, bukan 23,6 kN seperti anggapan leleh di hitungan awal. Rasio geser sloof Andara naik dari 0,34 jadi 0,85 sampai 0,93 sesudah dihitung sekuat lemnya, masih lolos. Yang paling berat dibor tembus 300 mm (31 Des 2026).
- Merek lem dipilih dari kuat lekatnya di beton retak dan harga per tabung, bukan dari nama. Fischer FIS EM Plus menghemat sepertiga dari Hilti HIT-RE 500 V3 dan masih lolos, sedangkan dua lem yang lebih murah gugur di hitungan (31 Des 2026).
- Tangki yang ditanam butuh seri tanam, dan watt pompa yang dipakai menghitung daya adalah watt masuk, bukan keluaran motornya (31 Des 2026).
- Pipa yang sudah tertanam tidak digeser di gambar. Letaknya ditanyakan ke lapangan, dan alatnya yang menyesuaikan (31 Des 2026).
- Plafon rumah pakai satu lapis hollow, bukan dua. Dua lapis menabrak 64 ruas pipa di Andara (31 Des 2026).
- Atap yang landai di bawah 9,5 derajat tidak boleh memakai sirap bitumen, pakai membran. Atap yang menjorok lebih dari 90 cm dihitung batang penahannya (31 Des 2026).
- Operasi SketchUp yang dibuka transparan tidak boleh dibatalkan: dua paket perbaikan ikut hilang. Cek kelengkapan sebelum menyimpan dan sebelum ekspor (31 Des 2026).
- Dua hitungan Andara versi 3 sama-sama lolos tapi kurang beban: dinding semen ekspos, tandon, bak tanaman, tangga, dan atap miring terlewat, karena daftar bebannya sama (24 Des 2026).
- Kolom yang dicor menyatu digambar sebagai satu elemen di SKP, dengan sengkang mengelilingi penampang gabungannya. Jangan dicek sebagai pasangan lewat hitungan samping: hasil gabungan di Andara menimpa ruas kaki yang tidak punya pasangan, sehingga 154% tertutup.
- Kolom praktis yang cuma mengaku dinding dilepas dari hitungan lewat `lepas` (daftar kode elemen) di `struktur_desain.json` atau `struktur_ded.json`. Beratnya tetap dihitung. Di gambar wajib ada celah lentur antara kepala kolom praktis dan balok di atasnya.
- Tidak tertekuk belum berarti lolos. Batas pembesaran 1,4 baru terpenuhi kalau faktor tekuk, sudah dikali 0,75, minimal 3,5.
- Kekakuan puntir balok jangan diandalkan untuk menahan kolom. Beton yang retak kehilangan hampir semuanya, jadi pemeriksaan memakai 1% saja. Pelat dan dinding juga tidak dihitung menahan.
- Hasil struktur yang dihitung sebelum 23 Des 2026 harus dihitung ulang sebelum dipakai.

## Checklist tahap
- Pengecekan otomatis harus dicoba di proyek sungguhan. Di Andara tiga butir salah baca: kabel memakai sys `kabel`, tangki dan bak kontrol dikira pipa, dan RAB tersimpan di `rab.json`.
- Kalau butir otomatis bilang "belum ada" padahal orang tahu barangnya ada, periksa cara bacanya dulu sebelum minta PA mengisi ulang.

## RAB
- Elemen tanpa kode tidak ikut dihitung, jadi RAB kelihatan lebih murah (uji: sepertiga tanpa kode, RAB turun 20%). Sync sekarang berhenti dengan `AWAS`.
- Baris RAB yang diketik manual tidak ikut berubah saat model berubah. Sync menyebut barisnya.
- AHS antarwilayah dicocokkan lewat kode, bukan uraian. 37 dari 39 kode RPC berharga sama di Cisarua, Tangerang Selatan, dan Bengkulu, jadi harga wilayah perlu dicek.
- SE DJBK 47/SE/Dk/2026 merevisi 523 analisa Cipta Karya dan menambah 208. Analisa kantor perlu dicocokkan.

## Drive dan pemantau
- Dua sync di menit yang sama bisa membuat `project (1).json`. Sync berikutnya menolak menulis Sheet sampai disamakan.
- Pemantau RAB Bengkulu gagal validasi sejak 13 Nov dan mengulang tiap 11 detik sampai log 1,9 GB. Pemantau harus berhenti sendiri setelah beberapa kali gagal dan membatasi ukuran log.

## Tampilan 3D
- Safari iPhone tidak mendukung layar penuh untuk selain video. Panel 3D dibentangkan menutupi layar; bilah Safari baru hilang kalau dibuka dari Layar Utama.
- Pipa MEP tipis tidak terbaca dari jauh. Tampilkan silinder sepanjang sumbu dengan warna sistem, digambar setelah lapisan transparan.
- Tekstur keramik: kanvas 4×4 ubin, nat minimal 3 px supaya tetap terlihat saat diperkecil, ukuran ubin dari tipe.
- Label banyak harus diringkas: label yang bertumpuk jadi titik, yang terdekat ke kamera didahulukan.

- Kolom dan balok dimodel berhimpit dengan muka dinding, jadi warnanya belang tembus dinding. Mode Arsitektur harus bersih: struktur didorong sedikit ke belakang dan yang memang kelihatan ikut warna dinding. Jangan dimatikan total, nanti ada lubang. Arsitektur + Struktur jadi pilihan terpisah. (Nabil, 23 Des 2026)
- Denah dan ruang jangan dibaca dari kotak batas elemen. Dinding yang belum berkode digabung per material, jadi kotaknya seluas rumah. Baca dari irisan segitiga model (`web/src/ruang.js`), dan daftar ruang langsung ada begitu proyek pertama kali terbit.
- Garis ukur 3D yang lewat dekat kamera melebar jadi corong dan menutup layar. Potong bagian garis yang kurang dari 80 cm dari mata.
- Panel yang menutup separuh layar HP ditolak Nabil: 3D harus tetap kelihatan waktu diputar. Pakai satu baris tipis, buka kalau diketuk. (23 Des 2026)

## Cloudflare
- R2 baru bisa dipakai setelah diaktifkan dengan kartu atau PayPal di dashboard, walaupun gratis.
- `cf init` (cf 1.1.0) memasang vite-plus 1.4.0 yang punya advisori kritis. Naikkan ke vite-plus 1.11.0 dan cek `npm audit` = 0.
- `cf d1 migrations apply` butuh ID database, bukan nama.
- Worker harus memeriksa sendiri JWT Cloudflare Access (aud, iss, exp, tanda tangan). Jangan hanya mengandalkan aturan Access.
- Membaca pengaturan Worker atau isi KV akun pengguna bisa ditolak oleh pengaman; minta izin pengguna dulu kalau memang perlu.
- Tanpa login `cf` di sandbox, deploy bisa lewat API: sesi unggah aset (manifest hash blake3 dari base64 isi + ekstensi, 32 huruf hex), unggah dengan JWT sesi, lalu PUT script multipart dengan `assets.jwt`. Binding D1 di metadata API pakai `database_id`. Cocokkan SHA-256 bundle dengan hasil `cf build` sebelum PUT.
- Custom domain Worker dipasang lewat `PUT /accounts/<id>/workers/domains` (hostname, service, zone_id); DNS dan sertifikat dibuat otomatis. Matikan workers.dev dan preview URL supaya hanya dua alamat itu yang hidup.
- Link lapangan membaca versi terakhir yang disahkan orang, bukan rilis terbaru (permintaan Nabil, 23 Des 2026). Disahkan per versi di web, tab Log, tidak pernah oleh AI. Selama belum ada yang disahkan, link itu cuma menampilkan pesan.
- Harga bisa bocor ke link lapangan lewat kalimat bebas, bukan cuma lewat kolom angka: riwayat sync Andara memuat total RAB (ketahuan 23 Des 2026). Server sekarang menyaring semua teks kecuali `model-*.json`, karena isinya base64 dan bisa rusak kalau disaring. Cek 3D-nya kebuka setelah mengubah saringan. Tiap habis pasang, cari `Rp` di semua berkas yang bisa dibuka link lapangan.
- Uji link klien di situs asli: isi data uji di D1 dan R2, buka, cabut, buka lagi, lalu hapus data ujinya.
- MCP for SketchUp (Alexander Zinin, 0.5.0) terenkripsi dan bertanda tangan: tidak bisa digabung atau diubah. Yang bisa: `MCPforSketchUp::Core::Application.start` dipanggil plugin Serasa saat SketchUp mulai (`Serasa.mcp`). Token-nya di `Application Support/MCPforSketchUp/auth_token`: jangan dibaca.
- Folder `~/Library` tidak bisa diberikan ke sesi lewat izin folder. Pemasangan plugin lewat `Serasa.install` (SketchUp sendiri yang menyalin). Plugin lama tidak dihapus, dipindah ke `SerasaRAB/plugin_lama/`.
- Mac pengguna tidak bisa `git fetch` repo privat dari sesi: kirim git bundle ke folder repo, `git fetch <bundle> serasa-os:refs/remotes/origin/serasa-os`, `git merge --ff-only`, hapus bundelnya.
- 18 Des 2026 agen mulai mengerjakan Andara di Project setup karena pengguna menjawab pertanyaan tentang folder dan RAB. Itu salah baca: lihat aturan sesi di `cara-pakai.md`.
- 31 Des 2026, `analisis.py` diuji model lain di effort medium pada data lama Andara: 11 baris, sekitar 8 menit. Semua masalah yang sudah diketahui di baris itu ketemu tanpa dikasih tahu (dinding di atas bukaan tanpa penahan, atap bitumen terlalu landai, atap menggantung 1,62 m, dua balok berjarak 150 mm, tangki tanam bisa terangkat, cabang pipa buntu, pipa di dalam kolom), ditambah beberapa yang belum ada aturannya, misalnya tutup tangki yang cuma 27 cm. Satu temuannya meleset: "kepala shower di atas kloset" ternyata pemanas air yang kodenya tertukar di data lama, jadi kode harus dicocokkan ke ukuran bendanya dulu. Yang bocor malah skripnya: rencana "BELUM DIKERJAKAN" kehitung beres. Sekarang temuan baru tertutup kalau `selesai` terisi. Tiap alat baru diuji begini sebelum dipercaya: sesi lain, effort lebih rendah, tanpa dikasih jawabannya, lalu ditanya bagian mana yang membingungkan.
