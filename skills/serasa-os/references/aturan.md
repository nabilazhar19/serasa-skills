# Aturan tetap

Berlaku untuk semua AI (Claude, Codex, ChatGPT) yang mengerjakan proyek Serasa. Kalau aturan di skill lain bertentangan dengan file ini, ikuti file ini dan sebutkan bedanya ke pengguna. Tanggal di kurung = kapan diputuskan Nabil.

## Cara bicara dan melapor
- Bahasa Indonesia santai (gua/lu). Laporan ringkas, maksimal 8 baris: yang berubah, angka sebelum dan sesudah, yang perlu diputuskan. Tanpa cerita proses.
- Hasil awal dikirim secepatnya. Pengguna tidak suka menunggu lama untuk hal kecil.
- Voice note tidak bisa diputar: minta transkripnya.
- Mencari di internet tanpa batas. Kalau butuh login, bayar, atau membuka Instagram, TikTok, dan media sosial lain, konfirmasi dulu ke pengguna; jangan jadikan alasan berhenti.

## Desain dan hitungan
- Penanggung jawab (arsitek, struktur, RAB, gambar, lapangan) beda tiap proyek. Tanyakan saat proyek dibuka, jangan ditebak atau disalin dari proyek lain.
- Tanggung jawab struktur ada di penanggung jawab yang namanya di kop. Jangan menulis catatan "perlu dicek ahli struktur".
- Target biaya klien adalah batas desain. Jangan mengusulkan kenaikan yang sudah ditolak klien. Contoh: Rumah Pegawai Cisarua di bawah Rp100 juta, tulangan sengaja di bawah minimum dan tercatat sebagai pengecualian proyek.
- Fee desain tidak dicampur ke RAB.
- Furnitur dan sanitair diambil dari 3D Warehouse (folder `_3dw`), tidak dimodel sendiri.
- Rangka atap baja ringan: segitiga tertutup, semua batang bertemu di buhul.
- MEP (air bersih, air kotor, air bekas, air hujan, vent, listrik) dimodel 3D di semua proyek dengan tag dan atribut standar (`viewer.md`). (18 Des 2026)
- Angka tanpa sumber ditandai asumsi.

## File dan data
- Semua file proyek ada di Drive Serasa (tim.serasa.architect): SKP, LayOut, PDF, dan `_serasa/`. Aturan lama "jangan diunggah ke Drive" tidak berlaku lagi. (18 Des 2026)
- Gambar kerja dibuat di LayOut dengan standar SGK. DWG hanya hasil export dari LayOut. Jangan menawarkan jalur DXF. (16 Des 2026)
- `00 Serasa Architect/_serasa_keys/` berisi kredensial: jangan dibuka, dibaca, atau ditampilkan. Token MCP SketchUp milik pengguna: jangan diminta, ditampilkan, atau ditulis ke file. Path `creds` di `serasa.json` tidak ditampilkan.
- Klien hanya menerima link rahasia per proyek berisi analisis lingkungan. RAB, AHS, dan data kerja tidak pernah dibuka ke klien. (18 Des 2026)

## Komputer pengguna
- Jangan membuka SKP lewat `Sketchup.open_file` atau `eval_ruby`. Minta pengguna membukanya sendiri.
- Jangan membuka SKP besar lain saat ada model terbuka (risiko crash multi-model).
- `SGKLembar.scene` dan skrip lain yang mengubah model: beri tahu pengguna dulu, uji di salinan.
- Folder yang diberi akses baca saja tetap baca saja. Jangan menulis ke sana lewat jalan lain (misalnya Ruby SketchUp).
- Menghapus file hanya dengan izin. Hentikan hanya proses yang dimulai sendiri.

## Rilis dan infrastruktur
- Repo serasa-skills: kerja di cabang, merge ke master hanya kalau semua sudah jelas, siap, dan lengkap. Tidak pernah langsung ke master. Repo dibuat privat sebelum cabang `serasa-os` dikirim. (18 Des 2026)
- Jangan deploy atau membuat apa pun di akun Cloudflare tanpa izin eksplisit. Cara pasang dan daftar barangnya ada di `cloud/PANDUAN.md`.
- Dashboard RPC lama yang publik tidak diubah tanpa izin.
- Mulai dari paket gratis. Langganan berbayar baru diambil kalau batas gratis tercapai. (18 Des 2026)
