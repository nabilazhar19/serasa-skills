# Checklist 7 tahap perencanaan

File ini dicetak dari `scripts/tahapan.py --dokumen`. Ubah isinya di skrip, bukan di sini.

- Dinilai **skrip**: dari data proyek, tidak bisa ditandai tangan. **AI**: dikerjakan AI, wajib ada bukti. **PA**: keputusan orang, ditanyakan satu per satu.
- Tahap berikutnya belum bisa ditandai lulus selama tahap sebelumnya belum lulus atau ditunda. Kalau pengguna minta hasil dari tahap yang lebih jauh, kerjakan, tapi sebut bahwa hasilnya belum sah dan butir mana yang kurang.
- Boleh lanjut dulu: PA bisa menunda butir tahap 1-4 atas namanya dengan alasan (`--tunda`). Tahap berikutnya terbuka, tapi butirnya tetap tampil sebagai utang dan semuanya harus beres sebelum tahap 5, karena gambar kerja dipakai membangun.
- Analisis lingkungan opsional: ditawarkan sekali sesudah arsitektur dikunci, tidak menahan tahap, dan boleh dilewati. Modelnya arsitektur saja. Perubahan struktur atau MEP tidak membuka lagi butirnya, perubahan arsitektur iya.
- Model berubah: butir yang memakai disiplin itu minta dicek ulang.
- Struktur tidak menunggu persetujuan orang; yang menentukan lulus adalah hitungannya. Butir 2.5 dan 2.7 cuma bisa dikecualikan atas nama orang yang memutuskan, dan pengecualiannya terus ditampilkan.

## 1. Validasi denah dan 3D arsitektur

Masukan: SKP arsitektur dan denah. Hasil: model ARS berkode, beda denah dan 3D nol, analisis lingkungan kalau dipakai.

| Butir | Dinilai | Lulus kalau | Langkah atau pertanyaan |
|---|---|---|---|
| 1.1 Data dasar proyek | PA | lokasi, fungsi, jumlah lantai, penanggung jawab, dan target biaya tercatat di kartu | Lokasinya di mana, berapa lantai, dan siapa penanggung jawab tiap bagiannya? |
| 1.2 Model 3D dibuat dari bahan yang ada (kalau belum ada skp) | AI | semua lantai di denah atau brief sudah jadi model berkode | Bangun model sederhana berkode dari denah. Ukuran yang tidak tertulis ditanyakan, jangan diukur dari gambar. |
| 1.3 Denah per lantai diambil dari 3D (kalau belum ada denah) | AI | tiap lantai punya denah dari model dan PA mengenali semua ruangnya | Potong model per lantai jadi denah, tunjukkan ke PA. |
| 1.4 DWG dibaca per layer (kalau ada dwg) | AI | layer dinding, kusen, dan as sudah dipetakan; skala dicek ke satu ukuran tertulis | Petakan layer DWG dan cek skalanya. |
| 1.5 DED lama dibandingkan dengan 3D (kalau ada ded) | AI | tiap beda DED dan 3D tercatat beserta mana yang dipakai | Audit DED per lembar terhadap model. DED jadi pembanding, bukan sumber. |
| 1.6 Bagian yang sudah dibangun dicatat (kalau ada bangun) | AI | elemen yang sudah jadi diberi fase eksisting dan ukurannya dikunci | Tanya bagian mana yang sudah jadi di lapangan, lalu tandai di model. |
| 1.7 Elemen lama, bongkar, dan baru dipisah (kalau ada renovasi) | AI | semua elemen punya atribut fase | Beri fase eksisting, bongkar, atau baru ke tiap elemen. |
| 1.8 Semua elemen berkode | skrip | 0 elemen tanpa kode dan 0 kode ganda di QA | Jalankan `kode`, `sync`, lalu `cek`. |
| 1.9 Denah dan 3D cocok | AI | ruang, ukuran, bukaan, dan tangga di denah sama dengan model; beda = 0 atau sudah diputuskan | Bandingkan denah dan model per ruang, tanyakan tiap beda. |
| 1.14 Nama ruang | AI | semua ruang yang kebaca dari model punya nama; nama ikut denah, yang tidak ada di denah pakai usulan AI | Isi nama ruang dari denah, lalu beri nama usulan buat sisanya tanpa bertanya. Sebutkan ke PA nama mana yang usulan. |
| 1.10 As, level, tangga, dan tinggi bebas | AI | as dan level dikunci; injakan tangga nyaman (2R+T 60-65 cm, tanjakan maks 18 cm); tinggi bebas minimal 2,0 m | Cek as, level, dan tangga di model. |
| 1.11 Tebal dinding dan kolom rata | AI | tebal hebel, plester, dan aci dihitung dari lebar kolom; kolom tidak menonjol | Hitung susunan lapisan dinding per lantai dari lebar kolom. |
| 1.15 Kusen dimodel sekali | skrip | tidak ada pintu atau jendela yang dihitung dua kali, misalnya versi terbuka dan tertutup | Pilih satu versi yang dihitung, pindahkan yang satu lagi ke tag tanpa kode. |
| 1.16 Arsitektur bisa dibangun | AI | model sudah dilihat lewat potongan di tangga, toilet, talang, fasad, dan plafon: atap bertemu pas di nok dan jurai, talang dan penutupnya ada, plafon punya rangka, penggantung, dan tepi, toilet dan ruang luar turun 50 mm, shower lebih rendah lagi, dan sanitairnya muat menurut gambar pabrik | Potong model di titik-titik itu, bandingkan satu per satu dengan logika konstruksi. Yang belum ada dimodelkan sekarang, jangan ditunda ke gambar. |
| 1.17 Analisis wajib arsitektur | skrip | tiap baris di lembar kerja analisis.py tahap 1 dijawab dengan angka dan bukti, temuannya sudah dibereskan, dan titik kelilingnya sudah dilihat di potongan | Jalankan analisis.py --tahap 1, jawab barisnya satu per satu. |
| 1.12 Arsitektur dikunci | PA | PA menyatakan denah dan 3D ini yang dipakai | Denah dan 3D ini sudah final buat lanjut ke struktur? |
| 1.13 Analisis lingkungan (opsional) | AI | matahari, suhu, cahaya, dan angin dihitung dari model arsitektur saja tanpa tag struktur dan MEP, tidak ada ruang yang bocor, dan ruang yang panas, gelap, atau pengap sudah ditunjukkan ke PA | Jalankan serasa-env dari model arsitektur. Tag STR dan MEP masuk exclude_tags. Pelat yang jadi satu-satunya lantai atau atap tetap diikutkan supaya ruangnya tertutup. Tunjukkan temuannya ke PA; kalau desain berubah, butir arsitektur dicek ulang. |

