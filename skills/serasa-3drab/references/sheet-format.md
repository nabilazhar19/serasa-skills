# Format & penulisan Google Sheet (Template RAB format Nov 2026)

## Template
- ID `1zwpn8sGUDQK4_FUd86FiYBzSVwW9y-pygasOf73Kahg` ("Template RAB"). Gunakan tab `AHS`, `Serasa Template`, dan `urutan pekerjaan`.
- `AHS` = `IMPORTRANGE` dari "Rekap AHS" (A Uraian, B Kategori, C Satuan, D Harga, E Kode). Harga sudah final (tidak dikali koefisien di RAB). Salinan template langsung bisa membaca IMPORTRANGE (sudah dicek).
- `Serasa Template`: F1 = Zona Proyek (dropdown ke tab 'Daftar Zona' yang tidak ikut di template; diisi teks saja, tidak memengaruhi harga). A1 judul, A2 nama proyek, A4:C7 luasan (Tapak, Total, Lt.1, Lt.2), A8 catatan, A9 "PT. Serasa Rancang Indonesia", logo A10:C11, **header kolom baris 12**, data mulai **baris 13**, freeze 12 baris. Lebar kolom & font Calibri 9 dari template dipertahankan.
- Locale Indonesia: `;` dan desimal `,`.

## Aturan isi kolom
| Kolom | Baris AHS (semua bab kecuali kusen) | Baris kusen/pintu/jendela | Baris non-AHS (analisa) |
|---|---|---|---|
| B Uraian | judul singkat, hanya di baris pertama grup | "Pintu" / "Jendela" / "Pintu jendela" | judul singkat |
| C Ruang | ruang/area + finishing (`Dinding Interior Toko 1 Fin. …`) | `Ruang A > Ruang B` | ruang/area |
| E Kode Specs | `=VLOOKUP(F;AHS!A:E;5;FALSE)` | kode tipe yang tertaut ke analisa, mis. `JRM-KSN-P01` | [kode analisa berawalan kode proyek](analisa.md#kode-analisa-proyek), mis. `JRM-BT-PED` |
| F Spec | **uraian AHS persis**, dropdown plaintext (validasi `ONE_OF_RANGE =AHS!$A$2:$A$2159`, strict) | spesifikasi lengkap + ukuran (teks bebas) | uraian analisa (teks, tanpa dropdown) |
| G Satuan | `=VLOOKUP(F;AHS!A:D;3;FALSE)` | unit | satuan analisa |
| I Harga | `=VLOOKUP(F;AHS!A:D;4;FALSE)` | `='Audit'!H<baris analisa>` | `='Audit'!H<baris analisa>` |
| J | `=I*H` | `=I*H` | `=I*H` |
K = `=SUM(J..)` di baris terakhir tiap bab; baris "Total": I = `=SUM(K…)`.

Untuk setiap baris yang punya [padanan AHS lengkap](analisa.md#cari-padanan-ahs-serasa), termasuk Bab II, isi F dengan pilihan resmi dari dropdown dan cek bahwa kode, satuan, harga, serta rekap Audit C terbaca. Jika AHS tersedia di luar batas validasi template, sesuaikan rentang dropdown dengan tab AHS aktif pada baris yang dikerjakan.

## Bab & urutan pekerjaan (tab template `urutan pekerjaan`)
Urutan bab, subjudul, dan nama pekerjaan (kolom B) mengikuti tab `urutan pekerjaan` di template. Baca sekali tiap proyek. Gunakan [11 rincian wajib Bab I](../SKILL.md#paket-standar-bab-i--pekerjaan-persiapan) dan [susunan subbab JRM untuk Bab II](neraca-tanah.md#susunan-bab-ii). Ringkasnya:
I Persiapan · II Tanah, Galian & Urugan · III Struktur (kelompok elevasi, jenis elemen, dimensi) · IV Dinding, Plester & Acian (pasangan, roster, partisi, plester, acian, openingan kusen, profil) · V Kusen, Pintu & Jendela · VI Atap & Kanopi (rangka, penutup, insulasi, nok dan flashing, lisplank, talang, kanopi, skylight) · VII Plumbing & Sanitari · VIII Listrik & Sistem Pendukung · IX Finishing Arsitektur · X Luar & Lanskap · XI Kolam.
- Bab III merinci [setiap elemen beton bertulang](kubikasi-beton.md) menjadi Bekisting, Besi ulir, Besi polos, dan Beton saja. Cantumkan jumlah di C sebagai `N elemen model` atau `N titik` untuk borepile bila sesuai sumber. Jangan tagih paket gabungan lagi.
- Pertahankan rincian Bab I serta judul subbab Bab II. Untuk kelompok lain, lewati pekerjaan di luar lingkup. Gunakan [status volume](quantity-reconciliation.md#estimasi-dan-pending) setelah memeriksa model, DED, dan arahan.
- Waterproofing (KM, balkon, dak/kanopi) masuk bab IX, bukan bab atap. Openingan kusen masuk bab IV.

## Pengelompokan dan warna bab

- Tampilkan satu **baris judul subbab** tepat sebelum detail setiap kelompok pekerjaan yang relevan. Ambil nama dan urutannya dari tab `urutan pekerjaan` atau acuan proyek yang disetujui. Contoh di Bab IV JRM adalah **ACIAN DINDING PER FINISHING**, diikuti detail seperti **Acian dinding untuk cat** per ruang dan lantai. Judul kelompok kosong dapat dilewati, kecuali tiga judul wajib Bab II.
- Masukkan judul pada input sebagai `{"type":"sub","title":"ACIAN DINDING PER FINISHING"}`. Di RAB, tampilkan teks judul di B dengan **huruf kapital, tebal dan miring**, rata kiri. Isi warna serumpun dari A sampai K yang lebih pekat daripada tint baris detail. Biarkan A dan C–K kosong pada baris judul. Nomor di A dipakai pada header bab dan subtotal tetap pada baris subtotal bab.
- Setelah Push, periksa keberadaan judul dan warna pita subbab di sheet live. Terapkan patch format bila perlu. Gunakan warna berselang hanya untuk baris detail dengan tetap menghormati penanda estimasi dan pending. Jika judul panjang, jaga agar seluruh teks terbaca melalui lebar yang tersedia atau tinggi baris yang cukup.
- Urutkan detail di dalam subbab menurut kategori, material/paket, lalu elevasi dan ruang. Pada finishing dinding, selesaikan seluruh kelompok cat yang sejenis, lanjut semen ekspos, lalu material lain menurut urutan template. Pada lantai, kelompokkan keramik, decking, beton ekspos, plint dan material lain secara berurutan sesuai lingkup. Pertahankan satu baris per kombinasi area dan material yang punya ukuran, lapisan atau fase berbeda.
- Untuk MEP, kelompokkan per sistem dan bedakan jalur, fitting/perangkat, dan pengujian bila cakupannya berbeda. Untuk kusen, kelompokkan tipe bukaan sesuai desain, termasuk daun kamuflase dan jalusi berkusen. Letakkan item paket utuh pada satu bab.
- Beri setiap bab warna header yang berbeda dengan teks terbaca, warna subjudul serumpun, serta warna detail berselang putih dan tint bab. Terapkan sampai kolom K, termasuk H. Pakai [palet resmi](#palet-dan-gaya-resmi) di semua RAB dan bawa warna bab yang sama ke Rekap. Batasi aturan format ke rentang bab. Hilangkan warna manual penanda review setelah pengguna menyatakan review selesai dan meminta pemulihan warna.
- Urutan prioritas tampilan untuk kolom H adalah pending, estimasi aktif, lalu warna bab. Setelah volume dikonfirmasi, kembalikan H ke warna baris sesuai bab. Pada kolom I, harga yang belum tersedia mengikuti penanda harga. Warna fase hanya pada kolom fase. Buang baris tanpa isi ketika pengguna meminta penghapusan. Pertahankan baris judul, subtotal, dan pilihan format yang masih digunakan.

### Palet dan gaya resmi

Acuannya RAB PSG House. Semua RAB Serasa memakai kode warna dan gaya yang sama, jadi jangan memilih palet lain atau memakai sisa warna template. Sumber kodenya `scripts/warna_rab.py`.

| Bab | Judul bab (huruf putih) | Pita subbab dan baris bab di Rekap | Baris detail berselang putih |
|---|---|---|---|
| I | `#13384A` | `#E4EEF5` | `#F4F8FB` |
| II | `#7A4A1E` | `#F7ECDD` | `#FCF7F1` |
| III | `#1F6478` | `#D9EBEF` | `#F0F7F9` |
| IV | `#2F6B3A` | `#E5F0E5` | `#F5F9F5` |
| V | `#7B2F6B` | `#F3E3EF` | `#FAF4F9` |
| VI | `#4B3F8F` | `#E9E7F6` | `#F6F5FB` |
| VII | `#0B6B66` | `#DDF1F1` | `#F1F9F9` |
| VIII | `#8F5200` | `#FBE6CC` | `#FDF5EB` |
| IX | `#8F2F2A` | `#F5E3E1` | `#FBF4F3` |
| X | `#4F6B1F` | `#E5EEDB` | `#F5F8F1` |
| XI | `#1D5FA0` | `#DCE9F7` | `#F1F6FC` |

| Bagian | Warna |
|---|---|
| Kepala tabel (baris 12) dan baris Total | `#13384A`, huruf putih |
| Judul dan Total di Rekap | `#13384A`, huruf putih |
| Kepala kolom di Rekap | `#036E70`, huruf putih |
| Volume perkiraan / pending / usulan bahan / harga kosong | `#FFD966` / `#FFF2CC` / `#E6DCFF` / `#F4CCCC` |

- Urutan palet ikut posisi bab, bukan nama babnya. Bab ke-12 dan seterusnya mengulang dari awal.
- Huruf tetap Calibri 9, kepala tabel 12 tebal, judul bab dan Total 10 tebal. Lebar kolom ikut template.
- Push `template`, `clone`, dan `none` memasangnya otomatis di tab RAB dan membuang warna berselang sisa template. Push `patch` cuma menulis baris yang berubah.
- Tab Rekap: `python3 warna_rab.py rekap --sheet-id <gid> --bab 4-14 --total 15 --judul 1 --kepala 3,19`, lalu kirim hasilnya lewat batchUpdate. Sesuaikan nomor barisnya.
- Mode offline: hapus dulu semua `bandedRanges` di tab mulai baris 12, kirim `warna_bab.json`, baru `connector_batch.json`. Urutannya jangan dibalik: `addBanding` menutup warna sel yang sudah ada, termasuk kuning volume perkiraan dan pending.
- RAB lama yang warnanya disusulkan: pasang banding, lalu tulis ulang warna pita subbab, kuning perkiraan, dan pending. Baca balik `effectiveFormat`, dan pastikan nilai serta rumusnya sama seperti sebelumnya.

### Warna material FRS

Ungu muda **#E6DCFF** menandai usulan bahan dan ditampilkan lewat aturan bersyarat milik FRS. Pada pending, B–F berwarna ungu dan sel lainnya mempertahankan kuning muda. H estimasi dan seluruh kolom I tetap memakai warna asal agar penanda harga tidak tertutup. Taruh aturan palet bab di bawah aturan FRS. Saat bahan diputuskan melalui prompt, cabut hanya label usulan yang terkait dan pertahankan format dasar serta status volume atau harga. Lihat [format input](input-format.md).

## Fase dan versi spesifikasi

Jika pengguna membagi pembangunan, tambahkan kolom L `Fase Pembangunan` dengan dropdown nilai yang disepakati dan warna berbeda di sel L. Isi fase sesuai arahan. Jika pengguna meminta template Fase 1, tetapkan semua baris berbiaya ke Fase 1 terlebih dahulu. Pada lokasi campuran, bagi volume dari area atau jalur ukur yang jelas dan cek jumlah hasil pembagian sama dengan volume asal. Catat batas pekerjaan jalur/rough-in dan fitting/finishing serta kebutuhan penutupan sementara yang memang masuk lingkup.

Di bawah Total RAB, subtotal tiap fase dari kolom J memakai `SUMIF` atas kolom L, ditambah subtotal baris dengan fase kosong jika ada pekerjaan yang belum dialokasikan. Cek jumlah fase dan biaya belum teralokasi sama dengan Total RAB. Untuk versi High/Low Spek, buat tab duplikat hanya saat diminta. Bandingkan kuantitas, kode tipe, fase, harga, dan total sebelum/sesudah. Tautkan kuantitas bersama ke sumber yang sama selama kedua versi memakai lingkup yang sama. Harga varian ditautkan ke analisa masing-masing.

## Tab "Audit" (dibuat builder)
- **A. Analisa proyek selain bukaan** — kode proyek, uraian, satuan, komponen (koef × harga, `AHS:<uraian>` mengambil harga live dari tab AHS), harga satuan (kolom H), dan baris RAB pemakai. Termasuk pekerjaan tanpa padanan AHS serta rincian harga pekerjaan pending yang sudah dibahas.
- **B. Analisa kusen, pintu & jendela** — per kode tipe, komponen dari ukuran di SKP (kusen m1, kaca m², hardware, upah).
- **C. Item AHS yang terpakai** — kode, uraian, satuan, jumlah baris, harga, volume total & total harga (SUMIF live ke tab RAB).
- **D. Pekerjaan pending** — baris RAB, uraian, ruang, alasan.
- **E. Sumber volume dan catatan** — ukuran sumber, dasar pengurangan/penambahan, status volume, dan tautan ke tab pendamping atau lokasi gambar. Tambahkan blok analisa beton atau riset harga terkait ketika diperlukan. Gunakan [analisa harga](analisa.md#harga-dan-kroscek-pasar) untuk status harga dan sumber.
Nama tab: `Audit` (kalau sudah ada karena tab RAB lain: `Audit <tab>`).

Peta rujukan utamanya adalah sumber ukur → Audit/Neraca Tanah/Kubikasi Beton → kolom H RAB, Audit harga → kolom I RAB, kolom H × I → J, subtotal K dan Total RAB → Rekap. Variabel umum yang dipakai lebih dari satu tab, seperti jumlah tiang atau hasil bobokan, disimpan sekali. Tautkan ke sel sumber angka. Gunakan tautan klik tambahan untuk menavigasi baris sumber.

## Tab pendamping

- [Rekap RAB](rekap-rab.md) menautkan subtotal dan persentase tiap bab serta menampilkan dua pembagi harga per m².
- [Neraca Tanah](neraca-tanah.md) menghubungkan volume Bab II ke galian bersih, kebutuhan urugan, prioritas tanah eksisting, kebutuhan tanah baru dan volume angkut.

## Menulis
Service account (disarankan; jalankan di shell komputer user, key di `00 Serasa Architect/_serasa_keys/`):
```
python3 build_rab.py input.json --push --creds <key.json> --spreadsheet <ID> --prepare template      # file baru (salinan template)
python3 build_rab.py input.json --push --creds <key.json> --spreadsheet <ID> --prepare clone:"<tab>" # area lain di file yang sama
python3 build_rab.py input.json --push --creds <key.json> --spreadsheet <ID> --prepare none          # rebuild seluruh data (bukan patch/lanjut bab)
```
- `template`: ganti nama `Serasa Template` → nama tab proyek, unmerge & kosongkan baris ≥13 (isi contoh), isi F1, buat tab Audit, tulis.
- Builder membaca AHS live dan **berhenti** bila ada Spec yang tidak persis sama dengan uraian AHS (pakai tipe `audit` untuk pekerjaan yang memang tidak ada).
- Output: `error=… harga0=… total=…` + subtotal per bab + jumlah AHS terpakai/analisa. Baca balik rentang tulis/dependennya; jangan membaca ulang seluruh sheet tanpa kebutuhan. Ringkasan formula tidak membuktikan geometri tanpa hitung ganda.
- File baru: salin template lewat connector Drive (`copy_file`, judul = nama proyek), lalu share ke email service account sebagai Editor (`share_file`).
Tanpa kredensial: `--ahs <ekspor AHS>` → `out/connector_batch.json` (satu batchUpdate, ±650 KB untuk ±150 baris; mahal di chat — usahakan push).

## Filter ruang langsung di RAB

Gunakan **Filter views** tersimpan di Google Sheets pada tiap tab rincian RAB. Membuka tampilan hanya menyaring layar pengguna itu. Orang lain yang punya akses dapat membuka tampilan yang sama. Mengedit sel sumber atau definisi tampilan tersimpan berdampak pada file bersama. Pertahankan akses berbagi, urutan baris dan tampilan pengguna lain. Jangan membuat tab filter, filter biasa, pengurutan atau penyembunyian baris global.

### Pemetaan ruang

1. Buat daftar nama ruang dan zona fisik dari denah proyek, cocokkan dengan model dan rincian per tab. Pakai nama pendek seperti **Living**, **Kamar 1**, **Toko 1** atau **Parkir**. Tambahkan lantai atau bangunan hanya untuk membedakan nama kembar pada tab yang sama. Jangan jadikan bab, material, sistem atau label seperti “Rumah – CCTV” dan “Rumah – Struktur” sebagai pilihan. Hindari menyalin semua tag lama menjadi menu.
2. Petakan setiap baris detail di semua bab dari register pengukuran, C dan lantai, termasuk komponen lanjutan dengan B kosong dan item pending. Untuk finishing lantai, cantumkan ruang di C pada setiap rincian per ruang. Jangan menebak dari nama pekerjaan. Laporkan ruang tanpa baris dan item yang belum dapat dipetakan. Buat tampilan hanya untuk ruang dengan hasil.
3. Gunakan satu kolom bantu tersembunyi **Tag ruang** sesudah K. Pakai kembali kolom milik skill jika sesuai. Jika L terpakai, cari kolom kosong bebas penggabungan atau tambahkan satu kolom lewat `appendDimension`. Tulis tag sebagai teks dan sembunyikan hanya kolom bantu. Pertahankan A–K, termasuk angka, rumus, validasi, format dan catatan.
4. Simpan satu atau beberapa tag baku unik per baris, misalnya `Living|Dapur`, tanpa spasi di sekitar pemisah. Baris bersama tetap satu dengan volume penuh dan dapat muncul di beberapa tampilan. Jangan menjumlahkan hasil antarfilter. Kosongkan tag judul dan total. Secara bawaan, **Living** hanya menampilkan baris bertag Living. Tambahkan kondisi OR untuk tag persis `Semua ruangan` hanya bila diminta.

### Empat sisi fasad

Untuk eksterior bangunan, gunakan tepat empat nama kategori di menu yang sama dengan ruang. Urutkan **Fasad depan**, **Fasad kanan**, **Fasad kiri**, **Fasad belakang**. Tampilkan tiap sisi yang memiliki baris. Hindari pilihan tambahan seperti “Fasad”, arah mata angin atau jenis pekerjaan.

1. Tentukan sisi depan **tiap bangunan** dari penamaan tampak pada denah, pintu masuk utama dan model. Ikuti orientasi yang telah disepakati pengguna. Kanan dan kiri dilihat dari luar menghadap muka utama. Catat padanan arah tiap bangunan di register dan catatan petunjuk filter. Contoh bila depan selatan, kanan timur, kiri barat dan belakang utara. Bila depan timur, kanan utara, kiri selatan dan belakang barat. Untuk bangunan miring gunakan sumbu lokal dan posisi bidang. Jangan menyamakan orientasi semua bangunan atau meneruskan contoh ke proyek lain.
2. Petakan muka luar pada seluruh bab. Gunakan sisi yang sama untuk plester, acian dan finishing pada bidang yang sama. Telusuri sumber H serta lokasi bukaan, roster, pelapis, kanopi, balkon dan elemen fasad lain di denah atau model. Pada tab lintas bangunan, pakai sisi bangunan pemilik pekerjaan. Pagar batas, jalan, kebun dan pekerjaan umum tetap mengikuti zona masing-masing. Jangan menebak sisi dari nama ruang seperti “Kamar mandi depan”. Bila acuan belum cukup, laporkan tab dan baris yang perlu dipastikan.
3. Tulis kategori pada kolom tag tersembunyi. Pertahankan nama ruang yang relevan, misalnya `Kolam|Fasad kanan`. Jika arah asal sudah ada di C atau register, ganti tag teknis arah milik skill dengan kategori fasadnya. Satu bidang memiliki satu sisi. Untuk satu baris gabungan yang terbukti mencakup beberapa sisi, simpan semua tag tersebut pada baris yang sama dan jelaskan bahwa volume tampil penuh. Jangan membagi atau menyalin volume hanya untuk filter.
4. Saat menambah atau merevisi tampilan, cek keempat kelompok terhadap semua baris eksterior yang memiliki arah, termasuk baris lanjutan. Uji rantai plester–acian–finishing, sisi yang berlawanan, bangunan dengan orientasi berbeda dan satu contoh yang juga punya tag ruang. Jaga ID tampilan lama, urutan, dropdown, rumus, subtotal dan rekap. Perbarui catatan jumlah tampilan bila ada.

### Pemasangan setelah Push

Baca ID tab, ukuran grid, baris judul kolom, locale dan `filterViews` terbaru. Batasi rentang tampilan pada kolom bantu mulai baris judul sampai akhir grid agar tidak memotong sel gabungan. Pada template standar rentangnya L12:L dengan acuan baris relatif `$L13`. Cocokkan tag utuh dengan pembatas di kedua sisi agar **Kamar 1** tidak mengambil **Kamar 10**.

Contoh pembentuk objek `filter` untuk `batchUpdate`. Gunakan nama tampilan dan tag yang sudah dipetakan. Sesuaikan pemisah rumus dengan locale spreadsheet.

```python
def filter_ruang(sheet_id, row_count, nama, tag, kolom="L", header=12, sep=";"):
    kolom = kolom.strip().upper()
    nama, tag = nama.strip(), tag.strip()
    if not nama or not tag or "|" in tag or not kolom.isascii() or not kolom.isalpha():
        raise ValueError("Periksa nama, tag dan kolom ruang")
    nomor = 0
    for huruf in kolom:
        nomor = nomor * 26 + ord(huruf) - 64
    if nomor <= 11 or not 1 <= header < row_count or sep not in (";", ","):
        raise ValueError("Periksa rentang dan locale")
    fungsi = "FIND" if any(c in tag for c in "*?~") else "SEARCH"
    teks = tag.replace('"', '""')
    rumus = f'=ISNUMBER({fungsi}("|{teks}|"{sep}"|"&${kolom}{header+1}&"|"))'
    kondisi = {"type": "CUSTOM_FORMULA", "values": [{"userEnteredValue": rumus}]}
    return {
        "title": nama,
        "range": {"sheetId": sheet_id, "startRowIndex": header - 1,
                  "endRowIndex": row_count, "startColumnIndex": nomor - 1,
                  "endColumnIndex": nomor},
        "filterSpecs": [{"columnIndex": nomor - 1, "filterCriteria": {"condition": kondisi}}],
    }
```

- Buat dengan `addFilterView` tanpa `sortSpecs`. Catat `filterViewId` balasan per file, tab dan ruang atau sisi fasad di register proyek dalam `_serasa_tools/work/`. Saat revisi, cocokkan ID dan konfigurasi live. Gunakan `updateFilterView` dengan ID yang sama dan hanya field yang berubah. Lewati yang sudah sesuai. Bila respons terputus, baca ulang sebelum mencoba lagi. Hindari duplikat dan jangan menimpa atau menghapus tampilan manual.
- Setelah sisip, pindah, hapus baris, perubahan denah atau rebuild, petakan ulang baris terdampak berdasarkan sumber dan cek rentangnya. Hapus tag usang hanya dari sel bantu yang dikelola skill. Laporkan konflik dan tampilan lama yang tidak lagi punya pasangan.
- Baca balik tag, ID, judul, rentang dan kondisi. Cocokkan nomor baris hasil tiap tampilan dengan register. Uji ruang bernama mirip, baris bersama dan pengecualian pekerjaan umum. Bandingkan urutan, rumus, subtotal bab, Total RAB dan rekap sebelum dan sesudah pemasangan. Periksa rumus yang peka terhadap penyaringan seperti `SUBTOTAL`. Laporkan jika ada selisih atau pengujian terbatas pada data dan metadata.
- Berikan contoh tautan `https://docs.google.com/spreadsheets/d/<spreadsheetId>/edit#gid=<sheetId>&fvid=<filterViewId>` per tab. Pandu pengguna membuka tab RAB area → **Data → Change view / Ubah tampilan → nama ruang atau sisi fasad**. Pilih **Show more / Tampilkan lainnya** bila perlu. Tutup dengan **×** untuk kembali ke seluruh baris.

## Jebakan
- Spec harus **persis** (termasuk spasi, "Ø", tanda kutip). Ambil teks dari tab AHS, jangan diketik ulang.
- Uraian AHS ganda → VLOOKUP ambil baris pertama (builder memberi peringatan).
- Satuan `ls` pada item per-bulan (mis. PP5 listrik kerja) → volume = jumlah bulan, tulis di kolom Ruang.
- Sheet 11 kolom: sel cek ditaruh di kolom A, 3 baris di bawah Total (dihapus lagi oleh builder).
- `fields` bertanda kurung bisa ditolak → path bertitik.

## Volume estimasi dan kelanjutan
H estimasi = #FFD966, angka sementara tetap tampil, perlu diisi manual. Pending tetap kuning muda seluruh baris tanpa angka. Catatan sumber ringkas di Audit, bukan uraian panjang di Ruang. Pertahankan logo; tempatkan legenda pada area kosong. Lihat [revisi bertahap](incremental-edit.md) sebelum melanjutkan sheet yang sudah berisi pekerjaan pengguna.
