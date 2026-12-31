"""Turns painted pictures into short moving clips with FastWan 2.2 5B (Apache-2.0), 3 steps, on a free Colab GPU.
Each batch is one pack_N.zip with pictures/, text/<name>.pt (the text is already encoded) and
work_N.json = [{name, image, width, height, frames, seed}]. Clips are saved in clips/."""
import gc, glob, json, os, shutil, subprocess, time, traceback, zipfile
import torch
import torch.nn.functional as F
from PIL import Image, ImageOps

REPO, REV = "FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers", "3e187042a324f6f5fb68fd22110a78725253de8f"
STEPS = [1000, 757, 522]  # the steps this model was trained for
FPS = 24


def free():
    gc.collect()
    if torch.cuda.is_available(): torch.cuda.empty_cache()


class Studio:
    def __init__(self, repo=REPO, rev=REV, dev="cuda", dtype=torch.float16, say=print):
        self.a = dict(pretrained_model_name_or_path=repo, revision=rev); self.dev, self.dtype, self.vdtype, self.say = dev, dtype, dtype, say
        self.v = self.m = None; self.tiled = False

    def vae(self):
        if self.v is None:
            from diffusers import AutoencoderKLWan
            self.v = AutoencoderKLWan.from_pretrained(**self.a, subfolder="vae", torch_dtype=self.vdtype).to(self.dev)
        return self.v

    def model(self):
        if self.m is None:
            from diffusers import WanTransformer3DModel
            self.m = WanTransformer3DModel.from_pretrained(**self.a, subfolder="transformer", torch_dtype=self.dtype, device_map=self.dev)
        return self.m

    def stats(self):
        c = self.v.config
        return [torch.tensor(x).view(1, -1, 1, 1, 1).to(self.dev, torch.float32) for x in (c.latents_mean, c.latents_std)]

    def try_vae(self, f):
        """Whole picture first; if the GPU runs out of memory, in tiles."""
        try: return f(self.vae())
        except torch.cuda.OutOfMemoryError:
            if self.tiled: raise
        free(); self.tiled = True; self.v.enable_tiling(); self.say("   using tiles to save memory"); return f(self.v)

    @torch.no_grad()
    def look(self, path, w, h):
        im = ImageOps.fit(Image.open(path).convert("RGB"), (w, h), Image.LANCZOS)
        x = torch.frombuffer(bytearray(im.tobytes()), dtype=torch.uint8).view(h, w, 3).permute(2, 0, 1)[None, :, None].float() / 127.5 - 1
        z = self.try_vae(lambda v: v.encode(x.to(self.dev, self.vdtype)).latent_dist.mode()).float()
        mean, std = self.stats(); return ((z - mean) / std).cpu()

    @torch.no_grad()
    def move(self, first, text, frames, seed, tick=lambda i, sec: None):
        """The picture stays as frame one; the model invents the frames after it."""
        g = torch.Generator("cpu").manual_seed(seed); t = (frames - 1) // 4 + 1; _, c, _, h, w = first.shape
        noise = lambda: torch.randn(1, c, t, h, w, generator=g).to(self.dev)
        first = first.to(self.dev); text = text.to(self.dev, self.dtype); m = self.model(); x = noise()
        per = (h // 2) * (w // 2)
        for i, s in enumerate(STEPS):
            t1 = time.time()
            x[:, :, :1] = first
            ts = torch.full((1, t * per), float(s), device=self.dev); ts[:, :per] = 0
            v = m(hidden_states=x.to(self.dtype), timestep=ts, encoder_hidden_states=text, return_dict=False)[0].float()
            clean = x - s / 1000 * v
            if not torch.isfinite(clean).all(): raise RuntimeError("bad numbers from the motion model")
            nxt = STEPS[i + 1] / 1000 if i + 1 < len(STEPS) else 0
            x = (1 - nxt) * clean + nxt * noise() if nxt else clean
            tick(i, time.time() - t1)
        x[:, :, :1] = first; return x.cpu()

    @torch.no_grad()
    def save(self, z, out):
        self.vae(); mean, std = self.stats(); z = z.to(self.dev) * std + mean
        x = self.try_vae(lambda v: v.decode(z.to(self.vdtype), return_dict=False)[0])[0]
        if not torch.isfinite(x).all(): raise RuntimeError("bad numbers from the picture decoder")
        fr = ((x.permute(1, 2, 3, 0).float().clamp(-1, 1) + 1) * 127.5).round().byte().cpu().numpy(); H, W = fr.shape[1:3]
        tmp = "/tmp/clip.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", tmp], input=fr.tobytes(), check=True)
        shutil.copy(tmp, out)


