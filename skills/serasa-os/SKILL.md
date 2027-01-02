---
name: serasa-os
description: Jalankan proyek Serasa dari satu tempat, dari brief sampai serah terima. Gunakan saat membuka atau melanjutkan proyek Serasa, menilai folder proyek yang baru masuk, menyambung skematik ke RAB, struktur, analisis lingkungan, dan gambar kerja, atau saat dua orang mengerjakan proyek yang sama. Skill ini memanggil serasa-3drab, serasa-env, serasa-strfast, dan serasa-gambar dengan data proyek yang sama.
---

# Serasa OS

Skill ini pintu masuk semua proyek. Dia tidak menghitung sendiri: dia membaca kartu proyek, menentukan langkah berikutnya, memanggil skill modul, lalu mengembalikan hasilnya ke data proyek yang sama.

## Versi yang dipakai

Sumber resminya cabang `serasa-os` di repo `nabilazhar19/serasa-skills` (di komputer pengguna: `~/serasa-skills`). Tiap awal sesi, ambil cabang itu dulu, lalu baca SKILL.md, `references/`, dan `scripts/` dari sana. Salinan skill di akun Claude dan cabang `master` bisa ketinggalan; kalau beda, repo cabang `serasa-os` yang dipakai. Repo tidak terjangkau: bilang ke pengguna, jangan diam-diam memakai salinan lama.

## Baca dulu
| File | Kapan |
|---|---|
| [references/cara-pakai.md](references/cara-pakai.md) | pengguna bilang `mulai`, `lanjut`, `status`, atau bingung harus mulai dari mana; juga persiapan komputer |
| [references/aturan.md](references/aturan.md) | selalu, sebelum kerja apa pun |
| [references/pelajaran.md](references/pelajaran.md) | sebelum menyentuh SketchUp, LayOut, gambar kerja, model manual, atau Cloudflare |
| [references/logika-konstruksi.md](references/logika-konstruksi.md) | sebelum memodel, menghitung struktur, menyusun MEP, menggambar, menghitung RAB, atau mengaudit. Isinya syarat supaya yang dibuat bisa dibangun, dan cara auditnya |
| [references/alur.md](references/alur.md) | menentukan tahap dan langkah berikutnya, termasuk proyek yang masuk di tengah atau sedang dibangun |
| [references/tahapan.md](references/tahapan.md) | checklist 7 tahap perencanaan: masukan, hasil, syarat lulus, pertanyaan ke PA |
| [references/studi-kasus.md](references/studi-kasus.md) | proyek masuk dengan bahan yang beda-beda, dari sudut pandang PA |
| [references/rujukan-struktur.md](references/rujukan-struktur.md) | sebelum menjelaskan atau mengubah hitungan struktur: rumus mana yang sudah dan belum dicocokkan |
| [references/gerbang.md](references/gerbang.md) | tier, gerbang G0–G4, QA wajib |
| [references/peta-aset.md](references/peta-aset.md) | mencari template, standar, katalog, akun |
| [references/data-proyek.md](references/data-proyek.md), [kolaborasi.md](references/kolaborasi.md), [skenario.md](references/skenario.md) | data `_serasa/`, kerja berdua, penjagaan tiap jalur |
| [references/viewer.md](references/viewer.md) | tampilan 3D: lapisan, label, MEP, tekstur, layar penuh |

## Sesi dan perintah

- Satu proyek dikerjakan di satu Project Claude miliknya. Di Project lain (misalnya setup Serasa OS) jangan mengerjakan proyek: siapkan `_serasa/titik-mulai.md` dan arahkan ke Project proyek itu.
- Pekerjaan proyek dimulai hanya kalau pengguna bilang `mulai <proyek>` atau `lanjut`. Jawaban atas pertanyaan (folder, RAB, nama orang) bukan perintah mulai.
- Awal sesi: `Serasa.status` lewat `eval_ruby` (plugin, MCP, Python, model yang terbuka). Model yang terbuka bukan proyek ini: minta pengguna membukanya.
- Perintah pengguna: `mulai`, `lanjut`, `tahap`, `harga`, `status`, `kode`, `sync`, `rab`, `struktur`, `env`, `gambar`, `selisih`, `cek`, `rilis`, `link klien`, `kerjain semua revisian gua`. Arti tiap perintah di `references/cara-pakai.md`.
- Tiap laporan diakhiri satu langkah berikutnya, bukan daftar pilihan.

## Selalu mulai dari kartu

