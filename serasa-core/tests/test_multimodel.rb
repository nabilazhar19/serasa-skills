# Uji Ruby tanpa SketchUp (stub): ruby serasa-core/tests/test_multimodel.rb serasa-core/plugin/serasa_core.rb
require 'json'; require 'fileutils'; require 'tmpdir'
module Geom; class Vector3d; def initialize(*a) end; end; end
module Sketchup
  class Model
    attr_reader :path; def initialize(p) @path=p end
    def get_attribute(*) nil end
    def save; true; end
  end
  def self.platform; :platform_osx; end
  def self.active_model; $active; end
  def self.open_file(p); $active = Model.new(p); true; end
end
$serasa_core_menu = true
load ARGV[0]
def ok(c, m) puts((c ? 'OK   ' : 'GAGAL ') + m); exit 1 unless c end
d = Dir.mktmpdir; a = File.join(d,'A.skp'); b = File.join(d,'B.skp'); [a,b].each { |f| File.write(f,'x') }
$active = Sketchup::Model.new(a)
ok(Serasa.models_info.length == 1, 'models_info hanya model aktif')
ok((Serasa.model_for(b) rescue :tolak) == :tolak, 'file bukan model aktif ditolak')
Serasa.on(a) { ok(Serasa.model.path == a, 'on(a) memakai model aktif a') }
Serasa.lock(a, 'thread DED', 10)
ok((Serasa.at(a, owner: 'thread RAB').save rescue :tolak) == :tolak, 'owner lain ditolak saat terkunci')
ok(Serasa.at(a, owner: 'thread DED').save =~ /tersimpan/, 'pemegang kunci boleh tulis')
ok(File.exist?(Serasa.lock_path(a)), 'kunci panjang tetap setelah operasi')
ok(Serasa.unlock(a, 'thread RAB') =~ /bukan/, 'unlock owner lain ditolak')
Serasa.unlock(a, 'thread DED')
Serasa.at(a, owner: 'x').save
ok(!File.exist?(Serasa.lock_path(a)), 'kunci sementara dilepas')
mb = Serasa.model_for(b, open: true)
ok(mb.path == b && Sketchup.active_model.path == b, 'open: true mengaktifkan file')
cfg = File.join(d, 'serasa.json'); File.write(cfg, JSON.generate(qa: { clash_ignore: [] }))
ok(Serasa.config.dig('qa', 'clash_ignore') == [], 'config dibaca dari serasa.json')
File.write(cfg, JSON.generate(qa: { clash_ignore: [['K-*', 'RB-*']] })); File.utime(Time.now + 5, Time.now + 5, cfg)
ok(Serasa.config.dig('qa', 'clash_ignore') == [['K-*', 'RB-*']], 'serasa.json berubah -> config dibaca ulang tanpa reload manual')
pb = ->(tipe, tag, dis = 'ARS', *p) { Serasa.perabot?({ 'tipe' => tipe, 'tag' => tag, 'disiplin' => dis }, *p) }
ok(pb.('MD-WD', 'ARS/Lt. 1') && pb.('X', 'INT/Lantai 1') && pb.(nil, 'FURNITUR'), 'perabot dikenali dari kode MD atau tag interior')
ok([['SN-KJ', 'INT/Lantai 1'], ['P1', 'ARS/PRINT'], ['K-1515', 'INT', 'STR'], ['E-SK', 'INT/Lantai 1', 'MEP']].none? { |a| pb.(*a) }, 'sanitair, pintu, struktur, dan MEP tetap ikut cek bentrok')
ok(!pb.('MD-WD', 'INT', 'ARS', ''), 'qa.perabot kosong: perabot ikut diperiksa')
# clash_check: meja menembus kolom dilewati dan dihitung, dinding menembus kolom tetap masuk pasangan
sld = Object.new; def sld.manifold?; true end
bx = ->(pid, tipe, dis) { { 'pid' => pid, 'kode' => "#{tipe}-#{pid}", 'tipe' => tipe, 'tag' => '', 'disiplin' => dis, 'vol' => 1.0, 'bbox' => [0, 0, 0, 10, 10, 10] } }
ujil = [bx.(1, 'K-1515', 'STR'), bx.(2, 'MD-WD', 'ARS')]
ok(Serasa.clash_check(ujil, { 1 => [sld], 2 => [sld] }) == [] && Serasa.instance_variable_get(:@cakupan).values_at(:pasangan, :perabot_dilewati) == [0, 1], 'perabot masuk kolom tidak dihitung bentrok')
