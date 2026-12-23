# Viewport Serasa OS

Halaman depan semua proyek dan lima mode (Proyek, RAB, Env, Struktur, Konstruksi). Prototipenya: https://claude.ai/artifact/7CWGAswPf1n1rwDwvJGqLS

```
python3 web/src/rakit.py            # src/ -> web/site/index.html + app.js
node web/uji/uji_rangka.cjs         # penghitung rangka terhadap kasus yang jawabannya pasti
```

| File | Isi |
|---|---|
| `00-dasar.js` | alat bantu, daftar mode dan tab, konfigurasi proyek, pemuat data |
| `10-tiga.js` | mesin 3D: potongan, label, garis, warna per elemen |
| `15-kolab.js` | catatan, centang, peran, dan nama pengguna |
| `20-depan.js` | halaman depan, audit masuk, proyek baru, kartu proyek |
| `25-bersama.js` | potongan bebas, ukur, catat, bentrok, lembar gambar |
| `26-lapisan.js` | lapisan Struktur/Arsitektur/MEP (nyala-mati, opacity, label), pipa ditebalkan, tekstur keramik, layar penuh |
| `35-tahap.js` | dashboard perencanaan (halaman pertama proyek): 7 tahap, checklist, langkah berikutnya, dari `tahapan.json` |
| `36-link.js` | bikin, salin, dan matikan link klien dan konstruksi |
| `30` sampai `34` | satu file per mode |
| `rangka.js` | penghitung rangka 3D |

Data tidak ada di repo. Letaknya `site/data/<proyek>/`, satu set per proyek: `elemen`, `model`, dan `tahap` dari `skills/serasa-os/scripts/paket.py`; `rab`, `env`, `struktur`, `bentrok`, `konstruksi`, dan `lembar` dari modul masing-masing.

Sisa prototipe yang perlu dipindah: konfigurasi `PROY` di `00-dasar.js` masih berisi as dan ruang RPC serta JRM, dan catatan masih memakai penyimpanan artefak Claude. Keduanya pindah ke data proyek dan D1 waktu dipasang di serasa.cloud.
