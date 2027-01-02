# Pengganti SketchUp dan LayOut untuk uji: menjalankan daftar isi lembar dengan skrip SGK asli, tanpa menggambar apa pun.
# ruby layout_tiruan.rb <lembar.json>  -> JSON hasil cek per lembar
require 'json'
class Benda # menerima perintah apa saja
  def initialize(*a); @a = a; end
  def method_missing(n, *a); n.to_s.end_with?('=') ? a[0] : (n.to_s.end_with?('?') ? false : self); end
  def respond_to_missing?(*); true; end
  def to_ary; nil; end
  def to_str; nil; end
  def self.const_missing(_); 1; end
end
module Geom
  class Titik; attr_accessor :x, :y, :z; def initialize(x = 0, y = 0, z = 0); @x, @y, @z = x, y, z; end; end
  Point2d = Titik; Point3d = Titik; Vector2d = Titik; Vector3d = Titik
  class Bounds2d < Benda; end
  class Transformation2d; def self.method_missing(*); new; end; def self.respond_to_missing?(*); true; end; end
end
module Layout
  class Style < Benda; end
  class Entitas < Benda; def style; Style.new; end; def append_point(*); end; def close; end; end
  %w[Path Ellipse Rectangle FormattedText LinearDimension Group Image SketchUpModel].each { |n| const_set(n, Class.new(Entitas)) }
  class Lapis; attr_accessor :name; def initialize(n); @name = n; end; end
  class Daftar < Array; def add(n, *); push(Lapis.new(n)); last; end; end
  class Document < Benda
    DECIMAL_MILLIMETERS = 1
    attr_reader :layers, :pages
    def initialize; @layers = Daftar.new([Lapis.new('a')]); @pages = Daftar.new([Lapis.new('b')]); end
    def page_info; Benda.new; end
    def add_entity(*); end
  end
end
module Sketchup; class Color < Benda; end; class Face; end; class Group; end; class ComponentInstance; end; def self.find_support_file(*); ''; end; end
load File.join(__dir__, '..', 'sgk', 'script', 'sgk_lembar.rb')
module SGK; def jendela(skp, scene, skala, bingkai, jangkar); raise 'scene kosong' if scene.to_s.empty?; raise "bingkai #{bingkai}" unless bingkai[2] > bingkai[0] && bingkai[3] > bingkai[1]; Benda.new; end
  def pandang(skp, scene, skala, bingkai, tiga, dua, klip = nil); jendela(skp, scene, skala, bingkai, [tiga, dua]); end; end
d = JSON.parse(File.read(ARGV[0], encoding: 'UTF-8')); SGK.baru; r = {}
d['lembar'].each_with_index { |l, i| SGK.halaman("#{l['no']} #{l['judul']}", i > 0); SGK.kop(SGKLembar.ubah(l['kop'])); SGKLembar.isi(l['isi']); r[l['no']] = { silang: SGK.silang.map { |a, b| [a[0], a[1], a[2], b[0], b[1], b[2]] }, tumpuk: SGK.tumpuk, cap: !!SGKLembar.lulus?(l) }; SGK.draf unless SGKLembar.lulus?(l) }
puts r.to_json
