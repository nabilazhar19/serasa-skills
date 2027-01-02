# Cara kerja satu set gambar

Isi file ini urutan kerja dan pembagian tugas. Cara menggambarnya di `cara-gambar.md`, isi wajib tiap lembar di `sgk/checklist.json`.

## Urutan
1. **Kunci keputusan dan lingkupnya.** Semua yang mengubah banyak lembar ditanyakan ke PA sekali, sebelum lembar pertama: tinggi rumah sebelah di tiap sisi, barang yang ditahan atau di luar RAB, produk yang belum dipilih, daya listrik, dan yang sudah dicor atau ditanam di lapangan. Jawaban yang baru datang sesudah set digambar selalu membuka lagi lembar yang sudah beres.
2. **Kunci datanya.** As, level, dinding, bukaan, tangga, atap, kode bahan, dan produk ditulis di satu modul data proyek. Angka yang ada di model dibaca dari model, bukan diketik ulang.
3. **Bereskan logika konstruksinya dulu.** `cek_logika.cjs` dan `analisis.py` (serasa-os) dijalankan sebelum lembar pertama. Dinding tanpa penahan atau pipa di dalam kolom yang baru ketahuan di gambar detail bikin lima lembar digambar ulang.
4. **Rancang pipa, kabel, dan saluran sebagai data** sebelum denahnya digambar. Semua lembar MEP membaca data yang sama.
5. **Satu lembar per jenis sampai lolos:** satu denah, satu potongan, satu detail, satu tabel. Lembar itu dinilai penuh, aturan, simbol, dan skripnya dibetulkan, baru lembar lain sejenisnya dicetak. Kesalahannya ketangkap di satu lembar, bukan di empat puluh.
6. **Jalur berjalan bersamaan.** Tiap lembar: gambar, gerbang 0 salah, dilihat, dicocokkan ke sumber, tampil di halaman progres.
7. **Dicek sesuai tabel di bawah**, lalu PA.
8. **PDF dan LayOut keluar per grup** begitu grupnya beres, pakai cap PREVIEW, supaya PA dan lapangan tidak menunggu set penuh. Set lengkapnya diekspor sekali di akhir lewat antrean, selalu ke nama file baru. File LayOut yang sudah besar jangan dibuka lagi lewat skrip buat ditambal: 138 lembar makan memori 71 GB dan SketchUp beku.

## Berapa kali dicek
Disetujui Nabil 1 Januari 2027, sesudah set pertama dinilai dua putaran penuh ditambah cek penutup dan kelamaan. Yang menaikkan mutu satu penilaian penuh ditambah bukti bahwa perbaikannya masuk, bukan jumlah putarannya.

| Urut | Yang dicek | Lembar | Yang mengecek |
|---|---|---|---|
| 1 | Mesin: gerbang 0 salah, `jalan.py --set`, dan `silang.py` (kode, ukuran, level, nomor besi, dan tipe barang yang sama di lembar berbeda, barang ditunda) | semua | skrip, effort medium |
| 2 | Satu penilaian penuh: gampang dipahami, cocok teknis, bisa dipasang | semua | pemeriksa yang tidak menggambar, MAX |
| 3 | Cek ulang: catatan wajibnya sudah masuk, dan bagian yang berubah benar (`nilai.py beda`) | yang punya catatan wajib | pemeriksa yang sama |
| 4 | Cek penutup | struktur, pondasi, pipa, listrik, dan lembar yang isinya berubah sesudah nomor 3 | orang ketiga, MAX |

- Lembar di luar nomor 4 selesai di nomor 3. Tidak ada putaran dua penuh.
- Nomor 1 dijalankan sebelum nomor 2. Pemeriksa tidak menghabiskan waktu buat salah yang bisa dihitung mesin.
- **Temuan yang muncul di dua lembar langsung jadi aturan mesin**, tidak dibetulkan satu-satu.
- Yang paling sering lolos dari pemeriksa per lembar adalah angka yang tidak cocok antar lembar. Di set pertama cek penutup masih menemukan 6 catatan wajib di 7 lembar toilet dan plafon yang sudah lolos dua pemeriksa: tinggi pintu di potongan toilet lawan lembar pintunya, rangka plafon lawan lubang lampu, papan cove lawan pipa freon, dan panel lepas yang tidak punya celah. Empat pasangan itu dicocokkan skrip di nomor 1.
- Catatan yang tidak bikin orang salah pasang, salah ukur, atau salah beli dikumpulkan jadi satu daftar, tidak menahan lembarnya.
- **Sesudah nomor 2 isi lembar tidak diganti lagi kecuali catatannya.** Menyamakan nama benda, menambah kotak DITUNDA, dan mengganti detail yang dipakai banyak lembar dikerjakan sebelum dinilai. Di set pertama pekerjaan begini dilakukan sesudahnya, dan 83 lembar harus dicek lagi.
- **Tiap kali satu kode, ukuran, nama, atau detail diganti, yang lama dicari hari itu juga di semua lembar** dengan `silang.py sisa "yang lama"`. Lembar lain yang menggambar benda itu dibuka juga, karena tulisannya bisa sudah benar padahal gambarnya masih detail lama. Enam catatan wajib terakhir di set pertama semuanya jenis ini.

