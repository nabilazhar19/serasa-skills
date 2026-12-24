# AGENTS.md — serasa-env (berlaku untuk Codex, Claude, ChatGPT, dan agen lain)

Skill ini menjalankan analisis lingkungan bangunan (matahari, suhu permukaan, operative, cahaya, angin, energi) dari model SketchUp di Viewport Analisis Lingkungan lokal (`http://localhost:8766`). Baca `SKILL.md` dulu.

Aturan keras (ringkas; lengkapnya di SKILL.md):
1. Jangan mengubah file skill atau salinan terpasangnya (`viewport/`, `scripts/`, `data/`, `LOCK.json`, folder bersama `SerasaEnv`, Plugins SketchUp). Tampilan viewport dikunci. Bug/fitur kurang → laporkan sebagai usulan, jangan tambal.
2. Model SketchUp tidak diubah (Tag, visibilitas, geometri). Pengecualian lewat `exclude_tags`/`ignore_tags`, koreksi lewat `tools.py override`.
3. Langkah 0 cek MCP SketchUp. Langkah 1 selalu tanya nama proyek, lalu validasi folder proyek dan judul SKP.
4. File hanya di `<proyek>/_serasa_env/`; tanpa venv/library tambahan.
5. Jangan meminta, menampilkan, atau menyimpan token MCP.
6. Ruang tanpa nama = Ruang 1, 2, 3 …; minta denah untuk menamai.

Pengembang skill (bukan agen yang sedang menganalisis): ubah di repo, uji, lalu `python3 viewport/tools.py lock --version <x.y>`.
