# Fix for Curic Scene Manager 1.2.2 "2D Export" on SketchUp 2026.
# The extension truncates "Line scale multiplier" to an integer (0.1 -> 0), and
# SketchUp now rejects any scale_factor outside 0.25..100, so the export stops
# silently. This keeps the typed decimal, limited to the range SketchUp accepts.
# The extension's own files are untouched. To undo: delete this file and restart.
module SerasaCuricExportFix
  class LineScale < String
    def to_i
      value = tr(',', '.').to_f
      value = 1.0 unless value > 0
      value.clamp(0.25, 100.0)
    end
  end

  module DialogFix
    def add_action_callback(name, &block)
      return super unless name.to_s == 'export2D' && block
      super(name) do |context, settings|
        if settings.is_a?(Hash) && settings.key?('line_scale')
          settings = settings.merge('line_scale' => LineScale.new(settings['line_scale'].to_s))
        end
        block.call(context, settings)
      end
    end
  end

  module ExportSettingsFix
    def get_2d_export_settings(pages)
      dialogs = ::UI::HtmlDialog.singleton_class
      # Only while this one dialog is being built; removed again right after.
      dialogs.send(:define_method, :new) { |*args, **opts| super(*args, **opts).extend(DialogFix) }
      super
    ensure
      dialogs.send(:remove_method, :new) if dialogs && dialogs.method_defined?(:new, false)
    end
  end

  def self.install
    return false unless defined?(::CURIC::SceneManager) &&
                        ::CURIC::SceneManager.respond_to?(:get_2d_export_settings)
    target = ::CURIC::SceneManager.singleton_class
    target.prepend(ExportSettingsFix) unless target.include?(ExportSettingsFix)
    true
  end

  UI.start_timer(1, false) { install } unless install
end
