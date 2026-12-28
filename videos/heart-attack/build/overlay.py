"""Draw the labels and the watermark on finished frames.

  python3 overlay.py FRAMES_DIR OUT_DIR

Text is added after rendering, so it stays sharp and can change without rendering again."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = str(HERE.parents[1] / "fonts/Montserrat-Bold.ttf")
WATERMARK = "Curious Cat"
FPS, SS = 30, 2                      # drawn at twice the size, then reduced, for clean edges


def ease(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def cat(d, x, y, s, fill):
    """A small cat head: two ears, a round face, eyes and nose cut out."""
    d.polygon([(x - .46 * s, y - .02 * s), (x - .42 * s, y - .56 * s), (x - .06 * s, y - .32 * s)], fill=fill)
    d.polygon([(x + .46 * s, y - .02 * s), (x + .42 * s, y - .56 * s), (x + .06 * s, y - .32 * s)], fill=fill)
    d.ellipse((x - .48 * s, y - .38 * s, x + .48 * s, y + .44 * s), fill=fill)
    for k in (-1, 1):
        d.ellipse((x + k * .19 * s - .075 * s, y - .09 * s, x + k * .19 * s + .075 * s, y + .10 * s), fill=0)
    d.polygon([(x - .06 * s, y + .17 * s), (x + .06 * s, y + .17 * s), (x, y + .24 * s)], fill=0)


def draw(im, frame, labels):
    w, h = im.size
    u = w * SS / 1080
    ink, shade = Image.new("L", (w * SS, h * SS)), Image.new("L", (w * SS, h * SS))
    di, ds = ImageDraw.Draw(ink), ImageDraw.Draw(shade)
    # watermark, top left, below the area that apps cover
    a, x, y, f = 150, 96 * u, 252 * u, ImageFont.truetype(FONT, round(34 * u))
    cat(ds, x + 2 * u, y + 2 * u, 50 * u, 70)
    cat(di, x, y, 50 * u, a)
    ds.text((x + 40 * u, y + 2 * u), WATERMARK, font=f, fill=70, anchor="lm")
    di.text((x + 38 * u, y), WATERMARK, font=f, fill=a, anchor="lm")
    for l in labels:
        n = frame - l["first"]
        if not 0 <= n < len(l["target"]):
            continue
        go = min(ease(n / 7), ease((len(l["target"]) - 1 - n) / 5))
        tx, ty = l["target"][n][0] * w * SS, l["target"][n][1] * h * SS
        cx, cy = l["at"][0] * w * SS, l["at"][1] * h * SS
        f = ImageFont.truetype(FONT, round(58 * u))
        half = f.getlength(l["text"]) / 2
        cx = min(max(cx, half + 60 * u), w * SS - half - 60 * u)
        ey = cy + (44 if ty > cy else -44) * u                     # the line leaves from the text's near edge
        ex = min(max(tx, cx - half), cx + half)
        g = ease(n / 9)
        px, py = ex + (tx - ex) * g, ey + (ty - ey) * g
        v = round(255 * go)
        for d, o, c, t in ((ds, 3 * u, round(150 * go), 9), (di, 0, v, 5)):
            d.line((ex + o, ey + o, px + o, py + o), fill=c, width=round(t * u))
            d.ellipse((px + o - 11 * u, py + o - 11 * u, px + o + 11 * u, py + o + 11 * u), fill=c)
        ds.text((cx + 3 * u, cy + 3 * u), l["text"], font=f, fill=round(170 * go), anchor="mm", stroke_width=round(4 * u))
        di.text((cx, cy), l["text"], font=f, fill=v, anchor="mm")
    im = Image.composite(Image.new("RGB", (w, h)), im, shade.resize((w, h), Image.LANCZOS))
    return Image.composite(Image.new("RGB", (w, h), (255, 255, 255)), im, ink.resize((w, h), Image.LANCZOS))


def one(job):
    src, dst, labels = job
    draw(Image.open(src).convert("RGB"), int(src.stem), labels).save(dst, compress_level=1)


def run(src, dst):
    labels = json.loads((HERE / "labels.json").read_text())
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    jobs = [(f, dst / f.name, labels) for f in sorted(Path(src).glob("[0-9]*.png"))]
    with ProcessPoolExecutor() as p:
        list(p.map(one, jobs, chunksize=8))
    return len(jobs)


if __name__ == "__main__":
    print(run(*sys.argv[1:3]), "frames done")
