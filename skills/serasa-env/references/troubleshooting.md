# Troubleshooting

| Gejala | Penyebab / tindakan |
|---|---|
| MCP SketchUp menolak (token/unauthorized) | token diatur pengguna di konfigurasi MCP. Minta pengguna mengisinya; jangan minta token di chat |
| `SerasaEnv` tidak dikenal | `load "<skill>/scripts/skp_env.rb"; SerasaEnv.install_plugin` |
| `Python 3 belum ada` | Mac: klik dua kali `setup.command` (menawarkan Command Line Tools). Windows: `setup.bat` (winget Python 3.12). Lalu `install_plugin` lagi |
| `kunci versi resmi: BERUBAH` / "⚠ versi tidak resmi" | file skill terpasang diubah → `SerasaEnv.install_plugin` (setup mengembalikan file resmi, file asing diberi akhiran `.tidak-resmi`) |
| `simpan model dulu` | model belum punya path → minta pengguna menyimpan .skp di folder proyek |
| Judul SKP / folder tidak sesuai proyek | berhenti, minta model yang benar dibuka (langkah 1) |
| `prepare`: `belum ada ekspor` | jalankan `SerasaEnv.export` dulu |
| Ekspor lama dipakai setelah file SKP diganti nama | `T init --project DIR --export <nama baru>_model3d.json` lalu `prepare` |
| Level FFL aneh / elemen terlalu banyak | Tag struktur skematik/massa studi ikut → `export(exclude_tags: [...])` |
| Ruang denah tidak terdeteksi / tergabung | pintu/bukaan tanpa dinding di model, daun pintu berkelas salah, partisi berkelas `abaikan`. Koreksi kelas (`T override`), bukan model |
| `rooms`: daftar ruang belum ada | buka viewport sekali (deteksi ruang di browser), lalu ulangi |
| Operative/Permukaan: `EPW belum dipilih` | Siapkan › Lokasi & iklim → pilih/unduh EPW |
| Angin: kecepatan dalam ≈ 0 | site diapit (dinding batas/tetangga) atau jendela tidak bisa dibuka. Cek `operable`, sebutkan di laporan |
| Port 8766 dipakai program lain | `T stop`. Bila bukan serasa-env, tutup program itu (v1.0 port tetap) |
| Halaman kosong / tidak berubah | muat ulang halaman. `T check`. Lihat `viewport/server.log` di folder bersama |
| Windows: setup.bat belum teruji luas | jalankan `py -3 scripts\setup.py` manual, laporkan pesan error |
