# Aset

Tiap pak `.js` berisi base64 karena halaman `file://` tidak bisa membaca berkas lain. Pak menambah isi `globalThis.__ASET`.

| Pak | Isi | Sumber | Lisensi |
|---|---|---|---|
| huruf | Archivo 500/700/900, Instrument Sans | Google Fonts | OFL |
| langit | peta lingkungan, 512 arah cahaya, foto langit | Poly Haven | CC0 |
| bangunan | beton sapu, beton cor, triplek, papan, kayu, karat | Poly Haven | CC0 |
| sekitar | tanah, rumput, genteng, bata, plester, pohon | Poly Haven | CC0 |
| orang | anyaman, pori kulit, mata, rambut, boots, cetakan rompi & helm | Poly Haven, MakeHuman, buatan sendiri | CC0 |
| orang_asep / dadang / ujang | model + kulit + baju | MakeHuman/MPFB (aset sistem) + APD buatan sendiri | CC0 |
| alat | tang, meteran, sak semen | Poly Haven | CC0 |

Pustaka: three.js (MIT), mediabunny (MPL-2.0).

Aset baru: pakai yang CC0. Kalau CC-BY, tulis kreditnya di keterangan video. Unduh dengan nama agen umum, tanpa nama perusahaan atau proyek.

## Merakit ulang
Skrip Python ada di `pembuat-aset/`. Atur `SVS_KERJA` ke folder kerja. Butuh: `numpy scipy pillow opencv-python-headless trimesh bpy` dan data MPFB2 (MakeHuman) untuk orang.

1. `ambil_ph.py` : unduh tekstur & model Poly Haven
2. `buat_langit.py <hdr> <foto> <keluar>` : langit
3. `buat_pohon.py`, `alat.py` : pohon & perkakas jadi GLB kecil
4. `dasar.py`, `buat_tukang.py` : orang + APD. Tukang baru = tambah entri di kamus `TUKANG`
5. `paket.py` : jadi pak `.js`

Pak dibatasi di bawah 25 MB per berkas supaya gampang dipindah.
