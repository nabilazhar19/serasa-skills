-- Viewport di os.serasa.cloud: konfigurasi proyek, ringkasan halaman depan, dan token terbit.
ALTER TABLE proyek ADD COLUMN cfg TEXT;        -- JSON: as, ruang, iris, L0, bangunan, berkas, ukuran (dipakai viewport)
ALTER TABLE proyek ADD COLUMN ringkas TEXT;    -- JSON: jenis, ket, siap tiap modul, angka RAB (dipakai halaman depan)

CREATE TABLE token (
	id TEXT PRIMARY KEY,
	nama TEXT NOT NULL,
	hash TEXT NOT NULL UNIQUE,
	dibuat TEXT NOT NULL DEFAULT (datetime('now')),
	dibuat_oleh TEXT,
	dipakai TEXT,
	dicabut TEXT
);
