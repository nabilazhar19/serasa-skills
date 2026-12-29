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
# raba_check: yang bukan solid atau tanpa kode tidak boleh hilang diam-diam (Andara, 29 Des 2026: stopkontak menabrak kusen lolos)
File.write(cfg, JSON.generate(qa: {})); File.utime(Time.now + 9, Time.now + 9, cfg)
kosong = Object.new; def kosong.manifold?; false end
bd = ->(pid, nama, dis, bb, tag = '') { { 'pid' => pid, 'nama' => nama, 'tag' => tag, 'disiplin' => dis, 'bbox' => bb } }
sk = bx.(1, 'E-SK', 'MEP'); ko = bx.(2, 'K-1515', 'STR').merge('bbox' => [50, 0, 0, 65, 15, 300])
polos = [bd.(10, 'Kusen J3', '', [5, 0, 0, 40, 5, 20], 'ARS/Lantai 1'), bd.(11, 'Dinding kamar', '', [0, 0, 0, 200, 10, 300]), bd.(12, 'Meja', '', [0, 0, 0, 60, 60, 75], 'INT/Lantai 1'),
         bd.(13, 'Kaca', '', [60, 0, 0, 90, 2, 200]), bd.(14, 'Rumah', '', [0, 0, 0, 900, 900, 300])]
h = Serasa.raba_check([sk, ko], { 1 => [kosong], 2 => [sld] }, polos).map { |c| [c[:a], c[:b]].sort }
ok(h.include?(['E-SK-1', 'Kusen J3']), 'stopkontak bukan solid yang kena kusen tanpa kode masuk daftar dilihat')
ok(h.include?(['K-1515-2', 'Kaca']), 'kolom solid yang kena benda tanpa kode masuk daftar dilihat')
ok(h.none? { |p| p.include?('Meja') || p == ['Dinding kamar', 'E-SK-1'] }, 'perabot, dan MEP di dinding, tidak disebut')
ok(h.include?(['Dinding kamar', 'K-1515-2']) && h.length == 3, 'dinding tanpa kode yang kena kolom tetap disebut, tidak ada pasangan lain')
ok(Serasa.instance_variable_get(:@cakupan).values_at(:perlu_dilihat, :tanpa_kode, :terlalu_besar) == [3, 5, 1], 'jumlah yang belum pasti ikut dilaporkan')
ok(Serasa.raba_check([bx.(1, 'K-1515', 'STR'), bx.(2, 'E-SK', 'MEP')], { 1 => [sld], 2 => [sld] }, []) == [], 'dua solid sudah dicek eksak, tidak diulang')
