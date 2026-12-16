# Standar Gambar Kerja (SGK)

Acuan: DED Binjai Bio House. Dibuat untuk alur SketchUp + LayOut, dipakai pertama kali di Rumah Pegawai Cisarua.

## Isi folder
| File | Kegunaan |
|---|---|
| `SGK Template A3.layout` | Lembar A3 landscape dengan bingkai, kop strip kanan, dan layer standar |
| `SGK Scrapbook Simbol dan Hatch.layout` / `.pdf` | Semua simbol dan contoh hatch, tinggal salin ke lembar |
| `hatch_png/` | Ubin hatch PNG 600 dpi untuk Pattern Fill manual di LayOut |
| `script/sgk.rb` | Dokumen, garis, teks, hatch vektor, dimensi |
| `script/sgk_simbol.rb` | Simbol, legenda, kop, viewport model |
| `script/sgk_notasi.rb` | Kolom keterangan tanpa silang, cek silang dan teks bertumpuk, tabel, gambar |
| `script/sgk_potong.rb` | Mengiris model SketchUp per elemen untuk hatch potongan |
| `script/sgk_lembar.rb` | Membuat dan memperbarui lembar dari `lembar.json` buatan skill `serasa-gambar`, cek silang dan tumpuk, scene otomatis |
| `script/sgk_aset.rb` | Detail baku yang ukurannya tinggal diisi: penampang, kolom ke sloof dan ring, sudut sloof |
| `script/sgk_scene.rb` | Gaya SketchUp "SGK Hitam Putih" dan scene gambar kerja |

Gaya hitam putih tersimpan di dalam model yang scene-nya dibuat `sgk_scene.rb`, bukan sebagai file `.style` terpisah.

## Lembar
- A3 landscape, bingkai 10 / 6,5 / 413,5 / 290,5 mm, kop mulai x = 370 mm.
- Nomor: AR-02xx denah dan atap, 03xx tampak, 04xx potongan, 06xx pola lantai, 08xx toilet, 10xx detail.
- Skala: 1:50 untuk denah, tampak, potongan rumah kecil. 1:25 dan 1:10 untuk detail.
- Layer LayOut: KOP, MODEL, HATCH, GARIS POTONG, DIMENSI, AS, NOTASI, TEKS.

## Garis (mm)
Hatch 0,05 · tipis 0,09 · sedang 0,13 · terpotong 0,25 · muka tanah 0,35. Garis as strip panjang-pendek, garis potong strip-titik tebal, tepi atap di atas putus-putus.

## Teks
Arial Narrow, huruf kapital semua. Tinggi huruf: kecil 1,6 · dimensi 1,8 · label 2,0 · subjudul 2,3 · kode as 2,8 · judul gambar 3,5 mm.

## Dimensi
Satuan mm tanpa tulisan satuan, tanda garis miring, angka di atas garis. Rantai berlapis jarak 6,5 mm: detail, lalu as ke as, lalu total. Peil dalam meter, 3 angka di belakang titik.

## Keterangan dan leader: tidak boleh silang
- Leader tidak boleh memotong rantai dimensi, garis as, garis peil, garis potong, atau leader lain. Garis potong juga tidak boleh memotong rantai dimensi.
- Urutan dari objek ke luar: gambar, lalu keterangan (leader pendek + teks), lalu rantai dimensi, lalu simbol as dan peil. Peil digambar sebagai garis pendek di luar rantai dimensi, tidak ditarik dari gambar.
- Tempat tidak cukup: geser rantai dimensi keluar, atau tumpuk keterangan dalam satu kolom dengan leader bersiku. Leader miring boleh.
- Garis as berhenti sebelum daerah leader. Titik leader dipilih di sisi as yang searah dengan kolom teksnya.
- Di script: `SGK.notasi(:kiri / :kanan, x, [[x, y, teks], ...])` menyusun kolom keterangan tanpa silang. `SGK.silang` mendaftar garis yang silang, `SGK.tumpuk` mendaftar teks yang bertumpuk atau keluar bingkai. Keduanya harus kosong sebelum lembar dikeluarkan.

## Kode bahan
Segitiga = dinding (W, KD), ujungnya menunjuk permukaan. Segi enam = lantai (F). Lingkaran = plafon (C). Kotak = atap (R). Lingkaran tebal = kusen (P, J, BV). Nomor kode mengikuti kode di RAB, jadi gambar dan RAB bisa dicocokkan langsung.

## Hatch potongan
Beton abu solid · hebel diagonal · bata merah silang · batu kali batu acak · aanstamping batu tegak · pasir titik jarang · plur titik rapat · tanah anyaman · kayu diagonal rapat · baja hitam.

## Cara pakai di proyek baru
1. Salin `SGK Template A3.layout`, isi kop.
2. Di SketchUp, buat scene dengan `sgk_scene.rb` (contoh: `Gambar Kerja/_script/rpc_scene.rb` di folder Rumah Pegawai Cisarua).
3. Simpan SKP, lalu susun lembar dengan skrip (contoh: `rpc_lembar.rb`) atau manual dengan scrapbook.

Hatch dan dimensi yang dibuat skrip tidak ikut berubah kalau model diubah. Jalankan ulang skrip lembar setelah model disimpan. `sgk_lembar.rb` cuma mengganti isi layer standar di lembar yang dibuat ulang, jadi editan di layer `MANUAL` aman. Skrip lembar lama per proyek menulis ulang seluruh file.
