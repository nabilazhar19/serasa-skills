# Gerbang, tier, dan QA

Ringkasan operasional dokumen Sistem Kerja Serasa (https://claude.ai/artifact/5kdsy51kLKWKXYFN3bXd6D), supaya skill ini lengkap tanpa skill lain. Kalau dokumen itu berubah, ikuti yang terbaru dan perbarui file ini.

## Tier (tentukan di G0, konfirmasi ke pengguna; boleh naik di tengah jalan)
- **S**: 1 lantai, bentang ≤4 m, tanpa split level, void, basement, kantilever.
- **M**: 2 lantai, atau 1 lantai bentang 4–6 m; tanpa split level dan basement.
- **L**: ≥3 lantai, atau ada split level, void 2 lantai, basement, lahan miring, bentang >6 m, kantilever >1,5 m.

| | S | M | L |
|---|---|---|---|
| File | 1 SKP | ARS + STR | GRID, ARS, STR, MEP, SITE (digabung lewat referensi) |
| Gerbang | G0, G2, G3, G4 | G0–G4 | G0–G4 + register revisi sejak G2 |
| Struktur | praktis, spek di atribut | dimensi awal SNI | model analitik ke ETABS/SAP, hasil diimpor balik |

## Gerbang
Urutan kerja perencanaan mengikuti 7 tahap di `tahapan.md`. Gerbang di bawah dipakai untuk isi model dan kesepakatan dengan klien. RAB final paling akhir; perkiraan sebelum itu hanya kalau diminta.

| Gerbang | Model | Struktur | RAB | Lolos bila |
|---|---|---|---|---|
| G0 Brief | – | – | target total | target biaya, tier, level spek dikunci; klien setuju program; penanggung jawab tercatat |
| G1 Konsep | LOD 100, massa/opsi | pilih sistem | – | KDB/KLB/GSB lolos; klien pilih opsi |
| G2 Skematik | LOD 200, denah per level, grid dan level dikunci | grid + dimensi awal | – | program ruang, tangga, headroom lolos (tahap 1) |
| G3 Pengembangan | LOD 300, semua elemen berkode tipe | final + tulangan | – | tahap 2–4 lulus; klien setuju spek |
| G4 DED | LOD 350, detail | BBS | RAB AHS penuh, BQ tender | tahap 5–7 lulus; RAB ≤ target; klien setuju RAB |
| K Konstruksi | as-built mengikuti revisi | – | realisasi vs anggaran | tahap dicentang, deviasi progres dan biaya dilaporkan |

Gerbang dinilai dari kelengkapan data, bukan urutan kerja. Proyek yang masuk di tengah tidak mengulang dari awal: bahan yang ada diaudit, tahap yang kelewat disebut, dan data yang kosong diminta sekali.

## G0: mulai proyek
1. Brief: klien, lokasi, program ruang (nama, luas target, level), KRK (KDB, KLB, GSB, KDH, tinggi maks; tandai "asumsi" bila belum ada), target biaya, level spek, penanggung jawab.
2. Folder proyek di Drive Serasa: `<kode>_<NAMA>/`. Proyek lama tidak dipindah kecuali diminta.
3. SKP: grup wadah per level (tag `L+<cm>`), elemen bertag disiplin (`ARS-*`, `STR-*`, `MEP-*`, `SITE`, `GRID`, `ANOT`); scene `R-` preview, `QA-` cek (`GK-` cuma buat jalur gambar lama); satuan cm; geo-location diisi.
4. `audit_masuk.py`, lalu kartu proyek.

## Data dan kode
- Atribut `serasa` di setiap elemen yang dihitung: `kode` (kunci utama), `tipe`, `level`, `disiplin`, `ruang`, `lod`, `rev`, `fase`.
- Tipe `<kategori>-<singkatan>` (W-HB10, F-KR60), elemen `<tipe>-<level>-<grid>` (K1-L300-A3), level `L+<cm>`. Kalau proyek sudah punya format lain, ikuti yang ada.
- Tipe atau harga baru masuk Katalog Tipe di akhir G3, lengkap dengan sumber dan tanggal cek.

## Siklus revisi
1. Catat permintaan revisi; kerjakan per batch saat pengguna bilang "jalan".
2. Kerjakan di SKP, simpan, sync, QA gerbang aktif. Perbaiki temuan QA sebelum lapor.
3. Lapor maksimal 8 baris.
4. Setelah G3: revisi bernomor (R-001 dst.), tandai baris RAB dan lembar DED yang terdampak, buat ulang hanya bagian itu.

## QA wajib
- **G2:** ruang berkode, luas ±5% dari target; tangga 2R+T 60–65 cm, riser ≤18 cm, headroom ≥2,0 m.
- **G3:** 0 elemen tanpa kode/tipe; 0 bentrok antar-solid; 0 batang rangka ngambang; furnitur/sanitair hanya dari `_3dw`; builder RAB error=0 dan harga0=0; harga katalog >6 bulan ditandai; selisih besi BBS vs RAB ≤2%; pipa MEP utama ada dan tidak menembus balok tanpa selongsong.
- **G4:** pemeriksa logika konstruksi tidak punya temuan; semua lembar lulus tiga pintu `periksa.py` (aturan mesin, dua nilai dari penilai lain, checklist) dan `periksa_gambar.json` cocok dengan model terakhir; jadwal kusen = jumlah bukaan di model; berat BBS dan besi di RAB beda paling banyak 2%; revisi tercatat di kop.
- **Sebelum konstruksi (rilis konstruksi):** model, DED, dan RAB saling cocok: jumlah bukaan, spesifikasi teks lembar vs RAB, volume utama model vs RAB (selisih ≤2% atau dicatat), sistem MEP di model vs denah MEP.
