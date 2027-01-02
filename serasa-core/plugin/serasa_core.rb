# serasa_core.rb - plugin SketchUp "Serasa" v0.1 (Fase 1 Sistem Kerja Serasa)
#
# Atribut kode tipe di model + Serasa.sync (project.json, RAB, BBS, snapshot dashboard) + Serasa.q + Serasa.qa.
# Dibangun di atas SerasaRAB (serasa-3drab: Python, build_rab.py) dan rpc_export.rb (ekspor mesh dashboard).
#
#   load '<repo>/serasa-core/plugin/serasa_core.rb'; Serasa.install          # sekali per komputer
#   Serasa.init_project('<proyek>/02 Export/serasa.json')                     # sekali per model (path konfigurasi)
#   Serasa.assign(rules, dry: true) / Serasa.set(ent, tipe: 'K15')            # beri atribut serasa
#   Serasa.sync                                                               # project.json + RAB + BBS + snapshot
#   Serasa.q('ringkas') / Serasa.q('tipe', 'K15') / Serasa.q('kode', 'K15-L000-A1') / Serasa.q('tanpa_kode')
#   Serasa.qa('G3')                                                           # laporan + screenshot ke 02 Export/qa/
#
# Atribut (kamus `serasa` di grup/komponen): kode, tipe, level, disiplin, ruang, lod, rev (+ opsional n = jumlah).
# Format: tipe <kategori>-<singkatan> (W-HB12, F-KR60), elemen <tipe>-<level>-<grid> (K15-L000-A3), level L+<cm>.
# Satuan keluaran: m, m2, m3. Semua fungsi mengembalikan teks pendek (aman untuk eval_ruby), data lengkap ditulis ke file.
require 'json'
require 'fileutils'
require 'open3'
require 'time'

