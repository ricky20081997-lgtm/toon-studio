"""Mix the voiceover, music and sound effects into sound/mix.m4a, timed to the animation in film.py.

  python3 sound.py [OUT] [GAIN_DB] [FOLDER for separate tracks]"""
import subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SRC, VOICE = HERE.parent / "sound", HERE.parent / "voice/narration.mp3"
SR, END = 48000, 1825 / 30
N = round(END * SR)
db = lambda x: 10 ** (x / 20)


def read(path, ch=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).astype(np.float64)


def lowpass(a, hz):
    F = np.fft.rfft(a, axis=0)
    f = np.fft.rfftfreq(len(a), 1 / SR)
    return np.fft.irfft(F / np.sqrt(1 + (f / hz) ** 6)[:, None], len(a), axis=0)


cache = {}


def clip(name, muffle=0):
    if (name, muffle) not in cache:
        a = read(SRC / f"{name}.mp3")
        a = a / np.abs(a).max()
        if muffle:
            a = lowpass(a, muffle)
        a[:144] *= np.linspace(0, 1, 144)[:, None]                 # no click at the start
        a[-480:] *= np.linspace(1, 0, 480)[:, None]
        cache[name, muffle] = a
    return cache[name, muffle]


out = np.zeros((N, 2))


def put(name, t, gain, muffle=0, pan=0.0, hit=None):
    """Place a sound at t. With `hit`, the moment `hit` seconds into the sound lands on t. Gain is its peak level in dB."""
    a, i = clip(name, muffle), round((t - (hit or 0)) * SR)
    if i < 0:
        a, i = a[-i:], 0
    a = a[:max(N - i, 0)]
    out[i:i + len(a)] += a * db(gain) * np.array([1 - max(pan, 0), 1 + min(pan, 0)])


def curve(*points):
    """Levels in dB over time, as a gain for every sample."""
    t, g = zip(*points)
    return db(np.interp(np.arange(N) / SR, t, g))[:, None]


def bed(name, *points):
    a = clip(name)[:-480]
    f = SR // 4                                                  # cross-fade the repeats
    whole, i = np.zeros((N + len(a), 2)), 0
    ramp = np.linspace(0, 1, f)[:, None]
    while i < N:
        b = a.copy()
        if i:
            b[:f] *= ramp
        b[-f:] *= ramp[::-1]
        whole[i:i + len(b)] += b
        i += len(b) - f
    return whole[:N] * curve(*points)


# ---- places ----
out += bed("street", (0, -30), (13.9, -30), (14.6, -80), (33.70, -80), (33.75, -29), (52.90, -30), (52.96, -80), (59.28, -80), (59.34, -30))
out += bed("flow", (0, -90), (14.6, -90), (15.4, -27), (17.6, -20), (24.5, -20), (27.6, -44), (33.7, -48), (33.74, -90), (52.93, -90), (52.96, -40), (54.2, -34), (54.8, -19), (55.1, -26), (59.2, -30), (59.3, -90))

# ---- footsteps: the feet land at frames 9 and 26 of each 34-frame stride ----
STOP, PHASE = 8.35, -195


def walked(t):
    a = 7.35
    d = min(t, a)
    if t > a:
        x = min((t - a) / (STOP - a), 1)
        d += (STOP - a) * (x - x * x / 2)
    return d * 30


def footsteps(first, last, phase, gain):
    n, was = 0, int(phase(first))
    for k in range(int((last - first) * 1000)):
        t = first + k / 1000
        p = int(np.floor(phase(t)))
        if p != was and p % 34 in (9, 26):
            put(("step1", "step2", "step3")[n % 3], t, gain - (n * 7 % 3), pan=0.12 * (-1) ** n, hit=(0.0, 0.11, 0.18)[n % 3])
            n += 1
        was = p


footsteps(0, STOP, lambda t: PHASE + walked(t), -17)
footsteps(59.30, END, lambda t: PHASE + (t - END) * 30, -17)
for i, t in enumerate((35.98, 36.26, 36.53, 36.79)):             # the passer-by runs up
    put(("step3", "step2")[i % 2], t, -26 + 3 * i, pan=0.3, hit=(0.18, 0.11)[i % 2])

