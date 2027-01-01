// Kamus SNI. Satu-satunya sumber angka yang boleh tampil di layar dan diucapkan.
// Isinya angka, rumus, dan nomor pasal dengan kata-kata sendiri. Teks atau PDF SNI tidak disalin ke sini.
// baca: edisi yang naskahnya sudah dibuka. p13: pasal di edisi 2013. p19: pasal padanannya di edisi 2019 (edisi yang berlaku).
// cek19: true kalau angkanya sudah dicocokkan ke naskah 2019. Selama masih false, SOP yang memakainya tidak boleh lewat checkpoint Fakta SNI.
(() => {
  const bulat = (x, n = 1) => String(Math.round(x * 10 ** n) / 10 ** n).replace('.', ','), cm = (mm) => bulat(mm / 10) + ' cm', o = (mm, x = {}) => ({ mm, teks: cm(mm), ...x });
  const BERAT = { 10: 0.617, 13: 1.042, 16: 1.578, 19: 2.226, 22: 2.984, 25: 3.853, 29: 5.185, 32: 6.313 }, TOL = (d) => (d <= 13 ? 0.06 : 0.05);
  const ld = (d, fy, fc) => (fy / ((d <= 19 ? 2.1 : 1.7) * Math.sqrt(fc))) * d, fcDariK = (K) => K * 0.083;
  const F = {
    // ---- kait dan bengkokan
    ekorKait: { isi: 'Ekor kait 135° sengkang tahan gempa: 6 kali diameter, tapi paling pendek 75 mm', p13: '2.2, 7.1.3', p19: 'Tabel 25.3.2', f: (d) => o(Math.max(6 * d, 75)) },
    tekukSengkang: { isi: 'Diameter dalam tekukan sengkang sampai D16: minimal 4 kali diameter', p13: '7.2.2', p19: 'Tabel 25.3.2', f: (d) => o((d <= 16 ? 4 : 6) * d) },
    tekukUtama: { isi: 'Diameter dalam tekukan besi utama: 6 kali diameter sampai D25, 8 kali sampai D36', p13: 'Tabel 7.2', p19: 'Tabel 25.3.1', f: (d) => o((d <= 25 ? 6 : d <= 36 ? 8 : 10) * d) },
    kait90: { isi: 'Ekor kait 90° besi utama: 12 kali diameter', p13: '7.1.2', p19: 'Tabel 25.3.1', f: (d) => o(12 * d) },
    bengkokLagi: { isi: 'Besi yang separuhnya sudah tertanam di beton nggak boleh dibengkok di lapangan tanpa izin perencana', p13: '7.3.2', p19: '26.6.3.2' },
    bengkokDingin: { isi: 'Besi dibengkok dingin, nggak dipanasin', p13: '7.3.1', p19: '26.6.3.1' },
    // ---- selimut
    selimut: { isi: 'Selimut dihitung sampai sisi luar besi terluar. Kolom dan balok di dalam ruangan 40 mm, pelat 20 mm, kena cuaca 40 atau 50 mm, dicor langsung di tanah 75 mm', p13: '7.7.1', p19: 'Tabel 20.6.1.3.1', f: (elemen, kena = 'dalam', d = 16) => o(kena === 'tanah' ? 75 : kena === 'cuaca' ? (d <= 16 ? 40 : 50) : elemen === 'pelat' || elemen === 'dinding' ? 20 : 40) },
    toleransiSelimut: { isi: 'Selimut boleh kurang paling banyak 10 mm kalau tinggi efektifnya sampai 200 mm, 13 mm kalau lebih', p13: '7.5.2.1', p19: 'Tabel 26.6.2.1', f: (d) => o(d <= 200 ? 10 : 13) },
    // ---- kolom rangka khusus (SRPMK)
    sengkangUjung: { isi: 'Sengkang di ujung kolom: paling renggang seperempat lebar kolom, 6 kali diameter besi utama, atau 100 sampai 150 mm menurut jarak ikatannya', p13: '21.6.4.3', p19: '18.7.5.3', f: (b, d, hx = 350) => o(Math.min(b / 4, 6 * d, Math.min(150, Math.max(100, 100 + (350 - hx) / 3)))) },
    sengkangTengah: { isi: 'Sengkang di luar daerah ujung: paling renggang 6 kali diameter besi utama atau 150 mm', p13: '21.6.4.5', p19: '18.7.5.5', f: (d) => o(Math.min(6 * d, 150)) },
    panjangUjung: { isi: 'Daerah ujung kolom: yang terbesar dari tinggi penampang, seperenam tinggi bersih, dan 450 mm', p13: '21.6.4.1', p19: '18.7.5.1', f: (h, Hn) => o(Math.max(h, Hn / 6, 450)) },
    sambungKolom: { isi: 'Sambungan lewatan kolom cuma boleh di setengah bagian tengah tinggi kolom, dan dilingkupi sengkang serapat di ujung', p13: '21.6.3.3', p19: '18.7.4.3' },
    lewatan: { isi: 'Panjang sambungan lewatan tarik kelas B: 1,3 kali panjang penyaluran, minimal 300 mm (rumus ringkas)', p13: '12.2.2, 12.15.1', p19: '25.4.2.2, 25.5.2.1', f: (d, K, fy = 420) => { const mm = Math.ceil(Math.max(300, 1.3 * ld(d, fy, fcDariK(K))) / 10) * 10; return o(mm, { kali: bulat(mm / d, 0) + 'D' }); } },
    selangSeling: { isi: 'Sambungan dianggap selang-seling kalau gesernya minimal satu panjang penyaluran', p13: '12.17.2.2', p19: '10.7.5.2.2', f: (d, K, fy = 420) => o(Math.ceil(ld(d, fy, fcDariK(K)) / 10) * 10) },
    sengkangJoint: { isi: 'Sengkang di pertemuan balok dan kolom serapat di ujung kolom. Boleh sampai 150 mm kalau keempat sisinya dijepit balok lebar', p13: '21.7.3', p19: '18.8.3', f: (b, d, hx) => F.sengkangUjung.f(b, d, hx) },
    jarakTumpu: { isi: 'Besi kolom yang nggak ditahan sudut sengkang: jarak bersihnya paling jauh 150 mm dari besi yang ditahan', p13: '7.10.5.3', p19: '25.7.2.3', f: () => o(150) },
    sengkangMin: { isi: 'Sengkang kolom minimal D10 buat besi utama sampai D32', p13: '7.10.5.1', p19: '25.7.2.2', f: () => ({ mm: 10, teks: 'D10' }) },
    sengkangBiasa: { isi: 'Kolom bukan tahan gempa: 16 kali besi utama, 48 kali sengkang, atau lebar kolom', p13: '7.10.5.2', p19: '25.7.2.1', f: (b, dU, dS) => o(Math.min(16 * dU, 48 * dS, b)) },
    // ---- kolom rangka menengah (SRPMM)
    sengkangUjungM: { isi: 'Rangka menengah, ujung kolom: 8 kali besi utama, 24 kali sengkang, setengah lebar kolom, atau 300 mm', p13: '21.3.5.2', p19: '18.4.3.3', f: (b, dU, dS) => o(Math.min(8 * dU, 24 * dS, b / 2, 300)) },
    // ---- balok rangka khusus
    sengkangBalokUjung: { isi: 'Sengkang di ujung balok, sepanjang 2 kali tinggi balok: seperempat tinggi efektif, 6 kali besi utama, atau 150 mm', p13: '21.5.3.1, 21.5.3.2', p19: '18.6.4.1, 18.6.4.4', f: (dEf, d) => o(Math.min(dEf / 4, 6 * d, 150)) },
    sengkangPertama: { isi: 'Sengkang balok pertama paling jauh 50 mm dari muka kolom', p13: '21.5.3.2', p19: '18.6.4.4', f: () => o(50) },
    sambungBalok: { isi: 'Sambungan besi balok nggak boleh di dalam pertemuan dan dalam jarak 2 kali tinggi balok dari muka kolom', p13: '21.5.2.3', p19: '18.6.3.3', f: (h) => o(2 * h) },
    sengkangSambungBalok: { isi: 'Sengkang di sambungan balok: seperempat tinggi efektif atau 100 mm', p13: '21.5.2.3', p19: '18.6.3.3', f: (dEf) => o(Math.min(dEf / 4, 100)) },
    duaMenerus: { isi: 'Minimal dua besi menerus di atas dan dua di bawah sepanjang balok', p13: '21.5.2.1', p19: '18.6.3.1' },
    kaitBalok: { isi: 'Kait besi balok di kolom: 8 kali diameter, 150 mm, atau fy x d / (5,4 akar fc), ambil yang terbesar', p13: '21.7.5.1', p19: '18.8.5.1', f: (d, K, fy = 420) => o(Math.ceil(Math.max(8 * d, 150, (fy * d) / (5.4 * Math.sqrt(fcDariK(K)))) / 10) * 10) },
    // ---- pelat
    spasiPelat: { isi: 'Jarak besi utama pelat: satu arah paling renggang 3 kali tebal atau 450 mm, dua arah 2 kali tebal di penampang kritis', p13: '7.6.5, 13.3.2', p19: '7.7.2.3, 8.7.2.2', f: (h, arah = 2) => o(arah === 1 ? Math.min(3 * h, 450) : Math.min(2 * h, 450)) },
    pipaPelat: { isi: 'Pipa di dalam pelat: diameter luar paling besar sepertiga tebal, jarak antar pipa minimal 3 kali diameternya', p13: '6.3.5', p19: '20.7', f: (h) => o(h / 3), catatan: 'Di edisi 2019 susunan pasalnya berubah, angkanya wajib dibaca ulang' },
    pipaKolom: { isi: 'Pipa di dalam kolom paling banyak 4% luas penampang', p13: '6.3.4', p19: '20.7', f: () => ({ persen: 4, teks: '4%' }), catatan: 'Di edisi 2019 susunan pasalnya berubah, angkanya wajib dibaca ulang' },
    // ---- cor
    rawat: { isi: 'Beton biasa dijaga lembab minimal 7 hari sesudah dicor', p13: '5.11.1', p19: '26.5.3.2', f: () => ({ hari: 7, teks: '7 hari' }) },
    siarLantai: { isi: 'Sambungan cor lantai, pelat, dan balok ada di sepertiga tengah bentang', p13: '6.4.4', p19: '26.5.6.2' },
    siarBersih: { isi: 'Permukaan sambungan cor dibersihkan, dibasahi, dan genangannya dibuang sebelum beton baru masuk', p13: '6.4.1, 6.4.2', p19: '26.5.6.2' },
    tambahAir: { isi: 'Beton yang ditambah air sesudah mulai mengikat nggak boleh dipakai tanpa izin perencana', p13: '5.10.4', p19: '26.5.2.1' },
    bongkarPenopang: { isi: 'Penopang dibongkar sesudah kekuatan beton dibuktikan, bukan sekadar hitungan hari', p13: '6.2.2.1', p19: '26.11.2.1' },
    // ---- besi datang (SNI 2052)
    beratBesi: { sni: '2052', isi: 'Ukuran besi ulir dicek dari beratnya per meter', p24: 'Tabel 3', f: (d) => ({ kg: BERAT[d], teks: bulat(BERAT[d], 3) + ' kg/m' }) },
    nominal: { sni: '2052', isi: 'Diameter nominal besi ulir. Ukurannya dicek dari berat, bukan dari jangka sorong', p24: 'Tabel 3', f: (d) => ({ mm: d, teks: d + ' mm' }) },
    beratBatang: { sni: '2052', isi: 'Berat satu batang 12 m, dengan toleransi 6% sampai D13 dan 5% buat D16 sampai D29', p24: 'Tabel 3, Tabel 6', f: (d, L = 12) => { const w = BERAT[d] * L, t = TOL(d); return { kg: w, teks: `${bulat(w * (1 - t))} sampai ${bulat(w * (1 + t))} kg` }; } },
    capBesi: { sni: '2052', isi: 'Merek pabrik dan ukuran dicetak timbul di tiap batang', p24: '10.1' },
    warnaUjung: { sni: '2052', isi: 'Warna ujung batang menurut kelas: hitam 280, merah 420, hijau 520, putih 550, biru 690', p24: '10.2', f: (k) => ({ teks: { 280: 'hitam', 420: 'merah', 520: 'hijau', 550: 'putih', 690: 'biru' }[k] }) },
  };
  for (const [k, x] of Object.entries(F)) { x.nama = k; x.sni ??= '2847'; x.cek19 ??= false; }
  globalThis.KAMUS_SNI = { versi: '2027-01-02', edisi: { 2847: { berlaku: 'SNI 2847:2019', dibaca: 'SNI 2847:2013' }, 2052: { berlaku: 'SNI 2052:2024', dibaca: 'RSNI3 2052:2024' } }, F,
    /** '{ekorKait:10}' → '7,5 cm'. '{lewatan:16,250|kali}' mengambil bagian lain dari hasilnya. Nama yang tidak ada di kamus = galat. */
    isi(teks, pakai = null) { return String(teks ?? '').replace(/\{([a-zA-Z0-9]+)(?::([^}|]*))?(?:\|(\w+))?\}/g, (_, n, a, b) => { const x = F[n]; if (!x) throw new Error('Angka tanpa dasar SNI: ' + n); pakai?.add(n); if (!x.f) throw new Error(n + ' bukan angka, pakai sebagai dasar saja'); const r = x.f(...(a ? a.split(',').map((v) => (v.trim() === '' || isNaN(v) ? v.trim() : +v)) : [])); return r[b || 'teks']; }); },
    /** dasar satu SOP: nama fakta → kalimat, pasal, status */
    dasar(n) { const x = F[n]; if (!x) throw new Error('Tidak ada di kamus: ' + n); const e = this.edisi[x.sni]; return { nama: n, isi: x.isi, sni: e.berlaku, pasal: x.p19 || x.p24, dibaca: e.dibaca, pasalDibaca: x.p13 || x.p24, cocok: x.cek19 || x.sni !== '2847', catatan: x.catatan || '' }; } };
})();
if (typeof module !== 'undefined') module.exports = globalThis.KAMUS_SNI;
