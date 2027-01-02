# Uji satu-plugin tanpa SketchUp: ruby serasa-core/tests/test_bundel.rb serasa-core/plugin/serasa_core.rb
require 'json'; require 'fileutils'; require 'tmpdir'
H = Dir.mktmpdir; ENV['HOME'] = H
PL = File.join(H, 'Plugins'); FileUtils.mkdir_p(PL)
module Geom; class Vector3d; def initialize(*a) end; end; end
module Sketchup
  def self.platform; :platform_osx; end
  def self.active_model; nil; end
  def self.find_support_file(_n); PL; end
  def self.version; '26.0'; end
end
module UI
  def self.menu(_n); self; end
  def self.add_submenu(_n); self; end
  def self.add_item(*); end
  def self.add_separator; end
  def self.start_timer(*); $timer = true; end
end
def ok(c, m) puts((c ? 'OK   ' : 'GAGAL ') + m); exit 1 unless c end
$buka = nil
module UI
  def self.openURL(u); $buka = u; end
  def self.messagebox(*); end
  def self.inputbox(*); nil; end
end
as = File.join(H, 'Library', 'Application Support')
{ 'SerasaRAB/scripts/skp_extract.rb' => "module SerasaRAB; VERSION='9.9'; end; $n_rab = ($n_rab||0)+1",
  'SerasaEnv/scripts/skp_env.rb' => "module SerasaEnv; VERSION='8.8'; end",
  'SerasaRAB/core/plugin/archviz.rb' => "$archviz = true",
  'SerasaRAB/core/plugin/rusak.rb' => "raise 'sengaja'" }.each { |f, isi| p = File.join(as, f); FileUtils.mkdir_p(File.dirname(p)); File.write(p, isi) }
File.write(File.join(PL, 'serasa_env.rb'), '# lama')
load ARGV[0]
ok($timer, 'timer MCP dipasang saat mulai')
ok(defined?(SerasaRAB) && SerasaRAB::VERSION == '9.9', 'SerasaRAB dimuat dari folder bersama')
ok(!defined?(SerasaEnv), 'modul yang masih punya salinan lama di Plugins dilewati')
ok($archviz, 'modul kecil dimuat')
r = Serasa.muat_modul
ok(r =~ /GAGAL rusak.rb/ && $n_rab == 1, 'modul rusak dilaporkan, modul lain tidak dimuat dua kali')
ok(Serasa.rapikan =~ /dipindah \(1\)/ && !File.exist?(File.join(PL, 'serasa_env.rb')), 'plugin lama dipindah ke arsip')
ok(Dir.glob(File.join(as, 'SerasaRAB', 'plugin_lama', '*', 'serasa_env.rb')).size == 1, 'arsip berisi plugin lama')
Serasa.muat_modul
ok(defined?(SerasaEnv) && SerasaEnv::VERSION == '8.8', 'setelah dirapikan SerasaEnv dimuat dari folder bersama')
ok(Serasa.rapikan.nil?, 'rapikan kedua kali tidak melakukan apa-apa')
ok(Serasa.mcp =~ /belum terpasang/, 'tanpa MCP: pesan jelas, tidak galat')
module MCPforSketchUp; module Core; module Application; def self.running?; $run; end; def self.start; $run = true; end; end; end; end
ok(Serasa.mcp == 'MCP dinyalakan' && Serasa.mcp == 'MCP sudah jalan', 'MCP dinyalakan sekali')
ok(Serasa.status =~ /Serasa #{Regexp.escape(Serasa::VERSION)} · RAB 9.9 · Env 8.8/, 'status satu baris')
ok(Serasa.status =~ /serasa.cloud belum tersambung/, 'status menyebut sambungan cloud')
ok(!$serasa_menu.nil? && !$serasa_env_menu.nil?, 'menu modul lama dimatikan')
ok(Serasa.sambung('x') =~ /tidak seperti token/, 'token asal ditolak')
ok(Serasa.terbit =~ /buka dulu model|belum tersambung/, 'terbit tanpa model atau sambungan ditolak dengan jelas')
Serasa.buka_viewport
ok($buka.to_s.start_with?('https://os.serasa.cloud'), 'viewport dibuka ke os.serasa.cloud')
puts 'SEMUA OK'
