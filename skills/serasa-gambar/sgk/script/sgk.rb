# SGK: Standar Gambar Kerja Serasa untuk LayOut, dijalankan dari SketchUp (Ruby).
# Semua ukuran kertas dalam mm, titik 0,0 di kiri atas lembar. Isi: gaya garis, teks, hatch vektor, dimensi, simbol, kop.
require 'json'
require 'digest'
load File.join(File.dirname(__FILE__), 'sgk_potong.rb')
module SGK
  # tebal garis, tinggi huruf, dan urutan layer cuma ada di satu tempat: sgk/standar.json. Python (kertas.py) baca file yang sama
  F_STD = File.join(File.dirname(File.expand_path(__FILE__)), '..', 'standar.json')
  STD = JSON.parse(File.read(F_STD, encoding: 'UTF-8'))
  extend self
  P2 = Geom::Point2d
  W, H = 420.0, 297.0
  BINGKAI = [10.0, 6.5, 413.5, 290.5]      # kiri, atas, kanan, bawah
  KX = 370.0                               # sisi kiri kop
  # tebal garis (mm)
  TB = { hatch: 'arsir', tipis: 'bantu', sedang: 'sedang', lihat: 'lihat', besi: 'besi', kusen: 'kusen', potong: 'potong', tebal: 'tanah' }.transform_values { |k| STD['garis'].fetch(k) }
  FONT = 'Arial Narrow'
  # tinggi huruf kapital (mm)
  TX = { kecil: 'kecil', dim: 'ukuran', label: 'label', sub: 'sub', judul: 'judul', as: 'as' }.transform_values { |k| STD['huruf'].fetch(k) }
  LAYERS = STD['lapis']
  LS = Layout::Style

  # ---------------------------------------------------------------- dokumen
  def baru
    @d = Layout::Document.new
    pi = @d.page_info; pi.width = W / 25.4; pi.height = H / 25.4
    pi.left_margin = pi.right_margin = pi.top_margin = pi.bottom_margin = 0.0
    @d.units = Layout::Document::DECIMAL_MILLIMETERS; @d.precision = 1.0
    @d.grid_snap_enabled = false; @d.render_mode_override = Layout::SketchUpModel::VECTOR_RENDER rescue nil
    @d.layers.first.name = LAYERS[0]; LAYERS[1..].each { |n| @d.layers.add(n, false) }
    @pg = @d.pages.first; @ly = 'NOTASI'; @kump = nil; mulai_cek; @d
  end

  def buka(path); @d = Layout::Document.open(path); @pg = @d.pages.first; @ly = 'NOTASI'; @kump = nil; @d; end
  def doc; @d; end
  def halaman(nama, baru = true); @pg = baru ? @d.pages.add(nama) : @d.pages.first; @pg.name = nama; mulai_cek; @pg; end
  def lapis(n) lama = @ly; @ly = n; r = yield; @ly = lama; r; end
  def layer(n); @d.layers.find { |l| l.name == n } or raise "layer #{n}"; end
  def pt(x, y); P2.new(x / 25.4, y / 25.4); end
  def ab(x0, y0, x1, y1); Geom::Bounds2d.new(x0 / 25.4, y0 / 25.4, (x1 - x0) / 25.4, (y1 - y0) / 25.4); end
  def warna(c); c.is_a?(Sketchup::Color) ? c : Sketchup::Color.new(*(c.is_a?(Array) ? c : [c, c, c])); end

  def taruh(e)
    if @kump then @kump << e else @d.add_entity(e, layer(@ly), @pg) end
    e
  end

  # kumpulkan entitas lalu jadikan satu grup
  def grup
    lama = @kump; @kump = []; yield; isi = @kump; @kump = lama
    return nil if isi.empty?
    return taruh(isi[0]) if isi.size == 1
    g = Layout::Group.new(isi); taruh(g)
  end

  # garis: :penuh, :putus, :titik (strip titik untuk as), :potong
  POLA = { penuh: LS::STROKE_PATTERN_SOLID, putus: LS::STROKE_PATTERN_DASH, titik: LS::STROKE_PATTERN_CENTER, potong: LS::STROKE_PATTERN_DASH_DOT }
  def gaya(e, w, o = {})
    s = e.style
    if w then s.stroked = true; s.stroke_width = w * 72 / 25.4; s.stroke_color = warna(o[:c] || 0)
      if o[:pola] && o[:pola] != :penuh then s.stroke_pattern = POLA[o[:pola]]; s.stroke_pattern_scale = o[:ps] || 1.0 end
    else s.stroked = false end
    if o[:isi] then s.solid_filled = true; s.fill_color = warna(o[:isi]) else s.solid_filled = false end
    s.pattern_filled = false
    s.end_arrow_type = o[:ujung] if o[:ujung]; s.end_arrow_size = o[:us] if o[:us]
    e.style = s; e
  end

  # LayOut nolak ruas yang panjangnya nol, jadi titik kembar yang berurutan dibuang dulu
  def sama?(a, b); (a[0] - b[0]).abs < 0.005 && (a[1] - b[1]).abs < 0.005; end
  def garis(x0, y0, x1, y1, w = TB[:tipis], o = {}); return if sama?([x0, y0], [x1, y1]); taruh gaya(Layout::Path.new(pt(x0, y0), pt(x1, y1)), w, o); end
  def poli(ps, w = TB[:sedang], o = {})
    ps = ps.each_with_object([]) { |p, h| h << p if h.empty? || !sama?(p, h[-1]) }; ps.pop if ps.size > 2 && o.fetch(:tutup, true) && sama?(ps[0], ps[-1]); return if ps.size < 2 || (ps.size == 2 && !w); o = o.merge(tutup: false) if ps.size == 2
    e = Layout::Path.new(pt(*ps[0]), pt(*ps[1])); ps[2..].each { |p| e.append_point(pt(*p)) }
    e.close if o.fetch(:tutup, true); taruh gaya(e, w, o)
  end
  def kotak(x0, y0, x1, y1, w = TB[:tipis], o = {}); poli([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], w, o); end
  def bulat(x, y, r, w = TB[:tipis], o = {}); taruh gaya(Layout::Ellipse.new(ab(x - r, y - r, x + r, y + r)), w, o); end
  # banyak garis pendek jadi satu grup (arsir, nat, rumput), dan titik tersebar (pasir, screed, koral). Dikirim kertas.py
  def banyak(ruas, w = TB[:hatch], o = {}); grup { ruas.each { |a, b, c, d| garis(a, b, c, d, w, o) } }; end
  def taburan(ps, r = 0.1, o = {}); grup { ps.each { |x, y| garis(x - r, y, x + r, y, r * 2, o) } }; end
  def busur(x, y, r, a0, a1, w = TB[:tipis], o = {}) # derajat, berlawanan jarum jam dilihat di kertas
    n = [((a1 - a0).abs / 5.0).ceil, 4].max
    poli((0..n).map { |i| t = (a0 + (a1 - a0) * i / n.to_f) * Math::PI / 180; [x + r * Math.cos(t), y - r * Math.sin(t)] }, w, { tutup: false }.merge(o))
  end

  # ---------------------------------------------------------------- teks
  JG = { tl: Layout::FormattedText::ANCHOR_TYPE_TOP_LEFT, tc: Layout::FormattedText::ANCHOR_TYPE_TOP_CENTER, tr: Layout::FormattedText::ANCHOR_TYPE_TOP_RIGHT,
         cl: Layout::FormattedText::ANCHOR_TYPE_CENTER_LEFT, cc: Layout::FormattedText::ANCHOR_TYPE_CENTER_CENTER, cr: Layout::FormattedText::ANCHOR_TYPE_CENTER_RIGHT,
         bl: Layout::FormattedText::ANCHOR_TYPE_BOTTOM_LEFT, bc: Layout::FormattedText::ANCHOR_TYPE_BOTTOM_CENTER, br: Layout::FormattedText::ANCHOR_TYPE_BOTTOM_RIGHT }
  def lebar(s, h); s.to_s.each_char.sum { |c| (STD['lebar'][c.upcase] || 0.7) * (c =~ /[[:lower:]]/ ? 0.92 : 1) } * h; end   # sama dengan lebar() di kertas.py
  # kotak tulisan LayOut: tepi samping 0,889 mm, naik dan turun hurufnya dibulatkan ke titik penuh. Diukur dari PDF LayOut, 30 Des 2026
  def tepi_huruf(h); fs = h / 0.716 * 72 / 25.4; [0.889, (0.9355 * fs).round * 25.4 / 72, (0.2119 * fs).round * 25.4 / 72]; end
  # x, y = tepi hurufnya, bukan tepi kotaknya: t atas huruf kapital, b garis dasar, c tengah huruf
  def teks(s, x, y, h = TX[:label], o = {})
    jk = (o[:j] || :cl).to_s; s = s.to_s; s = s.upcase unless o[:asli]; return if s.empty?   # standar: huruf kapital semua
    m, na, tu = tepi_huruf(h); dx = { 'l' => -m, 'c' => 0.0, 'r' => m }[jk[1]]; dy = { 't' => h - na, 'c' => (h + tu - na) / 2, 'b' => tu }[jk[0]]
    e = Layout::FormattedText.new(s, pt(x + dx, y + dy), JG[jk.to_sym]); st = e.style
    st.font_family = FONT; st.font_size = h / 0.716 * 72 / 25.4; st.text_bold = !!o[:b]; st.text_color = warna(o[:c] || 0)
    st.text_alignment = { 'l' => LS::ALIGN_LEFT, 'c' => LS::ALIGN_CENTER, 'r' => LS::ALIGN_RIGHT }[jk[1]]
    st.text_underline = LS::UNDERLINE_SINGLE if o[:u]
    st.stroked = false; st.solid_filled = false
    e.apply_style(st) rescue (e.style = st)
    wl = lebar(s, h); x0 = { 'l' => x, 'c' => x - wl / 2, 'r' => x - wl }[jk[1]]; y0 = { 't' => y, 'c' => y - h / 2, 'b' => y - h }[jk[0]]
    (@tks ||= []) << [s, x0, y0, x0 + wl, y0 + h, @ly, caller_locations(1, 4).any? { |c| c.label.to_s =~ /kop/ }] unless o[:rot]
    isi = [e]; if o[:latar] # kotak putihnya digambar sendiri, mepet huruf. Isian bawaan LayOut kelebihan 0,9 mm di samping dan mutusin garis di dekatnya
      q = 0.25 * h; k = [[x0 - q, y0 - q], [x0 + wl + q, y0 - q], [x0 + wl + q, y0 + h + q], [x0 - q, y0 + h + q]]
      q = Layout::Path.new(pt(*k[0]), pt(*k[1])); k[2..].each { |p| q.append_point(pt(*p)) }; q.close; isi.unshift(gaya(q, nil, isi: 255)) end
    isi.each { |q| q.transform!(Geom::Transformation2d.rotation(pt(x, y), -o[:rot] * Math::PI / 180)) } if o[:rot]
    isi.size > 1 ? taruh(Layout::Group.new(isi)) : taruh(e)
  end

  # ---------------------------------------------------------------- hatch vektor (poligon kertas, mm)
  def potong_segmen(loops, a, b) # bagian segmen a-b di dalam poligon (aturan genap-ganjil)
    dx, dy = b[0] - a[0], b[1] - a[1]; ts = [0.0, 1.0]
    loops.each { |l| l.each_index { |i| p, q = l[i], l[(i + 1) % l.size]; ex, ey = q[0] - p[0], q[1] - p[1]; k = dx * ey - dy * ex; next if k.abs < 1e-12
      t = ((p[0] - a[0]) * ey - (p[1] - a[1]) * ex) / k; u = ((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / k; ts << t if t > 0 && t < 1 && u >= 0 && u < 1 } }
    ts.sort.each_cons(2).select { |s, t| t - s > 1e-6 && dalam?(loops, a[0] + dx * (s + t) / 2, a[1] + dy * (s + t) / 2) }
      .map { |s, t| [[a[0] + dx * s, a[1] + dy * s], [a[0] + dx * t, a[1] + dy * t]] }
  end
  def dalam?(loops, x, y)
    c = false
    loops.each { |l| l.each_index { |i| p, q = l[i], l[(i + 1) % l.size]; c = !c if (p[1] > y) != (q[1] > y) && x < (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]) + p[0] } }
    c
  end
  def batas(loops); f = loops.flatten(1); [f.map(&:first).min, f.map(&:last).min, f.map(&:first).max, f.map(&:last).max]; end

  def arsir(loops, sudut, jarak, geser = 0) # keluarga garis sejajar
    t = sudut * Math::PI / 180; d = [Math.cos(t), -Math.sin(t)]; n = [-d[1], d[0]]; x0, y0, x1, y1 = batas(loops)
    s = [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]; pn = s.map { |p| p[0] * n[0] + p[1] * n[1] }; pd = s.map { |p| p[0] * d[0] + p[1] * d[1] }
    r = []; ((pn.min - geser) / jarak).ceil.upto(((pn.max - geser) / jarak).floor) { |k| q = k * jarak + geser
      a = [n[0] * q + d[0] * (pd.min - 1), n[1] * q + d[1] * (pd.min - 1)]; b = [n[0] * q + d[0] * (pd.max + 1), n[1] * q + d[1] * (pd.max + 1)]; r.concat potong_segmen(loops, a, b) }
    r
  end
  def acak(i, j, k = 0); v = Math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; v - v.floor; end

  def batu(loops, sx, sy, jit = 0.32, susut = 0.84)
    x0, y0, x1, y1 = batas(loops); r = []
    tt = lambda { |i, j| [(i + (j.odd? ? 0.5 : 0) + (acak(i, j) - 0.5) * 2 * jit) * sx, (j + (acak(i, j, 1) - 0.5) * 2 * jit) * sy] }
    (y0 / sy - 2).floor.upto((y1 / sy + 1).ceil) { |j| (x0 / sx - 2).floor.upto((x1 / sx + 1).ceil) { |i|
      o = j.odd? ? 1 : 0; q = [tt[i, j], tt[i + 1, j], tt[i + 1 + o, j + 1], tt[i + o, j + 1]]; c = [q.sum { |p| p[0] } / 4, q.sum { |p| p[1] } / 4]
      q = q.map { |p| [c[0] + (p[0] - c[0]) * susut, c[1] + (p[1] - c[1]) * susut] }
      v = q.each_index.flat_map { |a| p, s = q[a], q[(a + 1) % 4]; [[p[0] + (s[0] - p[0]) * 0.25, p[1] + (s[1] - p[1]) * 0.25], [p[0] + (s[0] - p[0]) * 0.75, p[1] + (s[1] - p[1]) * 0.75]] }
      v.each_index { |a| r.concat potong_segmen(loops, v[a], v[(a + 1) % v.size]) } } }
    r
  end
  def titik(loops, j)
    x0, y0, x1, y1 = batas(loops); r = []
    (y0 / j).floor.upto((y1 / j).ceil) { |b| (x0 / j).floor.upto((x1 / j).ceil) { |a| x = (a + acak(a, b)) * j; y = (b + acak(a, b, 2)) * j; r << [[x, y], [x + 0.12, y]] if dalam?(loops, x, y) } }
    r
  end
  def anyam(loops, s = 3.2, n = 4) # tanah
    x0, y0, x1, y1 = batas(loops); r = []; k = Math.sqrt(0.5); rt = lambda { |u, v| [(u - v) * k, (u + v) * k] }
    us = [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].map { |x, y| [(x + y) * k, (y - x) * k] }
    (us.map(&:first).min / s).floor.upto((us.map(&:first).max / s).ceil) { |a| (us.map(&:last).min / s).floor.upto((us.map(&:last).max / s).ceil) { |b|
      n.times { |i| q = (i + 0.5) * s / n; p1, p2 = (a + b).even? ? [[a * s + 0.2, b * s + q], [(a + 1) * s - 0.2, b * s + q]] : [[a * s + q, b * s + 0.2], [a * s + q, (b + 1) * s - 0.2]]
        r.concat potong_segmen(loops, rt[*p1], rt[*p2]) } } }
    r
  end

  HATCH = {
    beton: ['Beton bertulang', :solid], plur: ['Plur beton / rabat', ->(l) { SGK.titik(l, 0.55) }],
    hebel: ['Bata ringan (hebel)', ->(l) { SGK.arsir(l, 45, 1.0) }], bata: ['Bata merah', ->(l) { SGK.arsir(l, 45, 1.0) + SGK.arsir(l, -45, 1.0) }],
    batukali: ['Pasangan batu kali', ->(l) { SGK.batu(l, 2.6, 1.9) }], aanstamping: ['Aanstamping batu kosong', ->(l) { SGK.batu(l, 1.1, 2.8, 0.18, 0.8) }],
    pasir: ['Pasir urug', ->(l) { SGK.titik(l, 0.85) }], tanah: ['Tanah', ->(l) { SGK.anyam(l) }], kerikil: ['Kerikil', ->(l) { SGK.batu(l, 1.1, 0.95, 0.34, 0.72) }],
    kayu: ['Kayu', ->(l) { SGK.arsir(l, 30, 0.55) }], logam: ['Baja / logam', :hitam], keramik: ['Keramik', :putih]
  }
  # loops dalam mm kertas
  def hatch(jenis, loops, garis_w = nil, o = {})
    _, f = HATCH.fetch(jenis)
    grup do
      if f.is_a?(Symbol)
        c = { solid: 185, hitam: 60, putih: 255 }[f]; loops.each { |l| poli(l, garis_w, isi: c) }
      else
        loops.each { |l| poli(l, nil, isi: 255) } if o[:latar]
        f.call(loops).each { |a, b| garis(a[0], a[1], b[0], b[1], TB[:hatch], c: o[:c] || 40) }
        loops.each { |l| poli(l, garis_w) } if garis_w
      end
    end
  end

  # ---------------------------------------------------------------- dimensi (entitas dimensi LayOut asli, bisa diedit)
  # ps: titik di kertas sepanjang satu arah; arah :h pada y, :v pada x; skala 50 -> 1:50; ext = panjang garis bantu, nil = tanpa garis bantu
  # kosong: nomor ruas yang angkanya ditulis sendiri di tempat lain, karena ruasnya sempit atau kena garis as
  def dim(arah, pos, ps, skala, o = {})
    ext = o.key?(:ext) ? o[:ext] : 3.0; h = o[:h] || TX[:dim]; ps = ps.sort; polos = o[:kosong] || []
    lapis('DIMENSI') { ps.each_cons(2).with_index { |(a, b), i|
      next if (b - a) < 0.05
      arah == :h ? catat(:dim, a, pos, b, pos) : catat(:dim, pos, a, pos, b); [a, b].each { |v| arah == :h ? catat(:dim, v, pos, v, pos + ext) : catat(:dim, pos, v, pos + ext, v) } if ext
      next if polos.include?(i)
      p, q = arah == :h ? [pt(a, pos), pt(b, pos)] : [pt(pos, b), pt(pos, a)]
      taruh gaya_dim(Layout::LinearDimension.new(p, q, 0.0), h, skala) }   # tinggi 0: dimensinya duduk di garisnya, tanpa garis bantu bawaan
      kaki_dim(arah, pos, ps, ext, polos) }
  end
  # garis bantu semua ruas, plus garis ukuran dan garis miring ruas polos, sama persis dengan pratinjau kertas.py. Bawaan LayOut tidak dipakai:
  # garis bantunya lewat 2,6 mm dari garis ukuran, dan dimensi yang angkanya dikosongin ninggalin kotak putih yang mutusin garis
  def kaki_dim(arah, pos, ps, ext, polos)
    v = arah == :v; g = ->(a, b, c, d, w, k) { v ? garis(b, a, d, c, w, c: k) : garis(a, b, c, d, w, c: k) }
    grup do
      ps.each { |u| g[u, pos - (ext < 0 ? -1.2 : 1.2), u, pos + ext, TB[:tipis], 119] } if ext && ext.abs > 0.3
      polos.each { |i| g[ps[i] - 1.4, pos, ps[i + 1] + 1.4, pos, TB[:tipis], 0]; ps[i, 2].each { |u| v ? garis(pos - 0.9, u - 0.9, pos + 0.9, u + 0.9, TB[:lihat]) : garis(u - 0.9, pos + 0.9, u + 0.9, pos - 0.9, TB[:lihat]) } }
    end
  end
  def gaya_dim(e, h, skala)
    e.auto_scale = false; e.scale = 1.0 / skala; fs = h / 0.716 * 72 / 25.4; w = TB[:tipis] * 72 / 25.4
    s = e.style; s.set_dimension_units(5, 1.0) # 5 = mm (konstanta DECIMAL_MILLIMETERS terbaca inci di gaya dimensi)
    s.suppress_dimension_units = true
    s.dimension_rotation_alignment = LS::DIMENSION_TEXT_PARALLEL; s.dimension_vertical_alignment = LS::DIMENSION_TEXT_ABOVE
    t = s.get_sub_style(LS::DIMENSION_TEXT); t.font_family = FONT; t.font_size = fs; t.text_color = warna(0); t.text_bold = false; s.set_sub_style(LS::DIMENSION_TEXT, t)
    l = s.get_sub_style(LS::DIMENSION_LINE); l.stroke_width = w; l.stroke_color = warna(0); l.start_arrow_type = l.end_arrow_type = LS::ARROW_SLASH_RIGHT; l.start_arrow_size = l.end_arrow_size = 2.2; s.set_sub_style(LS::DIMENSION_LINE, l)
    [LS::DIMENSION_START_EXTENSION_LINE, LS::DIMENSION_END_EXTENSION_LINE].each { |k| x = s.get_sub_style(k); x.stroke_width = w; x.stroke_color = warna(119); s.set_sub_style(k, x) }
    e.style = s; e
  end
end