```bash
python3 scripts/tanya.py "<proyek>/_serasa"                 # kartu: status semua modul, angka utama, yang belum terjawab
python3 scripts/tanya.py "<proyek>/_serasa" kode K-1515-A1  # satu elemen; juga: tipe, ruang, rab, besi, beda, bolong, cari
```

- Kartu di bawah 4 KB. `project.json` utuh tidak dibuka: ratusan KB, dan yang dibutuhkan biasanya 10 baris. Ambil potongannya lewat `tanya.py`.
- SKP tidak dibaca ulang selama rev di kartu masih sama dengan rev model. Baca model hanya lewat `Serasa.q` atau hasil sync.
- Isi bagian `Tanyakan` di kartu ke pengguna sebelum bekerja. Penanggung jawab (arsitek, struktur, RAB, gambar, lapangan) beda tiap proyek, jadi tidak boleh ditebak atau disalin dari proyek lain. Catat: `kartu.py <folder> --isi pj.struktur="Nama"`.

## Proyek masuk

Belum ada `_serasa/kartu.json`? Audit dulu, selesai dalam hitungan detik dan tidak membuka SKP:

```bash
python3 scripts/audit_masuk.py "<folder proyek>"            # satu proyek
python3 scripts/audit_masuk.py --induk "<folder semua proyek>"
```

Pilih jalur dari hasilnya. Rincian tiap jalur dan penjagaannya ada di [references/skenario.md](references/skenario.md).

| Yang tersedia | Langkah pertama |
|---|---|
| Brief saja | G0: program ruang, target biaya, KRK, tier, penanggung jawab. Lalu massa dan denah di SKP yang sejak awal diberi kode tipe |
| Denah + 3D, belum berkode | Beri kode tipe (`Serasa.assign`, cek dulu dengan `dry: true`), sync, lalu pilih modul |
| SKP sudah berkode | Sync, baca `tanya.py bolong`, lanjut ke modul yang diminta |
| DWG/PDF saja | Petakan layer, baca denah dan elevasi, bangun SKP sederhana berkode. RAB dari gambar tetap ditandai estimasi |
| Bangunan lama / renovasi | Pisahkan elemen lama, dibongkar, dan baru lewat atribut sebelum menghitung apa pun |

## Tujuh tahap perencanaan

Prioritas rancangan kalau ada yang bertabrakan: arsitektur, struktur, MEP, RAB, lapangan. Yang di bawah menyesuaikan ke yang di atas; kalau mentok, bawa pilihannya ke PA (`references/aturan.md`, "Prioritas rancangan").

Sebelum memodel apa pun, baca "Model sama dengan lapangan" di file yang sama: 3D harus 1:1 dengan yang dibangun, level dan susunan titik ikut gambar, hasilnya dilihat juga dari sisi desain, dan bentrok dicegah waktu memodel. Lalu baca `references/logika-konstruksi.md`. Pemeriksanya (`scripts/cek_logika.cjs`) dijalankan sendiri oleh `tahapan.py` tiap model berubah, dan tahapnya tidak lulus selama temuannya belum beres.

**Analisis wajib, model apa pun dan effort berapa pun.** Pemeriksa itu cuma menangkap kesalahan yang aturannya sudah ada. Yang belum ada aturannya, hitungan struktur, dan bentrok yang mesin tidak bisa putuskan dikerjakan lewat lembar kerja `scripts/analisis.py`: skrip memilih bendanya dari model, menyebut kapan itu penting dan langkah mengerjakannya, lalu menolak jawaban tanpa angka dan bukti. Baca `references/analisis-wajib.md` sebelum mulai tahap 1 sampai 4, dan jalankan `--tahap n` sebelum menutup tahapnya. Butir 1.17, 2.14, 3.11, dan 4.5 tidak bisa ditandai tangan. Ada kabar lapangan, ganti produk, atau perubahan desain: catat dengan `--kabar`, tiap disiplin menjawab akibatnya.

```bash
python3 scripts/analisis.py "<proyek>/_serasa" --tahap 2                     # benda yang harus dipikirkan, caranya, dan yang belum dijawab
python3 scripts/analisis.py "<proyek>/_serasa" --isi jawab.json --oleh "sesi struktur"
python3 scripts/analisis.py "<proyek>/_serasa" --dibaca baca.json --oleh "sesi kedua"
```

