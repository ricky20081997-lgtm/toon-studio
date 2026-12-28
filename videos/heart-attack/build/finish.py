"""Turn rendered frames into the finished video: 1080x1920, 30 frames a second, with the labels, captions, watermark,
voice, music and sound effects. Needs no GPU and no Blender.

  python3 finish.py FRAMES_DIR OUT.mp4

If only every other frame was rendered, the ones between are worked out from how the picture moves, never across a cut."""
import json, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
import overlay

HERE = Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
X264 = ["-c:v", "libx264", "-crf", "17", "-preset", "medium"]
NVENC = ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "18", "-b:v", "0", "-maxrate", "60M", "-bufsize", "90M", "-spatial-aq", "1", "-profile:v", "high"]
grey = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)


def shift(a, flow, t):
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return cv2.remap(a, x - t * flow[..., 0], y - t * flow[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def between(a, b, t=0.5):
    """The picture at t between a and b. t above 1 carries the movement on past b."""
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    f = dis.calc(grey(a), grey(b), None)
    if t > 1:
        return shift(b, f, t - 1)
    g = dis.calc(grey(b), grey(a), None)
    A, B = shift(a, f, t), shift(b, g, 1 - t)
    # Where the two directions disagree, something was hidden in one of the pictures: trust the other.
    ea = np.linalg.norm(f + shift(g, f, -1), axis=2)
    eb = np.linalg.norm(g + shift(f, g, -1), axis=2)
    ea, eb = (cv2.GaussianBlur(np.minimum(e, 20), (0, 0), 2) for e in (shift(ea, f, t), shift(eb, g, 1 - t)))
    wa = (1 / (1 + ea) / (1 / (1 + ea) + 1 / (1 + eb)))[..., None]
    return np.clip(A * wa + B * (1 - wa), 0, 255).astype(np.uint8)


def one(job):
    frame, files, t = job
    cv2.setNumThreads(1)
    p = [np.asarray(Image.open(f).convert("RGB")) for f in files]
    a = p[0] if len(p) == 1 else between(*p, t)
    if a.shape[1] != W:
        a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LANCZOS4)
        a = cv2.addWeighted(a, 1.35, cv2.GaussianBlur(a, (0, 0), 1.6), -0.35, 0)      # win back a little crispness
    return overlay.draw(Image.fromarray(a), frame, LABELS, SPOKEN).tobytes()


LABELS, SPOKEN = json.loads((HERE / "labels.json").read_text()), overlay.captions()


def plan(have, shots):
    """For every frame of the film, the rendered frames it is made from."""
    jobs, missing = [], []
    for lo, hi in shots:
        mine = [f for f in range(lo, hi + 1) if f in have]
        for f in range(lo, hi + 1):
            before, after = [x for x in mine if x < f], [x for x in mine if x > f]
            if f in have:
                jobs.append((f, [have[f]], 0))
            elif before and after and after[0] - before[-1] == 2:
                jobs.append((f, [have[before[-1]], have[after[0]]], 0.5))
            elif not after and len(before) > 1 and f - before[-1] == 1:            # last frame of a shot
                jobs.append((f, [have[before[-2]], have[before[-1]]], 1.5))
            elif not before and len(after) > 1 and after[0] - f == 1:              # first frame of a shot
                jobs.append((f, [have[after[1]], have[after[0]]], 1.5))
            else:
                missing.append(f)
    return jobs, missing


def encoder():
    """The GPU's video encoder if this machine has one that works, else the processor's."""
    try:
        t = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=s={W}x{H}:r={FPS}:d=0.5", "-pix_fmt", "yuv420p", *NVENC, "-f", "null", "-"], capture_output=True, timeout=60)
        gpu = t.returncode == 0
    except subprocess.TimeoutExpired:
        gpu = False
    print("Encoding on the", "GPU" if gpu else "processor (no usable GPU encoder here)", flush=True)
    return NVENC if gpu else X264


def main(src, dest):
    src, dest = Path(src), Path(dest)
    have = {int(f.stem): f for f in src.glob("[0-9]*.png") if f.stat().st_size}
    jobs, missing = plan(have, json.loads((src / "shots.json").read_text()))
    if missing:
        sys.exit(f"{len(missing)} frames are missing (the first is {missing[0]}). Run the preview cell again, then this one.")
    print(f"{len(have)} rendered frames, making {len(jobs)} at {W}x{H}", flush=True)
    with ThreadPoolExecutor(16) as p:                                              # fetch them all from Drive first
        list(p.map(lambda f: f.read_bytes(), have.values()))
    part = dest.with_suffix(".part.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", str(HERE.parent / "sound/mix.m4a"), "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", *encoder(),
                           "-c:a", "copy", "-movflags", "+faststart", str(part)], stdin=subprocess.PIPE)
    t0 = time.time()
    with ProcessPoolExecutor() as p:
        for i in range(0, len(jobs), 60):                                          # in small lots, so memory stays low
            for raw in p.map(one, jobs[i:i + 60], chunksize=4):
                ff.stdin.write(raw)
            n = min(i + 60, len(jobs))
            print(f"{n} of {len(jobs)} frames | about {(time.time() - t0) / n * (len(jobs) - n) / 60:.0f} minutes left", flush=True)
    ff.stdin.close()
    if ff.wait():
        sys.exit("The video could not be joined.")
    part.replace(dest)
    print("Saved:", dest)


if __name__ == "__main__":
    main(*sys.argv[1:3])
