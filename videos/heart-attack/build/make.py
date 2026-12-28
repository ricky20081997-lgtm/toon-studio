"""Fetch the film's models and textures, render it shot by shot, and join it with the voiceover.

  python3 make.py assets
  python3 make.py render OUT --mode check|preview|final [--blender "blender -b --python-exit-code 1 --python"] [--cpu]

check   = one frame from every shot, as a contact sheet
preview = 540x960, 24 samples, 15 frames a second
final   = 1080x1920, 128 samples, 30 frames a second

Every shot runs in its own Blender, so memory is freed between shots. Finished frames are kept: run it again to resume."""
import argparse, json, os, re, time, shlex, shutil, subprocess, sys, tempfile, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = Path(os.environ.get("MODEL_LIBRARY") or ROOT / "library")
ASSETS = Path(os.environ.get("ASSETS") or LIB / "polyhaven")
MODELS = {"heart-a": "bdb9d77136b64612bacabae60a5ed9ce", "man-walking": "143a2b1ea5eb4385ae90a73657aca3bc",
          "man-eric": "a46bc9f67aaa415bb4f3241eef900e7f", "skeleton": "ee87f94159cf4767b1977659db3fb7aa"}
HDRI = "urban_street_03"
TEXTURES = ("asphalt_02", "concrete_floor_02", "large_grey_tiles", "red_brick_03")
# Raise a shot's number when its look or motion changes, so its old frames are rendered again.
REVISION = {n: 2 for n in (2, 3, 4, 5, 9, 10, 11, 12, 14, 16)}
MODES = {"check": (540, 24, 1, 2048), "preview": (540, 24, 2, 2048), "final": (1080, 128, 1, 0)}
TWO_MEN = (11, 12, 14)              # two scanned people at once: 4K instead of 8K textures, so Colab's memory is enough
# The speed test times one shot of each kind and applies it to all shots of that kind.
KINDS = {2: (1, 2, 3, 4, 10, 13, 17), 5: (5, 9, 16), 8: (6, 7, 8, 15), 12: TWO_MEN}


# Shots that move too fast for finish.py to work out the frames between; --between renders those frames for real.
FAST = (2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 16)


def hours(s):
    return f"{s / 3600:.1f} hours" if s > 5400 else f"{s / 60:.0f} minutes"


def download(url, dest):
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
        size = r.headers.get("Content-Length")
    if size and tmp.stat().st_size != int(size):
        sys.exit(f"{dest.name} came down incomplete: run this again")
    tmp.replace(dest)
    print("downloaded", dest.name, flush=True)


def assets(_):
    for name, uid in MODELS.items():
        if not (LIB / name / "model.json").exists():
            subprocess.run([sys.executable, ROOT / "tools/models.py", "get", uid, name, "--any"], check=True)
    base = "https://dl.polyhaven.org/file/ph-assets"
    download(f"{base}/HDRIs/hdr/8k/{HDRI}_8k.hdr", ASSETS / "hdri" / f"{HDRI}.hdr")
    for t in TEXTURES:
        for k in ("diff", "nor_gl", "rough"):
            download(f"{base}/Textures/jpg/2k/{t}/{t}_{k}_2k.jpg", ASSETS / "tex" / f"{t}_{k}.jpg")
    print("All models and textures are ready.")