## 2. Struktur

Masukan: model ARS yang sudah lulus, mutu bahan, lokasi, data tanah. Hasil: model STR, struktur.json, tulangan.json.

| Butir | Dinilai | Lulus kalau | Langkah atau pertanyaan |
|---|---|---|---|
| 2.1 Struktur lama diaudit (kalau ada struktur) | AI | tiap beda antara struktur lama, model, dan hitungan baru tercatat | Baca tabel tipe dan denah struktur lama ke struktur_ded.json, bandingkan dengan hitungan. |
| 2.10 Kondisi lapangan jelas (kalau ada bangun) | AI | bagian yang sudah dibangun, ukurannya, dan bedanya dengan gambar dan model diambil dari catatan terakhir atau dijawab orang yang tahu; hitungan memakai yang di lapangan | Baca dulu catatan lapangan terakhir. Yang belum tercatat ditanyakan sekali: bagian mana yang sudah dibangun, dan ada yang beda dari gambar? |
| 2.2 Data hitungan lengkap | skrip | mutu beton, mutu besi, selimut, Ss, S1, dan kelas tanah terisi | Mutu beton dan besinya berapa, dan ada laporan tanah atau sondir? |
| 2.3 Rangka lengkap di model | skrip | pondasi, sloof, kolom, balok, dan pelat ada di model | Susun kolom di titik yang tertutup dinding, balok mengikuti bentang, sampai pondasi. |
| 2.4 Rangka tersambung | skrip | struktur.json cocok dengan model sekarang dan tidak ada elemen lepas | Jalankan rangka_beton.py, sambungkan elemen yang lepas. |
| 2.5 Kekuatan dan tulangan | skrip | tulangan.cjs menyatakan semua kolom, balok, sloof, pelat, lendutan, simpangan, dan tiang lulus | Jalankan tulangan.cjs. Yang gagal dicarikan letak atau bentuk yang tidak mengganggu arsitektur dulu, baru diperbesar, lalu ulangi. |
| 2.6 Rangka atap | AI | rangka tertutup segitiga, semua batang bertemu di buhul, penyaluran ke kolom atau ring balok jelas | Modelkan rangka atap dan tumpuannya. |
| 2.7 Pondasi dan tangga | skrip | tulangan.cjs menyatakan semua pile cap, tiang, telapak, dan tangga lulus, dan tidak ada data yang masih ditanyakan | Jawab yang ditanyakan tulangan.cjs, perbesar yang gagal, lalu hitung ulang. |
| 2.8 Struktur cocok dengan arsitektur | AI | tidak ada kolom atau balok yang memotong bukaan, tangga, atau tinggi bebas | Cek struktur terhadap bukaan dan ruang di 3D. |
| 2.12 Dinding, lantai, dan tangga menyatu dengan beton | skrip | dinding naik dari beton sampai balok, plat, atau atap; semua yang diinjak punya beton di bawahnya; beton yang dicor bareng tidak bercelah | Perbaiki di model menurut daftar temuannya, lalu sync. Yang memang disengaja dicatat atas nama PA. |
| 2.13 Variasi besi dibatasi | skrip | ukuran beton yang sama paling banyak punya tiga macam besi | Samakan besi elemen yang mirip ke yang lebih kuat, lalu hitung ulang. |
| 2.14 Analisis wajib struktur | skrip | jejak beban, hitungan tangan, sambungan ke beton lama, ujung yang menggantung, dan urutan cor dijawab di lembar kerja analisis.py tahap 2, dan baris berisikonya dibaca sesi kedua | Jalankan analisis.py --tahap 2 dengan effort tertinggi, jawab barisnya satu per satu. |
| 2.9 Bagian yang belum dihitung otomatis | AI | yang tertulis di belum_dihitung di tulangan.json dihitung terpisah atau dinyatakan tidak ada, hitungannya disimpan | Hitung yang ada di daftar belum_dihitung di tulangan.json dan simpan hitungannya. |
| 2.11 Hasil lolos dua hitungan terpisah | AI | daftar beban dicocokkan ulang ke model (dinding, tangga, tandon, tanaman, atap), lalu elemen paling berat dan tiap jenis tumpuan dihitung ulang dengan cara yang tidak memakai mesin yang sama; bedanya kecil atau sebabnya sudah diketahui | Cocokkan daftar beban ke model dulu, karena dua hitungan dengan daftar yang sama bisa sama-sama salah. Lalu hitung ulang dengan cara lain sebelum rencana struktur ditunjukkan ke PA. Kalau hasilnya beda, cari sebabnya dulu. |

