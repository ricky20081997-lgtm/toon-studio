"""Check a downloaded model in real Blender: does it import, does the rig move the mesh, how does it look in Cycles.

  blender -b --python-exit-code 1 --python tools/model_preview.py -- library/<name> out.png [--samples 48] [--size 540x720] [--turn 35]
  With --frames 150, out is a folder: a 30 fps clip as numbered PNGs, playing the model's own animation while the
  camera circles slowly. Run it again after a stop and it carries on from the first missing frame.
  --gpu renders on the graphics card, and stops if there is none.
"""
import argparse, json, math, sys, time
from pathlib import Path
import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument("model", type=Path); p.add_argument("out", type=Path)
p.add_argument("--samples", type=int, default=48); p.add_argument("--size", default="540x720")
p.add_argument("--turn", type=float, default=35); p.add_argument("--threads", type=int, default=0)
p.add_argument("--frames", type=int, default=0); p.add_argument("--gpu", action="store_true")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30  # before the import, which converts key times to frames
info = json.loads((a.model / "model.json").read_text())
bpy.ops.import_scene.gltf(filepath=str((a.model / info["file"]).resolve()))
shapes = {b.custom_shape for o in scene.objects if o.type == "ARMATURE" for b in o.pose.bones if b.custom_shape}
meshes = [o for o in scene.objects if o.type == "MESH" and o not in shapes and not o.hide_render]
rigs = [o for o in scene.objects if o.type == "ARMATURE"]


def points():
    """World positions of up to 400 vertices a mesh, after the rig has deformed them."""
    bpy.context.view_layer.update()
    dg, out = bpy.context.evaluated_depsgraph_get(), []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        out += [e.matrix_world @ me.vertices[i].co for i in range(0, n, max(1, n // 400))]
        e.to_mesh_clear()
    return out


def bounds(pts):
    return Vector(map(min, zip(*pts))), Vector(map(max, zip(*pts)))


# Does the rig work? Play its own animation, or turn each of its first bones that carry skin.
rest = points(); lo, hi = bounds(rest); size = (hi - lo).length
moved, seen = 0.0, []
ends = [int(x) for x in (min((k.frame_range[0] for k in bpy.data.actions), default=1), max((k.frame_range[1] for k in bpy.data.actions), default=1))]
if ends[1] > ends[0]:
    for f in {ends[0] + (ends[1] - ends[0]) * i // 4 for i in range(5)}:
        scene.frame_set(f)
        now = points(); seen += now
        moved = max(moved, max((x - y).length for x, y in zip(now, rest)))
    scene.frame_set((ends[0] + ends[1]) // 2)
if moved < 0.001 * size:
    skinned = {g.name for o in meshes for g in o.vertex_groups}
    for bone in [b for r in rigs for b in r.pose.bones if b.name in skinned][:40]:
        old = bone.matrix_basis.copy()
        bone.rotation_mode = "XYZ"; bone.rotation_euler.x += 0.6
        moved = max(moved, max((x - y).length for x, y in zip(points(), rest)))
        bone.matrix_basis = old
lo, hi = bounds(seen if a.frames and seen else points()); mid = (lo + hi) / 2; r = (hi - lo).length / 2
works = moved > 0.001 * size
print(f"RIG {'OK' if works else 'FAILED'}: {len(rigs)} rigs, {sum(len(x.pose.bones) for x in rigs)} bones, mesh moved {100 * moved / size:.1f}% of its size")


def light(name, at, power, scale, colour):
    d = bpy.data.lights.new(name, "AREA"); d.energy = power * r * r; d.size = scale * r; d.color = colour
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o)
    o.location = mid + Vector(at) * r; o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()


for o in [o for o in scene.objects if o.type in ("LIGHT", "CAMERA")]:
    bpy.data.objects.remove(o)
light("key", (-2, -2.5, 2.2), 260, 1.4, (1, .94, .86)); light("fill", (2.6, -2, .8), 70, 2.4, (.85, .92, 1)); light("rim", (1.2, 2.6, 2.2), 300, 1, (1, 1, 1))
bpy.ops.mesh.primitive_plane_add(size=2000 * r, location=(mid.x, mid.y, lo.z))
floor = bpy.data.materials.new("floor"); floor.use_nodes = True
floor.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.16, .17, .19, 1)
floor.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .55
bpy.context.object.data.materials.append(floor)
scene.world = bpy.data.worlds.new("w"); scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.05, .055, .065, 1)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam
w, h = map(int, a.size.split("x")); cam.data.lens = 70
half = 18 / 70
hx, hy = (half, half * h / w) if w >= h else (half * w / h, half)
corners = [Vector((x, y, z)) - mid for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def aim(turn):
    """Direction and rotation of the camera at this angle, and the closest distance that keeps every corner in frame."""
    t = math.radians(turn); d = Vector((math.sin(t), -math.cos(t), .22)).normalized()
    rot = (-d).to_track_quat("-Z", "Y"); m = rot.to_matrix(); right, up = m @ Vector((1, 0, 0)), m @ Vector((0, 1, 0))
    return d, rot.to_euler(), 1.08 * max(c.dot(d) + max(abs(c.dot(right)) / hx, abs(c.dot(up)) / hy) for c in corners)


SWING = 50 if a.frames else 0  # degrees the camera travels during a clip
dist = max(aim(a.turn + SWING * (i / 8 - .5))[2] for i in range(9))
cam.data.clip_end = 3000 * dist; cam.data.clip_start = dist / 1000


def place(turn):
    d, cam.rotation_euler, _ = aim(turn)
    cam.location = mid + d * dist


scene.render.engine = "CYCLES"; scene.cycles.samples = a.samples; scene.cycles.use_denoising = True
if a.threads:
    scene.render.threads_mode = "FIXED"; scene.render.threads = a.threads
scene.view_settings.view_transform = "AgX"
scene.render.resolution_x, scene.render.resolution_y = w, h
if a.gpu:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        cards = [d for d in prefs.devices if d.type == kind]
        if cards:
            for d in prefs.devices:
                d.use = d.type == kind
            break
    else:
        sys.exit("no GPU: in Colab choose Runtime > Change runtime type > a GPU")
    scene.cycles.device = "GPU"; print(f"GPU: {cards[0].name} ({kind})")
scene.render.use_persistent_data = True


def shoot(path):
    """Render to a temporary name first, so an interrupted frame never looks finished."""
    part = path.with_name("part-" + path.name); scene.render.filepath = str(part.resolve())
    bpy.ops.render.render(write_still=True); part.replace(path)


if a.frames:
    a.out.mkdir(parents=True, exist_ok=True); start = time.time(); done = 0
    todo = [i for i in range(a.frames) if not (a.out / f"{i:04}.png").exists()]
    for i in todo:
        scene.frame_set(ends[0] + i % max(1, ends[1] - ends[0]))
        place(a.turn + SWING * (i / max(1, a.frames - 1) - .5))
        shoot(a.out / f"{i:04}.png"); done += 1
        print(f"FRAME {i + 1}/{a.frames}: {(time.time() - start) / done:.1f} s a frame, {(time.time() - start) / done * (len(todo) - done) / 60:.0f} min left", flush=True)
else:
    place(a.turn); shoot(a.out)
if not works and info["joints"]:
    sys.exit("the rig does not move the mesh")
