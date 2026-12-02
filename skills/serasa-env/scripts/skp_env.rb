# serasa_env.rb - plugin SketchUp untuk skill serasa-env (Viewport Analisis Lingkungan). Windows & Mac.
#
# Agen cukup cek:   defined?(SerasaEnv) ? SerasaEnv::VERSION : 'belum'
# Pasang/perbarui:  load "<skill>/scripts/skp_env.rb"; SerasaEnv.install_plugin
#
# API untuk agen (lewat MCP SketchUp, eval_ruby):
#   SerasaEnv.check                      -> JSON: versi, model aktif (path, judul), folder proyek, Python, viewport terpasang
#   SerasaEnv.tags                       -> JSON: semua Tag + visibilitas + jumlah objek (untuk memilih Tag yang dikecualikan)
#   SerasaEnv.export(exclude_tags: [..]) -> ekspor elemen ke <proyek>/_serasa_env/<nama>_model3d.json + leaf_meta.json
#   SerasaEnv.prepare                    -> klasifikasi + bangun model analisis (tools.py prepare)
#   SerasaEnv.viewport                   -> nyalakan & buka Viewport Analisis (http://localhost:8766)
# Model SketchUp TIDAK diubah (Tag, geometri, visibilitas tetap).
require 'json'
require 'fileutils'
require 'open3'

