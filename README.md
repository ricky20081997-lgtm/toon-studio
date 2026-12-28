# Realistic 3D videos

Tools and Claude Code skills for making realistic, highly detailed vertical 3D videos with Blender Cycles.

| What | Where |
|---|---|
| Find and download detailed, free, rigged models | `python3 tools/models.py search "excavator"`, then `get 1 excavator` |
| Check that a model's rig works, and render it | `blender -b --python tools/model_preview.py -- library/excavator out.png` |
| Render on a Google Colab GPU | `colab/realistic_clip.ipynb` |
| Skills Claude follows | `.claude/skills/` (sources and licences in `NOTICE`) |

Downloading models needs a free Sketchfab API token in `SKETCHFAB_TOKEN`. Credit the authors in the video description:
`python3 tools/models.py credits` prints the lines.

This repository began as toon-studio, a cartoon explainer skill by Arpit Yadav. That code is still in the Git history.
