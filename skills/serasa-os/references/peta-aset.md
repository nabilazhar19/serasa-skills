# Peta aset

Di mana semua template, standar, katalog, dan layanan berada. AI membaca baris yang dibutuhkan, lalu membuka asetnya. Aset yang dipakai di dua proyek naik ke pustaka di sini, supaya proyek berikutnya tidak mulai dari nol.

## Standar dan template
| Aset | Letak induk | Salinan / dipakai oleh |
|---|---|---|
| Standar gambar kerja SGK 3.0: `standar.json` (tebal garis, huruf, warna), `checklist.json` (isi wajib tiap lembar), skrip `sgk*.rb`, `SGK Template A3.layout`, `SGK Scrapbook Simbol dan Hatch.layout`, `STANDAR GAMBAR KERJA.md`, `hatch_png/` | Mac: `00 Serasa Architect/_serasa_standar_gambar` | `skills/serasa-gambar/sgk` (salinan), skill serasa-gambar |
| Pustaka simbol, pemeriksa, dan lembar contoh gambar kerja | `skills/serasa-gambar/scripts/simbol.py`, `periksa.py`, dan `skills/serasa-gambar/contoh` | serasa-gambar |
| Daftar set gambar Serasa terbaik dan letak filenya | Mac: `00 Serasa Architect/_serasa_standar_gambar/PATOKAN.md` | dibuka sebelum menggambar proyek baru, tidak disalin ke repo |
| Detail baku gambar (pondasi, sloof, kolom, ring, atap) | `skills/serasa-gambar/sgk/script/sgk_aset.rb` | serasa-gambar |
| Template CAD | Mac: `00 Serasa Architect/TEMPLATE CAD 2024 (1).dwt` | edit manual di AutoCAD |
| Template RAB (Google Sheet) | `1zwpn8sGUDQK4_FUd86FiYBzSVwW9y-pygasOf73Kahg`, tab `AHS`, `Serasa Template`, `urutan pekerjaan` | serasa-3drab |
| Katalog Tipe Serasa | `serasa-core/katalog/Tipe.csv`, `Komponen.csv`, `ahs_acuan.json`, `rpc_seed.json` (44 tipe, 65 komponen dari RPC) | sync, RAB, gambar, viewer |
| Master Kode Item Serasa (kode barang dan toko untuk biaya lapangan) | Google Sheet milik nabilazhar19 | laporan biaya konstruksi |
| Cost & Fee Report per proyek (realisasi biaya, nota, sumber dana, progres) | contoh: "Andara House Cost & Fee Report" di Drive Serasa | mode Konstruksi (serapan dan deviasi) |
| Laporan Supervisi per proyek | contoh: "Laporan Supervisi Andara", folder `Supervisi` | mode Konstruksi |
| Konstruksi bahan untuk analisis lingkungan, katalog EPW Indonesia | `skills/serasa-env/data/constructions.json`, `epw_catalog_idn.json` | serasa-env |
| Furnitur dan sanitair | folder `_3dw` tiap proyek, dari 3D Warehouse | model SketchUp |
| Moodboard dan deck konfirmasi spek | skill serasa-moodboard | G1–G3 |
| Panduan prompt render | skill serasa-renderflow | render scene |

## Dokumen acuan
| Dokumen | Letak |
|---|---|
| Sistem Kerja Serasa (gerbang, tier, QA) | https://claude.ai/artifact/5kdsy51kLKWKXYFN3bXd6D, ringkasnya di `gerbang.md` |
| Rencana dan keputusan Serasa OS | https://claude.ai/artifact/GkyQt78Y2emf5vBMk8yqek |
| Prototipe viewport (halaman depan + lima mode) | https://claude.ai/artifact/7CWGAswPf1n1rwDwvJGqLS, sumber `web/src` |
| Pasang serasa.cloud | `cloud/PANDUAN.md` |

## Proyek dan data
- Folder proyek di Drive Serasa: `<kode>_<Nama>` (misalnya `0084_Andara House`). Isi baku: `SKP/`, `DED For Con/` (DWG), `PDF/`, `Supervisi/`, `Update/`, ditambah `_serasa/` dari sync.
- Data Serasa OS per proyek: `_serasa/` (lihat `data-proyek.md`).
- Proyek lama di Mac Nabil: `00 Serasa Architect/` (Bengkulu, JRM, CL, Aluvia, Puri Bintaro, dan lain-lain).

## Layanan
| Layanan | Akun | Isi |
|---|---|---|
| Google Drive Serasa | tim.serasa.architect@gmail.com | semua file proyek; orang kantor login dengan akun ini |
| Cloudflare | nabilazhar19@gmail.com, admin kedua tim.serasa.architect@gmail.com | zone `serasa.cloud` (domain lewat CV Jogjacamp, habis 8 Okt 2027); Worker `serasa-env` (env.serasa.cloud), `outing-serasa`, `serasa-si-ai` (interior.), `serasa-whatsapp-cs`; Serasa OS: `serasa-os` (os. dan klien.) |
| GitHub | nabilazhar19/serasa-skills | semua skill, plugin serasa-core, sumber web, `cloud/` |
| Kredensial | Mac: `00 Serasa Architect/_serasa_keys/` | jangan dibuka |
