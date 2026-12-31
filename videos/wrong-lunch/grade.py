# Brings a clip's colours back to its painting. grade.py <in.mp4> <painting.png> <out.mp4>
# The motion model adds contrast and saturation after frame one; each frame's tone curve and colour spread are matched back.
import subprocess, sys
import numpy as np
from PIL import Image

src, pic, out = sys.argv[1:4]
W, H, FPS = 576, 1024, 24
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
V = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32)
ref = np.asarray(Image.open(pic).convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32)
A = np.array([[.299, .587, .114], [-.169, -.331, .5], [.5, -.419, -.081]], np.float32)
B = np.linalg.inv(A)
q = np.linspace(0, 100, 33)


def stats(x):
    y = x @ A.T
    s = y[::4, ::4].reshape(-1, 3)
    return y, np.maximum.accumulate(np.percentile(s[:, 0], q)), s[:, 1:].mean(0), s[:, 1:].std(0)


_, rq, rm, rs = stats(ref)
S = [stats(f)[1:] for f in V]
k = np.ones(9) / 9  # smooth over time, so the correction never flickers
smooth = lambda a: np.stack([np.convolve(np.pad(c, 4, mode="edge"), k, "valid") for c in np.asarray(a).T], 1)
Q, M, D = smooth([s[0] for s in S]), smooth([s[1] for s in S]), smooth([s[2] for s in S])
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for i, f in enumerate(V):
    if i == 0: g = f
    else:
        y = f @ A.T
        y[..., 0] = np.interp(y[..., 0], Q[i] + np.arange(33) * 1e-3, rq)
        y[..., 1:] = (y[..., 1:] - M[i]) * np.minimum(rs / np.maximum(D[i], 1e-3), 1.2) + rm
        g = y @ B.T
    p.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