def serve(folder, work="/content/work", **kw):
    """Makes every clip that is not there yet, then stops. Progress lines start with @@ and are read by runner.py."""
    log = os.path.join(folder, "log.txt"); t0 = time.time()
    def say(*a):
        s = f"[{(time.time() - t0) / 60:5.1f} min] " + " ".join(map(str, a)); print(s, flush=True)
        with open(log, "a") as f: f.write(s + "\n")
    clips = os.path.join(folder, "clips"); os.makedirs(clips, exist_ok=True); os.makedirs(work, exist_ok=True)
    say(f"=== started {time.strftime('%Y-%m-%d %H:%M')} UTC on {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'cpu'}")
    for p in sorted(glob.glob(os.path.join(folder, "pack_*.zip"))):
        with zipfile.ZipFile(p) as z: z.extractall(work)
    jobs = [j for f in sorted(glob.glob(os.path.join(work, "work_*.json"))) for j in json.load(open(f))]
    path = lambda j: os.path.join(clips, j["name"] + ".mp4")
    left = [j for j in jobs if not os.path.exists(path(j))]; total = len(jobs); tries = {}
    say(f"{len(left)} clip(s) to make, {total - len(left)} already done")
    # Guesses for a free T4 until the first clip has been measured, in seconds.
    need = {"look": 5.0, "step": 35.0, "save": 60.0}; known = set()
    def learn(k, sec): need[k] = sec if k not in known else 0.5 * (need[k] + sec); known.add(k)
    def progress(what, after=0.0, extra=0.0):
        """after: seconds of this clip still to go."""
        per = need["look"] + len(STEPS) * need["step"] + need["save"]
        print("@@" + json.dumps(dict(done=total - len(left), total=total, what=what, measured="save" in known,
              seconds=round(extra + after + per * max(0, len(left) - (1 if after else 0))))), flush=True)
    if left:
        progress("Getting the motion model ready (first time takes a few minutes)", extra=300)
        st = Studio(say=say, **kw); st.vae(); st.model(); say("model ready")
    while left:
        j = left[0]; n = j["name"]; tries[n] = tries.get(n, 0) + 1; label = f"Clip {total - len(left) + 1} of {total}: {n}"
        try:
            t = time.time(); progress(label, need["look"] + len(STEPS) * need["step"] + need["save"])
            z = st.look(os.path.join(work, "pictures", j["image"]), j["width"], j["height"]); learn("look", time.time() - t)
            text = torch.load(os.path.join(work, "text", n + ".pt"), weights_only=True)
            text = F.pad(text, (0, 0, 0, 512 - text.shape[1]))  # saved without its empty end
            def tick(i, sec): learn("step", sec); progress(label, (len(STEPS) - i - 1) * need["step"] + need["save"])
            z = st.move(z, text, j["frames"], j["seed"], tick); free()
            t = time.time(); st.save(z, path(j)); learn("save", time.time() - t); left.pop(0); say(f"saved {n}")
        except Exception:
            err = traceback.format_exc(); say(f"PROBLEM with {n}:\n" + err)
            if "picture decoder" in err: st.v = None; st.vdtype = torch.float32
            left.pop(0)
            if tries[n] < 2: left.append(j)  # once more at the end
        free()
    made = sum(os.path.exists(path(j)) for j in jobs)
    say(f"FINISHED: {made} of {total} clips are ready"); progress("Finished"); return made == total
