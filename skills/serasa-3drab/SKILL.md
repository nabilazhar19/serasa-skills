---
name: serasa-3drab
description: Buat, lanjutkan, audit, atau koreksi RAB Serasa dari SketchUp dan denah ke Google Sheets, dengan volume tertaut, AHS live, analisa harga, neraca tanah, kubikasi beton, filter ruang dan empat sisi fasad langsung di tab RAB, rekap biaya per m², usulan material, daya per rumah dan integrasi StrFast.
metadata:
  version: "2.6.1-FRS"
---

# Serasa 3D RAB — 2.6.1 FRS

Siapkan tab RAB pada salinan Template Serasa atau tab tujuan yang diminta, tab Audit, dan **Viewport RAB lokal** (`http://localhost:8765`) untuk menelusuri volume dan melakukan koreksi. Sertakan **Rekap RAB** saat membuat RAB lengkap atau saat diminta, **Neraca Tanah** untuk pekerjaan tanah, dan **Kubikasi Beton** saat struktur dapat dihitung. Saat revisi, gunakan tab yang sudah ada dan pertahankan perubahan manual pengguna. Terapkan metode ini pada data proyek yang sedang dikerjakan. Ukuran, harga, lingkup, dan keputusan fase JRM House tetap khusus proyek tersebut.

## Aturan keras (semua agen: Claude, Codex, dll.)

1. **Jangan mengubah file skill**: `viewport/` (web, core, server, tools), `scripts/build_rab.py`, `scripts/skp_extract.rb`, `scripts/setup.py`, termasuk salinan terpasang di folder `SerasaRAB` dan Plugins SketchUp. Fungsi kurang atau bug → selesaikan pekerjaan dengan alat yang ada, lalu laporkan di akhir sebagai usulan perbaikan skill. Jangan menambal. `T check` harus `kunci versi resmi: OK`; bila tidak, jalankan `scripts/setup.py` untuk mengembalikan.
2. **Take-off hanya lewat `SerasaRAB`** (`takeoff`, `slopes`, `count_components`, `glazing`, `watch_export` + `measures`). Jangan menulis script ekstraksi/hitung geometri sendiri, jangan mengekspor geometri mentah, jangan membuat venv atau memasang library di luar `setup.py`.
3. **File kerja hanya di `<proyek>/_serasa_tools/work/`**, ditimpa (bukan versi-versian). Tidak membuat folder `output` atau salinan bertanggal. Hasil yang dipakai viewport: `_serasa_tools/<nama>_input.json`, `<nama>_model3d.json`, `viewport.json`.
4. **Ekspor 3D hanya area yang dihitung** (`region`), ukuran khusus (volume, atap, roster, keliling) hanya untuk objek yang dipakai baris RAB lewat `measures` di `serasa_watch.json`.
5. **Gunakan Push untuk tabel utama** (`build_rab.py --prepare patch`), kecuali pengguna meminta cara lain. Lengkapi fitur yang belum didukung builder, seperti tab pendamping, rumus antarbaris, warna Rekap, atau fase, lewat patch native terarah. Pada revisi, periksa rencana patch terhadap rumus dan koreksi live sebelum Push. Ikuti [revisi bertahap](references/incremental-edit.md) untuk menjaga bagian yang sudah dikerjakan.
6. **Analisa non-AHS rinci** sesuai [analisa](references/analisa.md): komponen per bagian dengan rumus ukuran, hardware per daun, sumber + tanggal harga. Kelas spek **menengah, mengikuti desain** — jangan memilih spek termurah.
7. **Semua objek dihitung** ([cakupan](references/cakupan.md)): inventaris semua objek (`SerasaRAB.inventory`), tiap objek masuk RAB atau dikecualikan dengan alasan. Cakupan model dan Rp/m² ekuivalen (wajar 5,5–7 jt dengan struktur) dilaporkan; di bawah rentang = periksa objek yang terlewat sebelum melapor.
8. **Struktur dalam lingkup RAB.** Cek gambar struktur (PDF/DWG/DED), detail dan daftar besi dahulu. Bila tidak ada atau tidak lengkap, gunakan `$serasa-strfast` untuk bagian yang belum ditentukan. Gunakan model struktur terverifikasi bila tersedia. Jangan menunggu tag STR atau mengosongkan satu bab karena DED belum ada. Rinci tiap elemen beton bertulang menurut [Kubikasi Beton](references/kubikasi-beton.md). Hormati pengecualian lingkup eksplisit.

## Pemeriksaan FRS sebelum menyusun harga

Baca [aturan dan register FRS](references/frs.md) saat memulai atau merevisi RAB. Jalankan pemeriksaan offline untuk paket yang relevan. Gunakan data proyek, simpan sumber dan bedakan keputusan pengguna dari perkiraan.

