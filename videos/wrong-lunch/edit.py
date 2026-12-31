# The edit: edit.py shot <n> renders one shot, edit.py join makes out/wrong-lunch.mp4. CLIPS=folder of colour-matched clips.
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

V = os.path.dirname(os.path.abspath(__file__)); C = os.environ.get("CLIPS", "/home/user/gen/clips"); G = V + "/out/shots"
W, H, FPS, END = 1080, 1920, 24, 59.6
# name, start, [zoom from, zoom to, centre x, centre y] ; a note shot also says where its lettering goes (corners in the painting)
N1 = ("DO NOT\nTOUCH!", [(214, 458), (497, 458), (509, 775), (208, 778)])
N2 = ("MY\nTURN", [(281, 535), (518, 544), (557, 803), (320, 822)])
SHOTS = [("01-empty", 0, (1, 1.05, .6, .4)), ("02-bag", 4.2, (1, 1.05, .5, .5)), ("03-note", 7.3, (1, 1.18, .5, .5), N1), ("03-note", 10.35, (1.7, 1.95, .5, .5), N1),
         ("04-sauce", 13.0, (1, 1.06, .5, .5)), ("05-hide", 17.75, (1, 1, .5, .5)), ("06-sam", 21.3, (1, 1.03, .5, .4)), ("07-cutb", 25.5, (1.12, 1.2, .5, .8)),
         ("08-phone", 29.4, (1, 1.07, .5, .35)), ("09-worry", 33.3, (1, 1.07, .5, .4)), ("10-yell", 36.8, (1, 1.03, .5, .4)), ("11-laugh", 40.0, (1, 1, .5, .5)),
         ("12-two", 44.0, (1, 1.05, .5, .5)), ("13-years", 48.35, (1, 1.08, .5, .5)), ("14-open", 50.2, (1, 1.05, .5, .5)), ("16-note", 53.8, (1, 1.45, .58, .53), N2), ("15-myturn", 56.4, (1, 1, .5, .5))]
SHOTS = [(*s, None)[:4] for s in SHOTS]
END_AT = [s[1] for s in SHOTS[1:]] + [END]


def captions():
    text, timed, out = json.load(open(V + "/script.json"))["lines"], json.load(open(V + "/voice/words.json")), []
    for line, w in zip(text, timed):
        toks = line.replace("note: do not touch.", "note: “Do not touch.”").replace("phone: Mom, I got us dinner.", "phone: “Mom, I got us dinner.”").replace("yelled: do not eat that!", "yelled: “Do not eat that!”").replace("said: my turn.", "said: “My turn.”").split()
        assert len(toks) == len(w), (line, w)
        cur = []
        for t, (_, a, b) in zip(toks, w):
            cur.append((t, a, b))
            if len(cur) == 4 or t.strip("”")[-1] in ".,!:" : out.append(cur); cur = []
        if cur: out.append(cur)
    # a lone short word joins the group before it, when that stays short
    merged = []
    for c in out:
        if merged and len(c) == 1 and len(merged[-1]) <= 4 and merged[-1][-1][0].strip("”")[-1] not in ".!:" and c[0][1] - merged[-1][-1][2] < .4: merged[-1] += c
        else: merged.append(c)
    return merged


CAPS = captions(); F = ImageFont.truetype(V + "/fonts/nunito.ttf", 82); Y = 1370


def caption(t, cache={}):
    for i, c in enumerate(CAPS):
        nxt = CAPS[i + 1][0][1] if i + 1 < len(CAPS) else END
        if c[0][1] - .04 <= t < min(c[-1][2] + .45, nxt - .04):
            on = max([k for k, x in enumerate(c) if x[1] - .04 <= t], default=0)
            if (i, on) not in cache:
                im = Image.new("RGBA", (W, 260)); d = ImageDraw.Draw(im)
                rows, x = [[]], 0
                for k, (s, _, _) in enumerate(c):
                    w = d.textlength(s + " ", font=F)
                    if x + w > 960: rows.append([]); x = 0
                    rows[-1].append((k, s, w)); x += w
                for r, row in enumerate(rows):
                    x = (W - sum(w for *_, w in row) + d.textlength(" ", font=F)) / 2
                    for k, s, w in row:
                        d.text((x, 20 + r * 100 + (50 if len(rows) == 1 else 0)), s, font=F, fill="#FFD23F" if k == on else "white", stroke_width=9, stroke_fill="#16110d"); x += w
                a = np.asarray(im).astype(np.float32); cache[i, on] = (a[..., :3], a[..., 3:] / 255)
            return cache[i, on]


