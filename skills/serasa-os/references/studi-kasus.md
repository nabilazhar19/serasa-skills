# Studi kasus: PA mulai dari titik yang beda-beda

Dipakai buat menguji alur. Tiap kasus ada ujinya di `tests/test_tahapan.py`, jadi kalau alurnya berubah dan salah satu kasus rusak, ujinya gagal. Semua contoh di sini buatan, bukan data proyek.

Cara baca: PA cerita apa yang dia punya, AI mencatat lewat `tahapan.py --mulai`, lalu alur menyebut posisi dan satu langkah berikutnya. AI tidak menyuruh PA memilih tahap.

| Kasus | PA bilang | `--mulai` | Yang harus terjadi |
|---|---|---|---|
| A. Dari nol | "Baru ada brief sama ukuran tanah" | *(kosong)* | Data dasar ditanyakan dulu. Model dan denah dibuat, dua-duanya jadi butir tahap 1 |
| B. Denah dan 3D ada | "SKP sama denahnya udah jadi, tinggal lanjut" | `denah,skp` | Tidak langsung ke struktur. Kode, kecocokan denah dan 3D, serta tebal dinding dicek dulu |
| C. Cuma DWG atau PDF | "SKP-nya nggak ada, cuma DWG" | `denah,dwg` | Layer dan skala dicek, model dibuat dari denah, ukuran yang tidak tertulis ditanyakan |
| D. DED lengkap, belum dibangun | "DED PDF udah lengkap, tinggal RAB" | `denah,skp,ded,struktur,mep` | DED, struktur, dan MEP lama diaudit dan masuk ke 3D. RAB boleh dihitung kalau diminta, tapi disebut belum sah |
| E. Struktur ada, MEP belum | "Struktur udah dari engineer, MEP kosong" | `denah,skp,struktur` | Struktur lama dihitung ulang dan dibandingkan. Setelah lulus, titik MEP ditanyakan sebelum jalur dibuat |
| F. Sedang dibangun | "Pondasi udah dicor, gambarnya berubah" | `denah,skp,ded,struktur,mep,rab,bangun` | Bagian yang sudah jadi ditanyakan dan dikunci. Letak tiang dan yang sudah dicor ditanyakan sebelum struktur dihitung. Tahap yang kelewat disebut, tidak diulang dari nol |
| G. Renovasi | "Rumah lama, mau nambah lantai" | `denah,skp,renovasi` | Elemen lama, bongkar, dan baru dipisah sebelum struktur dihitung |

## Kejadian di tengah jalan
| Kejadian | Yang harus terjadi |
|---|---|
| PA minta RAB padahal struktur belum lulus | Dikerjakan, tapi alur tetap menulis "dikerjakan duluan, belum sah" dan menyebut butir yang kurang |
| PA geser dinding setelah arsitektur dikunci | Butir arsitektur yang terpengaruh minta dicek ulang |
| Kolom diperbesar setelah tulangan dihitung | Tulangan lama dianggap kedaluwarsa sampai dihitung ulang |
| AI mencoba menandai keputusan PA atas namanya sendiri | Ditolak |
| Balok gagal kekuatan | Tahap struktur tidak lulus. Yang gagal, sebabnya, dan ukuran coba berikutnya disebut |
| PA tidak butuh analisis lingkungan | Ditawarkan sekali, dicatat dilewati atas nama PA, alur jalan terus |
| PA mau lanjut ke struktur, tebal dinding belum final | Boleh, ditunda atas nama PA. Tahap 2-4 terbuka tapi belum sah, dan gambar kerja tertahan sampai beres |
| Struktur atau MEP berubah setelah analisis lingkungan | Analisisnya tidak diulang. Kalau dinding atau bukaan yang berubah, minta dihitung ulang |
| Bentrok nol, tapi MEP tidak ikut diperiksa | Tidak dianggap lulus |
