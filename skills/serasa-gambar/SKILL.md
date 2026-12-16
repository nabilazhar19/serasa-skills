---
name: serasa-gambar
description: Buat gambar kerja DXF standar Serasa (A3, kop strip kanan, layer dan notasi kantor) dari data proyek, dan rawat template serta asetnya. Gunakan saat diminta membuat, memperbarui, atau merevisi gambar kerja atau DED, menambah blok atau simbol, atau mengganti template. Hasilnya bisa diedit manual di AutoCAD dan editannya tidak tertimpa waktu gambar dibuat ulang.
---

# Serasa Gambar

Gambar tidak dimulai dari nol. Template sudah berisi kop, layer, gaya teks, gaya ukuran, dan notasi. Skrip mengisi gambarnya dari paket viewport proyek, jadi AI tidak menggambar garis satu per satu.

## Buat gambar

```bash
pip install -r requirements.txt
python3 ../serasa-os/scripts/paket.py "<proyek>/_serasa"                        # elemen.json + model.json
python3 scripts/gambar.py daftar "<proyek>/_serasa/viewport"
python3 scripts/gambar.py bikin  "<proyek>/_serasa/viewport" -o "<proyek>/04 Gambar Kerja" --pdf
python3 scripts/gambar.py bikin  ... --lembar AR-0201,ST-0201                   # sebagian lembar saja
```

Satu set gambar ditentukan oleh `gambar.json` di folder yang sama: isi kop, as, nama ruang dan peil, daftar lembar. Contoh lengkap di [references/gambar-json.md](references/gambar-json.md). Nama di kop diambil dari kartu proyek (`pj`), ditanyakan kalau kosong.

| `jenis` | Isi |
|---|---|
| `denah` | dinding terpotong + arsir, kusen, sanitair, perabot, peil, ukuran as dan bukaan, tanda potongan |
| `potongan` | bidang potong, yang terlihat di belakang, peil, ukuran, as |
| `denah-struktur` | denah pondasi dan denah sloof + kolom berdampingan |
| `tabel-tulangan` | penampang dan tulangan per tipe |

Lembar yang belum punya jenis (tampak, pola lantai, MEP, detail, kusen) tetap dibuat dengan cara lama sampai jenisnya ditambahkan di `scripts/gambar.py`. Sebutkan itu ke pengguna, jangan diam-diam dilewati.

## Edit manual di AutoCAD

1. Buka DXF, edit seperti biasa, simpan tetap sebagai DXF dengan nama yang sama. Boleh juga menyimpan DWG untuk dikirim, tapi DXF-nya ikut diperbarui.
2. Waktu `bikin` dijalankan lagi ke folder yang sama, skrip membandingkan tiap objek dengan tanda yang dia tinggalkan:
   - objek yang digeser atau diubah: versi pengguna yang dipakai,
   - objek tambahan: dipertahankan,
   - objek yang dihapus: tidak dimunculkan lagi.
3. Laporan `editan dipertahankan` menyebut jumlahnya. Kalau elemennya berubah di model dan objeknya juga sudah diedit manual, sebutkan ke pengguna supaya dicek.

## Template dan aset

```bash
python3 scripts/templat.py periksa                     # template masih lengkap?
python3 scripts/templat.py pasang "<hasil edit>.dxf"   # pakai template hasil edit AutoCAD; versi naik, yang lama disimpan
python3 scripts/templat.py aset "<simbol>.dxf" --nama SRS_POHON_A
```

- `templat/serasa-a3.dxf` boleh diubah bebas di AutoCAD: kop, simbol, warna, gaya ukuran. Yang dijaga cuma nama blok `SRS_*` dan nama atributnya, karena itu yang diisi skrip. `pasang` menolak file yang kurang dan menyebut apa yang hilang.
- `templat/standar.json` menyimpan daftar layer, tinggi teks, skala, dan pasangan kelas elemen dengan layer dan arsir.
- Aset baru masuk `aset/` dan otomatis ikut di template berikutnya.
- Tiap kali pengguna memperbaiki hal yang sama di dua proyek, masukkan ke template, jangan diperbaiki per proyek.

## Cek sebelum lapor

1. Buka PDF pratinjau tiap lembar dan lihat: teks tumpang tindih, ukuran menimpa garis, kop kosong, arsir salah.
2. Jumlah kusen di denah sama dengan jumlah kusen di RAB. Tipe struktur di tabel tulangan sama dengan yang dipakai model.
3. PDF pratinjau memakai font pengganti Arial Narrow. PDF final dicetak dari AutoCAD dengan `Plot-A3 Blck.ctb`.

## Hemat token

Jangan membaca isi DXF atau `model.json`. Yang perlu dibaca cuma `gambar.json`, keluaran `gambar.py` (satu baris per lembar), dan gambar pratinjaunya.
