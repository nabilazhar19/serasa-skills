// Data uji mesin, bukan video SOP. Semua resep keluarga kolom dipakai sekali.
globalThis.SOPD = {
  kode: 'UJI-KOLOM', judul: 'Uji resep kolom', ukuran: { sisi: 0.30, dU: 0.016, dS: 0.010, mutu: 250, Ho: 3.0 },
  bab: ['Siapin dan rakit', 'Berdirikan', 'Sambungan'],
  dasar: ['sambungKolom', 'selimut'],
  shot: [
    { resep: 'kolom.salah', suara: 'Besinya rapi. Sambungannya salah.', label: { baris: [['Besinya rapi.'], ['Sambungannya salah.', 'merah']] }, penting: true },
    { resep: 'besi.ukur', bab: 1, judul: 'Cek diameternya', alasan: 'Ukur besinya, jangan percaya labelnya doang.', suara: 'Ukur besinya, jangan percaya labelnya doang.', label: { ukuran: '{nominal:16}', sub: 'buat D16' } },
    { resep: 'sengkang.gilir', bab: 1, judul: 'Gilir posisi kaitnya', alasan: 'Kaitnya jangan numpuk di satu sudut.', suara: 'Kaitnya jangan numpuk di satu sudut.' },
    { resep: 'rakit.ikat', bab: 1, judul: 'Ikat tiap pertemuan', alasan: 'Biar sengkangnya gak geser waktu beton dituang.', suara: 'Biar sengkangnya gak geser waktu beton dituang.', label: { jarak: '{sengkangTengah:16}', sub: 'paling renggang' }, penting: true },
    { resep: 'sengkang.kait', bab: 1, judul: 'Kait 135°, masuk ke dalam', alasan: 'Kalau cuma 90°, sengkangnya bisa kebuka waktu gempa.', suara: 'Kalau cuma sembilan puluh derajat, sengkangnya bisa kebuka waktu gempa.', peta: [0, 1, 2, 2, 2, 3, 4, 5, 6, 7], label: { sudut: '135°', ekor: '{ekorKait:10}' }, penting: true },
    { resep: 'kolom.angkat', bab: 2, judul: 'Angkat berdua', alasan: 'Angkatnya dari dua titik, biar gak melendut.', suara: 'Angkatnya dari dua titik, biar gak melendut.', label: { titik1: 'Titik 1', titik2: 'Titik 2' } },
    { resep: 'kolom.tegak', bab: 2, judul: 'Cek tegak dua arah', alasan: 'Miring dikit di bawah, ke atas makin jauh.', suara: 'Miring dikit di bawah, ke atas makin jauh.', label: { dikit: 'Dikit', jauh: 'Makin jauh', tegak: 'Tegak' } },
    { resep: 'kolom.tahu', bab: 2, judul: 'Ganjal pakai tahu beton', alasan: 'Besi yang nempel bekisting gampang karatan.', suara: 'Besi yang nempel bekisting gampang karatan.', label: { selimut: '{selimut:kolom}', sub: 'sampai sengkang' }, penting: true },
    { resep: 'kolom.kurang', suara: 'Lho, besinya kurang panjang.', label: { baris: [['Lho, besinya'], ['kurang panjang.', 'merah']] } },
    { resep: 'kolom.zona-ujung', bab: 3, judul: 'Jangan di ujung', alasan: 'Jangan di seperempat bawah, jangan juga di seperempat atas.', suara: 'Jangan di seperempat bawah, jangan juga di seperempat atas.', label: { bawah: 'Ho/4', atas: 'Ho/4' } },
    { resep: 'kolom.zona-tengah', bab: 3, judul: 'Di tengah, bukan di ujung', alasan: 'Ujung kolom itu yang kerjanya paling berat waktu gempa.', suara: 'Ujung kolom itu yang kerjanya paling berat waktu gempa.', label: { tengah: 'Ho/2', ujung: 'Paling berat' } },
    { resep: 'kolom.tumpuk', bab: 3, judul: 'Tumpuk {lewatan:16,250}', alasan: 'Buat besi D16, beton K-250.', suara: 'Buat besi D enam belas, beton K dua ratus lima puluh, tumpukannya sembilan puluh dua senti.', label: { sub: '{lewatan:16,250|kali}' }, penting: true },
    { resep: 'kolom.rekap', suara: 'Inget ya. Kait seratus tiga puluh lima. Selimut empat senti. Sambung di tengah.', label: { baris: [['Kait 135°', 2], ['Selimut {selimut:kolom}', 7], ['Sambung di tengah', 10]], penutup: 'Simpan, kirim ke mandor kamu.' } },
  ],
};