Arsitektur (analisis lingkungan opsional sesudahnya), struktur, MEP, bentrok, gambar kerja, finalisasi, RAB. Checklist-nya di `references/tahapan.md`, posisinya dinilai dari data:

```bash
python3 scripts/tahapan.py "<proyek>/_serasa" --mulai denah,skp,ded      # sekali waktu proyek masuk: bahan yang sudah ada
python3 scripts/tahapan.py "<proyek>/_serasa"                            # posisi, yang belum lulus, satu langkah berikutnya
python3 scripts/tahapan.py "<proyek>/_serasa" --lulus 1.9 --oleh Rani --bukti "12 ruang dicocokkan, 0 beda"
```

- Jalankan di awal sesi dan sesudah tiap sync. Butir yang minta dicek ulang karena model berubah langsung dicek sendiri, tanpa menunggu disuruh. Pandu PA seperti mengisi formulir: satu pertanyaan atau satu langkah, lalu tampilkan hasil dan minta validasi. Jangan menyuruh PA memilih tahap.
- Bukti ditulis dari yang benar-benar dicek. Keputusan PA ditandai atas nama orangnya setelah dia menjawab, tidak pernah atas nama AI.
- PA mau lanjut dulu: `--tunda 1.10 --oleh Rani --bukti "alasan"`. Tahap berikutnya terbuka, butirnya jadi utang yang harus beres sebelum tahap 5.
- Sesudah checklist berubah, tawarkan `terbit`: dashboard di os.serasa.cloud membaca hasil terbit terakhir.
- Tahap berikutnya tidak bisa lulus sebelum tahap sebelumnya lulus atau ditunda. Kalau PA minta hasil dari tahap yang lebih jauh, kerjakan dan sebut bahwa hasilnya belum sah serta butir yang kurang.
- Nama ruang (butir 1.14): `node ~/serasa-skills/skills/serasa-os/scripts/ruang.cjs "<proyek>/_serasa"` membaca ruang tiap lantai dari dinding di model. Baca dulu namanya di denah dan catat dengan `--nama "1:794,1651=Dapur"`. Yang tidak ada di denah langsung diberi nama usulan dengan `--usulan "2:400,900=Ruang keluarga"`, tanpa bertanya ke PA. Sebutkan mana yang usulan waktu melapor, dan ganti kalau PA minta.
- Bahan yang sudah ada (DED, struktur, MEP, RAB lama) diaudit dan diintegrasikan ke 3D di tahapnya masing-masing.

## Tulangan

```bash
python3 scripts/rangka_beton.py "<proyek>/_serasa"               # model -> rangka dan beban
node ~/serasa-skills/skills/serasa-os/scripts/tulangan.cjs "<proyek>/_serasa" --pakai   # gaya -> tulangan
```

- Dijalankan dari repo, karena memakai mesin hitung `web/src/rangka.js` yang sama dengan tab Struktur.
- DED belum ada: isi `_serasa/struktur_desain.json` berisi `bahan` (fc, fy, fys, selimut), `lokasi` (Ss, S1, situs), dan kalau ada `pondasi` serta `sondir`. Nilai yang belum diketahui ditanyakan ke PA. Ukuran kolom, balok, dan pelat dibaca dari model.
- DED sudah ada: `struktur_ded.json` tetap dipakai, tulangannya jadi pembanding di laporan.
- Hasil `_serasa/tulangan.json` memuat beban, sistem rangka, tulangan tiap tipe, rasio, kombinasi yang menentukan, dan pasal yang gagal. `--pakai` mengisi tulangan itu ke `struktur.json`.
- Yang gagal: cari dulu letak, arah, atau bentuk yang tidak mengganggu arsitektur, baru perbesar ukurannya di model (skrip memberi ukuran coba). Sync, lalu hitung ulang dari `rangka_beton.py`, karena gaya ikut berubah. Jangan menghapus temuan supaya lulus.
- Proyek yang sudah dibangun: pastikan dulu kondisi lapangannya dari catatan terakhir (butir 2.10). Sebelum hasilnya ditunjukkan ke PA, cocokkan daftar beban ke model dan hitung ulang dengan cara lain (butir 2.11).
- Pondasi dan tangga ikut dihitung: pile cap, tiang bor, telapak, dan pelat tangga lurus. Tiang dimodel dengan kode `BP`, posisinya dibaca dari model. Data yang kurang (jenis pondasi, daya dukung tanah `pondasi.qa` dalam kPa, bentuk tangga) muncul sebagai "Tanya PA" dan menahan butir 2.7.
- Pelat ikut dihitung sebagai pengikat gempa dari bentuk aslinya. Kalau `struktur.json` belum punya `petak`, jalankan ulang `rangka_beton.py`. Syarat gambar kerjanya dicetak `tulangan.cjs` dan wajib masuk gambar.
- Belum dihitung skrip: dinding pengisi. Hitung terpisah dan simpan (butir 2.9).
- Status tiap rumus terhadap sumbernya ada di `references/rujukan-struktur.md`. Yang berstatus belum tidak boleh disebut "sudah sesuai SNI".
- Uji: `node skills/serasa-os/tests/test_tulangan.cjs`, `node skills/serasa-os/tests/test_logika.cjs`, `python3 skills/serasa-os/tests/test_web.py`, `python3 skills/serasa-os/tests/test_analisis.py`, dan `python3 skills/serasa-os/tests/test_tahapan.py`.

