#!/usr/bin/env python3
"""Find and download highly detailed, free, rigged models from Sketchfab for realistic Blender videos.

  python3 tools/models.py search "excavator" [--any] [--min-tex 2048] [--min-faces 10000] [--count 12]
      Ranked list, plus a contact sheet at library/search/sheet.jpg (4 across, in list order; needs ffmpeg).
      Rigged models only, unless --any.
  python3 tools/models.py get <number or uid> <name> [--any]
      Downloads the full-quality glTF (not Sketchfab's auto GLB, which is shrunk), opens it, and reports what is
      really inside: joints, animations, texture sizes, PBR maps. Refuses a model with no rig, unless --any.
  python3 tools/models.py credits
      The credit lines to paste into the video description.

Only licences that allow commercial use are taken: CC0, CC-BY and Sketchfab Free Standard.
Only the Python standard library is needed, so it also runs in Google Colab. Downloads need a free Sketchfab
account's API token in the SKETCHFAB_TOKEN environment variable, unless a proxy already adds one.
"""
import argparse, json, os, re, shutil, struct, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path

LIB = Path(os.environ.get("MODEL_LIBRARY") or Path(__file__).resolve().parent.parent / "library")
API = "https://api.sketchfab.com/v3"
LICENCES = {"CC0 Public Domain": "CC0", "CC Attribution": "CC BY 4.0", "Free Standard": "Sketchfab Free Standard"}
# Words that usually mean a game rip or a named character (the uploader's licence cannot be trusted), or low detail.
AVOID = re.compile(r"\b(low[ -]?poly|ps[12]|psx|n64|roblox|minecraft|fortnite|valorant|gta|resident evil|call of duty|marvel|"
                   r"spider[ -]?man|batman|star ?wars|trooper|disney|pokemon|naruto|genshin|voltes|he-?man|bluey|black myth|wukong|sam fisher|"
                   r"splinter cell|the thing|stellar blade|mk ?(9|11)|kitana|voorhees|zzz|cod|hl2|destiny|made in abyss|one punch|speakerman|chibi|anime|fan ?art|ripped|furry|nude|naked|nsfw|bikini)\b", re.I)
FILLER = {"realistic", "real", "human", "detailed", "highly", "rigged", "animated", "3d", "model", "the", "a", "of", "and"}
MAX_BYTES = 1_500_000_000


def fetch(url, auth=False):
    headers = {"User-Agent": "model-fetcher"}
    token = os.environ.get("SKETCHFAB_TOKEN")
    if auth and token:
        headers["Authorization"] = f"Token {token}"
    for attempt in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403) and auth:
                sys.exit(f"Sketchfab refused ({e.code}): set SKETCHFAB_TOKEN (free, from your Sketchfab account's API settings)")
            if e.code not in (429, 500, 502, 503) or attempt == 3:
                raise
        except urllib.error.URLError:
            if attempt == 3:
                raise
        time.sleep(3 * 2 ** attempt)


def api(path, **q):
    with fetch(f"{API}/{path}" + ("?" + urllib.parse.urlencode(q) if q else ""), auth=True) as r:
        return json.load(r)


def score(m):
    """Detail first, popularity as the tie-break. 8K textures and 100k+ faces reach the top marks."""
    a = (m.get("archives") or {}).get("gltf") or {}
    tex = min((a.get("textureMaxResolution") or 0) / 8192, 1)
    faces = min(m["faceCount"] / 100_000, 1)
    maps = min((a.get("textureCount") or 0) / 12, 1)
    likes = min(m["likeCount"] / 300, 1)
    return round(100 * (0.35 * tex + 0.25 * faces + 0.15 * maps + 0.25 * likes))


def relevant(m, query):
    """2: the thing asked for is in the title. 1: every word of it is in the tags. 0: neither."""
    asked = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in FILLER] or re.findall(r"[a-z0-9]+", query.lower())
    title = set(re.findall(r"[a-z0-9]+", m["name"].lower()))
    tags = {w for t in m.get("tags", []) for w in re.findall(r"[a-z0-9]+", t["name"].lower())}
    if all(w in title or w + "s" in title for w in asked):
        return 2
    return int(all(w in tags for w in asked))


