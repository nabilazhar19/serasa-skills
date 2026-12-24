# serasa-env — Viewport Analisis Lingkungan (SKP → analisis bioklimatik)

Skill agen AI untuk analisis lingkungan bangunan format PT Serasa Rancang Indonesia dari model SketchUp: sun study, suhu permukaan, suhu operative per ruang, daylight, angin & ventilasi, energi (OTTV/RTTV). Formatnya mengikuti standar Agent Skills (`SKILL.md` + `scripts/` + `references/`), bisa dipakai Claude, Codex, ChatGPT, atau agen lain. Berjalan di Mac & Windows.

## Isi
- `SKILL.md`: alur kerja & aturan (mulai dari sini).
- `scripts/skp_env.rb`: plugin SketchUp `SerasaEnv` v1.0 (cek, daftar Tag, ekspor, menu Extensions › Serasa Env).
- `scripts/setup.py` (+ `setup.command` Mac, `setup.bat` Windows): pemasang. Plugin ke semua versi SketchUp, viewport ke folder bersama, tanpa library tambahan.
- `scripts/classify.py`, `scripts/build_env_model.py`: klasifikasi elemen & model analisis.
- `viewport/`: server lokal + halaman (`viewport/tools.py` untuk agen apa pun).
- `data/`: library konstruksi, katalog 130 stasiun EPW Indonesia.
- `references/`: metode, klasifikasi, viewport, laporan, troubleshooting.
- `LOCK.json`: kunci versi resmi.

## Instalasi
`npx skills add nabilazhar19/serasa-skills --skill serasa-env -g` (lihat README repo). Atau salin folder ini ke `~/.claude/skills/serasa-env/` (Claude) / `~/.agents/skills/serasa-env/` (Codex). Untuk agen lain: berikan `SKILL.md` sebagai instruksi dan sediakan folder ini.

## Kebutuhan
- SketchUp dengan MCP yang bisa `eval_ruby` (mis. sketchup-mcp2). Sebagian varian MCP butuh token yang diisi pengguna di konfigurasi MCP.
- Python 3.8+ (pustaka standar saja). Bila belum ada: `setup.command` / `setup.bat`.
- Browser modern (WebGL2). Internet hanya untuk peta satelit dan unduh EPW.

## Setelah install (sekali per komputer)
Otomatis saat skill pertama dipakai: agen menjalankan `SerasaEnv.install_plugin`. Manual: klik dua kali `setup.command` (Mac) atau `setup.bat` (Windows), lalu restart SketchUp. Hasilnya menu **Extensions › Serasa Env › Buka Viewport Analisis**.

Folder bersama: `~/Library/Application Support/SerasaEnv` (Mac), `%APPDATA%\SerasaEnv` (Windows).