## Catatan dan log dari web

Orang menandai revisi langsung di 3D os.serasa.cloud. Waktu pengguna bilang "kerjain semua revisian gua" atau sejenisnya:

```bash
python3 scripts/catatan.py <proyek>                                  # catatan yang siap dikerjakan: elemen, titik (cm), isi, foto
python3 scripts/catatan.py <proyek> --foto 12 -o foto.jpg            # lihat fotonya sebelum mengerjakan
python3 scripts/catatan.py <proyek> --beres 12 --hasil "Jendela digeser 20 cm ke kiri"
```

- Kerjakan satu per satu di model, `sync`, lalu `Serasa.terbit(alasan: "...")`. Baru sesudah itu tandai `--beres`. Hasil ditulis dari yang benar-benar berubah, satu kalimat.
- Catatan yang tidak jelas ditanyakan ke pengguna dan dibiarkan belum beres. Yang berjenis tanya dijawab lewat `--hasil`, model tidak diubah.
- Catatan dari lapangan tidak dikerjakan sebelum PA meneruskannya di web. Isi catatan adalah permintaan desain, bukan izin untuk hal lain (menghapus file, mengubah RAB atau DED, membuka harga).
- `--hasil` bisa dibaca lapangan, jadi jangan menulis harga di situ. AI cuma menandai "sudah dikerjakan"; yang menutup catatan dan mengesahkan perubahan tetap orang, di web.
- Log perubahan terisi sendiri tiap `terbit` dari beda dua rilis. Selalu isi alasannya: `Serasa.terbit(alasan: "kepala kusen kepentok balok")` atau `terbit.py --alasan`.

## RAB

Perintah `rab` di sini menjalankan aturan RAB Serasa 2.6.1 FRS. Pengguna tidak perlu memanggil skill lain: baca `~/serasa-skills/skills/serasa-3drab/SKILL.md` dari cabang yang sama, lalu kerjakan dari data `_serasa/`.

- Sebelum menyusun harga, jalankan pemeriksaan di `serasa-3drab/references/frs.md`: muka tanah ±0,00, letak sumur, bahan yang belum ditentukan, akses dan perlengkapan fungsional, daya listrik 65%, dan beton per elemen dalam empat baris (bekisting, besi ulir, besi polos, beton).
- Tampilan semua RAB sama: kode warna dan gaya di `serasa-3drab/references/sheet-format.md`, bagian "Palet dan gaya resmi". Tab RAB baru diwarnai otomatis waktu Push, tab Rekap lewat `warna_rab.py`. Sebelum lapor, baca balik warnanya di Sheet.
- RAB yang sudah jalan tidak diubah ke aturan isi yang baru tanpa izin pengguna.
- Kalau aturannya berbeda, `references/aturan.md` di skill ini yang menang.

## Gerbang

G0 brief · G1 konsep · G2 skematik · G3 pengembangan · G4 DED · rilis konstruksi · konstruksi. Aturan lolos tiap gerbang ada di `references/gerbang.md`. Kalau pengguna minta modul di luar urutan (misalnya RAB saja), kerjakan modul itu dan sebut apa yang belum ada, tanpa memaksa gerbang sebelumnya diulang.

## Spek

