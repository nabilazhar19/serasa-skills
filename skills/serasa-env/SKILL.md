---
name: serasa-env
description: Analisis lingkungan bangunan format PT Serasa Rancang Indonesia dari model SketchUp — sun study, suhu permukaan, suhu operative per ruang, daylight, angin & ventilasi, energi (OTTV/RTTV) — di Viewport Analisis Lingkungan lokal (http://localhost:8766). Gunakan untuk analisis bioklimatik/pasif, kenyamanan termal, atau iterasi desain dari SKP.
---

# Serasa Env — Viewport Analisis Lingkungan

Hasil: **Viewport Analisis Lingkungan** lokal (`http://localhost:8766`) untuk satu proyek. Isinya model 3D/denah/potongan dan 6 tab (Matahari, Permukaan, Operative, Cahaya, Angin, Energi) dengan temuan, laporan per ruang, dan ekspor PNG. Semua hasil juga diringkas ke `<proyek>/_serasa_env/results/` untuk laporan agen. Perhitungan berjalan di browser pengguna. Agen menyiapkan data, mengecek kewajaran, dan melapor.

## Aturan keras (semua agen: Claude, Codex, ChatGPT, dll.)

1. **Viewport dikunci.** Tata letak, gaya, font, warna, perilaku, dan kode viewport (`viewport/`), `scripts/`, `data/`, plugin, serta salinan terpasangnya di folder bersama `SerasaEnv` dan Plugins SketchUp **tidak boleh diubah**. `T check` harus `kunci versi resmi 1.0: OK`. Bila tidak, jalankan `SerasaEnv.install_plugin` atau `scripts/setup.py` untuk mengembalikan file resmi. Ada bug atau fitur kurang → selesaikan dengan alat yang ada, lalu laporkan di akhir sebagai usulan. Jangan menambal, jangan membuat halaman/skrip analisis sendiri.
2. **Model SketchUp tidak diubah.** Tag, visibilitas, geometri, dan material tetap. Pengecualian elemen hanya lewat `exclude_tags`/`ignore_tags` dan koreksi kelas (`T override`), yang disimpan di data proyek.
3. **File hanya di `<proyek>/_serasa_env/`.** Ditimpa, bukan versi-versian. Jangan membuat folder `output`, venv, atau memasang library (skill hanya butuh Python 3.8+ pustaka standar).
4. **Token MCP SketchUp milik pengguna.** Jangan meminta, menampilkan, atau menulis token ke file mana pun. Bila MCP menolak karena token, beri tahu pengguna untuk mengisinya sendiri di konfigurasi MCP.
5. **Angka tidak masuk akal = periksa dulu, jangan dilaporkan** (lihat [laporan](references/laporan.md#cek-kewajaran)).

`T` = `python3 <SerasaEnv>/viewport/tools.py` (Windows `py -3`), dengan `<SerasaEnv>` = `~/Library/Application Support/SerasaEnv` (Mac) atau `%APPDATA%\SerasaEnv` (Windows). Dari SketchUp: `SerasaEnv.run_tools([...], wait: true)` menjalankan perintah yang sama dengan Python yang benar.

## Alur kerja

### 0. Cek akses SketchUp (MCP)
Pastikan ada alat MCP SketchUp yang bisa menjalankan Ruby (`eval_ruby`, mis. sketchup-mcp2). Cukup cek alatnya ada dan menjawab: `Sketchup.version`. Ada varian yang butuh token dan ada yang tidak. Bila tidak ada MCP: minta pengguna memasangnya, atau pakai Ruby Console SketchUp (pengguna menempel perintah satu baris yang kamu berikan). Tanpa SketchUp sama sekali, alur berhenti di sini.

### 1. Tanyakan nama proyek lalu validasi — selalu, sebelum langkah lain
Tanyakan: **"Proyek apa yang akan dianalisis?"** Setelah dijawab:
- `SerasaEnv.check` (atau `Sketchup.active_model.path/title` bila plugin belum ada) → path model aktif, judul, folder proyek.
- **Folder proyek** (`project`, yaitu folder .skp, atau induknya bila .skp ada di subfolder `SKP/`, `3D/`, `model/`) harus memuat nama/kode proyek yang disebut pengguna.
- **Judul SketchUp** (nama file .skp) harus sesuai nama proyek.
- Tidak cocok, model belum disimpan, atau ada beberapa model terbuka → berhenti dan minta pengguna membuka/menyimpan model yang benar. Jangan menganalisis model lain.

### 2. Pasang/cek plugin (otomatis)
`defined?(SerasaEnv) ? SerasaEnv::VERSION : 'belum'`. Bila `belum` atau < 1.0: `load "<folder skill>/scripts/skp_env.rb"; SerasaEnv.install_plugin`. Perintah ini menjalankan `scripts/setup.py`: plugin ke semua versi SketchUp, viewport/skrip/data ke folder bersama, Python dicatat di `env.json`. Agen di cloud: salin folder skill ke folder proyek yang terhubung, lalu `load` dari sana. **Jangan menempel isi skrip ke eval_ruby.** Tanpa Python: minta pengguna klik dua kali `setup.command` (Mac) / `setup.bat` (Windows). Lalu `T check`.

### 3. Tentukan elemen yang ikut analisis
`SerasaEnv.tags` → daftar Tag + visibilitas + jumlah objek. Tag tersembunyi otomatis tidak ikut. Usulkan ke pengguna dalam satu pertanyaan:
- `exclude_tags` (tidak diekspor sama sekali): semua tag struktur dan MEP, massa studi, gambar 2D. Analisis memakai model arsitektur saja. Pelat yang jadi satu-satunya lantai atau atap tetap diikutkan supaya ruangnya tertutup.
- `ignore_tags` (diekspor tapi diabaikan sebagai bukan bangunan): furnitur, dekor, sanitair, vegetasi, entourage. Kata kunci umum (FURN, DECOR, VEGET, PERABOT, LAMP, dll.) sudah otomatis. Sebutkan hanya Tag spesifik proyek.
Lanskap/jalan/kontur/mobil/pohon di level atas sudah disaring plugin.

### 4. Ekspor, siapkan, buka viewport
```
SerasaEnv.export(exclude_tags: [...])                       # -> _serasa_env/<nama>_model3d.json + leaf_meta.json
T init --project DIR --title "0114 · JRM House" --export <nama>_model3d.json --lat .. --lon .. --ignore-tags "Tag A" "Tag B"
T prepare --project DIR                                      # klasifikasi elemen + model analisis
T open --project DIR                                         # server 8766 + browser (pindah proyek otomatis)
T status --project DIR --message "Model siap, cek elemen"    # tiap langkah besar, satu baris
```
Laporkan hasil `prepare`: jumlah elemen, level FFL, jumlah "perlu konfirmasi". Level harus masuk akal (mis. [800, 3800]). Bila tidak, periksa Tag yang ikut.

### 5. Konfirmasi elemen (langkah "Siapkan" di viewport)
Pengguna mengecek elemen ber-keyakinan sedang/rendah di viewport (kaca/jendela bisa dibuka, roster/porositas, pintu, atap, dinding). Agen: `T elements --project DIR --need` untuk ringkasan. Catatan pengguna (tombol **Catatan**) dikerjakan dengan `T notes` → `T override --eid .. --cls ..` (atau `--porosity`, `--operable ya|tidak`, `--construction`) → `T note-done --id N --reply "..."`. Kelas dan aturannya: [klasifikasi](references/klasifikasi.md).

### 6. Nama ruang
Ruang dideteksi otomatis di viewport (potongan denah +1,2 m). Yang belum bernama: **Ruang 1, 2, 3 …** (Lt.1 dulu, terluas dulu). Minta pengguna: **"Kalau ada gambar denah, kirim saja supaya nama ruang saya sesuaikan."** Dengan denah: `T rooms --project DIR` (id, lantai, luas, pusat dalam mm koordinat model) → cocokkan dengan denah (posisi relatif, luas, lantai) → `T room-name --project DIR --map nama.json` (`{id: nama}`). Laporkan ruang denah yang tidak terdeteksi atau tergabung. Penyebab biasanya bukaan tanpa daun/dinding di model; laporkan, jangan ubah model.

### 7. Lokasi, utara, iklim
Di viewport, langkah **Siapkan › Lokasi & iklim**: koordinat (tempel dari peta), arah utara (default +Y model = utara, `north_ok` false sampai dikonfirmasi), EPW (daftar 130 stasiun TMYx Indonesia urut terdekat, unduh sekali klik). Tanyakan koordinat site dan arah utara bila belum ada. Jangan menganggap utara benar tanpa konfirmasi. Sebutkan asumsinya di laporan.

### 8. Analisis & laporan
Pengguna/agen menjalankan tiap tab (Hitung/Simulasi). Skenario default dan metodenya: [metode](references/metode.md). Lalu `T results --project DIR` → cek kewajaran → laporkan sesuai [laporan](references/laporan.md): temuan utama per tab, ruang bermasalah, asumsi (utara, EPW, skenario bukaan, bangunan tetangga belum dimodelkan), dan iterasi yang disarankan. Sebutkan `http://localhost:8766`. Gambar untuk presentasi: tombol **PNG** di viewport. `T status --project DIR --message "Selesai" --stage selesai`.

### 9. Model berubah / iterasi
SKP disimpan ulang atau desain diiterasi → ulangi langkah 4 (`export` → `init --export <nama baru>` bila nama file berubah → `prepare`). Koreksi elemen, nama ruang, lokasi, dan EPW tetap tersimpan di `env_project.json`/`env_overrides.json`. Iterasi termal dibandingkan lewat panel iterasi di tab Operative. Cara kerja viewport dan perintah lengkap: [viewport](references/viewport.md). Masalah umum: [troubleshooting](references/troubleshooting.md).

### 10. Kirim ke serasa.cloud
Kalau proyeknya punya folder `_serasa/`: `python3 <repo>/skills/serasa-os/scripts/env_web.py "<proyek>/_serasa"` menyusun `env.json` dari `results/`. `terbit` biasa menampilkannya ke tim; halaman klien baru diperbarui dengan `Serasa.terbit(klien: true)`, setelah PA setuju hasilnya ditunjukkan ke klien.

## Hemat konteks
- Jangan menarik geometri atau JSON besar ke chat. Pakai ringkasan `prepare`, `elements --need`, `rooms`, `results`.
- Satu `eval_ruby` per langkah. Gunakan `wait: true` agar hasilnya kembali.
- Baca references sesuai langkah.
