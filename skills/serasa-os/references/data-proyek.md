# Data proyek

Semua modul membaca dan menulis folder `_serasa/` di folder proyek (Drive Serasa).

| File | Isi | Siapa yang menulis | Dibaca AI |
|---|---|---|---|
| `kartu.json` | status modul, angka utama, penanggung jawab, keputusan, pertanyaan | `kartu.py` | selalu, pertama |
| `project.json` | elemen, RAB, besi, QA, keputusan; punya `meta.rev` dan `meta.oleh` | `Serasa.sync` | lewat `tanya.py` |
| `riwayat/elemen-N.json` | elemen per rev, 20 rev terakhir | `Serasa.sync` | tidak |
| `katalog.json`, `ahs_cache.json`, `ahs_acuan.json` | salinan Katalog Tipe, AHS, dan kode AHS yang dipakai proyek | `Serasa.sync` | tidak |
| `tahapan.json` | checklist 7 tahap: bahan awal, butir yang ditandai, ringkasan posisi | `tahapan.py` | lewat `tahapan.py`, jangan diedit tangan. `terbit` menilai ulang dan mengirim versi bersihnya ke dashboard tim; lapangan dan klien tidak bisa membukanya |
| `struktur_desain.json` | mutu, selimut, Ss, S1, kelas tanah waktu DED belum ada | AI, dari jawaban PA | sebelum `rangka_beton.py` |
| `tulangan.json` | tulangan tiap tipe, rasio, beban, pasal yang gagal | `tulangan.cjs` | lewat kartu atau `tahapan.py` |
| `logika.json` | temuan pemeriksa logika konstruksi dan sidik model yang diperiksa | `cek_logika.cjs`, dijalankan `tahapan.py` | lewat `tahapan.py` |
| `logika_boleh.json` | temuan yang memang disengaja, dengan nama orang dan buktinya | `cek_logika.cjs --boleh` atas permintaan orang | lewat `tahapan.py`, jangan diedit tangan |
| `periksa_gambar.json` | hasil pemeriksa gambar: lulus atau tidak, cap, dan nilai tiap lembar | `kirim(..., proyek=...)` di `serasa-gambar` | lewat `tahapan.py`, butir 5.5 |
| `struktur.json`, `env.json`, `konstruksi.json` | hasil modul (`env.json` disusun `env_web.py` dari `_serasa_env/`) | skill modul | lewat kartu |
| catatan, foto, log perubahan, gambar kartu | di server serasa.cloud, bukan di `_serasa/` | orang di web, `terbit` | `catatan.py` |
| `viewport/elemen.json`, `model.json`, `tahap.json` | paket 3D ringkas untuk semua mode dan gambar kerja | `paket.py` | tidak |
| `viewport/gambar.json` | kop, as, ruang, daftar lembar (jalur gambar lama) | skill `serasa-gambar` | saat membuat gambar |

## Kenapa berlapis
Contoh RPC (250 elemen, 115 baris RAB): kartu sekitar 1 KB, `project.json` 147 KB, `model_elements.json` 107 KB, mesh 3,5 MB. Pada rumah dua lantai mesh sudah 76 MB. Yang lambat dan mahal adalah membaca file besar, jadi AI cukup membaca kartu lalu bertanya potongan.

## Kunci yang menyambungkan semuanya
`kode` elemen. RAB, besi, batang struktur, lembar gambar, bentrok, dan catatan lapangan menunjuk ke kode yang sama. Elemen tanpa kode tidak masuk hitungan mana pun, jadi sync memberi peringatan kalau jumlahnya banyak.

## Atribut yang dibaca viewer
- Semua elemen: `kode`, `tipe`, `level`, `disiplin` (`ARS`, `STR`, `MEP`), `ruang`, `fase`.
- MEP: `sys`, `D` (cm), `bahan`, `L` (m), `tegak`, titik ujung sumbu `p0` dan `p1` (cm). Standar tag dan nama sistem di `viewer.md`.
- Katalog Tipe kolom `tekstur` untuk keramik dan granit: pola, ukuran ubin, nat, warna.

## Rilis
Paket yang sudah disetujui untuk ditampilkan di serasa.cloud. Satu rilis per modul (`env`, `rab`, `konstruksi`, ...), disimpan di R2 `proyek/<kode>/rilis/<id>/`, dua rilis terakhir per modul disimpan. Link klien selalu menampilkan rilis Env terbaru.

## serasa.json
```jsonc
{"saya": "Nama",                                  // nama yang tercatat di tiap sync
 "dashboard": {"per_elemen": true},               // mesh dipisah per kode elemen, dibutuhkan viewport
 "qa": {"tanpa_kode_wajar": 91},                  // objek yang sengaja belum dikode
 "rab": {"ahs_ganti": {"L18": "J92"}}}            // kode AHS pengganti untuk daftar harga wilayah lain
```
