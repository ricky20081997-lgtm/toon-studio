# Undoes the colour change the motion model makes after frame one. grade.py <in.mp4> <painting.png> <out.mp4>
# Early frames have hardly moved, so matching pixels show how each colour changed; that learned map is undone on every frame.
import subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

src, pic, out = sys.argv[1:4]
W, H, FPS, N = 576, 1024, 24, 17
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
V = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
soft = lambda im: np.asarray(im.filter(ImageFilter.GaussianBlur(3)))[::3, ::3].astype(np.float32) / 255
ref = soft(Image.open(pic).convert("RGB").resize((W, H), Image.LANCZOS))


def basis(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return np.stack([np.ones_like(r), r, g, b, r*r, g*g, b*b, r*g, g*b, r*b, r**3, g**3, b**3, r*g*b], -1)


X, Y = [], []
for i in (2, 4, 6):
    a = soft(Image.fromarray(V[i])); X.append(a.reshape(-1, 3)); Y.append(ref.reshape(-1, 3))
X, Y = np.concatenate(X), np.concatenate(Y)
A, w = basis(X), np.ones(len(X))
for _ in range(6):  # pixels that moved are outliers and lose their say
    Aw = A * w[:, None]
    K = np.linalg.solve(Aw.T @ A + 1e-3 * len(X) * np.diag([0, 0, 0, 0] + [.02] * 10), Aw.T @ Y)
    e = np.linalg.norm(A @ K - Y, axis=1); w = 1 / (1 + (e / .06) ** 2)
ax = np.linspace(0, 1, N)
lut = np.stack(np.meshgrid(ax, ax, ax, indexing="ij"), -1)
near, _ = np.histogramdd(X, bins=N, range=[(0, 1)] * 3)  # trust the map only near colours that were seen
for _ in range(3):
    p = np.pad(near, 1, mode="edge"); near = sum(p[1+a:N+1+a, 1+b:N+1+b, 1+c:N+1+c] for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)) / 27
t = (near / (near + 5))[..., None]
gray = lut + (np.average(Y, 0, w) - np.average(X, 0, w)) * .5
L = np.clip(t * (basis(lut) @ K) + (1 - t) * gray, 0, 1)
cube = out + ".cube"
with open(cube, "w") as f:
    f.write(f"LUT_3D_SIZE {N}\n" + "\n".join("%.5f %.5f %.5f" % tuple(L[r, g, b]) for b in range(N) for g in range(N) for r in range(N)))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-i", pic, "-filter_complex",
                f"[0:v]format=gbrp,split[a][b];[b]lut3d={cube}[c];[a][c]overlay=enable='gte(n,1)':format=gbrp,format=yuv420p[v]",
                "-map", "[v]", "-r", str(FPS), "-c:v", "libx264", "-crf", "12", out], check=True)
print(src, "colour error before %.3f after %.3f" % (np.median(np.linalg.norm(X - Y, axis=1)), np.median(e)))
