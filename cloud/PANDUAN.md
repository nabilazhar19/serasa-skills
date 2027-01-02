# serasa.cloud: panduan pasang

Satu Worker Cloudflare bernama `serasa-os` melayani dua alamat:

| Alamat | Untuk | Penjaga |
|---|---|---|
| `os.serasa.cloud` | tim kantor: halaman depan, lima mode, catatan, centang, link klien | Cloudflare Access, login kode ke email |
| `klien.serasa.cloud/<proyek>-<kode acak>` | klien satu proyek, isinya analisis lingkungan saja | kode acak 16 huruf/angka yang tidak bisa ditebak |

`env.serasa.cloud` yang sekarang tetap jalan dengan kode proyek sampai link klien di sini dipakai. Setelah itu baru dialihkan.

**Status: viewport jalan sejak 21 Des 2026.** `os.serasa.cloud` menampilkan halaman depan dan lima mode; datanya dari rilis yang dikirim `Serasa.terbit`. Halaman klien di `klien.serasa.cloud` masih sementara.

## Yang ada di akun Cloudflare

Semuanya di akun `nabilazhar19@gmail.com` (account `de96c553c5d481e0c490a912f9316662`), zone `serasa.cloud`.

| Barang | Nama | ID / isi | Status |
|---|---|---|---|
| Worker | `serasa-os` | kode di `src/index.ts`, aset di `public/`; workers.dev dan preview URL dimatikan | terpasang |
| Custom domain | `os.serasa.cloud`, `klien.serasa.cloud` | DNS dan sertifikat dibuat otomatis | terpasang |
| D1 | `serasa-os` | `2386b8dd-6420-41a2-a6bc-cfc162876678`, lokasi APAC; skema `0001_awal.sql` sudah jalan dan tercatat di `d1_migrations` | terpasang |
| R2 | `serasa-os-berkas` | lokasi APAC; berkas rilis per proyek: `proyek/<id>/rilis/<rilis>/...` | terpasang, masih kosong |
| Access | aplikasi "Serasa OS" untuk `os.serasa.cloud` | app `ab3c907f-7304-46b0-8fe8-73085e1c2973`, sesi 30 hari (720 jam). AUD-nya ada di `ACCESS_AUD` di `cloudflare.config.ts` | terpasang |
| Kebijakan Access | "Tim Serasa" (bisa dipakai ulang) | `553959f1-0eae-440d-9d8c-12461687de8d`: Allow, email `nabilazhar19@gmail.com` dan `tim.serasa.architect@gmail.com` | terpasang |
| Service token | `serasa-sync` | untuk sync di komputer kantor mengirim rilis | **belum dibuat**, lihat di bawah |

Tidak ada yang menyentuh Worker lama (`serasa-env`, `outing-serasa`, `serasa-si-ai`, `serasa-whatsapp-cs`) atau aplikasi Access Financial Tracker.

### Siapa buka apa

| Orang | Caranya |
|---|---|
| Tim Serasa | login Access di `os.serasa.cloud` dengan akun bersama `tim.serasa.architect@gmail.com` (dan `nabilazhar19@gmail.com`), sesi 30 hari |
| Site manager, mandor, tukang | link `klien.serasa.cloud/<slug>-<token>` peran `lapangan`: 3D, urutan kerja, perubahan yang sudah disahkan, catatan bertitik dan foto. Tanpa harga |
| Klien | link yang sama, peran `klien`: halaman analisis lingkungan |

Link dibuat dari tombol "Bikin link" di halaman depan dan dashboard proyek, atau di `os.serasa.cloud/tautan` (POST `/api/proyek/<id>/tautan` dengan `peran`, `label`, `pin` opsional). Peran `lapangan` membaca rilis `viewport`, peran `klien` membaca rilis `env`.

Harga dibuang di Worker (`bersihHarga`) sebelum berkas dikirim ke peran lapangan: `h`, `t`, `up` per baris RAB, lalu `analisa`, `rekap`, `total`, `batas` dan `target` tiap gedung di `proyek.json`, serta `nilai` tiap tahap di `konstruksi.json`. Daftar berkas yang boleh dibuka peran lapangan ditutup di `BERKAS_LAPANGAN`; berkas modul baru harus ditambahkan di sana dulu, supaya modul baru tidak diam-diam membocorkan harga. `tahapan.json` (checklist perencanaan) sengaja tidak didaftarkan: cuma buat tim.

PIN opsional per link: 4-8 angka, disimpan sebagai sidik SHA-256 bergaram token, kuki 60 hari per perangkat, dan dikunci 15 menit setelah 10 kali salah.