- **Tanah.** Tanpa topografi dan acuan yang sudah diberikan, tanyakan titik fisik ±0,00 tanah eksisting serta beda terhadap ±0,00 lantai rencana. Tahan hanya volume yang bergantung pada jawaban.
- **Sumur air bersih.** Jauhkan dari tangki septik dan resapan limbah. Targetkan sedikitnya 10 m. Bila lahan tak cukup, pilih kandidat layak terjauh sebagai usulan, catat jarak aktual dan tandai verifikasi sanitasi sebelum pelaksanaan.
- **Material.** Periksa model 3D, AutoCAD, PDF, spesifikasi dan prompt. Bila belum ditentukan, tetap usulkan bahan terperinci di RAB beserta analisa biaya. Beri `material_proposal` agar baris berwarna ungu muda **#E6DCFF**. Saat pengguna mengarahkan bahan lewat prompt, terapkan ke baris terkait, hapus penanda itu, perbarui harga dan cek warna setelah Push, termasuk bila pilihannya sama dengan usulan. Pertahankan penanda volume dan harga secara terpisah.
- **Elemen fungsional.** Tangga monyet, tangga putar dan semua akses/perlengkapan fungsional wajib ditelusuri ke RAB, termasuk yang bernama generik. Catat baris paket pemilik bila sudah tercakup.
- **Listrik.** Untuk setiap rumah, kebutuhan estimasi = **65% × jumlah seluruh beban terpasang dalam VA**. Rekonsiliasi MEP, elektronik dalam RAB, denah, fungsi ruang dan perangkat milik penghuni. Terapkan 65% sekali setelah deduplikasi.
- **Beton bertulang.** Empat subitem per elemen dalam urutan **Bekisting (m²), Besi ulir (kg), Besi polos (kg), Beton saja (m³)**. Pisahkan harga dan jumlahnya. Tanpa gambar struktur, pakai skema StrFast beserta luas kontak bekisting. Tandai estimasi pada H dan usulan bahan secara independen.

## Aturan inti

