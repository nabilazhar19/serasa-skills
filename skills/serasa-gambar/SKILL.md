---
name: serasa-gambar
description: Buat gambar kerja atau DED standar Serasa di LayOut (A3, kop strip kanan, standar SGK) dari data proyek dan model SketchUp, dan rawat template, simbol, serta detail bakunya. Gunakan saat diminta membuat, memperbarui, atau merevisi gambar kerja, menambah detail baku atau simbol, atau menyiapkan gambar untuk AutoCAD.
---

# Serasa Gambar

Hasil utamanya file `.layout` dan PDF. Garis benda datang dari viewport SKP, sisanya (arsir potongan, ukuran, as, kode, peil, keterangan, kop) digambar skrip SGK. DWG/DXF cuma hasil export dari file LayOut itu. Jangan membuat gambar kerja langsung sebagai DXF: sudah pernah dicoba dan hasilnya ditolak.

## Buat gambar

1. Siapkan data, lalu susun isi lembarnya. Langkah ini tidak butuh SketchUp.

```bash
pip install -r requirements.txt
python3 ../serasa-os/scripts/paket.py "<proyek>/_serasa"                        # elemen.json + model.json
python3 scripts/susun.py daftar "<proyek>/_serasa/viewport"
python3 scripts/susun.py bikin  "<proyek>/_serasa/viewport" -o lembar.json      # tambah --lembar AR-0201,ST-0201 untuk sebagian
```

2. Gambar di SketchUp (Ruby Console atau `eval_ruby`):

```ruby
load '<folder>/script/sgk_lembar.rb'
SGKLembar.scene('<lembar.json>')   # cuma untuk proyek baru: scene GK- yang belum ada dibuat di model yang terbuka, lalu SIMPAN modelnya
SGKLembar.buat('<lembar.json>', '<proyek>/04 Gambar Kerja/LayOut/<nama>.layout')
```

`buat` membaca SKP dari file yang tersimpan, jadi modelnya tidak perlu dibuka. `scene` mengubah model, jadi bilang dulu ke pengguna. Model dibuka oleh pengguna, jangan lewat skrip: SketchUp pernah tertutup waktu file dibuka lewat `eval_ruby` saat belum ada model yang terbuka.

Isi satu set gambar ada di `gambar.json`: kop, as, ruang, daftar lembar. Lihat [references/gambar-json.md](references/gambar-json.md). Nama di kop diambil dari kartu proyek (`pj`), ditanyakan kalau kosong.

| `jenis` | Isi |
|---|---|
| `denah` | dinding dan kolom terpotong, pintu terbuka, kode kusen dan bahan, ukuran bukaan, as, total, tanda potongan dan tampak |
| `tampak` | satu atau dua tampak per lembar, as, peil, keterangan |
| `potongan` | arsir per bahan, peil, ukuran, keterangan, lapisan lantai, denah kunci |
| `denah-pondasi` | pondasi, sloof, dan kolom dalam satu denah, ukuran alas, kode |
| `penulangan` | penampang semua tipe, detail baku, potongan kecil dari model |

Lembar lain (pola lantai, kamar mandi, kusen, MEP, BBS) masih ditulis per proyek dengan fungsi SGK yang sama; contohnya di `Gambar Kerja/_script` Rumah Pegawai Cisarua. Sebutkan itu ke pengguna, jangan diam-diam dilewati.

## Editan tangan

- Di LayOut: taruh editan di layer `MANUAL` atau layer buatan sendiri. Waktu lembar dibuat ulang, yang diganti cuma isi 8 layer standar (KOP, MODEL, HATCH, GARIS POTONG, DIMENSI, AS, NOTASI, TEKS).
- Yang digambar ulang cuma lembar yang ada di `lembar.json`. Lembar lain di file yang sama tidak disentuh.
- File yang berubah sejak terakhir dibuat skrip disalin dulu ke `_arsip`.

## AutoCAD

Di LayOut: File > Export > DWG/DXF. Layer LayOut dan tag SketchUp jadi layer DWG; ukuran, teks, tabel, dan arsir jadi objek AutoCAD. Matikan `Ignore Fills` kalau warna isian mau ikut. Langkah ini harus lewat menu, karena Ruby LayOut cuma bisa export PDF, JPG, dan PNG. Editan di DWG tidak balik ke LayOut, jadi revisi besar tetap dikerjakan di model atau LayOut.

## Template dan aset

- Induknya di folder kantor `_serasa_standar_gambar`, salinannya di `sgk/`. Kalau induknya diubah, salin ke sini dan naikkan `versi` di `sgk/standar.json`.
- `sgk/script/sgk_aset.rb`: detail baku yang ukurannya tinggal diisi (penampang, kolom ke sloof dan ring, sudut sloof). Detail yang dipakai di dua proyek dipindah ke sini, lalu dipanggil lewat `aset` di `gambar.json`.
- `sgk/standar.json`: pasangan kode tipe dengan arsir, urutan gambar, tebal garis. Tipe baru yang arsirnya salah diperbaiki di sini, bukan di proyeknya.
- `sgk/SGK Template A3.layout` dan `SGK Scrapbook Simbol dan Hatch.layout`: untuk lembar yang dikerjakan tangan.
- Aturan garis, teks, ukuran, dan leader: `sgk/STANDAR GAMBAR KERJA.md`.

## Cek sebelum lapor

1. Keluaran `buat` menyebut `silang` (leader memotong garis lain) dan `tumpuk` (teks bertumpuk atau keluar bingkai) per lembar. Dua-duanya harus kosong.
2. Buka PDF tiap lembar dan lihat: arsir salah bahan, kop kosong, kode hilang.
3. Jumlah kusen di denah sama dengan di RAB. Tipe struktur sama dengan yang dipakai model.

## Batas

- Data viewport dibulatkan 0,5 mm. Detail baja ringan skala 1:10 atau lebih besar diiris langsung dari model dengan `SGKPotong.iris`.
- Angka ukuran dibulatkan ke 5 mm kalau selisihnya sampai 2 mm. Peil tidak dibulatkan.
- `SGKLembar.scene` baru diuji di model Rumah Pegawai Cisarua. Tag yang tidak boleh ikut tergambar (as, dimensi, MEP) ditulis di `tag_mati`.

## Hemat token

Jangan membaca `model.json` atau isi `lembar.json`. Yang perlu dibaca cuma `gambar.json`, keluaran `susun.py` (satu baris per lembar), hasil cek, dan PDF-nya.
