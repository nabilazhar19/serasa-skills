# Cara pakai Serasa OS

Untuk orang (arsitek, drafter, site manager) dan untuk agen yang menjelaskan ke mereka. Status per 21 Des 2026.

## Sekali per komputer

| Langkah | Cara | Tanda berhasil |
|---|---|---|
| 1. Repo | folder `~/serasa-skills` (Mac) di cabang `serasa-os` | `AGENTS.md` ada di dalamnya |
| 2. Plugin SketchUp | minta Claude "pasang Serasa di SketchUp" (menjalankan `Serasa.install` dari repo) | menu Extensions > Serasa > Status menampilkan Serasa, RAB, Env, MCP, Python |
| 3. MCP for SketchUp | pasang sekali dari Extension Warehouse, isi token di aplikasi Claude | menyala sendiri tiap SketchUp dibuka (dinyalakan plugin Serasa) |
| 4. Skill | skill `serasa-os` tersimpan di akun Claude | muncul di daftar skill |

Di folder Plugins SketchUp cuma ada satu file Serasa: `serasa_core.rb`. Dia memuat RAB, Env, Archviz, dan perbaikan Curic dari folder bersama. Plugin Serasa lama dipindah otomatis ke `SerasaRAB/plugin_lama/`.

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
| `status` | baca kartu saja | 8 baris: modul, angka utama, yang ditunggu |
| `kode` | beri kode tipe ke elemen (coba dulu tanpa menulis, tulis setelah lu setuju) | daftar elemen yang belum berkode |
| `sync` | `Serasa.sync`: model ke data proyek, RAB, dan besi | yang berubah, angka sebelum dan sesudah |
| `rab`, `struktur`, `env`, `gambar` | jalankan modul itu dari data proyek | hasil modul dan viewport-nya |
| `selisih` | bandingkan model, RAB, dan DED | Sheet selisih, satu baris satu keputusan |
| `cek` | QA gerbang yang sedang aktif | lolos atau daftar yang harus dibereskan |
| `rilis` | kunci versi untuk konstruksi dan kirim ke serasa.cloud | link os.serasa.cloud (belum jalan, lihat bawah) |
| `link klien` | buat link rahasia analisis lingkungan | link klien.serasa.cloud (belum jalan) |

## Dari awal sampai akhir

1. **Buka.** Buat Project Claude untuk proyek itu, buka SKP-nya, ketik `mulai <proyek>`. Jawab pertanyaan penanggung jawab dan target biaya.
2. **Kode.** `kode`, lalu `sync`. Sejak ini model, RAB, dan gambar memakai kode elemen yang sama.
3. **Putaran kerja.** Ubah model di SketchUp, `sync`, lihat angkanya. Minta modul kalau perlu (`rab`, `struktur`, `env`, `gambar`). Ulangi.
4. **Gerbang.** `cek` di akhir tiap tahap (G0 brief, G1 konsep, G2 skematik, G3 pengembangan, G4 DED).
5. **Sebelum dibangun.** `selisih`, putuskan tiap baris, terapkan, `cek`, `rilis`.
6. **Konstruksi.** Site manager membuka os.serasa.cloud di HP: tahap kerja, gambar per tahap, centang, catatan. Revisi diberi nomor R-001 dst.
7. **Serah terima.** Rilis terakhir dikunci, link klien dicabut atau dibiarkan sesuai keputusan.

Proyek yang masuk di tengah (sudah ada 3D, DED, atau RAB) mulai dari langkah 1 juga; audit yang menentukan loncat ke langkah berapa. Rinciannya di `alur.md` dan `skenario.md`.

## Yang sudah jalan dan yang belum

| Bagian | Keadaan |
|---|---|
| Audit folder, kartu, tanya data | jalan |
| Kode tipe, sync, QA (plugin Serasa 0.4) | jalan; teruji penuh di RPC, di proyek lain baru perintah baca |
| RAB (serasa-3drab 2.9), Env (serasa-env 1.0) | jalan |
| Struktur (serasa-strfast), Gambar (serasa-gambar 2.0) | jalan untuk rumah sederhana; lembar pola lantai, kamar mandi, kusen, MEP, BBS belum |
| Viewport lima mode | prototipe (artifact Claude), belum di os.serasa.cloud |
| os.serasa.cloud, klien.serasa.cloud | terpasang, isinya masih halaman sementara |
| `rilis`, `link klien` dari sync | belum dibuat |
