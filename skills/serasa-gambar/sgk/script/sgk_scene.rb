# SGK scene: membuat gaya hitam putih + scene gambar kerja (paralel, bidang potong) di model SketchUp. Tidak mengubah scene/gaya lain.
module SGKScene
  extend self
  GAYA = 'SGK Hitam Putih'
  TAG = 'GK-Bidang Potong'
  ROP = { 'RenderMode' => 1, 'EdgeColorMode' => 1, 'ForegroundColor' => 'black', 'BackgroundColor' => 'white', 'FaceFrontColor' => 'white', 'FaceBackColor' => 'white', 'SectionDefaultCutColor' => 'black',
    'SectionDefaultFillColor' => 'white', 'SectionCutFilled' => false, 'SectionCutWidth' => 1, 'DisplaySectionCuts' => true, 'DisplaySectionPlanes' => false, 'DrawSilhouettes' => true, 'SilhouetteWidth' => 1, 'DrawDepthQue' => false,
    'DrawLineEnds' => false, 'ExtendLines' => false, 'JitterEdges' => false, 'DrawHorizon' => false, 'DrawGround' => false, 'DisplayText' => false, 'DisplayDims' => false, 'DisplaySketchAxes' => false, 'DisplayWatermarks' => false, 'DisplayFog' => false,
    'DrawHidden' => false, 'DrawHiddenGeometry' => false, 'DrawHiddenObjects' => false, 'HideConstructionGeometry' => true, 'AmbientOcclusion' => false, 'Texture' => false, 'ModelTransparency' => false, 'ShowViewName' => false }
  DASAR = Sketchup.find_support_file('02HiddenLine.style', 'Styles/Default Styles') || '/Applications/SketchUp 2026/SketchUp.app/Contents/Resources/styles/Default Styles/02HiddenLine.style'

  def gaya(m)
    s = m.styles.find { |x| x.name == GAYA }
    unless s
      ada = m.styles.map(&:name); raise 'gaya dasar gagal dimuat' unless m.styles.add_style(DASAR, true); s = m.styles.find { |x| !ada.include?(x.name) }; s.name = GAYA
      s.description = 'Standar gambar kerja: garis hitam, muka putih, tanpa bayangan.'
    end
    m.styles.selected_style = s; ROP.each { |k, v| m.rendering_options[k] = (v.is_a?(String) ? Sketchup::Color.new(v) : v) rescue nil }; m.styles.update_selected_style; s
  end

  # awal: scene acuan yang semua objeknya tampil. daftar: [{nama, arah: :atas|:utara|:selatan|:timur|:barat (arah pandang), potong: [x,y,z] mm atau nil, mati: [tag]}]
  # tengah: titik mm di tengah model
  def buat(awal, tengah, daftar, tinggi_mm = 9000)
    m = Sketchup.active_model; semula = m.pages.selected_page; tr = m.options['PageOptions']['ShowTransition']; m.options['PageOptions']['ShowTransition'] = false
    tag = m.layers[TAG] || m.layers.add(TAG); m.start_operation('Scene gambar kerja', true); hasil = []
    daftar.each do |d|
      m.pages.selected_page = m.pages[awal]; m.layers.each { |l| l.visible = !d[:mati].include?(l.name) && l != tag }
      gaya(m); m.shadow_info['DisplayShadows'] = false
      v = { atas: [0, 0, -1], utara: [0, 1, 0], selatan: [0, -1, 0], timur: [1, 0, 0], barat: [-1, 0, 0] }[d[:arah]]; up = d[:arah] == :atas ? [0, 1, 0] : [0, 0, 1]
      sp = nil
      if d[:potong]
        nm = "SGK #{d[:nama]}"; m.entities.grep(Sketchup::SectionPlane).select { |x| x.name == nm }.each(&:erase!)
        n = d[:normal] || v; sp = m.entities.add_section_plane([d[:potong].map(&:mm), n]); sp.name = nm; sp.layer = tag
      end
      m.entities.active_section_plane = sp
      c = Geom::Point3d.new(*tengah.map(&:mm)); e = c.offset(Geom::Vector3d.new(*v).reverse, 30_000.mm)
      cam = Sketchup::Camera.new(e, c, up); cam.perspective = false; cam.height = tinggi_mm.mm; m.active_view.camera = cam
      m.pages.erase(m.pages[d[:nama]]) if m.pages[d[:nama]]
      pg = m.pages.add(d[:nama]); pg.transition_time = 0; pg.description = d[:ket].to_s; hasil << [pg.name, pg.style.name]
    end
    m.commit_operation; m.pages.selected_page = semula if semula; m.options['PageOptions']['ShowTransition'] = tr
    hasil
  end
end