def search(a):
    found = {}
    for sort in ("-likeCount", None):  # most liked, then most relevant
        q = {"type": "models", "q": a.query, "downloadable": "true", "count": 24}
        if not a.any:
            q["rigged"] = "true"
        if sort:
            q["sort_by"] = sort
        page = api("search", **q)
        for _ in range(3):
            found.update({m["uid"]: m for m in page.get("results", [])})
            cursor = (page.get("cursors") or {}).get("next")
            if not cursor:
                break
            page = api("search", **q, cursor=cursor)
    keep = []
    for m in found.values():
        g = (m.get("archives") or {}).get("gltf") or {}
        words = m["name"] + " " + " ".join(t["name"] for t in m.get("tags", []))
        if ((m.get("license") or {}).get("label") in LICENCES and not m.get("isAgeRestricted") and not AVOID.search(words) and relevant(m, a.query)
                and m["faceCount"] >= a.min_faces and (g.get("textureMaxResolution") or 0) >= a.min_tex):
            keep.append(m)
    keep = sorted(keep, key=lambda m: (relevant(m, a.query), score(m)), reverse=True)[:a.count]
    out = LIB / "search"
    out.mkdir(parents=True, exist_ok=True)
    (out / "last.json").write_text(json.dumps([m["uid"] for m in keep]))
    if not keep:
        print(f"nothing for {a.query!r} passed ({len(found)} seen): try other words, a lower --min-tex or --min-faces, or --any")
        return
    for i, m in enumerate(keep, 1):
        g = m["archives"]["gltf"]
        print(f"{i:2}. [{score(m):3}] {m['name']} by {m['user']['displayName']} | {LICENCES[m['license']['label']]} | "
              f"{m['faceCount']:,} faces | {g['textureMaxResolution']}px x{g['textureCount']} | {m['animationCount']} anim | "
              f"{g['size'] / 1e6:.0f} MB | {m['likeCount']} likes\n     https://sketchfab.com/models/{m['uid']}")
    sheet(keep, out / "sheet.jpg")


def sheet(models, dest):
    if not shutil.which("ffmpeg"):
        return print("contact sheet: skipped (no ffmpeg)")
    dest.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as t:
        for i, m in enumerate(models):
            tile = f"{t}/t{i:02}.jpg"
            imgs = sorted((x for x in m["thumbnails"]["images"] if x["width"] >= 400), key=lambda x: x["width"])
            src = ["-f", "lavfi", "-i", "color=gray:s=480x360"]
            if imgs:
                try:
                    with fetch(imgs[0]["url"]) as r:
                        Path(t, "raw").write_bytes(r.read())
                    src = ["-i", f"{t}/raw"]
                except OSError:
                    pass
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *src, "-vf",
                            "scale=480:360:force_original_aspect_ratio=decrease,pad=480:360:(ow-iw)/2:(oh-ih)/2", "-frames:v", "1", tile])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "1", "-i", f"{t}/t%02d.jpg", "-vf",
                        f"tile=4x{-(-len(models) // 4)}:padding=6", "-frames:v", "1", str(dest)])
    print(f"contact sheet: {dest}" if dest.exists() else "contact sheet: failed, open the links instead")


def image_size(f):
    """Width and height from a PNG or JPEG header."""
    with open(f, "rb") as h:
        head = h.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:2] != b"\xff\xd8":
            return (0, 0)
        h.seek(2)
        while True:
            b = h.read(4)
            if len(b) < 4 or b[0] != 0xFF:
                return (0, 0)
            if b[1] in (0xC0, 0xC1, 0xC2, 0xC3):
                hh, w = struct.unpack(">xHH", h.read(5))
                return (w, hh)
            h.seek(struct.unpack(">H", b[2:])[0] - 2, 1)


def inspect(gltf):
    g = json.loads(gltf.read_text(encoding="utf-8"))
    maps = set()
    for m in g.get("materials", []):
        p = m.get("pbrMetallicRoughness", {})
        specular = m.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness", {})
        maps |= {n for n, there in {
            "colour": "baseColorTexture" in p or "diffuseTexture" in specular, "normal": "normalTexture" in m,
            "roughness/metal": "metallicRoughnessTexture" in p or "specularGlossinessTexture" in specular,
            "occlusion": "occlusionTexture" in m, "emission": "emissiveTexture" in m}.items() if there}
    sizes = []
    for i in g.get("images", []):
        uri = i.get("uri")
        f = (gltf.parent / urllib.parse.unquote(uri)).resolve() if uri and not uri.startswith("data:") else None
        if f and f.is_relative_to(gltf.parent.resolve()) and f.is_file():
            sizes.append(max(image_size(f)))
    skinned = sum(1 for n in g.get("nodes", []) if "skin" in n)
    return {"joints": len({j for s in g.get("skins", []) for j in s["joints"]}), "skinned_meshes": skinned,
            "animations": [x.get("name", "unnamed") for x in g.get("animations", [])],
            "morph_targets": sum(len(p.get("targets", [])) for m in g.get("meshes", []) for p in m["primitives"][:1]),
            "textures": len(sizes), "largest_texture": max(sizes, default=0), "maps": sorted(maps)}