module SerasaEnv
  VERSION = '1.0'
  EXPORT_FORMAT = 4
  PORT = 8766
  SRC = File.expand_path(__FILE__) rescue nil
  WIN = (Sketchup.platform == :platform_win rescue RUBY_PLATFORM =~ /mswin|mingw/)
  SKIP_DEFS = /SCF|CAY|Decid|tree|pohon|car|mobil|motor|person|people|entourage/i
  SKIP_LAYERS = /KONTUR|PLAN|STREET|VEGET|CAR BIKE|AMBIENCE|ENTOURAGE/i   # tapak, lingkungan, vegetasi (PLAN juga menangkap PLANTER)
  module_function

  # ---------------------------------------------------------------- instalasi & lingkungan
  def home_shared
    WIN ? File.join(ENV['APPDATA'].to_s.tr('\\', '/'), 'SerasaEnv') : File.expand_path('~/Library/Application Support/SerasaEnv')
  end

  def skill_dir
    d = File.expand_path('..', File.dirname(SRC.to_s))
    File.file?(File.join(d, 'viewport', 'tools.py')) ? d : nil
  end

  def home
    File.file?(File.join(home_shared, 'viewport', 'tools.py')) ? home_shared : skill_dir
  end

  def env
    JSON.parse(File.read(File.join(home_shared, 'env.json'))) rescue {}
  end

  def py_ok?(exe)
    return false unless exe && File.file?(exe)
    out, st = Open3.capture2e(exe, '-c', 'import sys; print(sys.version_info >= (3, 8))')
    st.success? && out.include?('True')
  rescue StandardError
    false
  end

  # Python: env.json (dicatat setup.py) -> lokasi umum. Path absolut supaya tidak bergantung PATH.
  def python
    c = [env['python']]
    if WIN
      la = ENV['LOCALAPPDATA'].to_s.tr('\\', '/')
      c += Dir.glob("#{la}/Programs/Python/Python3*/python.exe").sort.reverse
      c += Dir.glob('C:/Program Files/Python3*/python.exe').sort.reverse + Dir.glob('C:/Python3*/python.exe').sort.reverse
      c += ENV['PATH'].to_s.split(';').map { |d| File.join(d.tr('\\', '/'), 'python.exe') }.reject { |p| p =~ /WindowsApps/i }
    else
      c += %w[/opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3]
      c << '/usr/bin/python3' if File.directory?('/Library/Developer/CommandLineTools') || File.directory?('/Applications/Xcode.app')
    end
    c.compact.uniq.find { |p| py_ok?(p) }
  end

  def python_bg
    py = python or return nil
    w = File.join(File.dirname(py), 'pythonw.exe')
    WIN && File.file?(w) ? w : py
  end

  # Pasang/perbarui: setup.py (plugin ke semua versi SketchUp + folder bersama). Fallback: salin plugin ke versi ini saja.
  def install_plugin
    return 'gagal: script tidak dimuat dari file (pakai load "<path>")' unless SRC && File.file?(SRC)
    setup = [skill_dir, home_shared].compact.map { |d| File.join(d, 'scripts', 'setup.py') }.find { |f| File.file?(f) }
    py = python
    if setup && py
      out, st = Open3.capture2e(py, setup)
      return "Serasa Env #{VERSION}: #{st.success? ? 'terpasang' : 'sebagian gagal'}\n#{out}"
    end
    dir = Sketchup.find_support_file('Plugins')
    dest = File.join(dir, 'serasa_env.rb')
    FileUtils.cp(SRC, dest) unless File.expand_path(dest) == SRC
    msg = "plugin terpasang #{VERSION}: #{dest}"
    msg += py ? '' : ' · Python 3 belum ada -> viewport belum bisa jalan. ' +
                     (WIN ? 'Klik dua kali setup.bat di folder skill (memasang Python lewat winget).' : 'Klik dua kali setup.command di folder skill.')
    msg
  end

  # ---------------------------------------------------------------- proyek & viewport
  def project_dir(m = Sketchup.active_model)
    m && !m.path.to_s.empty? ? File.dirname(m.path) : nil
  end

  # folder proyek = folder di atas folder .skp bila .skp ada di subfolder SKP/ (mis. 0114_JRM HOUSE/SKP/model.skp)
  def project_root(m = Sketchup.active_model)
    d = project_dir(m) or return nil
    File.basename(d) =~ /\A(skp|sketchup|3d|model)\z/i ? File.dirname(d) : d
  end

  def tools_py
    h = home or return nil
    f = File.join(h, 'viewport', 'tools.py'); File.file?(f) ? f : nil
  end

  def run_tools(args, wait: false)
    t = tools_py or return 'viewport belum terpasang -> SerasaEnv.install_plugin'
    py = wait ? python : python_bg
    return 'Python 3 belum ada -> jalankan setup' + (WIN ? '.bat' : '.command') + ' di folder skill' unless py
    if wait
      out, = Open3.capture2e(py, t, *args); return out.strip
    end
    log = File.join(File.dirname(t), 'server.log')
    opt = { [:out, :err] => [log, 'a'], in: (WIN ? 'NUL' : '/dev/null') }
    if WIN then opt[:new_pgroup] = true else opt[:pgroup] = true end
    Process.detach(Process.spawn(py, t, *args, opt)); 'ok'
  rescue StandardError => e
    "gagal menjalankan tools.py: #{e}"
  end

  def check
    m = Sketchup.active_model
    { plugin: VERSION, model: m && m.path, title: m && m.title, project: project_root(m), home: home, python: python,
      viewport: !tools_py.nil?, prepared: !!(project_root(m) && File.file?(File.join(project_root(m), '_serasa_env', 'env_model3d.json'))) }.to_json
  end

  def prepare(dir = nil)
    dir ||= project_root or return 'simpan model dulu (belum punya path)'
    run_tools(['prepare', '--project', dir], wait: true)
  end

  def viewport(dir = nil)
    dir ||= project_root or return 'simpan model dulu (belum punya path)'
    run_tools(['open', '--project', dir], wait: true)
  end

  def stop_viewport
    run_tools(['stop'], wait: true)
  end

  # ---------------------------------------------------------------- daftar Tag
  def tags
    m = Sketchup.active_model; cnt = Hash.new(0)
    walk = lambda { |es, d| return if d > 8; es.each { |e| next unless e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance); cnt[e.layer.name] += 1; walk.call(e.definition.entities, d + 1) } }
    walk.call(m.entities, 0)
    m.layers.map { |l| { name: l.name, visible: l.visible?, objects: cnt[l.name] } }.to_json
  end

  # ---------------------------------------------------------------- ekspor (format 4 + leaf_meta)
  def mm(v) v.to_mm end
  def r1(x) y = (x * 10).round; y % 10 == 0 ? y / 10 : y / 10.0 end

  def instance?(e, ex)
    (e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance)) && e.visible? && e.layer.visible? &&
      e.definition.name !~ SKIP_DEFS && !ex.include?(e.layer.name)
  end

  def m12(t)
    a = t.to_a; w = a[15].to_f; w = 1.0 if w == 0
    [a[0], a[1], a[2], a[4], a[5], a[6], a[8], a[9], a[10]].map { |x| (x / w).round(7) } + [a[12], a[13], a[14]].map { |x| r1(x / w * 25.4) }
  end

  def def_geo(d, cache)
    cache[d.entityID] ||= begin
      f_out = []; v = []; t = []; use = Hash.new(0)
      d.entities.each { |f|
        next unless f.is_a?(Sketchup::Face) && f.visible? && f.layer.visible?
        me = f.mesh(0); base = v.length / 3
        me.points.each { |p| v << r1(p.x.to_mm) << r1(p.y.to_mm) << r1(p.z.to_mm) }
        n = 0
        me.polygons.each { |poly| next unless poly.length == 3; poly.each { |i| t << base + i.abs - 1 }; n += 1 }
        mt = f.material || f.back_material
        f_out << [mt, n]; f.edges.each { |ed| use[ed.entityID] += 1 }
      }
      { name: d.name, f: f_out, v: v, t: t, empty: f_out.empty?, closed: !use.empty? && use.values.all? { |k| k == 2 } }
    end
  end

  # urutan daun sama dengan klasifikasi: induk dulu, lalu anak (kedalaman maks 12)
  def walk_leaves(ent, tr, inh, path, tagl, out, ex, depth = 0)
    return if depth > 12
    d = ent.definition; t = tr * ent.transformation; inh = ent.material || inh
    path += [d.name]; tagl += [ent.layer.name] unless tagl.include?(ent.layer.name)
    out << [d, t, inh, path, tagl, ent.persistent_id]
    d.entities.each { |c| walk_leaves(c, t, inh, path, tagl, out, ex, depth + 1) if instance?(c, ex) }
    out
  end

  # exclude_tags: nama Tag yang tidak ikut analisis (mis. struktur skematik, furnitur) — Tag di model TIDAK diubah.
  def export(dir = nil, exclude_tags: [], name: nil)
    m = Sketchup.active_model
    dir ||= project_root(m) or return 'simpan model dulu (belum punya path)'
    ex = exclude_tags.map(&:to_s)
    out_dir = File.join(dir, '_serasa_env'); FileUtils.mkdir_p(out_dir)
    name ||= File.basename(m.path.to_s, '.skp').gsub(/[^\w\-]+/, '_')
    t0 = Time.now; cache = {}; mats = []; mat_idx = {}; defs = []; def_idx = {}
    mat = lambda { |mt|
      return -1 unless mt
      mat_idx[mt.name] ||= (mats << [mt.display_name, mt.color.red, mt.color.green, mt.color.blue, (mt.alpha * 255).round]; mats.length - 1)
    }
    roots = m.entities.select { |e| instance?(e, ex) && e.layer.name !~ SKIP_LAYERS }
    objects = []; meta = {}; tris = 0; skipped = Hash.new(0)
    m.entities.each { |e| next unless e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance); skipped[e.layer.name] += 1 if ex.include?(e.layer.name) || !e.layer.visible? }
    roots.each { |r|
      lv = []; lm = []
      walk_leaves(r, Geom::Transformation.new, nil, [], [], [], ex).each { |d, t, inh, path, tagl, epid|
        g = def_geo(d, cache); next if g[:empty]
        di = (def_idx[d.entityID] ||= (defs << d; defs.length - 1))
        lv << [di, m12(t), inh ? mat.call(inh) : -1]; lm << [epid, path, tagl]
        tris += g[:t].length / 3
      }
      next if lv.empty?
      bb = r.bounds
      objects << { pid: r.persistent_id, name: r.definition.name, layer: r.layer.name,
                   bbox: [mm(bb.min.x).round, mm(bb.min.y).round, mm(bb.min.z).round, mm(bb.max.x).round, mm(bb.max.y).round, mm(bb.max.z).round], leaves: lv }
      meta[r.persistent_id.to_s] = lm
    }
    dj = defs.map { |d| g = cache[d.entityID]; { name: g[:name], f: g[:f].map { |mt, n| [mat.call(mt), n] }, v: g[:v], t: g[:t], e: [], c: g[:closed] ? 1 : 0 } }
    res = { format: EXPORT_FORMAT, plugin: "serasa-env #{VERSION}", model: m.path, model_title: m.title, model_mtime: (File.mtime(m.path).to_f rescue nil),
            exported: Time.now.strftime('%Y-%m-%d %H:%M:%S'), revision: Time.now.to_f.to_s, exclude_tags: ex, materials: mats, defs: dj, objects: objects,
            stats: { objects: objects.length, defs: dj.length, tris: tris, seconds: (Time.now - t0).round(1) } }
    path = File.join(out_dir, "#{name}_model3d.json")
    File.write(path + '.tmp', JSON.generate(res)); File.rename(path + '.tmp', path)
    File.write(File.join(out_dir, 'leaf_meta.json'), JSON.generate(meta))
    { ok: true, export: File.basename(path), folder: out_dir, objects: objects.length, defs: dj.length, tris: tris, seconds: (Time.now - t0).round(1),
      excluded_or_hidden_tags: skipped }.to_json
  end
end

# menu Extensions > Serasa Env (sekali per sesi SketchUp)
unless $serasa_env_menu
  $serasa_env_menu = true
  sub = UI.menu(Sketchup.version.to_i >= 16 ? 'Extensions' : 'Plugins').add_submenu('Serasa Env')
  sub.add_item('Buka Viewport Analisis') { r = SerasaEnv.viewport; UI.messagebox(r) if r =~ /gagal|belum|simpan/i }
  sub.add_item('Hentikan Viewport') { UI.messagebox(SerasaEnv.stop_viewport) }
  sub.add_separator
  sub.add_item('Pasang ulang / perbarui') { UI.messagebox(SerasaEnv.install_plugin) }
  sub.add_item("Tentang (v#{SerasaEnv::VERSION})") {
    UI.messagebox("Serasa Env #{SerasaEnv::VERSION}\nviewport: #{SerasaEnv.home || '-'}\nPython: #{SerasaEnv.python || 'belum ada'}")
  }
end
'SerasaEnv ' + SerasaEnv::VERSION + ' loaded'
