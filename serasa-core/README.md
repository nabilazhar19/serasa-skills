# serasa-core v0.4 — plugin SketchUp "Serasa" (SketchUp 2021–2027)

Model SKP beratribut `serasa` + Katalog Tipe Serasa → satu klik **Serasa.sync** → `project.json`, RAB (Sheet, lewat
`build_rab.py --prepare patch`), BBS, dan `snapshot.json` untuk dashboard. Claude membaca ringkasan, bukan model utuh.

Dibangun di atas yang sudah terbukti di RPC: `rpc_export.rb` (mesh dashboard), `SerasaRAB` + `build_rab.py`
(skill serasa-3drab ≥ 2.8, yang sekarang membaca kode tipe lewat `tipe_qty.py`).

```
serasa-core/
  plugin/serasa_core.rb     modul Ruby Serasa: atribut, assign, q, qa, sync, ekspor mesh, menu Extensions › Serasa
  scripts/serasa_sync.py    bagian Python sync: katalog, RAB, BBS, project.json, snapshot.json, diff
  scripts/gabung.py         gabung hasil dua orang atau lebih, per kode elemen
  katalog/                  isi awal Katalog Tipe (CSV per tab) dari keputusan RPC
  examples/serasa.json      contoh konfigurasi proyek (RPC)
  tests/                    uji offline (tanpa Sheet, tanpa SketchUp)
```

## Pasang (sekali per komputer)
Di SketchUp (Ruby Console atau MCP `eval_ruby`):
```ruby
load '<repo>/serasa-core/plugin/serasa_core.rb'; Serasa.install
```
Menyalin plugin ke folder Plugins SketchUp, `scripts/*.py` ke `<SerasaRAB>/core/`, dan memasang/memperbarui serasa-3drab
2.8 bila perlu. Restart SketchUp sekali → menu **Extensions › Serasa**.

## Per proyek
1. Tulis `02 Export/serasa.json` (contoh: `examples/serasa.json`), lalu `Serasa.init_project('<path serasa.json>')`.
2. Beri atribut:
   ```ruby
   Serasa.assign([{tag: 'STR', name: 'Kolom', tipe: 'K-1515', disiplin: 'STR', ruang: 'Rumah'}, ...], dry: true)  # cek dulu
   Serasa.assign(rules, dry: false)
   Serasa.set(Sketchup.active_model.selection.to_a, tipe: 'W-HB12', disiplin: 'ARS', ruang: 'Kamar')
   ```
   Elemen di tag yang dimatikan dan objek yang di-hide tetap ikut (scene gambar kerja sering menyembunyikan pondasi/atap).
   Kode otomatis `<tipe>-<level>-<grid>` (mis. `K-1515-L000-A3`); level dari elevasi dasar elemen (`levels` di konfigurasi),
   grid dari as terdekat (`grid`). Kode ganda diberi akhiran `-2`, `-3`.
3. `Serasa.sync` (atau menu). Opsi: `push: false` (hitung saja), `model3d: false`, `rebuild: true` (bangun ulang tab bila
   susunan baris berubah).
4. `Serasa.qa('G3')` sebelum lapor: tanpa kode, kode ganda, kode tanpa tipe, bentrok antar-solid (irisan eksak pada salinan,
   operasi dibatalkan), batang rangka ngambang (ujung sumbu harus ketemu batang/tumpuan), + screenshot iso/depan/samping
   dengan elemen bermasalah terpilih → `02 Export/qa/`. v0.2: cek penampang vs kolom `dim` tipe (peringatan di G1/G2,
   wajib beres mulai G3), bentrok yang memang ditanam (`qa.clash_tanam`, mis. kaki kolom di pondasi) dilaporkan terpisah
   sebagai info, dan tag yang belum wajib berkode per gerbang (`qa.opsional`, mis. `{"G2": "^MEP"}`).
5. `Serasa.q('ringkas' | 'tipe','K-1515' | 'kode','K-1515-L000-A3' | 'level','L+000' | 'tanpa_kode' | 'cari','regex')`.

## Atribut `serasa`
| kunci | isi | contoh |
|---|---|---|
| kode | kode elemen unik | K-1515-L000-A3 |
| tipe | kode di Katalog Tipe | W-HB12 |
| level | L+<cm> | L+000 |
| disiplin | ARS, STR, MEP, SITE | STR |
| ruang | ruang / lokasi (dipakai filter baris RAB) | Rumah |
| lokasi | keterangan lokasi di baris RAB (kusen: arah bukaan) | Kamar > Teras |
| lod | 100–350 | 300 |
| rev | revisi terakhir | R-001 |
| n | jumlah (opsional, default 1) | 1 |
| fase | baru (default), eksisting, atau bongkar. Hanya `baru` yang masuk RAB dan BBS | eksisting |