## 3. MEP

Masukan: model ARS dan STR yang sudah lulus, titik yang diinginkan arsitek. Hasil: model MEP dengan sistem dan diameter.

| Butir | Dinilai | Lulus kalau | Langkah atau pertanyaan |
|---|---|---|---|
| 3.1 Titik dan kebutuhan | PA | posisi sanitair, lampu, saklar, stopkontak, AC, pompa, toren, dan shaft disetujui | Titik lampu, stopkontak, AC, dan sanitairnya sudah sesuai mau lu? Shaft-nya di mana? |
| 3.2 MEP lama diaudit (kalau ada mep) | AI | jumlah dan letak alat, urutan sistem, arah aliran, dan ukuran di diagram lama sudah dibandingkan dengan kebutuhan dan model; tiap beda tercatat | Baca diagram sistemnya sebelum memodel, bukan cuma denahnya: hitung alatnya (pompa, tangki, panel), ikuti alirannya, lalu bandingkan dengan kebutuhan bangunan. |
| 3.3 Semua sistem ada | skrip | air bersih, air bekas, air kotor, air hujan, vent, kabel stopkontak, kabel lampu, dan titik listrik ada di model | Modelkan sistem yang belum ada. |
| 3.4 Diameter terisi | skrip | semua ruas pipa punya diameter | Isi atribut D di tiap ruas pipa. |
| 3.5 Ukuran sesuai kebutuhan | AI | diameter, kemiringan, daya, dan jumlah grup dihitung dari beban alat | Hitung kebutuhan air, buangan, dan listrik, cocokkan dengan ukuran di model. |
| 3.6 Jalur dan titik sesuai aturan | AI | lewat shaft, plafon, atau tertanam di dinding; tidak menembus kolom, tidak melayang, tidak di luar dinding perimeter; level dan susunan titik sama dengan gambar dan enak dilihat di 3D | Periksa tiap jalur dan titik di model terhadap gambar, ambil screenshot sebelum bilang beres. |
| 3.7 Jalur tersambung | AI | tiap titik tersambung sampai sumber atau pembuangannya, arah alirannya benar, dan pipa buangan miring ke arah buang | Telusuri tiap titik sampai ujung sistemnya, cek arah aliran dan beda tinggi kedua ujung pipa buangan. |
| 3.9 Ujung pipa, saringan, dan alat gantung | skrip | tiap ujung pipa berakhir di kran, alat, floor drain, roof drain, bak kontrol, atau saluran kota; floor drain ada di sudut dan dekat sanitairnya; tiap dak, talang, dan atap datar punya roof drain; ujung vent cukup tinggi; lampu, kipas, dan alat yang menggantung punya kode | Perbaiki di model menurut daftar temuannya. Floor drain dan roof drain dimodel sebagai benda, bukan cuma ujung pipa. Benda tanpa kode tidak masuk gambar, beban listrik, dan RAB. |
| 3.10 Titik pipa ikut gambar pabrik | AI | jarak lubang kloset ke dinding jadi, tinggi titik air, dan ukuran meja cocok dengan gambar teknis alat yang dipakai | Buka gambar teknis pabrik tiap alat, lalu cocokkan jaraknya di model. Produk yang belum dipilih diisi yang setara dulu, dengan sumber dan tanggalnya, lalu disebutkan ke PA. |
| 3.11 Analisis wajib MEP | skrip | jejak air tiap alat, tempat pipa, tangki dalam tanah, daya listrik, dan lubang kontrol dijawab di lembar kerja analisis.py tahap 3 | Jalankan analisis.py --tahap 3 dengan effort tertinggi, jawab barisnya satu per satu. |
| 3.8 MEP diterima | PA | PA sudah melihat jalurnya di 3D, atau sudah bilang cukup melihatnya di gambar kerja | Jalur MEP-nya mau lu lihat di 3D, atau cukup di gambar kerja nanti? |

