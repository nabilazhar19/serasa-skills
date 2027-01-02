# Klasifikasi elemen

`scripts/classify.py` membaca ekspor (`<nama>_model3d.json` + `leaf_meta.json`) → `env_classes_auto.json`. `scripts/build_env_model.py` menggabungkan hasil otomatis + koreksi (`env_overrides.json`) → `env_elements.json` + `env_model3d.json` (model analisis ringan). Keduanya dijalankan oleh `T prepare`. Koreksi dengan `T override` atau dari viewport hanya membangun ulang langkah kedua.

## Yang tidak ikut
- **Saat ekspor (plugin):** Tag tersembunyi, `exclude_tags`, objek level atas pada Tag `KONTUR|PLAN|STREET|VEGET|CAR BIKE|AMBIENCE|ENTOURAGE`, dan definisi pohon/mobil/orang/entourage.
- **Saat klasifikasi (`abaikan`):** Tag berkata kunci furnitur/dekor/vegetasi/sanitair/lampu/gorden (FURN, DECOR, DEKOR, VEGET, PLANT, TANAM, PERABOT, MEBEL, SANITARY, SANITAIR, DESK, LAMP, LAMPU, CURTAIN, GORDEN, TIRAI, ENTOURAGE, PEOPLE, Pot), Tag persis di `ignore_tags`, nama objek furnitur (kursi, meja, sofa, bed, toilet, wastafel, …), objek kecil/high-poly, rantai talang.

## Kelas
| Kelas | Arti untuk analisis |
|---|---|
| `dinding` | selubung/partisi padat (konstruksi per kelas) |
| `kaca_jendela` | jendela; **bisa dibuka** menentukan ventilasi (`--operable ya\|tidak`) |
| `kaca_pintu` | pintu kaca / kaca dari lantai |
| `kaca_bouven` | kaca di atas 1,9 m (bovenlicht) |
| `kaca_nako` | bilah kaca nako (bisa dibuka) |
| `kaca_kecil` | glass block / kaca mati kecil |
| `kaca_skylight` | kaca horizontal |
| `roster` | dinding roster; **porositas** 0–1 menentukan cahaya & angin |
| `grating` | grating/screen horizontal (porositas) |
| `atap_genteng`, `atap` | penutup atap / dak atap |
| `lantai_dak` | pelat lantai |
| `pintu` | daun pintu solid (tembus angin bila skenario "semua terbuka") |
| `shading` | kanopi / sirip peneduh |
| `kolom`, `balok_listplank`, `kusen_rangka`, `tangga`, `railing` | massa/bayangan, bukan sekat ruang utama |
| `lain` | elemen lain yang tetap membayangi |
| `abaikan` | bukan bangunan (tidak dihitung) |

## Perlu konfirmasi
Elemen berkeyakinan `sedang`/`rendah` pada kelas yang berpengaruh (dinding, semua kaca, roster, grating, atap, lantai_dak, pintu). Lihat dengan `T elements --project DIR --need`, cek di langkah **Siapkan** viewport (klik elemen → ganti kelas/porositas/bisa dibuka). Yang paling sering perlu dikoreksi:
- kaca mati kecil vs jendela,
- pintu kaca vs jendela tinggi,
- porositas roster (default dari raster modul, ±),
- jendela yang benar-benar bisa dibuka,
- bidang atap miring vs rangka.

Koreksi disimpan per `eid` (`<pid>:<leaf>`) dan bertahan saat ekspor ulang selama objek SketchUp-nya sama (persistent id).