def render(a):
    out = Path(a.out)
    w, samples, step, tex = MODES[a.mode]
    w, samples = a.w or w, a.samples or samples
    if a.between:
        step, a.shots = 1, a.shots or FAST
    frames = out / f"{a.mode}-{w}-{samples}"
    frames.mkdir(parents=True, exist_ok=True)
    cmd = shlex.split(a.blender) + [str(HERE / "film.py"), "--", str(frames)]
    subprocess.run(cmd + ["--list"], check=True, stdout=subprocess.DEVNULL)
    shots = json.loads((frames / "shots.json").read_text())
    want, took, began = [], {}, time.time()
    if a.mode == "final" and not a.w:
        have = len(list(frames.glob("[0-9]*.png")))
        need, free = (1825 - have) * 3.2e6 + 3e8, shutil.disk_usage(out).free
        if free < need:
            sys.exit(f"Your Drive has {free / 1e9:.1f} GB free and this needs about {need / 1e9:.1f} GB. Make room, then run this again.")
    total = sum(hi - lo + 1 for lo, hi in shots) if a.mode == "final" else 0
    made = 0
    for n, (lo, hi) in enumerate(shots, 1):
        if a.mode == "check":
            lo = hi = (lo + 2 * hi) // 3
        todo = [f for f in range(lo + -lo % step, hi + 1, step)]
        want += todo
        if (a.shots and n not in a.shots) or (a.speed and n not in KINDS):
            continue
        rev, mark = str(REVISION.get(n, 1)), frames / f"shot-{n:02d}.rev"
        if (mark.read_text() if mark.exists() else "1") != rev:
            old = [f for f in todo if (frames / f"{f:05d}.png").exists()]
            for f in old:
                (frames / f"{f:05d}.png").unlink()
            if old:
                print(f"Shot {n} has changed: rendering its {len(old)} frames again", flush=True)
        mark.write_text(rev)
        left = [f for f in todo if not (frames / f"{f:05d}.png").exists()]
        if a.speed:
            left = todo[:3]
            for f in left:                                        # time them afresh, even on a second run
                (frames / f"{f:05d}.png").unlink(missing_ok=True)
        if not left:
            continue
        waiting = sum(1 for f in range(total) if not (frames / f"{f:05d}.png").exists())
        print(f"Shot {n} of {len(shots)}: {len(left)} frames", flush=True)
        run = cmd + ["--frames", ",".join(map(str, left)), "--w", str(w), "--samples", str(samples), "--textures", str(4096 if n in TWO_MEN and not tex else tex)] + ([] if a.cpu else ["--gpu"])
        p = subprocess.Popen(run, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        tail = []
        for line in p.stdout:
            tail = (tail + [line])[-25:]
            if line.startswith(("FRAME", "GPU", "No GPU")):
                m = re.search(r"this one ([\d.]+) s", line)
                if m:
                    made += 1
                    waiting -= 1
                    took.setdefault(n, []).append(float(m[1]))
                    if total and not a.speed and not a.shots:
                        line = f"{line.rstrip()} | about {hours((time.time() - began) / made * waiting)} left\n"
                print(line, end="", flush=True)
        if p.wait():
            sys.exit("".join(tail) + f"\nShot {n} stopped (code {p.returncode}). Run this again to go on from the last finished frame.")
    if a.speed:
        whole = sum(min(took[k]) * (shots[n - 1][1] - shots[n - 1][0] + 1) for k, ns in KINDS.items() for n in ns)
        print(f"\nThe full render will take about {hours(whole * 1.1)} on this GPU.")
        return
    if a.between:
        print("The fast shots now have every frame.")
        return
    missing = [f for f in want if not (frames / f"{f:05d}.png").exists()]
    if missing:
        print(len(missing), "frames are still missing, so the video was not joined.")
        return
    ff = ["ffmpeg", "-y", "-loglevel", "error"]
    done = tempfile.TemporaryDirectory()
    print("Adding the labels and watermark", flush=True)
    subprocess.run([sys.executable, HERE / "overlay.py", frames, done.name], check=True)
    for f in Path(done.name).glob("[0-9]*.png"):                  # leave out extra frames made by --between
        if int(f.stem) not in want:
            f.unlink()
    if a.mode == "check":
        dest = out / "check.jpg"
        subprocess.run(ff + ["-pattern_type", "glob", "-i", f"{done.name}/[0-9]*.png", "-vf", "scale=360:-2,tile=6x3", "-frames:v", "1", "-q:v", "2", str(dest)], check=True)
    else:
        dest = out / f"heart-attack-{a.mode}.mp4"
        crf = "14" if a.mode == "final" else "21"
        subprocess.run(ff + ["-framerate", f"30/{step}", "-pattern_type", "glob", "-i", f"{done.name}/[0-9]*.png", "-i", str(HERE.parent / "voice/narration.mp3"),
                             "-c:v", "libx264", "-crf", crf, "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(dest)], check=True)
    print("Saved:", dest)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(required=True)
sub.add_parser("assets").set_defaults(run=assets)
s = sub.add_parser("render")
s.set_defaults(run=render)
s.add_argument("out")
s.add_argument("--mode", choices=MODES, default="preview")
s.add_argument("--blender", default="blender -b --python-exit-code 1 --python")
s.add_argument("--shots", type=lambda x: [int(i) for i in x.split(",")], help="only these shots, e.g. 3,7")
s.add_argument("--w", type=int)
s.add_argument("--samples", type=int)
s.add_argument("--speed", action="store_true", help="render a few frames and say how long the whole job will take")
s.add_argument("--between", action="store_true", help="also render every other frame of the fast shots, for finish.py")
s.add_argument("--cpu", action="store_true")
if __name__ == "__main__":
    a = p.parse_args()
    a.run(a)
