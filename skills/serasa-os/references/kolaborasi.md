# Kerja bareng di satu proyek

## Di mana apa
- **SketchUp**: lokal di komputer masing-masing. File SKP di Drive Serasa lewat Google Drive for Desktop.
- **Data proyek** (`_serasa/`): di folder proyek yang sama di Drive.
- **Viewport bersama**: serasa.cloud. Semua orang melihat data yang sama, memberi catatan, dan mencentang pekerjaan. Tidak ada orang yang mengedit geometri di web.
- **Revisi lewat AI**: dari Claude di akun masing-masing. Semua AI memakai skill yang sama dan membaca kartu yang sama.

## Siapa mengubah apa
| Yang diubah | Di mana | Kalau dua orang bersamaan |
|---|---|---|
| Geometri dan tipe elemen | SketchUp, lalu sync | digabung per kode; elemen yang sama dengan isi beda menghentikan sync |
| Volume koreksi, harga, catatan RAB | Google Sheet | Sheet memang bisa diedit bareng; sync memakai `--prepare patch`, isian manual tidak ditimpa |
| Catatan, tanda cek, peran | viewport web | tersimpan per orang |
| Gambar kerja | AutoCAD, satu orang per lembar | editan manual dipertahankan waktu lembar dibuat ulang |

## Cara gabung bekerja
Tiap SKP ingat rev terakhir yang dia hasilkan (`.nama.serasa.rev` dan atribut model). Waktu sync, tiga hal dibandingkan per kode elemen: isi SKP ini waktu sync terakhir, isi SKP ini sekarang, dan isi data proyek sekarang.

- Cuma satu orang yang mengubah elemen itu: perubahan dia dipakai.
- Dua-duanya mengubah jadi sama: tidak ada masalah.
- Dua-duanya mengubah jadi beda, atau satu menghapus sementara yang lain mengubah: sync berhenti dengan kode keluar 4, `project.json` tidak disentuh, dan kodenya disebut.

Elemen orang lain yang belum ada di SKP ini tetap masuk hitungan dan disebut tiap sync, sampai SKP-nya disamakan.

## Cek RAB bareng
1. Satu orang sync. RAB di Sheet dan di viewport mode RAB ikut berubah.
2. Orang kedua membuka mode RAB, klik baris, dan elemennya menyala di 3D. Dia menulis catatan di baris itu.
3. Catatan dijawab di tempat yang sama. Yang perlu ubah model dikerjakan pemegang SKP, yang cuma harga atau volume koreksi langsung di Sheet.

## Drive
Google Drive butuh waktu beberapa detik sampai menit untuk menyalin file. Kalau dua orang sync di menit yang sama, Drive bisa membuat `project (1).json`. Sync berikutnya menyebut file itu dan tidak menulis ke Sheet sampai disamakan. Setelah data pindah ke serasa.cloud, nomor rev diberikan oleh server sehingga hal ini tidak terjadi.