## Folder gambar satu proyek
| File | Isi | Yang boleh menulis |
|---|---|---|
| `daftar.json` | semua lembar: no, judul, skala, kelompok, jalur | pengatur |
| modul data proyek | as, level, dinding, bukaan, bahan, produk | pengatur |
| `a_<jalur>.py` | `LEMBAR = {"NO": fungsi}` | jalur itu |
| `keluar/<NO>.png, svg, json` | hasil dan daftar salahnya | jalur itu, lewat `jalan.py` |
| `keluar/status_<jalur>.md` | jadi, sedang apa, sisa, keputusan, temuan | jalur itu |
| `keluar/centang_<jalur>.json` | isi wajib yang sudah ada di lembar mana | jalur itu |
| `keluar/jawaban.md`, `keluar/putusan.md` | jawaban PA dari lapangan, dan putusan pengatur per jalur | pengatur |
| `keluar/nilai_<penilai>.json` | nilai dan yang harus dibetulkan, dari yang tidak ikut menggambar | penilai itu, digabung pengatur lewat `nilai.py catat` |
| `keluar/beda_rab.md` | selisih gambar terhadap RAB, dikumpulkan dan ditanyakan sekali | semua |
| `ditunda.json` | barang yang digambar tapi belum boleh dibeli dan dipasang, buat `silang.py ditunda` | pengatur |

```bash
S=~/serasa-skills/skills/serasa-gambar/scripts
python3 $S/jalan.py AR-0201                 # gambar dan cek gerbang, dijalankan dari folder gambarnya
python3 $S/jalan.py --semua                 # semua lembar dikeluarkan ulang, disebut mana yang berubah
python3 $S/silang.py rujuk                  # kode yang disebut bareng nomor lembar, tapi tidak ada di lembar itu. Juga: ukuran, level, besi, merek
python3 $S/silang.py sisa "50X12 LAMA"       # lembar yang masih menulis yang lama, termasuk catatan di kop. Dijalankan tiap kali kode, ukuran, atau nama diganti
python3 $S/silang.py ditunda                # lembar yang menggambar barang ditunda tanpa bilang DITUNDA. Daftar barangnya di ditunda.json
python3 $S/nilai.py beda ST-0502             # tulisan dan garis yang berubah sejak dinilai, buat cek ulang
python3 $S/nilai.py kop                     # nilai dipindah kalau yang berubah cuma kop, misalnya tanggalnya
python3 $S/jalan.py --kabar denah "Denah lantai 2"
python3 $S/progres.py --pasang "<nama proyek>"
python3 $S/progres.py --baru-saja           # lalu terbitkan daftarnya sebagai halaman
```

## Membagi jalur
- Satu file satu penulis. Yang butuh perubahan di file orang lain mengirim barisnya, bukan mengeditnya.
- Yang datanya ditunggu jalur lain jalan duluan. Contoh: letak tangki dan pipa luar sebelum lembar pipanya, panjang lewatan besi sebelum lembar stek.
- Satu jalur 3 sampai 6 lembar. Lebih dari itu dibagi dua, modulnya dipisah.
- **Paling banyak 3 sampai 4 jalur jalan bareng**, termasuk penilai (keputusan Nabil, 31 Des 2026). Totalnya sama, tapi jatah pemakaian tidak habis dalam satu jam dan pekerjaannya tidak bolak-balik berhenti. Sebelas jalur sekaligus pernah menghabiskan jatah lima jam dalam kurang dari satu jam.
- **Effort dibagi menurut jenis kerjanya**: mengeluarkan lembar, LayOut, PDF, cek angka, centang, dan halaman progres pakai medium. Struktur, MEP, bentrok, rancangan detail, dan penilaian lembar tetap MAX. Mutu dan jumlah lembarnya tidak dikurangi.
- Tiap jalur punya satu file tugas pendek (`keluar/tugas/<jalur>.md`): lembarnya, yang belum beres, dan putusan yang berlaku. Penggambar baru dengan konteks kecil lebih murah daripada membangunkan penggambar lama yang konteksnya sudah 200 ribu token ke atas.
- Penilai jalan begitu satu kelompok lembar tidak disentuh jalur mana pun, tidak menunggu setnya penuh. Yang dibetulkan sesudahnya cukup dinilai ulang lembar itu saja.
- Pembagian effort yang disetujui Nabil 31 Des 2026: struktur, MEP, cek bentrok, dan penilaian lembar selalu effort paling tinggi. Kerjaan yang sudah jadi skrip (ekspor lembar, LayOut, PDF, cocokkan angka) boleh medium. Sebelum medium dipakai buat menggambar, satu grup lembar di proyek berikutnya dicoba dulu dan dinilai pemeriksa yang sama.

