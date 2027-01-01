# Bikin resep adegan

Satu resep = satu adegan siap pakai yang isinya bisa diganti lewat data. Satu berkas per keluarga: `resep/kolom.js`, `resep/balok.js`, dan seterusnya. Bikin sekali, dipakai semua SOP sekeluarga. Contoh paling lengkap: `resep/kolom.js`.

Sebelum bikin baru, cek `node alat/daftar-resep.mjs`. Sering kali cukup ganti kamera (`kam` di data shot) atau labelnya.

## Kerangka

Satuan meter, y ke atas, lantai y = 0, orang menghadap +z saat `hadap: 0`. Semua ada di global `SVS`.

```js
(() => {
  const { THREE, V3, Bahan, Besi, Lapangan, Tukang, Tabrak, Pegangan, halus5, rentang, campur, keluar } = SVS, KF = KAMUS_SNI.F;
  const K = { b: 0.25, h: 0.50, ...(globalThis.SOPD?.ukuran || {}) };            // ukuran dari data
  const batas = KF.sengkangBalokUjung.f(440, 16).mm / 1000; if (K.rapat > batas) throw new Error('...'); // langgar SNI = ditolak
  SVS.adegan.balok = async (R) => {                                               // dibangun sekali, dipakai banyak resep
    const P = await SVS.Pustaka.panggung(R); await SVS.Pustaka.perabot(P.b, P.sc, { kanan: true });
    // tambah benda dan orang ke P.sc
    return { ...P, asep, C, alat: [], perbarui(t, f) { /* pose pada detik t, f.mode membedakan keadaan */ } };
  };
  SVS.gaya.bRakit = { adegan: 'balok', mode: 'rakit', fokus: [0, 1, 0], bukaan: 0.012, matahari: { azimut: 138, elevasi: 41, kuat: 4.9, warna: '#ffe4c0' }, bayang: { pusat: [0, 0.7, 0], jangkau: 3.4 } };
  SVS.resep['balok.rakit'] = { gaya: 'bRakit', lama: 3.6, minimal: 3.0, foto: 0.7, ket: 'Isi adegannya. v.label1, v.label2',
    kam: [{ dari, ke, fov }, { dari, ke, fov }],                                  // atau [[detik, {...}, ease], ...]
    layar(L, a, t, v, q) { L.bayang(); /* label di benda. Judul, langkah, dan bab digambar mesin */ } };
})();
```

- `perbarui` murni fungsi waktu, tidak menyimpan keadaan, karena dipanggil beberapa kali per frame.
- `v` = `label` dari data SOP yang sudah lewat kamus. `q.kata` = detik tiap kata. Resep tidak boleh berisi angka SNI.
- `minimal` = waktu paling pendek supaya gerakannya selesai. `foto` = momen paling bagus buat Foto gaya (0 sampai 1).
- `C` = benda yang dicek nembus. `bayang.jangkau` sekecil mungkin: macro 0,75, orang 2 sampai 3,5. `bukaan`: macro 0,006, orang 0,008 sampai 0,012.
- Tambah efek suaranya di `suara/campur.py` (satu fungsi, daftarkan di `EFEK`).

## Batas sendi

Diperiksa otomatis (`BATAS` di `tukang.js`): angkat lengan 158 derajat, puntir lengan atas 105, siku 148, pergelangan 72, siku tidak menyilang dada atau jauh ke belakang badan, tangan tidak di belakang kepala. Kalau kena, ganti gerakannya atau dekatkan badannya. Jangan naikin batasnya.

Gerakan yang sudah pernah salah, jangan diulang: tangan di helm dengan siku ke belakang. Buat ekspresi bingung pakai kepala yang nengok dan satu tangan memegang bendanya.

Urutan ngecek:
1. `node uji/resep.mjs <data.js> <keluarga> 0.3` : semua shot, sekitar 30 detik. Harus LULUS.
2. `node uji/foto.mjs <data.js> 4:2.5,7:0.8 300 6` : gambar kecil buat lihat posenya.
3. Di Mac: `K.foto`.

## Benda

- `Besi.rangkaKolom({lebar,tebal,selimut,dU,dS,jarak,tinggi,bahanU,bahanS,bahanK,ekor,tanpaIkat})`, `Besi.batangUlir`, `Besi.sengkang`, `Besi.ikatBendrat`, `Besi.sapu(titik, r)` untuk kawat/tali/pipa, `Besi.kotakTumpul` untuk kayu & beton.
- `Lapangan.kudaKuda`, `gulungan`, `bambu`, `steger`, `bataSetengah`, `rumah`, `alat('pliers'|'measuring_tape_01'|'cement_bag')`.
- `Pustaka.bekisting(b, w, h)`, `tahuPasang(b, x, y, z, ry)`, `tumpukBesi`, `tumpukSengkang`.
- `Bahan.permukaan(id, {ukuran, warna})` : `warna` adalah albedo rata-rata yang diinginkan (beton `#b3aea5`, kayu `#c09a66`). `Bahan.besiTulangan({karat, sorot:{dari,sampai,warna}})` untuk menyorot potongan besi tanpa kehilangan tekstur.

## Tukang

```js
const asep = await Tukang.buat('asep', { warna: { helm: '#f4b400' } });   // asep, dadang, ujang
```

`ujang` tidak punya pak baju sendiri: `{ baju: 'asep' }`. Pengawas pakai helm putih.

