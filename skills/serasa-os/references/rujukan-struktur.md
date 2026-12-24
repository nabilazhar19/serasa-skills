# Rujukan rumus struktur

Rumus di `tulangan.cjs` dan `tulangan_bawah.cjs`, dan sejauh mana sudah dicocokkan. Teks SNI 2847:2019 dan SNI 1726:2019 sendiri **belum dibuka**. Nomor pasal ditulis dari ACI 318-14, yang jadi acuan SNI 2847:2019. Begitu PDF SNI ada, cocokkan satu per satu dan ubah statusnya di sini. Jangan bilang "sesuai SNI" untuk baris yang statusnya belum.

Status: **cocok** = angkanya sama dengan sumber luar yang disebut (bukan teks SNI). **belum** = baru dari pengetahuan AI. **uji** = penyelesaian mekanikanya diuji dengan hitungan mandiri, tapi batas dan faktornya belum dicocokkan.

| Bagian | Aturan yang dipakai | Status | Sumber |
|---|---|---|---|
| Sengkang kolom khusus | s maks b/4, 6db, 100-150 dari hx; di luar sendi 6db, 150 | cocok | [T] |
| Sengkang kolom menengah | 8db, 24ds, b/2, 300 | cocok | [T] |
| Luas kekangan kolom | 0,3(Ag/Ach-1)fc/fyt; 0,09fc/fyt; 0,2kf·kn·Pu/(fyt·Ach) | cocok | [T] |
| Batas hx 200 mm kalau Pu > 0,3Ag·fc | 18.7.5.2 | cocok | [S] |
| Kolom khusus | sisi min 300, rasio min 0,4, tulangan maks 6%, kuat kolom 1,2x balok | cocok | [N] |
| Balok khusus | rasio maks 0,025, lebar min 0,3h, bentang bersih min 4d | cocok | [N] |
| Joint | tinggi kolom min 20db, panjang kait fy·db/(5,4√fc) | cocok | [N] |
| Kuat geser joint | 1,7 / 1,2 / 1,0 √fc·Aj | belum | |
| Sengkang balok khusus | d/4, 6db, 150 | belum | |
| Sengkang balok menengah | d/4, 8db, 24ds, 300 | cocok | [U] |
| Momen positif tumpuan min 1/2 (khusus), 1/3 (menengah) | 18.6.3.2, 18.4.2.2 | belum | |
| Lentur dan aksial-lentur | blok tegangan persegi, φ 0,65-0,9 | uji | |
| Geser, puntir, tulangan minimum balok | 22.5, 22.7, 9.6.1.2 | belum | |
| Kelangsingan kolom: abaikan kalau k·lu/r ≤ 22, kekakuan 0,7 dan 0,35 Ig, Pc, pembesaran goyang per tingkat, pembesaran sepanjang batang, batas 1,4 | 6.2.5, 6.2.6, 6.6.4 | cocok | [L] |
| Panjang tekuk k rangka bergoyang | persamaan nomogram R6.2.5 | uji | angkanya cocok dengan contoh [L] (ψ 11 dan 1,0, k 1,9) |
| Tekuk rangka penuh, pemeriksaan kedua kolom langsing (EI 0,4 dan 0,35 Ig, puntir balok 1%, cadangan 0,75) | analisis stabilitas, padanan 6.6.4 | uji | cocok dengan rumus Euler dan dengan hitungan terpisah di Python untuk model Andara |
| Pelat sebagai pengikat gempa | lempeng sebidang, kekakuan retak 0,25; geser 0,75·0,17√fc·t tanpa besi pelat | belum | lendutan lempeng diuji ke teori balok, beda 3% |
| Pelat | tebal min 8.3.1.2, momen koefisien, tulangan min 0,0020 / 0,0018 | belum | |
| Pile cap: tinggi efektif min 300, reaksi tiang di potongan kritis, geser satu arah, pons √fc·bo·d | 13.4.2.1, 13.4.2.5, 22.5.5.1, 22.6.5.2(a) | cocok | [P] |
| Pile cap: tulangan min 0,0018·420/fy, 0,0014; jarak maks 3h, 450 | 7.6.1.1, 7.7.2.3 | cocok | [P] |
| Pile cap: dua suku pons lain, geser muka kolom 0,83√fc, pons tiang, penyaluran tulangan kolom | 22.6.5.2(b)(c), 9.9.2.1, 25.4.9.2 | belum | |
| Telapak | tekanan tanah eksentris (uji), geser, pons, tinggi efektif min 150 | belum | |
| Tiang KDS D | min 4 batang, rasio 0,005, panjang L/2, 3 m, 3D; ikatan D10 sampai D500 mm; jarak bawah 12db, D/2, 300 | cocok | [C] |
| Tiang KDS D, kekangan 3D di kepala | setengah rasio spiral 18.7.5.4 | belum | [C] menyebut 18.7.5.2-18.7.5.4 tanpa faktor setengah |
| Tiang KDS C ke bawah | rasio 0,0025, panjang L/3 | belum | |
| Kedalaman jepit tiang | 1,4R, k = 67su, su = qc/17 | belum | |
| Tangga | satu arah wL²/8, tebal min L/20·(0,4+fy/700) | belum | |
| Gempa | R, Cd, faktor kuat lebih 3, koefisien situs, batas simpangan | belum | |

