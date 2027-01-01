# Waktu dan pemakaian

Patokan dari pengukuran di Mac M5, video 60 detik, resep sudah ada:

| Kerjaan | Lama | Pemakaian Claude |
|---|---|---|
| Isi `sop.js` + periksa | 3 menit | paling besar, tulisannya sekitar 3 KB |
| Foto gaya | 12 detik | satu gambar lembar kontak |
| Narasi Gero | 22 detik | satu perintah |
| Waktu + campuran | 2 detik | satu perintah |
| Render final | 9 menit | nol, jalan di Mac |
| Gabung + potongan reels | 3 detik per berkas | satu perintah |

Resep baru: 30 sampai 60 menit per keluarga, sekali saja.

## Aturan hemat
- **Chat baru per SOP atau per kelompok SOP.** Chat panjang dibaca ulang tiap balasan. Keadaannya ada di katalog, jadi tidak ada yang hilang.
- **Batch per keluarga.** Empat SOP kolom dalam satu chat jauh lebih murah daripada empat chat yang masing-masing baca mesin.
- **Model dan effort:** isi data pakai Sonnet atau effort Medium ke bawah. Opus cuma buat resep baru atau pose yang bermasalah.
- **Jangan baca** `mesin.js`, `resep/*.js`, pak aset, atau seluruh `daftar-sop.js`. Pakai `daftar-resep`, `cek-sop`, dan `grep` satu kode.
- **Gambar:** lihat `foto/lembar.jpg` sekali. Jangan buka foto satu-satu kecuali ada yang aneh.
- **Revisi satu shot** cuma render shot itu (sekitar 40 detik). Ganti tulisan, kamera, atau suara di satu shot tidak mengulang shot lain.
- Matikan konektor yang tidak dipakai di chat produksi.
- Render panjang dimulai sekali, lalu cek lagi sesudah 5 menit, bukan tiap beberapa detik.
