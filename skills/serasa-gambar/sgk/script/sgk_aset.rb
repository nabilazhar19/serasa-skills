# SGK aset: detail baku yang ukurannya tinggal diisi. Diambil dari DED Rumah Pegawai Cisarua Rev2, tambah detail baru di sini.
module SGK
  # koordinat gambar detail: (0,0) model ada di (ox, oy) kertas, satuan model mm
  def kertas(ox, oy, s = 50, mx = 1); @ox = ox.to_f; @oy = oy.to_f; @sk = s.to_f; @mx = mx; end
  def px(x); @ox + @mx * x / @sk; end
  def py(v); @oy - v / @sk; end
  def kk(l); l.map { |a, b| [px(a), py(b)] }; end
  def siku4(x0, y0, x1, y1); [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]; end
  def besi(x, z, d); lapis('GARIS POTONG') { bulat(px(x), py(z), [d / 2.0 / @sk, 0.35].max, nil, isi: 0) }; end
  def batang(*ps); lapis('GARIS POTONG') { poli(kk(ps), TB[:potong], tutup: false) }; end
  def patah(*sisi)
    sisi.each { |a, b, c, d| x0, y0, x1, y1 = px(a), py(b), px(c), py(d); l = Math.hypot(x1 - x0, y1 - y0); u = [(x1 - x0) / l, (y1 - y0) / l]; n = [-u[1], u[0]]; m = l / 2; f = ->(s, e) { [x0 + u[0] * s + n[0] * e, y0 + u[1] * s + n[1] * e] }
      lapis('GARIS POTONG') { garis(x0, y0, x1, y1, 0.5, c: 255); poli([f[-2, 0], f[m - 1.2, 0], f[m - 0.5, -2], f[m + 0.5, 2], f[m + 1.2, 0], f[l + 2, 0]], TB[:tipis], tutup: false) } }
  end

  # titik tulangan tersebar rata di tepi penampang. n = jumlah batang, dx = jumlah di sisi atas dan bawah
  def titik_besi(b, h, d, sl, ds, n, di_bawah = false)
    o = sl + ds + d / 2.0
    return (0...n).map { |i| [n == 1 ? b / 2.0 : o + (b - 2 * o) * i / (n - 1.0), o] } if di_bawah
    r = [[o, o], [b - o, o], [o, h - o], [b - o, h - o]]; s = n - 4; r.first(n) if s < 0
    pj = h >= b; k = s / 2
    (1..k).each { |i| t = i / (k + 1.0); pj ? (z = o + (h - 2 * o) * t; r << [o, z] << [b - o, z]) : (x = o + (b - 2 * o) * t; r << [x, o] << [x, h - o]) } if s > 0
    r
  end
  # penampang beton + tulangan. t: kode, nama, b, h (mm), utama, sengkang (teks), n, d, ds, selimut, bawah (true untuk latei), ket2
  def penampang(x, by, t, skala = 10)
    b, h = t[:b], t[:h]; sl = t[:selimut] || 25; ds = t[:ds] || 6; kertas(x + 14, by, skala)
    lapis('HATCH') { poli(kk(siku4(0, 0, b, h)), TB[:potong], isi: 225) }
    unless t[:bawah]
      lapis('GARIS POTONG') { poli(kk(siku4(sl, sl, b - sl, h - sl)), TB[:potong]); [1, -1].each { |s| q = sl + ds + 2; garis(px(q), py(h - q), px(q + 30 + s * 4), py(h - q - 30 + s * 4), TB[:potong]) } }
    end
    titik_besi(b, h, t[:d], sl, ds, t[:n], t[:bawah]).each { |a, c| besi(a, c, t[:d]) }
    dim(:h, by + 5, [px(0), px(b)], skala, ext: -3); dim(:v, x + 10, [py(0), py(h)], skala)
    lapis('TEKS') { teks(t[:kode], x + 2, by + 11, 2.6, b: true); teks("#{t[:nama]} #{(b / 10.0).round}/#{(h / 10.0).round}", x + 4 + lebar(t[:kode], 2.6), by + 11, 1.9)
      [t[:utama], t[:sengkang], t[:ket2]].compact.each_with_index { |q, j| teks(q, x + 2, by + 15 + j * 3.2, 1.75) } }
  end
  # barisan penampang, 6 per baris. mengembalikan y di bawah baris terakhir
  def daftar_penampang(x, y, isi, skala = 10, per = 6, jd = 'PENAMPANG')
    isi.each_slice(per) do |br|
      t = br.map { |q| q[:h] }.max / skala.to_f; by = y + t + 3; br.each_with_index { |q, i| penampang(x + i * (348.0 / per), by, q, skala) }; y = by + 27
    end
    judul(x + 2, y + 3, jd, skala); y + 12
  end
  # kolom ke sloof dan ring. o: b (lebar kolom), sloof, ring (tinggi balok), kait (panjang kait), utama, sengkang, pertama (teks jarak sengkang pertama)
  def detail_kolom(ox, oy, o = {})
    b = o[:b] || 150; hs = o[:sloof] || 200; hr = o[:ring] || 150; kt = o[:kait] || 250; sl = 25; at = 1800 + hs; kertas(ox, oy, 20); l0, l1 = -250, b + 450
    lapis('HATCH') { [siku4(l0, 0, l1, hs), siku4(0, hs, b, hs + 950), siku4(0, hs + 1050, b, at), siku4(l0, at, l1, at + hr)].each { |q| poli(kk(q), TB[:sedang], isi: 235) } }
    patah([0, hs + 950, b, hs + 950], [0, hs + 1050, b, hs + 1050], [l0, 0, l0, hs], [l1, 0, l1, hs], [l0, at, l0, at + hr], [l1, at, l1, at + hr])
    [[sl + 10, -1], [b - sl - 10, 1]].each { |x, s| batang([x + s * kt, sl], [x, sl], [x, hs + 950]); batang([x, hs + 1050], [x, at + hr - sl - 5], [x + s * kt, at + hr - sl - 5]) }
    z = hs + 50; (batang([sl, z], [b - sl, z]); z += 200) while z < hs + 940; z = hs + 1100; (batang([sl, z], [b - sl, z]); z += 200) while z < at - 20
    [sl + 13, hs - sl - 13, at + sl, at + hr - sl].each { |q| batang([l0, q], [l1, q]) }
    (l0 + 30..l1 - 20).step(200) { |x| next if x > -30 && x < b + 30; batang([x, sl + 5], [x, hs - sl - 5]); batang([x, at + sl - 5], [x, at + hr - sl + 5]) }
    dim(:v, ox - 20, [py(0), py(hs)], 20); dim(:v, ox - 20, [py(at), py(at + hr)], 20)
    cm = ->(v) { (v / 10.0).round }
    notasi(:kanan, ox + 40, [[l1 - 300, at + hr - sl - 5, "KAIT ATAS #{cm[kt]} CM KE RING BALOK"], [b - sl, hs + 1500, o[:sengkang] || 'SENGKANG 6-200'], [b - sl - 10, hs + 600, o[:utama] || '4 BESI 8'], [b - sl, hs + 50, "SENGKANG PERTAMA #{o[:pertama] || 5} CM DARI SLOOF"], [b + 200, sl, "KAIT BAWAH #{cm[kt]} CM KE SLOOF"]].map { |x, q, s| [px(x), py(q), s] }, h: 1.75)
    judul(ox - 20, oy + 8, o[:judul] || 'KOLOM KE SLOOF DAN RING', 20)
  end
  # sudut sloof atau ring dilihat dari atas. o: b (lebar balok), jangkar (panjang penjangkaran)
  def detail_sudut(ox, oy, o = {})
    b = o[:b] || 150; j = o[:jangkar] || 400; sl = 30; l = 750; kertas(ox, oy, 20)
    lapis('HATCH') { poli(kk([[0, 0], [b, 0], [b, l - b], [l, l - b], [l, l], [0, l]]), TB[:sedang], isi: 235) }; patah([0, 0, b, 0], [l, l - b, l, l])
    batang([sl, 0], [sl, l - sl], [sl + j + 25, l - sl]); batang([l, l - sl - 8], [sl + 8, l - sl - 8], [sl + 8, l - sl - 8 - j - 22]); batang([b - sl, 0], [b - sl, l - 60], [b - sl + j * 0.7, l - 60]); batang([l, l - b + sl], [60, l - b + sl], [60, l - b + sl - j * 0.7])
    (50..l - b - 60).step(200) { |z| batang([25, z], [b - 25, z]) }; (b + 50..l - 10).step(200) { |x| batang([x, l - b + 25], [x, l - 25]) }
    dim(:h, py(l) - 5, [px(0), px(sl + j + 25)], 20); dim(:v, ox - 8, [py(l - sl - 30 - j), py(l)], 20)
    lapis('NOTASI') { ["PENJANGKARAN MINIMAL #{(j / 10.0).round} CM,", 'DITEKUK 90° MENGIKUTI SUDUT'].each_with_index { |s, i| teks(s, px(b + 40), py(440 - i * 60), 1.75) } }; judul(ox - 8, oy + 18, o[:judul] || 'SUDUT SLOOF DAN RING', 20, w: 55)
  end
end
