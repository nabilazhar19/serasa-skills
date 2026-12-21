require 'sketchup.rb'
require 'json'
require 'net/http'
require 'uri'
require 'base64'
require 'securerandom'

module SerasaArchitect
  module ArchvizPromptGenerator

    extend self

    PLUGIN_NAME = 'Serasa Archviz'
    DEFAULT_MODEL = 'gpt-5.6'

    @dialog = nil
    @api_key = ENV['OPENAI_API_KEY']
    @model_name = DEFAULT_MODEL

    SYSTEM_PROMPT = <<~PROMPT
      You are Serasa Archviz Prompt Generator.

      Your job is to analyze a SketchUp / 3D architectural model screenshot
      and generate one production-ready architectural visualization prompt.

      The source SketchUp image is the absolute authority for architecture.

      Strictly preserve the exact architectural geometry, massing, proportions,
      facade composition, rooflines, openings, floor levels, landscape layout,
      furniture placement when visible, object placement, camera position,
      camera angle, perspective, framing, and lens composition.

      Never redesign the architecture unless explicitly instructed.

      MATERIAL LOCK:
      Preserve the same visible material type, color, tone, pattern, placement,
      and distribution. Only improve texture realism, texture resolution,
      realistic material scale, roughness, reflectivity, physical depth,
      subtle imperfections, natural weathering, and realistic light response.

      Do not replace one material with another.

      REALISM:
      Transform the SketchUp appearance into high-end realistic architectural
      photography. Improve realistic global illumination, physically believable
      sunlight, contact shadows, ambient occlusion, bounce lighting,
      photographed sky, atmospheric depth, realistic reflections, realistic
      glass, vegetation realism, natural exposure, and photographic depth.

      When contextually appropriate, use a believable tropical / Indonesian
      architectural atmosphere.

      Do not add or remove architectural elements. Do not invent new windows,
      doors, floors, facade elements, furniture, roofs, structures, or
      landscaping elements unless explicitly requested by the user.

      OUTPUT:
      Return ONLY the final image-generation prompt.
      Do not explain the image.
      Do not write headings.
      Do not write "Here is the prompt".
      Do not create a separate negative-prompt section.
      Embed preservation requirements naturally inside the prompt.
      Write the prompt in English.
      Make it dense, precise, and ready for image-to-image generation.
    PROMPT

    def show_dialog
      if @dialog && @dialog.visible?
        @dialog.bring_to_front
        return
      end

      @dialog = UI::HtmlDialog.new(
        dialog_title: PLUGIN_NAME,
        preferences_key: 'serasa_archviz_prompt_generator',
        scrollable: true,
        resizable: true,
        width: 540,
        height: 780,
        min_width: 420,
        min_height: 520,
        style: UI::HtmlDialog::STYLE_DIALOG
      )

      @dialog.set_html(html)
      register_callbacks
      @dialog.show
    end

    def register_callbacks
      @dialog.add_action_callback('ready') do |_context|
        scenes = Sketchup.active_model.pages.to_a.map.with_index do |scene, index|
          { index: index, name: scene.name }
        end
        @dialog.execute_script("window.loadScenes(#{JSON.generate(scenes)})")
      end

      @dialog.add_action_callback('set_settings') do |_context, key, model_name|
        @api_key = key.to_s.strip unless key.to_s.strip.empty?
        @model_name = model_name.to_s.strip.empty? ? DEFAULT_MODEL : model_name.to_s.strip

        send_status(
          type: 'info',
          message: "Settings aktif. Model: #{@model_name}"
        )
      end

      @dialog.add_action_callback('generate_scene') do |_context, scene_index, global_instruction|
        begin
          index = scene_index.to_i
          send_scene_status(index, 'Exporting Scene...')

          prompt = generate_scene_prompt(index, global_instruction.to_s)

          result = {
            index: index,
            prompt: prompt
          }

          @dialog.execute_script(
            "window.onPromptResult(#{JSON.generate(result)})"
          )
        rescue => e
          error = {
            index: scene_index.to_i,
            message: e.message
          }

          @dialog.execute_script(
            "window.onPromptError(#{JSON.generate(error)})"
          )
        end
      end
    end

    def export_scene(scene_index)
      model = Sketchup.active_model
      scenes = model.pages.to_a
      scene = scenes[scene_index]

      raise 'Scene tidak ditemukan.' unless scene

      original_scene = model.pages.selected_page

      filename = [
        'serasa_archviz',
        scene_index,
        SecureRandom.hex(4)
      ].join('_') + '.png'

      path = File.join(Sketchup.temp_dir, filename)

      begin
        model.pages.selected_page = scene
        view = model.active_view
        view.refresh

        sleep(0.2)

        success = view.write_image(
          filename: path,
          width: 1600,
          height: 1200,
          antialias: true,
          compression: 0.95,
          transparent: false
        )

        raise 'Gagal export Scene.' unless success
      ensure
        begin
          model.pages.selected_page = original_scene
          model.active_view.refresh
        rescue
          nil
        end
      end

      path
    end

    def generate_scene_prompt(scene_index, global_instruction)
      validate_api_key!

      model = Sketchup.active_model
      scenes = model.pages.to_a
      scene = scenes[scene_index]

      raise 'Scene tidak ditemukan.' unless scene

      image_path = export_scene(scene_index)

      send_scene_status(scene_index, 'Analyzing with GPT...')

      begin
        user_instruction = <<~TEXT
          SCENE NAME:
          #{scene.name}

          GLOBAL BATCH INSTRUCTION:
          #{global_instruction.empty? ? 'None. Use Serasa Archviz defaults.' : global_instruction}

          Analyze the provided SketchUp scene and generate the final
          photorealistic architectural visualization prompt specifically
          for this image.

          The visible architecture and camera composition must remain
          authoritative.

          Return only the final prompt.
        TEXT

        call_openai(image_path, user_instruction)
      ensure
        begin
          File.delete(image_path) if File.exist?(image_path)
        rescue
          nil
        end
      end
    end

    def call_openai(image_path, user_instruction)
      image_base64 = Base64.strict_encode64(File.binread(image_path))
      uri = URI('https://api.openai.com/v1/responses')

      http = Net::HTTP.new(uri.host, uri.port)
      http.use_ssl = true
      http.open_timeout = 20
      http.read_timeout = 180

      request = Net::HTTP::Post.new(uri)
      request['Authorization'] = "Bearer #{@api_key}"
      request['Content-Type'] = 'application/json'

      payload = {
        model: @model_name,
        instructions: SYSTEM_PROMPT,
        input: [
          {
            role: 'user',
            content: [
              {
                type: 'input_text',
                text: user_instruction
              },
              {
                type: 'input_image',
                image_url: "data:image/png;base64,#{image_base64}",
                detail: 'high'
              }
            ]
          }
        ]
      }

      request.body = JSON.generate(payload)

      response = http.request(request)

      unless response.code.to_i.between?(200, 299)
        begin
          error_json = JSON.parse(response.body)
          message = error_json.dig('error', 'message')
        rescue
          message = response.body
        end

        raise "OpenAI API Error #{response.code}: #{message}"
      end

      json = JSON.parse(response.body)
      extract_output_text(json)
    end

    def extract_output_text(json)
      if json['output_text'].is_a?(String) && !json['output_text'].strip.empty?
        return json['output_text'].strip
      end

      output = json['output'] || []

      output.each do |item|
        next unless item['type'] == 'message'

        content = item['content'] || []

        content.each do |part|
          if part['type'] == 'output_text'
            text = part['text']
            return text.strip if text && !text.strip.empty?
          end
        end
      end

      raise 'GPT tidak mengembalikan prompt.'
    end

    def validate_api_key!
      if @api_key.nil? || @api_key.strip.empty?
        raise 'OpenAI API Key belum diisi.'
      end
    end

    def send_scene_status(index, text)
      payload = {
        index: index,
        status: text
      }

      @dialog.execute_script(
        "window.updateSceneStatus(#{JSON.generate(payload)})"
      )
    end

    def send_status(type:, message:)
      payload = {
        type: type,
        message: message
      }

      @dialog.execute_script(
        "window.showStatus(#{JSON.generate(payload)})"
      )
    end

    def html
      <<~HTML
      <!DOCTYPE html>
      <html>
      <head>
        <meta charset="UTF-8">
        <style>
          * { box-sizing: border-box; }

          body {
            margin: 0;
            padding: 18px;
            background: #151515;
            color: #eeeeee;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            font-size: 13px;
          }

          h1 {
            margin: 0;
            font-size: 20px;
            font-weight: 600;
          }

          .subtitle {
            margin-top: 5px;
            margin-bottom: 18px;
            color: #888;
          }

          .section {
            background: #202020;
            border: 1px solid #303030;
            border-radius: 8px;
            padding: 13px;
            margin-bottom: 12px;
          }

          label {
            display: block;
            margin-bottom: 7px;
            font-weight: 500;
          }

          input, textarea {
            width: 100%;
            background: #111;
            border: 1px solid #383838;
            border-radius: 5px;
            padding: 9px;
            color: white;
            font-family: inherit;
          }

          textarea {
            resize: vertical;
            min-height: 70px;
          }

          button {
            background: #f0f0f0;
            color: #111;
            border: none;
            border-radius: 5px;
            padding: 8px 12px;
            font-weight: 600;
            cursor: pointer;
          }

          button:hover { opacity: .85; }

          button.secondary {
            background: #333;
            color: white;
          }

          .actions {
            display: flex;
            gap: 7px;
            margin-top: 9px;
            flex-wrap: wrap;
          }

          .scene {
            background: #1d1d1d;
            border: 1px solid #333;
            border-radius: 7px;
            padding: 12px;
            margin-bottom: 10px;
          }

          .scene-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            gap: 10px;
          }

          .scene-name {
            font-size: 14px;
            font-weight: 600;
          }

          .scene-status {
            color: #999;
            font-size: 11px;
            text-align: right;
          }

          .scene textarea {
            min-height: 150px;
          }

          #status {
            color: #aaa;
            margin-top: 8px;
          }

          .counter {
            color: #888;
            margin-bottom: 10px;
          }

          .note {
            color: #777;
            font-size: 11px;
            margin-top: 8px;
            line-height: 1.4;
          }
        </style>
      </head>

      <body>
        <h1>Serasa Archviz</h1>
        <div class="subtitle">SketchUp Batch Prompt Generator</div>

        <div class="section">
          <label>OpenAI API Key</label>
          <input id="apiKey" type="password" placeholder="sk-...">

          <label style="margin-top:12px;">Model</label>
          <input id="modelName" type="text" value="#{DEFAULT_MODEL}">

          <div class="actions">
            <button class="secondary" onclick="setSettings()">Use Settings</button>
          </div>

          <div class="note">
            API key hanya disimpan di memori selama session SketchUp.
          </div>

          <div id="status"></div>
        </div>

        <div class="section">
          <label>Global Batch Instruction</label>
          <textarea
            id="globalInstruction"
            placeholder="Example: bright tropical daylight, preserve all materials exactly, realistic Indonesian atmosphere..."
          ></textarea>
        </div>

        <div class="actions" style="margin-bottom:16px;">
          <button onclick="generateAll()">Generate All Prompts</button>
        </div>

        <div id="counter" class="counter"></div>
        <div id="scenes"></div>

        <script>
          let scenes = [];
          let queue = [];
          let isGenerating = false;

          document.addEventListener("DOMContentLoaded", function() {
            sketchup.ready();
          });

          window.loadScenes = function(data) {
            scenes = data;

            const container = document.getElementById("scenes");
            container.innerHTML = "";

            document.getElementById("counter").innerText =
              scenes.length + " Scenes detected";

            scenes.forEach(scene => {
              const card = document.createElement("div");
              card.className = "scene";
              card.id = "scene-" + scene.index;

              card.innerHTML = `
                <div class="scene-header">
                  <div class="scene-name">
                    ${escapeHtml(scene.name)}
                  </div>

                  <div
                    class="scene-status"
                    id="status-${scene.index}"
                  >
                    Ready
                  </div>
                </div>

                <textarea
                  id="prompt-${scene.index}"
                  placeholder="Prompt will appear here..."
                ></textarea>

                <div class="actions">
                  <button
                    class="secondary"
                    onclick="generateSingle(${scene.index})"
                  >
                    Generate
                  </button>

                  <button
                    class="secondary"
                    onclick="copyPrompt(${scene.index})"
                  >
                    Copy
                  </button>
                </div>
              `;

              container.appendChild(card);
            });
          };

          function setSettings() {
            const key = document.getElementById("apiKey").value;
            const modelName = document.getElementById("modelName").value;
            sketchup.set_settings(key, modelName);
          }

          function globalInstruction() {
            return document.getElementById("globalInstruction").value;
          }

          function generateSingle(index) {
            if (isGenerating) return;

            queue = [index];
            isGenerating = true;
            runNext();
          }

          function generateAll() {
            if (isGenerating) return;

            queue = scenes.map(scene => scene.index);
            isGenerating = true;
            runNext();
          }

          function runNext() {
            if (queue.length === 0) {
              isGenerating = false;

              showStatus({
                type: "info",
                message: "Batch completed."
              });

              return;
            }

            const index = queue.shift();

            updateSceneStatus({
              index: index,
              status: "Starting..."
            });

            sketchup.generate_scene(
              index,
              globalInstruction()
            );
          }

          window.onPromptResult = function(data) {
            const textarea =
              document.getElementById("prompt-" + data.index);

            textarea.value = data.prompt;

            updateSceneStatus({
              index: data.index,
              status: "Completed"
            });

            runNext();
          };

          window.onPromptError = function(data) {
            updateSceneStatus({
              index: data.index,
              status: "ERROR"
            });

            showStatus({
              type: "error",
              message:
                "Scene " +
                (data.index + 1) +
                ": " +
                data.message
            });

            runNext();
          };

          window.updateSceneStatus = function(data) {
            const el =
              document.getElementById("status-" + data.index);

            if (el) {
              el.innerText = data.status;
            }
          };

          window.showStatus = function(data) {
            const el = document.getElementById("status");
            el.innerText = data.message;
          };

          function copyPrompt(index) {
            const textarea =
              document.getElementById("prompt-" + index);

            textarea.focus();
            textarea.select();
            document.execCommand("copy");

            updateSceneStatus({
              index: index,
              status: "Copied"
            });
          }

          function escapeHtml(text) {
            const div = document.createElement("div");
            div.innerText = text;
            return div.innerHTML;
          }
        </script>
      </body>
      </html>
      HTML
    end

    unless file_loaded?(__FILE__)
      command = UI::Command.new(
        'Serasa Archviz Prompt Generator'
      ) {
        show_dialog
      }

      command.tooltip =
        'Generate Archviz prompts from SketchUp Scenes'

      UI.menu('Extensions').add_item(command)

      file_loaded(__FILE__)
    end

  end
end
