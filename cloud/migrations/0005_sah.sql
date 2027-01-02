-- Link lapangan cuma menampilkan rilis viewport terakhir yang disahkan orang. Tim tetap melihat rilis terbaru.
-- Tidak ada data lama yang diubah: semua rilis lama mulai sebagai belum disahkan.
ALTER TABLE rilis ADD COLUMN sah INTEGER NOT NULL DEFAULT 0;
ALTER TABLE rilis ADD COLUMN pengesah TEXT;
ALTER TABLE rilis ADD COLUMN waktu_sah TEXT;
ALTER TABLE rilis ADD COLUMN cfg TEXT;       -- salinan proyek.cfg waktu rilis ini terbit
ALTER TABLE rilis ADD COLUMN ringkas TEXT;   -- salinan proyek.ringkas waktu rilis ini terbit
-- rilis yang sedang aktif memakai pengaturan proyek yang sekarang, jadi bisa langsung disahkan
UPDATE rilis SET
	cfg = (SELECT cfg FROM proyek WHERE proyek.id = rilis.proyek_id),
	ringkas = (SELECT ringkas FROM proyek WHERE proyek.id = rilis.proyek_id)
WHERE modul = 'viewport' AND aktif = 1;
