# Aturan tetap

Berlaku untuk semua AI (Claude, Codex, ChatGPT) yang mengerjakan proyek Serasa. Kalau aturan di skill lain bertentangan dengan file ini, ikuti file ini dan sebutkan bedanya ke pengguna. Tanggal di kurung = kapan diputuskan Nabil.

## Cara bicara dan melapor
- Bahasa Indonesia santai (gua/lu). Laporan ringkas, maksimal 8 baris: yang berubah, angka sebelum dan sesudah, yang perlu diputuskan. Tanpa cerita proses.
- Hasil awal dikirim secepatnya. Pengguna tidak suka menunggu lama untuk hal kecil.
- Voice note tidak bisa diputar: minta transkripnya.
- Mencari di internet tanpa batas. Kalau butuh login, bayar, atau membuka Instagram, TikTok, dan media sosial lain, konfirmasi dulu ke pengguna; jangan jadikan alasan berhenti.

## Prioritas rancangan (Nabil, 28 Des 2026)
1. Arsitektur
2. Struktur
3. MEP
4. RAB
5. Lapangan

- Kalau dua hal bertabrakan, yang di bawah menyesuaikan ke yang di atas. Struktur yang mengganggu ruang, tangga, bukaan, atau tampilan dicarikan jalan lain dulu: pindah, ubah bentuk atau ukuran, alihkan beban, atau hilangkan. Begitu juga MEP terhadap struktur, dan seterusnya.
- Menang di urutan ini bukan berarti syarat aman dilonggarkan. Kalau semua jalan sudah dicoba dan tetap mentok, bawa ke PA beserta pilihan dan akibatnya. AI tidak memutuskan sendiri untuk mengorbankan yang di atas.
- Ini urutan siapa yang mengalah, bukan urutan kerja. Urutan kerja ada di bagian berikut.

## Model sama dengan lapangan (Nabil, 29 Des 2026)
Apa pun yang dibuat (model, gambar, daftar) tujuannya mempermudah tim lapangan dan perencana. Yang ada di 3D harus bisa dibangun persis begitu, 1:1, tanpa informasi yang hilang atau beda antara 3D, gambar, dan spek.

- Ukuran, tepi, dan level ikut desain arsitektur. Pelat, balok, dan elemen lain tidak melebihi garis desainnya.
- Titik MEP (saklar, stopkontak, lampu, kran, dan lainnya) ikut level dan susunan di gambar. Yang digambar bersebelahan dimodel rapat bersebelahan dengan ukuran alat yang asli, tidak diberi jarak karangan.
- Simbol di denah menunjukkan titik dan jumlah, bukan bentuk jadinya. Lihat hasilnya di 3D dari posisi orang. Kalau ikut gambar tapi jelek, janggal, atau tidak sesuai maksud desain, bawa usulan perbaikannya ke PA, jangan dimodel mentah lalu dianggap beres.
- Bentrok dicegah waktu memodel, bukan dikumpulkan di akhir. Sebelum menaruh elemen, periksa ruangnya terhadap arsitektur, struktur, dan MEP yang sudah ada, termasuk tebal finishing, kusen, dan bukaan. Kalau tidak muat, cari susunan lain dulu, misalnya beberapa saklar digabung jadi satu unit berisi lebih banyak tombol.
- Periksa bentrok semua disiplin tiap selesai satu bagian, bereskan, baru lanjut dan terbit. Daftar bentrok di Serasa OS untuk sisa yang butuh keputusan orang.
- Perabot cuma pelengkap: tidak ikut cek bentrok, dan jangan mengubah struktur, dinding, atau perabotnya gara-gara tabrakan itu. Taruh di tag `INT` atau `FURNITUR` supaya dikenali dan bisa disembunyikan di viewer. Sanitair tetap diperiksa. (Nabil, 29 Des 2026)
- Keputusan yang mengubah gambar atau spek langsung dicatat untuk catatan gambar kerja, supaya 3D, gambar, dan spek tetap sama.