module Serasa
  VERSION = '0.8'
  SRC = (File.expand_path(__FILE__) rescue nil)
  DICT = 'serasa'
  KEYS = %w[kode tipe level disiplin ruang lokasi lod rev n fase].freeze   # fase: baru (default), eksisting, bongkar
  IN = 0.0254 # inci -> m
  WIN = (Sketchup.platform == :platform_win rescue RUBY_PLATFORM =~ /mswin|mingw/)
  DEFAULT_SKIP = /_3dw|ANOT|GRID|KONTUR|Furnitur|Sanitari|Vegetasi|Orang|Mobil|Section/i

  module_function

  # ------------------------------------------------------------------ konfigurasi proyek
  # serasa.json: {proyek, kode, tier, gerbang, export_dir, levels:[{kode:"L+000", z:0}], grid:{x:[["1",0],..], y:[["A",0],..]} (cm),
  #               katalog:{sheet_id, cache}, rab:{input, spreadsheet, tab, creds}, luasan:{...}, qa:{...}, dashboard:{...}}
  # ------------------------------------------------------------------ path eksplisit + kunci per file (giliran antar-thread)
  # Serasa.on/at memastikan model AKTIF adalah file yang dimaksud (path), lalu mengunci file itu untuk operasi tulis.
  # Model yang tidak aktif tidak pernah disentuh (crash SketchUp 2026-12-10). Satu SketchUp = satu thread menulis.
  #   Serasa.at('/…/A.skp', owner: 'thread RAB').sync(push: false)      # sekali pakai, kunci otomatis untuk operasi tulis
  #   Serasa.on('/…/B.skp', owner: 'thread DED', write: true) { |m| … }  # blok
  #   Serasa.lock('/…/A.skp', 'thread RAB', 60) … Serasa.unlock('/…/A.skp', 'thread RAB')   # kunci panjang lintas panggilan
  # Tanpa Serasa.on/at -> Sketchup.active_model (perilaku lama, satu model).
  WRITE_OPS = %i[set assign clear init_project qa sync save].freeze
  LOCK_TTL_MIN = 30

  def model; @ctx || Sketchup.active_model; end

  # Tidak memakai ObjectSpace / daftar model: menyentuh objek Model yang sudah ditutup membuat SketchUp crash (2026-12-10).
  # Satu-satunya model yang disentuh = Sketchup.active_model; path dipakai untuk memastikan itu model yang benar.
  def same_file?(m, file)
    p = (m.path.to_s rescue '')
    !p.empty? && File.expand_path(p) == File.expand_path(file.to_s)
  end

  # model aktif bila path-nya cocok; open: true (macOS) membuka/mengaktifkan file itu dulu
  def model_for(file, open: false)
    m = Sketchup.active_model
    return m if m && same_file?(m, file)
    raise "file tidak ada: #{file}" unless File.file?(file.to_s)
    unless open && !WIN
      raise "#{File.basename(file.to_s)} bukan model aktif (aktif: #{File.basename((m.path.to_s rescue '').to_s)}). " \
            'Aktifkan jendelanya dulu, atau open: true di macOS.'
    end
    Sketchup.open_file(File.expand_path(file.to_s))
    m = Sketchup.active_model
    same_file?(m, file) ? m : raise("gagal mengaktifkan #{file}")
  end

  def models_info
    m = Sketchup.active_model
    p = (m.path.to_s rescue '')
    [{ file: p, aktif: true, kunci: lock_info(p) }]
  end

  def on(file, owner: nil, write: false, open: false)
    m = file ? model_for(file, open: open) : Sketchup.active_model
    took = write && !m.path.to_s.empty? ? lock!(m.path, owner || "pid #{Process.pid}", LOCK_TTL_MIN, temp: true) : false
    prev = @ctx; @ctx = m
    begin
      yield m
    ensure
      @ctx = prev
      unlock(m.path, owner || "pid #{Process.pid}") if took == :temp
    end
  end

  class Target
    def initialize(file, owner, open) @f, @o, @op = file, owner, open end
    def method_missing(name, *a, **k, &b)
      return super unless Serasa.respond_to?(name)
      Serasa.on(@f, owner: @o, write: WRITE_OPS.include?(name), open: @op) { k.empty? ? Serasa.send(name, *a, &b) : Serasa.send(name, *a, **k, &b) }
    end
    def respond_to_missing?(n, p = false) Serasa.respond_to?(n) || super end
  end

  def at(file, owner: nil, open: false) Target.new(file, owner, open) end

  def lock_path(skp) File.join(File.dirname(skp), ".#{File.basename(skp, '.*')}.serasa.lock") end

  def lock_info(skp)
    return nil if skp.to_s.empty?
    j = JSON.parse(File.read(lock_path(skp))) rescue nil
    return nil unless j
    j['kedaluwarsa'] = Time.now.to_i > j['until'].to_i
    j
  end

  # kunci file SKP: gagal bila dipegang owner lain dan belum kedaluwarsa. Hasil :temp (dibuat untuk satu operasi) / :held / true
  def lock!(skp, owner, ttl_min = LOCK_TTL_MIN, temp: false)
    i = lock_info(skp)
    if i && !i['kedaluwarsa'] && i['owner'] != owner
      raise "#{File.basename(skp)} sedang dipakai '#{i['owner']}' sejak #{i['since']} (sampai #{Time.at(i['until'].to_i).strftime('%H:%M')}). Tunggu, atau Serasa.unlock(path, '#{i['owner']}') bila sesi itu sudah selesai."
    end
    return :held if i && !i['kedaluwarsa'] && i['owner'] == owner && temp
    File.write(lock_path(skp), JSON.generate(owner: owner, since: Time.now.strftime('%Y-%m-%d %H:%M'), until: Time.now.to_i + ttl_min * 60,
                                             pid: Process.pid, file: File.basename(skp)))
    temp ? :temp : true
  end

  def lock(skp, owner, ttl_min = 60)
    lock!(File.expand_path(skp), owner, ttl_min) && "#{File.basename(skp)} dikunci untuk '#{owner}' #{ttl_min} menit"
  end

  def unlock(skp, owner = nil)
    i = lock_info(skp)
    return 'tidak terkunci' unless i
    return "dikunci '#{i['owner']}', bukan '#{owner}'" if owner && i['owner'] != owner && !i['kedaluwarsa']
    File.delete(lock_path(skp)) rescue nil
    "#{File.basename(skp)} dibuka kuncinya"
  end

  def save
    m = model
    return 'model belum punya path' if m.path.to_s.empty?
    m.save ? "tersimpan: #{File.basename(m.path)}" : 'gagal simpan'
  end

  def config_path(m = model)
    p = m.get_attribute('serasa_project', 'config')
    return p if p && File.file?(p)
    return nil if m.path.to_s.empty?
    d = File.dirname(m.path)
    [File.join(d, 'serasa.json'), File.join(d, '..', '02 Export', 'serasa.json'), File.join(d, '02 Export', 'serasa.json'),
     File.join(d, 'Export', 'serasa.json')].map { |f| File.expand_path(f) }.find { |f| File.file?(f) }
  end

  def init_project(path)
    path = File.expand_path(path)
    return "konfigurasi tidak ada: #{path}" unless File.file?(path)
    model.set_attribute('serasa_project', 'config', path)
    c = config(true)
    "Serasa #{VERSION}: proyek #{c['proyek']} (#{c['kode']}), tier #{c['tier']}, gerbang #{c['gerbang']}, #{(c['levels'] || []).length} level -> #{export_dir}"
  end

  def config(reload = false)
    @cfgs ||= {}
    key = model.path.to_s
    @cfgs.delete(key) if reload
    hit = @cfgs[key]
    # serasa.json diubah di luar SketchUp (mis. clash_ignore baru) -> baca ulang, jangan pakai cache lama
    @cfgs.delete(key) if hit && hit['_path'] && (File.mtime(hit['_path']).to_f rescue 0) != hit['_mtime']
    @cfgs[key] ||= begin
      p = config_path
      c = p ? JSON.parse(File.read(p)) : {}
      c['_path'] = p
      c['_mtime'] = (File.mtime(p).to_f rescue nil) if p
      c
    end
  end

  def export_dir
    c = config
    base = c['_path'] ? File.dirname(c['_path']) : (model.path.to_s.empty? ? Dir.pwd : File.dirname(model.path))
    d = c['export_dir'] ? File.expand_path(c['export_dir'], base) : base
    FileUtils.mkdir_p(d)
    d
  end

  def levels
    (config['levels'] || [{ 'kode' => 'L+000', 'z' => 0 }]).sort_by { |l| l['z'].to_f }
  end

  # level dari elevasi bawah elemen (cm): level tertinggi yang z <= dasar + 5 cm; di bawah semua level -> level terendah
  def level_for(z_cm)
    lv = levels
    (lv.select { |l| l['z'].to_f <= z_cm + 5 }.last || lv.first)['kode']
  end

  # grid terdekat dari titik tengah (cm): "<huruf y><angka x>", mis. A3
  def grid_for(x_cm, y_cm)
    g = config['grid'] || {}
    gx = (g['x'] || []).min_by { |_, v| (v.to_f - x_cm).abs }
    gy = (g['y'] || []).min_by { |_, v| (v.to_f - y_cm).abs }
    "#{gy ? gy[0] : ''}#{gx ? gx[0] : ''}"
  end

  # ------------------------------------------------------------------ jelajah model
  def inst?(e)
    (e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance))
  end

  def defn(e)
    e.respond_to?(:definition) ? e.definition : e.entities.parent
  end

  # nama tag lengkap dengan folder tag (SketchUp 2021+), mis. 'MEP/Plumbing/Air Bekas'; dipakai lapisan STR/ARS/MEP di viewport
  def tag_path(layer)
    return 'Untagged' unless layer
    n = [layer.name]; f = layer.respond_to?(:folder) ? layer.folder : nil
    while f
      n.unshift(f.name); f = f.respond_to?(:folder) ? f.folder : nil
    end
    n.join('/')
  rescue StandardError
    layer.name
  end

  def label(e)
    e.name.to_s.empty? ? defn(e).name : e.name
  end

  def attrs(e)
    d = e.attribute_dictionary(DICT) or return nil
    h = {}; d.each_pair { |k, v| h[k] = v }; h
  end

  # yield (instance, transform dunia, rantai induk[nama], kode induk) untuk semua instance.
  # Tag yang dimatikan dan objek yang di-hide tetap ikut: scene gambar kerja sering menyembunyikan pondasi, atap, MEP,
  # dan isi RAB tidak boleh bergantung pada apa yang kebetulan terlihat saat sync. Atribut `serasa` yang menentukan.
  # skip_hidden: true -> lewati objek yang di-hide (dipakai daftar tanpa_kode, supaya sisa alternatif tidak ikut).
  # Argumen ke-5 blok = tag efektif (tag sendiri, atau tag induk bila Untagged/Layer0).
  def each_instance(ents = model.entities, tr = Geom::Transformation.new, chain = [], pkode = nil, ptag = nil, skip_hidden: false, &blk)
    ents.each do |e|
      next unless inst?(e)
      next if skip_hidden && e.hidden?
      t2 = tr * e.transformation
      k = e.get_attribute(DICT, 'kode')
      tg = e.layer && e.layer != model.layers[0] ? e.layer.name : ptag
      blk.call(e, t2, chain, pkode, tg)
      each_instance(defn(e).entities, t2, chain + [label(e)], k || pkode, tg, skip_hidden: skip_hidden, &blk)
    end
  end

  def world_bounds(e, tr)
    bb = defn(e).bounds; out = Geom::BoundingBox.new
    (0..7).each { |i| out.add(bb.corner(i).transform(tr)) }
    out
  end

  def axis_scale(tr)
    a = tr.to_a
    [Math.sqrt(a[0]**2 + a[1]**2 + a[2]**2), Math.sqrt(a[4]**2 + a[5]**2 + a[6]**2), Math.sqrt(a[8]**2 + a[9]**2 + a[10]**2)]
  end

  # volume solid (m3): instance manifold -> volume; kalau tidak, jumlah anak solid; nil bila tidak ada solid
  def solid_vol(e, tr)
    s = axis_scale(tr); k = s.inject(:*) / axis_scale(e.transformation).inject(:*)
    v = e.volume rescue -1
    return v * k * IN**3 if v && v > 0
    sub = defn(e).entities.select { |c| inst?(c) && c.visible? }.map { |c| solid_vol(c, tr * c.transformation) }.compact
    sub.empty? ? nil : sub.sum
  end

  # luas muka atas/tegak/bawah (m2) + material dominan, termasuk isi bertingkat
  def face_areas(e, tr, acc = nil)
    acc ||= { up: 0.0, side: 0.0, dn: 0.0, mat: Hash.new(0.0) }
    defn(e).entities.each do |c|
      if c.is_a?(Sketchup::Face)
        next unless c.visible?
        a = c.area(tr) * IN**2
        n = c.normal.transform(tr); n.normalize! if n.length > 0
        if n.z > 0.2 then acc[:up] += a elsif n.z < -0.2 then acc[:dn] += a else acc[:side] += a end
        mt = c.material || e.material
        acc[:mat][mt ? mt.display_name : '-'] += a
      elsif inst?(c) && c.visible?
        face_areas(c, tr * c.transformation, acc)
      end
    end
    acc
  end

  def elem_record(e, tr, pkode = nil)
    a = attrs(e) || {}
    bb = defn(e).bounds; s = axis_scale(tr)
    dims = [bb.width * s[0], bb.height * s[1], bb.depth * s[2]].map { |v| (v * IN).round(4) }.sort.reverse
    wb = world_bounds(e, tr)
    fa = face_areas(e, tr)
    loc = [bb.width * s[0], bb.height * s[1], bb.depth * s[2]]; k = loc.index(loc.max)
    c0 = bb.center.to_a; c1 = c0.dup; c0[k] = bb.min.to_a[k]; c1[k] = bb.max.to_a[k]
    axis = [c0, c1].map { |q| Geom::Point3d.new(*q).transform(tr).to_a.map { |v| (v * 2.54).round(1) } }
    vol = solid_vol(e, tr)
    {
      'kode' => a['kode'], 'tipe' => a['tipe'], 'level' => a['level'], 'disiplin' => a['disiplin'], 'ruang' => a['ruang'], 'lokasi' => a['lokasi'],
      'lod' => a['lod'], 'rev' => a['rev'], 'n' => (a['n'] || 1), 'fase' => a['fase'], 'induk' => pkode,
      'pid' => e.persistent_id, 'nama' => label(e), 'tag' => tag_path(e.layer), 'sys' => a['sys'], 'D' => a['D'], 'bahan' => a['bahan'], 'tegak' => a['tegak'],
      'vol' => vol ? vol.round(5) : nil, 'dims' => dims, 'hz' => (wb.depth * IN).round(4),
      'up' => fa[:up].round(4), 'side' => fa[:side].round(4), 'dn' => fa[:dn].round(4),
      'mat' => fa[:mat].max_by { |_, v| v }&.first, 'axis' => axis,
      'bbox' => [wb.min.x, wb.min.y, wb.min.z, wb.max.x, wb.max.y, wb.max.z].map { |v| (v * 2.54).round(1) } # cm
    }
  end

  # semua elemen beratribut serasa (punya kode atau tipe)
  def elements
    out = []
    each_instance do |e, tr, _ch, pk|
      next unless e.get_attribute(DICT, 'kode') || e.get_attribute(DICT, 'tipe')
      out << elem_record(e, tr, pk)
    end
    out
  end

  def find_pid(pid)
    pid = pid.to_i; hit = nil
    each_instance { |e, _t, _c, _k| hit ||= e if e.persistent_id == pid }
    hit
  end

  # ------------------------------------------------------------------ beri atribut
  # Serasa.set(ent | pid | [..], tipe: 'K15', disiplin: 'STR', ruang: 'Rumah', kode: 'auto' (default bila tipe ada & kode kosong))
  def set(target, h = {})
    ents = Array(target).map { |t| t.is_a?(Integer) || t.is_a?(String) ? find_pid(t) : t }.compact
    return 'tidak ada entitas' if ents.empty?
    h = h.transform_keys(&:to_s)
    m = model; m.start_operation('Serasa: atribut', true)
    used = used_codes
    ents.each do |e|
      tr = transform_of(e)
      KEYS.each { |k| e.set_attribute(DICT, k, h[k]) if h.key?(k) && h[k] != 'auto' }
      wb = world_bounds(e, tr)
      e.set_attribute(DICT, 'level', level_for(wb.min.z * 2.54)) if h['level'] == 'auto' || (!e.get_attribute(DICT, 'level') && h['tipe'])
      if h['kode'] == 'auto' || (!h.key?('kode') && h['tipe'] && !e.get_attribute(DICT, 'kode'))
        e.set_attribute(DICT, 'kode', auto_code(e, tr, used))
      end
    end
    m.commit_operation
    "#{ents.length} elemen diberi atribut: #{ents.first(5).map { |e| e.get_attribute(DICT, 'kode') }.join(', ')}#{ents.length > 5 ? ' …' : ''}"
  end

  def transform_of(target)
    hit = nil
    each_instance { |e, t, _c, _k| hit ||= t if e.equal?(target) }
    hit || target.transformation
  end

  def used_codes
    s = {}
    each_instance { |e, _t, _c, _k| (k = e.get_attribute(DICT, 'kode')) && s[k] = true }
    s
  end

  def auto_code(e, tr, used)
    wb = world_bounds(e, tr); c = wb.center
    lv = (e.get_attribute(DICT, 'level') || level_for(wb.min.z * 2.54)).to_s.delete('+')
    g = grid_for(c.x * 2.54, c.y * 2.54)
    base = [e.get_attribute(DICT, 'tipe'), lv, (g.empty? ? nil : g)].compact.join('-')
    k = base; i = 2
    while used[k]; k = "#{base}-#{i}"; i += 1; end
    used[k] = true
    k
  end

  # aturan massal: [{tag: 'STR-Kolom', name: 'K15', parent: 'Dapur', tipe: 'K15', disiplin: 'STR', ruang: 'Dapur', lod: 300}]
  # tag/name/parent = regex (string). Aturan pertama yang cocok dipakai; isi elemen yang cocok tidak diperiksa lagi.
  # dry: true -> hanya hitung. overwrite: false -> elemen yang sudah punya kode dilewati.
  def assign(rules, dry: true, overwrite: false)
    rules = rules.map { |r| r.transform_keys(&:to_s) }
    plan = Hash.new { |h, k| h[k] = [] }
    taken = {}
    each_instance do |e, tr, chain, _pk|
      next if taken[e.persistent_id]
      next if !overwrite && e.get_attribute(DICT, 'kode')
      r = rules.find { |x| rule_match?(x, e, chain) } or next
      plan[r] << [e, tr]
      mark_children(e, taken)
    end
    summary = rules.each_with_index.map { |r, i| "#{i + 1}. #{r['tipe'] || '-'}: #{plan[r].length}" }
    return "RENCANA (dry): #{plan.values.sum(&:length)} elemen\n" + summary.join("\n") if dry
    m = model; m.start_operation('Serasa: atribut massal', true)
    used = used_codes
    plan.each do |r, list|
      list.each do |e, tr|
        (KEYS - %w[kode level]).each { |k| e.set_attribute(DICT, k, r[k]) if r.key?(k) }
        e.set_attribute(DICT, 'level', r['level'] || level_for(world_bounds(e, tr).min.z * 2.54))
        e.set_attribute(DICT, 'kode', r['kode'] && r['kode'] != 'auto' ? r['kode'] : auto_code(e, tr, used))
        e.set_attribute(DICT, 'rev', r['rev'] || config['rev']) if r['rev'] || config['rev']
      end
    end
    m.commit_operation
    "#{plan.values.sum(&:length)} elemen diberi atribut\n" + summary.join("\n")
  end

  def rule_match?(r, e, chain)
    return false if r['tag'] && !(e.layer && e.layer.name =~ Regexp.new(r['tag'], Regexp::IGNORECASE))
    return false if r['name'] && !(label(e) =~ Regexp.new(r['name'], Regexp::IGNORECASE) || defn(e).name =~ Regexp.new(r['name'], Regexp::IGNORECASE))
    return false if r['parent'] && chain.none? { |n| n =~ Regexp.new(r['parent'], Regexp::IGNORECASE) }
    return false if r['solid'] && !(e.respond_to?(:manifold?) && e.manifold?)
    true
  end

  def mark_children(e, taken)
    defn(e).entities.each { |c| next unless inst?(c); taken[c.persistent_id] = true; mark_children(c, taken) }
  end

  def clear(target)
    ents = Array(target).map { |t| t.is_a?(Integer) || t.is_a?(String) ? find_pid(t) : t }.compact
    model.start_operation('Serasa: hapus atribut', true)
    ents.each { |e| e.delete_attribute(DICT) }
    model.commit_operation
    "#{ents.length} elemen dihapus atributnya"
  end

  # ------------------------------------------------------------------ Serasa.q: ringkasan kecil untuk Claude
  def q(what = 'ringkas', arg = nil, limit = 40)
    els = elements
    case what.to_s
    when 'ringkas'
      by = els.group_by { |x| x['tipe'] || '(tanpa tipe)' }
      lines = by.sort.map { |t, l| "#{t}: #{l.length} elemen, #{l.map { |x| x['level'] }.uniq.compact.join('/')}" }
      lv = els.group_by { |x| x['level'] }.map { |k, l| "#{k}: #{l.length}" }.join(', ')
      (["#{els.length} elemen berkode · level #{lv}"] + lines).first(limit).join("\n")
    when 'tipe'
      l = els.select { |x| x['tipe'] == arg }
      (["#{arg}: #{l.length} elemen"] + l.first(limit).map { |x| "#{x['kode']} · #{x['ruang']} · #{x['dims'].map { |v| v.round(2) }.join('x')} m · vol #{x['vol']}" }).join("\n")
    when 'kode'
      x = els.find { |y| y['kode'] == arg } or return "kode #{arg} tidak ada"
      JSON.generate(x.reject { |k, _| k == 'bbox' })
    when 'level'
      els.select { |x| x['level'] == arg }.group_by { |x| x['tipe'] }.map { |t, l| "#{t}: #{l.length}" }.join("\n")
    when 'tanpa_kode'
      l = unkoded
      (["#{l.length} objek tanpa kode"] + l.first(limit).map { |x| "#{x[:pid]} · #{x[:nama]} · #{x[:tag]}" }).join("\n")
    when 'cari'
      rx = Regexp.new(arg.to_s, Regexp::IGNORECASE)
      els.select { |x| [x['kode'], x['nama'], x['ruang']].join(' ') =~ rx }.first(limit).map { |x| "#{x['kode']} · #{x['tipe']} · #{x['ruang']}" }.join("\n")
    else
      'pakai: ringkas | tipe <T> | kode <K> | level <L+000> | tanpa_kode | cari <regex>'
    end
  end

  # objek yang dihitung (punya muka langsung, bukan wadah) tapi tidak berada di dalam elemen berkode
  def unkoded
    skip = Regexp.new(config.dig('qa', 'skip_tags') || DEFAULT_SKIP.source, Regexp::IGNORECASE)
    out = []
    each_instance(skip_hidden: true) do |e, _tr, chain, pk, tg|
      next if pk || e.get_attribute(DICT, 'kode')
      next if tg.to_s =~ skip
      next if defn(e).path.to_s =~ /_3dw/i || ([label(e)] + chain).any? { |n| n =~ /_3dw|3D ?Warehouse|3DW/i }
      next unless defn(e).entities.any? { |c| c.is_a?(Sketchup::Face) }
      next if defn(e).entities.any? { |c| inst?(c) && c.get_attribute(DICT, 'kode') } # wadah yang isinya berkode
      out << { pid: e.persistent_id, nama: label(e), tag: tg || 'Untagged', induk: chain.last }
    end
    out
  end

  # ------------------------------------------------------------------ Serasa.qa
  # Cek dasar G3: tanpa kode/tipe, kode ganda, bentrok antar-solid, batang rangka ngambang. Laporan + screenshot.
  def qa(gate = 'G3', opts = {})
    t0 = Time.now
    dir = File.join(export_dir, 'qa'); FileUtils.mkdir_p(dir)
    els = []; inst = {}
    each_instance do |e, tr, _c, pk|
      next unless e.get_attribute(DICT, 'kode') || e.get_attribute(DICT, 'tipe')
      r = elem_record(e, tr, pk); els << r; inst[r['pid']] = [e, tr]
    end
    tk_all = unkoded
    opt = config.dig('qa', 'opsional', gate.to_s)            # mis. {"G2": "^MEP"}: tag yang belum wajib berkode di gerbang ini
    opt_rx = opt && !opt.to_s.empty? ? Regexp.new(opt, Regexp::IGNORECASE) : nil
    tk, tk_opt = opt_rx ? tk_all.partition { |x| x[:tag].to_s !~ opt_rx } : [tk_all, []]
    no_tipe = els.select { |x| x['tipe'].to_s.empty? }.map { |x| x['kode'] || x['pid'] }
    no_kode = els.select { |x| x['kode'].to_s.empty? }.map { |x| "#{x['tipe']} #{x['pid']}" }
    dup = els.group_by { |x| x['kode'] }.select { |k, l| k && l.length > 1 }.keys
    @cakupan = nil
    clashes = opts.fetch(:clash, true) ? clash_check(els, inst) : []
    lihat = opts.fetch(:clash, true) ? raba_check(els, inst, benda_polos) : []
    tanam, clashes = clashes.partition { |c| c[:tanam] }
    floating = float_check(els)
    dim = dim_check(els)
    rep = { gate: gate, waktu: Time.now.utc.iso8601, file: File.basename(model.path.to_s), elemen: els.length,
            tanpa_kode: tk.first(200), tanpa_kode_n: tk.length, kode_tanpa_tipe: no_tipe, elemen_tanpa_kode: no_kode,
            tanpa_kode_opsional_n: tk_opt.length, tanpa_kode_opsional_tag: tk_opt.map { |x| x[:tag] }.tally,
            kode_ganda: dup, bentrok: clashes, bentrok_cakupan: @cakupan, perlu_dilihat: lihat.first(300), tanam: tanam, ngambang: floating, dimensi: dim }
    rep[:lolos] = tk.empty? && no_tipe.empty? && no_kode.empty? && dup.empty? && clashes.empty? && floating.empty? &&
                  (gate.to_s < 'G3' || dim.empty?)   # dimensi beda: peringatan di G1/G2, wajib beres mulai G3
    hl = (clashes.flat_map { |c| [c[:a_pid], c[:b_pid]] } + floating.map { |f| f[:pid] }).uniq.map { |p| inst[p] && inst[p][0] }.compact
    rep[:screenshot] = opts.fetch(:shots, true) ? screenshots(dir, gate, hl, els, inst) : []
    File.write(File.join(dir, "qa_#{gate}.json"), JSON.pretty_generate(rep))
    ["QA #{gate}: #{rep[:lolos] ? 'LOLOS' : 'BELUM LOLOS'} (#{(Time.now - t0).round(1)} dtk, #{els.length} elemen)",
     "tanpa kode #{tk.length}#{tk_opt.empty? ? '' : " (+#{tk_opt.length} belum wajib di #{gate})"} · kode tanpa tipe #{no_tipe.length} · elemen tanpa kode #{no_kode.length} · kode ganda #{dup.length}",
     "bentrok #{clashes.length}#{clashes.first(3).map { |c| " | #{c[:a]} x #{c[:b]} #{c[:cm3]} cm3" }.join}" +
       (tanam.empty? ? '' : " · tanam (wajar, info) #{tanam.length}: #{tanam.sum { |c| c[:cm3] }.round} cm3"),
     "belum bisa dipastikan otomatis #{lihat.length} pasangan (bukan solid atau tanpa kode), lihat di 3D#{lihat.first(3).map { |c| " | #{c[:a]} x #{c[:b]}" }.join}",
     "dimensi beda dari tipe #{dim.length}#{dim.group_by { |d| d[:tipe] }.first(4).map { |t, l| " | #{t} #{l[0][:nominal]} vs #{l.map { |d| d[:model] }.uniq.join('/')} (#{l.length})" }.join}",
     "ngambang #{floating.length}#{floating.first(3).map { |f| " | #{f[:kode]} ujung #{f[:ujung]}" }.join}",
     "laporan + #{rep[:screenshot].length} screenshot -> #{dir}"].join("\n")
  end

  def overlap(a, b, tol)
    (0..2).all? { |i| [a[i + 3], b[i + 3]].min - [a[i], b[i]].max > tol }
  end

  def glob_rx(s)
    Regexp.new('\A' + Regexp.escape(s.to_s).gsub('\*', '.*') + '\z')
  end

  # perabot cuma pelengkap: tidak ikut cek bentrok. Dikenali dari tag atau kode tipe MD-*, kecuali yang disiplinnya struktur atau MEP.
  # Polanya bisa diganti di qa.perabot (serasa.json); isi "" kalau perabot memang mau ikut diperiksa.
  PERABOT = '(^|/)INT(ERIOR)?(/|$)|FURN|PERABOT|_3DW'
  def perabot?(x, pola = PERABOT)
    return false if pola.to_s.empty? || x['disiplin'].to_s =~ /STR|MEP/i || x['tipe'].to_s =~ /\ASN(-|\z)/i
    x['tipe'].to_s =~ /\AMD(-|\d|\z)/i || x['tag'].to_s =~ Regexp.new(pola, Regexp::IGNORECASE) ? true : false
  end

  # bentrok: kotak batas bertumpuk > 0,2 cm lalu irisan solid eksak pada salinan sementara (operasi dibatalkan)
  def clash_check(els, inst)
    cfg = config['qa'] || {}
    ign = (cfg['clash_ignore'] || []).map { |a, b| [glob_rx(a), glob_rx(b)] }
    tnm = (cfg['clash_tanam'] || []).map { |a, b| [glob_rx(a), glob_rx(b)] }   # tumpang-tindih yang memang ditanam (stek, kaki kolom)
    disc = Regexp.new(cfg['clash_disiplin'] || 'STR|ARS', Regexp::IGNORECASE)
    min_cm3 = (cfg['clash_min_cm3'] || 1.0).to_f
    pelengkap, els = els.partition { |x| perabot?(x, cfg.fetch('perabot', PERABOT)) }
    sol = els.select { |x| x['vol'] && x['disiplin'].to_s =~ disc && inst[x['pid']][0].respond_to?(:manifold?) && inst[x['pid']][0].manifold? }
    pairs = []
    sol.each_with_index do |a, i|
      sol[(i + 1)..].each do |b|
        next unless overlap(a['bbox'], b['bbox'], 0.2)
        next if a['induk'] == b['kode'] || b['induk'] == a['kode']
        next if ign.any? { |x, y| (a['tipe'].to_s =~ x && b['tipe'].to_s =~ y) || (a['tipe'].to_s =~ y && b['tipe'].to_s =~ x) }
        pairs << [a, b]
      end
    end
    # cakupan ikut dilaporkan: disiplin yang benar-benar diperiksa, elemen yang bukan solid, dan pasangan yang tidak sempat dicek
    batas = (cfg['clash_maks'] || 400).to_i
    per = ->(l) { l.map { |x| x['disiplin'].to_s.upcase[0, 3] }.tally }
    @cakupan = { diperiksa: per.(sol), tidak_solid: per.(els.select { |x| x['disiplin'].to_s =~ disc } - sol), pasangan: pairs.length, dicek: [pairs.length, batas].min,
                 perabot_dilewati: pelengkap.length }
    return [] if pairs.empty?
    out = []
    m = model; m.start_operation('Serasa QA bentrok (dibatalkan)', true)
    begin
      pairs.first(batas).each do |a, b|
        ea, ta = inst[a['pid']]; eb, tb = inst[b['pid']]
        ca = m.entities.add_instance(defn(ea), ta); cb = m.entities.add_instance(defn(eb), tb)
        r = (ca.intersect(cb) rescue nil)
        v = r && r.respond_to?(:volume) ? r.volume * 2.54**3 : 0
        if v > min_cm3
          tn = tnm.any? { |x, y| (a['tipe'].to_s =~ x && b['tipe'].to_s =~ y) || (a['tipe'].to_s =~ y && b['tipe'].to_s =~ x) }
          out << { a: a['kode'], b: b['kode'], a_pid: a['pid'], b_pid: b['pid'], cm3: v.round(1), tanam: tn }
        end
        r.erase! if r && r.valid?
        [ca, cb].each { |c| c.erase! if c.valid? }
      end
    ensure
      m.abort_operation
    end
    out
  end

  # Benda tanpa kode yang punya muka (kusen, AC, kaca, dan lainnya), dengan kotak batas dunia dalam cm.
  BUKAN_BENDA = /ANOT|GRID|KONTUR|VEGETASI|ORANG|MOBIL|SECTION/i
  def benda_polos
    out = []
    each_instance(skip_hidden: true) do |e, tr, chain, pk, tg|
      next if pk || e.get_attribute(DICT, 'kode') || e.get_attribute(DICT, 'tipe') || tg.to_s =~ BUKAN_BENDA
      isi = defn(e).entities
      next unless isi.any? { |c| c.is_a?(Sketchup::Face) }
      next if isi.any? { |c| inst?(c) && c.get_attribute(DICT, 'kode') }
      wb = world_bounds(e, tr)
      out << { 'pid' => e.persistent_id, 'nama' => ([label(e)] + chain).find { |n| !n.to_s.empty? } || 'tanpa nama', 'tag' => tg.to_s,
               'disiplin' => tg.to_s[/STR|MEP/i].to_s.upcase, 'bbox' => [wb.min, wb.max].flat_map { |q| [q.x, q.y, q.z] }.map { |v| (v * 2.54).round(1) } }
    end
    out
  end

  # Yang tidak bisa diiris eksak (bukan solid atau tanpa kode) dibandingkan lewat kotak batasnya. Hasilnya daftar untuk DILIHAT, bukan jumlah bentrok:
  # benda miring bisa ikut tersebut walau tidak bersentuhan. Cuma pasangan yang melibatkan struktur atau MEP.
  # Jalur MEP di dinding, plafon, atau lantai memang boleh, jadi dilewati. Benda selebar ruangan dihitung di terlalu_besar karena kotaknya tidak berarti.
  BIDANG = /DINDING|WALL|PLAFON|CEILING|LANTAI(?!\s*\d)|FLOOR(?!\s*\d)|SLAB/i
  def raba_check(els, inst, polos)
    cfg = config['qa'] || {}
    pola = cfg.fetch('perabot', PERABOT)
    pas = ((cfg['clash_ignore'] || []) + (cfg['clash_tanam'] || [])).map { |a, b| [glob_rx(a), glob_rx(b)] }
    solid = ->(x) { x['vol'] && inst[x['pid']] && inst[x['pid']][0].respond_to?(:manifold?) && inst[x['pid']][0].manifold? }
    besar = ->(x) { b = x['bbox']; b[3] - b[0] > 300 && b[4] - b[1] > 300 }
    dis = ->(x) { x['disiplin'].to_s.upcase[0, 3] }
    bidang = ->(x) { x['tipe'].to_s =~ /\A(W|PL|LT)-/i || "#{x['nama']} #{x['tag']}" =~ BIDANG }
    nama = ->(x) { x['kode'] || x['nama'] }
    semua = (els.map { |x| [x, solid.(x) ? true : false] } + polos.map { |x| [x, false] }).reject { |x, _| perabot?(x, pola) }
    gede, semua = semua.partition { |x, pasti| !pasti && besar.(x) }
    semua.sort_by! { |x, _| x['bbox'][0] }
    out = {}
    semua.each_with_index do |(a, pa), i|
      semua[(i + 1)..].each do |b, pb|
        break if b['bbox'][0] >= a['bbox'][3] - 1
        next if (pa && pb) || ([dis.(a), dis.(b)] & %w[STR MEP]).empty? || !overlap(a['bbox'], b['bbox'], 1.0)
        next if a['kode'] && b['kode'] && (a['induk'] == b['kode'] || b['induk'] == a['kode'])
        next if (dis.(a) == 'MEP' && bidang.(b)) || (dis.(b) == 'MEP' && bidang.(a))
        next if pas.any? { |x, y| (a['tipe'].to_s =~ x && b['tipe'].to_s =~ y) || (a['tipe'].to_s =~ y && b['tipe'].to_s =~ x) }
        out[[nama.(a), nama.(b)].map(&:to_s).sort] ||= { a: nama.(a), b: nama.(b), a_pid: a['pid'], b_pid: b['pid'] }
      end
    end
    (@cakupan ||= {}).merge!(perlu_dilihat: out.length, tanpa_kode: polos.length, terlalu_besar: gede.length)
    out.values
  end

  # penampang elemen vs kolom `dim` tipe di katalog (cache katalog.json di export_dir), toleransi qa.toleransi_dim_cm (0,5)
  def dim_check(els)
    kat = (JSON.parse(File.read(File.join(export_dir, (config.dig('katalog', 'cache') || 'katalog.json')))) rescue nil)
    tipe = kat && kat['tipe']
    tipe = tipe.each_with_object({}) { |t, h| h[t['kode']] = t } if tipe.is_a?(Array)
    return [] unless tipe.is_a?(Hash)
    tol = (config.dig('qa', 'toleransi_dim_cm') || 0.5).to_f
    els.filter_map do |x|
      nom = tipe.dig(x['tipe'], 'dim').to_s.scan(/\d+(?:[.,]\d+)?/).map { |v| v.tr(',', '.').to_f }.sort.reverse
      next if nom.empty? || !x['dims']
      d = x['dims'].map { |v| v.to_f * 100 }.sort.reverse
      m = d.last(nom.length).sort.reverse
      dev = m.zip(nom).map { |a, b| (a - b).abs }.max
      { kode: x['kode'], pid: x['pid'], tipe: x['tipe'], nominal: tipe.dig(x['tipe'], 'dim'),
        model: m.map { |v| v.round(1) }.join('x'), beda_cm: dev.round(1) } if dev > tol
    end
  end

  # batang rangka (tipe cocok qa.rangka, default ^(RA|KK|RF|RG|BC|TC|C75)): kedua ujung sumbu panjang harus menyentuh
  # batang lain atau tumpuan (elemen berkode lain) dalam toleransi (qa.toleransi_cm, default 1,5 cm)
  def float_check(els)
    cfg = config['qa'] || {}
    rx = Regexp.new(cfg['rangka'] || '\A(RA|KK|RF|RG|BC|TC|C75|RNG|GD)', Regexp::IGNORECASE)
    tol = (cfg['toleransi_cm'] || 1.5).to_f
    mem = els.select { |x| x['tipe'].to_s =~ rx }
    return [] if mem.empty?
    segs = mem.map { |x| [x, axis_seg(x)] }
    others = els.reject { |x| x['tipe'].to_s =~ rx }
    out = []
    segs.each do |x, (p0, p1, r)|
      [[p0, 'awal'], [p1, 'akhir']].each do |pt, nm|
        ok = segs.any? { |y, (q0, q1, ry)| !y.equal?(x) && seg_dist(pt, q0, q1) <= r + ry + tol } ||
             others.any? { |y| inside?(pt, y['bbox'], tol) }
        out << { kode: x['kode'], pid: x['pid'], tipe: x['tipe'], ujung: nm, titik_cm: pt.map { |v| v.round(1) } } unless ok
      end
    end
    out
  end

  # sumbu panjang batang (cm, dari elem_record 'axis') + jari-jari = setengah dimensi kedua
  def axis_seg(x)
    p0, p1 = x['axis']
    [p0, p1, x['dims'][1].to_f * 100 / 2]
  end

  def seg_dist(p, a, b)
    ab = (0..2).map { |i| b[i] - a[i] }; ap = (0..2).map { |i| p[i] - a[i] }
    l2 = ab.sum { |v| v * v }
    t = l2 > 0 ? [[ap.each_with_index.sum { |v, i| v * ab[i] } / l2, 0].max, 1].min : 0
    Math.sqrt((0..2).sum { |i| (a[i] + t * ab[i] - p[i])**2 })
  end

  def inside?(p, b, tol)
    (0..2).all? { |i| p[i] >= b[i] - tol && p[i] <= b[i + 3] + tol }
  end

  # screenshot: iso, tampak depan, tampak samping, elemen bermasalah terpilih (biru). Kamera dibingkai ke kotak batas
  # elemen berkode (bukan zoom_extents: teks layar, notasi, atau objek jauh membuat bangunan jadi kecil di pojok).
  def screenshots(dir, gate, highlight, els, inst)
    m = model; v = m.active_view; cam0 = v.camera
    cam_keep = Sketchup::Camera.new(cam0.eye, cam0.target, cam0.up, cam0.perspective?)
    cam_keep.perspective? ? (cam_keep.fov = cam0.fov) : (cam_keep.height = cam0.height)
    sel0 = m.selection.to_a
    m.selection.clear; m.selection.add(highlight) unless highlight.empty?
    # potongan (section cut) scene denah dimatikan, tag anotasi/furnitur (qa.skip_tags) disembunyikan, semua dikembalikan
    ro = m.rendering_options; cut0 = ro['DisplaySectionCuts']; ro['DisplaySectionCuts'] = false
    skip = Regexp.new(config.dig('qa', 'skip_tags') || DEFAULT_SKIP.source, Regexp::IGNORECASE)
    hid = m.layers.select { |l| l.visible? && l.name =~ skip && l != m.layers[0] }
    hid.each { |l| l.visible = false }
    bb = Geom::BoundingBox.new
    # tapak (disiplin SITE: tanah, kerikil, urugan luas) tidak ikut membingkai, kalau tidak bangunan jadi kecil di tengah
    bld = els.reject { |x| x['disiplin'].to_s.upcase == 'SITE' }
    (bld.empty? ? els : bld).each { |x| b = x['bbox']; bb.add(Geom::Point3d.new(b[0] / 2.54, b[1] / 2.54, b[2] / 2.54), Geom::Point3d.new(b[3] / 2.54, b[4] / 2.54, b[5] / 2.54)) }
    bb = m.bounds if bb.empty?
    c = bb.center; d = bb.diagonal
    asp = v.vpwidth.to_f / [v.vpheight, 1].max
    views = { 'iso' => Geom::Vector3d.new(1, -1, 0.8), 'depan' => Geom::Vector3d.new(0, -1, 0), 'samping' => Geom::Vector3d.new(1, 0, 0) }
    files = []
    views.each do |nm, dirv|
      dirv.normalize!
      if nm == 'iso'
        cam = Sketchup::Camera.new(c.offset(dirv, d * 1.45), c, Z_UP); cam.perspective = true; cam.fov = 35
      else
        cam = Sketchup::Camera.new(c.offset(dirv, d * 3), c, Z_UP); cam.perspective = false
        w = nm == 'depan' ? bb.width : bb.height
        cam.height = [bb.depth * 1.15, w * 1.15 / asp].max
      end
      v.camera = cam
      f = File.join(dir, "qa_#{gate}_#{nm}.png")
      v.write_image(filename: f, width: 1600, height: (1600 / asp).round, antialias: true, transparent: false)
      files << File.basename(f)
    end
    v.camera = cam_keep
    m.selection.clear; m.selection.add(sel0) unless sel0.empty?
    files
  rescue StandardError => e
    ["gagal screenshot: #{e.message}"]
  ensure
    if ro
      ro['DisplaySectionCuts'] = cut0
      (hid || []).each { |l| l.visible = true if l.valid? }
    end
  end
  Z_UP = Geom::Vector3d.new(0, 0, 1)

  # ------------------------------------------------------------------ ekspor mesh dashboard (dari rpc_export.rb)
  module Mesh
    CM = 2.54
    module_function

    # per_elemen: segitiga dipisah per kode elemen (kunci 'k'), supaya viewport bisa klik, isolasi, dan mengurutkan pekerjaan
    # per elemen. Elemen berkode tetap ikut walau tag-nya sedang dimatikan; objek lain mengikuti yang terlihat.
    def run(out_path, skip = nil, per_elemen: false)
      m = Serasa.model
      @b = {}; @tembus = {}; @skip = skip; @per = per_elemen; @dasar = m.layers[0]
      walk(m.entities, Geom::Transformation.new, nil, nil, nil, false)
      meshes = @b.values
      tris = meshes.sum { |x| x[:p].size / 9 }
      File.write(out_path, JSON.generate(file: File.basename(m.path.to_s), exportedAt: Time.now.utc.strftime('%Y-%m-%dT%H:%M:%SZ'),
                                         tris: tris, meshes: meshes))
      { path: out_path, tris: tris, meshes: meshes.size }
    end

    # cm, satu angka di belakang koma (1 mm); bilangan bulat ditulis tanpa koma supaya file tetap kecil
    def cm(v)
      r = (v * CM).round(1)
      r == r.to_i ? r.to_i : r
    end

    # Tembus pandang yang terlihat di SketchUp: opacity material dikali rata-rata kanal alpha teksturnya.
    # Pelat perforated, kasa, dan daun biasanya opacity 100% dengan lubang di gambar PNG-nya, jadi mat.alpha saja tidak cukup.
    def tembus(mat)
      @tembus[mat.name] ||= [(mat.alpha * alpha_tekstur(mat)).round(2), 0.05].max
    end

    def alpha_tekstur(mat)
      tx = mat.respond_to?(:texture) && mat.texture
      return 1.0 unless tx && tx.respond_to?(:image_rep)
      r = tx.image_rep
      return 1.0 unless r.bits_per_pixel == 32
      data = r.data; baris = r.width * 4 + r.row_padding
      lx = [r.width / 128, 1].max; ly = [r.height / 128, 1].max   # cukup contoh sampai sekitar 128 x 128 titik
      jumlah = n = 0
      (0...r.height).step(ly) { |y| (0...r.width).step(lx) { |x| jumlah += data.getbyte(y * baris + x * 4 + 3); n += 1 } }
      n.zero? ? 1.0 : jumlah / (255.0 * n)
    rescue StandardError => e
      puts "tekstur #{mat.name} tidak terbaca (#{e.message}), dianggap tidak berlubang"
      1.0
    end

    def walk(ents, tr, ptag, pmat, kode, mati = false)
      ents.each do |e|
        next if e.respond_to?(:hidden?) && e.hidden?
        grup = e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance)
        k = grup ? (e.get_attribute(Serasa::DICT, 'kode') || kode) : kode
        # tag mati: objek tak berkode ikut mati, tapi grup tetap ditelusuri supaya elemen berkode di dalamnya (mis. struktur di tag STR) tetap terkirim
        mati2 = mati || (e.layer && !e.layer.visible?)
        next if k.nil? && mati2 && !grup
        # tag bawaan bernama Layer0 (sampai 2019) atau Untagged: dikenali dari objeknya, bukan namanya
        lname = e.layer && e.layer != @dasar ? e.layer.name : nil
        next if @skip && lname && lname =~ @skip
        lname = Serasa.tag_path(e.layer) if lname
        if grup
          d = e.respond_to?(:definition) ? e.definition : e.entities.parent
          walk(d.entities, tr * e.transformation, lname || ptag, e.material || pmat, k, k ? false : mati2)
        elsif e.is_a?(Sketchup::Face)
          tag = lname || ptag || 'Untagged'
          mat = e.material || pmat
          key = [tag, mat ? mat.name : '_', @per ? k : nil]
          b = (@b[key] ||= begin
            col = mat ? mat.color : Sketchup::Color.new(210, 208, 202)
            h = { tag: tag, mat: key[1], c: [col.red, col.green, col.blue], a: (mat ? tembus(mat) : 1), p: [], e: [] }
            h[:k] = k if @per && k
            h
          end)
          mesh = e.mesh(0)
          mesh.polygons.each { |poly| poly.each { |i| pt = mesh.point_at(i.abs).transform(tr); b[:p] << cm(pt.x) << cm(pt.y) << cm(pt.z) } }
          e.edges.each do |ed|
            next if ed.soft? || ed.smooth? || ed.hidden?
            [ed.start.position, ed.end.position].each { |q| pt = q.transform(tr); b[:e] << cm(pt.x) << cm(pt.y) << cm(pt.z) }
          end
        end
      end
    end
  end

  # ------------------------------------------------------------------ rev proyek
  # Rev project.json terakhir yang dihasilkan SKP ini. Dikirim waktu sync berikutnya supaya serasa_sync.py bisa menggabung
  # perubahan orang lain (scripts/gabung.py). Dicatat di SKP dan di file kecil sebelahnya, jadi tetap ada walau SKP belum disimpan lagi.
  def saya
    (config['saya'] || ENV['SERASA_NAMA'] || ENV['USER'] || ENV['USERNAME']).to_s
  end

  def rev_path(skp) File.join(File.dirname(skp), ".#{File.basename(skp, '.*')}.serasa.rev") end

  def basis_rev
    m = model; f = (JSON.parse(File.read(rev_path(m.path)))['rev'] rescue nil)
    [m.get_attribute('serasa_proyek', 'rev'), f].compact.max
  end

  def catat_rev(rev)
    return unless rev
    model.set_attribute('serasa_proyek', 'rev', rev)
    File.write(rev_path(model.path), JSON.generate(rev: rev, oleh: saya, waktu: Time.now.utc.iso8601))
  rescue StandardError => e
    puts "rev belum tercatat: #{e.message}"
  end

  # ------------------------------------------------------------------ Serasa.sync
  # 1) elemen -> 02 Export/model_elements.json  2) (opsi) mesh -> model3d.json  3) Python serasa_sync.py:
  # katalog, volume per kode tipe, RAB (build_rab --prepare patch), BBS, project.json, snapshot.json, diff.
  # opts: push: false (tanpa tulis Sheet), model3d: false, qa: true (jalankan qa ringan dulu)
  def sync(opts = {})
    t0 = Time.now; m = model
    return 'simpan model dulu (butuh path file)' if m.path.to_s.empty?
    return 'belum ada serasa.json -> Serasa.init_project(path)' unless config(true)['_path']
    dir = export_dir
    els = elements
    meta = { file: File.basename(m.path), model_mtime: (File.mtime(m.path).utc.iso8601 rescue nil), exported: Time.now.utc.iso8601,
             plugin: VERSION, levels: levels, tanpa_kode: unkoded.length, oleh: saya, basis_rev: basis_rev }
    tmp = File.join(dir, 'model_elements.json.tmp')
    File.write(tmp, JSON.generate(meta: meta, elements: els)); File.rename(tmp, File.join(dir, 'model_elements.json'))
    mm = nil
    if opts.fetch(:model3d, config.dig('dashboard', 'model3d') != false)
      skip = config.dig('dashboard', 'skip_tags'); mm = Mesh.run(File.join(dir, 'model3d.json'), skip ? Regexp.new(skip, Regexp::IGNORECASE) : nil,
                                                                                 per_elemen: config.dig('dashboard', 'per_elemen') == true)
    end
    py = python or return "#{els.length} elemen ditulis, tapi Python 3 tidak ditemukan (pasang serasa-3drab setup)"
    script = sync_py or return 'serasa_sync.py tidak ditemukan -> Serasa.install'
    args = [py, script, '--config', config['_path']]
    args << '--no-push' if opts[:push] == false
    args << '--rebuild' if opts[:rebuild]
    out, st = Open3.capture2e(*args)
    catat_rev(JSON.parse(File.read(File.join(dir, 'project.json'), encoding: 'UTF-8')).dig('meta', 'rev')) if st.success?
    tail = out.strip.lines.last(12).join
    "Serasa.sync #{st.success? ? 'OK' : 'GAGAL'} (#{(Time.now - t0).round(1)} dtk, #{els.length} elemen#{mm ? ", mesh #{mm[:tris]} segitiga" : ''})\n#{tail}"
  end

  def python
    return SerasaRAB.python if defined?(SerasaRAB) && SerasaRAB.respond_to?(:python) && SerasaRAB.python
    c = WIN ? Dir.glob("#{ENV['LOCALAPPDATA'].to_s.tr('\\', '/')}/Programs/Python/Python3*/python.exe").sort.reverse :
              %w[/opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3]
    c.find { |p| File.file?(p) }
  end

  def home_shared
    WIN ? File.join(ENV['APPDATA'].to_s.tr('\\', '/'), 'SerasaRAB') : File.expand_path('~/Library/Application Support/SerasaRAB')
  end

  def sync_py
    [File.join(home_shared, 'core', 'serasa_sync.py'),
     (SRC && File.expand_path(File.join(File.dirname(SRC), '..', 'scripts', 'serasa_sync.py')))].compact.find { |f| File.file?(f) }
  end

  # pasang plugin ini ke folder Plugins SketchUp aktif + script Python ke <SerasaRAB>/core (dipanggil dari repo)
  def install
    return 'muat dari file dulu: load "<repo>/serasa-core/plugin/serasa_core.rb"' unless SRC && File.file?(SRC)
    plug = Sketchup.find_support_file('Plugins')
    FileUtils.cp(SRC, File.join(plug, 'serasa_core.rb')) unless File.expand_path(File.join(plug, 'serasa_core.rb')) == SRC
    core = File.join(home_shared, 'core'); FileUtils.mkdir_p(core)
    sdir = File.expand_path(File.join(File.dirname(SRC), '..', 'scripts'))
    n = 0
    os_dir = File.expand_path(File.join(File.dirname(SRC), '..', '..', 'skills', 'serasa-os', 'scripts')) # kartu, tanya, paket
    (Dir.glob(File.join(sdir, '*.py')) + Dir.glob(File.join(os_dir, '*.py'))).each { |f| FileUtils.cp(f, core); n += 1 }
    acuan = File.expand_path(File.join(File.dirname(SRC), '..', 'katalog', 'ahs_acuan.json')); kd = File.join(home_shared, 'katalog')
    (FileUtils.mkdir_p(kd); FileUtils.cp(acuan, kd)) if File.file?(acuan)
    # modul kecil yang ikut dimuat plugin ini (archviz, perbaikan Curic): <SerasaRAB>/core/plugin/*.rb
    md = File.join(core, 'plugin'); FileUtils.mkdir_p(md)
    Dir.glob(File.join(File.dirname(SRC), 'modul', '*.rb')).each { |f| FileUtils.cp(f, md) }
    msg = []
    # folder bersama serasa-3drab dan serasa-env selalu disamakan dengan repo (setup.py masing-masing).
    # setup.py tidak lagi menaruh plugin sendiri di folder Plugins yang sudah punya serasa_core.rb.
    py = python
    { 'RAB' => 'serasa-3drab', 'Env' => 'serasa-env' }.each do |nama, skill|
      setup = File.expand_path(File.join(File.dirname(SRC), '..', '..', 'skills', skill, 'scripts', 'setup.py'))
      next unless File.file?(setup)
      (msg << "#{nama}: Python 3 belum ada"; next) unless py
      out, st = Open3.capture2e(py, setup)
      msg << "#{nama} #{st.success? ? 'ok' : 'GAGAL: ' + out.lines.last.to_s.strip[0, 120]}"
    end
    msg << rapikan
    msg << muat_modul(true)
    "Serasa #{VERSION} terpasang: #{File.join(plug, 'serasa_core.rb')} · #{n} script -> #{core} · #{msg.compact.join(' · ')}".strip
  end

  # ------------------------------------------------------------------ satu plugin: modul lain dimuat dari folder bersama
  # Di folder Plugins cukup ada serasa_core.rb. Dia memuat SerasaRAB, SerasaEnv, dan modul kecil dari folder bersama,
  # lalu menyalakan server MCP for SketchUp (plugin pihak ketiga, terenkripsi; tetap terpasang sendiri).
  LAMA = %w[serasa_skp_extract.rb serasa_env.rb serasa_archviz.rb serasa_archviz curic_scene_manager_export_fix.rb].freeze

  def shared(nama)
    File.join(File.dirname(home_shared), nama)
  end

  # file modul: [konstanta, path]. Yang punya salinan lama di Plugins dilewati (dia memuat dirinya sendiri).
  def modul_list
    plug = Sketchup.find_support_file('Plugins').to_s
    l = [['SerasaRAB', File.join(shared('SerasaRAB'), 'scripts', 'skp_extract.rb'), 'serasa_skp_extract.rb'],
         ['SerasaEnv', File.join(shared('SerasaEnv'), 'scripts', 'skp_env.rb'), 'serasa_env.rb']]
    l += Dir.glob(File.join(home_shared, 'core', 'plugin', '*.rb')).sort.map { |f| [nil, f, { 'archviz.rb' => 'serasa_archviz.rb', 'curic_fix.rb' => 'curic_scene_manager_export_fix.rb' }[File.basename(f)]] }
    l.reject { |_, f, lama| !File.file?(f) || (lama && File.exist?(File.join(plug, lama))) }
  end

  def muat_modul(ulang = false)
    @dimuat ||= {}
    ok = []; gagal = []
    # menu modul lama dimatikan: semuanya masuk satu menu "Serasa" di bawah
    $serasa_menu = $serasa_env_menu = true
    modul_list.each do |_, f, _|
      next ok << File.basename(f) if @dimuat[f] && !ulang
      begin
        file_loaded(f) if respond_to?(:file_loaded) # modul dengan menu sendiri (archviz) melewati pendaftaran menunya
        load f; @dimuat[f] = true; ok << File.basename(f)
      rescue Exception => e # modul yang rusak tidak boleh menghentikan plugin
        gagal << "#{File.basename(f)}: #{e.message[0, 80]}"
      end
    end
    "modul #{ok.join(', ')}#{gagal.empty? ? '' : ' · GAGAL ' + gagal.join('; ')}"
  end

  # pindahkan plugin Serasa lama dari Plugins ke <SerasaRAB>/plugin_lama/<tanggal> (tidak dihapus)
  def rapikan
    plug = Sketchup.find_support_file('Plugins').to_s
    ada = LAMA.select { |f| File.exist?(File.join(plug, f)) }
    return nil if ada.empty?
    arsip = File.join(home_shared, 'plugin_lama', Time.now.strftime('%Y%m%d-%H%M%S')); FileUtils.mkdir_p(arsip)
    ada.each { |f| FileUtils.mv(File.join(plug, f), File.join(arsip, f)) }
    "plugin lama dipindah (#{ada.size}) -> #{arsip}"
  end

  # ------------------------------------------------------------------ serasa.cloud
  CLOUD = 'https://os.serasa.cloud'.freeze
  CLOUD_TERBIT = 'https://klien.serasa.cloud/_terbit'.freeze

  def cloud_file
    File.join(home_shared, 'cloud.json')
  end

  def cloud_url
    (JSON.parse(File.read(cloud_file))['url'] rescue nil) || CLOUD
  end

  def tersambung?
    !(JSON.parse(File.read(cloud_file))['token'].to_s.empty? rescue true)
  end

  # Token diketik pengguna dari halaman /sambung lalu disimpan ke cloud.json oleh terbit.py.
  # Token tidak pernah lewat chat, tidak ditulis ke repo, dan tidak ditampilkan lagi setelah disimpan.
  def sambung(token = nil)
    token = token.to_s.strip
    if token.empty?
      UI.openURL("#{cloud_url}/sambung")
      j = UI.inputbox(['Token dari halaman sambung'], [''], 'Sambungkan komputer ini ke serasa.cloud')
      return 'dibatalkan' unless j
      token = j[0].to_s.strip
    end
    return 'token kosong' if token.empty?
    return 'token tidak seperti token terbit (48 huruf/angka)' unless token =~ /\A[A-Za-z0-9_-]{24,120}\z/
    py = python or return 'Python 3 belum ada di komputer ini'
    t = File.join(home_shared, 'core', 'terbit.py')
    return 'terbit.py belum terpasang: jalankan Serasa.install dari repo' unless File.file?(t)
    out, st = Open3.capture2e(py, '-c',
      "import sys; sys.path.insert(0, #{File.dirname(t).inspect}); import terbit; print(terbit.simpan_cloud(sys.argv[1], sys.argv[2], sys.argv[3]))",
      token, cloud_url, CLOUD_TERBIT)
    st.success? ? "tersambung ke #{cloud_url}" : "gagal menyimpan token: #{out.lines.last.to_s.strip}"
  end

  # Terbitkan paket viewport proyek yang modelnya sedang aktif.
  # alasan: satu kalimat kenapa modelnya berubah, tampil di log perubahan. klien: true ikut memperbarui halaman klien.
  def terbit(label = nil, alasan: nil, klien: false)
    d = (export_dir rescue nil) or return 'buka dulu model proyeknya, lalu jalankan Serasa.sync'
    return 'belum tersambung: Extensions > Serasa > Sambungkan ke serasa.cloud' unless tersambung?
    py = python or return 'Python 3 belum ada di komputer ini'
    t = File.join(home_shared, 'core', 'terbit.py')
    return 'terbit.py belum terpasang: jalankan Serasa.install dari repo' unless File.file?(t)
    cmd = [py, t, d]; cmd += ['--label', label.to_s] if label && !label.to_s.empty?
    cmd += ['--alasan', alasan.to_s] unless alasan.to_s.strip.empty?
    cmd << '--klien' if klien
    gambar_kartu(d)
    out, st = Open3.capture2e(*cmd)
    st.success? ? out.lines.last(2).map(&:strip).join(' ') : "terbit gagal: #{out.lines.last(3).map(&:strip).join(' ')}"
  end

  # Gambar kartu proyek di halaman depan: sudut iso model sekarang, disimpan ke _serasa/kartu.jpg.
  # Kamera dan potongan dikembalikan seperti semula. Kalau gagal, web mengambil gambarnya sendiri dari 3D.
  def gambar_kartu(dir)
    m = model; v = m.active_view; c0 = v.camera
    simpan = Sketchup::Camera.new(c0.eye, c0.target, c0.up, c0.perspective?)
    c0.perspective? ? (simpan.fov = c0.fov) : (simpan.height = c0.height)
    ro = m.rendering_options; cut0 = ro['DisplaySectionCuts']; ro['DisplaySectionCuts'] = false
    kotak = (JSON.parse(File.read(File.join(dir, 'model_elements.json')))['elements'] rescue [])
            .reject { |x| x['disiplin'].to_s.upcase == 'SITE' }.map { |x| x['bbox'] }.compact
    return nil if kotak.empty?
    bb = Geom::BoundingBox.new
    kotak.each { |b| bb.add(Geom::Point3d.new(b[0] / 2.54, b[1] / 2.54, b[2] / 2.54), Geom::Point3d.new(b[3] / 2.54, b[4] / 2.54, b[5] / 2.54)) }
    arah = Geom::Vector3d.new(-1, -1.12, 0.6).normalize
    cam = Sketchup::Camera.new(bb.center.offset(arah, bb.diagonal * 1.5), bb.center, Z_UP); cam.perspective = true; cam.fov = 35
    v.camera = cam
    f = File.join(dir, 'kartu.jpg')
    v.write_image(filename: f, width: 1200, height: 800, antialias: true, compression: 0.85)
    f
  rescue StandardError => e
    puts "gambar kartu dilewati: #{e.message}"
    nil
  ensure
    v.camera = simpan if simpan
    ro['DisplaySectionCuts'] = cut0 if ro
  end

  def buka_viewport
    m = Sketchup.active_model
    nama = (config['proyek'] rescue nil) || ((m && !m.path.to_s.empty?) ? File.basename(File.dirname(m.path)) : nil)
    s = nama.to_s.downcase.gsub(/[^a-z0-9]+/, '-').gsub(/-+/, '-').sub(/\A-/, '').sub(/-\z/, '')
    UI.openURL(s.empty? ? cloud_url : "#{cloud_url}/\#/#{s}/proyek/ringkas")
    'viewport dibuka di browser'
  end

  # server MCP for SketchUp: nyalakan kalau terpasang dan belum jalan
  def mcp
    app = (MCPforSketchUp::Core::Application rescue nil)
    return 'MCP for SketchUp belum terpasang' unless app
    return 'MCP sudah jalan' if app.running?
    app.start
    app.running? ? 'MCP dinyalakan' : 'MCP gagal nyala: buka Extensions > MCP Server'
  rescue StandardError => e
    "MCP gagal nyala: #{e.message[0, 100]}"
  end

  def status
    m = Sketchup.active_model
    ["Serasa #{VERSION}", "RAB #{defined?(SerasaRAB::VERSION) ? SerasaRAB::VERSION : 'belum'}", "Env #{defined?(SerasaEnv::VERSION) ? SerasaEnv::VERSION : 'belum'}",
     "Archviz #{defined?(SerasaArchitect::ArchvizPromptGenerator) ? 'ada' : 'belum'}", mcp, "Python #{python ? 'ada' : 'belum'}",
     "serasa.cloud #{tersambung? ? 'tersambung' : 'belum tersambung'}",
     "model #{m && !m.path.to_s.empty? ? File.basename(m.path) : 'belum disimpan'}", "konfigurasi #{((m && config_path) rescue nil) ? 'ada' : 'belum'}"].join(' · ')
  end