Pose: `{ pinggul:[x,y,z], hadap, bungkuk, puntir, miring, napas:t, kepala:{tuju:[x,y,z]}, kakiKiri/kakiKanan:{pos,hadap,jinjit,lutut}, kiri/kanan:{pos,jari,telapak,siku,bentuk,tabrak} }`. Tinggi pinggul berdiri 0,89; membungkuk kerja 0,83 sampai 0,85; berlutut 0,36 sampai 0,40. Jangkauan lengan 0,47 m dari bahu, jadi dekatkan badannya, jangan paksa tangannya.

### Pegangan (wajib)

```js
const C = SVS.Tabrak.koliderRangka(rk, SVS.Besi.jalurSengkang);            // atau new Tabrak.Kolider().kapsul(a,b,r).kotak(p,ukuran)
asep.pose(badan(0));                                                          // supaya posisi bahunya ada
const h = SVS.Pegangan.cariGenggam(asep, { a, b, r, C, sisi:'kiri', bahu: asep.P.LeftArm.clone(), arah:[0,-1,0.35], badan: badan(0) });
const t = SVS.Pegangan.cariTang(asep, { P: ujungKawat, C, tang, bahu: asep.P.RightArm.clone(), kamera, tampak:[titikYangHarusKelihatan] });
// tiap frame:
const tT = SVS.Pegangan.tanganTang(t, putaran, C); asep.pose({ ...badan(t), kiri: SVS.Pegangan.tanganGenggam(h, C), kanan: tT }); SVS.Pegangan.pasangAlat(tang, tT);
```

- `arah` = arah hadap telapak. `kamera` + `tampak` supaya tangan tidak menutupi yang mau diperlihatkan.
- Jepitan ujung jari (tahu beton, paku): `cariGenggam` dengan `r: 0.018, tebal: 0.030, maju: 0.140`, lalu `tanganGenggam(h, C, { bentuk: 'jepit', rapat: 1.5 })`.
- Tabung lepas: `Pegangan.pegangTabung(pos, jari, telapak, r, sisi, panjang)`.
- Gerakannya jauh dari posisi awal? Isi `cekLain: [{ badan, geser, q }]` dengan keadaan lain di gerakan yang sama. Pencari memilih pegangan yang sendinya wajar dari awal sampai akhir.
- Jarak sengkang rapat (7,5 sampai 10 cm) cuma muat satu tangan. Cari celahnya dulu (`sela(x)` di resep kolom), atau dorong pakai telapak: `Pegangan.tempel(P, arahTelapak, jari, { C, celah })`.

### Tangan yang ikut bendanya

- `Pegangan.ikut(tangan, { q, poros, geser })` : pegangan yang sudah ketemu ikut diputar dan digeser bareng bendanya (rakitan diangkat, kolom ditegakkan, sigmat turun). Cari pegangannya sekali di posisi awal, lalu pakai ini tiap frame.
- `Pegangan.antara(a, b, u)` : pindah halus dari satu keadaan tangan ke keadaan lain.
- `Tabrak.salin(C, { q, poros, geser })` : kolider yang ikut pindah. Adegan yang bendanya bergerak mengembalikan `kolider: () => ...` supaya cek gerak membaca posisi terakhir.
- Bentuk tangan tambahan: `jempol`.
- Tangan yang menggantung dihitung dari bahunya (`T.P.RightArm`), jangan ditulis angka mati. Kalau targetnya di luar jangkauan, bendanya bakal melayang di depan tangan.

## Perkakas (`SVS.Perkakas`)

`sigmat()` (`.atur(celah)`, angkanya terbaca benar), `labelBesi({ teks, kecil, b })`, `tandaKapur(titik, r)` (`.atur(i => 0|1)`), `unting({ panjang })` (`.ayun(ax, az)`), `gantungan(b)`, `await meteranTarik({ maks })` (`.tarik(L)`, pita berangka sampai 80 cm).

## Gempa dan panas

`Bahan.gempa.value` = (simpangan puncak, tinggi bersih, radius, panas). Rangka di titik nol melentur seperti kolom terjepit di dua ujung, dan ujungnya menyala merah sesuai besar momennya (nol di tengah). Mesh yang ikut goyang perlu `customDepthMaterial = Bahan.bayangGoyang()`. Selalu kembalikan ke 0 di mode lain.

## Tulisan (kelas Layar)

`jalur(titik, {warna,putus,titik,a})` (garis lewat banyak titik 3D), `judulKecil`, `daftar({baris})` (centang rekap), `penutup({teks})`, `bayang`, `progres({bab,jumlah,isi})`, `judul({label,teks})`, `pembuka({baris:[...]})`, `langkah({no,teks,alasan,aktif})`, `label(P,{teks,sub,dx,dy,ikon})`, `ukur(P,Q,{teks,geser,dx,dy,ikon})`, `busur(O,u,v,r,a0,a1,{teks})`, `garis`, `logo`. Titik P dan Q ditulis dalam koordinat 3D, jadi labelnya ikut kamera. `a` = 0 sampai 1 untuk animasi masuk.

## Yang bikin lambat
Biaya render = jumlah contoh cahaya (32 per frame) kali jumlah segitiga. Sengkang dan kawat pakai `larik` (InstancedMesh), jangan mesh satu-satu. Benda jauh pakai rincian rendah.
