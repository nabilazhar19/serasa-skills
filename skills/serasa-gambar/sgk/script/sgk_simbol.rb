# SGK simbol + kop. Ukuran mm kertas.
module SGK
  # as: lingkaran diameter 9
  def as_simbol(x, y, kode); lapis('AS') { grup { bulat(x, y, 4.5, TB[:tipis], isi: 255); teks(kode, x, y, TX[:as], j: :cc) } }; end
  def as_garis(x0, y0, x1, y1); catat(:as, x0, y0, x1, y1); lapis('AS') { garis(x0, y0, x1, y1, TB[:tipis], pola: :titik, ps: 1.4, c: 60) }; end

  # kepala potongan/tampak: lingkaran + segitiga arah. arah :atas :bawah :kiri :kanan
  def mata(x, y, kode, lembar, arah, o = {})
    r = 4.2; v = { atas: [0, -1], bawah: [0, 1], kiri: [-1, 0], kanan: [1, 0] }[arah]; n = [-v[1], v[0]]; k = r * 1.414
    grup { poli([[x + v[0] * k, y + v[1] * k], [x + n[0] * k, y + n[1] * k], [x - n[0] * k, y - n[1] * k]], TB[:tipis], isi: 90)
      bulat(x, y, r, TB[:sedang], isi: 255); garis(x - r, y, x + r, y, TB[:tipis]); teks(kode, x, y - 1.75, 2.4, j: :cc); teks(lembar, x, y + 1.55, 1.45, j: :cc) }
  end
  # garis potong lengkap: mendatar (y tetap) atau tegak (x tetap). kepala di p0, bendera di p1
  def garis_potong(x0, y0, x1, y1, kode, lembar, arah, celah = nil) # celah [a, b]: putus di antara dua posisi supaya tidak memotong rantai dimensi
    v = { atas: [0, -1], bawah: [0, 1], kiri: [-1, 0], kanan: [1, 0] }[arah]
    sg = [[x0, y0, x1, y1]]
    (sg = x0 == x1 ? [[x0, y0, x0, celah.min], [x0, celah.max, x0, y1]] : [[x0, y0, celah.max, y0], [celah.min, y0, x1, y0]]) if celah
    sg.each { |q| catat(:potong, *q); garis(*q, TB[:potong], pola: :potong, ps: 2.6) }
    kx, ky = x0 + v[0] * 7, y0 + v[1] * 7; garis(x0, y0, x0 + v[0] * 2.8, y0 + v[1] * 2.8, TB[:potong]); mata(kx, ky, kode, lembar, arah)
    s = y0 == y1 ? [x1 > x0 ? -1 : 1, 0] : [0, y1 > y0 ? -1 : 1]
    poli([[x1, y1], [x1 + v[0] * 6, y1 + v[1] * 6], [x1 + s[0] * 1.9, y1 + s[1] * 1.9]], TB[:sedang], isi: 90)
  end
  def mata_tampak(x, y, kode, lembar, arah); mata(x, y, kode, lembar, arah); end
  # tanda detail: kotak membulat strip-titik + huruf
  def detail(x0, y0, x1, y1, kode, lembar, tx, ty)
    grup { r = 2; ps = [[x1 - r, y0 + r, 90, 0], [x1 - r, y1 - r, 0, -90], [x0 + r, y1 - r, -90, -180], [x0 + r, y0 + r, 180, 90]].flat_map { |x, y, a, b| (0..4).map { |i| t = (a + (b - a) * i / 4.0) * Math::PI / 180; [x + r * Math.cos(t), y - r * Math.sin(t)] } }
      poli(ps, TB[:potong], pola: :potong, ps: 1.6); cx = tx > x1 ? x1 : (tx < x0 ? x0 : (x0 + x1) / 2); garis(cx, ty, tx, ty, TB[:tipis])
      bulat(tx, ty, 3.6, TB[:sedang], isi: 255); garis(tx - 3.6, ty, tx + 3.6, ty, TB[:tipis]); teks(kode, tx, ty - 1.5, 2.0, j: :cc); teks(lembar, tx, ty + 1.4, 1.2, j: :cc) }
  end

  # level
  def ffl_denah(x, y, nama, lv) # nama ruang + kotak level
    grup { teks(nama, x, y - 2.3, TX[:sub], j: :cc, latar: true); kotak(x - 8, y, x + 8, y + 3.6, TB[:tipis], isi: 255); teks("FFL.#{lv}", x, y + 1.8, TX[:label], j: :cc) }
  end
  def lv_potong(x, y, nama, lv) # segitiga di atas garis lantai
    grup { poli([[x, y], [x - 1.5, y - 2.1], [x + 1.5, y - 2.1]], TB[:tipis], isi: 255); w = [nama.length * 1.25, 9].max
      garis(x - w / 2, y - 2.1, x + w / 2, y - 2.1, TB[:tipis]); teks(lv, x, y - 3.6, TX[:label], j: :cc, latar: true); teks(nama, x, y - 6.6, TX[:label], j: :cc, latar: true) }
  end
  def ch(x, y, lv); grup { poli([[x, y], [x - 1.5, y + 2.1], [x + 1.5, y + 2.1]], TB[:tipis], isi: 255); garis(x - 7, y + 2.1, x + 7, y + 2.1, TB[:tipis]); teks("CH.#{lv}", x, y + 3.8, TX[:label], j: :cc, latar: true) }; end
  def lv_garis(x0, x, y, nama, lv, o = {}) # garis level + lingkaran seperempat
    ty = y + (o[:dy] || 0); catat(:peil, x0, y, x, y)
    grup { garis(x0, y, x, y, TB[:tipis], pola: :titik, ps: 1.4, c: 60); (garis(x, y, x + 4, ty, TB[:tipis]); garis(x + 4, ty, x + 6, ty, TB[:tipis])) if ty != y; cx = x + (ty == y ? 1.8 : 7.8)
      bulat(cx, ty, 1.8, TB[:tipis], isi: 255); [[90, 180], [270, 360]].each { |a, b| poli([[cx, ty]] + (0..6).map { |i| t = (a + (b - a) * i / 6.0) * Math::PI / 180; [cx + 1.8 * Math.cos(t), ty - 1.8 * Math.sin(t)] }, nil, isi: 60) }
      teks(nama, cx + 3, ty - 1.7, TX[:label], j: :cl); garis(cx + 1.8, ty, cx + 27, ty, TB[:tipis]); teks(lv, cx + 3, ty + 1.8, TX[:label], j: :cl) }
  end
  def beda_tinggi(x, y, t, tegak = false) # beda tinggi lantai
    grup { if tegak then garis(x, y - 2, x, y, TB[:sedang]); garis(x, y, x + 1, y, TB[:sedang]); garis(x + 1, y, x + 1, y + 2, TB[:sedang]) else garis(x - 2, y, x, y, TB[:sedang]); garis(x, y, x, y + 1, TB[:sedang]); garis(x, y + 1, x + 2, y + 1, TB[:sedang]) end
      teks(t, tegak ? x + 2 : x, tegak ? y : y - 1.8, TX[:kecil], j: tegak ? :cl : :cc) }
  end

  # kode material: W dinding segitiga, F lantai segi enam, C plafon lingkaran, R/WP atap kotak
  def kode(x, y, k, arah = :atas, jenis = nil)
    jenis ||= { 'F' => :lantai, 'C' => :plafon, 'R' => :atap }[k[0]] || :dinding
    grup { case jenis
      when :dinding
        v = { atas: [0, -1], bawah: [0, 1], kiri: [-1, 0], kanan: [1, 0] }[arah]; n = [-v[1], v[0]]
        poli([[x + v[0] * 3.3, y + v[1] * 3.3], [x - v[0] * 1.9 + n[0] * 3.3, y - v[1] * 1.9 + n[1] * 3.3], [x - v[0] * 1.9 - n[0] * 3.3, y - v[1] * 1.9 - n[1] * 3.3]], TB[:tipis], isi: 255)
      when :lantai then poli((0..5).map { |i| t = i * Math::PI / 3 + Math::PI / 6; [x + (k.length > 4 ? 3.6 : 2.9) * Math.cos(t), y + 2.9 * Math.sin(t)] }, TB[:tipis], isi: 255)
      when :plafon then bulat(x, y, 2.6, TB[:tipis], isi: 255)
      when :atap then kotak(x - 2.9, y - 1.9, x + 2.9, y + 1.9, TB[:tipis], isi: 255) end
      teks(k, x, y, k.length > 3 ? 1.4 : 1.6, j: :cc) }
  end
  def kode_kusen(x, y, k); grup { bulat(x, y, 2.8, TB[:sedang], isi: 255); teks(k, x, y, 1.9, j: :cc, b: true) }; end
  def legenda(x, y, judul, isi, jenis, o = {}) # isi [[kode, teks]]
    yy = y; lebar = o[:n] || 58
    grup { teks(judul, x, yy, TX[:sub], j: :cl); yy += 5.6
      isi.each { |k, t| br = bungkus(t, lebar); kode(x + 3.3, yy + 0.2, k, :atas, jenis) if jenis != :kusen; kode_kusen(x + 3.3, yy, k) if jenis == :kusen; br.each_with_index { |s, i| teks(s, x + 8, yy - (br.size - 1) * 1.4 + i * 2.8, 1.75, j: :cl) }; yy += [6.4, br.size * 2.8 + 2.4].max } }
    yy
  end
  def legenda_hatch(x, y, daftar)
    yy = y; teks('NOTASI BAHAN :', x, yy, TX[:sub]); yy += 3.6
    daftar.each_with_index { |k, i| cx = x + (i % 2) * 50; cy = yy + (i / 2) * 6.4; hatch(k, [[[cx, cy], [cx + 10, cy], [cx + 10, cy + 4.6], [cx, cy + 4.6]]], TB[:sedang]); teks(HATCH[k][0], cx + 12, cy + 2.3, 1.75) }
    yy + (daftar.size / 2.0).ceil * 6.4
  end
  def bungkus(t, n); l = ['']; t.split(' ').each { |w| (l.last.length + w.length + 1 > n && !l.last.empty?) ? l << w : l[-1] = (l.last + ' ' + w).strip }; l; end

  def utara(x, y, r = 7)
    grup { bulat(x, y, r, TB[:sedang]); poli([[x, y - r], [x - r * 0.5, y + r * 0.78], [x, y + r * 0.42]], TB[:tipis], isi: 40); poli([[x, y - r], [x + r * 0.5, y + r * 0.78], [x, y + r * 0.42]], TB[:tipis], isi: 255); teks('U', x, y - r - 2.4, 3.0, j: :cc, b: true) }
  end
  def sp(x, y, dx = 1, dy = 1); grup { bulat(x, y, 0.55, TB[:sedang]); [[dx, 0], [0, dy]].each { |a, b| ex, ey = x + a * 6, y + b * 6; garis(x, y, ex, ey, TB[:sedang]); n = [-b, a]; [1, -1].each { |s| garis(ex, ey, ex - a * 1.5 + n[0] * s, ey - b * 1.5 + n[1] * s, TB[:sedang]) } }; teks('SP', x + dx * 2.6, y + dy * 2, TX[:kecil], j: :cc) }; end
  def fd(x, y); grup { kotak(x - 1, y - 1, x + 1, y + 1, TB[:sedang], isi: 255); bulat(x, y, 0.7, TB[:tipis]); teks('FD', x - 3, y, TX[:kecil], j: :cc, latar: true) }; end
  def miring(x, y, sudut, t = nil, p = 9) # arah air / kemiringan
    a = sudut * Math::PI / 180; d = [Math.cos(a), -Math.sin(a)]; n = [-d[1], d[0]]
    grup { garis(x, y, x + d[0] * p, y + d[1] * p, TB[:sedang]); poli([[x + d[0] * p, y + d[1] * p], [x + d[0] * (p - 2) + n[0] * 0.7, y + d[1] * (p - 2) + n[1] * 0.7], [x + d[0] * (p - 2) - n[0] * 0.7, y + d[1] * (p - 2) - n[1] * 0.7]], TB[:tipis], isi: 0)
      u = n[1] > 0 ? -2.2 : 2.2; teks(t, x + d[0] * p / 2 + n[0] * u, y + d[1] * p / 2 + n[1] * u, TX[:kecil], j: :cc) if t }
  end
  def naik(x, y, x1, y1); grup { bulat(x, y, 0.8, TB[:tipis], isi: 255); e = garis(x, y, x1, y1, TB[:tipis], ujung: LS::ARROW_OPEN_ARROW_90, us: 1.5); teks('NAIK', x - 5, y, TX[:label], j: :cc) }; end

  # leader: titik di benda, siku, teks
  def leader(px, py, tx, ty, t, o = {})
    kn = tx > px; br = t.split("\n")
    @nld = (@nld || 0) + 1
    grup { bulat(px, py, 0.45, nil, isi: 0); ps = o[:lurus] ? [[px, py], [tx, ty]] : [[px, py], [px, ty], [tx, ty]]; ps = o[:via].unshift([px, py]) + [[tx, ty]] if o[:via]
      ps = ps.each_with_index.reject { |p, i| i > 0 && p == ps[i - 1] }.map(&:first); ps.each_cons(2) { |a, b| garis(*a, *b, TB[:tipis]); catat(:leader, *a, *b) }
      br.each_with_index { |s, i| teks(s, tx + (kn ? 1 : -1), ty + i * 2.9 - (br.size - 1) * 1.45, o[:h] || TX[:label], j: kn ? :cl : :cr) } }
  end
  def judul(x, y, t, skala, o = {}) # judul gambar bergaris bawah + skala
    lapis('TEKS') { grup { teks(t, x, y, TX[:judul], j: :cl); w = o[:w] || t.length * 2.75 + 1; garis(x, y + 2.9, x + w, y + 2.9, TB[:potong]); teks(skala.is_a?(Numeric) ? "SKALA 1 : #{skala}" : "TANPA SKALA", x, y + 5.2, TX[:label], j: :cl) } }
  end

  # ---------------------------------------------------------------- kop A3 landscape, strip kanan
  # f: proyek, pemilik, konsultan, alamat, arsitek, struktur, kontraktor, logo dan logo_kontraktor (path PNG), alamat_kontraktor, judul, skala, nomor, rev, untuk, kode, tgl, perbaikan [[isi, tgl], ...]
  # susun_judul: [[baris, ...], tinggi] dari lembar.susun_kop. Kalau ada, judul tidak dibungkus lagi di sini, jadi sama dengan pratinjaunya
  def kop(f)
    l, a, r, b = BINGKAI; x = KX; y = ->(mm) { b - mm }; tb = TB[:lihat]; hl = TB[:hatch]
    lapis('KOP') do
      grup do
        kotak(l, a, r, b, TB[:potong]); garis(x, a, x, b, TB[:potong])
        tt = [0, 10.1, 13.3, 26.0, 44.0, 72.0, 85.3, 96.4, 137.8, 151.5, 168.5]   # batas baris dari bawah
        [13.3, 26.0, 44.0, 72.0, 85.3, 96.4, 137.8, 151.5, 168.5, 200.4].each { |h| garis(x, y[h], r, y[h], tb) }; garis(x, y[10.1], r, y[10.1], hl)
        lb = ->(s, h, xx = x + 1) { teks(s, xx, y[h - 1.9], 1.6, j: :cl) }
        teks('CATATAN :', x + 1, a + 2.2, 1.6)
        # tabel perbaikan
        (0..7).each { |i| garis(x, y[200.4 - (i + 1) * 3.2], r, y[200.4 - (i + 1) * 3.2], hl) }; x1, x2 = x + 24.2, x + 35.5
        [x1, x2].each { |q| garis(q, y[200.4], q, y[168.5], hl) }; [['PERBAIKAN', (x + x1) / 2], ['TGL', (x1 + x2) / 2], ['PARAF', (x2 + r) / 2]].each { |s, q| teks(s, q, y[171.4], 1.6, j: :cc) }
        (f[:perbaikan] || []).each_with_index { |(s, t), i| teks(s.to_s, x + 0.8, y[176.4 + i * 3.2], 1.45, j: :cl); teks(t.to_s, (x1 + x2) / 2, y[176.4 + i * 3.2], 1.3, j: :cc) }   # lembar yang berubah sesudah setnya keluar
        lb['PROYEK :', 168.5]; lb['PEMILIK :', 151.5]; lb['KONSULTAN :', 137.8]; lb['ARSITEK :', 96.4]; lb['STRUKTUR :', 85.3]; lb['KONTRAKTOR :', 72.0]; lb['JUDUL GAMBAR :', 44.0]
        lb['SKALA', 26.0]; xs = x + 28; garis(xs, y[26], xs, y[13.3], hl); garis(xs + 4.5, y[26], xs + 4.5, y[13.3], hl); 4.times { |i| garis(xs, y[26 - i * 3.175], r, y[26 - i * 3.175], hl) if i > 0; teks('TGL', xs + 2.25, y[26 - i * 3.175 - 1.6], 1.2, j: :cc) }
        xa, xb = x + 17.5, x + 30.5; [xa, xb].each { |q| garis(q, y[13.3], q, b, hl) }; [['DIKELUARKAN UNTUK', (x + xa) / 2], ['KODE GAMBAR', (xa + xb) / 2], ['NO. GAMBAR', (xb + r) / 2]].each { |s, q| teks(s, q, y[11.7], 1.3, j: :cc) }
        garis(x, y[3.3], xa, y[3.3], hl); garis(xb, y[3.3], r, y[3.3], hl); teks("TGL  #{f[:tgl]}", x + 1, y[1.6], 1.4)
      end
      c = (x + r) / 2; m = ->(s, yy, h, o = {}) { next if s.to_s.empty?; maks = o.delete(:maks); br = nil; loop { br = s.include?("\n") ? s.split("\n") : bungkus(s, (54 / h).floor); break if !maks || br.size * h * 1.6 <= maks || h <= 1.85; h -= 0.1 }; br.each_with_index { |q, i| teks(q, c, yy + (i - (br.size - 1) / 2.0) * h * 1.6, h, { j: :cc }.merge(o)) } }
      m[f[:proyek], y[158.2], 2.9]; m[f[:pemilik], y[143.2], 2.6]; m[f[:konsultan], y[117.5], 2.5]; m[f[:alamat], y[108], 1.7]
      m[f[:arsitek], y[89.2], 2.3]; m[f[:struktur], y[77.2], 2.3]; m[f[:kontraktor], y[57], 2.3]; m[f[:alamat_kontraktor], y[52], 1.7]; jb, jh = f[:susun_judul]; jb ? jb.each_with_index { |q, i| teks(q, c, y[33.2] + (i - (jb.size - 1) / 2.0) * jh * 1.6, jh, j: :cc) } : m[f[:judul], y[33.2], 3.0, { maks: 11 }]; teks(f[:skala].to_s, x + 14, y[19.5], 2.4, j: :cc)
      teks(f[:nomor].to_s, (x + 30.5 + r) / 2, y[6.8], 2.1, j: :cc); teks("REV. : #{f[:rev] || '-'}", x + 31.2, y[1.6], 1.5); teks(f[:untuk].to_s, x + 8.75, y[6.7], 1.6, j: :cc); teks(f[:kode].to_s, x + 24, y[6], 2.0, j: :cc)
      [[f[:logo], 126.0], [f[:logo_kontraktor], 63.5]].each do |g, q| # lebar tetap 29 mm, tingginya ikut perbandingan gambarnya
        next if g.to_s.empty?
        a, b2 = File.binread(g, 8, 16).unpack('N2'); t = 29.0 * b2 / a; taruh Layout::Image.new(g, ab(c - 14.5, y[q] - t / 2, c + 14.5, y[q] + t / 2))
      end
    end
  end

  # ---------------------------------------------------------------- viewport model
  # scene: nama scene; jangkar: [titik 3D dunia, [x,y] kertas]; bingkai: [x0,y0,x1,y1]
  def jendela(skp, scene, skala, bingkai, jangkar)
    v = Layout::SketchUpModel.new(skp, ab(*bingkai)); lapis('MODEL') { @d.add_entity(v, layer(@ly), @pg) }
    i = v.scenes.index(scene) or raise "scene #{scene} tidak ada di file tersimpan"
    v.current_scene = i; v.render_mode = Layout::SketchUpModel::VECTOR_RENDER; v.scale = 1.0 / skala; v.preserve_scale_on_resize = true; v.line_weight = TB[:lihat] * 72 / 25.4; v.display_background = false
    p = v.model_to_paper_point(jangkar[0]); q = pt(*jangkar[1]); dv = [q.x - p.x, q.y - p.y]
    v.transform!(Geom::Transformation2d.translation(Geom::Vector2d.new(*dv)))
    p = v.model_to_paper_point(jangkar[0]); raise "jangkar meleset #{p.x - q.x}" if (p.x - q.x).abs > 0.002 || (p.y - q.y).abs > 0.002
    v.render if v.render_needed?
    v
  end
end