def lettered(img, text, quad):  # handwriting laid onto the note in perspective, darkening the paper like ink
    s = 1000; im = Image.new("L", (s, s), 255); f = ImageFont.truetype(V + "/fonts/marker.ttf", 225 if "DO" in text else 360)
    ImageDraw.Draw(im).multiline_text((s / 2, s / 2), text, font=f, fill=25, anchor="mm", align="center", spacing=20)
    h, w = img.shape[:2]; M = cv2.getPerspectiveTransform(np.float32([[0, 0], [s, 0], [s, s], [0, s]]), np.float32(quad) * (w / 720))
    ink = cv2.warpPerspective(np.asarray(im), M, (w, h), flags=cv2.INTER_AREA, borderValue=255).astype(np.float32) / 255
    return (img * ink[..., None]).astype(np.uint8)


def frames(n):
    name, a, z, note = SHOTS[n]; f0, f1 = round(a * FPS), round(END_AT[n] * FPS); need = f1 - f0
    if note:
        im = Image.open(f"{V}/out/stills/{name}.png").convert("RGB").resize((W * 2, H * 2), Image.LANCZOS)
        yield from (lambda b: (b for _ in range(need)))(lettered(np.asarray(im), *note)); return
    stretch = max(1, need / 94)
    vf = "trim=start_frame=1,setpts=PTS-STARTPTS" + (f",setpts={stretch:.4f}*PTS,minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1" if stretch > 1.02 else "") + f",scale={W}:{H}:flags=lanczos,unsharp=5:5:0.5"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", f"{C}/g-{name}.mp4", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    last = None
    for _ in range(need):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        yield last
    p.kill()


def shot(n):
    os.makedirs(G, exist_ok=True); name, a, (z0, z1, cx, cy), note = SHOTS[n]; f0, f1 = round(a * FPS), round(END_AT[n] * FPS)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-threads", "2", f"{G}/{n:02d}.mp4"], stdin=subprocess.PIPE)
    for i, im in enumerate(frames(n)):
        t = (f0 + i) / FPS; u = i / max(1, f1 - f0 - 1); u = u * u * (3 - 2 * u) if note else u
        z = z0 + (z1 - z0) * u; h, w = im.shape[:2]; s = W / w * z
        tx, ty = [min(0, max(D - d * s, D / 2 - c * d * s)) for D, d, c in ((W, w, cx), (H, h, cy))]
        if s != 1 or tx or ty: im = cv2.warpAffine(im, np.float32([[s, 0, tx], [0, s, ty]]), (W, H), flags=cv2.INTER_AREA if s < .75 else cv2.INTER_LINEAR if s < 1 else cv2.INTER_CUBIC)
        else: im = im.copy()
        cap = caption(t)
        if cap: r = im[Y:Y + 260]; r[:] = (r * (1 - cap[1]) + cap[0] * cap[1]).astype(np.uint8)
        if t > END - .7: im = (im * max(0, (END - t) / .7)).astype(np.uint8)
        enc.stdin.write(im.tobytes())
    enc.stdin.close(); enc.wait(); print(name, f1 - f0, "frames")


def join():
    open(G + "/list.txt", "w").write("".join(f"file '{n:02d}.mp4'\n" for n in range(len(SHOTS))))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", G + "/list.txt", "-i", "/home/user/vs/out/female-full.wav", "-i", V + "/out/sfx.wav", "-i", V + "/out/music.wav", "-filter_complex",
        f"[1:a]aresample=48000,apad=whole_dur={END},loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,asplit=2[v][k];[2:a]volume=.4[s];[3:a]highpass=f=90,volume=.2[m];[m][k]sidechaincompress=threshold=.03:ratio=5:attack=20:release=400[d];[v][s][d]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(END), "-movflags", "+faststart", V + "/out/wrong-lunch.mp4"], check=True)


join() if sys.argv[1] == "join" else shot(int(sys.argv[2]))