### Token terbit

Komputer kantor mengirim rilis dengan token terbit, bukan login Access:

1. Orang kantor membuka `https://os.serasa.cloud/sambung` (sudah lewat Access), tekan Buat token. Token tampil sekali.
2. Di SketchUp: Extensions > Serasa > Sambungkan ke serasa.cloud, tempel token. Tersimpan di `SerasaRAB/cloud.json` (mode 600) di komputer itu.
3. `Serasa.terbit` mengirim ke `https://klien.serasa.cloud/_terbit/...` dengan `Authorization: Bearer <token>`.

Kiriman lewat host klien, bukan host tim, karena `os.serasa.cloud` dijaga Cloudflare Access untuk **semua** jalurnya dan penjagaan itu sengaja tidak dilonggarkan. Yang disimpan di D1 cuma sidik SHA-256 token, jadi token aslinya tidak bisa dibaca lagi dari mana pun. Mencabut token: `POST /api/token/<id>/cabut` lewat Claude.

### Kenapa service token Access belum dibuat

Rahasia service token cuma ditampilkan sekali saat dibuat, dan harus langsung disimpan di config sync komputer kantor. Sync yang mengirim rilis ke `/api/terbit` belum ada, jadi belum ada tempat aman untuk rahasianya. Token dibuat bersamaan dengan fitur terbit di sync, oleh Nabil di dashboard:

1. Zero Trust › Access › Service credentials › Service tokens › Create: nama `serasa-sync`, masa berlaku 1 tahun.
2. Salin Client ID dan Client Secret langsung ke config sync di komputer kantor. Jangan ke chat, repo, atau Drive.
3. Access › Applications › Serasa OS › Policies › Add: nama "Sync", Action **Service Auth**, Include Service Token `serasa-sync`.
4. Worker mengenali token ini sebagai `mesin:<Client ID>`: boleh terbit rilis, tidak boleh membuat atau mencabut link klien.

## Biaya

Semua masih di paket gratis:

| Layanan | Batas gratis | Kalau lewat |
|---|---|---|
| Workers | 100.000 permintaan per hari, 10 ms CPU per permintaan | Workers Paid US$5 per bulan |
| D1 | 5 GB, 5 juta baris dibaca dan 100.000 baris ditulis per hari | ikut Workers Paid |
| R2 | 10 GB per bulan, 1 juta tulis dan 10 juta baca per bulan, unduh gratis | US$0,0185 per GB per bulan di atas 10 GB |
| Access | 50 orang | paket berbayar Zero Trust |

Login kantor memakai satu akun bersama, jadi hitungannya baru 2 orang dari 50.

## Yang sudah dikerjakan Nabil (18 Des 2026)

1. R2 diaktifkan.
2. `tim.serasa.architect@gmail.com` jadi admin kedua akun Cloudflare.
3. Repo GitHub `nabilazhar19/serasa-skills` jadi privat.

## Cara pasang yang dipakai

Pemasangan pertama (18 Des 2026) dikerjakan Claude lewat API Cloudflare, dengan izin Nabil:

1. Buat R2 `serasa-os-berkas` dan D1 `serasa-os`, jalankan `migrations/0001_awal.sql`, catat di tabel `d1_migrations`.
2. Buat kebijakan Access "Tim Serasa" dan aplikasi "Serasa OS", salin AUD ke `cloudflare.config.ts`.
3. `npm test` (18 lolos), `npm run check` (bersih), `npx cf build`.
4. Unggah aset dan bundle hasil build (hash SHA-256 dicek sama dengan hasil build lokal), matikan workers.dev, pasang dua custom domain.

Deploy berikutnya cukup dari folder ini:

```bash
cd cloud
npm ci
npm test                    # semua uji harus lolos
npm run check               # format, lint, dan tipe harus bersih
npx cf auth login --no-browser   # sekali per komputer; Nabil membuka link yang muncul dan menyetujui
npx cf deploy --dry-run
# kalau ada file baru di migrations/: cadangkan dulu, migrasi, baru deploy
npx cf d1 migrations apply 2386b8dd-6420-41a2-a6bc-cfc162876678
npx cf deploy
```

### Mengubah database

1. Cadangkan sebelum migrasi: export D1 `serasa-os` jadi SQL dan simpan di luar repo (isinya data proyek). Catat juga jam mulainya: D1 punya Time Travel, jadi database bisa dikembalikan ke menit itu.
2. Cocokkan jumlah baris tiap tabel di cadangan dengan database.
3. Jalankan migrasi, lalu deploy. `0004_bersama.sql` cuma menambah tabel dan kolom, jadi kode lama tetap jalan di antara dua langkah itu.
4. Cek halaman depan, satu proyek, satu link lapangan, dan satu link klien.