def get(a):
    if not re.fullmatch(r"[a-z0-9-]+", a.name):
        sys.exit("name: lowercase letters, digits and dashes only")
    uid = a.model
    if uid.isdigit() and len(uid) < 4:
        last = LIB / "search" / "last.json"
        uids = json.loads(last.read_text()) if last.exists() else []
        if not 1 <= int(uid) <= len(uids):
            sys.exit(f"no result {uid} in the last search")
        uid = uids[int(uid) - 1]
    if not re.fullmatch(r"[0-9a-f]{32}", uid):
        sys.exit("model: a number from the last search, or a 32-character Sketchfab uid")
    dest = LIB / a.name
    if dest.exists():
        sys.exit(f"{dest} already exists: pick another name")
    m = api(f"models/{uid}")
    licence = LICENCES.get((m.get("license") or {}).get("label"))
    if not licence:
        sys.exit(f"licence {(m.get('license') or {}).get('label')!r} is not cleared for commercial use: not downloaded")
    g = api(f"models/{uid}/download").get("gltf")
    if not g:
        sys.exit("Sketchfab offers no glTF for this model")
    if g["size"] > MAX_BYTES:
        sys.exit(f"{g['size'] / 1e9:.1f} GB is over the {MAX_BYTES / 1e9:.1f} GB limit")
    LIB.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LIB) as t:
        z, x = Path(t, "m.zip"), Path(t, "x")
        with fetch(g["url"]) as r, open(z, "wb") as f:
            shutil.copyfileobj(r, f)
        with zipfile.ZipFile(z) as f:
            if sum(i.file_size for i in f.infolist()) > 4 * MAX_BYTES:
                sys.exit("the archive unpacks to an unreasonable size: not used")
            f.extractall(x)
        gltf = next(x.rglob("*.gltf"), None)
        if not gltf:
            sys.exit("no .gltf inside the download")
        info = inspect(gltf)
        if not a.any and not (info["joints"] and info["skinned_meshes"]):
            sys.exit(f"not kept: labelled rigged, but the file has {info['joints']} joints and {info['skinned_meshes']} skinned meshes")
        info = {"title": m["name"], "author": m["user"]["displayName"], "page": f"https://sketchfab.com/models/{uid}", "licence": licence,
                "uid": uid, "faces": m["faceCount"], "file": str(gltf.relative_to(x)), **info}
        Path(x, "model.json").write_text(json.dumps(info, indent=2, ensure_ascii=False))
        shutil.move(x, dest)
    print(f"{dest / info['file']}\n  {info['title']} by {info['author']} | {licence}\n  {info['faces']:,} faces | {info['joints']} joints | "
          f"{len(info['animations'])} animations | {info['morph_targets']} face/shape morphs | {info['textures']} textures up to "
          f"{info['largest_texture']}px | maps: {', '.join(info['maps']) or 'none'}")


def credits(_):
    for f in sorted(LIB.glob("*/model.json")):
        i = json.loads(f.read_text())
        if i["licence"].startswith("CC BY"):
            print(f'"{i["title"]}" by {i["author"]}, {i["page"]}, {i["licence"]} (https://creativecommons.org/licenses/by/4.0/), modified')


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(required=True)
s = sub.add_parser("search"); s.set_defaults(run=search)
s.add_argument("query"); s.add_argument("--any", action="store_true")
s.add_argument("--min-tex", type=int, default=2048); s.add_argument("--min-faces", type=int, default=10_000)
s.add_argument("--count", type=int, default=12)
s = sub.add_parser("get"); s.set_defaults(run=get)
s.add_argument("model"); s.add_argument("name"); s.add_argument("--any", action="store_true")
sub.add_parser("credits").set_defaults(run=credits)
if __name__ == "__main__":
    a = p.parse_args()
    a.run(a)