## 4. Cek bentrok semua disiplin

Masukan: model ARS, STR, dan MEP yang sudah lulus. Hasil: daftar bentrok nol.

| Butir | Dinilai | Lulus kalau | Langkah atau pertanyaan |
|---|---|---|---|
| 4.1 Bentrok nol | skrip | QA memeriksa STR, ARS, dan MEP, semua pasangan sempat dicek, dan tidak ada bentrok tersisa | Isi clash_disiplin "STR|ARS|MEP" di serasa.json, jalankan `cek`, bereskan temuannya. |
| 4.2 Tembusan diperiksa | AI | tiap pipa yang menembus balok atau pelat punya posisi dan selongsong yang aman | Daftar tembusan pipa di balok dan pelat, cek satu per satu. |
| 4.3 Elemen yang tidak bisa dicek otomatis | AI | tiap pasangan yang belum pasti sudah dilihat di 3D dan diputuskan bentrok atau bukan, termasuk kusen, kaca, AC, dan alat tanpa kode | Buka daftar perlu_dilihat di laporan QA dan lihat satu per satu di model. Jangan melaporkan bentrok nol sebelum daftar ini habis. |
| 4.5 Analisis wajib bentrok | skrip | pasangan yang mesin tidak bisa putuskan, tembusan balok, pipa rendah, kode kembar, dan cara memasangnya dijawab di lembar kerja analisis.py tahap 4, dan baris berisikonya dibaca sesi kedua | Jalankan analisis.py --tahap 4 dengan effort tertinggi, jawab barisnya satu per satu. |
| 4.4 Hasil gabungan diterima | PA | PA sudah melihat model gabungan, atau sudah bilang cukup melihatnya di gambar kerja | Model gabungannya mau lu lihat dulu, atau langsung dibikin gambar kerjanya? |

## 5. Gambar kerja dan detail

Masukan: model gabungan yang sudah lulus. Hasil: PDF gambar kerja.

