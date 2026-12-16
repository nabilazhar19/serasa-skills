# gambar.json

Satuan letak: cm, dalam koordinat model. Peil: meter terhadap ±0.000.

```jsonc
{
 "L0": 19.8,                    // elevasi model untuk ±0.000 (cm)
 "tanah": -20,                  // muka tanah terhadap ±0.000 (cm)
 "kop": {"PROYEK1": "RUMAH CONTOH", "PROYEK2": "", "PEMILIK": "", "KONSULTAN1": "", "KONSULTAN2": "",
         "ARSITEK": "", "STRUKTUR": "", "KONTRAKTOR": "", "UNTUK": "PERSETUJUAN", "TGL": "TGL  16-12-2026", "REV": "REV. : -"},
 "as": {"x": [["1", 0], ["2", 400]], "y": [["A", 0], ["B", 300]]},
 "as_depan": "A",               // rantai ukuran bukaan diambil di as ini
 "ruang": [["KAMAR", 200, 150, 0]],              // nama, letak label x y, peil FFL
 "daun": {"P1": {"engsel": "kiri", "sisi": -1}}, // arah bukaan pintu
 "potongan": [["1", "y", 150, "AR-0401"]],       // nomor, sumbu, letak, lembar tujuan
 "level": [[-0.2, "TANAH"], [0, "LANTAI"], [2.85, "ATAS RING BALOK"]],
 "kode_tipe": {"K-1515": "K1", "SL-1520": "S1"}, // tipe katalog -> kode di gambar struktur
 "catatan": ["UKURAN DALAM MM, PEIL DALAM M"],   // catatan umum semua lembar
 "tulangan": [{"kode": "K1", "b": 150, "h": 150, "dimensi": "150 X 150", "utama": "4 Ø8",
               "sengkang": ["Ø6-200", "Ø6-200"], "d": 8, "posisi": [[-1,-1],[1,-1],[-1,1],[1,1]]}],
 "lembar": [
  {"no": "AR-0201", "judul": "DENAH", "jenis": "denah", "skala": 50, "tinggi": 1.2, "notasi": []},
  {"no": "AR-0401", "judul": "POTONGAN 1", "jenis": "potongan", "skala": 50, "sumbu": "y", "pos": 150,
   "ruang": {"KAMAR": 200}},
  {"no": "ST-0201", "judul": "DENAH PONDASI DAN SLOOF", "jenis": "denah-struktur", "skala": 50, "catatan": []},
  {"no": "ST-0302", "judul": "DETAIL PENULANGAN", "jenis": "tabel-tulangan", "skala": 10}]
}
```

`posisi` tulangan memakai -1 sampai 1 dari tengah penampang, jadi sama untuk semua ukuran. Nomor lembar mengikuti standar kantor: AR-01xx tapak, 02xx denah, 03xx tampak, 04xx potongan, 06xx pola lantai, 08xx toilet, 10xx detail, 11xx kusen; ST, PL, EL per disiplin.
