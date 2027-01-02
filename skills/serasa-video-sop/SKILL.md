---
name: serasa-video-sop
description: Bikin video SOP konstruksi Serasa 3D 9:16 dari Katalog SOP yang sudah disetujui. Angkanya dari kamus SNI, adegannya dari resep siap pakai, dirender di Mac user. Gunakan saat user minta video, animasi, atau reel SOP, minta lanjut produksi katalog, menyetujui naskah atau foto gaya, atau minta nambah SOP, fakta SNI, atau resep adegan.
---

# Video SOP Serasa

Video 40 sampai 75 detik, satu pekerjaan lapangan, bahasa Indonesia santai (gua/lu). Satu SOP = satu berkas data `sop.js` sekitar 3 KB. Adegan, angka, suara, dan render sudah jadi perintah tetap. Kalau kamu sedang menulis kode adegan untuk SOP yang resepnya sudah ada, berhenti: itu salah jalan.

## Aturan tetap

1. **Cuma kerjakan SOP yang `setuju` di Katalog SOP.** Di luar itu tanya dulu.
2. **Semua angka dari kamus SNI** (`mesin/kamus/kamus-sni.js`), ditulis `{nama:argumen}`. Angka ketikan tangan ditolak pemeriksa. Fakta yang belum dicocokin ke edisi yang berlaku menahan SOP di checkpoint pertama. Lihat `acuan/sni.md`.
3. **Berhenti di dua checkpoint user:** Naskah, lalu Foto gaya. Render final baru jalan sesudah Foto gaya disetujui.
4. **Foto gaya = 5 atau 6 foto adegan terpenting**, bukan video preview.
5. **Render cuma di Mac user**, lewat ego lite. Cloud cuma buat nulis data, cek gerak, dan gambar kecil (lebar 400 ke bawah).
6. **Cek gerak harus LULUS** sebelum foto dikasih: tidak ada tangan nembus, jari macet, atau sendi di luar batas.
7. Suara: Google AI Studio, **Gero**. Kalau tidak ketemu, tanya, jangan diganti diam-diam.
8. Nama perusahaan atau proyek tidak dikirim ke situs luar waktu ngambil aset.

## Lima tahap

| Tahap | Siapa | Selesai kalau |
|---|---|---|
| Fakta SNI | AI | `cek-sop` tidak ada GAGAL dan tidak ada TAHAN |
| Naskah | user setuju | tabel dari `--naskah` disetujui di chat |
| Foto gaya | user setuju | lembar foto disetujui atau revisinya beres |
| Render final | AI | semua shot ada, video + suara tersambung |
| Masuk katalog | AI | potongan reels, sampul, caption, checklist lapangan, video + laporan masuk Telegram |

Catat kemajuan tiap SOP di `alur/<kode>` pada basis data artefak katalog (bentuknya di `acuan/kerja-bareng.md`). Itu sekaligus checklist tugas AI dan laporan buat user.

## Perintah

Folder di Mac: `Documents/Video SOP Serasa/NN Judul/` (isi: `sop.js`, `foto/`, `suara/`, `shot/`, `keluar/`). Mesin: `_mesin/v2/`. Kalau folder mesin belum ada atau versinya lama, lihat "Pasang mesin".

```bash
# 1. data + naskah  (device_bash, dari folder _mesin/v2)
node alat/cek-sop.mjs "../../NN Judul"            # ringkas
node alat/cek-sop.mjs "../../NN Judul" --naskah   # tabel buat user
# 4. waktu + campuran suara
python3 suara/waktu.py "../../NN Judul" && python3 suara/campur.py "../../NN Judul"
```

