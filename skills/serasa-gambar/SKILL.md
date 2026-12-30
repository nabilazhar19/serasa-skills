---
name: serasa-gambar
description: Buat gambar kerja atau DED standar Serasa (A3, kop strip kanan, LayOut dan PDF) dari data proyek dan model SketchUp, dengan aturan gambar, checklist, dan gerbang pemeriksa yang wajib lulus. Gunakan saat diminta membuat, memperbarui, atau merevisi gambar kerja, menilai gambar, menambah detail baku atau simbol, atau menyiapkan gambar untuk AutoCAD.
---

# Serasa Gambar

Gambar kerja Serasa digambar dengan satu cara, di semua proyek. Lembar yang tidak lulus pemeriksa tidak boleh dikirim. Irisan model yang langsung jadi gambar sudah pernah dikirim sekali dan dinilai Nabil **4 dari 10** (29 Des 2026).

## Baca dulu, tidak boleh dilewat

1. [references/cara-gambar.md](references/cara-gambar.md): kenapa dan bagaimana tiap jenis lembar digambar, plus daftar salah dan benar.
2. Lihat semua gambar di [contoh/lembar](contoh/lembar). Gayanya sudah dikomentari Nabil dan digambar ulang menurut koreksinya (30 Des 2026). Lembar baru harus kelihatan digambar tangan yang sama.
3. Isi wajib jenis lembar yang mau dibuat:

```bash
python3 scripts/periksa.py ceklis denah atap potongan     # tanpa nama kelompok = semua
```

4. [logika-konstruksi.md](../serasa-os/references/logika-konstruksi.md) di serasa-os. Kalau modelnya belum lulus logika konstruksi, modelnya dulu yang dibereskan, bukan gambarnya yang dipoles: SKP disalin, temuannya dibetulkan sampai pemeriksanya bersih, lalu yang berubah dilaporkan singkat. Yang mengubah desain ditanyakan dulu.

Kerjanya pakai effort paling tinggi, di thread gambar maupun thread pemeriksa. Itu permintaan Nabil.

## Buat gambar

| Langkah | Yang dikerjakan |
|---|---|
| 1. Data | Angka diambil dari `_serasa/viewport/elemen.json`, `struktur.json`, RAB, dan gambar pabrik. Yang tidak ada ditanyakan ke pengguna |
| 2. Skrip proyek | Satu skrip di `<proyek>/_serasa_tools/work/gambar/`, bentuknya ikut [contoh/rumah_contoh.py](contoh/rumah_contoh.py): data di atas, satu fungsi per lembar di bawah |
| 3. Gambar | Semua benda lewat `scripts/simbol.py`. Yang belum ada ditambah ke situ, bukan digambar di skrip proyek. Daftar gambar dan notasi dipanggil dari `scripts/umum.py` |
| 4. Lihat | `L.simpan("folder/AR-0201")` mengeluarkan SVG dan PNG. Buka PNG-nya, utuh lalu per bagian |
| 5. Periksa | `periksa([L, ...])` sampai daftarnya kosong |
| 6. Nilai | Sesi atau agen lain yang cuma dikasih PNG atau PDF, `periksa.py pertanyaan`, dan checklist. Hasilnya ke `nilai.json` |
| 7. Centang | `periksa.py kosong <folder> denah atap ...` membuat `centang.json`, tiap butir dijawab dengan nomor lembarnya |
| 8. Kirim | `kirim([L, ...], "lembar.json", lengkap=True, proyek="<proyek>/_serasa")`, lalu LayOut. `proyek` mencatat hasilnya buat butir 5.5 di checklist 7 tahap |

```python
import sys; sys.path.insert(0, "<skill>/scripts")
import simbol as S
from kertas import G, H, Pandang
from lembar import Lembar, kirim
L = Lembar("AR-0201", "DENAH LANTAI 1", "1:50", "denah", KOP); v = Pandang(L, 40, 60, 50)
S.dinding_denah(v, DINDING, KOLOM, BUKAAN); ...
L.simpan("cek/AR-0201"); kirim([L], "cek/lembar.json", draf=True)
```

```ruby
load '<skill>/sgk/script/sgk_lembar.rb'
SGKLembar.buat('<lembar.json>', '<proyek>/04 Gambar Kerja/LayOut/<nama>.layout')
```

`jenis` diisi nama kelompok checklist, boleh digabung: `detail+talang+str_detail`. `kirim` menolak lembar yang belum lulus. `draf=True` tetap menulisnya, tapi LayOut menyetempel **DRAF, BELUM LULUS PERIKSA** warna merah di lembarnya. Cap lulusnya dihitung dari isi gambar, jadi tidak bisa ditambah tangan.

## Dikerjakan bareng, dilihat di satu halaman