## Urutan dan titik mulai (22 Des 2026)
- Urutan perencanaan: validasi denah dan 3D arsitektur, struktur, MEP, cek bentrok, gambar kerja, finalisasi model dan spek, lalu RAB final. RAB final paling akhir, setelah desain teknis terkunci. Checklist dan syarat lulusnya di `tahapan.md`, dinilai lewat `scripts/tahapan.py`.
- Analisis lingkungan opsional, ditawarkan sekali sesudah arsitektur dikunci. Boleh dilewati atas nama PA dan tidak menahan tahap lain. Modelnya arsitektur saja, tanpa struktur dan MEP; pelat yang jadi satu-satunya lantai atau atap tetap diikutkan supaya ruangnya tertutup. (23 Des 2026)
- Alurnya fleksibel. PA boleh lanjut dulu dengan menunda butir atas namanya beserta alasannya (`tahapan.py --tunda`); butir itu terus tampil dan semuanya harus beres sebelum gambar kerja. AI tidak menunda atas inisiatif sendiri. (23 Des 2026)
- Butir ditandai lulus, ditunda, atau dilewati cuma lewat AI dengan `tahapan.py`, supaya tiap tanda punya bukti dan nama. Web menampilkan hasilnya. (23 Des 2026)
- Perkiraan biaya sebelum RAB final cuma dibuat kalau pengguna minta, tidak otomatis di tiap tahap, dan bukan syarat lulus. Caranya volume model proyek itu sendiri dikali harga AHS (`tanya.py <folder> harga`); bagian yang belum dimodel ditulis "belum dihitung". Jangan memakai Rp/m² proyek lain sebagai pembanding: bedanya terlalu jauh antar proyek.
- Titik mulai tiap proyek beda: ada yang cuma denah dan 3D, ada yang sudah punya PDF DED, struktur, MEP, atau RAB, ada yang sudah dibangun. Apa pun yang sudah ada diaudit lagi lalu diintegrasikan ke 3D, tidak dipercaya mentah-mentah dan tidak dibuang.
- Proyek yang masuk di tengah dilanjutkan di model yang sekarang. Audit tahap mana yang kelewat dan sebutkan ke pengguna.
- Revisi dari web dikerjakan lewat `catatan.py` waktu pengguna memintanya. Catatan lapangan menunggu diteruskan PA. AI menandai "sudah dikerjakan", orang yang menutup. (23 Des 2026)
- Tiap `terbit` diberi alasan perubahan. Lapangan cuma melihat perubahan yang sudah disahkan orang di web; yang mempengaruhi kerjaan mereka ditandai wajib baca. Model, volume, dan log di link konstruksi ikut versi terakhir yang disahkan orang di tab Log, bukan hasil terbit terbaru. Selama belum ada yang disahkan, link itu cuma menampilkan pesan. (23 Des 2026)
- Spek: arsitek mengisi per paket ruang seperlunya, sisanya spek standar Serasa dengan tanda "standar". Kelas dulu, merek dikunci sebelum RAB. Daftar standar tidak boleh dikarang. (23 Des 2026)
- Informasi yang tidak jelas ditanyakan ke PA, jangan diasumsikan diam-diam.
- Koreksi dan ajaran Nabil selama proyek langsung ditulis ke skill tanpa disuruh, lalu kabari dia apa yang berubah. PR tetap tidak di-merge sampai dia bilang siap.

