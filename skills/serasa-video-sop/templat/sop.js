// Data satu video SOP. Semua angka berukuran lewat kamus: '{nama:argumen}'. Periksa: node alat/cek-sop.mjs "<folder ini>"
globalThis.SOPD = {
  kode: 'BSI-00', judul: 'Judul SOP', keluarga: ['kolom'],   // berkas di resep/ yang dipakai
  ukuran: { sisi: 0.30, dU: 0.016, dS: 0.010, mutu: 250, Ho: 3.0 },   // yang tidak ditulis diambil dari batas SNI
  bab: ['Bab satu', 'Bab dua'],
  dasar: [],          // fakta yang dipakai tapi angkanya tidak tampil, contoh 'sambungKolom'
  sumber: 'SOP SERASA, tab UPDATE SOP STRUKTUR, bagian ...',
  shot: [
    { resep: 'kolom.salah', suara: 'Dua kalimat pendek.', label: { baris: [['Baris satu.'], ['Baris dua.', 'merah']] }, penting: true },
    { resep: 'sengkang.kait', bab: 1, judul: 'Apa yang dikerjain', alasan: 'Kenapa harus begitu.', suara: 'Kenapa harus begitu.', label: { sudut: '135°', ekor: '{ekorKait:10}' }, penting: true },
    // peta: [0,1,2,2,2,3] kalau angka di layar ditulis beda dengan yang diucapkan
    // kam, f, mulai, lama: cuma kalau perlu beda dari resepnya
    { resep: 'kolom.rekap', suara: 'Inget ya. ...', label: { baris: [['Poin satu', 2], ['Poin dua', 5], ['Poin tiga', 8]], penutup: 'Simpan, kirim ke mandor kamu.' } },
  ],
};
