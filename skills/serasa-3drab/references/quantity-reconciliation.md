# Rekonsiliasi volume sebelum menulis RAB

## Register sumber lokal

Simpan angka mentah sebelum pembulatan: elemen/bidang induk, ruang, pita elevasi, lapisan, batas bukaan, luas/volume, tebal, metode dan status terukur/estimasi/pending. ID teknis hanya untuk penelusuran lokal. Satu bidang fisik punya satu identitas sumber; bidang itu boleh menerima beberapa lapisan berbeda, tetapi tidak dua kali lapisan yang sama.

## Pasangan, plester dan acian

1. Tetapkan pita lantai berdasarkan elevasi fisik, bukan nama layer saja. Pisahkan dinding, pita balkon, parapet, pengaku beton, pelat dan kanopi. Profil yang diplester harus memiliki induk pasangan/beton yang jelas; jangan otomatis menyebut semua profil sebagai bata.
2. Pasangan dihitung satu kali. Plester adalah muka terbuka yang benar-benar menerima plester: sisi dalam, luar, ujung, bawah/atas yang relevan. Hapus kontak dinding-dinding, muka tertutup pelat, rangkap komponen dan pertemuan T/L. Bukaan dikurangi sekali.
3. Bila pasangan memakai volume union ÷ tebal, hasilnya **luas ekuivalen**, tidak selalu sama dengan satu muka bersih. Simpan tebal model dan tebal material anggaran secara terpisah; jangan membagi memakai tebal AHS yang berbeda dari geometri.
4. Buat neraca per lantai: pasangan, plester muka utama, tambahan ujung/profil/reveal dan pengurang kontak/tertutup. Setiap selisih terhadap dua muka harus bisa ditelusuri; sampling 100 mm adalah pendekatan, bukan bukti presisi. Jika selisih tidak terjelaskan, periksa geometri eksak/union dan batas elevasi. Jangan meratakan selisih dengan mengubah angka agar rasio tepat dua.
5. Acian mengikuti kebutuhan finishing. Area keramik boleh perlu plester tanpa acian; jangan menambah acian atau coating di bawah keramik tanpa dasar sistem. Bidang belakang panel kayu dicatat sesuai lapisan yang benar-benar dibutuhkan. Panel tidak otomatis membuktikan ada pasangan baru atau perlu semua lapisan dasar.
6. Bukaan: ukuran lubang model, ukuran kusen dan daun dapat berbeda. Gunakan ukuran yang sesuai untuk pengurang pasangan dan keliling perapihan; jangan memaksa dimensi tipe yang dikonfirmasi menjadi ukuran lubang tanpa cek. Openingan tidak boleh menduplikasi reveal yang sudah dihitung di plester/acian.

## Rumus antarpekerjaan dinding

- Bentuk satu kelompok sumber per bidang fisik dengan elevasi, ruang, sisi, material, bukaan dan luas bersih. Pada enam material finishing dalam satu ruang, buat enam baris finishing dan enam baris acuan plester untuk bagian material yang memerlukan pemetaan. Jika suatu finishing memakai substrat berbeda, catat dasar dan rumusnya.
- Kolom H finishing mengacu angka ukur di Audit atau sumber ukur yang ditautkan. Plester merujuk H finishing pada muka dan material yang sama, dengan koreksi terdokumentasi untuk lapisan berbeda. Bidang yang perlu plester dan dibiarkan tanpa finishing komersial dapat memakai luas sumber yang tercatat di Audit. Pisahkan plester cat dan bidang backsplash atau keramik, lalu urutkan ruang di dalam kelompok.
- H acian dinding mengacu H plester bila lapisan itu diperlukan. Pada bidang keramik, hilangkan baris acian atau gunakan nol jika baris dibutuhkan untuk memperlihatkan hubungan antarpekerjaan. Pisahkan acian beton, termasuk topian dan janggutan, serta plester/aci openingan. Hitung sisi luar dinding berbatas tetangga sesuai keputusan proyek per lantai dan sisi. Simpan dua sisi interior/eksterior sebagai bidang yang bisa diaudit.
- Pasangan bata/AAC mengacu baris plester sebagai dasar rekonsiliasi satu kali per dinding. Bila dua sisi plester mempunyai luas yang sama dan menutup seluruh dinding, jumlah keduanya dapat dibagi dua. Bila satu sisi tanpa plester atau kedua sisi berbeda, gunakan satu muka acuan dan koreksi area yang tercatat di Audit. Pertahankan satu identitas untuk pasangan walaupun kedua sisinya memiliki finishing berbeda.
- Tautkan rumus satu arah dari sumber ukur ke turunan. Ubah besaran umum di satu sel sumber. Pada turunan yang bergantung pada data pending, gunakan penanda status atau rumus penjaga seperti `IF(ISNUMBER(sumber);hasil;"")` agar kosong tidak terbaca sebagai volume nol. Jika semua sumber kuantitas terverifikasi, nilai nol berarti volume aktual nol atau lapisan memang tidak diperlukan.

## Estimasi dan pending

