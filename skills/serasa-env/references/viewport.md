# Viewport Analisis Lingkungan (v1.0, port 8766)

Server Python pustaka standar (`viewport/server.py`) dengan halaman three.js (`viewport/web/`). Satu server melayani satu proyek. `T open` untuk proyek lain menghentikan server lama lalu menyalakan yang baru. Port 8766 dipakai Viewport Analisis. Port 8765 milik Viewport RAB (skill serasa-3drab), keduanya bisa jalan bersamaan.

## Perintah (`T` = `python3 <SerasaEnv>/viewport/tools.py`)
| Perintah | Fungsi |
|---|---|
| `init --project DIR [--title] [--export] [--lat --lon --north --tz] [--ignore-tags ..]` | buat/ubah `env_project.json` (setelan lama dipertahankan) |
| `prepare --project DIR` | klasifikasi + model analisis; cetak jumlah elemen, level, perlu konfirmasi |
| `open` / `ensure --project DIR` | nyalakan server (+ buka browser untuk `open`) |
| `status --project DIR --message ".." [--stage kerja\|selesai]` | baris status di viewport |
| `elements --project DIR [--need]` | daftar elemen / yang perlu konfirmasi |
| `override --project DIR --eid .. [--cls ..] [--porosity 0.4] [--operable ya\|tidak] [--construction ..] [--reset]` | koreksi elemen |
| `rooms --project DIR` | ruang terdeteksi (perlu viewport dibuka sekali) |
| `room-name --project DIR --id .. --name ..` atau `--map nama.json` | nama ruang |
| `notes` / `note-done --id N [--reply ..]` | catatan pengguna untuk agen |
| `results --project DIR` | ringkasan hasil semua tab |
| `stop`, `check` | hentikan server; cek Python, kunci versi, plugin, server |
| `lock --version X` | **pengembang skill saja** |

Plugin (`SerasaEnv`, lewat eval_ruby): `check`, `tags`, `export(exclude_tags: [], name: nil)`, `prepare`, `viewport`, `stop_viewport`, `install_plugin`, `run_tools([...], wait: true)`. Menu: **Extensions › Serasa Env** (Buka/Hentikan Viewport, Pasang ulang).

## File proyek (`<proyek>/_serasa_env/`)
- `<nama>_model3d.json`, `leaf_meta.json`: ekspor mentah (besar, jangan dibaca ke chat).
- `env_project.json`: judul, ekspor, lokasi, utara, EPW, konstruksi per kelas, `room_names`, `ignore_tags`.
- `env_classes_auto.json`, `env_overrides.json`, `env_elements.json`, `env_model3d.json`: klasifikasi & model analisis.
- `env_comments.json`: catatan. `env_status.json`: status. `epw/`: file iklim. `results/*.json`: ringkasan tiap tab (`rooms`, `sun`, `surface`, `thermal`, `thermal_iter` (bila iterasi disimpan), `daylight`, `wind`, `energy`).

## Tampilan (dikunci)
- Panel kiri: langkah **1 Siapkan** (elemen, konstruksi, lokasi & iklim) → **2 Analisis** (6 tab). Tiap tab berisi kalimat kesimpulan, kartu angka, pilihan skenario, Pengaturan lanjutan, Temuan & rekomendasi, Laporan lengkap, Metode & batasan.
- Panel kanan: 3D / 3D + Denah / Denah / Potongan / Peta, pilihan lantai, PNG, Material/Transparan, Bayangan, Angka (nomor/nama/mati), Potong atap, Potong A–A, Reset, Kontrol. Bilah waktu (hari desain/21 Mar–Des, jam, ▶ animasi) di bawah.
- Kontrol 3D: seret = putar di titik yang diklik; klik kanan/Shift+seret = geser; scroll/cubit = zoom ke kursor; klik ganda = fokus. Garis A–A di denah: seret tengah = pindah, ujung = putar, panah = balik arah.
- Kursor di ruang menampilkan nama ruang + nilai analisis. Potongan memakai poché hitam.
- Peringatan "⚠ versi tidak resmi" muncul bila file terkunci berubah → `T check`, lalu pasang ulang.

## Pengembang skill
Ubah di repo `skills/serasa-env/`, uji di proyek contoh, validasi JS (modul ES) dan Python, lalu `python3 viewport/tools.py lock --version <x.y>` dan naikkan `VERSION` di `scripts/skp_env.rb`, `scripts/setup.py`, dan `viewport/server.py`.