end

unless $serasa_core_menu
  $serasa_core_menu = true
  sub = UI.menu(Sketchup.version.to_i >= 16 ? 'Extensions' : 'Plugins').add_submenu('Serasa')
  sub.add_item('Sync (RAB, BBS, dashboard)') { UI.messagebox(Serasa.sync) }
  sub.add_item('Sync tanpa push Sheet') { UI.messagebox(Serasa.sync(push: false)) }
  sub.add_item('QA G3') { UI.messagebox(Serasa.qa('G3')) }
  sub.add_item('Ringkasan kode') { UI.messagebox(Serasa.q('ringkas')) }
  sub.add_item('Model terbuka & kunci') { UI.messagebox(Serasa.models_info.map { |x| "#{File.basename(x[:file])}#{x[:aktif] ? ' (aktif)' : ''}: #{x[:kunci] ? x[:kunci]['owner'] : 'bebas'}" }.join("\n")) }
  sub.add_separator
  sub.add_item('Buka viewport (serasa.cloud)') { Serasa.buka_viewport }
  sub.add_item('Terbitkan ke serasa.cloud') { UI.messagebox(Serasa.terbit) }
  sub.add_item('Sambungkan ke serasa.cloud') { UI.messagebox(Serasa.sambung) }
  sub.add_separator
  sub.add_item('Prompt render (Archviz)') {
    if defined?(SerasaArchitect::ArchvizPromptGenerator) then SerasaArchitect::ArchvizPromptGenerator.show_dialog
    else UI.messagebox('Modul Archviz belum termuat. Jalankan Serasa.install dari repo.') end }
  sub.add_separator
  sub.add_item('Status (plugin, MCP, Python)') { UI.messagebox(Serasa.status.gsub(' · ', "\n")) }
  sub.add_item('Nyalakan MCP') { UI.messagebox(Serasa.mcp) }
  sub.add_item("Tentang (v#{Serasa::VERSION})") { UI.messagebox("Serasa #{Serasa::VERSION}\nkonfigurasi: #{Serasa.config_path || 'belum'}") }
end
# modul lain dan MCP: sekali saat SketchUp mulai (MCP diberi jeda supaya ekstensinya selesai dimuat lebih dulu)
unless $serasa_core_mulai || !Sketchup.respond_to?(:find_support_file)
  $serasa_core_mulai = true
  Serasa.muat_modul
  UI.start_timer(3, false) { Serasa.muat_modul; Serasa.mcp } if defined?(UI) && UI.respond_to?(:start_timer)
end
"Serasa #{Serasa::VERSION} loaded"
