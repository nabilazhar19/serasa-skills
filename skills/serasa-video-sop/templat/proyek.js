// Dashboard foto gaya satu SOP. Terbitkan sebagai artefak: index.html, proyek.js, dashboard.js, dashboard.css, foto/*.jpg (kemampuan db + ui claims all).
window.PROYEK = {
  id: 'bsi-00', kini: 'FOTO', kode: 'BSI-00', judul: 'Judul SOP', acuan: 'SNI 2847:2019', format: '9:16, 1080 x 1920, 30 fps',
  tahap: [
    { id: 'naskah', nama: 'Naskah', jenis: 'naskah' },
    { id: 'FOTO', nama: 'Foto gaya', jenis: 'gambar', kunci: true, pesan: 'Cek orang, benda, label, dan kameranya. Coret yang salah. Sesudah disetujui langsung render final.', item: [
      // { id: 'f01', nama: 'Pembuka', gambar: 'foto/foto-01.jpg', ket: 'Shot 1', v: 1, selesai: [] },
    ] } ],
  naskah: [ // { w: '0:00', bab: 'Pembuka', gambar: '', layar: '', suara: '' },
  ],
  referensi: { judul: '', url: '', ambil: [], ganti: [] }, cek: [],
};