- Data bangunan (as, level, dinding, bukaan, tangga, atap) dikunci di satu berkas. Sesudah itu arsitektur, struktur, dan MEP digambar paralel, semuanya membaca berkas yang sama. Aturannya di `cara-gambar.md`, bagian "Dikerjakan bareng".
- Yang ditunjukkan ke Nabil gambar kerjanya, bukan daftar temuan model 3D. Sediakan satu halaman progres berisi status dan gambar tiap lembar, dan perbarui tiap ada lembar yang keluar. Lembar yang belum lulus boleh tampil di situ asal statusnya ditulis.
- Yang menilai tidak pernah yang menggambar.

## Tiga pintu

1. **Mesin:** aturan di `scripts/periksa.py`, tiap aturan lahir dari kesalahan yang pernah kejadian. Aturan baru wajib punya kasus di `tests/test_periksa.py`.
2. **Mata:** dua nilai per lembar, gampang dipahami dan cocok teknis, masing-masing minimal 8 dari 10. Gambar berubah, nilainya hangus. Set buat lapangan tidak boleh dinilai penggambarnya sendiri.
3. **Centang:** semua butir di `sgk/checklist.json` dijawab dengan nomor lembar, `tidak ada: <alasan>`, atau `nanti: <alasan>`. Set penuh tidak boleh punya `nanti`.

Koreksi baru dari Nabil masuk ke empat tempat sekaligus: aturannya di `cara-gambar.md`, butirnya di `checklist.json`, bentuknya di `simbol.py`, dan kalau bisa diukur, penangkapnya di `periksa.py` berikut kasus ujinya. Lalu cek semua lembar dan modelnya, bukan cuma lembar yang dikomentari.

## LayOut dan editan tangan

- `buat` membaca SKP dari file yang tersimpan, jadi modelnya tidak perlu dibuka. Model dibuka oleh pengguna, jangan lewat skrip: SketchUp pernah tertutup waktu file dibuka lewat `eval_ruby` saat belum ada model yang terbuka.
- Editan tangan ditaruh di layer `MANUAL` atau layer buatan sendiri. Waktu lembar dibuat ulang, yang diganti cuma isi layer standar yang terdaftar di `sgk/standar.json` bagian `lapis`.
- Yang digambar ulang cuma lembar yang ada di `lembar.json`. File yang berubah sejak terakhir dibuat skrip disalin dulu ke `_arsip`.
- Sesudah `buat`, ekspor PDF dan lihat lagi. Keluaran `buat` menyebut `silang` dan `tumpuk` per lembar. Rantai ukuran `dim 150` di denah boleh diabaikan, sisanya harus kosong.

## AutoCAD

Di LayOut: File > Export > DWG/DXF. Layer LayOut dan tag SketchUp jadi layer DWG; ukuran, teks, tabel, dan arsir jadi objek AutoCAD. Matikan `Ignore Fills` kalau warna isian mau ikut. Langkah ini harus lewat menu, karena Ruby LayOut cuma bisa export PDF, JPG, dan PNG. Editan di DWG tidak balik ke LayOut. Jangan membuat gambar kerja langsung sebagai DXF: sudah pernah dicoba dan hasilnya ditolak.

## Template dan aset

- [STANDAR GAMBAR KERJA](sgk/STANDAR%20GAMBAR%20KERJA.md): lembar, penomoran set, garis, huruf, warna, kode bahan.
- `sgk/standar.json`: angkanya. Tebal garis, huruf, dan warna di skrip cuma boleh diambil dari sini.
- `contoh/`: rumah karangan dengan lembar contoh, nilai, dan centangnya. `python3 contoh/rumah_contoh.py <folder>` menggambar ulang semuanya.
- Induknya di folder kantor `_serasa_standar_gambar`, termasuk `PATOKAN.md` yang berisi letak set gambar Serasa terbaik. Buka file itu sebelum menggambar proyek baru. Kalau standarnya diubah, dua-duanya disamakan dan `versi` di `standar.json` dinaikkan.
- Repo ini bisa dibaca umum. Gambar klien, foto review, nama pemilik, alamat, dan harga tidak boleh masuk ke sini.

## Jalur lama

`scripts/susun.py` dan [references/gambar-json.md](references/gambar-json.md) menyusun denah, tampak, dan potongan langsung dari irisan model. Dipakai cuma buat **mengambil data dan pembanding ukuran**. Hasilnya bukan gambar kerja dan tidak pernah dapat cap. `SGKLembar.scene` menambah scene `GK-` ke model yang terbuka, jadi bilang dulu ke pengguna; baru diuji di satu proyek. Data viewport dibulatkan 0,5 mm; detail 1:10 yang butuh lebih teliti diiris langsung dari model dengan `SGKPotong.iris`.

## Hemat token

Jangan membaca `model.json`, isi `lembar.json`, atau SVG. Yang dibaca: `cara-gambar.md`, checklist jenis yang dikerjakan, keluaran pemeriksa, dan gambarnya.
