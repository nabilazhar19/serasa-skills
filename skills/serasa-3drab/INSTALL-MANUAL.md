# serasa-3drab — skill RAB format Serasa (SKP + denah → Google Sheet)

Skill agent AI untuk membuat RAB format PT Serasa Rancang Indonesia dari model SketchUp dan gambar denah.
Format mengikuti standar Agent Skills (`SKILL.md` + `scripts/` + `references/`), bisa dipakai Claude, Codex, atau agent lain.

## Isi
- `SKILL.md` — alur kerja & aturan (mulai dari sini)
- `scripts/skp_extract.rb` — plugin SketchUp v2.4: take-off (`SerasaRAB.takeoff`), ekspor 3D, menu Extensions › Serasa RAB
- `scripts/setup.py` (+ `setup.bat` Windows, `setup.command` Mac) — pemasang sekali klik: plugin ke semua versi SketchUp, viewport, library Python
- `viewport/` — Viewport RAB lokal (`viewport/tools.py` untuk agen apa pun); lihat `references/viewport.md`
- `scripts/frs.py` — [pemeriksaan FRS](references/frs.md) untuk sumur, datum, daya, akses fungsional dan rincian beton
- `scripts/build_rab.py` — membangun & menulis sheet dari input JSON; `--push` via service account (mode `--prepare template` / `clone:<tab>`), atau file siap kirim untuk connector
- `references/` — metode take-off, pemetaan pekerjaan → AHS live, rekonsiliasi volume, revisi bertahap, format input, format & jebakan Google Sheets
- `examples/mini_input.json` — contoh ringkas format template Nov 2026 (baca ini dulu)
- `examples/ruko_bkl2_input.json` — contoh struktur input lengkap; hitung ulang ukuran dan harga untuk proyek aktif
- `examples/legacy/`, `scripts/legacy/` — format lama (MASTER AHS), hanya untuk file lama

## Instalasi

Untuk impor portal, pasang [serasa-strfast 2.0](https://github.com/timserasaarchitect-code/serasa-skills/tree/serasa-strfast-2.0/skills/serasa-strfast) sebagai skill pendamping. Periksa keberadaan `scripts/placement.rb` dan `scripts/os_bridge.rb`. Versi StrFast lama belum menghasilkan daftar `placement`. Uji 3D RAB dari direktori skill dengan `python3 -m unittest discover -s scripts` dan `python3 viewport/tools.py check`.

**Claude Code / Claude (desktop)**: salin folder ke `~/.claude/skills/serasa-3drab/` (personal) atau `<repo>/.claude/skills/serasa-3drab/` (per proyek).

**Codex (CLI/IDE)**: salin folder ke `~/.codex/skills/serasa-3drab/` (atau `.codex/skills/` di repo). Codex membaca `SKILL.md` yang sama. Jika versi Codex belum mendukung skills, tambahkan ke `AGENTS.md`:
```
Untuk membuat RAB format Serasa, ikuti ~/.codex/skills/serasa-3drab/SKILL.md
```

**Agent lain**: berikan isi `SKILL.md` sebagai instruksi sistem dan sediakan folder ini di workspace.

## Kebutuhan
- Akses SketchUp: MCP SketchUp (eval_ruby + screenshot) atau user menjalankan Ruby Console.
- Akses Google Sheets/Drive ke template `1zwpn8sGUDQK4_FUd86FiYBzSVwW9y-pygasOf73Kahg` (minimal view + bisa membuat salinan).
- Python 3.8+ (dipasang `setup.bat` di Windows bila belum ada). Library Google dipasang `setup.py`; `pymupdf` opsional untuk membaca PDF denah.

## Setelah install (sekali per komputer)
1. Otomatis — saat skill pertama kali dipakai, agen menjalankan `SerasaRAB.install_plugin` (Mac & Windows, semua versi SketchUp, plus viewport & library Python).
   Manual: klik dua kali `setup.command` (Mac) atau `setup.bat` (Windows; memasang Python lewat winget bila belum ada), lalu restart SketchUp.
   Hasil: menu **Extensions › Serasa RAB › Buka Viewport RAB**, dan viewport menyala sendiri saat model proyek dibuka.
2. Service account Google (agar data RAB tidak lewat chat): lihat `references/sheet-format.md` bagian "Service account".

## Uji cepat
```
python3 scripts/build_rab.py examples/mini_input.json --ahs <ekspor tab AHS (.csv/.json)> --out out
```