- **Nama yang terbaca manusia.** Ruang memakai nama area dan kode tipe: `Teras > Toko 1`, `Dinding Interior Toko 2 Fin. Cat Putih`. PID, ID internal, nama `Group#…`, dan jalur hierarki teknis hanya di data kerja lokal, tidak di RAB atau Audit.
- **Bahasa ringkas.** RAB memuat pekerjaan, lokasi, bahan dan ukuran; dasar perkiraan atau keterbatasan singkat masuk Audit. Gunakan `Dinding di belakang panel kayu`, bukan `substrate asumsi`. Keterangan belakang panel tetap ada hanya pada bidang yang terkena panel. Hindari kata “asumsi” berulang pada Ruang/Spec.
- **Cari di dropdown AHS Serasa sebelum membuat analisa baru.** Untuk setiap baris, termasuk pekerjaan tanah dan pending yang diselesaikan, cari padanan di tab `AHS` sumber dropdown F. Jika padanannya lengkap, pakai uraian resmi persis di F dengan dropdown aktif dan VLOOKUP di E/G/I. Buat analisa proyek hanya setelah pencarian menunjukkan belum ada padanan yang sesuai. Ikuti [cara mencari padanan AHS](references/analisa.md#cari-padanan-ahs-serasa).
- **Volume estimasi:** H berwarna **#FFD966**, angka sementara tetap ada untuk diisi manual pengguna. Berlaku juga pada turunan ukuran estimasi: pasangan, plester, acian, finishing, openingan, plafon, waterproofing dan MEP. Persetujuan memakai estimasi tidak membuatnya menjadi ukuran terverifikasi. Pilihan bahan perkiraan saja tidak mengubah status volume terukur.
- **Pending volume:** tuntaskan bagian yang bisa diukur dari model, DED atau arahan yang sudah ada. Jika batas area, dimensi, rute atau cakupannya masih meragukan, jangan menebak volume maupun mengisi nol. Tandai seluruh baris **#FFF2CC**, E=`-`, F=`PENDING - alasan singkat`, H/I/J kosong. Catat lokasi, data yang kurang dan dampaknya di Audit D. Jika yang kurang hanya harga, simpan volumenya dan tandai status harga tersendiri. Baca [penanganan pending](references/quantity-reconciliation.md#estimasi-dan-pending).
- **Tuntaskan pending setelah pembahasan.** Jika arahan pengguna sudah cukup untuk mengerjakan baris, gunakan keputusan itu untuk ukur atau hitung volume, susun atau pakai ulang analisa pembentuk harga di Audit, lalu isi dan verifikasi RAB beserta dependensinya. Setiap analisa baru memakai kode berawalan kode proyek, misalnya `JRM-BT-PED`. Ikuti [penyelesaian pending](references/incremental-edit.md#penyelesaian-pending-setelah-pembahasan) dan [kode analisa proyek](references/analisa.md#kode-analisa-proyek).
- **Jika pengguna menyebut nomor baris:** langsung cek tab RAB live, telusuri baris ke sumber, dan tampilkan screenshot SketchUp untuk pekerjaan yang punya objek atau bidang di model. Jelaskan area, isi dan dasar ukur baris serta alasan pending bila ada. Ikuti [penelusuran nomor baris](references/incremental-edit.md#penelusuran-nomor-baris-ke-model).
- **Paket dihitung sekali.** Bila analisa/paket sudah memuat aksesori, sealant, rangka, klip atau upah, jangan tambah baris RAB untuk komponen itu, termasuk baris nol bertuliskan “TERMASUK”. Komponen tetap boleh dirinci di analisa Audit jika belum termasuk harga komponen lain.
- **Validasi angka bukan validasi geometri.** Rumus bebas error tidak membuktikan volume benar atau tanpa hitung ganda. Rekonsiliasi sumber bidang sebelum mengisi Sheet. Buka benda yang diukur tiap baris di model, karena nama elemen bukan bukti: baris "tangga beton" pernah mengukur rangka baja kanopi. Aturannya di `../serasa-os/references/logika-konstruksi.md`, bagian RAB.

## Persiapan & Viewport RAB (berlaku untuk Claude, Codex, atau agen lain; Windows & Mac)

**Versi FRS.** Panduan ini 2.6.1 FRS. Kode builder dan viewport di repo ini 2.9.2, isinya 2.9 ditambah 2.6.1 FRS dan palet resmi. Cek `python3 viewport/tools.py check` pada skill dan folder bersama. Pastikan 2.9.2 aktif, sementara ekstraktor SketchUp tetap 2.9. Untuk instalasi baru atau bila folder bersama belum sesuai, jalankan setup dari skill ini.

**Sekali per komputer:** di SketchUp `defined?(SerasaRAB) ? SerasaRAB::VERSION : 'belum'`. Bila belum atau < 2.9: `load "<skill>/scripts/skp_extract.rb"; SerasaRAB.install_plugin`, yang menjalankan `scripts/setup.py` dan memasang plugin ke semua versi SketchUp, viewport ke folder bersama, serta library Python. Tanpa akses SketchUp: `python3 scripts/setup.py` (Windows `py -3 scripts\setup.py`; tanpa Python: `setup.bat`/`setup.command`). Agen di cloud: salin folder skill ke folder proyek pengguna yang terhubung, lalu `load`/`install_plugin` dari sana. **Jangan menempel isi script.**

**Siklus viewport** — perintah lengkap di [viewport](references/viewport.md); `T` = `viewport/tools.py` di folder bersama:
1. Begitu folder proyek & nama input diketahui: `T init --project DIR --input <nama>_input.json --title …` lalu `T open --project DIR`. Viewport terbuka di browser pengguna dan menunggu data.
2. Tiap langkah alur kerja di bawah: `T status --project DIR --message "<langkah>" --step n --steps 6`. Satu baris, tanpa ID.
3. Setelah take-off: `SerasaRAB.watch_export(region, "<DIR>/_serasa_tools/<nama>_model3d.json", rooms, bands, angle, {measures: {...}})` + `T init --model3d …`; model 3D muncul. Setelah itu tiap Save SKP: hanya objek yang berubah diekspor ulang (beberapa detik, SketchUp tetap bisa dipakai) → volume, harga, total, Riwayat dan angka Push di viewport ikut berubah. Menu Extensions › Serasa RAB › Ekspor penuh bila perlu.
4. Input yang ditulis langsung tampil (tanpa restart). Setelah push: `T init` dengan sheet_url/gid/spreadsheet_id/creds/ahs_source, `T bind`, lalu `T status --stage selesai`. Sebutkan `http://localhost:8765` di laporan.
5. Koreksi pengguna: viewport mengurus edit/undo/Tarik dari Sheet/Push (`--prepare patch`). "Kerjakan catatan" → `T notes` → ubah input → `T note-done --id N`.

**Kunci versi resmi:** tampilan dan kode viewport, builder dan plugin dikunci `LOCK.json` (aturan keras 1). Perubahan hanya oleh pengembang skill di repo, lalu `T lock --version <baru>`.

## Sumber dan format

Template wajib: https://docs.google.com/spreadsheets/d/1zwpn8sGUDQK4_FUd86FiYBzSVwW9y-pygasOf73Kahg
- `AHS`: A uraian, B kategori, C satuan, D harga final, E kode. Tidak ada MASTER AHS/IKK/koefisien tambahan.
- `Serasa Template`: 11 kolom; header baris 12; data mulai 13. Pertahankan format, identitas perusahaan, logo dan validasi.
- `urutan pekerjaan`: baca live sekali per tahap kerja dan simpan lokal. Pakai urutan template dengan [11 rincian wajib Bab I](#paket-standar-bab-i--pekerjaan-persiapan) dan [susunan subbab JRM untuk Bab II](references/neraca-tanah.md#susunan-bab-ii). Lewati kelompok lain di luar lingkup, misalnya kolam pada proyek tanpa kolam.

Beri setiap kelompok pekerjaan yang relevan **baris judul subbab** sebelum detailnya, misalnya **ACIAN DINDING PER FINISHING**. Tulis judul di kolom B dengan huruf kapital, tebal dan miring. Selesaikan satu kategori pekerjaan atau material sebelum berpindah kategori. Gunakan [palet resmi](references/sheet-format.md#palet-dan-gaya-resmi) per bab sampai kolom K, termasuk H. Ikuti [urutan, pengelompokan, dan warna](references/sheet-format.md#pengelompokan-dan-warna-bab).

Baris tarif AHS memakai uraian persis di F dengan dropdown, E/G/I dari VLOOKUP dan J=H×I. K menampung satu subtotal per bab dan I menampung Total RAB. Harga hasil analisa dan tarif proyek yang disetujui merujuk sel harga di Audit. Lihat [format Sheet](references/sheet-format.md) dan [analisa harga](references/analisa.md).

## Paket standar Bab I — Pekerjaan Persiapan

Pada setiap proyek, tampilkan 11 baris berikut sejak draf pertama dengan nama Uraian dan urutan persis. Gunakan `Tapak` di kolom Lantai. Sesuaikan lokasi, volume, satuan tagih, dan harga dari lingkup proyek serta AHS atau Audit. Jika item dipastikan di luar lingkup, pertahankan baris dengan volume 0 dan catat alasan di Audit. Jika lingkup atau ukurannya belum pasti, pakai status pending.

| Uraian | Ruang acuan | Lingkup dan dasar hitung |
|---|---|---|
| Mobilisasi dan akomodasi alat & pekerja | Seluruh area | Mobilisasi dan demobilisasi alat serta akomodasi awal pekerja, umumnya 1 LS. |
| Pengadaan listrik dan air kerja – listrik | Seluruh area | Penyediaan listrik kerja selama pelaksanaan, termasuk token bila relevan. Volume bulan dari jadwal. |
| Pengadaan listrik dan air kerja – air | Seluruh area | Penyediaan air kerja selama pelaksanaan. Volume bulan dari jadwal. |
| Pembersihan lokasi sebelum dan sesudah pekerjaan | Seluruh area | Luas area yang dilayani dalam m². Pastikan tarif mencakup pembersihan sebelum pelaksanaan dan setelah proyek selesai. |
| Pengukuran dan pemasangan bouwplank | Seluruh area | Pengukuran dan pemasangan bouwplank. Pakai 1 LS bila tarifnya paket atau ukur panjang aktual bila tarifnya per meter. |
| Olah site – pagar pengaman area kerja | Sisi akses depan | Panjang pagar pengaman sementara dalam m lari pada sisi yang perlu ditutup. Gunakan material dan tinggi sesuai proyek. |
| Olah site – gudang dan los sementara | Seluruh area | Luas fasilitas sementara dalam m² untuk gudang, los kerja, atau direksi keet yang digunakan proyek. |
| Penyelidikan tanah – sondir | Tapak fondasi | Jumlah titik sondir sesuai rencana penyelidikan tanah, dengan kapasitas sesuai proyek. |
| Pembongkaran selektif genteng eksisting | Seluruh bidang genteng lama | Luas genteng yang dibongkar hati-hati, diturunkan dan disortir awal. Tagihkan hanya tambahan penanganan di luar bongkar umum bila kedua pekerjaan mencakup bidang yang sama. |
| Penyimpanan genteng eksisting layak pakai | Area penyimpanan sementara terlindung | Luas genteng yang selamat dan akan dipakai kembali. Cakup angkut pendek, susun di alas/palet dan tutup sampai dipasang ulang. |
| Pembongkaran elemen eksisting | Bangunan/pagar lama | Ukur elemen yang dibongkar sesuai satuan AHS. Pakai luas lantai 1 sebagai estimasi hanya jika pembongkaran mencakup seluruh lantai tersebut. |

Gunakan AHS live untuk padanan tepat. Tandai estimasi volume pada H dan catat sumbernya di Audit. Alokasikan biaya bersama sekali jika RAB dibagi per bangunan. Jika mobilisasi diukur sebagai satu paket dan tarifnya belum tersedia, tetapkan G = `LS`, H = 1, kosongkan I dan warnai **#F4CCCC**. Gunakan `=IF(I<baris>="";"";H<baris>*I<baris>)` di J dan masukkan baris itu ke subtotal K. Pada builder saat ini, siapkan sebagai baris `note` lalu lengkapi sel terkait setelah Push. Pertahankan harga dan lingkup yang sudah dikoreksi pengguna.

Bab II wajib memakai subbab **Galian**, **Urugan, pemadatan, dan pembuangan tanah**, dan **Datangkan tanah baru** sesuai [susunan JRM](references/neraca-tanah.md#susunan-bab-ii). Setiap ada borepile, tulis jumlah titik di kolom C (Ruang) pada baris pengeboran dan struktur, serta buat baris pembobokan kepala di Bab II. Pada Bab III tulis jumlah fisik per tipe di C dengan format **N elemen model** dan khusus borepile **N titik**. Ikuti [format jumlah struktur](references/kubikasi-beton.md#volume-dan-pengelompokan).

## Mekanikal pendukung, daya dan air bersih

- Pisahkan subbab AC, CCTV, modem, antena dan exhaust. Di tab RAB, setiap jenis pekerjaan serta lokasi atau rute berbeda mendapat baris sendiri. Pakai titik untuk power, meter untuk kabel dan pipa, atau satuan teknis AHS yang sesuai. Jangan gabungkan menjadi 1 LS. Jika AHS memberi satuan ls untuk satu titik, jelaskan satu titik di B dan tampilkan jumlah aktual di H. Anggarkan hanya power, jalur kabel, drain dan pipa refrigeran sesuai sistem. Kecualikan unit, perangkat aktif dan pemasangan unit. Untuk PoE hitung kabel data dan suplai pusat sekali. Catat kebutuhan daya antena aktif bila relevan.
- Pada model acuan, cocokkan perangkat dan titik sambung yang ada. Bila pengguna meminta pemodelan, lengkapi posisi serta lintasan yang kurang dalam grup dan tag terpisah, tandai perangkat di luar biaya sebagai referensi. Gunakan model kerja terverifikasi, pertahankan arsitektur dan struktur. Untuk revisi, lindungi keadaan aktif dan sumber, lalu kerjakan pada salinan terpisah yang sudah diverifikasi. Saat hanya diminta RAB, inspeksi tanpa mengubah SKP.
- Per AC, telusuri jalur aktual dari port indoor sampai outdoor, utamakan dinding, plafon dan shaft, pertimbangkan servis dan sirkulasi udara. Ukur belokan dan beda tinggi, hitung pipa berpasangan satu kali bila tarif per pasang. Pisahkan kabel kontrol, suplai dan drain. Arahkan drain menurun ke cabang air bekas terdekat yang dapat dicapai. Verifikasi sifon, pemisahan udara dan elevasi sebelum pelaksanaan. Hindari lintasan melalui elemen struktur. Catat penetrasi dan bagian terbuka yang perlu koordinasi.
- Sediakan titik exhaust di atas setiap kompor dan setiap toilet. Hitung hanya jalur pembuangan serta power. Arahkan ke udara luar terdekat yang layak, pisahkan jalur dapur dari toilet. Cek bukaan, batas lahan, balok dan plafon. Jangan membuang ke rongga plafon.
- Untuk tiap toren, periksa tangga monyet dari dak yang paling dekat dan dapat diakses atau dari tanah ke dak toren. Hitung panjang akses, letakkan booster dekat toren dan sediakan baris power tersendiri. Bedakan tangki bawah, toren, pompa sumur, transfer dan booster. Cegah penghitungan ulang paket. Periksa dukungan struktur, pengaman akses dan kelayakan lokasi. Untuk sumur air, acuan awal Serasa adalah kedalaman 45 m, diameter 3 inci, casing PVC AW. Gunakan spesifikasi proyek bila tersedia. Periksa lingkup casing di AHS, muka air, debit, kesesuaian pompa dan ketentuan setempat. Jangan campurkan dengan bor pondasi.
- Di bab elektrikal buat daftar beban, termasuk perangkat yang dibeli sendiri oleh pemilik. Tunjukkan jumlah, VA per unit atau konversi dari watt, faktor serempak 65%, hasil sebelum pembulatan, daya awal dan usulan daya baru. Cadangan tambahan hanya jika diminta dan dilaporkan terpisah. Gunakan 1.300 VA sebagai acuan awal sementara jika belum tersedia data pelanggan. Pisahkan biaya tambah daya PLN, SLO bila relevan, panel dan **Kabel suplai utama**. Selaraskan daya, fase, jenis dan penampang kabel dengan AHS serta rute meter ke panel. Verifikasi tarif resmi, beri tanggal dan minta pemeriksaan teknis instalatir atas arus, proteksi, cara pemasangan dan jatuh tegangan sebelum pelaksanaan.
- Tautkan panjang dan jumlah ke sumber SerasaRAB per jalur. Bedakan hasil ukur lintasan skematik dari ukuran lapangan. Tandai H estimasi kuning, tulis titik awal, tujuan, metode dan batas biaya di Audit. Saat baris berubah, periksa semua rumus, referensi, filter ruang, rekap, viewport serta tidak adanya harga unit yang dikecualikan.

## Rekap RAB dan harga per m²

Ikuti [format Rekap RAB](references/rekap-rab.md). Tautkan nama bab, subtotal, persentase, dan total ke tab RAB. Mulai rincian luas konstruksi pada baris 18 untuk susunan rekap standar. Hitung luas ekuivalen dari luas acuan × koefisien per area dengan membedakan interior, decking, void, dak, carport beratap/terbuka, dan lanskap yang relevan. Tampilkan harga per m² bangunan dan per m² konstruksi ekuivalen sebagai dua angka terpisah.

## Alur kerja

### 1. Kenali pekerjaan baru atau kelanjutan

Baca denah/batas merah, model aktif, tab tujuan dan tahap yang sudah selesai. Untuk kelanjutan, baca **Sheet live sebelum input lama**: harga, pilihan bahan, volume, formula dan warna mungkin diubah pengguna. Simpan snapshot dan daftar baris lokal. Jangan mulai ulang atau memindahkan tab tanpa diminta.

### 2. Ukur melalui SketchUp MCP

Gunakan skill `sketchup-mcp-workflow` bila tersedia: verifikasi versi bridge dan path model aktif. Jika model berbeda, minta pengguna mengaktifkan model yang benar sambil mengerjakan sumber lain yang independen. Jangan mengukur model lain.

Urutan ukur (cara arsitek, [cakupan](references/cakupan.md)):
1. `SerasaRAB.inventory(region, "<DIR>/_serasa_tools/work/inventory.json")` — daftar semua objek: material per orientasi, volume, panjang, komponen kembar, flag STR.
2. Klasifikasikan tiap objek/part jadi pekerjaan (fasad, bench, ramp, atap per material, roster, railing, kanopi, planter, kusen, sanitair, dst.) → `_serasa_tools/register.json`.
3. Dinding/lantai/plafon per ruang: `SerasaRAB.takeoff` **per bangunan** (ruang, pita lantai dan `wall_pids` masing-masing, sampel 100 mm). Objek lain: dasar ukur dari tabel di cakupan.md. Tag muka viewport bukan alat ukur volume.

Sumber SKP dan perubahan live pengguna dipertahankan; takeoff hanya inspeksi. Baca [metode SKP](references/skp-method.md) sebelum ekstraksi. Gunakan `SerasaRAB` (v2.8+); simpan hasil JSON lokal, bukan output panjang di chat. Periksa denah dan tampilan model, batas elevasi, tebal, material, bukaan dan bidang yang tidak dimodelkan. Nama material render tidak membuktikan bahan konstruksi.

**Model berkode Serasa** (atribut `serasa` dari plugin serasa-core, tier/gerbang G3): jangan takeoff ulang elemen yang sudah berkode. Jalankan `Serasa.sync` / `Serasa.q`, lalu pakai baris `tipe` / `tipe_bab` di input ([format input](references/input-format.md#kode-tipe-serasa-v27-serasa-core)). Takeoff `SerasaRAB` tetap untuk bidang per ruang (plester/acian/cat) dan objek yang belum berkode.

### 3. Rekonsiliasi kuantitas sebelum harga

Baca [rekonsiliasi volume](references/quantity-reconciliation.md) saat takeoff atau koreksi volume. Buat register lokal per elemen/bidang, ruang, lantai, lapisan dan sumber. Deduplicasi kontak, intersection, geometri bertumpuk dan muka tertutup. Periksa pasangan–plester–acian per lantai, termasuk pita balkon/parapet dan bidang belakang panel. Jangan memaksa plester = 2×pasangan tanpa menjelaskan selisih. Untuk galian dan urugan, cocokkan geometri dengan kubikasi struktur, datum tanah dan trase utilitas menurut [Neraca Tanah](references/neraca-tanah.md).

Untuk dinding, gunakan satu ukuran sumber per bidang dan material. Tautkan volume finishing ke sumber ukur, plester ke baris finishing yang sesuai, acian dinding ke plester, dan pasangan ke kelompok plester dengan koreksi satu sisi yang dapat ditelusuri. Ukur acian beton dan perapihan bukaan terpisah. Untuk beton, baca [Kubikasi Beton dan empat subitem](references/kubikasi-beton.md) sebelum mengelompokkan volume per elevasi, jenis, dan dimensi.

Ketidaklengkapan model: ambil ukuran yang didukung denah; jika perlu keputusan penting, tanyakan singkat sambil meneruskan pekerjaan independen. Estimasi yang diizinkan diberi penanda. Gunakan StrFast untuk struktur tanpa DED. Tahan hanya komponen, sambungan dan lanjutan tangga yang belum memiliki dasar setelah rekonsiliasi. Jangan memodelkan atau menyatakan konflik sudah selesai karena anggarannya ada.

### 4. Pilih AHS dan susun input

Baca AHS live sekali ke cache lokal per tahap dan [cari padanan resmi](references/analisa.md#cari-padanan-ahs-serasa) untuk tiap pekerjaan. Pakai [pemetaan finishing](references/finishing-mapping.md) sebagai petunjuk mencari uraian dan kode, lalu cocokkan dengan spek model. Periksa cakupan tarif paket terhadap baris terkait agar tidak ganda. Jika pencarian tidak menemukan padanan lengkap, susun analisa Audit dari komponen AHS yang sesuai dan harga pasar bersumber untuk sisanya. Isi `luasan.ekuivalen` dari rincian [Rekap RAB](references/rekap-rab.md) untuk cek kewajaran.

Jika pengguna meminta kroscek harga, catat sumber, kesetaraan lingkup dan status pembanding per kode. Terapkan harga usulan pada RAB setelah pengguna meminta penerapan. Untuk setiap tipe kusen, pintu dan jendela, buat [rincian komponen di Audit B](references/analisa.md#komponen-minimum-per-jenis) dan tautkan harga satuan RAB ke total analisa. Utamakan tarif AHS Serasa yang sepadan per komponen atau paket. Riset harga pasar untuk komponen yang belum punya padanan dan cantumkan sumber serta tanggal cek di Audit.

Gunakan [format input](references/input-format.md). Builder mendukung `estimated: true`, `quantity_note`, `audit_notes`, serta `layer_parts` untuk membedakan area plester/acian/finish. Input lama tanpa flag tidak menandai estimasi otomatis: klasifikasikan sumber dulu. Tulis input ke `<folder proyek>/_serasa_tools/<nama>_input.json` (sumber yang sama dibaca viewport), dengan `src` per bidang bila ada (asal angka untuk panel Sumber). Jalankan offline sebelum push. Contoh `examples/ruko_bkl2_input.json` hanya contoh struktur; ukuran, harga, lingkup dan persetujuannya tidak berlaku otomatis untuk proyek baru.

### 5. Tulis sesuai mode

- **RAB baru:** siapkan [paket standar Bab I](#paket-standar-bab-i--pekerjaan-persiapan), lalu salin seluruh template melalui connector Drive, beri akses service account bila diperlukan; jalankan `scripts/build_rab.py` untuk tab baru. Kredensial lokal di folder `_serasa_keys` bila tersedia, jangan tampilkan isinya.
- **Kelanjutan/koreksi:** ikuti [revisi bertahap](references/incremental-edit.md). Tambahkan bab sebelum Total atau patch rentang sasaran; salin format/validasi dari baris sejenis, lalu tulis formula sesuai baris baru. Pertahankan angka manual dan warna. Koreksi angka/spec tanpa ubah struktur: `build_rab.py … --push --prepare patch` (hanya sel berubah; exit 3 = struktur berubah, perlu rebuild). **`--prepare none` menghapus dan membangun ulang data RAB/Audit; jangan gunakan untuk patch atau lanjut bab.** Rebuild hanya bila memang diperlukan dan perubahan live sudah direkonsiliasi ke input.

RAB terpisah per bangunan (Rumah/Kost/Ruko, dll.) **hanya bila diminta eksplisit**: satu input induk + `building_tabs` di viewport.json, Push semua tab lewat viewport — lihat [viewport](references/viewport.md#rab-terpisah-per-bangunan-hanya-bila-pengguna-memintanya-secara-eksplisit).

Audit A analisa proyek selain bukaan, B analisa bukaan (rinci, [analisa](references/analisa.md)), C AHS terpakai dengan SUMIF live, D pending, E catatan ringkas dan sumber volume estimasi. Referensi baris harus mengikuti posisi akhir. Jangan memasukkan daftar ID model.

Setelah posisi baris RAB diketahui, tautkan rekap ke subtotal dan total live. Tautkan kuantitas Bab II dan III ke Neraca Tanah dan Kubikasi Beton, dan setiap harga komponen ke AHS atau analisa di Audit. Jangan menjumlahkan paket induk dengan empat subitemnya. Pertahankan arah formula dari sumber ke turunan agar perhitungan bebas rujukan melingkar. Saat pengguna meminta fase atau skenario spek, gunakan [format fase dan versi](references/sheet-format.md#fase-dan-versi-spesifikasi).

Setelah Push RAB baru, wajib pasang [filter ruang langsung di RAB](references/sheet-format.md#filter-ruang-langsung-di-rab) melalui patch native Google Sheets per tab rincian. Gunakan **Filter views** tersimpan dengan nama ruang atau zona pada denah, tanpa tab filter terpisah. Untuk eksterior, tambahkan [empat sisi fasad](references/sheet-format.md#empat-sisi-fasad) sesuai orientasi setiap bangunan. Gunakan **Fasad depan**, **Fasad kanan**, **Fasad kiri** dan **Fasad belakang** dari sudut pandang luar menghadap bangunan. Pertahankan juga tag ruang yang relevan. Saat revisi yang mengubah ruang, orientasi fasad atau susunan baris, sinkronkan tag dan tampilan terdampak tanpa menggandakan pekerjaan atau mengubah urutan. Pada audit baca saja, cukup laporkan temuan.

### 6. Verifikasi dan laporkan

Periksa [daftar FRS](references/frs.md) per rumah dan per zona. Laporkan jarak sumur terpilih bila relevan, datum tanah yang belum terjawab, rekap VA penuh dan 65%, material usulan tersisa, akses fungsional yang belum tercakup, serta dasar DED/StrFast dan empat kuantitas tiap elemen. Pastikan perubahan prompt memulihkan warna hanya pada cakupannya.

Cek cakupan dulu: kartu **Cakupan model** di viewport (objek merah = belum masuk RAB) harus 100% atau sisanya dikecualikan dengan alasan; kartu **Rp/m² ekuivalen** di rentang wajar — bila di bawah, telusuri objek terlewat, bab yang porsinya jauh di bawah acuan RBL, dan spek terlalu murah. Laporkan keduanya. Lalu periksa perubahan saja ditambah dependennya: formula error/harga nol, subtotal dan total, cakupan paket, register bidang, estimasi H kuning, pending tanpa angka, serta referensi Audit. Pastikan angka/formula/warna bab sebelumnya tetap kecuali koreksi yang diminta. Baca balik rentang tulis dan cek tampilan; bila render tidak tersedia, periksa format dan ukuran baris melalui API, sebutkan batas pemeriksaannya jika relevan.

Jika rekap ada, cocokkan jumlah subtotal dengan Total RAB, jumlah persentase dengan 100% bila total positif, dan kedua harga per m² dengan pembaginya. Periksa saldo galian dan urugan, bruto dan neto beton, total fase jika ada, serta ketertelusuran pendukung ke baris RAB. Laporkan tautan tab, link viewport, total sementara, dampak biaya, nomor baris yang berubah dan pending yang material. Sertakan tangkapan layar terarah untuk bidang yang perlu keputusan pengguna.

Pada draf baru atau audit format, cek 11 rincian Bab I dan tiga judul subbab Bab II sesuai urutan. Cocokkan jumlah titik borepile serta jumlah kepala yang dibobok dengan sumber ukur. Cocokkan jumlah elemen pada C Bab III dengan model dan Kubikasi Beton.

Saat membuat atau memperbarui filter ruang, cocokkan hasil tiap tampilan dengan register ruang dan fasad. Periksa agar plester, acian dan finishing satu bidang muncul pada sisi yang sama. Pastikan subtotal dan rekap tetap sama saat difilter. Laporkan ruang yang belum terpetakan, contoh tautan per tab serta cara membuka dan menutup tampilan di **Data → Change view**.

## Hemat pemanggilan dan konteks

- Cache metadata, AHS dan urutan pekerjaan sekali per tahap. Baca ulang hanya yang dapat berubah dan memengaruhi write.
- Ukur elemen terkait dalam satu ekspor; proses geometri lokal. Chat menerima ringkasan masalah/total, bukan seluruh mesh, AHS, atau batch JSON.
- Simpan snapshot Sheet, register baris, sumber volume, alasan estimasi dan hasil verifikasi di `_serasa_tools/work/` (ringkas, ditimpa) agar kelanjutan tidak mengukur ulang tanpa alasan.
- Perubahan terbatas memakai patch kecil, bukan rebuild semua bab. Verifikasi sekali setelah perubahan, ulangi hanya untuk kegagalan atau koreksi baru.
- Baca references sesuai langkah; script ada di `scripts/`. Tidak perlu mengambil contoh proyek lain bila format dan sumber aktif sudah jelas.
