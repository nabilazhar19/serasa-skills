# SGK lembar: menggambar lembar dari daftar isi (JSON buatan susun.py) ke LayOut, lalu menyimpan .layout dan PDF.
# Pakai di Ruby Console SketchUp: load '<folder>/script/sgk_lembar.rb'
#   SGKLembar.scene('<lembar.json>')                    proyek baru: bikin scene GK- yang belum ada di model yang sedang dibuka, lalu simpan modelnya
#   SGKLembar.buat('<lembar.json>', '<hasil.layout>')   bikin atau perbarui lembar. Lebih dari 4 lembar masuk antrean, lihat SGKLembar.kabar sampai 'selesai' => true. SKP dibaca dari file tersimpan, tidak perlu dibuka dan tidak diubah
# Kalau file hasil sudah ada, yang digambar ulang cuma lembar yang ada di JSON, dan cuma isi layer standar (LAYERS di sgk.rb). Benda di layer lain
# (pakai layer MANUAL untuk editan tangan) dibiarkan. File yang sudah diedit tangan disalin dulu ke _arsip.
require 'json'
require 'digest'
require 'fileutils'
%w[sgk sgk_simbol sgk_notasi sgk_aset sgk_scene].each { |n| f = File.join(File.dirname(File.expand_path(__FILE__)), "#{n}.rb"); load f if File.exist?(f) }