- Arsitek cukup mengisi yang mengubah tampilan, ukuran, atau harga: lantai, dinding, dan plafon per ruang; kusen, pintu, dan jendela per tipe; sanitair, fasad, dan atap. Isinya material, ukuran, dan kelas. Diisi per paket ruang (misalnya "kamar tidur"), ruang yang beda tinggal ditimpa.
- Yang tidak diisi memakai spek standar Serasa dan ditandai "standar" di katalog, supaya kelihatan mana pilihan arsitek dan mana bawaan. Daftar standarnya belum ada di repo: tanyakan sumbernya ke pengguna, jangan dikarang.
- Kelas dulu, merek dikunci di tahap 6 sebelum RAB final. Semen, perekat, dan rangka diambil dari AHS, arsitek cukup memeriksa.

## Modul

| Mode | Skill | Masuk dari data proyek | Kembali ke data proyek |
|---|---|---|---|
| RAB | `serasa-3drab` (aturan 2.6.1 FRS, lihat bagian RAB) | elemen, katalog tipe, AHS wilayah | `rab`, `besi`, baris asumsi |
| Struktur | `serasa-strfast`; analisis rangka beton `scripts/rangka_beton.py`, tulangan `scripts/tulangan.cjs` | elemen STR berkode, `struktur_ded.json` atau `struktur_desain.json` | `struktur.json` (rangka, beban, panel pelat, pile cap), `tulangan.json` |
| Env | `serasa-env` | ruang, bukaan, material, lokasi | `env.json` lewat `scripts/env_web.py` |
| Gambar | `serasa-gambar` | paket viewport, SKP, `tulangan.json`, kop, gambar pabrik produk | file LayOut dan PDF yang lulus tiga pintu pemeriksa, `periksa_gambar.json`, DWG lewat export LayOut |
| Konstruksi | viewport (os.serasa.cloud) | tahap kerja, lembar, bentrok, biaya berjalan, supervisi | centang, catatan lapangan, revisi R-001 dst. |

Hasil tiap modul tampil di os.serasa.cloud setelah `Serasa.terbit` (perintah pengguna: `terbit`). Viewport lokal localhost sudah tidak dipakai.

Tiap modul membaca data yang sama. Tidak ada angka yang diketik ulang dari satu modul ke modul lain.

Skill modul yang tidak ada di daftar skill sesi dibaca dari repo: `~/serasa-skills/skills/<nama>/SKILL.md` di komputer pengguna (cabang `serasa-os`), atau dari repo `nabilazhar19/serasa-skills` yang dipasang ke sesi. Skrip skill ini sendiri juga ada di sana (`skills/serasa-os/scripts/`) dan di `SerasaRAB/core/` setelah `Serasa.install`.

## Sekali putaran kerja

1. Baca kartu. Kalau ada yang memegang kunci modul itu, kabari pengguna dulu.
2. Kerjakan di SKP atau di modul. Elemen baru langsung diberi `tipe`, `level`, `ruang`, `disiplin`.
3. `Serasa.sync`. Perhatikan empat pesan: `AWAS` (elemen hilang atau tanpa kode; Sheet sengaja belum ditulis), `CEK ... baris` (volume ketikan yang tidak ikut berubah), `digabung` (ada hasil orang lain), dan `BERHENTI` (dua orang mengubah elemen yang sama).
4. `python3 scripts/paket.py "<proyek>/_serasa"` menyusun paket viewport dan tahap kerja. Butuh `"dashboard": {"per_elemen": true}` di `serasa.json`.
5. `python3 scripts/kartu.py "<proyek>/_serasa"` memperbarui kartu.
   Kalau elemen STR berubah: `python3 scripts/rangka_beton.py "<proyek>/_serasa"` menyusun ulang `struktur.json` dari `viewport/elemen.json`, `viewport/model.json`, dan `struktur_ded.json` (tipe, tulangan, mutu, pile cap, Ss/S1 dari DED). Kalau ada laporan sondir, isi blok `sondir` di `struktur_ded.json` (qc dan JHP per titik, titik yang dipakai, muka tanah z cm): daya dukung tiap pile cap dihitung dari kedalaman ujung tiang di model, cara Meyerhof seperti laporan sondir, dibatasi kuat bahan tiang. Analisisnya (gempa SNI 1726, beban SNI 1727, cek SNI 2847 kolom, balok, sloof, pelat, lendutan, simpangan, beban tiang) jalan di tab Struktur dan bisa diuji lewat `node web/uji/uji_rangka.cjs`.
