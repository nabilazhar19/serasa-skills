# Membaca revisi

**Kalau dashboard dibuka sebagai artefak:** baca koleksi `revisi` (satu dokumen per gambar, `isi` berupa teks JSON) dan dokumen `proyek/keadaan` (`status`, `kirim`) di database artefaknya. Setelah dikerjakan, kosongkan dengan menulis `{tahap, item, jumlah: 0, isi: "[]"}`; halaman yang terbuka ikut bersih.

Coretannya dibaca bareng gambarnya. Render ulang cuma shot yang dicoret: ubah data shot itu, lalu `K.foto` lagi.

Bentuk data:

```
D.rev[tahap][item] = [{ id, j: titik|coret|kotak|panah|naskah, n: catatan, p:[x,y], q:[x,y], g:[[[x,y]...]], t: detik video, baris: indeks naskah }]
D.status[tahap] = 'setuju'      D.kirim[tahap] = { waktu, jumlah }
```

Koordinat memakai 1080 x 1920, jadi langsung cocok dengan pikselnya. Selalu lihat gambarnya bersama coretan. Coretan tanpa catatan artinya bagian itu yang dimaksud; kalau maksudnya tetap tidak jelas, tanya satu hal itu saja dan kerjakan sisanya.

Setelah dikerjakan:
1. Naikkan `v` di item itu (`v: 2`) supaya browser tidak memakai gambar lama.
2. Isi `selesai: ['...']`, satu baris per revisi.
3. Kosongkan dokumen revisinya, sesudah hasil revisinya tersimpan.
4. Kalau revisinya soal cara kerja ("jangan pernah ...", "selalu ..."), tulis juga di `acuan/` yang cocok supaya SOP berikutnya ikut.
