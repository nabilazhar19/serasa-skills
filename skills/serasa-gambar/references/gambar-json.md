# gambar.json (jalur lama)

Skema buat `susun.py`: mengambil data dan pembanding ukuran dari irisan model. Hasilnya **bukan gambar kerja**. Gambar kerja digambar lewat `simbol.py` dan `lembar.py`, lihat [cara-gambar.md](cara-gambar.md).

Koordinat bangunan: cm, koordinat dunia SketchUp. Peil: meter terhadap ±0.000. Letak di kertas: mm dari pojok kiri atas lembar A3.

```jsonc
{
 "skp": "/path/model.skp",      // file tersimpan yang punya scene gambar kerja
 "L0": 19.8,                    // elevasi model untuk ±0.000 (cm)
 "tanah": -20,                  // muka tanah terhadap ±0.000 (cm)
 "kop": {"proyek": "RUMAH\nCONTOH", "pemilik": "", "konsultan": "", "arsitek": "", "struktur": "", "kontraktor": "", "untuk": "PERSETUJUAN", "tgl": "16-12-2026", "rev": "-",
         "revisi": {"ST-0301": [["2", "BESI KOLOM", "02-01-27"]]}},      // boleh kosong: lembar yang berubah sesudah setnya keluar, jadi nomor revisi dan tabel PERBAIKAN di kop lembar itu
 "catatan": ["UKURAN DALAM MM, PEIL DALAM M"],                 // catatan kop semua lembar, dinomori sendiri
 "as": {"x": [["1", 0], ["2", 400]], "y": [["A", 0], ["B", 300]]},
 "level": [[-0.8, "DASAR PASIR URUG"], [-0.2, "TANAH"], [0, "LANTAI"], [2.57, "ATAS RING BALOK"]],
 "ruang": [["KAMAR", 200, 150, 0, "F112"]],                     // nama, letak label x y, peil, kode lantai
 "daun": {"P1": {"engsel": "kiri", "sisi": -1}},                // engsel di kiri atau kanan (x atau y kecil), sisi = letak kodenya, daun membuka ke sisi sebaliknya
 "sisi_kode": {"J2|y": 1},                                      // pindahkan kode kusen; "|y" untuk kusen di dinding tegak
 "tanda": [["W", "W1", 135, 485, "kiri"], ["F", "F115", 310, 45], ["B", "BT", 87, 556], ["FD", "", 369, 849], ["MIRING", "1%", 346, 822, 45, 9], ["BEDA", "-20", 265, 693]],
 "potongan": [["1", "y", 525, "AR-0401", 1]],                   // nomor, sumbu yang dipotong, letak, lembar, arah pandang (1 ke sumbu positif)
 "tampak": [["A", "bawah", "AR-0301", 315]],                    // nama, sisi, lembar, letak (boleh kosong)
 "ukuran_dalam": [["x", 287.5, -11.9], ["y", 127.5, -6.5, 295, 496, [295, 496]]],   // boleh dihapus: rantai bukaan dibuat otomatis
 "kunci": [[-75, 495, 127, 880, 1], [127, 88, 420, 288, 0]],     // kotak denah kunci, 1 = di dalam rumah
 "kode_tipe": {"K-1515": "K1", "SL-1520": "S1", "PD-BK30": "PS1"},
 "tag_mati": ["A-As", "MEP-PLB", "MEP-ELK"],                     // tag yang dimatikan di scene buatan skrip
 "tulangan": [{"kode": "K1", "nama": "KOLOM", "b": 150, "h": 150, "n": 4, "d": 8, "ds": 6, "utama": "POKOK 4 BESI 8", "sengkang": "SENGKANG 6-200"},
              {"kode": "LT1", "nama": "LATEI", "b": 150, "h": 100, "n": 2, "d": 8, "bawah": true, "utama": "2 BESI 8 (BAWAH)"}],
 "lembar": [
  {"no": "AR-0201", "judul": "DENAH", "jenis": "denah", "skala": 50, "tinggi": 1.1, "di": [87.5, 212.5],
   "kolom": [[":dinding", "NOTASI DINDING :", [["W1", "CAT INTERIOR"]]], [":bahan", "", [":hebel", ":beton"]], [":simbol", "NOTASI LAIN :", [[":fd", "FLOOR DRAIN"]]]]},
  {"no": "AR-0301", "judul": "TAMPAK DEPAN", "jenis": "tampak", "skala": 50,
   "tampak": [{"judul": "TAMPAK A (DEPAN)", "sumbu": "y", "arah": 1, "di": [84.5, 104], "kusen": [["P1", 205, 1.3]], "keterangan": {"kiri": [], "kanan": [[290, 3.39, "R24 NOK METAL"]]}}]},
  {"no": "AR-0401", "judul": "POTONGAN 1", "jenis": "potongan", "skala": 50, "sumbu": "y", "pos": 525, "arah": 1, "di": [79.5, 164],
   "ruang": {"KAMAR": [340, 1.3, 0]}, "ch": [[345, 2.6]], "ukuran_kanan": [-0.2, 0, 0.9, 2.1],
   "keterangan": {"kiri": [[-67, 0.9, "HEBEL 12,5 CM +|ACIAN 2 SISI"]], "kanan": [], "bawah": [[220, -0.02, "PLUR 5 CM"]], "bawah_di": 228}},
  {"no": "ST-0201", "judul": "DENAH PONDASI DAN SLOOF", "jenis": "denah-pondasi", "skala": 50, "detail": [["A", 380, 550, 445, 580, "ST-0301", 500, 565]]},
  {"no": "ST-0302", "judul": "DETAIL PENULANGAN", "jenis": "penulangan", "skala": 10,
   "aset": [["detail_kolom", 60, 268, {"b": 150, "sloof": 200, "ring": 150, "kait": 250}], ["detail_sudut", 170, 258, {"b": 150, "jangkar": 400}]],
   "detail": [{"sumbu": "y", "pos": 289, "skala": 25, "kotak": [110, 256, 430, 368], "di": [224, 243], "judul": "GUNUNGAN", "ukuran_bawah": [120, 420]}]}]
}
```

- `scene`: nama scene SKP per lembar (atau per tampak). Kalau tidak ditulis, namanya dibuat otomatis (`GK-AR0201 Denah`) dan scene-nya dibuat `SGKLembar.scene`.
- `di`: denah = letak pertemuan as pertama (1 dan A) di kertas. Potongan dan tampak = letak as paling kiri dan garis ±0.000.
- `kolom`: bagian keterangan disusun dari atas ke bawah. Jenisnya `:dinding`, `:lantai`, `:plafon`, `:atap`, `:kusen`, `:bahan`, `:simbol`, `:tabel`, `:catatan`. Untuk beberapa kolom: `[{"x": 110, "y": 208, "isi": [...]}]`.
- `|` di keterangan = ganti baris.
- `hapus`: garis putih penutup sambungan antar potongan dinding di tampak atau potongan, `[[u0, z0, u1, z1]]` cm dunia.

Nomor lembar: AR-01xx tapak, 02xx denah dan atap, 03xx tampak, 04xx potongan, 06xx pola lantai, 08xx toilet, 10xx detail, 11xx kusen; ST, PL, EL per disiplin.
