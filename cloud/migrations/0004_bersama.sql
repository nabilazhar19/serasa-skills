-- Catatan bertitik, log perubahan, tanda sudah dibaca, dan gambar kartu proyek.
-- Semuanya menambah kolom atau tabel; tidak ada data lama yang diubah atau dihapus.

-- status catatan: masuk (dari lapangan, belum disaring PA) > baru (siap dikerjakan) > ai (sudah dikerjakan AI) > tutup (ditutup orang)
ALTER TABLE catatan ADD COLUMN jenis TEXT NOT NULL DEFAULT 'revisi'; -- revisi, tanya, info
ALTER TABLE catatan ADD COLUMN titik TEXT;                             -- JSON [x, y, z] cm, koordinat model
ALTER TABLE catatan ADD COLUMN foto TEXT;                              -- nama berkas di R2: proyek/<id>/foto/<nama>
ALTER TABLE catatan ADD COLUMN asal TEXT NOT NULL DEFAULT 'kantor';    -- kantor, lapangan
ALTER TABLE catatan ADD COLUMN tautan TEXT;                            -- link lapangan yang dipakai menulis
ALTER TABLE catatan ADD COLUMN hasil TEXT;                             -- apa yang sudah dikerjakan
ALTER TABLE catatan ADD COLUMN pengerja TEXT;
ALTER TABLE catatan ADD COLUMN penutup TEXT;

-- Log perubahan desain. Terisi sendiri tiap terbit. Lapangan cuma melihat yang sah = 1.
CREATE TABLE perubahan (
	id INTEGER PRIMARY KEY AUTOINCREMENT,
	proyek_id TEXT NOT NULL REFERENCES proyek(id),
	rilis TEXT,
	gedung TEXT,
	jenis TEXT NOT NULL,              -- awal, tambah, hapus, geser, ganti, catatan
	tahap INTEGER,                    -- 1 sampai 7
	judul TEXT NOT NULL,
	alasan TEXT,
	elemen TEXT,                      -- JSON [{k, n, dulu, kini}], paling banyak 60
	titik TEXT,                       -- JSON [x, y, z] cm
	wajib INTEGER NOT NULL DEFAULT 0, -- wajib dibaca lapangan
	sah INTEGER NOT NULL DEFAULT 0,
	pengesah TEXT,
	waktu_sah TEXT,
	oleh TEXT,
	dibuat TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX perubahan_proyek ON perubahan (proyek_id, sah, id);

CREATE TABLE dibaca (
	perubahan_id INTEGER NOT NULL REFERENCES perubahan(id),
	nama TEXT NOT NULL,
	tautan TEXT NOT NULL DEFAULT '',
	waktu TEXT NOT NULL DEFAULT (datetime('now')),
	PRIMARY KEY (perubahan_id, nama, tautan)
);

-- Gambar kartu proyek: otomatis dari 3D, atau pilihan orang. Pilihan orang tidak ditimpa yang otomatis.
ALTER TABLE proyek ADD COLUMN foto_otomatis TEXT;
ALTER TABLE proyek ADD COLUMN foto_rilis TEXT;   -- rilis yang jadi sumber gambar otomatis
ALTER TABLE proyek ADD COLUMN foto_pilihan TEXT;