Sumber: [L] [StructurePoint, slender columns sway frame ACI 318-14](https://structurepoint.org/pdfs/Slender-Concrete-Columns-Sway-Frame-Moment-Magnification-ACI318-14-PCA.htm) · [T] [Tekla, transverse reinforcement columns seismic ACI 318](https://help.trimble.com/doc/tekla-structural-designer/2025/ref_transversereinforcementcolumnsseismicaci318) · [S] [STRUCTURE magazine, confinement of special moment frame columns](https://www.structuremag.org/article/confinement-of-special-reinforced-concrete-moment-frame-columns/) · [N] [NIST GCR 16-917-40](https://nvlpubs.nist.gov/nistpubs/gcr/2016/NIST.GCR.16-917-40.pdf) · [U] [tinjauan pustaka UM Surabaya, mengutip SNI 2847 pasal 18.4.2](https://repository.um-surabaya.ac.id/id/eprint/15837/3/Bab%20II_Rery%20Aprillio%20Feizal%20Berliansyah_20181333042.pdf) · [P] [StructurePoint, pile cap ACI 318-14](https://structurepoint.org:443/publication/pdf/Pile-Supported-Foundation-(Pile-Cap)-Analysis-Design-ACI318-14.pdf) · [C] [California Building Code 1810.3.9.4.2](https://gocodebook.com/us/california/california-building-code/concrete/seismic-design-and-reinforcement)

## Penyederhanaan yang perlu diketahui
- Kelangsingan: hitungan per kolom merangkai kolom sampai bertemu balok searah, jadi cenderung terlalu berat dan cuma dipakai sebagai saringan. Yang lewat 1,4 diperiksa dengan tekuk rangka penuh. Pelat, dinding bata, dan puntir balok tidak diandalkan menahan di keduanya.
- Pelat: kekakuan retak 0,25 adalah pilihan, bukan angka pasal. Hasil Andara dicoba di 0,15 sampai 0,5; elemen yang berubah banyak ada di dekat upstand. Geser pelat dibaca di persentil 95 luasnya, jadi puncak di titik temu balok tidak ikut.
- Cap satu tiang tidak menahan momen: tumpuannya sendi tepat di as tiang, kolomnya dihubungkan batang kaku ke sana, dan momen akibat geseran kolom ke tiang masuk ke sloof. Ini anggapan berat, karena bantuan tanah di sekitar tiang tidak dihitung.
- Tulangan balok yang tidak muat selapis (jarak bersih 25 mm) dihitung berlapis, jadi lengan momennya berkurang.
- Pons pile cap belum memasukkan momen kolom tak seimbang sebagai tegangan tambahan; momennya masuk lewat reaksi tiang. Hal yang sama berlaku untuk telapak lewat tekanan tanah maksimum yang dianggap rata.
- Gaya lateral ditahan tiang sepenuhnya, tanpa bantuan tanah di samping cap dan sloof.
- Tangga dianggap ditumpu sendi di kedua ujung. Bentuk L atau U tidak dibaca dari model; ukurannya ditanyakan dan diisi di `tangga` pada `struktur_desain.json` atau `struktur_ded.json`.