Terakhir dipasang 29 Des 2026 dari commit b01d99b, versi `f24d3776-77eb-4b93-8ce5-b60c03461144`: cuma `app.js` yang berubah (tombol sembunyikan perabot), tanpa perubahan database. Versi sebelumnya `a1e08b53-1afb-4c5d-9bbf-34ca6f11ebfb`.

Pemasangan 24 Des 2026 lewat API (tanpa login `cf`), kode dari commit 6aeffa0, versi `a1e08b53-1afb-4c5d-9bbf-34ca6f11ebfb`. Cadangan D1 ada di R2 `cadangan/d1-serasa-os-20261224-sebelum-0005.json`, versi sebelumnya `7073cfb5-83b2-402d-bc31-727b0f00dcbd` masih bisa diaktifkan lagi lewat deployments (link lapangan lalu menampilkan rilis terbaru lagi, termasuk yang belum disahkan). Bundle cukup dikirim bedanya saja dari isi yang sedang hidup (`workers/scripts/serasa-os/content/v2`), asal SHA-256 hasilnya sama dengan `cf build`. Isi `app.js` yang hidup bisa dicocokkan lewat `https://klien.serasa.cloud/_app/app.js`.

### Coba di komputer sendiri

`node cloud/uji/lokal.mjs` menjalankan Worker, D1, dan R2 tiruan: alamat tim di port 7001, alamat link di 7002. Dipakai menguji web dan `terbit.py` tanpa menyentuh situs.

Kalau aplikasi Access dibuat ulang, AUD berubah: ganti `ACCESS_AUD` lalu deploy lagi. Selama AUD tidak cocok, semua permintaan ke os.serasa.cloud ditolak.

## Cek setelah pasang

| Cek | Hasil yang benar | 18 Des 2026 |
|---|---|---|
| Buka `https://os.serasa.cloud` tanpa login | dialihkan ke halaman login Cloudflare Access | lolos |
| Login dengan email tim, buka `/api/saya` | `{"akun": "<email>", "jenis": "orang"}` | menunggu Nabil login |
| Buka `https://klien.serasa.cloud` | halaman "Halaman klien Serasa", tanpa daftar proyek | lolos |
| Link dengan kode salah, berkas yang tidak ada, atau jalur selain `data/` | "Link ini tidak aktif." (404), sama persis untuk semua | lolos |
| Rilis env uji + link uji, buka halaman dan `data/env.json` | halaman proyek itu saja dan berkasnya | lolos |
| Nama proyek di link salah tapi kode benar | dialihkan ke alamat yang benar | lolos |
| Cabut link uji, buka lagi | "Link ini tidak aktif." | lolos |

Data uji sudah dihapus lagi; D1 dan R2 kosong.

## Cara kerja singkat

- **Rilis.** Sync di komputer kantor mengunggah berkas satu per satu ke `PUT /api/terbit/<proyek>/<modul>/<rilis>/<berkas>`, lalu `POST .../selesai`. Rilis baru aktif hanya kalau semua berkas yang disebut sudah ada. Per proyek dan modul disimpan 2 rilis terakhir, yang lebih lama dihapus dari R2.
- **Link klien.** Dibuat orang (bukan mesin) dari `POST /api/proyek/<id>/tautan`. Link selalu menampilkan rilis env terbaru proyek itu. Bisa dicabut kapan saja, dan bisa diberi tanggal kedaluwarsa.
- **Keamanan.** Data proyek tidak pernah ada di aset statis. Setiap permintaan lewat Worker dulu. Token salah, dicabut, dan kedaluwarsa dijawab sama persis supaya tidak ada yang bisa menebak proyek mana yang ada. Halaman klien tidak diindeks mesin pencari dan tidak mengirim alamat asal.
- **Login.** Worker memeriksa ulang tanda tangan JWT Access (aud, iss, exp, kunci publik tim), jadi tetap aman kalau aturan Access salah setel.

## Pemeliharaan

| Kapan | Apa |
|---|---|
| sebelum 8 Okt 2027 | perpanjang domain `serasa.cloud` di CV Jogjacamp (registrar). Nyalakan perpanjangan otomatis di sana |
| tiap ganti orang kantor | ganti daftar email di kebijakan Access "Tim Serasa" |
| kalau service token bocor | buat token baru, ganti di config sync komputer kantor, hapus token lama |
| tiap bulan | lihat pemakaian di dashboard (Workers, D1, R2). Ambil Workers Paid kalau mendekati batas |