module SGK
  # viewport model. tiga = titik dunia [x, y, z] mm, dua = letaknya di kertas, klip = kotak kertas (boleh kosong)
  def pandang(skp, scene, skala, bingkai, tiga, dua, klip = nil)
    j = [Geom::Point3d.new(*tiga.map { |v| v / 25.4 }), dua]
    return jendela_klip(skp, scene, skala, bingkai, j, klip) if klip
    v = jendela(skp, scene, skala, bingkai, j); b = v.bounds   # setelah jangkarnya pas, bingkai ikut bergeser ke pusat kamera scene
    x0, y0, x1, y1 = [b.upper_left.x, b.upper_left.y, b.lower_right.x, b.lower_right.y].map { |q| q * 25.4 }
    return v if x0 <= bingkai[0] + 0.5 && y0 <= bingkai[1] + 0.5 && x1 >= bingkai[2] - 0.5 && y1 >= bingkai[3] - 0.5
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; w = [(bingkai[0] - cx).abs, (bingkai[2] - cx).abs].max + 1; h = [(bingkai[1] - cy).abs, (bingkai[3] - cy).abs].max + 1
    @d.remove_entity(v); jendela(skp, scene, skala, [cx - w, cy - h, cx + w, cy + h], j)
  end

  # bidang terpotong: isi = poligon tanpa lubang (buat warna), loops = garis tepi termasuk lubang (buat hatch dan garis)
  def bidang(jenis, isi, loops, w = nil, latar = true)
    f = HATCH.fetch(jenis)[1]
    lapis('HATCH') do
      grup do
        if f.is_a?(Symbol) then c = { solid: 185, hitam: 60, putih: 255 }[f]; isi.each { |l| poli(l, nil, isi: c) }
        else
          isi.each { |l| poli(l, nil, isi: 255) } if latar
          f.call(loops).each { |a, b| garis(a[0], a[1], b[0], b[1], TB[:hatch], c: 40) }
        end
      end
    end
    lapis('GARIS POTONG') { loops.each { |l| poli(l, w) } } if w
  end
  def tutup(loops); lapis('HATCH') { loops.each { |l| poli(l, nil, isi: 255) } }; end

  # kolom keterangan di kanan lembar: tiap bagian ditaruh di bawah bagian sebelumnya. daftar [[jenis, judul, isi, opsi], ...]
  def kolom(x, y, daftar)
    daftar.each do |j, jd, isi, o|
      o ||= {}
      y = case j
          when :dinding, :lantai, :kusen, :atap, :plafon then lapis('TEKS') { legenda(x, y, jd, isi, j, o) } + 2
          when :bahan then lapis('HATCH') { legenda_hatch(x, y + 1, isi) } + 5
          when :simbol then legenda_simbol(x, y, jd, isi) + 3
          when :tabel then (lapis('TEKS') { teks(jd, x, y, TX[:sub]) }; y += 4) unless jd.to_s.empty?
                           tabel(x, y, isi, o[:baris], o) + 7
          when :catatan then kotak_catatan(x, y + 1, jd, isi, o[:w] || 102) + 4
          else raise "bagian kolom #{j} tidak dikenal" end
    end
    y
  end
  SIMBOL = {
    beda: ->(a, b) { SGK.beda_tinggi(a, b, '') }, fd: ->(a, b) { SGK.fd(a + 1, b) }, miring: ->(a, b) { SGK.miring(a - 3, b, 0, nil, 7) }, sp: ->(a, b) { SGK.sp(a - 3, b - 2, 1, 1) },
    tepi_atap: ->(a, b) { SGK.garis(a - 4, b, a + 5, b, TB[:sedang], pola: :putus, ps: 1.2) }, alas: ->(a, b) { SGK.garis(a - 4, b, a + 4, b, TB[:tipis], pola: :putus, ps: 0.8) },
    sloof: ->(a, b) { SGK.kotak(a - 4, b - 1.6, a + 4, b + 1.6, TB[:potong], isi: 200) }, kolom: ->(a, b) { SGK.kotak(a - 1.5, b - 1.5, a + 1.5, b + 1.5, TB[:sedang], isi: 60) }
  }
  def legenda_simbol(x, y, jd, isi)
    lapis('NOTASI') { teks(jd, x, y, TX[:sub]); y += 6
      isi.each { |f, s| SIMBOL.fetch(f).call(x + 4, y); b = bungkus_mm(s, 88, 1.75); b.each_with_index { |q, i| teks(q, x + 12, y + (i - (b.size - 1) / 2.0) * 2.8, 1.75) }; y += [5.8, b.size * 2.8 + 2.4].max } }
    y
  end
  def kotak_catatan(x, y, jd, cat, w = 102, h = 1.75)
    lapis('TEKS') { teks(jd, x, y, TX[:sub]); y += 5; cat.each_with_index { |c, i| b = bungkus_mm(c, w - 5, h); teks("#{i + 1}.", x, y, h); b.each { |s| teks(s, x + 5, y, h); y += h * 1.65 }; y += 1 } }
    y
  end
  # catatan di kop, bernomor dan dibungkus sendiri
  def catatan_kop(cat, y = 13.0)
    lapis('TEKS') { cat.each_with_index { |c, i| bungkus_mm("#{i + 1}. #{c}", 39, 1.45).each_with_index { |s, j| teks(s, j.zero? ? 371 : 373, y, 1.45); y += 3.4 } } }; y
  end
  def draf # stempel di kolom perbaikan kop, jadi tidak pernah nutupin gambar atau catatan kopnya (DITUNDA dan sejenisnya)
    lapis('KOP') { grup { m = [198, 40, 40]; x0, y0, x1, y1 = KX + 4, 93.0, BINGKAI[2] - 4, 113.0; kotak(x0, y0, x1, y1, TB[:tebal], c: m, isi: 255); c = (x0 + x1) / 2
      teks('DRAF', c, y0 + 7.4, 5.2, j: :cc, b: true, c: m); teks('BELUM LULUS PERIKSA', c, y0 + 15.2, 2.3, j: :cc, b: true, c: m) } }
  end
  def pakai(hal, nama); @pg = hal; @pg.name = nama; @ly = 'NOTASI'; @kump = nil; mulai_cek; @pg; end
  def denah_kunci(x, y, ruang, potong) # ruang [[x0, y0, x1, y1, di_dalam], ...] mm kertas dari pojok kiri bawah; potong = isian garis_potong
    lapis('NOTASI') { ruang.each { |a, b, c, d, dalam| dalam ? kotak(x + a, y - d, x + c, y - b, TB[:potong], isi: 225) : kotak(x + a, y - d, x + c, y - b, TB[:tipis]) }; garis_potong(*potong); teks('DENAH KUNCI', x - 34, y - 2, TX[:label]) }
  end
end

