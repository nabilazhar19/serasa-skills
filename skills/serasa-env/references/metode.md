# Metode per tab

Semua perhitungan berjalan di browser (engine `viewport/web/engine/*.js`), memakai model analisis `env_model3d.json`, setelan `env_project.json`, dan EPW terpilih. Hari desain default = hari terpanas EPW (mis. 10 Sep untuk Tangerang TMYx). Pengguna juga bisa memilih 21 Mar/Jun/Sep/Des. Waktu (jam/tanggal) dipakai bersama oleh Matahari, Permukaan, dan Operative.

## Deteksi ruang (dasar Operative, Cahaya, Angin)
- Potongan denah per level FFL pada +1,2 m. Elemen padat (dinding, kaca, pintu, kusen, roster) = sekat. Dilasi 0,5 m menutup celah kusen, lalu lintasan kedua 0,3 m untuk ruang basah kecil (komponen 0,25–6 m², ruang ≥ 0,9 m²).
- Daun pintu terbuka (pecahan komponen pintu yang berkelas `lain`, bernama sama dengan bagian `pintu`) **bukan** sekat.
- Ruang beratap (atap/pelat < 9 m di atasnya) = ruang analisis. Sisanya = "Area luar".
- Id ruang `L<lantai>@<x>,<y>` (m, koordinat model). Nama: `room_names` di `env_project.json`, default `Ruang k`.

## Matahari (sun study)
Posisi matahari NOAA, shadow map real-time. Sinar masuk lantai dihitung dengan ray tracing grid 22 cm per ruang. Berkas sinar dan lintasan matahari bisa dinyalakan/dimatikan. **Bangunan tetangga** (Pengaturan lanjutan): massa sederhana kiri, kanan, dan belakang dengan tinggi yang diatur. Hanya untuk bayangan, tidak masuk Angin. Gunakan untuk kawasan padat dan sebutkan tingginya di laporan.

## Permukaan (surface temperature)
Beda hingga 1D transien per lapisan konstruksi (`data/constructions.json`, pilihan per kelas di Siapkan). Respons 24 jam, radiasi matahari ray-traced per bidang. Warna 25–40 °C (biru→ungu→merah→oranye→kuning) plus angka per bidang (ekstrem saja agar tidak penuh).

## Operative (suhu operative per ruang)
- ISO 13790 5R1C per ruang, 8760 jam EPW. Ditampilkan hari desain plus snapshot per jam.
- Penghuni `min(2, luas/8)` orang. Kopel partisi ke ruang sebelah U 1,2 W/m²K pada separuh keliling non-selubung.
- Ventilasi alami BS 5925 (angin + stack). Skenario: **Jendela adaptif** (default: terbuka penuh saat udara dalam lebih panas dari luar, 30% bila tidak), Buka malam saja (19:00–07:00), Tertutup.
- Batas nyaman: **Adaptif 17,5–31,5 °C (standar laporan, default)**, ASHRAE 55 adaptif 80% bulanan (0,31·Tpma + 17,8 + 3,5), atau Tetap (`comfort_max`).
- Warna pelat lantai 25–35 °C (biru = sejuk, putih ≈ 30, merah = panas). Ada laporan per ruang, grafik 24 jam, suhu maksimum, dan **iterasi pembanding** (`results/thermal_iter.json`).

## Cahaya (daylight)
Faktor cahaya siang (DF) langit CIE overcast: SC ray tracing (VLT kaca) + IRC split-flux BRE. Langit 10.000 lux, bidang kerja 0,75 m. Gelap < 1%, sangat terang > 5% (potensi silau).

## Angin & ventilasi
- Wind rose EPW: arah dominan dan kecepatan @10 m.
- Skenario bukaan: **Semua jendela & pintu terbuka (default)** atau Pintu tertutup (jendela & roster saja).
- ACH per ruang dihitung dengan BS 5925 (cross + stack). Ini angka formula, **optimistis** bila site tertutup.
- Aliran 2D Lattice-Boltzmann D2Q9 pada potongan FFL+1,2 m (sel 30 cm). Dinding & kaca mati padat. Jendela yang bisa dibuka, roster/grating (porositas), dan pintu (sesuai skenario) tembus. Panah 3D menunjukkan ruang yang dimasuki angin.
- Bangunan tetangga/dinding batas yang tidak dimodelkan tidak dihitung. Sebutkan di laporan. Site yang diapit di 3 sisi wajar memberi kecepatan dalam ruang ≈ 0.

## Energi
OTTV/RTTV SNI 6389:2020 (SF per orientasi, TDEK, ΔT 5 K). Batas OTTV ≤ 35 W/m², RTTV ≤ 35 W/m². Beban AC dari 5R1C, lampu & lain-lain per luas. Tarif PLN. IKE kWh/m²·th.

## Batasan umum (selalu disebut di laporan)
Indikatif untuk perbandingan desain, bukan simulasi tersertifikasi. Arah utara dan EPW harus dikonfirmasi. Bangunan/pohon sekitar tidak dimodelkan kecuali ada di SKP dan ikut ekspor (atau massa tetangga sederhana di tab Matahari, untuk bayangan saja). Konstruksi default per kelas bila tidak dipilih.
