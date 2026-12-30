# Alur kerja dari awal sampai serah terima

Siapa mengerjakan apa, di alat mana, dan apa yang keluar di tiap tahap. Satu data proyek (`_serasa/` di Drive Serasa) dipakai semua tahap, jadi tidak ada angka yang diketik ulang.

## Pemeran dan alat
| Pemeran | Alat utama | Yang dipegang |
|---|---|---|
| Arsitek (penanggung jawab desain) | SketchUp + extension Serasa, Claude/Codex dengan skill ini | model ARS, keputusan desain, rilis ke klien |
| Struktur | SketchUp (SKP STR untuk tier M/L), mode Struktur | elemen STR, audit, BBS |
| Estimator | mode RAB, Google Sheet RAB | harga, koreksi volume, rekap |
| Drafter | LayOut + SGK, serasa-gambar | lembar DED, editan di layer MANUAL |
| Site manager / pengawas | os.serasa.cloud di HP (mode Konstruksi) | centang tahap, catatan lapangan, foto |
| Klien | link rahasia klien.serasa.cloud | melihat analisis lingkungan |
| AI | skill serasa-os dan modulnya | membaca kartu, menjalankan modul, QA, laporan |

## Alur utama
Bagian perencanaan (G1 sampai G4) berjalan menurut 7 tahap di `tahapan.md`: arsitektur (analisis lingkungan opsional sesudahnya), struktur, MEP, bentrok, gambar kerja, finalisasi, RAB. Contoh titik mulai yang beda ada di `studi-kasus.md`.

| Tahap | Dikerjakan | Keluar | Lanjut kalau |
|---|---|---|---|
| Masuk | `audit_masuk.py` menilai folder; kartu dibuat; AI menanyakan yang kosong (penanggung jawab, target biaya, KRK) | `kartu.json`, daftar pertanyaan | penanggung jawab dan target terisi |
| G0 Brief | program ruang, KRK, target, tier | brief di kartu | klien setuju program |
| G1 Konsep | massa di SKP, cek KDB/KLB/GSB, pilih sistem struktur, Env awal (matahari, angin) | opsi | klien pilih opsi |
| G2 Skematik | denah per level, as dan level dikunci, elemen diberi tipe sejak awal; sync | Env per ruang, denah | tahap 1 lulus |
| G3 Pengembangan | struktur cara RPC (pondasi sampai rangka atap), tulangan dihitung `tulangan.cjs`, MEP dimodel, cek bentrok semua disiplin, pemeriksa logika konstruksi sampai bersih | `project.json` lengkap, `tulangan.json`, bentrok 0 | tahap 2–4 lulus, klien setuju spek |
| G4 DED | serasa-gambar menggambar tiap disiplin bareng dari data yang sama, dinilai sesi lain, dan tampil di satu halaman progres; drafter merapikan di layer MANUAL; model dan spek dikunci; RAB AHS penuh paling akhir | PDF DED, BBS, RAB klien, BQ | tahap 5–7 lulus, klien setuju RAB |
| Rilis konstruksi | model, DED, dan RAB dicocokkan satu sama lain; selisih diputuskan penanggung jawab | rilis "Untuk konstruksi" di serasa.cloud | 0 selisih terbuka |
| Konstruksi | site manager membuka mode Konstruksi di HP: tahap, gambar per tahap, letak dari as dan peil, cek yang harus terpasang sebelum dicor; biaya dan supervisi disambungkan | progres, deviasi biaya, catatan lapangan | semua tahap dicentang |
| Revisi lapangan | revisi bernomor R-001 di SKP, sync, hanya lembar dan baris RAB terdampak yang diperbarui | rilis baru, riwayat revisi | disetujui penanggung jawab |
| Serah terima | as-built dari model terakhir, arsip rilis | PDF as-built, data proyek beku | – |

## Satu putaran kerja (berlaku di semua tahap)
1. Buka proyek dari kartu (`tanya.py`).
2. Ubah di SKP atau di modul; elemen baru langsung bertipe.
3. `Serasa.sync` → paket viewport → kartu.
4. Lihat hasil di os.serasa.cloud; catatan ditulis di elemen atau baris RAB.
5. Kalau sudah disetujui, rilis. Klien hanya melihat rilis Env lewat link-nya.

