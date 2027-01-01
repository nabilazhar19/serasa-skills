# Cara pakai Serasa OS

Untuk orang (arsitek, drafter, site manager) dan untuk agen yang menjelaskan ke mereka. Status per 21 Des 2026.

## Sekali per komputer

| Langkah | Cara | Tanda berhasil |
|---|---|---|
| 1. Repo | folder `~/serasa-skills` (Mac) di cabang `serasa-os` | `AGENTS.md` ada di dalamnya |
| 2. Plugin SketchUp | minta Claude "pasang Serasa di SketchUp" (menjalankan `Serasa.install` dari repo) | menu Extensions > Serasa > Status menampilkan Serasa, RAB, Env, MCP, Python |
| 3. MCP for SketchUp | pasang sekali dari Extension Warehouse, isi token di aplikasi Claude | menyala sendiri tiap SketchUp dibuka (dinyalakan plugin Serasa) |
| 4. Skill | skill `serasa-os` tersimpan di akun Claude. Isinya cuma penunjuk ke repo, jadi aturan terbaru selalu dibaca dari cabang `serasa-os` | muncul di daftar skill |

Di folder Plugins SketchUp cuma ada satu file Serasa: `serasa_core.rb`, dan di SketchUp cuma ada satu menu: **Extensions > Serasa**. Dia memuat RAB, Env, Archviz, dan perbaikan Curic dari folder bersama; menu lama mereka tidak didaftarkan lagi. Plugin Serasa lama dipindah otomatis ke `SerasaRAB/plugin_lama/`.

Token terbit dibuat sendiri di https://os.serasa.cloud/sambung dan cuma ditampilkan sekali. Dia disimpan di `SerasaRAB/cloud.json` di komputer itu saja: tidak pernah lewat chat, repo, atau Drive. Kalau bocor, buat token baru lalu minta Claude mencabut yang lama.

## Aturan sesi

- **Satu proyek, satu Project Claude.** Nama Project = kode dan nama proyek. Project "setup Serasa OS" hanya untuk skill, plugin, web, dan serasa.cloud; proyek tidak dikerjakan di sana.
- Agen tidak memulai pekerjaan proyek hanya karena pengguna menjawab pertanyaan tentang proyek itu. Mulai kalau pengguna bilang `mulai` atau `lanjut`.
- Tiap sesi proyek dimulai dari aplikasi desktop Claude (supaya tersambung ke Mac dan SketchUp), dengan SKP proyek sudah dibuka pengguna.

## Perintah

Ketik di chat Project proyek. Satu kata cukup; agen yang mengurus sisanya.

| Ketik | Yang dikerjakan agen | Yang lu terima |
|---|---|---|
| `mulai <proyek>` | cek plugin dan model yang terbuka, audit folder, buat `_serasa/kartu.json`, tanya penanggung jawab dan target | status proyek dan satu langkah berikutnya |
| `lanjut` | baca kartu dan `_serasa/titik-mulai.md`, lanjut dari langkah terakhir | sama |
| `tahap` | `tahapan.py`: menilai 7 tahap perencanaan dari data proyek | posisi sekarang, butir yang belum lulus, dan satu pertanyaan atau langkah |
| `analisis` | `analisis.py --tahap n`: daftar benda yang harus dipikirkan satu per satu, kapan pentingnya, dan caranya | yang belum dijawab, temuan yang belum dibereskan, dan yang butuh pembaca kedua |
| `harga` | `tanya.py harga`: volume model x harga AHS. Cuma jalan kalau diketik | perkiraan biaya, plus apa yang belum dihitung |
| `status` | baca kartu saja | 8 baris: modul, angka utama, yang ditunggu |
| `kode` | beri kode tipe ke elemen (coba dulu tanpa menulis, tulis setelah lu setuju) | daftar elemen yang belum berkode |
| `sync` | `Serasa.sync`: model ke data proyek, RAB, dan besi | yang berubah, angka sebelum dan sesudah |
| `rab`, `struktur`, `env` | jalankan modul itu dari data proyek | hasil modul, lalu tampil di viewport setelah `terbit` |
| `gambar` | bereskan dulu temuan pemeriksa model, lalu gambar tiap disiplin bareng dan nilai lewat sesi lain | satu halaman progres berisi status dan gambar tiap lembar, lalu file LayOut dan PDF |
| `terbit` | kirim paket viewport proyek ini ke serasa.cloud (`Serasa.terbit(alasan: "...")`). Beda dari rilis sebelumnya masuk log perubahan, gambar kartu ikut diperbarui | link proyek di os.serasa.cloud |
| `kerjain semua revisian gua` | `catatan.py`: baca catatan yang ditandai di 3D, kerjakan, terbit, lalu tandai sudah dikerjakan | catatan yang tinggal dicek dan ditutup di web |
| `viewport` | buka proyek ini di os.serasa.cloud | halaman proyek di browser |
| `selisih` | bandingkan model, RAB, dan DED | Sheet selisih, satu baris satu keputusan |
| `cek` | QA gerbang yang sedang aktif | lolos atau daftar yang harus dibereskan |
| `rilis` | kunci versi untuk konstruksi dan kirim ke serasa.cloud | link os.serasa.cloud (belum jalan, lihat bawah) |
| `link klien` | buat link rahasia analisis lingkungan | link klien.serasa.cloud. Isinya muncul setelah hasil Env diterbitkan buat klien: `env_web.py`, lalu `Serasa.terbit(klien: true)` |

## Dari awal sampai akhir

