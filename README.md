# Serasa Agent Skills

Kumpulan skill agent AI internal PT Serasa Rancang Indonesia.

| Skill | Fungsi |
|---|---|
| `serasa-os` | Pintu masuk semua proyek: menilai folder yang baru masuk, kartu proyek, pertanyaan awal, sambungan antar-modul, dan aturan kerja bareng. Mulai dari sini |
| `serasa-gambar` | Gambar kerja LayOut standar SGK (A3, kop, arsir, ukuran, notasi) dari data proyek dan model SketchUp; editan tangan aman, DWG lewat export LayOut, template dan detail baku bisa diperbarui |
| `serasa-3drab` | Buat, lanjutkan, dan koreksi RAB dari SketchUp + denah ke Google Sheets; AHS live, Audit volume, penanda estimasi, perlindungan input manual, dan Viewport RAB 3D lokal |
| `serasa-strfast` | Skematik struktur dari desain SketchUp/denah: as, kolom, balok, atap, koordinasi ke RAB |
| `web` (folder `web/`, bukan skill) | Viewport Serasa OS: halaman depan semua proyek dan lima mode. Lihat `web/README.md` |
| `serasa-core` (folder `serasa-core/`, bukan skill) | Plugin SketchUp "Serasa" v0.3 (SketchUp 2021 ke atas): atribut kode tipe, `Serasa.sync` (project.json, RAB, BBS, snapshot dashboard), `Serasa.q`, `Serasa.qa`. Lihat `serasa-core/README.md` |
| `serasa-renderflow` | Render fotorealistik scene SketchUp di Google Flow (Nano Banana) dengan prompt blueprint Serasa; hasil 2K rapi di folder `render/` proyek. Claude & ChatGPT, Mac & Windows |
| `serasa-env` | Analisis lingkungan bangunan dari SketchUp: sun study, suhu permukaan, suhu operative per ruang, daylight, angin & ventilasi, energi (OTTV/RTTV) di Viewport Analisis Lingkungan lokal (port 8766) |

```
SketchUp (kode tipe) ── Serasa.sync ──> _serasa/  kartu.json · project.json · viewport/
                                          │
            serasa-os membaca kartu, memanggil modul:
            RAB 3drab · Struktur strfast · Env env · Gambar gambar · Konstruksi viewport
```

## Install (Claude Code, Codex, Cursor, dll.)

Butuh Node.js 18+.

```bash
# global (semua proyek), pilih agent secara interaktif
npx skills add nabilazhar19/serasa-skills -g

# langsung ke Claude Code + Codex tanpa pertanyaan
npx skills add nabilazhar19/serasa-skills --skill serasa-3drab -g -a claude-code -a codex -y
npx skills add nabilazhar19/serasa-skills --skill serasa-env -g -a claude-code -a codex -y
```

Lokasi hasil install:
- Claude Code: `~/.claude/skills/<skill>/`
- Codex: `~/.agents/skills/<skill>/` (lokasi standar Agent Skills yang dibaca Codex)

Update ke versi terbaru: jalankan ulang perintah `npx skills add` yang sama.

Cek isi repo tanpa install: `npx skills add nabilazhar19/serasa-skills --list`

## Kebutuhan saat dipakai
- Akses SketchUp lewat MCP (eval_ruby + screenshot) atau Ruby Console.
- Akses Google Sheets/Drive ke Template RAB Serasa (`1zwpn8sGUDQK4_FUd86FiYBzSVwW9y-pygasOf73Kahg`).
- Python 3.8+. Plugin SketchUp (semua versi), Viewport RAB, dan library Python terpasang otomatis saat skill pertama dipakai (`SerasaRAB.install_plugin` → `scripts/setup.py`); `npx skills add` sendiri hanya menyalin file. Manual: klik dua kali `skills/serasa-3drab/setup.command` (Mac) / `setup.bat` (Windows).
- Disarankan: service account Google untuk `--push` (lihat `references/sheet-format.md`).
- `serasa-env`: Python 3.8+ pustaka standar saja (tanpa library tambahan). Plugin `SerasaEnv` dan viewport terpasang otomatis saat skill pertama dipakai (`SerasaEnv.install_plugin` → `scripts/setup.py`); manual: `skills/serasa-env/setup.command` (Mac) / `setup.bat` (Windows). Viewport di `http://localhost:8766` (Viewport RAB tetap 8765).

## Uji
```bash
python3 serasa-core/tests/test_sync.py
ruby serasa-core/tests/test_multimodel.rb serasa-core/plugin/serasa_core.rb
ruby serasa-core/tests/test_mesh.rb serasa-core/plugin/serasa_core.rb
python3 skills/serasa-3drab/scripts/test_builder.py
python3 skills/serasa-3drab/scripts/test_frs.py
pip install -r skills/serasa-gambar/requirements.txt
python3 skills/serasa-os/tests/test_paket.py
python3 skills/serasa-gambar/tests/test_gambar.py
node web/uji/uji_rangka.cjs
```

## Menambah skill baru
Buat folder `skills/<nama-skill>/` berisi `SKILL.md` (frontmatter `name` + `description`), lalu commit & push.