| Status | Pengisian | Verifikasi |
|---|---|---|
| Bahan usulan | Warna ungu muda sesuai [aturan FRS](frs.md) | Status bahan terpisah dari ketelitian volume, pending dan ketersediaan harga. |
| Terukur | Volume numerik atau rumus ke sumber, warna bab | Cantumkan ruang, elevasi dan asal angka. Cocokkan batas bidang atau rute dengan model/DED. |
| Estimasi | Volume sementara, H **#FFD966** | Catat asumsi, satuan dan pengaruh ke turunan. Setelah data dikonfirmasi sebagai terukur, perbarui dependensi dan pulihkan warna bab. |
| Pending volume | Baris **#FFF2CC**, E `-`, F `PENDING - alasan singkat`, H/I/J kosong | Audit D memuat nomor baris live, ruang/elevasi, objek sekitar sebagai acuan, data yang hilang, dan keputusan yang diperlukan. Tunjukkan [screenshot terarah dari model](incremental-edit.md#penelusuran-nomor-baris-ke-model) saat melaporkan pending yang menyangkut area atau objek. |
| Menunggu harga | Volume tetap tampil, I dan nilai J menunggu harga, penanda harga di I **#F4CCCC** | Audit mencatat komponen yang belum punya dasar harga. Cek subtotal parsial dan laporkan dampaknya. |

Jika satu bagian sudah terukur, anggarkan bagian itu dan batasi pending pada sisa yang datanya masih belum cukup. Periksa model, DED, register, baris terkait dan keputusan pengguna yang sudah ada sebelum menetapkan pending. Estimasi sementara perlu dasar yang bisa ditelusuri serta persetujuan atau aturan proyek yang membolehkannya. Tampilan model saja cukup untuk menunjuk lokasi. Pengisian volume tetap perlu dimensi, hitungan atau rumus yang bisa diperiksa. Jika bidang sudah tercakup, catat tautan ke baris pemilik.

## Finishing dan paket

- Acian ekspos + coating: jika acian sudah di Bab IV, Bab IX hanya coating; jangan paket aci+coating lagi.
- Panel/rangka: periksa apakah AHS mencakup rangka; jangan hitung bidang sama lagi sebagai secondary skin atau paket rangka tambahan.
- Tangga: ukur injakan/riser/bordes yang tampak setelah mengurangi tumpang tindih; jangan jumlah muka komponen tersembunyi. Tangga terputus tidak memberi dasar bentuk lanjutan; catat pending atau estimasi terpisah yang diizinkan.
- Pelat/plafon bertumpuk: identifikasi fungsi dan level, jangan dianggap lantai ketiga. Void tangga dan sekat/plafon WC memengaruhi bidang turunannya; propagasikan status estimasi.
- Teras: luas bangunan hanya memasukkan bagian beratap menurut dasar luasan yang dipakai, tetapi finishing teras fisik mencakup bagian terbuka juga. Bagi bidang tertutup/terbuka tanpa irisan dan pastikan jumlah sama dengan teras keseluruhan; harga hanya sekali.
- Waterproofing: pisahkan lantai dan upturn, kurangi pintu, bedakan kamar mandi, balkon, dak, planter dan talang. Verifikasi lapisan yang termasuk paket lain.
- Plint memakai panjang bersih pertemuan lantai dan dinding, dikurangi bukaan dan zona tanpa plint sesuai desain. Pisahkan area basah jika plint khusus diperlukan. Cat plafon hanya memakai bidang yang dialokasikan sebagai plafon sesuai model atau RCP.
- Sanitari/MEP yang belum dimodelkan: jumlah WC yang disetujui bukan ukuran sekat terverifikasi. Nyatakan dasar dimensi, rute dan titik secara singkat di Audit, tandai kuantitas turunannya, catat benturan dengan tangga jika belum selesai.
- MEP: pakai legenda dan trase DED untuk hitungan titik, ukuran pipa, dan sistem. Cocokkan posisi unit di model untuk panjang aktual. Untuk AC, ukur drain dari setiap unit indoor ke elevasi atau titik buangan yang ditetapkan dan refrigeran dari unit indoor ke outdoor melalui rute yang direncanakan. Catat segmen vertikal dan horizontal. Pisahkan penyediaan jalur dan stopkontak khusus dari unit ketika lingkupnya berbeda.
- Atap dengan material pakai ulang: pisahkan pembongkaran selektif, sortir dan penyimpanan, jumlah material layak, pembelian material baru, dan upah pasang seluruh luasan. Pembelian mengikuti kebutuhan dikurangi stok layak setelah kerusakan. Catat luas terpasang dan cadangan pembelian di Audit. Persentase material selamat berlaku menurut proyek.
- Tentukan lingkup built-in, vegetasi, secondary skin, dan perangkat milik pengguna dari arahan proyek. Jika panel yang terlihat adalah daun pintu, ukur dan anggarkan pada paket bukaan. Catat pengecualian dalam register cakupan.

## Gerbang sebelum write

Bukan hanya `error=0`: cocokkan register sumber dengan baris RAB per lapisan, area lantai dan paket. Hilangnya item karena penamaan/filter sama pentingnya dengan hitung ganda. Simpan selisih mentah, pembulatan dan penjelasan singkat; jangan menyembunyikan ketidakpastian di angka total.
