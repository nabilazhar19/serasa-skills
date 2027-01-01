# Kamus SNI

`mesin/kamus/kamus-sni.js` satu-satunya sumber angka di layar dan di suara. Isinya angka, rumus, dan nomor pasal dengan kata-kata sendiri. Teks atau PDF SNI tidak pernah disimpan di skill atau GitHub.

## Cara pakai

- Di `sop.js`: `'{lewatan:16,250}'` jadi "92 cm", `'{lewatan:16,250|kali}'` jadi "58D". Nama yang tidak ada bikin pemeriksa gagal.
- Ukuran benda 3D ikut kamus juga. Resep kolom menolak ukuran yang melewati batas, jadi gambarnya tidak bisa beda dengan aturannya.
- Fakta yang dipakai tapi tidak tampil sebagai angka ditulis di `dasar: ['sambungKolom']`.

## Status

`cek19: false` artinya angkanya baru dibaca dari edisi 2013, belum dicocokin ke SNI 2847:2019 yang berlaku. Selama masih begitu, `cek-sop` menulis TAHAN dan SOP-nya tidak lanjut ke naskah. Begitu pasal 2019-nya dibaca langsung, betulkan angkanya kalau beda, lalu ubah jadi `cek19: true`. Jangan mengubah tanda ini dari ingatan atau dari blog.

## Fakta yang ada

| Nama (argumen) | Isi |
|---|---|
| `ekorKait:dS` | ekor kait 135°, 6 kali diameter, minimal 7,5 cm |
| `tekukSengkang:dS`, `tekukUtama:d` | diameter dalam tekukan |
| `kait90:d` | ekor kait 90° besi utama, 12 kali diameter |
| `selimut:elemen,kena` | elemen kolom, balok, pelat, dinding. kena: dalam, cuaca, tanah |
| `sengkangUjung:b,d,hx`, `sengkangTengah:d`, `panjangUjung:h,Hn` | kolom rangka khusus, mm |
| `sengkangUjungM:b,dU,dS`, `sengkangBiasa:b,dU,dS` | kolom rangka menengah, kolom biasa |
| `lewatan:d,K,fy`, `selangSeling:d,K,fy` | panjang sambungan kelas B, geser minimal |
| `sengkangBalokUjung:dEf,d`, `sengkangPertama`, `sambungBalok:h`, `sengkangSambungBalok:dEf`, `kaitBalok:d,K,fy` | balok rangka khusus |
| `spasiPelat:h,arah`, `pipaPelat:h`, `pipaKolom` | pelat dan pipa |
| `rawat` | lama rawat beton |
| `beratBesi:d`, `beratBatang:d,L`, `warnaUjung:kelas`, `nominal:d` | besi datang, SNI 2052 |
| tanpa angka: `bengkokLagi`, `bengkokDingin`, `sambungKolom`, `duaMenerus`, `siarLantai`, `siarBersih`, `tambahAir`, `bongkarPenopang`, `capBesi` | pakai di `dasar` |

Angka `lewatan` memakai rumus ringkas. Kalau gambar struktur punya tabel dari perencana, tabel itu yang dipakai dan sumbernya ditulis di `dasarLain`.

## Nambah fakta

Baca naskah SNI-nya langsung, catat nomor pasal dan edisi, tulis satu baris di `F` dengan kata-kata sendiri, jalankan `cek-sop` pada SOP yang memakainya. Kalau SNI-nya tidak ketemu, bilang ke user dan jangan diisi angka kebiasaan lapangan.

Sheet SOP SERASA (tautannya di `katalog/pribadi.js`) dipakai buat urutan langkah, bukan buat angka. Yang beda dengan SNI sudah dicatat di `beda` pada berkas yang sama.
