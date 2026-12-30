# Standar Gambar Kerja Serasa (SGK) 3.0

Berlaku di semua proyek sejak 30 Des 2026. Asalnya review Nabil atas set rev0, standar PUPR 2021, dan ISO 128. Versi sebelumnya cuma mengacu ke satu set gambar dan garisnya kelewat tipis, jangan dipakai lagi. Angka di sini sama dengan `standar.json`. Kalau beda, `standar.json` yang benar.

Cara menggambarnya ada di `references/cara-gambar.md`, isi wajib tiap lembar di `checklist.json`.

## Isi folder

| File | Kegunaan |
|---|---|
| `standar.json` | tebal garis, huruf, warna, urutan layer, pasangan kode dengan arsir |
| `checklist.json` | isi wajib tiap jenis lembar, termasuk mana yang dicek mesin |
| `script/sgk.rb`, `sgk_simbol.rb`, `sgk_lembar.rb` | menulis lembar ke LayOut, kop, dan stempel DRAF |
| `script/sgk_notasi.rb` | cek garis silang dan teks bertumpuk di LayOut |
| `script/sgk_potong.rb`, `sgk_scene.rb`, `sgk_aset.rb` | mengiris model, scene `GK-`, detail baku jalur lama |
| `SGK Template A3.layout` | lembar kosong dengan kop, buat yang dikerjakan tangan |
| `SGK Scrapbook Simbol dan Hatch.layout` | simbol dan arsir buat disalin tangan |

## Lembar

A3 mendatar, bingkai 10 / 6,5 / 413,5 / 290,5 mm, kop strip kanan mulai x = 370 mm, daerah gambar 14 sampai 366 mm. Satu lantai satu lembar. Denah yang tidak muat diputar mendatar, skalanya tetap.

## Susunan set dan nomor

| Nomor | Isi | Skala | `jenis` |
|---|---|---|---|
| GN-0001 sampai 0004 | sampul dengan gambar 3D dan key plan, daftar gambar, notasi dan arsir, daftar bahan dan merek | - | umum |
| AR-01xx | situasi dan tapak | 1:100 | situasi |
| AR-02xx | denah tiap lantai, denah atap | 1:50 | denah, atap |
| AR-03xx | empat tampak | 1:50, samping 1:100 | tampak |
| AR-04xx | potongan, satu potongan satu lembar. Mulai 0411 potongan prinsip | 1:50, 1:20 | potongan, prinsip |
| AR-05xx | finishing dinding | 1:50 atau 1:75 | dinding |
| AR-06xx | pola lantai, lalu detail lantai turun, plint, nat | 1:50, 1:10 | lantai |
| AR-07xx | plafon dan titik lampu, lalu detail plafon | 1:50, 1:20, 1:10 | plafon |
| AR-08xx | toilet satu-satu, detail toilet, produk sanitair, dapur | 1:25, 1:10, 1:5 | toilet, produk, dapur |
| AR-09xx | atap, talang, skylight | 1:20, 1:10 | talang |
| AR-10xx | tangga, lalu kanopi, fasad, kolam, taman | 1:25, 1:10, 1:5 | tangga, fasad, luar |
| AR-11xx | denah kode, jadwal, tiap tipe pintu dan jendela, detail kusen | 1:75, 1:25, 1:5 | kusen |
| ST-00xx | standar beton dan besi | - | str_standar |
| ST-01xx, 02xx | denah pondasi, sloof, kolom, balok, plat | 1:75 | str_denah |
| ST-03xx | jadwal kolom, balok, sloof | 1:20 | str_jadwal |
| ST-05xx | detail pondasi, tangga, rangka atap, janggutan, talang | 1:20, 1:10 | str_detail |
| ST-06xx | BBS: cara hitung, daftar potong dan bengkok per tahap cor, daftar potong batang 12 m, rekap | - | str_bbs |
| EL-01xx, 02xx, 03xx | lampu dan saklar, stop kontak, diagram satu garis dan produk | 1:50 | listrik |
| ME-01xx | AC, dudukan unit luar, isometri | 1:50 | ac |
| PL-01xx | air bersih dan panas, menara toren, isometri | 1:50, 1:20 | air |
| PL-02xx | air bekas, air kotor, vent, detail shaft, isometri | 1:50, 1:20 | kotor |
| PL-03xx, 04xx | air hujan dengan isometri, lalu septic tank, bak kontrol, sumur resapan | 1:50, 1:20 | hujan, kotor |

Rumah dua lantai sekelas 150 m² jadinya sekitar 120 sampai 135 lembar. Kelompok yang memang tidak ada di rumahnya ditulis alasannya di `centang.json`, tidak hilang diam-diam.

## Garis (mm)

Tanah dan garis luar tampak 0,70 · beton dan dinding kepotong 0,50 · benda kecil kepotong, kusen, besi 0,35 · kelihatan 0,25 · lebih jauh dan tanda 0,18 · ukuran, as, garis tunjuk, perabot, plester 0,13 · arsir 0,09 abu-abu. Besi di 1:12 ke atas 0,60.

As strip-titik panjang. Yang ada di atas atau di balik: putus-putus. Garis potong: cuma dua ujungnya, tebal, dengan panah arah lihat.

## Huruf (mm di kertas A3)

Arial Narrow, kapital semua. Catatan 1,6 · ukuran 1,8 · label 2,0 · subjudul 2,3 · nama ruang 2,5 · as dan judul detail 2,8 · judul gambar 3,5. Tidak ada yang di bawah 1,6 kecuali isian kop.

## Ukuran dan level

Satuan mm tanpa ditulis, tanda garis miring, angka di atas garis. Rantai dari benda ke luar: bukaan, as, total. Jaraknya 6,5 mm, atau 7,5 mm kalau rantai di sebelahnya punya angka yang terdorong keluar. Level dalam meter, tiga angka di belakang titik, selalu berpasangan: FFL lantai jadi dan SFL beton.

## Warna

Beton abu-abu solid, kaca biru pucat, kedap air dan arah air biru, besi merah tua, taman hijau pucat. Pipa: air bersih biru tua, air panas merah, air bekas biru muda, air kotor coklat, vent hijau, air hujan ungu, freon oranye, LED kuning. Warna selain itu tidak dipakai, dan artinya selalu sama di denah, potongan, isometri, dan legenda.

## Kode bahan

Segitiga = dinding (W, KD), ujungnya menunjuk permukaan. Segi enam = lantai (F). Lingkaran = plafon (C). Kotak = atap (R). Lingkaran tebal = kusen (P, J, BV). Sanitair dan alat: CL kloset, WT wastafel, SW shower, JW semprotan, KR kran, FD floor drain, RD roof drain, WH pemanas air. Nomornya mengikuti RAB, jadi gambar dan RAB bisa dicocokkan langsung.

## Arsir potongan

Beton abu solid · hebel diagonal, plester polos di sisinya · bata merah silang · batu kali batu acak · lantai kerja abu muda · pasir titik · tanah anyaman · kayu diagonal rapat · baja hitam · kedap air garis biru menerus.
