# Rekap RAB dan luas konstruksi ekuivalen

Buat atau perbarui tab `Rekap RAB` di file yang memuat RAB proyek. Ambil nomor bab, judul, subtotal kolom K, dan Total RAB dari posisi live. Gunakan rumus antar-tab serta tautan klik dari nama bab ke baris sumber. Persentase bab = subtotal bab ÷ Total RAB. Hubungkan baris total langsung ke sel Total RAB dan cek jumlah subtotal serta persentase. Pertahankan urutan dan gunakan warna bab yang sama dengan RAB, dari [palet resmi](sheet-format.md#palet-dan-gaya-resmi).

Contoh untuk subtotal di K23, total rekap C14, dan judul bab di B12. Ganti nama tab, baris, dan gid dengan metadata proyek. Tautan klik dapat dibentuk dari nomor baris sumber agar tetap mengikuti pemindahan baris.

```text
C4  ='RAB Proyek'!K23
D4  =IF($C$14>0;C4/$C$14;"")
B4  =HYPERLINK("<URL spreadsheet>#gid=<gid RAB>&range=B"&ROW('RAB Proyek'!B12);'RAB Proyek'!B12)
```

## Susunan rekap

Untuk format standar dengan sepuluh bab, gunakan baris 3 untuk judul kolom, 4–13 untuk bab, 14 untuk Total RAB, dan 17 untuk luas bangunan menurut RAB. Mulai tabel luas konstruksi pada **baris 18** dengan kolom **Area konstruksi**, **Luas acuan (m²)**, **Koefisien**, dan **Luas ekuivalen (m²)**. Jika jumlah bab berbeda, sesuaikan posisi agar bagian rekap dan rincian luas tidak saling menimpa. Pada rekap aktif, pertahankan posisi yang pengguna tetapkan.

Satu area atau bagian dengan dasar ukur berbeda mendapat satu baris. Tautkan luas acuan ke volume RAB yang tepat atau ke register ukur di Audit jika luas baru berasal dari model atau denah. Gunakan koefisien numerik yang dapat diedit. Rumus tiap baris adalah `luas acuan × koefisien`. Jumlahkan luas ekuivalen dan gunakan hasil itu sebagai pembagi harga konstruksi. Tandai luas taksiran dan catat dasarnya di sumber.

| Area | Koefisien awal | Dasar luas |
|---|---:|---|
| Interior | 1,00 | Pisahkan per lantai dan ambil luas ruang dalam. Keluarkan komponen yang sudah dibobot dalam angka luas acuan sebelum memasukkannya pada baris terpisah. |
| Decking, teras atau balkon | 0,50 | Luas denah sesuai batas pekerjaan. Catat bila luas acuan untuk rekap berbeda dari luas pemasangan finishing. |
| Void | 0,50 | Proyeksi horizontal bukaan pada lantai yang terbuka. Keluarkan pelat, bordes dan planter yang dihitung pada level itu. Lantai di bawah void tetap mengikuti luas indoor yang sebenarnya. |
| Dak | 0,50 | Proyeksi horizontal dak relevan. Untuk bidang miring gunakan luas muka × cosinus kemiringan atau ukur proyeksinya langsung. Pisahkan dari luas waterproofing upturn dan permukaan vertikal. |
| Carport beratap | 0,30 | Luas lantai yang berada di bawah gabungan proyeksi kanopi dan atap permanen. Hitung irisan dengan footprint carport dan gabungkan area beratap yang tumpang tindih. |
| Carport terbuka | 0,10 | Total luas carport dikurangi lantai carport beratap. Kedua bagian harus kembali ke luas carport acuan. |
| Lanskap dan planter | 0,10 | Pisahkan taman, planter, dan bidang lanskap keras yang diukur. Bobot 0,10 untuk lanskap di luar planter adalah acuan anggaran yang dapat dikoreksi. Hitung satu bidang sekali meski terdiri dari beberapa lapisan, seperti grating di atas gravel atau media tanam di bawah turf. |

Gunakan koefisien proyek jika ditentukan pengguna. Catat keputusan untuk setiap area tambahan. Jika luas bangunan sumber sudah berisi decking ekuivalen, tautkan angka itu untuk pembagi harga bangunan dan ambil kembali komponen indoor bersih untuk rincian konstruksi. Catat basis decking dan bobot semula di Audit agar perubahan koefisien rekap tidak mengubah angka indoor.

## Harga per m² dan format angka

- **Harga per m² bangunan** = Total RAB ÷ luas bangunan dari tab RAB.
- **Harga per m² konstruksi ekuivalen** = Total RAB ÷ jumlah luas ekuivalen dari rincian rekap.
- Gunakan rumus numerik dan kosongkan hasil jika pembagi nol. Jangan membulatkan input luas di antara tahap hitung.
- Pakai format angka kustom `[$Rp-421]#,##0" / m²"`. Di Google Sheets, buka **Format → Angka → Format angka kustom**. Teks di dalam tanda kutip hanya muncul pada tampilan. Nilainya tetap angka dan dapat dipakai dalam rumus lain.

Verifikasi persentase mencapai 100% jika Total RAB positif, seluruh subtotal sesuai sumber, luas carport teralokasi sekali, dan kedua harga per m² sesuai pembaginya. Samakan `luasan.ekuivalen` pada input proyek dengan rekap yang telah diperiksa jika nilai itu dipakai sebagai pembagi di viewport.

Jika terdapat versi spek atau fase, beri label jelas pada basis biaya. Gunakan total satu versi RAB pada satu perhitungan harga per m². Jika rekap memuat subtotal fase, tautkan ke subtotal fase pada versi tersebut dan cocokkan dengan Total RAB setelah memasukkan biaya yang fase-nya belum ditetapkan.