## Katalog Tipe Serasa (Google Sheet)
Sheet: `1cQe0wE3dSn7ODMvzPZZDYW_o4oVOGx8xWOhr9b-xl3E` (Drive akun Nabil, bukan Drive tim). Bagikan sebagai Editor ke
service account yang dipakai `build_rab.py --push` supaya sync bisa membacanya.
Tab `Tipe` (satu baris per tipe), `Komponen` (pekerjaan RAB per tipe), `Analisa` (harga non-AHS, format tab Audit RAB: baris kode lalu komponen; sumber `AHS <kode>` = harga live),
`AHS` (IMPORTRANGE). Sync membaca Sheet lewat service account lalu menyimpan cache `katalog.json`; tanpa internet
cache terakhir dipakai.

Kolom `Komponen`: `tipe, slug, urut, bab, pekerjaan, sumber (AHS|AUDIT), kode_ahs, uraian_ahs (rumus dari tab AHS),
analisa, ukur, koef, sat, catatan`. `ukur` = nama singkat atau rumus:

| ukur | rumus | dipakai untuk |
|---|---|---|
| unit | n | pintu, titik, unit |
| m3 | vol | beton, pondasi |
| m1 | a | panjang batang |
| m2 | vol/c | bidang dinding/pelat (bersih bukaan) |
| m2_2muka | 2*vol/c | acian/cat dua muka |
| m2_atas / m2_sisi / m2_bawah | up / side / dn | atap, lantai, plafon |
| bek_kolom | 2*(b+c)*a | bekisting 4 sisi |
| bek_balok | 2*hz*a | bekisting sloof (2 sisi) |
| bek_balok3 | (2*hz+(b+c-hz))*a | bekisting ring/latei (2 sisi + alas) |
| kg | kg | besi dari BBS (kolom `tulangan` tipe, mis. `4P8 S6-200`) |

Variabel rumus: `n vol a b c t hz up side dn kg` (m, m2, m3; a ≥ b ≥ c dimensi lokal).

Kolom `Tipe` tambahan (v0.2):
- `dim`: penampang nominal cm (`15x15`, `20x15`, tebal `12,5`). Sync dan QA membandingkan dimensi terkecil elemen dengan
  ini (toleransi `qa.toleransi_dim_cm`, default 0,5) → `project.json qa.dimensi`.
- `bbs`: aturan BBS per tipe, ringkas `stek=40; kait=5` (cm per ujung) atau JSON `{"tambah_pokok":0.4}`. Default stek 30,
  kait sengkang 10, selimut 2,5. Jumlah sengkang = ceil(L/jarak)+1.
- Tipe tanpa baris `Komponen` boleh (mis. plat buhul yang harganya sudah masuk rangka atap): elemen tetap berkode untuk QA.

## Baris RAB dari kode tipe (input build_rab)
```jsonc
{"type": "tipe", "komp": "K-1515/beton", "uraian": "Kolom - Beton", "ruang": "Kolom 15/15 dinding rumah", "where": {"ruang": "Rumah"}}
{"type": "tipe_bab"}            // semua komponen katalog untuk bab ini (proyek baru)
```
`where` menyaring elemen (nilai persis, daftar, atau `re:<regex>`). `vol` di baris = koreksi manual (menimpa model).
Opsional per baris: `"tipe": [..]` (pakai komponen untuk beberapa tipe, mis. semua sloof dalam satu baris), `"ukur"` (rumus
proyek menimpa katalog, mis. `"0.3*a"` bekisting kolom 2 muka karena 2 muka lain tertutup dinding), `"kurang": [{"tipe", "ukur",
"where"}]` (potongan dari elemen tipe lain, mis. muka kolom/ring/latei di bidang dinding hebel yang dimodel menerus).
`where` boleh memakai kunci elemen apa pun, termasuk `nama` (`{"nama": "re:^Trasram Bata 11"}`).
Contoh aturan atribut RPC: `examples/rpc_assign_rules.rb`.
Sync menulis `rab_input.json` = input proyek + pointer `serasa.elements` / `serasa.katalog`.

Kusen: tipe P1/J1/... punya komponen `unit` (analisa kusen tab Analisa) dengan kolom `baris` = `elemen`, jadi bab kusen
cukup `{"type":"tipe_bab"}` (pengganti `{"type":"openings"}`): satu baris per bukaan, kolom ruang dari atribut `lokasi`
(mis. `Kamar > Teras`), lalu `ruang`, lalu nama objek. `baris: ruang` = satu baris per lokasi.

