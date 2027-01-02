# sgk_sampul.rb: foto model buat lembar sampul. Model tidak berubah: tag, style, bayangan, dan kamera dikembalikan, dan tidak ada yang disimpan.
#   SGKSampul.foto('/folder/foto3d', 'nama file.skp', {'depan' => {mata: [x, y, z], tuju: [x, y], lensa: 62}, 'taman' => 'nama scene'},
#                  mati: ['STR', 'Listrik Kabel'], matahari: {lintang: -6.35, bujur: 106.8, utara: 152, tgl: [6, 21], jam: [8, 45]}, lebar: 2100, tinggi: 2800)
# Koordinat mm di model. 'tuju' cuma x dan y: kameranya datar, jadi garis tegak bangunan tetap tegak. Karena itu fotonya dibuat tinggi, lalu dipotong 3:2 di bagian bangunannya.
# utara = sudut arah utara dari sumbu hijau, searah jarum jam. Kalau matahari kosong, bayangan dibiarkan seperti di model.
module SGKSampul
  KUNCI = %w[DisplayShadows ShadowTime Light Dark NorthAngle Latitude Longitude TZOffset DisplayOnGroundPlane].freeze
  def self.foto(folder, berkas, daftar, mati: [], matahari: nil, lebar: 2100, tinggi: 1400)
    m = Sketchup.active_model; raise "model yang terbuka #{File.basename(m.path)}, bukan #{berkas}" unless File.basename(m.path) == berkas
    v = m.active_view; c = v.camera; k0 = [c.eye.clone, c.target.clone, c.up.clone, c.perspective?, c.perspective? ? c.fov : nil]; st = m.styles.selected_style
    s = m.shadow_info; s0 = KUNCI.map { |k| [k, s[k]] }; pt = ->(a) { Geom::Point3d.new(*a.map { |n| n.mm }) }; m.start_operation('foto sampul', true)
    begin
      m.layers.each { |l| l.visible = !mati.include?(l.name) }
      if matahari
        s['Latitude'] = matahari[:lintang]; s['Longitude'] = matahari[:bujur]; s['TZOffset'] = matahari[:zona] || 7.0; s['NorthAngle'] = matahari[:utara].to_f
        s['ShadowTime'] = Time.utc(Time.now.year, *matahari[:tgl], *matahari[:jam], 0); s['Light'] = 88; s['Dark'] = 48; s['DisplayOnGroundPlane'] = false; s['DisplayShadows'] = true
      end
      daftar.each do |nama, a|
        if a.is_a?(String)
          p = m.pages[a] or raise "scene #{a} tidak ada"; m.styles.selected_style = p.style if p.style; k = p.camera; q = Sketchup::Camera.new(k.eye, k.target, k.up, k.perspective?); q.fov = k.fov if k.perspective?
        else
          t = a[:tuju]; t = [*t, a[:mata][2]] if t.size == 2; q = Sketchup::Camera.new(pt.(a[:mata]), pt.(t), Z_AXIS, true); q.fov = a[:lensa] || 60
        end
        v.camera = q; v.write_image(filename: File.join(folder, "#{nama}.png"), width: a.is_a?(Hash) && a[:lebar] || lebar, height: a.is_a?(Hash) && a[:tinggi] || tinggi, antialias: true)
      end
    ensure
      m.abort_operation; m.styles.selected_style = st if st; s0.each { |k, n| s[k] = n }; k = Sketchup::Camera.new(k0[0], k0[1], k0[2], k0[3]); k.fov = k0[4] if k0[3]; v.camera = k
    end
    daftar.keys.join(' ')
  end
end
