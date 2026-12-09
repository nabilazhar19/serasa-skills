# Uji Ruby tanpa SketchUp (stub): ruby serasa-core/tests/test_multimodel.rb serasa-core/plugin/serasa_core.rb
require 'json'; require 'fileutils'; require 'tmpdir'
module Sketchup
  class Model
    attr_reader :path; def initialize(p) @path=p end
    def valid?; true; end
    def get_attribute(*) nil end
    def save; true; end
  end
  def self.platform; :platform_osx; end
  def self.active_model; $active; end
  def self.open_file(p); $models << Model.new(p); true; end
end
$serasa_core_menu = true
module Geom; class Vector3d; def initialize(*a) end; end; end
load ARGV[0]
d = Dir.mktmpdir; a = File.join(d,'A.skp'); b = File.join(d,'B.skp'); [a,b].each { |f| File.write(f,'x') }
$models = [Sketchup::Model.new(a)]; $active = $models[0]
module ObjectSpace; def self.each_object(k) $models.each { |m| yield m } if block_given?; $models.each end; end
p Serasa.models_info.length
begin; Serasa.model_for(b); rescue => e; puts "ok tolak: #{e.message}"; end
mb = Serasa.model_for(b, open: true); p mb.path == b
Serasa.on(b) { p Serasa.model.path == b }
p Serasa.model.path == a
$active = mb
puts Serasa.lock(b, 'thread DED', 10)
begin; Serasa.at(b, owner: 'thread RAB').save; rescue => e; puts "ok terkunci: #{e.message[0,60]}"; end
puts Serasa.at(b, owner: 'thread DED').save
p File.exist?(Serasa.lock_path(b))  # kunci panjang tetap
puts Serasa.unlock(b, 'thread RAB')
puts Serasa.unlock(b, 'thread DED')
$active = $models[0]
puts Serasa.at(a, owner: 'x').save; p File.exist?(Serasa.lock_path(a))  # kunci sementara dilepas
$active = $models[0]
begin; Serasa.at(b, owner: 'x').save; rescue => e; puts "ok tolak non-aktif: #{e.message[0,50]}"; end
Serasa.on(b) { puts "baca non-aktif ok" }