## Titipan ke penggambar baru
Penggambar yang mulai dari nol membaca, urut: aturan jalur, fakta proyek, jawaban PA, putusan pengatur, lalu status jalurnya. Pesan tugasnya berisi: file yang boleh ditulis, lembar yang dikerjakan urut kepentingannya, angka yang sudah diputuskan, jalur lain yang memakai hasilnya, dan bentuk laporannya (maksimal 15 baris).

Statusnya ditulis tiap satu lembar jadi, cukup lengkap supaya orang lain bisa meneruskan tanpa bertanya. Kalau jalurnya berhenti lama, lebih murah dan lebih jernih mulai dengan penggambar baru dari file status daripada menyambung percakapan lama yang sudah penuh.

## Hemat tanpa menurunkan mutu
- Kesalahan yang muncul di dua lembar dibetulkan di sumbernya: simbol, data, atau aturan gerbang.
- Pemakaian terbesar datang dari konteks yang dibaca ulang tiap langkah, bukan dari menggambarnya. Baca fungsi yang dipakai saja, potong keluaran perintah, dan jangan membuka gambar yang sama dua kali.
- Semua lembar diperiksa sekaligus dengan `jalan.py --set` di latar belakang (2 sampai 3 menit). Aturan antar lembar cuma ketahuan dari situ.
- `--set` cuma memeriksa, gambarnya tidak ditulis ulang. Sesudah model atau data bersama berganti, jalankan `jalan.py --semua` (enam proses, sekitar 1,5 menit buat 138 lembar), lalu lihat lembar yang disebutnya berubah.
- Tulis, periksa sintaks, render, dan cek salah dalam satu perintah. Skrip yang dipakai bersama diperiksa `ast.parse` sebelum disimpan, karena satu salah ketik menghentikan semua jalur.
- Rancang petaknya dulu dengan angka, baru ditulis. Semua salah dibetulkan sekaligus, bukan satu label satu render.
- Gambar dilihat sekali tiap versi yang sudah 0 salah, ditambah paling banyak dua potongan zoom di bagian padat.
- Angka ukuran dan level dibaca dari data. Angka yang diketik basi begitu pipanya pindah.
- Nilai menempel ke isi gambarnya. Tanggal dan revisi di kop diganti paling akhir, sekali, lalu `nilai.py kop`. Lembar yang isinya ikut berubah dicek bagian itu saja (`nilai.py beda`).
- Set yang sudah dikirim lalu ada yang dibenerin: cuma lembar yang berubah yang naik nomor revisinya, dan sebabnya ditulis pendek di tabel PERBAIKAN di kopnya. Isinya di `kop["revisi"]`: `{"ST-0301": [["2", "BESI KOLOM", "02-01-27"]]}`. Daftar gambar menulis revisi tiap lembar, sampul menulis yang terbaru. Tanpa itu dua PDF dengan nomor revisi yang sama beredar di lapangan dan orang tidak tahu lembar mana yang harus diganti.
- Satu lembar harus keluar persis sama tiap dirender. Isi `set()` diurutkan dulu sebelum digambar. Tiga lembar kabel pernah berubah urutan garisnya tiap dirender, jadi nilainya kedaluwarsa sendiri.
- Keluaran `silang.py` itu daftar buat dibaca, bukan pasti salah. Di 138 lembar keluar sekitar 30 baris rujukan, dibaca lima menit, dan yang benar-benar salah ketangkap sebelum lembarnya dinilai orang.
- Yang tidak pernah dipotong: melihat gambarnya, mencocokkan ke sumber, dan satu penilaian penuh dari orang lain.