| Butir | Dinilai | Lulus kalau | Langkah atau pertanyaan |
|---|---|---|---|
| 5.1 Lembar arsitektur | AI | semua lembar arsitektur di daftar gambar ada: situasi, denah, atap, tampak, potongan, dinding, lantai, plafon, toilet, dapur, tangga, kusen, fasad, produk, dan detailnya | Gambar ulang dari ukuran di model dengan pustaka gambar Serasa. Irisan model yang dirapikan tidak dipakai. Jenis lembar yang belum ada contohnya digambar satu dulu dan tampil di halaman progres, lalu koreksinya dipakai di semua lembar sejenis. |
| 5.2 Lembar struktur | AI | denah tiap level, pondasi, detail penulangan, dan daftar potong bengkok besi (BBS) sama dengan tulangan.json; tabel tipenya di lembar yang sama | Gambar lembar struktur, cocokkan tiap tipe dengan tulangan.json. |
| 5.3 Lembar MEP | AI | denah air, buangan, dan listrik per lantai sama dengan model, dan tiap sistem punya isometri atau diagramnya | Gambar lembar MEP di atas denah pucat, satu sistem satu warna. |
| 5.4 Detail khusus | PA | detail yang butuh keputusan arsitek (fasad, kanopi, sambungan) sudah masuk model dan gambar | Ada detail khusus yang mau lu kembangin sendiri, misalnya fasad atau kanopi? |
| 5.5 Gambar lulus pemeriksa | skrip | semua lembar lulus pemeriksa gambar, nilai gampang dipahami dan cocok teknis masing-masing minimal 8 dari 10 dari penilai yang bukan penggambarnya, semua isi wajib terjawab, dan gambarnya dari model yang sekarang | Jalankan pemeriksa gambar sampai kosong, minta dinilai sesi lain yang cuma dikasih gambarnya, jawab semua isi wajib, lalu kirim sebagai set lengkap. |
| 5.6 Gambar diterima | PA | PA sudah memeriksa PDF | Gambar kerjanya sudah oke? |

## 6. Finalisasi model, spek, dan tampilan

Masukan: gambar kerja yang sudah diterima. Hasil: model terkunci dan spek lengkap.

| Butir | Dinilai | Lulus kalau | Langkah atau pertanyaan |
|---|---|---|---|
| 6.1 Semua tipe punya spek | skrip | tidak ada tipe di model yang belum ada di katalog | Lengkapi katalog tipe yang disebut `tanya.py bolong`. |
| 6.2 Model, gambar, dan spek cocok | AI | jumlah bukaan, tipe, dan spek sama di model dan gambar | Jalankan `selisih` antara model dan gambar. |
| 6.3 Tampilan viewport | AI | warna, label, dan lapisan benar; tampilan lapangan tanpa harga | Terbitkan, buka tiap tampilan, cek hasilnya. |
| 6.4 Desain teknis dikunci | PA | PA menyatakan model dan spek terkunci | Model dan spek ini dikunci buat dihitung RAB-nya? |

## 7. RAB final

Masukan: model dan spek yang sudah dikunci. Hasil: RAB AHS lengkap.

| Butir | Dinilai | Lulus kalau | Langkah atau pertanyaan |
|---|---|---|---|
| 7.1 RAB lama diaudit (kalau ada rab) | AI | beda uraian dan volume terhadap model tercatat; RAB lama cuma pembanding | Bandingkan RAB lama dengan volume model. |
| 7.2 RAB lengkap | skrip | RAB ada, semua tipe punya baris, dan tidak ada baris asumsi | Jalankan `rab`, lengkapi baris yang asumsi atau belum ada. |
| 7.5 Harga masih berlaku | AI | tiap harga punya sumber dan tanggal; yang lebih tua dari 3 bulan sudah diperbarui atau ditandai | Cek sumber dan tanggal tiap harga, perbarui yang lebih tua dari 3 bulan. |
| 7.3 Volume cocok dengan model | AI | tiap baris dilacak ke benda di model yang benar-benar diukurnya, dan selisih volume utama dan besi maks 2% atau alasannya tercatat | Buka benda yang diukur tiap baris dan pastikan itu memang barang yang ditulis di uraiannya, jangan percaya nama elemennya. Lalu cocokkan volume dan besinya. |
| 7.4 RAB diterima | PA | PA sudah memeriksa; fee desain tidak dicampur | RAB finalnya sudah oke? |