1. **Buka.** Buat Project Claude untuk proyek itu, pasang repo `nabilazhar19/serasa-skills`, dan tulis di instruksi Project: "Repo nabilazhar19/serasa-skills, selalu dari cabang serasa-os, bukan master. Baca skills/serasa-os/SKILL.md di cabang itu sebelum kerja." Buka SKP-nya, lalu ketik `mulai <proyek>`. Jawab pertanyaan penanggung jawab dan target biaya.
2. **Kode.** `kode`, lalu `sync`. Sejak ini model, RAB, dan gambar memakai kode elemen yang sama.
3. **Putaran kerja.** Ubah model di SketchUp, `sync`, `terbit`, lalu lihat hasilnya di os.serasa.cloud. Minta modul kalau perlu (`rab`, `struktur`, `env`, `gambar`). Ulangi. Teknis modelnya Claude yang beresin, lu cukup lihat preview gambar kerjanya.
4. **Tahap.** Ketik `tahap` kapan saja. Claude menyebut posisi, apa yang kurang, lalu menanyakan satu hal. Urutannya arsitektur (analisis lingkungan boleh menyusul atau dilewati), struktur, MEP, bentrok, gambar kerja, finalisasi, RAB. Mau lanjut dulu? Bilang butir mana yang ditunda dan alasannya. Posisi yang sama tampil di os.serasa.cloud setelah `terbit`: layar proyek menampilkan 3D dengan satu baris posisi tahap; ketuk barisnya buat lihat butir yang belum lulus, ketuk butirnya buat lihat elemennya. Daftar ruang di Lihat dalam langsung terisi dari model; namanya ikut denah, dan yang tidak ada di denah memakai usulan AI.
5. **Sebelum dibangun.** `selisih`, putuskan tiap baris, terapkan, `cek`, `rilis`.
6. **Konstruksi.** Site manager membuka link konstruksi di HP: urutan kerja, perubahan yang wajib dibaca, lihat dalam dan ukur, catatan bertitik plus foto. Catatannya masuk ke PA dulu. Yang tampil di sana selalu versi terakhir yang disahkan PA di tab Log; hasil `terbit` yang lebih baru belum kelihatan. Revisi diberi nomor R-001 dst.
7. **Serah terima.** Rilis terakhir dikunci, link klien dicabut atau dibiarkan sesuai keputusan.

Proyek yang masuk di tengah (sudah ada 3D, DED, atau RAB) mulai dari langkah 1 juga; audit yang menentukan loncat ke langkah berapa. Rinciannya di `alur.md` dan `skenario.md`.

## Yang sudah jalan dan yang belum

| Bagian | Keadaan |
|---|---|
| Audit folder, kartu, tanya data | jalan |
| Kode tipe, sync, QA (plugin Serasa 0.8) | jalan; teruji penuh di RPC, di proyek lain baru perintah baca |
| RAB (serasa-3drab 2.9.1, panduan 2.6.1 FRS), Env (serasa-env 1.0) | jalan |
| Checklist 7 tahap (`tahapan.py`) dan hitungan tulangan (`tulangan.cjs`) | jalan sejak 22 Des, dipakai di Andara House sejak 23 Des. Kolom, balok, sloof, pelat, pondasi, tangga lurus, dan pelat sebagai pengikat gempa sudah; dinding pengisi belum. Rumus yang belum dicocokkan ditandai di `rujukan-struktur.md` |
| Struktur (serasa-strfast) | jalan untuk rumah sederhana |
| Gambar (serasa-gambar 3.0, 30 Des) | cara gambar, pustaka simbol, checklist, dan pemeriksanya jadi, dengan contoh denah, atap, potongan, produk sanitair, tangga, dan talang; belum ada contoh tampak, situasi, finishing, plafon, dapur, kusen, struktur, BBS, dan MEP |
| Pemeriksa logika konstruksi (`cek_logika.cjs`, 30 Des) | jalan sendiri lewat `tahapan.py` tiap model berubah |
| Analisis wajib (`analisis.py`, 31 Des) | jadi dan diuji di model Andara 29 Des. Pembagian effort medium dan MAX diuji dulu di satu grup lembar proyek berikutnya |
| Layar 3D baru di os.serasa.cloud (7 tahap, catatan bertitik, log perubahan, lihat dalam, ukur, lapisan, gambar kartu) | terpasang di situs sejak 24 Des; halaman tim belum dicek AI karena di balik login |
| Viewport lima mode di os.serasa.cloud | jalan sejak 21 Des. Datanya dari `terbit`; dua rilis terakhir disimpan |
| Viewport lokal (localhost 8765 dan 8766) | tidak dipakai lagi dan tidak ada di menu. Server lokalnya masih dipakai di balik layar untuk hitung RAB (push Sheet) dan menyiapkan analisis Env |
| Link klien Env di klien.serasa.cloud | isinya dari `env_web.py` dan `Serasa.terbit(klien: true)`; terpasang, tapi belum ada proyek yang mengirim hasil Env |

## Kalau ada yang tidak beres

| Keluhan | Cek |
|---|---|
| Menu Serasa dobel atau masih ada menu lama | SketchUp belum dibuka ulang sejak plugin dipasang |
| "belum tersambung" waktu `terbit` | buat token di https://os.serasa.cloud/sambung, lalu Extensions > Serasa > Sambungkan |
| Proyek tidak muncul di os.serasa.cloud | proyek itu belum pernah `terbit` |
| "Model 3D belum diterbitkan" | `sync` dulu dengan `"dashboard": {"per_elemen": true}` di `serasa.json`, baru `terbit` |