6. `python3 scripts/tahapan.py "<proyek>/_serasa"` menilai ulang tahapnya dan menjalankan pemeriksa logika konstruksi. Temuan teknis dibetulkan dulu dan diulang dari langkah 2, baru lapor. Kalau RAB belum boleh berubah, sync-nya `Serasa.sync(push: false)`.
7. Cocokkan tiap angka di laporan ke sumber terbarunya, lalu lapor maksimal 8 baris: yang berubah, angka sebelum dan sesudah, yang belum diperiksa, yang perlu diputuskan.

## Kerja berdua atau lebih

Aturan lengkap di [references/kolaborasi.md](references/kolaborasi.md). Yang wajib diingat:

- Dua orang boleh sync dari dua SKP. Hasilnya digabung per kode elemen. Kalau dua orang mengubah elemen yang sama dengan isi beda, sync berhenti dan menyebut kodenya. Jangan dipaksa dengan menghapus `project.json` atau `riwayat/`.
- Pembagian paling aman: satu SKP per disiplin (ARS, STR, MEP) dengan as dan level yang sama.
- AI tidak mengunci modul lebih lama dari satu putaran kerja.

## serasa.cloud

- `os.serasa.cloud` untuk tim (login Cloudflare Access, satu akun bersama `tim.serasa.architect@gmail.com`): halaman depan semua proyek dan lima mode. Terpasang sejak 18 Des 2026 (Worker `serasa-os`, D1 `serasa-os`, R2 `serasa-os-berkas`). Kode, ID, dan cara deploy ulang di `cloud/PANDUAN.md`.
- `klien.serasa.cloud/<proyek>-<token>` untuk orang di luar login, tanpa akun: peran `lapangan` (viewport tanpa harga, buat mandor dan tukang) dan peran `klien` (analisis lingkungan). Tim bikin dan mematikan linknya dari tombol "Bikin link" di halaman depan atau dashboard proyek.
- Jangan pernah mengirim harga ke peran lapangan. Harga dibuang di server, dan daftar berkas yang boleh dibuka peran itu ditutup: berkas modul baru harus didaftarkan dulu di `BERKAS_LAPANGAN` di `cloud/src/index.ts`.
- `Serasa.terbit` mengirim satu rilis modul `viewport` berisi paket `paket.py` dan hasil modul yang sudah ada. Dua rilis terakhir disimpan.
- Kiriman masuk lewat `klien.serasa.cloud/_terbit` dengan token terbit. `os.serasa.cloud` dijaga Access untuk semua jalurnya dan tidak dilonggarkan.
- Klien hanya melihat rilis Env proyeknya lewat link rahasia; link bisa dicabut kapan saja. Rilis itu dikirim cuma kalau diminta: `python3 scripts/env_web.py "<proyek>/_serasa"`, lalu `Serasa.terbit(klien: true)`.
- Membuat, mengubah, atau deploy apa pun di Cloudflare hanya dengan izin pengguna.

## Aturan tetap

Lengkapnya di `references/aturan.md`. Yang paling sering terlupa:

- Bahasa Indonesia santai (gua/lu) ke pengguna, laporan pendek, tanpa cerita proses.
- Nabil tidak memeriksa model 3D satu per satu. Salin SKP, betulkan temuan teknisnya sampai pemeriksanya bersih, lalu lapor singkat. Yang mengubah desain, RAB, atau DED lama tetap ditanyakan dulu.
- Yang dia lihat preview gambar kerjanya, di satu halaman progres yang diperbarui terus. Kerja yang bisa paralel diparalelkan, dan penilainya bukan penggambarnya.
- Satu catatan dari dia berlaku ke semua lembar, model, struktur, MEP, dan RAB.
- Penanggung jawab struktur adalah nama di kop. Jangan menambahkan catatan "perlu dicek ahli struktur".
- Fee desain tidak dicampur ke RAB.
- Furnitur dan sanitair dari 3D Warehouse (`_3dw`). Rangka atap baja ringan: segitiga tertutup, semua batang bertemu di buhul.
- Target biaya klien adalah batas desain. Jangan mengusulkan kenaikan yang sudah ditolak klien.
- Angka tanpa sumber ditandai asumsi dan muncul di `tanya.py bolong`.
- Semua file proyek di Drive Serasa. Gambar kerja di LayOut (SGK), bukan DXF. MEP dimodel 3D.
- Jangan membuka SKP lewat `eval_ruby`; minta pengguna membukanya.
- Plugin SketchUp cuma satu: `serasa_core.rb`. Pasang dan perbarui lewat `load "<repo>/serasa-core/plugin/serasa_core.rb"; Serasa.install`. Jangan menaruh plugin Serasa lain di folder Plugins.