## Giliran antar-thread: path eksplisit + kunci per file (v0.2)
```ruby
rpc = Serasa.at('/…/RPC 3x8 Alt3.skp', owner: 'thread RAB')    # owner = nama thread, WAJIB diisi
rpc.sync(push: false); rpc.q('ringkas'); rpc.qa('G3'); rpc.assign(rules, dry: false); rpc.save
Serasa.on('/…/RPC 3x8 Alt3.skp', owner: 'thread DED', write: true) { |m| … }   # blok; m = model itu
Serasa.lock('/…/RPC 3x8 Alt3.skp', 'thread DED', 90)          # kunci panjang lintas panggilan (menit)
Serasa.unlock('/…/RPC 3x8 Alt3.skp', 'thread DED')
```
- `at`/`on` hanya bekerja bila model AKTIF adalah file itu; kalau bukan, ditolak dengan pesan (`open: true` di macOS
  membuka/mengaktifkan file dulu). Model yang tidak aktif tidak pernah disentuh: membangun geometri atau memanggil objek
  model yang tidak aktif/sudah ditutup membuat SketchUp crash (2026-12-10). Jadi satu SketchUp = satu thread pada satu waktu;
  "paralel" = antre lewat kunci, atau thread lain bekerja offline (`serasa_sync.py`, katalog, skrip).
- Operasi `set assign clear init_project qa sync save` lewat `at`/`on` mengunci file selama operasi
  (`.<nama>.serasa.lock` di samping SKP, kedaluwarsa 30 menit). Owner lain ditolak dengan pesan siapa yang memegang.
- Konfigurasi `serasa.json` di-cache per file.

## Yang baru di v0.4

- **Satu plugin.** Di folder Plugins cukup `serasa_core.rb`. Saat SketchUp mulai dia memuat SerasaRAB (`SerasaRAB/scripts/skp_extract.rb`), SerasaEnv (`SerasaEnv/scripts/skp_env.rb`), dan modul kecil di `SerasaRAB/core/plugin/` (sumber: `plugin/modul/`: Archviz Prompt Generator, perbaikan export 2D Curic Scene Manager). Modul yang rusak dilaporkan, tidak menghentikan yang lain.
- **`Serasa.install`** selalu menjalankan `setup.py` serasa-3drab dan serasa-env dari repo, lalu memindahkan plugin Serasa lama (`serasa_skp_extract.rb`, `serasa_env.rb`, `serasa_archviz*`, `curic_scene_manager_export_fix.rb`) ke `SerasaRAB/plugin_lama/<waktu>/`. `setup.py` kedua skill melewati folder Plugins yang sudah punya `serasa_core.rb`.
- **MCP otomatis nyala.** `Serasa.mcp` menyalakan server MCP for SketchUp 3 detik setelah SketchUp mulai kalau belum jalan. Plugin MCP-nya sendiri tetap terpasang terpisah (pihak ketiga, terenkripsi).
- **`Serasa.status`** dan menu Extensions > Serasa > Status: versi tiap modul, MCP, Python, model, konfigurasi.
- Uji: `ruby serasa-core/tests/test_bundel.rb serasa-core/plugin/serasa_core.rb`.

## Yang baru di v0.3
- **Dua orang, satu proyek.** SKP mencatat rev terakhirnya (`.<nama>.serasa.rev` + atribut model). Sync membandingkan isi SKP waktu
  sync terakhir, isi SKP sekarang, dan `project.json` sekarang, lalu menggabung per kode. Elemen yang diubah dua orang dengan isi beda
  menghentikan sync (kode keluar 4) tanpa menyentuh `project.json`. Arsip 20 rev terakhir di `riwayat/`.
- **Elemen hilang atau tanpa kode ketahuan.** Lebih dari 5% elemen lenyap, atau lebih dari 10% objek tanpa kode, memunculkan `AWAS` dan
  Sheet tidak ditulis sampai sync diulang dengan `--tetap`. Objek yang memang dibiarkan dicatat di `qa.tanpa_kode_wajar`.
- **Baris ketikan disebut.** Kalau ada elemen ganti tipe, baris di bab yang sama yang volumenya diketik manual ditampilkan untuk dicek.
- **AHS wilayah lain.** Harga dicari lewat kode, bukan uraian. Kode yang tidak ada di daftar itu disebut, penggantinya ditulis di
  `rab.ahs_ganti` (contoh: `{"L18": "J92"}` untuk besi polos di AHS Tangerang Selatan dan Bengkulu).
- **Mesh.** Muka tanpa tag ikut tag induknya di semua versi SketchUp (`Layer0` dan `Untagged`), ketelitian 1 mm, elemen berkode tetap ikut
  walau tag-nya mati, dan `dashboard.per_elemen: true` memisahkan mesh per kode untuk viewport.
- **Kartu dan paket viewport** dibuat otomatis di akhir sync (skill `serasa-os`).

## Dashboard
`snapshot.json` = `{savedAt, dash, rab, rabSummary, bbs, bbsFull, model}` (format dashboard RPC). `dash` dan `model` dibawa
dari snapshot sebelumnya. Claude: satu langkah `publish_files` snapshot.json (+ `upload_asset` model3d.json bila model
berubah). `index.html` tidak diubah.

## Uji
```
python3 serasa-core/tests/test_sync.py
ruby serasa-core/tests/test_multimodel.rb serasa-core/plugin/serasa_core.rb
ruby serasa-core/tests/test_mesh.rb serasa-core/plugin/serasa_core.rb
python3 skills/serasa-3drab/scripts/test_builder.py
```
