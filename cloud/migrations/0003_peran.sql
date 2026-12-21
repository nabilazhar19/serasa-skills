-- Link rahasia per peran, menggantikan login email untuk orang kantor dan lapangan.
-- peran: tim (semua, termasuk harga), lapangan (tanpa harga), klien (env saja).
-- pin_hash: PIN 4-8 angka, disimpan sebagai sidik SHA-256 bergaram token. Kosong = link langsung terbuka.
ALTER TABLE tautan ADD COLUMN peran TEXT NOT NULL DEFAULT 'klien';
ALTER TABLE tautan ADD COLUMN pin_hash TEXT;
ALTER TABLE tautan ADD COLUMN pin_gagal INTEGER NOT NULL DEFAULT 0;
ALTER TABLE tautan ADD COLUMN pin_blokir TEXT;