## Halaman progres
- Dibuat dari `sgk/halaman_progres.html` lewat `progres.py --pasang`. Halamannya membaca `status.json`, dan menyimpan persetujuan di database halaman.
- Pengatur melihat tiap lembar sebelum tampil. `--baru-saja` menahan lembar yang digambar ulang sampai dilihat, `keluar/tahan.json` menahan lembar yang belum pantas.
- Tombol setuju dan revisi ada di tiap lembar. Sebelum memperbarui halaman, komentar dan persetujuannya dibaca dulu.
- Sekali kirim paling banyak 256 berkas, termasuk yang dibuang, dan satu versi halaman paling banyak 512 berkas. `progres.py` sudah memecah kirimannya: kirim berurutan persis seperti yang dicetak, dengan daftar `remove` di kirimannya masing-masing. Set 138 lembar jadi empat kiriman.
- "Lolos cek" cuma muncul kalau tidak ada salah, dua nilainya minimal 8, dan gambarnya tidak berubah sejak dinilai.

## Waktu set pertama, buat patokan
138 lembar, 169 jam kerja semua pekerja dijumlah, 57 jam waktu kalender.

| Tahap | Bagian |
|---|---|
| Gambar pertama | 37% |
| Benerin hasil penilaian | 38% |
| Menilai dan mengecek, semua putaran | 15% |
| Model 3D dan memindahkan gambar ke model baru | 8% |
| Riset, aturan, hitungan biaya | 2% |

- Membetulkan makan waktu lebih lama daripada menggambar. Mengurangi putaran cek saja cuma menghemat sekitar 9%. Yang menghemat banyak itu keputusan dan hitungan yang selesai sebelum digambar, dan lembar contoh yang lolos sebelum sisanya dicetak.
- Yang paling lama dibetulkan selalu yang butuh hitungan: daftar besi, listrik dan AC, lalu pipa. Besi, jalur pipa, dan jalur kabel dihitung sampai beres dulu, baru denahnya digambar.
- Model yang diganti di tengah jalan memindahkan semua lembar sekali lagi, hampir 6 jam.
- Komputer yang tidur menghentikan semua jalur. Pastikan dicolok dan tidak tidur sebelum jalur panjang dimulai.

## Pelajaran dari set pertama (Andara, 30 Des 2026 sampai 2 Jan 2027)
- Satu tebal satu bahan satu kode di seluruh rumah. GRC sempat ditulis 6 dan 9 mm di lembar berbeda karena yang 6 tidak punya sumber.
- Dua benda tidak boleh berbagi kode, walau beda disiplin: S1 saklar dan S1 plat, J1 jendela dan J1 janggutan. Gerbang menolaknya.
- Detail yang benar di gambar belum tentu bisa dipasang. Tiap detail dibaca sebagai urutan kerja tukang: alatnya masuk dari mana, tangannya muat atau tidak, mana yang dicor duluan.
- Pabrik punya syarat pasang (kemiringan minimal, ruang bebas, boleh ditanam atau tidak). Dibuka sebelum digambar, bukan sesudah.
- Hebel di atas bukaan lebar butuh balok latei atau janggutan. Tanpa itu dindingnya duduk di kusen.
- Tinggi rumah sebelah dicari sebelum denah pertama digambar. Waktu baru ketahuan di akhir, tampak, potongan, denah, tangga, pipa, dan listrik ikut digambar ulang.
- Cek penutup masih menemukan puluhan catatan wajib di lembar yang sudah lolos dua pemeriksa. Hampir semuanya angka yang beda antar lembar, bukan gambar yang salah. Karena itu `silang.py` dijalankan sebelum pemeriksa, bukan sesudah.
- Yang harus ada sebelum cor (pelat tanam, stek tiang, selongsong, pipa kabel) gampang terlewat kalau cuma ditulis di lembar bendanya. Tulis juga di lembar beton yang dicor.
- Tabel tinggi pipa cuma menghitung ruas yang mendatar. Ikatan pipa yang dipasang dua lapis ditulis dua-dua tingginya, bukan tengahnya, karena di tengahnya tidak ada pipa.
- Ukuran sekrup ditulis per sisi kalau bahannya beda. Panel akses pernah ditulis satu ukuran buat hebel 50 dan kolom beton, dan baris yang dibetulkan malah sisi yang sudah benar.
- Skala kedua di kop harus punya gambar berjudul dengan skala itu. Potongan kecil di pinggir denah juga dikasih judul.
- Sesudah mengganti kata di banyak lembar, hasilnya dibaca lagi di gambarnya. Pernah satu angka hilang dan yang tercetak kode programnya, padahal gerbangnya bilang 0 salah.
