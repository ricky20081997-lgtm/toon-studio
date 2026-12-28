# Realistic 3D videos

This project makes realistic, highly detailed vertical 3D videos (1080x1920, 30 fps) in Blender Cycles, in the
fast-explainer style of channels such as Zack D. Films, with original scripts, characters and branding.

## Rules
- Realistic only. No cartoon or cel-shaded look.
- No Google Flow or other AI video generators: every shot is built and rendered in Blender.
- The person has an old Mac without Blender and a paid Google Colab account. Final renders run in Colab through a
  notebook in `colab/` that they open and run. Test stills can be rendered here on the CPU.
- Show them the script, then the key stills, and wait for a yes to each before a full render.
- The first line of every script says plainly what the video will show ("This is what happens when..."). No teasing or
  countdown openings.
- Voice: their connected ElevenLabs account, never a copy of a real narrator's voice.

## How to work
1. Models: `python3 tools/models.py search "<thing>"`, look at the contact sheet, then `get`. It takes full-quality,
   commercially usable models and checks the rig. Still reject game rips and named characters by eye. Models without
   a rig (engines, organs, buildings) need `--any`.
2. Check each model: `blender -b --python tools/model_preview.py -- library/<name> out.png`.
3. Skills in `.claude/skills/`: `zack-d-films` for the overall process, `exploded-view-animation` for assembly shots,
   `blender-*` for modelling, materials, lighting, cameras and rendering, `blender-film`, `blender-car-film` and
   `blender-forest` for cinematic shots, `text-to-speech`, `sound-effects`, `music` and `speech-to-text` for audio and
   word timings.
4. Put `python3 tools/models.py credits` in the video description.

## Where these rules win over a skill
- `zack-d-films` locks 720x1280 at 16 samples. Render 1080x1920 at 128 samples or more instead.
- It asks for new MPFB people and Blender 5.2. Rigged models from `library/` are fine, and Colab runs Blender 5.3.1.
- The three film skills drive an open Blender window through a local bridge. Run their scripts headless instead.
