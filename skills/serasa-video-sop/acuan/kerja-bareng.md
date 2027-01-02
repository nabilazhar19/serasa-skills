# Kerja bareng

## GitHub
Repo: `nabilazhar19/serasa-skills`, folder `skills/serasa-video-sop/`. Yang ngerjain: Nabil dan tim (`timserasaarchitect-code`, sudah kolaborator).

1. Tarik `master` terbaru, bikin cabang `serasa-video-sop-<isi singkat>`. Jangan langsung ke `master`.
2. Satu cabang satu urusan: nambah resep, nambah fakta SNI, atau benerin mesin. Jangan dicampur.
3. Sebelum kirim: `node alat/daftar-resep.mjs`, `node alat/cek-sop.mjs contoh/uji-kolom.js`, dan kalau menyentuh mesin atau resep, `node uji/resep.mjs`. Tulis hasilnya di PR.
4. PR digabung sesudah Nabil bilang siap.
5. Repo ini publik. Jangan pernah masukin: `katalog/pribadi.js`, PDF atau teks SNI, kunci atau token, data klien, berkas video. Pak aset 32 MB ada di cabang `serasa-video-sop-aset`, bukan di sini.

Nomor versi ada di `mesin/package.json`. Resep baru naik angka tengah, perbaikan naik angka belakang.

## Katalog SOP (artefak, basis data)
Alamatnya (slug) di `katalog/pribadi.js`.

- `putusan/<kode>` : `{ s: 'setuju'|'nanti'|'tidak'|'', c: catatan, w }` milik user, jangan ditulis AI. Kode `CCK-xx` = keputusan di tab Beda SNI.
- `tambahan/<USL-id>` : SOP usulan user `{ j, i, w }`.
- `alur/<kode>` : ditulis AI. `{ tahap: 0-5, butir: { 'fakta0': 1, 'naskah1': 'catatan' }, siap: true, catatan }`. `tahap` = jumlah tahap yang selesai, `butir` = tugas yang sudah dicentang (kunci tahap + nomor urut di `daftar-sop.js`), `siap: true` = nunggu user.

Mulai kerja: `db_list putusan`, ambil yang `setuju`, kurangi yang `alur.tahap` sudah 5, urutkan yang `resep`-nya ada duluan. Tulis `alur` tiap pindah tahap, bukan tiap langkah kecil.

Daftar SOP-nya sendiri di `katalog/daftar-sop.js`. Bagian internal (tautan sheet SOP SERASA, hasil bandingin sheet dengan SNI) di `katalog/pribadi.js`, cuma ada di skill Claude Nabil dan di artefak katalog. Nambah SOP: tambah baris di kelompoknya, kode lanjut dari nomor terakhir, kode lama jangan diubah.

## Laporan
Telegram topik `sop-konstruksi`: `update_project` id `sop-konstruksi`, lalu `kirim_laporan` maksimal 8 baris, hanya waktu ada yang nunggu user atau ada video yang selesai. Isinya: yang selesai, yang nunggu lu, langkah berikutnya.

Tiap `keluar/final.mp4` baru (video baru atau hasil revisi) langsung dikirim ke topik itu, tanpa nunggu diminta:

1. `update_project` id `sop-konstruksi`.
2. `kirim_berkas` dengan `topik: 'sop-konstruksi'`, `jenis: 'video'`, `nama: '<kode>.mp4'`, `keterangan`: laporannya, maksimal 900 huruf (judul, durasi, caption, yang nunggu user). `url` dan `isi` dikosongkan. Hasilnya link unggah sekali pakai, berlaku 30 menit.
3. `await T.kirim(N, LINK)` dari `kirim.mjs`. Di atas 49 MB dikompres sendiri, berkas asli tetap. Keluar "terkirim ke Telegram" baru dianggap selesai.

Laporannya sudah ikut di video, jadi jangan `kirim_laporan` lagi untuk hal yang sama. Link unggah jangan ditulis di chat, berkas, atau GitHub. Kalau `kirim_berkas` minta url atau isi, jembatannya belum versi baru: kirim laporan saja dan bilang videonya belum terkirim. Jangan unggah video ke tempat lain.

## Serasa OS
Halaman SOP di os.serasa.cloud memakai `daftar-sop.js` yang sama. Deploy Cloudflare dan merge ke cabang `serasa-os` butuh izin Nabil tiap kali.
