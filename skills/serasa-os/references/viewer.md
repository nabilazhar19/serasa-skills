# Viewer 3D Serasa OS

Spesifikasi untuk v0 di serasa.cloud. Contoh yang sudah jalan ada di prototipe (`web/src/26-lapisan.js`, `10-tiga.js`), diuji di desktop dan HP pada 18 Des 2026.

## Layar utama proyek (23 Des 2026)
- `#/<proyek>` membuka 3D penuh dengan satu baris tipis di bawah. Baris dan tombol minggir waktu model digeser, daftar baru terbuka kalau diketuk. Meja kerja rinci tetap di `#/<proyek>/<mode>`.
- Lapisan: Arsitektur, Struktur, MEP (bisa per jenis), atau Struktur + MEP. Yang lain jadi bayangan atau disembunyikan. Berlaku juga di Lihat dalam.
- Lihat dalam: berdiri setinggi mata 1,6 m. Ketuk lantai buat pindah, geser buat nengok, tuas kecil buat jalan, atau pilih ruang di denah kecil. Nama ruang dari data ruang proyek atau hasil Env.
- Ukur: tegak lurus (dinding ke dinding, lantai ke plafon) atau dua titik yang nempel ke sudut, tengah tepi, tepi, atau permukaan. Yang diukur permukaan di model, jadi tebal plester yang belum dimodel tidak ikut.
- Gambar kartu dibuat otomatis dari model tiap terbit; pilihan sendiri (sudut 3D atau unggahan render) tidak tertimpa.

## Lapisan
Perabot (kelas `perabot` dan `meja`, dari tag `INT`/`FURNITUR` atau kode `MD-*`) punya pilihan Tampil atau Sembunyi sendiri di panel Lapisan. Yang disembunyikan tidak menghalangi klik dan alat ukur.

Tiga lapisan disiplin, masing-masing punya tombol nyala-mati, geser opacity 10–100%, dan tombol Label sendiri.

| Lapisan | Kategori elemen | Label di 3D |
|---|---|---|
| Struktur | pondasi, sloof, kolom, ring, latei, balok, plat, tangga, rangka atap, urugan | kode tipe, ukuran beton b/h, peil (`RB-1515 15/15 +1,877`). Profil baja cukup kode tipenya. Batang rangka atap tidak diberi label satu-satu |
| Arsitektur | dinding, lantai, keramik, kusen, kaca, atap, plafon, sanitair, perabot | nama ruang di tengah ruang, 1,1 m di atas lantai |
| MEP | plumbing, listrik, AC | nama sistem dan ukuran (`Air bersih 3/4"`, `Stopkontak`), pipa diwarnai per sistem |

- Disiplin dibaca dari atribut `serasa.disiplin`. Kategori hanya cadangan kalau atributnya kosong.
- Elemen yang dipilih tetap terlihat walau lapisannya dimatikan.
- Lapisan tidak dipakai saat menampilkan pasangan bentrok, fokus temuan, dan lembar gambar; tampilan itu punya aturannya sendiri.
- Pilihan cepat: **Semua**; **Struktur** (struktur + label, arsitektur 15%, MEP mati); **Cek MEP** (MEP + label + pipa ditebalkan, arsitektur 12%, struktur 20%); **Nama ruang** (arsitektur + label, atap disembunyikan, MEP mati).
- Pilihan disimpan per perangkat, bukan di server.

## Label
- Label yang bertumpuk jadi titik kecil; yang lebih dekat ke kamera didahulukan. Ketuk elemen untuk kartu lengkap: kode, tipe, ukuran, peil, letak dari as, tahap, baris RAB, lembar gambar.
- Tombol Label di rail menyembunyikan semua label sekaligus.

## MEP
- Pipa ditebalkan: silinder sepanjang sumbu tiap ruas dengan warna sistem, digambar di atas lapisan lain yang transparan, supaya jalur terbaca dari jauh.
- Warna sistem: air bersih `#2a8cf0`, air panas `#e5484d`, air bekas `#8e9aa6`, air kotor `#8a5a2b`, air hujan `#2fb7a6`, vent `#6aa84f`, luapan `#58b0c9`, kabel stopkontak `#f08c00`, kabel lampu `#e0a800`, kabel tanpa rincian (`kabel`) `#e8b500`, titik listrik `#d9480f`.

### Standar memodel MEP di SketchUp
| Sistem | Tag | `serasa.sys` |
|---|---|---|
| Air bersih | `MEP-AB` | `air-bersih` |
| Air panas | `MEP-AP` | `air-panas` |
| Air bekas | `MEP-ABK` | `air-bekas` |
| Air kotor | `MEP-AK` | `air-kotor` |
| Air hujan | `MEP-AH` | `air-hujan` |
| Vent | `MEP-VT` | `vent` |
| Luapan | `MEP-LP` | `luapan` |
| Kabel stopkontak | `MEP-LS` | `kabel-stop` |
| Kabel lampu | `MEP-LL` | `kabel-lampu` |
| Kabel, belum dibedakan | | `kabel` |
| Titik listrik (lampu, saklar, stopkontak, MCB) | `MEP-LT` | `titik` |

- Satu ruas lurus = satu grup, dengan atribut `serasa`: `kode` (`AB-01`), `sys`, `D` (diameter luar, cm), `bahan` (`PVC AW`), `L` (m, diisi sync), `tegak` (true/false).
- Sync menulis titik ujung sumbu `p0` dan `p1` (cm) supaya pipa miring juga tergambar benar. Tanpa titik ujung, viewer memakai sumbu terpanjang kotak batas.
- Septic tank, bak kontrol, dan sumur resapan masuk sistem air kotor atau air hujan.
- Model lama yang memakai tag `MEP-PLB` atau `MEP-ELK` tetap terbaca; sistemnya diambil dari atribut `sys`, atau ditanyakan sekali per grup saat konversi.

## Tekstur
- Katalog Tipe punya kolom `tekstur`: `pola` (`grid`, `subway`, `herringbone`), ukuran ubin (cm), `nat` (mm), `warna`, `natWarna`.
- Viewer membuat kanvas 4×4 ubin (1024 px, 512 px di HP), nat minimal 3 px, UV dipetakan per arah muka dalam meter, filter anisotropik maksimum.
- Tekstur dari SketchUp tetap dipakai untuk bahan selain keramik (kayu, batu) lewat ekspor glTF.
- Tekstur mati otomatis saat lapisannya transparan atau elemennya sedang disorot.

## Layar penuh
- Tombol Layar penuh di rail. Android dan desktop memakai Fullscreen API.
- Safari iPhone belum mendukung layar penuh untuk selain video: panel 3D dibentangkan menutupi layar, lalu muncul petunjuk Bagikan › Tambah ke Layar Utama. Halaman perlu manifest dengan `display: standalone` supaya bilah Safari hilang.
- Saat masuk dan keluar layar penuh, kamera dipaskan ulang. Tombol "Keluar layar penuh" selalu terlihat.

## Batas kinerja HP
- Paket per lantai untuk proyek besar; detail furnitur dibuang dari paket.
- Target: ≤300 ribu segitiga dan ≤150 draw call di HP; label maksimal sekitar 150 sekaligus.