module SGKLembar
  extend self
  def ubah(v) # ":kiri" jadi simbol, kunci JSON jadi simbol
    case v
    when String then v =~ /\A:[a-z_0-9]+\z/i ? v[1..-1].to_sym : v
    when Array then v.map { |q| ubah(q) }
    when Hash then v.each_with_object({}) { |(k, q), h| h[k.to_sym] = ubah(q) }
    else v end
  end
  def isi(daftar)
    daftar.each do |f, lp, a, o|
      a = ubah(a); a += [ubah(o)] if o && !o.empty?
      begin lp ? SGK.lapis(lp) { SGK.send(f, *a) } : SGK.send(f, *a)
      rescue StandardError => e then raise "#{f}: #{e.message} #{e.backtrace.first} isian #{a.inspect[0, 300]}" end
    end
  end
  def cek; { silang: SGK.silang.map { |a, b| [a[0], a[1].map(&:round), b[0], b[1].map(&:round)] }, tumpuk: SGK.tumpuk }; end
  # cap dari gerbang periksa.py. Capnya sidik isi lembar, jadi lembar yang tidak lewat gerbang atau diubah sesudahnya keluar dengan stempel DRAF
  def lulus?(l); g = l['gerbang'] and g['cap'] == Digest::SHA1.hexdigest(JSON.generate(l['isi'])); end
  MANUAL = 'MANUAL'
  def catatan_hasil(json); json.sub(/\.json\z/i, '') + '-hasil.json'; end
  def diedit?(json, file) # file LayOut berubah sejak terakhir dibuat skrip
    c = JSON.parse(File.read(catatan_hasil(json), encoding: 'UTF-8')) rescue {}
    c[file] != File.mtime(file).to_i
  end
  def layer_benda(e); e.is_a?(Layout::Group) ? e.entities.to_a.flat_map { |q| layer_benda(q) }.uniq : [(e.layer_instance.definition.name if e.layer_instance)].compact; end
  def kosongkan(hal) # buang isi layer standar di satu halaman. Grup yang salah satu isinya di layer lain dibiarkan
    hal.nonshared_entities.to_a.each { |e| SGK.doc.remove_entity(e) if (layer_benda(e) - SGK::LAYERS).empty? }
  end
  # Lembar yang banyak dikerjain satu per putaran lewat UI.start_timer, jadi SketchUp tetap bisa dipakai dan memorinya dilepas tiap lembar.
  # Waktu masih sekali panggil, 27 lembar pernah nahan SketchUp berjam-jam dengan memori 64 GB. Lewat antrean, 71 lembar jadi 147 detik termasuk PDF dan memorinya tidak naik.
  # Jalannya antrean dilihat lewat SGKLembar.kabar. Jangan panggil buat lagi sebelum 'selesai' => true
  LANGSUNG = 4
  def buat(json, file)
    raise "antrean sebelumnya belum kelar: #{kabar}" if @k && !@k[:selesai] && !@k[:galat]
    siapin(json, file); n = @k[:d].size
    return putar && { 'antri' => n, 'lihat' => 'SGKLembar.kabar' } if n > LANGSUNG
    n.times { satu }; beres; kabar
  rescue StandardError => e
    @k[:galat] = e.message if @k; raise
  end
  def kabar
    return 'belum ada' unless @k
    { 'lembar' => "#{@k[:i]}/#{@k[:d].size}", 'selesai' => !!@k[:selesai], 'galat' => @k[:galat], 'pdf' => @k[:pdf], 'total_detik' => (Time.now - @k[:t0]).round(1) }.merge(@k[:selesai] || @k[:galat] ? @k[:r] : {})
  end
  def putar
    UI.start_timer(0.05, false) do
      begin @k[:i] < @k[:d].size ? (satu; putar) : beres
      rescue StandardError => e then @k[:galat] = "#{e.message} #{e.backtrace.first(2).join(' | ')}" end
    end
    true
  end

  # Layout::Document.open menahan isi semua halaman di memori sampai panggilannya selesai. File 138 lembar (23 MB) pernah makan 71 GB, swap penuh, dan SketchUp dibekukan macOS.
  # Jadi file besar tidak dibuka lagi lewat skrip: lembarnya dibuat dari nol ke nama file baru, lewat antrean, memorinya tidak naik
  BESAR = 6_000_000
  def siapin(json, file)
    d = JSON.parse(File.read(json, encoding: 'UTF-8')); r = {}; ada = File.exist?(file)
    raise "#{File.basename(file)} #{File.size(file) / 1_000_000} MB, terlalu besar buat dibuka lewat skrip. Buat semua lembarnya dari nol ke nama file baru, jangan tambal sebagian" if ada && File.size(file) > BESAR
    if ada
      if diedit?(json, file)
        ar = File.join(File.dirname(file), '_arsip'); FileUtils.mkdir_p(ar); s = File.join(ar, "#{File.basename(file, '.layout')} #{File.mtime(file).strftime('%Y%m%d-%H%M%S')}.layout"); FileUtils.cp(file, s); r['disimpan_dulu'] = s
      end
      SGK.buka(file); SGK::LAYERS.each_with_index { |n, i| q = SGK.doc.layers.find { |l| l.name == n } || SGK.doc.layers.add(n, false); SGK.doc.layers.reorder(q, i) }; SGK.doc.layers.each { |l| l.locked = false if SGK::LAYERS.include?(l.name) && l.locked? }
    else SGK.baru end
    SGK.doc.layers.add(MANUAL, false) unless SGK.doc.layers.any? { |l| l.name == MANUAL }
    @k = { d: d['lembar'], json: json, file: file, ada: ada, i: 0, r: r, t0: Time.now }
  end
  def satu
    l = @k[:d][@k[:i]]; t = Time.now; nama = "#{l['no']} #{l['judul']}"; h = @k[:ada] ? SGK.doc.pages.find { |q| q.name.start_with?("#{l['no']} ") } : nil
    if h then kosongkan(h); SGK.pakai(h, nama) else SGK.halaman(nama, @k[:ada] || @k[:i] > 0) end
    SGK.kop(ubah(l['kop'])); SGK.draf unless lulus?(l); isi(l['isi']); @k[:r][l['no']] = cek.merge(detik: (Time.now - t).round(1), draf: !lulus?(l)); @k[:i] += 1
  end
  def beres
    json, file = @k.values_at(:json, :file); urut = SGK.doc.pages.to_a.sort_by { |q| [%w[GN AR ST EL ME PL].index(q.name[0, 2]) || 9, q.name] }; urut.each_with_index { |q, i| SGK.doc.pages.reorder(q, i) } if SGK.doc.pages.to_a.map(&:name) != urut.map(&:name)
    FileUtils.mkdir_p(File.dirname(file)); SGK.doc.save(file); pdf = file.sub(/\.layout\z/i, '.pdf'); SGK.doc.export(pdf)
    c = JSON.parse(File.read(catatan_hasil(json), encoding: 'UTF-8')) rescue {}; c[file] = File.mtime(file).to_i; File.write(catatan_hasil(json), JSON.generate(c))
    @k[:pdf] = pdf; @k[:selesai] = true
  end

  # scene GK- untuk lembar yang belum punya scene. Mengubah model: menambah gaya SGK Hitam Putih, bidang potong, dan scene. Model harus disimpan setelahnya
  ARAH = { 'atas' => [0, 0, -1], 'utara' => [0, 1, 0], 'selatan' => [0, -1, 0], 'timur' => [1, 0, 0], 'barat' => [-1, 0, 0] }
  def scene(json, ganti = false)
    m = Sketchup.active_model or raise 'buka modelnya dulu'; d = JSON.parse(File.read(json, encoding: 'UTF-8')); po = m.options['PageOptions']; tr = po['ShowTransition']; po['ShowTransition'] = false; semula = m.pages.selected_page; baru = []
    m.start_operation('Scene gambar kerja', true); tag = m.layers[SGKScene::TAG] || m.layers.add(SGKScene::TAG); bb = m.bounds
    (d['scene'] || []).each do |q|
      next if m.pages[q['nama']] && !ganti
      m.layers.each { |l| l.visible = !(q['mati'] || []).include?(l.name) && l != tag }; SGKScene.gaya(m); m.shadow_info['DisplayShadows'] = false; v = ARAH.fetch(q['arah']); sp = nil
      if q['potong']
        nm = "SGK #{q['nama']}"; m.entities.grep(Sketchup::SectionPlane).select { |x| x.name == nm }.each(&:erase!); sp = m.entities.add_section_plane([q['potong'].map { |u| u / 25.4 }, q['normal'] || v]); sp.name = nm; sp.layer = tag
      end
      m.entities.active_section_plane = sp; c = q['tengah'] ? Geom::Point3d.new(*q['tengah'].map { |u| u / 25.4 }) : bb.center; e = c.offset(Geom::Vector3d.new(*v).reverse, 30_000 / 25.4)
      cam = Sketchup::Camera.new(e, c, q['arah'] == 'atas' ? [0, 1, 0] : [0, 0, 1]); cam.perspective = false; cam.height = bb.diagonal; m.active_view.camera = cam
      m.pages.erase(m.pages[q['nama']]) if m.pages[q['nama']]; pg = m.pages.add(q['nama']); pg.transition_time = 0; baru << pg.name
    end
    m.commit_operation; m.pages.selected_page = semula if semula; po['ShowTransition'] = tr; { baru: baru, sudah_ada: (d['scene'] || []).size - baru.size, simpan: 'simpan model sebelum SGKLembar.buat' }
  end
end
