# AGENTS.md — repo serasa-skills

Berlaku untuk semua agen (Claude, Codex, ChatGPT). Mulai dari `skills/serasa-os/SKILL.md`, lalu baca
`skills/serasa-os/references/aturan.md` (aturan tetap Nabil), `pelajaran.md` (hal yang pernah salah), dan
`logika-konstruksi.md` (syarat supaya yang dimodel, dihitung, dan digambar bisa dibangun) sebelum bekerja.
Pengetahuan proyek ada di file, bukan di memori akun AI mana pun: kartu dan data proyek di `_serasa/` (Drive Serasa),
aturan dan aset di repo ini. Apa pun yang baru dipelajari dan berlaku umum ditulis ke `pelajaran.md` atau `aturan.md`
(aturan hanya atas keputusan Nabil), supaya agen berikutnya tahu.

Folder lain di repo:
- `serasa-core/` satu-satunya plugin SketchUp (sync, kode tipe, QA; memuat RAB, Env, Archviz, dan menyalakan MCP) dan katalog tipe
- `web/` sumber viewport Serasa OS (halaman depan dan lima mode)
- `cloud/` Worker serasa.cloud: os.serasa.cloud untuk tim, klien.serasa.cloud untuk link klien. Pasang hanya dengan izin, ikuti `cloud/PANDUAN.md`

Setiap skill punya `SKILL.md` dan `AGENTS.md` sendiri di `skills/<nama>/`. Baca yang sesuai tugas:
- Membuka, menilai, atau melanjutkan proyek → `skills/serasa-os/` (baca ini dulu kalau tugasnya menyentuh lebih dari satu modul)
- Gambar kerja → `skills/serasa-gambar/`. Baca `references/cara-gambar.md` dan lihat `contoh/lembar/` dulu. Lembar yang belum
  lulus `scripts/periksa.py` tidak dikirim, dan irisan model tidak pernah langsung jadi gambar
- RAB dari SketchUp → `skills/serasa-3drab/`
- Analisis lingkungan bangunan dari SketchUp → `skills/serasa-env/` (aturan ringkas: `skills/serasa-env/AGENTS.md`)
- Skematik struktur → `skills/serasa-strfast/`
- Render scene SketchUp di Google Flow → `skills/serasa-renderflow/`

## serasa-3drab (berlaku untuk Codex, Claude, dan agen lain)

Skill ini membuat RAB Serasa dari SketchUp + denah ke Google Sheets dengan Viewport RAB lokal. Baca `SKILL.md` dulu.

Aturan keras (ringkas; lengkapnya di SKILL.md):
1. Jangan mengubah file skill atau salinan terpasangnya (`viewport/`, `scripts/build_rab.py`, `scripts/skp_extract.rb`,
   `scripts/setup.py`, folder `SerasaRAB`, Plugins SketchUp). Bug/fitur kurang → laporkan sebagai usulan, jangan tambal.
2. Take-off hanya lewat fungsi `SerasaRAB`; tidak menulis script ekstraksi sendiri, tidak dump geometri, tidak membuat venv.
3. File kerja hanya di `<proyek>/_serasa_tools/work/`; tidak membuat folder `output`.
4. Viewport sejak awal: `tools.py init` + `open`, `status` tiap langkah, `bind` di akhir. `tools.py check` harus OK.
5. Sheet hanya berubah lewat Push (`build_rab.py --prepare patch`) kecuali diminta.
6. Analisa non-AHS rinci sesuai `references/analisa.md`.

Pengembang skill (bukan agen yang sedang membuat RAB): ubah di repo, uji (`python3 scripts/test_builder.py`), lalu
`python3 viewport/tools.py lock --version <x.y>`.