```js
// 2, 3, 5. ego_run. Baca ego_guide dulu, sekali per chat
const K = await import('file:///Users/nabilazhar/Documents/Video%20SOP%20Serasa/_mesin/v2/ego.mjs'), E = { createTaskSpace, useTaskSpace, listTaskSpaces }, N = 'NN Judul';
await K.cek(E, N);      // cek gerak, sekitar 5 detik
await K.foto(E, N);     // 5-6 foto + foto/lembar.jpg, sekitar 12 detik. Cukup lihat lembarnya
await K.suara(E, N);    // narasi Gero → suara/narasi.wav, sekitar 25 detik
await K.render(E, N);   // render semua shot, jalan terus di halaman. Shot yang isinya sama tidak dirender ulang
await K.simpanShot(E, N); // ulangi sampai "render selesai"
await K.gabung(E, N);   // keluar/final.mp4, sekitar 3 detik
await K.gabung(E, N, { dari: 3, sampai: 5, nama: 'reel-1.mp4' }); // potongan reels
await K.tutup(E);
// sesudah final.mp4 jadi: kirim video + laporan ke Telegram. LINK dari alat kirim_berkas, lihat acuan/kerja-bareng.md
const T = await import('file:///Users/nabilazhar/Documents/Video%20SOP%20Serasa/_mesin/v2/kirim.mjs'); await T.kirim(N, LINK);
```

Waktu di Mac M5: render 1080 x 1920 sekitar 0,2 sampai 0,32 detik per frame, jadi video 60 detik sekitar 9 menit. Cek gerak 3 detik, foto 12, narasi 22, campuran 2, gabung 3. Selama render jalan, kerjakan naskah SOP berikutnya.

## Nulis satu SOP

1. Baca entri SOP di `katalog/daftar-sop.js` (`grep "'BSI-03'"`), langkah dari sheet SOP SERASA kalau kodenya ada di `sheet.lengkap` pada `katalog/pribadi.js`, dan catatan `beda` di berkas yang sama. Jangan baca seluruh daftar.
2. Lihat resep yang ada: `node alat/daftar-resep.mjs`. Lihat fakta yang ada: `acuan/sni.md`.
3. Salin `templat/sop.js`, isi, periksa. Aturan tulisannya di `acuan/naskah.md`.
4. Kasih tabel naskah ke user di chat, berhenti. Sesudah setuju: cek gerak, foto, terbitkan dashboard foto (`templat/proyek.js`) di panel samping, berhenti lagi.
5. Sesudah foto setuju: suara, campur, render, gabung, kemas.

Resep belum ada? Bikin sekali per keluarga, lalu semua SOP sekeluarga tinggal isi data. Caranya di `acuan/resep.md`. Revisi coretan user: `acuan/revisi.md`.

## Hemat pemakaian

Ringkasnya: satu chat baru per SOP atau per kelompok, effort Medium, kerjakan per keluarga, lihat satu lembar foto saja. Lengkapnya di `acuan/hemat.md`.

## Pasang mesin

Salin dari folder `mesin/` skill ini ke `_mesin/v2/` di Mac: `mesin.js`, `kamus/kamus-sni.js` (jadi `kamus-sni.js`), isi `mac/`, `resep/`, `alat/`, `suara/`, `dashboard.js`, `dashboard.css`. Aset orang, tekstur, dan alat (32 MB, CC0/OFL) ada di `_mesin/v1/aset/` dan tidak ikut skill. Komputer baru: `node alat/ambil-aset.mjs`. Di komputer selain Mac Nabil, ganti jalur `file:///` di perintah `ego_run` dengan letak foldernya. Python di `device_bash` butuh `pip install --break-system-packages pyloudnorm soundfile scipy`.

Mengubah mesin: sumber di `mesin/src/`, `npm install`, `node bangun.mjs --rapat`, uji dengan `node uji/resep.mjs`, baru salin ke Mac dan kirim ke GitHub sesuai `acuan/kerja-bareng.md`.

## Acuan

- `acuan/sni.md` : cara pakai kamus, daftar fakta, cara nambah
- `acuan/naskah.md` : tempo, tulisan, tata letak
- `acuan/resep.md` : bikin resep adegan baru, pegangan tangan, batas sendi
- `acuan/hemat.md` : waktu dan pemakaian
- `acuan/kerja-bareng.md` : GitHub, basis data katalog, laporan Telegram
- `acuan/revisi.md`, `acuan/aset.md`
