# Laporan hasil

Sumber: `T results --project DIR` (ringkasan tiap tab yang sudah dijalankan) + yang tampil di viewport. Gaya mengikuti laporan bioklimatik Serasa: kalimat kesimpulan dulu, angka kunci, ruang bermasalah, lalu rekomendasi iterasi. Bahasa Indonesia ringkas, nama ruang sesuai denah, tanpa id teknis/`Group#`.

## Susunan
1. **Konteks:** proyek, model (nama file SKP + tanggal ekspor), lokasi & EPW, arah utara (dikonfirmasi atau asumsi), hari desain, skenario bukaan.
2. **Per tab** (yang dijalankan saja):
   - Matahari: ruang yang kena sinar langsung + jamnya, luas lantai tersinari.
   - Permukaan: permukaan terpanas (luar/dalam) + jam, sisi dalam atap/plafon.
   - Operative: n dari N ruang di atas batas, ruang terpanas + suhu maks + rentang jam tidak nyaman, rata-rata harian. Sebutkan batas nyaman yang dipakai.
   - Cahaya: DF rata-rata, ruang gelap (< 1%) dan sangat terang (> 5%), % area ≥ 150 lux.
   - Angin: arah & kecepatan dominan, ruang yang dimasuki angin, ruang udara diam, ACH (catat: formula, optimistis bila site tertutup), ruang ventilasi silang.
   - Energi: OTTV (≤ 35), RTTV (≤ 35), kWh/th, IKE.
3. **Rekomendasi iterasi:** dikaitkan ke penyebab (atap/skylight, orientasi bukaan, peneduh, ventilasi silang, roster) dan ruang terkait. Usulkan 1–3 iterasi yang bisa diuji di SKP.
4. **Batasan:** indikatif; tetangga/vegetasi yang tidak dimodelkan; konstruksi default; utara/EPW bila belum dikonfirmasi.
5. Link `http://localhost:8766` dan gambar PNG bila dibuat.

## Cek kewajaran
Sebelum melapor, periksa. Bila ada yang ganjil, telusuri penyebabnya (klasifikasi, nama ruang, ruang tergabung/terpecah, utara, EPW) dan jelaskan atau perbaiki lewat koreksi. Jangan mengubah skill.
- Suhu operative > 45 °C atau < 18 °C di iklim tropis → ruang kecil tertutup tanpa bukaan, kaca salah kelas, atau ruang tergabung dengan void/skylight.
- Ruang < 1 m² atau > 80 m² tanpa sebab jelas → deteksi ruang (pintu/bukaan di model, `abaikan` yang keliru).
- Jumlah ruang jauh dari denah → laporkan ruang yang hilang/tergabung.
- DF = 0 di ruang berjendela → kaca berkelas salah atau VLT konstruksi.
- OTTV < 5 atau > 80 W/m² → orientasi utara atau kelas kaca/dinding.
- Level FFL di luar dugaan → Tag yang ikut ekspor.
- Permukaan > 75 °C → konstruksi/kelas salah.
