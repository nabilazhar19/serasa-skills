# SGK notasi: kolom keterangan dengan leader yang dijamin tidak silang, pemeriksa silang, tabel, gambar, viewport terpotong.
# ATURAN: leader tidak boleh memotong rantai dimensi, garis as, garis peil, garis potong, atau leader lain.
# Urutan dari objek ke luar: gambar -> keterangan (leader pendek + teks) -> rantai dimensi -> as / peil.
module SGK
  # ---- catatan garis per halaman
  def mulai_cek; @cat = []; @tks = []; end
  def catat(j, x0, y0, x1, y1); (@cat ||= []) << [j, [x0, y0], [x1, y1], @nld]; end
  def potong2(a, b, c, d)
    o = ->(p, q, r) { (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) }
    o1, o2, o3, o4 = o[a, b, c], o[a, b, d], o[c, d, a], o[c, d, b]
    (o1 * o2 < -1e-9) && (o3 * o4 < -1e-9)
  end
  # pasangan yang dilarang silang
  def silang
    ld = @cat.select { |c| c[0] == :leader }; ln = @cat - ld; gp = ln.select { |c| c[0] == :potong }; dm = ln.select { |c| c[0] == :dim }
    r = []
    ld.each { |l| ln.each { |m| r << [l, m] if potong2(l[1], l[2], m[1], m[2]) } }
    ld.combination(2) { |l, m| r << [l, m] if l[3] != m[3] && potong2(l[1], l[2], m[1], m[2]) }
    gp.each { |l| dm.each { |m| r << [l, m] if potong2(l[1], l[2], m[1], m[2]) } }
    r
  end

  # teks yang saling menimpa atau dilewati leader / keluar bingkai. Batas kotak teks dikecilkan karena tinggi baris > tinggi huruf
  def tumpuk
    b = (@tks || []).reject { |q| q[6] }.map { |t, x0, y0, x1, y1| [t, x0 + 0.2, y0 + 0.15, x1 - 0.2, y1 - 0.15] }; r = []
    b.combination(2) { |p, q| r << [p[0], q[0]] if p[1] < q[3] && q[1] < p[3] && p[2] < q[4] && q[2] < p[4] }
    (@cat || []).each { |c| next if c[0] == :potong; b.each { |t, x0, y0, x1, y1| ku = [[x0, y0], [x1, y1]], [[x0, y1], [x1, y0]]; r << [c[0], t] if ku.any? { |u, v| potong2(u, v, c[1], c[2]) } } }
    b.each { |t, x0, y0, x1, y1| r << [:keluar, t] if x0 < BINGKAI[0] || x1 > BINGKAI[2] || y0 < BINGKAI[1] || y1 > BINGKAI[3] || (x0 < KX && x1 > KX) }
    r.uniq
  end

  # panjang total leader terpendek = tidak ada yang silang (pasangan titik dan ujung teks ditukar sampai tidak bisa lebih pendek)
  # sisi :kanan / :kiri. items [[x, y, teks], ...] koordinat kertas. x = posisi teks, siku = jarak siku dari teks. y0 = mulai (atas), atau :tengah
  def notasi(sisi, x, items, o = {})
    return if items.empty?
    h = o[:h] || 1.9; sk = o[:siku] || 5; jr = h * 1.5; gap = o[:gap] || 1.7; dr = sisi == :kanan ? 1 : -1; xe = x - dr * sk
    items = items.sort_by { |i| i[1] }; tg = items.map { |i| i[2].split("\n").size * jr }
    tot = tg.sum + gap * (items.size - 1)
    tt = []; y = o[:y0] || (items.sum { |i| i[1] } / items.size - tot / 2); items.each_index { |i| tt << y; y += tg[i] + gap }
    # geser agar tiap teks sedekat mungkin ke titiknya tanpa tumpang tindih (kecuali y0 dipatok)
    unless o[:y0]
      a = items.each_index.map { |i| items[i][1] - tg[i] / 2 }; tt = a.dup
      200.times { (0...items.size - 1).each { |i| d = tt[i] + tg[i] + gap - tt[i + 1]; (tt[i] -= d / 2; tt[i + 1] += d / 2) if d > 1e-3 } }
      if o[:min] && tt[0] < o[:min] then s = o[:min]; items.each_index { |i| tt[i] = [tt[i], s].max; s = tt[i] + tg[i] + gap } end
      if o[:max] then s = o[:max]; (items.size - 1).downto(0) { |i| tt[i] = [tt[i], s - tg[i]].min; s = tt[i] - gap } end
    end
    urut = items.each_index.to_a; pr = ->(i, k) { [xe, tt[k] + tg[urut[k]] / 2] }
    if tg.uniq.size == 1
      ub = true
      while ub
        ub = false
        urut.each_index.to_a.combination(2) { |p, q| a, b = items[urut[p]], items[urut[q]]; yp, yq = tt[p] + tg[0] / 2, tt[q] + tg[0] / 2; l = ->(m, yy) { Math.hypot(m[0] - xe, m[1] - yy) }
          (urut[p], urut[q] = urut[q], urut[p]; ub = true) if l[a, yq] + l[b, yp] < l[a, yp] + l[b, yq] - 1e-6 }
      end
    end
    urut.each_with_index do |i, k2|
      it = items[i]; yt = tt[k2] + tg[i] / 2; @nld = (@nld || 0) + 1
      lapis('NOTASI') { grup { bulat(it[0], it[1], 0.42, nil, isi: 0); [[[it[0], it[1]], [xe, yt]], [[xe, yt], [x - dr, yt]]].each { |a, b| garis(*a, *b, TB[:tipis]); catat(:leader, *a, *b) }
        br = it[2].split("\n"); br.each_with_index { |s, j| teks(s, x, yt + (j - (br.size - 1) / 2.0) * jr, h, j: sisi == :kanan ? :cl : :cr) } } }
    end
    @nld += 1; tt
  end

  # ---- tabel. kol [[judul, lebar, :l/:c/:r], ...]; baris = array sel, atau {judul: 'TEKS'} untuk baris pemisah. mengembalikan y akhir
  def bungkus_mm(t, w, h); l = ['']; t.split(' ').each { |k| q = (l.last + ' ' + k).strip; lebar(q.upcase, h) > w && !l.last.empty? ? l << k : l[-1] = q }; l; end
  def tabel(x, y, kol, baris, o = {})
    h = o[:h] || 1.75; pd = 1.1; jr = h * 1.5; w = kol.sum { |c| c[1] }; y0 = y; tm = TB[:tipis]; xs = [x]; kol.each { |c| xs << xs.last + c[1] }
    tulis = ->(r, yy, b) { br = r.each_with_index.map { |s, i| s.to_s.split("\n").flat_map { |q| bungkus_mm(q, kol[i][1] - 2 * pd, h) } }; n = [br.map(&:size).max, 1].max; th = n * jr + 1.5
      r.each_index { |i| a = kol[i][2] || :l; xx = { l: xs[i] + pd, c: (xs[i] + xs[i + 1]) / 2, r: xs[i + 1] - pd }[a]; br[i].each_with_index { |s, j| teks(s, xx, yy + th / 2 + (j - (br[i].size - 1) / 2.0) * jr, h, j: { l: :cl, c: :cc, r: :cr }[a], b: b) } }; th }
    lapis('TEKS') do
      unless o[:tanpa_judul]
        n = kol.map { |c| c[0].split("\n").size }.max; th = n * jr + 2; kotak(x, y, x + w, y + th, TB[:sedang], isi: 225); kol.each_with_index { |c, i| c[0].split("\n").each_with_index { |s, j| m = c[0].split("\n").size; teks(s, (xs[i] + xs[i + 1]) / 2, y + th / 2 + (j - (m - 1) / 2.0) * jr, h, j: :cc, b: true) } }; y += th
      end
      seg = y; tutup = ->(yy) { xs[1..-2].each { |q| garis(q, seg, q, yy, tm) } if yy > seg }
      baris.each do |r|
        if r.is_a?(Hash)
          tutup[y]; th = jr + 1.7; kotak(x, y, x + w, y + th, tm, isi: 240); teks(r[:judul], x + pd, y + th / 2, h, j: :cl, b: true); teks(r[:kanan], x + w - pd, y + th / 2, h, j: :cr, b: true) if r[:kanan]; y += th; seg = y
        else th = tulis[r, y, false]; y += th; garis(x, y, x + w, y, tm) end
      end
      tutup[y]; garis(x, y0, x + w, y0, TB[:sedang]) ; [x, x + w].each { |q| garis(q, y0, q, y, TB[:sedang]) }; garis(x, y, x + w, y, TB[:sedang])
    end
    y
  end
  # tinggi tabel tanpa menggambar (untuk memecah halaman)
  def tinggi_baris(kol, r, h = 1.75); return h * 1.5 + 1.7 if r.is_a?(Hash); n = r.each_with_index.map { |s, i| s.to_s.split("\n").flat_map { |q| bungkus_mm(q, kol[i][1] - 2.2, h) }.size }.max; [n, 1].max * h * 1.5 + 1.5; end
  def pecah(kol, baris, tinggi, h = 1.75) # daftar kolom berisi baris yang muat; judul tidak ditinggal sendirian di bawah
    out = [[]]; s = 0.0; baris.each { |r| t = tinggi_baris(kol, r, h); if s + t > tinggi then bw = out.last.last.is_a?(Hash) ? [out.last.pop] : []; out << bw; s = bw.sum { |q| tinggi_baris(kol, q, h) } end; out.last << r; s += t }; out
  end

  def gambar(path, x0, y0, x1, y1, bingkai = true) # pas di tengah kotak, rasio dijaga
    ir = Sketchup::ImageRep.new(path); r = ir.width.to_f / ir.height; w, h = x1 - x0, y1 - y0; w > h * r ? w = h * r : h = w / r
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0; b = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]; taruh Layout::Image.new(path, ab(*b)); kotak(*b, TB[:tipis]) if bingkai; b
  end

  # viewport dipotong ke kotak kertas klip [x0,y0,x1,y1]
  def jendela_klip(skp, scene, skala, bingkai, jangkar, klip)
    r = 9000.0 / skala * 1.6; v = jendela(skp, scene, skala, [200 - r, 150 - r, 200 + r, 150 + r], jangkar); v.clip_mask = Layout::Rectangle.new(ab(*klip)); v.render if v.render_needed?; v
  end

  # penghapus garis (garis sambungan antar potongan dinding yang tertutup plester)
  def hapus(x0, y0, x1, y1, w = 0.45); lapis('HATCH') { garis(x0, y0, x1, y1, w, c: 255) }; end
end