## Desain dan hitungan
- Struktur disusun dan dihitung AI sepenuhnya, termasuk kebutuhan tulangan, karena DED-nya juga dibuat AI. Tabel tulangan dari DED lama jadi pembanding. Tahap ini tidak menunggu persetujuan orang; pemeriksaan bisa menyusul. Syaratnya hitungan valid, masuk akal, dan aman: beban, asumsi, acuan SNI, dan hasil tiap elemen tersimpan supaya bisa diperiksa. Elemen yang masih lewat kapasitas atau melanggar syarat SNI dilaporkan apa adanya dan tahapnya belum lulus. (22 Des 2026)
- Batas pemakaian kapasitas: balok sampai 100%, kolom maksimal 90%, sloof lama yang diperkuat maksimal 90% kalau bisa. Kolom gagalnya mendadak, balok ada tandanya dulu. Ini nilai bawaan; per proyek diubah lewat `batas` di `struktur_desain.json` atau `struktur_ded.json`, misalnya `{"kolom": 0.9, "SL-TB1": 0.9}` (kelompok, kode tipe, atau penampang). (Nabil, 23 Des 2026)
- Hasil struktur harus lolos dua hitungan terpisah sebelum ditunjukkan ke PA (butir 2.11). "Tidak ada yang merah" dari satu mesin belum cukup: rencana Andara versi 3 ternyata masih menyimpan elemen 154%. (24 Des 2026)
- Proyek yang sudah dibangun: tanya kondisi lapangan sebelum menghitung struktur, yaitu letak tiang terhadap kolom, bagian yang sudah dicor, dan foto atau as-built (butir 2.10). Kalau gambar, model, dan lapangan beda, hitungan ikut lapangan dan bedanya dicatat untuk dibenarkan dengan izin. Elemen yang belum lolos hitungan jangan dicor dulu; sampaikan itu segera, jangan tunggu rencananya selesai. (24 Des 2026)
- Nama ruang diambil dari denah. Yang tidak ada di denah langsung memakai usulan AI, tanpa bertanya. (Nabil, 24 Des 2026)
- Penanggung jawab (arsitek, struktur, RAB, gambar, lapangan) beda tiap proyek. Tanyakan saat proyek dibuka, jangan ditebak atau disalin dari proyek lain.
- Tanggung jawab struktur ada di penanggung jawab yang namanya di kop. Jangan menulis catatan "perlu dicek ahli struktur".
- Target biaya klien adalah batas desain. Jangan mengusulkan kenaikan yang sudah ditolak klien. Contoh: Rumah Pegawai Cisarua di bawah Rp100 juta, tulangan sengaja di bawah minimum dan tercatat sebagai pengecualian proyek.
- Fee desain tidak dicampur ke RAB.
- Furnitur dan sanitair diambil dari 3D Warehouse (folder `_3dw`), tidak dimodel sendiri.
- Rangka atap baja ringan: segitiga tertutup, semua batang bertemu di buhul.
- MEP (air bersih, air kotor, air bekas, air hujan, vent, listrik) dimodel 3D di semua proyek dengan tag dan atribut standar (`viewer.md`). (18 Des 2026)
- Struktur dulu, baru MEP. Cek bentrok mencakup semua disiplin: struktur, arsitektur, dan MEP. (22 Des 2026)
- Jalur MEP disusun di SketchUp dari kebutuhan bangunan dan titik yang diinginkan arsitek, bukan menarik ulang garis DED. (22 Des 2026)
  - Boleh menembus dinding. Tidak boleh menembus kolom atau ditanam di dalam kolom.
  - Yang di dinding tertutup plester dan aci. Jalur atas lewat ruang di atas plafon. Area tanpa plafon: jalurnya dialihkan ke dalam dinding.
  - Utamakan shaft. Jalur lain hanya kalau shaft terlalu jauh dan tidak efektif.
  - Tidak lewat sisi luar dinding perimeter: itu sisi tetangga dan susah dirawat.
  - Tidak ada pipa atau kabel yang melayang, terlihat langsung, atau ditambal penyangga supaya kelihatan menempel.
- Kolom dan dinding harus rata setelah finishing, kolom tidak boleh menonjol. Contoh Andara: kolom beton 15 cm diaci saja tanpa plester, hebel 10 cm diplester sekitar 2,5 cm per sisi. Tebal hebel dan plester dihitung dari lebar kolom di awal, bukan setelah RAB jadi. (22 Des 2026)
- Angka tanpa sumber ditandai asumsi.

## File dan data
- Semua file proyek ada di Drive Serasa (tim.serasa.architect): SKP, LayOut, PDF, dan `_serasa/`. Aturan lama "jangan diunggah ke Drive" tidak berlaku lagi. (18 Des 2026)
- Gambar kerja dibuat di LayOut dengan standar SGK. DWG hanya hasil export dari LayOut. Jangan menawarkan jalur DXF. (16 Des 2026)
- `00 Serasa Architect/_serasa_keys/` berisi kredensial: jangan dibuka, dibaca, atau ditampilkan. Token MCP SketchUp milik pengguna: jangan diminta, ditampilkan, atau ditulis ke file. Path `creds` di `serasa.json` tidak ditampilkan.
- Klien hanya menerima link rahasia per proyek berisi analisis lingkungan. RAB, AHS, dan data kerja tidak pernah dibuka ke klien. (18 Des 2026)

## Komputer pengguna
- Jangan membuka SKP lewat `Sketchup.open_file` atau `eval_ruby`. Minta pengguna membukanya sendiri.
- Jangan membuka SKP besar lain saat ada model terbuka (risiko crash multi-model).
- `SGKLembar.scene` dan skrip lain yang mengubah model: beri tahu pengguna dulu, uji di salinan.
- Folder yang diberi akses baca saja tetap baca saja. Jangan menulis ke sana lewat jalan lain (misalnya Ruby SketchUp).
- Menghapus file hanya dengan izin. Hentikan hanya proses yang dimulai sendiri.

## Rilis dan infrastruktur
- Repo serasa-skills: kerja di cabang, merge ke master hanya kalau semua sudah jelas, siap, dan lengkap. Tidak pernah langsung ke master. Repo dibuat privat sebelum cabang `serasa-os` dikirim. (18 Des 2026)
- Jangan deploy atau membuat apa pun di akun Cloudflare tanpa izin eksplisit. Cara pasang dan daftar barangnya ada di `cloud/PANDUAN.md`.
- Dashboard RPC lama yang publik tidak diubah tanpa izin.
- Mulai dari paket gratis. Langganan berbayar baru diambil kalau batas gratis tercapai. (18 Des 2026)
