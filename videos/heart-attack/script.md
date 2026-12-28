# What happens to your heart during a heart attack

Status: script, voice, key stills and motion approved 2026-12-28. The person chose to finish from the preview render instead of a full render: captions, music and sound effects are added by `build/finish.py`. 171 words, about 61 seconds.

| # | Voice | On screen |
|---|---|---|
| 1 | This is what happens when someone has a heart attack, and what you can do to save them. | Man walks toward us; on "heart attack" his beating heart shows through his chest |
| 2 | This man is walking home when his chest suddenly feels crushed. | He stops and grips his chest |
| 3 | The pain crawls down his arm and up into his jaw. | Camera follows the pain down his arm, then up to his jaw |
| 4 | Inside his chest, this artery feeds his heart, but for years, fat has been building up in its wall. | Push through his shirt and ribs to the heart, then into the artery with its yellow plaque |
| 5 | Today, it ripped open. | Extreme close-up, the plaque splits |
| 6 | His blood clotted to seal the tear, but the clot blocked the whole artery. | The clot swells and fills the channel, cells jam behind it |
| 7 | In as little as twenty minutes, the muscle below it starts to die for good. | Back outside: the muscle darkens and stops squeezing |
| 8 | That's why waiting for the pain to pass can kill. | Cut to the street, he drops to his knees |
| 9 | So call an ambulance immediately, and don't let him drive. | A passer-by runs in, already on the phone |
| 10 | Sit him down, keep him calm, and only give aspirin if the operator says so. | He is helped to sit against a wall |
| 11 | If he collapses and isn't breathing normally, push hard and fast on the center of his chest until help arrives. | The passer-by gives chest compressions |
| 12 | Doctors can reopen the artery, but they can't bring back dead muscle. | A stent expands, blood rushes through, one patch stays dark |
| 13 | So the faster you call, the more of his heart you save. | The heart beats strongly, then back to the man walking, so it loops |

## Voice
`voice/narration.mp3`: ElevenLabs "Adam - Compelling", eleven_v4, take 1, 60.8 s (1,825 frames at 30 fps). Word times: `voice/words.json`.

| Line | Start | End |
|---|---|---|
| 1 | 0.00 | 5.08 |
| 2 | 5.52 | 10.00 |
| 3 | 10.08 | 13.92 |
| 4 | 14.00 | 21.12 |
| 5 | 21.56 | 23.60 |
| 6 | 23.72 | 28.80 |
| 7 | 28.84 | 33.68 |
| 8 | 33.76 | 36.88 |
| 9 | 36.96 | 40.72 |
| 10 | 40.80 | 45.92 |
| 11 | 46.00 | 52.92 |
| 12 | 52.96 | 57.40 |
| 13 | 57.44 | 60.88 |

## Facts, checked 2026-12-28 from search results (the pages themselves could not be opened here)
- 4 to 7, plaque builds over years, ruptures, a clot blocks the artery, the muscle it feeds begins to die for good:
  heart.org "Heart Attack Explained", MedlinePlus article 000195
- 2 and 3, chest, arm and jaw pain: CDC "About Heart Attack Symptoms"
- 7, as little as 20 minutes: ESC/ACCF/AHA/WHF consensus document; StatPearls NBK537076 says more than 20 to 40
- 8 to 10, call first, do not drive yourself, sit, rest, aspirin only if told: Mayo Clinic "Heart
  attack: First aid", MedlinePlus article 000063
- 11, hands-only CPR if unresponsive and not breathing normally: Mayo Clinic, heart.org
- 12 and 13, a stent reopens the artery, and doing it quickly reduces damage: Mayo Clinic "Coronary angioplasty and stents"

## Models
- Heart: "Human Heart" by reynosa2000, CC BY 4.0, https://sketchfab.com/models/bdb9d77136b64612bacabae60a5ed9ce
- Man who has the attack: "Nathan Animated 003" by Renderpeople, CC BY 4.0,
  https://sketchfab.com/models/143a2b1ea5eb4385ae90a73657aca3bc
- Passer-by: "Eric Rigged 001" by Renderpeople, CC BY 4.0, https://sketchfab.com/models/a46bc9f67aaa415bb4f3241eef900e7f
- Ribs and spine: skeleton in `library/skeleton` (see `python3 tools/models.py credits`)
- Street backdrop "Urban Street 03" and paving, brick, asphalt and concrete textures: Poly Haven, CC0
- Artery interior, blood cells, plaque, clot, balloon and stent: built in Blender

## Build
`build/stills.py <walk|grab|heart|artery|cpr> out.png` renders a key still; `heart --dead 1` shows the dying muscle.
Backdrops and textures go in `library/polyhaven/hdri` and `library/polyhaven/tex`, from dl.polyhaven.org.

## Animation
`build/film.py` holds all 17 shots, timed to the voiceover. `build/make.py` downloads the assets, renders shot by shot,
resumes after an interruption and adds the voice. `colab/heart_attack.ipynb` runs both on Colab's GPU.

- Walk: 1.24 m/s, one stride every 34 frames. He slows from 7.35 s and stops at 8.35 s with both feet down.
- Heart: 75 beats a minute while he walks, 108 during the attack. From 29 s each squeeze shrinks to 45% as the muscle
  dies. After the stent it is back at 75 and regains strength, but the scar stays.
- CPR: 110 pushes a minute, 5 cm deep.

## Sound and finishing
- `build/sound.py` mixes voice, music and effects into `sound/mix.m4a` at -14 LUFS. Footsteps, heartbeats and CPR pushes
  are placed from the same timings as the animation. Everything in `sound/` was generated with the person's ElevenLabs account.
- `build/overlay.py` draws the captions (split by hand in `CAPTIONS`), labels and watermark.
- `build/finish.py FRAMES_DIR OUT.mp4` makes 1080x1920 at 30 frames a second from any rendered frames, filling in every
  other frame if only half were rendered. The FINISH cell in the Colab notebook runs it. It encodes on a T4 or L4 when there is one, and also works without a GPU.