## Kasus lain
| Kasus | Langkah pertama | Catatan |
|---|---|---|
| **Mau atau sedang dibangun, semua dokumen sudah ada** (pilot v0: Andara House) | audit → beri kode tipe di SKP Full+STR+MEP → sync → cocokkan model vs RAB vs DED → putuskan selisih → rilis konstruksi → mode Konstruksi | rinciannya di bawah |
| Desain jadi, butuh RAB saja | beri kode tipe → sync → RAB. Struktur yang belum dimodel ditandai estimasi per m² | total dilaporkan dengan dan tanpa bagian estimasi |
| Desain jadi, lanjut struktur | as dan level dari denah, kolom di titik tertutup dinding, balok ikut bentang | bentrok struktur vs bukaan dicek sebelum DED |
| Cuma DWG atau PDF | layer DWG dipetakan per proyek; model SKP sederhana berkode dibangun dari denah dan potongan | RAB dari gambar saja ditandai estimasi |
| Cuma analisis lingkungan untuk klien | serasa-env, rilis Env, buat link klien | link bisa dicabut kapan saja |
| Renovasi | atribut `fase`: baru, eksisting, bongkar | bongkaran dihitung terpisah |
| Proyek dibuka orang lain di tengah jalan | baca kartu dan `tanya.py bolong`; tidak membaca riwayat chat | keputusan lama ada di kartu |
| Dua orang mengerjakan proyek yang sama | satu SKP per disiplin, sync digabung per kode | lihat `kolaborasi.md` |
| Site manager tanpa laptop | HP: os.serasa.cloud, layar penuh, lapisan dan label | iPhone: buka dari Layar Utama |
| Revisi setelah DED atau saat konstruksi | R-001 dst. | editan LayOut di layer MANUAL tetap ada |
| Klien minta lihat perubahan | rilis Env baru; link lama otomatis menampilkan rilis terbaru | dua rilis terakhir disimpan |

## Masuk saat mau atau sedang dibangun (pilot v0: Andara House 0084)
Kondisi per 18 Des 2026: SKP `ANDR Full+STR+MEP_20261013.skp` (220 MB, struktur dan MEP sudah dimodel), DED DWG di `DED For Con` dan PDF, RAB penuh termasuk fee Rp1.178.191.354, biaya berjalan di "Andara House Cost & Fee Report" (progres 16,78%, serapan 18,32% per 10 Nov), Laporan Supervisi.

1. **Audit masuk.** Daftar file dan versinya, mana yang terbaru (SKP 13 Okt, DED For Con 7–10 Sep, PDF DED 4 Sep). Tanyakan penanggung jawab dan file RAB rinci yang berlaku.
2. **Model jadi data.** Beri kode tipe ke elemen SKP (konfirmasi per grup tipe, mulai yang terluas), MEP diberi `sys` dan `D`. Sync.
3. **Cocokkan tiga sumber.**
   - Model vs RAB: volume per tipe dan per pekerjaan; selisih >2% dicatat.
   - Model vs DED: jumlah dan ukuran kusen (A701) terhadap bukaan di model, finishing lantai dan dinding (A501, A511), titik lampu dan stopkontak (E101), jalur pipa (P101), denah struktur.
   - DED vs RAB: spesifikasi teks di lembar terhadap uraian RAB.
4. **Putuskan selisih.** Tiap selisih punya sumber yang dianggap benar, diputuskan penanggung jawab, lalu sumber yang salah diperbaiki. Sync ulang sampai tidak ada selisih terbuka.
5. **Rilis konstruksi.** Tahap kerja disusun dari elemen (per lantai: rangka beton, dinding, MEP, finishing). Tiap tahap menunjuk lembar DED terkait.
6. **Sambungkan lapangan.** Realisasi Cost & Fee per pekerjaan dan Laporan Supervisi dibaca ke mode Konstruksi: progres per tahap, serapan, deviasi.
7. **Jalan.** Site manager memakai mode Konstruksi di HP; revisi lapangan masuk sebagai R-001 dst.
