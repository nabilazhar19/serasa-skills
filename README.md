# Serasa Agent Skills

Kumpulan skill agent AI internal PT Serasa Rancang Indonesia.

| Skill | Fungsi |
|---|---|
| `serasa-3drab` | Buat, lanjutkan, dan koreksi RAB dari SketchUp + denah ke Google Sheets; AHS live, Audit volume, penanda estimasi, perlindungan input manual, dan Viewport RAB 3D lokal |
| `serasa-strfast` | Skematik struktur dari desain SketchUp/denah: as, kolom, balok, atap, koordinasi ke RAB |
| `serasa-core` (folder `serasa-core/`, bukan skill) | Plugin SketchUp "Serasa" v0.1: atribut kode tipe, `Serasa.sync` (project.json, RAB, BBS, snapshot dashboard), `Serasa.q`, `Serasa.qa`. Lihat `serasa-core/README.md` |
| `serasa-renderflow` | Render fotorealistik scene SketchUp di Google Flow (Nano Banana) dengan prompt blueprint Serasa; hasil 2K rapi di folder `render/` proyek. Claude & ChatGPT, Mac & Windows |
| `serasa-env` | Analisis lingkungan bangunan dari SketchUp: sun study, suhu permukaan, suhu operative per ruang, daylight, angin & ventilasi, energi (OTTV/RTTV) di Viewport Analisis Lingkungan lokal (port 8766) |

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

## Menambah skill baru
Buat folder `skills/<nama-skill>/` berisi `SKILL.md` (frontmatter `name` + `description`), lalu commit & push.
