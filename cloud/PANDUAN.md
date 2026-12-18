# serasa.cloud: panduan pasang

Satu Worker Cloudflare bernama `serasa-os` melayani dua alamat:

| Alamat | Untuk | Penjaga |
|---|---|---|
| `os.serasa.cloud` | tim kantor: halaman depan, lima mode, catatan, centang, link klien | Cloudflare Access, login kode ke email |
| `klien.serasa.cloud/<proyek>-<kode acak>` | klien satu proyek, isinya analisis lingkungan saja | kode acak 16 huruf/angka yang tidak bisa ditebak |

`env.serasa.cloud` yang sekarang tetap jalan dengan kode proyek sampai link klien di sini dipakai. Setelah itu baru dialihkan.

## Yang dibuat di akun Cloudflare

Semuanya di akun `nabilazhar19@gmail.com` (account `de96c553c5d481e0c490a912f9316662`), zone `serasa.cloud`.

| Barang | Nama | Isi |
|---|---|---|
| Worker | `serasa-os` | kode di `src/index.ts`, aset di `public/` |
| Custom domain | `os.serasa.cloud`, `klien.serasa.cloud` | DNS dibuat otomatis saat deploy |
| D1 | `serasa-os` | daftar proyek, rilis, link klien, catatan, centang, log (`migrations/`) |
| R2 | `serasa-os-berkas` | berkas rilis per proyek: `proyek/<id>/rilis/<rilis>/...` |
| Access | aplikasi "Serasa OS" untuk `os.serasa.cloud` | izinkan `nabilazhar19@gmail.com` dan `tim.serasa.architect@gmail.com`, sesi 30 hari |
| Service token | `serasa-sync` | dipakai sync di komputer kantor untuk mengirim rilis. Rahasianya disimpan di config lokal, tidak di repo atau chat |

Tidak ada yang menyentuh Worker lama (`serasa-env`, `outing-serasa`, `serasa-si-ai`, `serasa-whatsapp-cs`) atau aplikasi Access Financial Tracker.

## Biaya

Semua masih di paket gratis:

| Layanan | Batas gratis | Kalau lewat |
|---|---|---|
| Workers | 100.000 permintaan per hari, 10 ms CPU per permintaan | Workers Paid US$5 per bulan |
| D1 | 5 GB, 5 juta baris dibaca dan 100.000 baris ditulis per hari | ikut Workers Paid |
| R2 | 10 GB per bulan, 1 juta tulis dan 10 juta baca per bulan, unduh gratis | US$0,0185 per GB per bulan di atas 10 GB |
| Access | 50 orang | paket berbayar Zero Trust |

Login kantor memakai satu akun bersama, jadi hitungannya baru 2 orang dari 50.

## Langkah Nabil (sekali, sekitar 10 menit)

1. **Aktifkan R2.** Dashboard Cloudflare › Storage & databases › R2 › Overview, ikuti checkout. Cloudflare minta kartu atau PayPal walaupun pemakaiannya gratis. Tagihan tetap Rp0 selama di bawah 10 GB.
2. **Tambah admin kedua.** Manage Account › Members › Invite, isi `tim.serasa.architect@gmail.com`, peran Super Administrator. Buka email undangannya dari akun tim.serasa lalu terima.
3. **Repo GitHub jadi privat.** github.com/nabilazhar19/serasa-skills › Settings › General › Danger Zone › Change visibility › Private.
4. Kabari Claude: "pasang serasa.cloud".

## Langkah pasang (dikerjakan Claude setelah diizinkan)

```bash
cd cloud
npm ci
npm test                    # 18 uji harus lolos
npm run check               # format, lint, dan tipe harus bersih
npx cf auth login --no-browser   # Nabil membuka link yang muncul dan menyetujui
npx cf deploy --dry-run
npx cf deploy               # membuat D1 dan R2 kalau belum ada, memasang dua custom domain
npx cf d1 migrations apply <ID D1>   # ID dari keluaran deploy; tulis juga ke bindings.d1({ id }) di cloudflare.config.ts
```

Lalu di Zero Trust:

1. Access › Applications › Add › Self-hosted: nama "Serasa OS", domain `os.serasa.cloud`, sesi 30 hari.
2. Kebijakan "Tim Serasa": Allow, Emails `nabilazhar19@gmail.com` dan `tim.serasa.architect@gmail.com`.
3. Service token `serasa-sync`, lalu kebijakan "Sync": Service Auth, token itu.
4. Salin Application Audience (AUD) Tag ke `ACCESS_AUD` di `cloudflare.config.ts`, lalu `npx cf deploy` lagi. Selama nilainya belum diisi, semua permintaan ke os.serasa.cloud ditolak.

## Cek setelah pasang

| Cek | Hasil yang benar |
|---|---|
| Buka `https://os.serasa.cloud` di jendela samaran | halaman login Cloudflare Access minta email |
| Login dengan email tim, buka `/api/saya` | `{"akun": "...", "jenis": "orang"}` |
| Buka `https://klien.serasa.cloud` | halaman "Halaman klien Serasa", tanpa daftar proyek |
| Terbitkan rilis env uji, buat link, buka di HP | halaman proyek itu saja |
| Cabut link uji, buka lagi | "Link ini tidak aktif" |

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
