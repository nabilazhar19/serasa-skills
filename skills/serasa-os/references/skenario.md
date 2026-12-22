# Jalur proyek dan penjagaannya

Titik mulai dari sudut pandang PA, dengan uji otomatisnya, ada di `studi-kasus.md`.

Hasil menjalankan rantai data dengan proyek sungguhan pada 16 Desember 2026. "Dijaga" berarti sudah ada di skrip dan punya uji.

## A. Dari nol, dibantu AI sampai selesai (contoh RPC, 24 m² + teras)
Denah 6 Desember, DED Rev 2 + RAB + BQ 10 Desember. Hitung ulang RAB dan besi 250 elemen di bawah 1 detik.

| Kejadian | Akibat | Penjagaan |
|---|---|---|
| Hebel diganti bata merah | pasangan berubah, plester dan acian ketikan tidak ikut | dijaga: sync menyebut baris ketikan yang perlu dicek |
| Kolom dihapus | RAB, besi, dan luas dinding ikut berubah | dijaga |
| Harga wilayah lain | uraian AHS beda sehingga RAB gagal | dijaga: dicocokkan lewat kode, pengganti ditulis di `rab.ahs_ganti` |
| Target biaya terlampaui di tengah jalan | baru ketahuan di G3 | sync di tiap gerbang, kartu menyimpan target |

## B. Masuk setelah denah dan 3D ada (contoh rumah dua lantai, 302 elemen)
Urutan: audit → beri kode tipe → sync → `tanya.py bolong` → RAB saja, atau struktur dulu.

- **RAB saja**: bisa langsung jalan. Baris struktur ditandai estimasi per m² sampai struktur dimodel. Laporkan total dengan dan tanpa bagian estimasi.
- **Lanjut ke struktur**: as dan level dari denah, kolom di titik yang tertutup dinding, balok mengikuti bentang, lalu elemen struktur diberi kode. RAB berikutnya otomatis memakai volume dan besi sungguhan.
- **Setelah itu**: cek bentrok struktur dengan bukaan, revisi arsitek, baru gambar kerja.

| Kejadian | Akibat | Penjagaan |
|---|---|---|
| Sebagian elemen belum berkode | RAB kelihatan lebih murah (uji: sepertiga tanpa kode membuat RAB turun 20%) | dijaga: `AWAS`, Sheet tidak ditulis sampai dikonfirmasi |
| Nama komponen bebas | kelas ruang dan bukaan ditebak, perlu koreksi manual | beri atribut `tipe` dan `ruang` sekali, koreksi tersimpan |
| Kolom dan balok menabrak kusen | baru ketahuan di lapangan | cek bentrok sebelum G3 lolos |

## C. Kondisi lain
| Kondisi | Yang dilakukan |
|---|---|
| Mau atau sedang dibangun, 3D + DED + RAB sudah ada | cocokkan model vs RAB vs DED sebelum rilis konstruksi; langkahnya di `alur.md` (pilot Andara House) |
| Cuma ada DWG | `audit_masuk.py` membaca versi; layer dipetakan per proyek karena namanya beda-beda. DWG R12/R14 dibuka dulu di AutoCAD dan disimpan ulang |
| Cuma ada PDF atau foto | pakai ukuran tertulis, sisanya ditandai asumsi; tidak ada RAB final dari foto |
| Renovasi | atribut `fase`: baru, eksisting, bongkar. Yang eksisting dan dibongkar tetap ada di data dan viewport, tetapi tidak masuk volume pekerjaan baru; jumlah dan volume bongkaran ada di `project.json bongkar` |
| Dua orang di proyek yang sama | lihat `kolaborasi.md` |
| Penanggung jawab ganti di tengah jalan | isi ulang `pj` di kartu; kop gambar berikutnya ikut |
| Revisi setelah DED | hanya lembar yang elemennya berubah yang dibuat ulang; editan AutoCAD dipertahankan |
| Harga naik saat proyek jalan | sync ulang dengan AHS baru, `tanya.py beda` menunjukkan baris yang naik |
| SketchUp mati di tengah sync | `project.json` ditulis lewat file sementara, jadi tidak setengah jadi; jalankan sync ulang |
| Internet mati | katalog dan AHS memakai salinan terakhir; hasil belum masuk Sheet |
| Proyek sangat besar | paket viewport dipecah per lantai, detail furnitur dibuang dari paket |
| Gudang atau bangunan sederhana | tier S, tanpa mode Env |
