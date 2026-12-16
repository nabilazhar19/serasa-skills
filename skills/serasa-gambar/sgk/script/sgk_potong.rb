# SGK potong: mengiris model SketchUp dan mengembalikan poligon 2D per elemen (mm). Hanya membaca model.
# SGKPotong.iris(ents, tr, axis, c, tags_off) -> [{name,path,tag,mat,loops:[[[u,v],...],...]}]
# axis :z (denah, u=x v=y), :y (melintang, u=x v=z), :x (memanjang, u=y v=z)
module SGKPotong
  M = 25.4
  extend self
  def iris(ents, tr, axis, c, off = [], maxf = 4000)
    @ax = { x: [0, 1, 2], y: [1, 0, 2], z: [2, 0, 1] }[axis]; @c = c.to_f; @out = []; @off = off; @maxf = maxf
    jalan(ents, tr, '', 'Untagged', nil); @out
  end

  def jalan(ents, t, path, tag, mat)
    faces = ents.grep(Sketchup::Face)
    if faces.any? && faces.size <= @maxf
      seg = []; mats = Hash.new(0.0)
      faces.each do |f|
        ps = f.mesh(0); pts = (1..ps.count_points).map { |i| ps.point_at(i).transform(t).to_a.map { |q| q * M } }
        kena = false
        ps.polygons.each { |pl| s = tri(pl.map { |i| pts[i.abs - 1] }); (seg << s; kena = true) if s }
        mats[f.material.display_name] += f.area if kena && f.material
      end
      lp = rantai(seg)
      n = path.split('/').last.to_s
      @out << { name: n, path: path, tag: tag, mat: mat || mats.max_by { |_, v| v }&.first, loops: lp } unless lp.empty?
    end
    ents.each do |e|
      next unless e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance)
      tg = e.layer.name == 'Layer0' ? tag : e.layer.name
      next if @off.include?(tg)
      n = e.name.to_s.empty? ? e.definition.name : e.name
      jalan(e.definition.entities, t * e.transformation, "#{path}/#{n}", tg, e.material ? e.material.display_name : mat)
    end
  end

  def tri(p)
    k, u, v = @ax; d = p.map { |q| q[k] - @c }
    d = d.map { |q| q.abs < 1e-4 ? 1e-4 : q }
    return nil if d.all? { |q| q > 0 } || d.all? { |q| q < 0 }
    r = []
    3.times { |i| j = (i + 1) % 3; next if d[i] * d[j] > 0; s = d[i] / (d[i] - d[j]); r << [p[i][u] + (p[j][u] - p[i][u]) * s, p[i][v] + (p[j][v] - p[i][v]) * s] }
    r.size == 2 && jarak(r[0], r[1]) > 0.02 ? r : nil
  end

  def jarak(a, b); Math.hypot(a[0] - b[0], a[1] - b[1]); end
  def kunci(p); [(p[0] * 5).round, (p[1] * 5).round]; end

  # segmen bebas arah -> loop tertutup
  def rantai(seg)
    adj = Hash.new { |h, k| h[k] = [] }; pos = {}
    seg.each_with_index { |(a, b), i| ka, kb = kunci(a), kunci(b); next if ka == kb; pos[ka] ||= a; pos[kb] ||= b; adj[ka] << [kb, i]; adj[kb] << [ka, i] }
    used = {}; loops = []
    adj.keys.each do |k0|
      while (st = adj[k0].find { |_, i| !used[i] })
        l = [k0]; cur = st[0]; used[st[1]] = true
        while cur != k0
          l << cur; nx = adj[cur].find { |_, i| !used[i] } or break
          used[nx[1]] = true; cur = nx[0]
        end
        loops << sederhana(l.map { |k| pos[k] }) if cur == k0 && l.size > 2
      end
    end
    loops.reject { |l| l.size < 3 || luas(l).abs < 1 }
  end

  def luas(l); s = 0.0; l.each_index { |i| a = l[i]; b = l[(i + 1) % l.size]; s += a[0] * b[1] - b[0] * a[1] }; s / 2; end

  def sederhana(l)
    loop do
      i = l.each_index.find { |q| a, b, c = l[q - 1], l[q], l[(q + 1) % l.size]; ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])).abs < 0.05 * [jarak(a, c), 1].max }
      break unless i && l.size > 3
      l = l.dup; l.delete_at(i)
    end
    l
  end

  # gabung poligon yang bersebelahan (sisi yang berimpit dihapus) -> loop baru. Loop luar dibuat CCW.
  def gabung(loops)
    ed = []
    loops.each { |l| l = l.reverse if luas(l) < 0; l.each_index { |i| ed << [l[i], l[(i + 1) % l.size]] } }
    sisa = []
    gr = ed.group_by { |a, b| dx, dy = b[0] - a[0], b[1] - a[1]; n = Math.hypot(dx, dy); dx /= n; dy /= n; (dx = -dx; dy = -dy) if dx < -1e-6 || (dx.abs <= 1e-6 && dy < 0); [(dx * 500).round, (dy * 500).round, ((a[0] * dy - a[1] * dx) / 0.5).round] }
    gr.each do |_, es|
      a, b = es[0]; n = jarak(a, b); d = [(b[0] - a[0]) / n, (b[1] - a[1]) / n]; o = a
      w = Hash.new(0); iv = es.map { |p, q| [p, q].map { |r| (((r[0] - o[0]) * d[0] + (r[1] - o[1]) * d[1]) * 10).round / 10.0 } }
      cut = iv.flatten.uniq.sort
      cut.each_cons(2) { |s, t| k = iv.sum { |x, y| x < y ? (x <= s && y >= t ? 1 : 0) : (y <= s && x >= t ? -1 : 0) }; w[[s, t]] = k }
      w.each { |(s, t), k| next if k == 0 || t - s < 0.15; s, t = t, s if k < 0; sisa << [[o[0] + d[0] * s, o[1] + d[1] * s], [o[0] + d[0] * t, o[1] + d[1] * t]] }
    end
    asli = loops.flatten(1); dekat = ->(p) { q = asli.min_by { |v| jarak(v, p) }; jarak(q, p) < 0.6 ? q : p }   # kembalikan ke titik asli supaya sisi miring tetap tersambung
    rantai(sisa.map { |x, y| [dekat[x], dekat[y]] })
  end

  # geser loop ke dalam sejauh d (mm)
  def susut(l, d)
    l = l.reverse if luas(l) < 0; n = l.size
    nr = (0...n).map { |i| a, b = l[i], l[(i + 1) % n]; q = jarak(a, b); [-(b[1] - a[1]) / q, (b[0] - a[0]) / q] }
    (0...n).map { |i| m1, m2 = nr[i - 1], nr[i]; k = 1 + m1[0] * m2[0] + m1[1] * m2[1]; k = 0.2 if k < 0.2; [l[i][0] + d * (m1[0] + m2[0]) / k, l[i][1] + d * (m1[1] + m2[1]) / k] }
  end
end