# ---- heartbeat, on the squeeze of the model ----
for first, last, rate, gain, muffle in ((1.9, 5.25, 1.25, (-13, -13), 0), (8.3, 13.9, 1.8, (-24, -17), 220), (13.96, 17.55, 1.8, (-11, -9), 0), (17.6, 27.3, 1.8, (-17, -19), 160),
                                        (28.82, 33.6, 1.8, (-8, -19), 0), (55.06, 59.3, 1.25, (-15, -9), 0)):
    for k in range(int(np.ceil(first * rate)), int(last * rate) + 1):
        t = (k + 0.04) / rate
        if first <= t <= last:
            put("beat1", t, np.interp(t, (first, last), gain), muffle, hit=0.03)

# ---- moments ----
put("boom2", 2.16, -15, hit=0.08)                                # "heart attack": the heart shows through
put("gasp2", 7.80, -13, hit=0.43)                                # his chest is crushed
put("boom2", 8.90, -14, hit=0.08)
put("whoosh2", 14.95, -11, hit=0.38)                             # into his chest
put("whoosh2", 17.45, -17, 500, hit=0.38)                        # into the artery
put("tear1", 22.35, -13, 3500, hit=1.07)                         # the plaque rips open
put("tear3", 22.62, -12, 3500, hit=1.17)
put("boom1", 22.55, -9, hit=0.04)
put("clot1", 24.6, -15, 1500, hit=0.59)                          # the clot grows
put("clot2", 26.0, -16, 1500, hit=0.69)
put("clot1", 27.35, -13, 1200, hit=0.59)
put("boom1", 27.55, -13, hit=0.04)                               # blocked
put("boom2", 32.16, -14, hit=0.08)                               # "die"
put("knees1", 35.50, -8, hit=0.34)
put("ring1", 36.98, -25, pan=0.15)
put("ring1", 38.90, -27, pan=0.15)
put("sit1", 41.35, -14, hit=0.55)
for k in range(8):                                               # 110 pushes a minute, on the bottom of each push
    t = 48.62 + (k + 0.5) * 60 / 110
    if t < 52.9:
        put("push3", t, -10, hit=0.21)
siren = clip("siren2")
i = round(48.3 * SR)
n = round(52.94 * SR) - i
out[i:i + n] += siren[:n] * db(np.linspace(-46, -19, n))[:, None]  # help is coming
put("stent1", 54.1, -17, 6000, hit=1.06)
put("surge1", 54.50, -10, hit=0.21)                              # the blood runs again
put("surge2", 54.62, -13, hit=0.46)
put("whoosh2", 59.32, -20, hit=0.38)

# ---- voice on top, music underneath ----
voice = np.zeros((N, 2))
v = read(VOICE)[:N]
voice[:len(v)] = v * db(-2.5) / np.abs(v).max()
music = np.zeros((N, 2))
m = read(SRC / "music.mp3")[:N]
music[:len(m)] = m / np.sqrt((m ** 2).mean())
music[-round(0.35 * SR):] *= np.linspace(1, 0.15, round(0.35 * SR))[:, None]
w = SR // 50                                                     # music and effects dip while he speaks
env = np.sqrt(np.convolve(voice[:, 0] ** 2, np.ones(w) / w, "same"))
talk = np.clip(env / 0.03, 0, 1)
k = np.hanning(round(0.30 * SR))
talk = np.convolve(talk, k / k.sum(), "same")[:, None]
music *= curve((0, -31), (33.7, -31.5), (END, -31.5)) * db(-4 * talk)
mix = voice + music + out * db(-2.5 * talk)

if __name__ == "__main__":
    wav = Path(sys.argv[1]) if len(sys.argv) > 1 else SRC / "mix.m4a"
    # to the loudness phones and social apps expect, peaks held below clipping
    g = db(float(sys.argv[2]) if len(sys.argv) > 2 else 1.7)
    x = mix * g
    run = ["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "alimiter=limit=0.84:level=false:attack=3:release=60"]
    subprocess.run(run + ["-ar", "48000", "-b:a", "256k", str(wav)], input=x.astype(np.float32).tobytes(), check=True)
    if len(sys.argv) > 3:
        for n, a in (("voice", voice), ("music", music), ("effects", out * db(-2.5 * talk))):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", f"{sys.argv[3]}/{n}.wav"], input=(a * g).astype(np.float32).tobytes(), check=True)
