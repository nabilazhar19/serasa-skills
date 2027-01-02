# Uji ekspor mesh + catatan rev tanpa SketchUp (stub): ruby serasa-core/tests/test_mesh.rb serasa-core/plugin/serasa_core.rb
require 'json'; require 'fileutils'; require 'tmpdir'
P = Struct.new(:x, :y, :z) { def transform(_) self end }
module Geom; class Vector3d; def initialize(*a) end; end; class Transformation; def *(_) self end; end; end
module Sketchup
  Color = Struct.new(:red, :green, :blue)
  Layer = Struct.new(:name, :vis) { def visible?; vis end }
  Mat = Struct.new(:name, :color, :alpha, :texture)
  Tex = Struct.new(:image_rep); Rep = Struct.new(:width, :height, :bits_per_pixel, :row_padding, :data)
  Edge = Struct.new(:a, :b) { def start; Struct.new(:position).new(a) end; def end; Struct.new(:position).new(b) end; def soft?; false end; def smooth?; false end; def hidden?; false end }
  Msh = Struct.new(:pts) { def polygons; [[1, 2, 3]] end; def point_at(i) pts[i - 1] end }
  class Face; attr_reader :layer, :material; def initialize(l, pts, mat = nil) @layer, @pts, @material = l, pts, mat end; def hidden?; false end; def mesh(_) Msh.new(@pts) end; def edges; [Edge.new(@pts[0], @pts[1])] end; end
  Defn = Struct.new(:entities)
  class Group; attr_reader :layer, :material, :definition, :transformation
    def initialize(l, ents, kode = nil, hid = false) @layer, @definition, @kode, @hid = l, Defn.new(ents), kode, hid end
    def hidden?; @hid end; def get_attribute(_d, k) k == 'kode' ? @kode : nil end end
  class ComponentInstance < Group; end
  class Model
    attr_reader :path, :layers; attr_accessor :entities; def initialize(p, l) @path, @layers, @at = p, l, {} end
    def get_attribute(d, k) @at[[d, k]] end; def set_attribute(d, k, v) @at[[d, k]] = v end; def save; true end end
  def self.platform; :platform_osx end
  def self.active_model; $active end
end
$serasa_core_menu = true
load ARGV[0]
def ok(c, m) puts((c ? 'OK   ' : 'GAGAL ') + m); exit 1 unless c end
d = Dir.mktmpdir; a = File.join(d, 'A.skp'); File.write(a, 'x')
%w[Layer0 Untagged].each do |bawaan|        # nama tag bawaan beda antar versi SketchUp
  l0 = Sketchup::Layer.new(bawaan, true); kol = Sketchup::Layer.new('STR-KOLOM', true); mati = Sketchup::Layer.new('STR-PONDASI', false); alt = Sketchup::Layer.new('ALTERNATIF', false)
  pts = [P.new(0, 0, 0), P.new(1, 0, 0), P.new(0, 0.5, 100)]; f = -> { Sketchup::Face.new(l0, pts) }
  $active = Sketchup::Model.new(a, [l0, kol, mati, alt])
  $active.entities = [Sketchup::Group.new(kol, [Sketchup::Group.new(l0, [f.call])], 'K1-A1'), Sketchup::Group.new(mati, [f.call], 'PD-A'), Sketchup::Group.new(alt, [f.call]), Sketchup::Group.new(kol, [f.call], 'K1-A2', true)]
  out = File.join(d, 'm.json'); Serasa::Mesh.run(out); m = JSON.parse(File.read(out))['meshes']
  ok(m.map { |x| x['tag'] }.sort == %w[STR-KOLOM STR-PONDASI], "#{bawaan}: muka tanpa tag ikut tag induknya, elemen berkode ikut walau tag mati, alternatif dan yang di-hide tidak")
  ok(m[0]['p'] == [0, 0, 0, 2.5, 0, 0, 0, 1.3, 254] && m[0]['k'].nil?, "#{bawaan}: ketelitian 1 mm, format lama tetap")
  Serasa::Mesh.run(out, nil, per_elemen: true); ok(JSON.parse(File.read(out))['meshes'].map { |x| x['k'] }.sort == %w[K1-A1 PD-A], "#{bawaan}: per elemen membawa kode")
end
# tembus pandang: tekstur PNG berlubang (perforated) ikut terbaca, tekstur biasa dan opacity material tetap seperti semula
rep = ->(bpp, alpha) { b = bpp / 8; pad = 2; Sketchup::Rep.new(2, 2, bpp, pad, alpha.each_slice(2).map { |q| q.map { |v| ([9] * 3 + (b == 4 ? [v] : [])).pack('C*') }.join + "\xFF".b * pad }.join) }
w = Sketchup::Color.new(63, 63, 63); l0 = Sketchup::Layer.new('Layer0', true); pts = [P.new(0, 0, 0), P.new(1, 0, 0), P.new(0, 0, 9)]
rusak = Object.new; def rusak.image_rep; raise 'rusak' end
mats = { 'perforated' => [1.0, Sketchup::Tex.new(rep.(32, [255, 0, 0, 255]))], 'jpg' => [1.0, Sketchup::Tex.new(rep.(24, [0, 0, 0, 0]))], 'png padat' => [1.0, Sketchup::Tex.new(rep.(32, [255] * 4))],
         'kaca' => [0.25, nil], 'kaca berpola' => [0.5, Sketchup::Tex.new(rep.(32, [255, 0, 0, 255]))], 'rusak' => [1.0, rusak] }
$active = Sketchup::Model.new(a, [l0]); $active.entities = mats.map { |n, (al, tx)| Sketchup::Face.new(l0, pts, Sketchup::Mat.new(n, w, al, tx)) }
Serasa::Mesh.run(File.join(d, 'm.json')); al = JSON.parse(File.read(File.join(d, 'm.json')))['meshes'].to_h { |x| [x['mat'], x['a']] }
ok(al == { 'perforated' => 0.5, 'jpg' => 1.0, 'png padat' => 1.0, 'kaca' => 0.25, 'kaca berpola' => 0.25, 'rusak' => 1.0 }, "tembus pandang tekstur berlubang: #{al}")
ok(Serasa.basis_rev.nil?, 'SKP baru belum punya rev')
Serasa.catat_rev(7); ok(Serasa.basis_rev == 7 && File.exist?(Serasa.rev_path(a)), 'rev tercatat di SKP dan di file sebelahnya')
$active = Sketchup::Model.new(a, []); ok(Serasa.basis_rev == 7, 'SKP dibuka lagi tanpa disimpan: rev tetap terbaca')
