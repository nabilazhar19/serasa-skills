-- Serasa OS: tabel awal. Satu baris per proyek, rilis per modul, link klien, catatan dan centang tim, log.
CREATE TABLE proyek (
	id TEXT PRIMARY KEY,
	kode TEXT UNIQUE,
	nama TEXT NOT NULL,
	slug TEXT NOT NULL,
	folder_drive TEXT,
	dibuat TEXT NOT NULL DEFAULT (datetime('now')),
	diubah TEXT
);

-- Rilis = paket data yang sudah disetujui untuk ditampilkan. Berkasnya di R2: proyek/<proyek_id>/rilis/<id>/...
CREATE TABLE rilis (
	id TEXT PRIMARY KEY,
	proyek_id TEXT NOT NULL REFERENCES proyek(id),
	modul TEXT NOT NULL,
	label TEXT,
	berkas TEXT NOT NULL,
	ukuran INTEGER NOT NULL DEFAULT 0,
	oleh TEXT,
	aktif INTEGER NOT NULL DEFAULT 0,
	dihapus INTEGER NOT NULL DEFAULT 0,
	dibuat TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX rilis_proyek_modul ON rilis (proyek_id, modul, aktif);

-- Link klien. Token 16 huruf/angka acak (sekitar 95 bit), tidak bisa ditebak. Dicabut = dicabut diisi waktu.
CREATE TABLE tautan (
	token TEXT PRIMARY KEY,
	proyek_id TEXT NOT NULL REFERENCES proyek(id),
	modul TEXT NOT NULL DEFAULT 'env',
	label TEXT,
	dibuat_oleh TEXT,
	dibuat TEXT NOT NULL DEFAULT (datetime('now')),
	kedaluwarsa TEXT,
	dicabut TEXT,
	dilihat INTEGER NOT NULL DEFAULT 0,
	terakhir_dilihat TEXT
);
CREATE INDEX tautan_proyek ON tautan (proyek_id);

-- Catatan dan centang tim. akun = email login (bisa akun bersama), penulis = nama yang dipilih di perangkat.
CREATE TABLE catatan (
	id INTEGER PRIMARY KEY AUTOINCREMENT,
	proyek_id TEXT NOT NULL REFERENCES proyek(id),
	gedung TEXT,
	elemen TEXT,
	baris_rab TEXT,
	isi TEXT NOT NULL,
	penulis TEXT NOT NULL,
	akun TEXT,
	status TEXT NOT NULL DEFAULT 'baru',
	dibuat TEXT NOT NULL DEFAULT (datetime('now')),
	diubah TEXT
);
CREATE INDEX catatan_proyek ON catatan (proyek_id, status);

CREATE TABLE centang (
	proyek_id TEXT NOT NULL REFERENCES proyek(id),
	kunci TEXT NOT NULL,
	nilai INTEGER NOT NULL,
	penulis TEXT,
	akun TEXT,
	diubah TEXT NOT NULL DEFAULT (datetime('now')),
	PRIMARY KEY (proyek_id, kunci)
);

CREATE TABLE log (
	id INTEGER PRIMARY KEY AUTOINCREMENT,
	waktu TEXT NOT NULL DEFAULT (datetime('now')),
	akun TEXT,
	aksi TEXT NOT NULL,
	target TEXT,
	rinci TEXT
);
