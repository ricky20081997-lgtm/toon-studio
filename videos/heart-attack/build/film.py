"""The whole heart attack film, timed to voice/narration.mp3 (60.84 s, 1825 frames at 30 fps).

  python film.py out/ [--frames 0-1824] [--step 1] [--w 1080] [--samples 128] [--gpu] [--threads 0] [--part 1/1]

Every frame is posed from its time, so any frame can be rendered alone, and frames already in out/ are skipped.
--part 1/2 and --part 2/2 split the work between two runs."""
import argparse, json, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import *                # loads bpy first, which provides mathutils
import numpy as np
from mathutils import noise

FPS, LAST = 30, 1824
MARK = {}                           # places the labels point at, updated with every pose
END = (LAST + 1) / FPS
STEP = 0.0413                       # metres walked per clip frame, measured from the planted foot


# ---------- people ----------
def nathan():
    root, meshes, arm = person("man-walking", 0)
    r = Rig(arm)
    r.bake(67)
    r.play(0)
    hair(r, meshes)
    return root, meshes, r


def eric():
    root, meshes, arm = person("man-eric")
    r = Rig(arm)
    r.freeze()
    skin_material(meshes)
    hair(r, meshes, seed=2)
    r.rest = r.snap()
    return root, meshes, r


def move(root, r, bone, to):
    """Shift the whole person so that `bone` lands on `to` (None keeps an axis)."""
    p = r.pos(bone)
    root.location += V([0 if g is None else g - q for g, q in zip(to, p)])
    upd()


def clutch(r, t, lean=27, left=True, right=True):
    """Bent over in pain, right hand gripping the shirt over the heart, left arm rigid. Works for any person facing -Y."""
    shake = lambda k: 0.7 * noise.noise(V((t * 9, k, 0)))
    breath = 1.6 * math.sin(t * 5.2)
    for n, d in (("spine_01", 0.36), ("spine_02", 0.34), ("spine_03", 0.30)):
        r.rot(n, (1, 0, 0), lean * d + breath * 0.3)
    r.rot("neck", (1, 0, 0), 8 + shake(1))
    r.rot("head", (1, 0, 0), -4 + shake(2))
    r.rot("head", (0, 1, 0), 9 + shake(3))
    q = Quaternion((1, 0, 0), math.radians(lean))
    c = r.pos("spine_03")
    at = lambda x, y, z: c + q @ V((x, y, z))
    r.rot("shoulder_r", (0, 1, 0), 10)
    r.rot("shoulder_l", (0, 1, 0), -10)
    if right:
        r.limb("upperarm_r", "lowerarm_r", "hand_r", at(-0.035, -0.128, -0.015 + 0.002 * shake(4)), at(-0.45, -0.10, -0.50))
        r.hand("r", q @ V((0.95, 0.05, 0.30)), q @ V((0.12, 1, 0.05)))
        r.curl("r", (14, 30, 22))
    if left:
        r.limb("upperarm_l", "lowerarm_l", "hand_l", at(0.27, -0.17, -0.36) + V((0, 0, 0.003 * shake(5))), at(0.7, 0.45, -0.3))
        r.hand("l", (-0.15, -0.55, -0.82), (-0.95, 0.1, 0.1))
        r.curl("l", (62, 80, 55))
    pain(r, Quaternion((1, 0, 0), math.radians(lean + 4)))


def kneel(r, hip_z, feet, amount):
    """Fold the legs so the knees reach the ground. feet = {side: planted standing foot position}."""
    for s, k in (("l", 1), ("r", -1)):
        h = r.pos(f"upperleg_{s}")
        knee_down = V((h.x + k * 0.05, h.y + 0.33, 0.085))
        t = V(feet[s]).lerp(knee_down, amount)
        r.limb(f"upperleg_{s}", f"lowerleg_{s}", f"foot_{s}", t, h + V((k * 0.12, -1.0, -0.55)))
        f = r.pos(f"foot_{s}")
        r.aim(f"foot_{s}", f"ball_{s}", f + V((0, -0.8, -0.55)).lerp(V((0, 0.75, -0.62)), amount))


def rescuer(root, r, lean, knees, turn=0.0):
    """Kneeling upright, or leaning by `lean` degrees, with the knees centred on `knees`."""
    r.put(r.rest)
    for n, d in (("spine_01", 0.28), ("spine_02", 0.26), ("spine_03", 0.2), ("hip", 0.26)):
        r.rot(n, (1, 0, 0), lean * d)
    r.rot("neck", (1, 0, 0), 4 - lean * 0.12)
    for s, k in (("l", 1), ("r", -1)):
        r.shift(f"mouth_{s}", (-k * 0.004, 0, -0.009))
        r.shift(f"eyebrow_{s}", (-k * 0.004, 0, -0.005))
        h = r.pos(f"upperleg_{s}")
        L = (r.pos(f"lowerleg_{s}") - h).length
        r.aim(f"upperleg_{s}", f"lowerleg_{s}", h + V((k * 0.10, -0.10 - lean * 0.005, -0.95)) * L)
        n = r.pos(f"lowerleg_{s}")
        r.aim(f"lowerleg_{s}", f"foot_{s}", n + V((-k * 0.05, 1, -0.02)))
        f = r.pos(f"foot_{s}")
        r.aim(f"foot_{s}", f"ball_{s}", f + V((0, 0.8, -0.6)))
        # arms relaxed
        u = r.pos(f"upperarm_{s}")
        r.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", u + V((k * 0.08, -0.22, -0.40)), u + V((k * 0.5, 0.5, -0.5)))
        r.hand(s, (0, -0.6, -0.8), (-k, 0, 0))
        r.curl(s, (18, 25, 15))
    m = (r.pos("lowerleg_l") + r.pos("lowerleg_r")) / 2
    root.location += V((knees[0] - m.x, knees[1] - m.y, 0.065 - m.z))
    upd()


def phone():
    case = M("PhoneCase")
    case.bsdf(Base_Color=(0.012, 0.013, 0.016), Roughness=0.35)
    glass = M("PhoneGlass")
    glass.bsdf(Base_Color=(0.004, 0.004, 0.006), Roughness=0.05, Coat_Weight=1.0)
    e = bpy.data.objects.new("Phone", None)
    bpy.context.scene.collection.objects.link(e)
    parts = [box("Case", (-0.036, -0.074, -0.0042), (0.036, 0.074, 0.0036), case.m, 0.0035), box("Glass", (-0.0335, -0.0715, 0.0034), (0.0335, 0.0715, 0.0044), glass.m, 0.0009),
             box("Lens", (0.008, 0.044, -0.0062), (0.031, 0.069, -0.004), glass.m, 0.001)]
    for p in parts:
        p.parent = e
    return e


def on_phone(r, s, ph):
    """Hold the phone to the ear on side s; the phone follows the head."""
    k = 1 if s == "l" else -1
    eye = (r.pos("eye_l") + r.pos("eye_r")) / 2
    up = (r.pos("head_end") - r.pos("head")).normalized()
    side = (r.pos("eye_l") - r.pos("eye_r")).normalized() * k
    fwd = up.cross(side) * -k if up.cross(side).dot(eye - r.pos("head")) * -k > 0 else up.cross(side) * k
    ear = eye - fwd * 0.078 + side * 0.086 - up * 0.016
    along = (up * 0.90 - fwd * 0.42).normalized()                 # from the mouth end to the ear end
    out = (side + fwd * 0.18).normalized()
    out = (out - along * out.dot(along)).normalized()
    mid = ear - along * 0.042 + out * 0.006
    ph.rotation_mode = "QUATERNION"
    ph.rotation_quaternion = Matrix((along.cross(-out), along, -out)).transposed().to_quaternion()
    ph.location = mid
    wrist = mid - along * 0.085 + out * 0.040 - fwd * 0.012
    r.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", wrist, r.pos(f"upperarm_{s}") + side * 0.35 + V((0, -0.35, -0.8)))
    r.hand(s, along * 0.95 + fwd * 0.25, -out)
    r.curl(s, (16, 30, 22))


# ---------- shots ----------
def chest_window(r):
    """Ribs, lungs and a beating heart inside the walking man, with a round opening that can grow."""
    r.play(20)
    c = r.pos("spine_03")
    g = bpy.data.objects.new("ChestGroup", None)
    bpy.context.scene.collection.objects.link(g)
    e = bpy.data.objects.new("Open", None)
    hole = bpy.data.objects.new("Hole", None)
    for o in (e, hole):
        bpy.context.scene.collection.objects.link(o)
    e.location, e.scale = (c.x + 0.012, c.y - 0.10, 1.32), (0.165, 0.2, 0.195)
    hole.location, hole.scale = (c.x + 0.012, c.y - 0.13, 1.30), (0.078, 0.13, 0.098)
    rb, _ = ribs(cut=hole)
    rb.location += V((c.x, c.y - 0.03, 0))
    piv, _ = heart(0.50)
    piv.location = (c.x + 0.012, c.y - 0.05, 1.30)
    lung = flesh("Lung", (0.42, 0.16, 0.15), (0.66, 0.34, 0.31), 0.45, 1, 0.5)
    parts = [blob("Lung", (c.x + s * 0.094, c.y + 0.012, 1.325), (0.042, 0.058, 0.125), lung, s, 0.004) for s in (-1, 1)]
    dark = flesh("Dark", (0.05, 0.008, 0.007), (0.13, 0.02, 0.016), 0.5, 1, 0.5, 0.2, 0)
    parts.append(blob("Back", (c.x, c.y + 0.045, 1.31), (0.135, 0.04, 0.19), dark, 4, 0.004))
    for o in [e, hole, rb, piv] + parts:
        o.parent = g
    # Nothing inside may show beyond the opening, or a rib could poke out through the shirt.
    b = M.__new__(M)
    b.m = next(m for m in bpy.data.materials if m.name.startswith("Bone") and m.node_tree and m.node_tree.nodes.get("Principled BSDF") and m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].links)
    b.t, b.p = b.m.node_tree, b.m.node_tree.nodes["Principled BSDF"]
    d = b.n("ShaderNodeVectorMath", {0: b.n("ShaderNodeTexCoord", object=e).outputs["Object"]}, operation="LENGTH").outputs["Value"]
    b.bsdf(Alpha=b.math("MULTIPLY", b.p.inputs["Alpha"].links[0].from_socket, b.math("LESS_THAN", d, 0.94)))
    ref = (r.a.matrix_world @ r.b["spine_03"].matrix).inverted()

    def update(k):
        g.matrix_world = r.a.matrix_world @ r.b["spine_03"].matrix @ ref
        e.scale = V((0.165, 0.2, 0.195)) * max(k, 0.001)
        hole.scale = V((0.078, 0.13, 0.098)) * max(k, 0.001)      # the gap in the ribs widens with it
    return e, g, update


def ancestors(o):
    out = []
    while o.parent:
        o = o.parent
        out.append(o)
    return out


def beat(t, rate=1.25, strength=1.0):
    """Drive the heart model: one squeeze and a rest per beat."""
    p = (t * rate) % 1
    f = 20 * min(p / 0.62, 1)
    f = f * strength if f < 10 else 20 - (20 - f) * strength
    bpy.context.scene.frame_set(int(f), subframe=f % 1)


def key_light(at, watts=18):
    l = area((0, 0, 0), (0, 0, 1), 0.6, watts, (1, 0.94, 0.88))

    def follow(p, off=(-0.8, -1.3, 0.55)):
        l.location = V(p) + V(off)
        upd()
        look(l, p)
    return follow


def walk(opening=True):
    def build():
        street()
        root, meshes, r = nathan()
        if opening:
            e, g, window = chest_window(r)
            skin_material(meshes, e)
            inside = [o for o in bpy.data.objects if g in ancestors(o)]
        else:
            skin_material(meshes)
        light = key_light(None, 20)
        cam = camera((0, -2, 1.3), (0, 0, 1.2), 45, 2.0)

        def update(t):
            tt = t if opening else t - END                       # the last shot runs into the first, so the video loops
            beat(t)
            root.location.y = 12 - tt * FPS * STEP
            r.step(PHASE + tt * FPS)
            if opening:
                k = ss(tt, 1.75, 2.75)
                window(k)
                for o in inside:
                    o.hide_render = k <= 0 or o.name.startswith(HIDDEN)
            c = V((0.0, root.location.y - 0.03, 0))
            light(c + V((0, 0, 1.35)))
            d = 2.75 - 0.75 * ss(tt, 0.2, 3.2)
            aim_camera(cam, c + V((-0.25, -d, 1.30)) + sway(t, 0.02), c + V((0, 0, 1.23)) + sway(t, 0.012, 2), focus=c + V((0, -0.12, 1.4)))
        return update
    return build


HIDDEN = ("Object_245", "Object_248", "Object_251", "Object_254", "Object_257", "Object_260")   # skeleton limbs, skull, pelvis
STOP = 8.35
Y0 = 12 - 5.30 * FPS * STEP


def stride(t):
    """Clip frames walked since 5.30 s, slowing to a halt at STOP without sliding feet."""
    a = 7.35
    d = min(t, a) - 5.30
    if t > a:
        x = min((t - a) / (STOP - a), 1)
        d += (STOP - a) * (x - x * x / 2)
    return d * FPS


STAND_Y = Y0 - stride(99) * STEP
PHASE = 40.5 - 5.30 * FPS - stride(99)      # he comes to rest at clip frame 40.5, with both feet on the ground


def grab(pain_path=False):
    def build():
        street()
        root, meshes, r = nathan()
        skin_material(meshes, wet=0.55)
        light = key_light(None, 17)
        cam = camera((0, -2, 1.3), (0, 0, 1.2), 56, 2.2)

        def update(t):
            s = stride(t)
            root.location.y = Y0 - s * STEP
            r.step(PHASE + 5.30 * FPS + s)
            r.blend(ss(t, 7.55, 8.45), lambda: clutch(r, t))
            f = r.pos("head")
            light(f)
            if not pain_path:
                # From the walk's framing into a tight three-quarter close-up.
                k = ss(t, 6.6, 8.9)
                loc = V((-0.25, root.location.y - 2.1, 1.30)).lerp(f + V((-0.40, -1.12, -0.20)), k)
                at = V((0, root.location.y, 1.25)).lerp(f + V((0.02, 0.03, -0.17)), k)
                aim_camera(cam, loc + sway(t, 0.014), at + sway(t, 0.012, 2), focus=f + V((0, -0.08, 0)), lens=45 + 11 * k)
            else:
                # Follow the pain: shoulder, down the left arm to the fist, then up to the jaw.
                sh, el, ha = r.pos("upperarm_l"), r.pos("lowerarm_l"), r.pos("middle_01_l")
                jaw = r.pos("jaw").lerp((r.pos("mouth_l") + r.pos("mouth_r")) / 2, 0.75)
                p = path(t, (10.04, sh), (10.9, el), (11.75, ha), (12.05, ha), (12.95, jaw + V((0, 0, 0.012))), (13.96, jaw + V((0, 0, 0.012))))
                off = path(t, (10.04, (0.26, -0.72, 0.10)), (11.9, (0.24, -0.60, 0.06)), (12.95, (0.20, -0.50, -0.05)), (13.96, (0.17, -0.44, -0.05)))
                aim_camera(cam, p + off + sway(t, 0.008), p, lens=50)
        return update
    return build


def push_in():
    """13.96: the camera drives at his chest, and it opens."""
    street()
    root, meshes, r = nathan()
    e, g, window = chest_window(r)
    skin_material(meshes, e, 0.55)
    inside = [o for o in bpy.data.objects if g in ancestors(o)]
    light = key_light(None, 20)
    cam = camera((0, -2, 1.3), (0, 0, 1.2), 50, 2.0)
    y = STAND_Y

    def update(t):
        beat(t, 1.8)
        root.location.y = y
        r.step(PHASE + 5.30 * FPS + stride(99))
        clutch(r, t, 13, right=False)                              # still bent in pain; his hand has dropped to clear the view
        k = ss(t, 13.98, 14.75)
        window(k * 1.12)
        for o in inside:
            o.hide_render = k <= 0 or o.name.startswith(HIDDEN)
        c = e.matrix_world.translation
        light(c, (-0.45, -1.1, 0.5))
        x = ss(t, 13.9, 15.4) ** 1.5
        aim_camera(cam, (c + V((-0.22, -1.15, 0.03))).lerp(c + V((-0.02, -0.27, -0.01)), x) + sway(t, 0.006), c + V((0.004, 0, -0.012 * x)), focus=c + V((0, -0.02, -0.02)))
    return update


def heart_shot(kind):
    def build():
        flat_world((0.02, 0.006, 0.005), 0.6)
        piv, hm = heart(1.0, dead=0.0)
        lung = flesh("Lung", (0.33, 0.10, 0.09), (0.56, 0.24, 0.21), 0.4, 0.22, 0.22)
        lungs = [blob("LungR", (-0.262, 0.05, 0.05), (0.13, 0.17, 0.36), lung, 1, 0.012, 7), blob("LungL", (0.222, 0.075, 0.10), (0.13, 0.17, 0.35), lung, 2, 0.012, 7)]
        dia = flesh("Diaphragm", (0.20, 0.03, 0.025), (0.42, 0.09, 0.07), 0.4, 0.5, 0.6)
        dm = blob("Diaphragm", (0, 0.05, -0.36), (0.42, 0.34, 0.20), dia, 3, 0.03, 7)
        shell = flesh("Shell", (0.06, 0.008, 0.007), (0.13, 0.018, 0.015), 0.62, 0.3, 0.35, 0.05, 0)
        blob("Shell", (0, 0.45, 0.0), (0.62, 0.22, 0.8), shell, 5, 0.02, 7)
        area((-0.45, -0.8, 0.65), (0, 0, 0), 0.35, 22, (1, 0.9, 0.82))
        area((0.65, -0.25, 0.25), (0.05, 0, -0.02), 0.2, 9, (1, 0.62, 0.5))
        area((0.0, -0.75, -0.5), (0, 0, -0.05), 0.4, 3.5, (0.75, 0.85, 1))
        cam = camera((0.13, -0.98, 0.06), (0.012, 0, -0.018), 82, 5.6)
        ctl = [n.outputs[0] for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.name.startswith("Dead")]
        L0 = [o.scale.copy() for o in lungs]
        stream = Coronaries(hm)
        lamps = [(o, o.data.energy) for o in bpy.data.objects if o.type == "LIGHT"]
        spot = stream.nearest((0.0625, -0.083, 0.030))             # the front artery, clear of the vein beside it
        block = stream.nearest((0.0613, -0.067, 0.0574))           # where the clot forms

        def update(t):
            br = 1 + 0.012 * math.sin(t * 2.2)
            for o, s in zip(lungs, L0):
                o.scale = s * br
            dm.location.z = -0.36 - 0.006 * math.sin(t * 2.2)
            a = V((0.13, -0.98, 0.06))
            b = V((0.012, 0, -0.018))
            moved, near = 0.030 * t + 0.0028 * math.sin(2 * math.pi * 1.8 * t), None      # it surges with each beat
            if kind == "feeds":                                    # onto the front artery, then into it
                beat(t, 1.8)
                dead = 0
                stream.flow(t, moved)
                x, y = ss(t, 15.3, 16.45), ss(t, 16.9, 17.75)      # close enough to see the cells, then on into the artery
                p = V(stream.C[spot]) * 0.6 + V((0.0625, -0.083, 0.030)) * 0.4
                loc, at = a.lerp(p + V((0.030, -0.150 + 0.045 * y, 0.022)), x), b.lerp(p, x)
                near = p
                for l, e in lamps:                                 # softer light up close, or the wet surface burns out
                    l.data.energy = e * (1 - 0.42 * x)
            elif kind == "dying":
                w = 1 - 0.55 * ss(t, 29, 32.5)
                beat(t, 1.8, w)
                dead = ss(t, 29.0, 32.6)
                an = 0.16 * ss(t, 28.8, 33.8)
                loc, at = Matrix.Rotation(an, 3, "Z") @ (a * (1.05 - 0.13 * ss(t, 28.8, 33.8))), b + V((0.01, 0, -0.005)) * ss(t, 28.8, 33.8)
            else:                                                  # stays dead at the core, recovers at the edge
                beat(t, 1.25, 0.7 + 0.3 * ss(t, 57.4, 59.0))
                dead = 1 - 0.42 * ss(t, 57.5, 59.0)
                an = 0.16 - 0.10 * ss(t, 55.1, 59.3)
                loc, at = Matrix.Rotation(an, 3, "Z") @ (a * (0.86 + 0.16 * ss(t, 55.1, 59.3))), b
            for c in ctl:
                c.default_value = dead
            if kind == "dying":                                    # nothing gets past the clot
                stream.flow(t, moved, block, 0.03 * 28.8 + 0.012 * ss(t, 28.4, 29.6))
            elif kind == "scar":
                stream.flow(t, moved)
            aim_camera(cam, loc + sway(t, 0.005), at + sway(t, 0.002, 3), focus=near or at + V((0.02, -0.08, 0)))
            MARK["artery"] = V(stream.C[spot])
            MARK["muscle"] = V((0.052, -0.098, -0.045))
        return update
    return build


# ---------- inside the artery ----------
def cell_mesh():
    """A red blood cell: a disc, dimpled on both sides, 1 unit across."""
    import bmesh
    prof = []
    for i in range(21):
        x = i / 20
        prof.append((x * 0.5, 0.5 * math.sqrt(max(1 - x * x, 0)) * (0.207 + 2.003 * x * x - 1.123 * x ** 4) * 0.62))
    pts = prof + [(x, -z) for x, z in reversed(prof[:-1])]
    n, vs, fs = 36, [], []
    for x, z in pts:
        vs += [(x * math.cos(2 * math.pi * k / n), x * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    for i in range(len(pts) - 1):
        fs += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    me = bpy.data.meshes.new("Cell")
    me.from_pydata(vs, [], fs)
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces:
        f.smooth = True
    b.to_mesh(me)
    b.free()
    return me


class Artery:
    """The vessel from inside. Plaque, tear, clot, blood flow and stent are all numbers that can change per frame."""
    YA, YB, NY, NT, PY = -3.0, 16.0, 380, 380, 5.6
    TOP = math.radians(72)                                         # the side of the wall still open

    def __init__(self):
        flat_world((0.05, 0.008, 0.006), 0.5)
        self.rnd = random.Random(4)
        th = np.linspace(0, 2 * math.pi, self.NT, endpoint=False)
        y = np.linspace(self.YA, self.YB, self.NY)
        self.th, self.y = np.meshgrid(th, y)
        T, Y = self.th, self.y
        wrap = lambda a: np.arctan2(np.sin(a), np.cos(a))
        lump, fold = np.empty(T.shape), np.empty(T.shape)
        for j in range(self.NY):
            for k in range(self.NT):
                p = V((math.cos(th[k]) * 1.4, math.sin(th[k]) * 1.4, y[j] * 0.9))
                lump[j, k] = noise.fractal(p * 1.3, 0.9, 2.0, 4)
                fold[j, k] = 0.022 * math.sin(th[k] * 17 + 1.5 * noise.noise(V((y[j] * 0.5, th[k], 0)))) + 0.05 * noise.noise(p * 0.8)
        zig = np.array([math.pi + self.TOP + 0.20 * math.sin(v * 3.1) + 0.12 * noise.noise(V((v * 4, 3, 1))) for v in y])[:, None]
        self.lump, self.fold = lump, fold
        self.side = np.exp(-((Y - self.PY) / 2.0) ** 4) * (0.5 - 0.5 * np.cos(np.abs(wrap(T - self.TOP)))) ** 0.8
        self.dc = np.abs(wrap(T - zig))
        self.cw = 0.27 * np.sqrt(np.maximum(1 - ((Y - self.PY + 1.75) / 1.25) ** 2, 0))
        self.mesh()
        self.clots()
        self.cells()
        self.fibrin()
        self.crumbs()
        self.stent()
        area((0.45, 0.9, 0.62), (-0.05, self.PY - 1.5, -0.1), 0.3, 34, (1, 0.93, 0.85))
        area((-0.6, 1.6, 0.35), (0, self.PY - 1, 0), 0.2, 9, (1, 0.72, 0.58))
        area((0.6, 2.6, -0.35), (0, self.PY - 1, 0.1), 0.2, 6, (1, 0.6, 0.45))
        self.cam = camera((0.1, 1.05, 0.22), (0, self.PY - 1, 0), 27, 0.35)

    def wall(self, plaque, tear, stent):
        q = self.side * plaque
        w = np.maximum(self.cw * tear, 1e-4)
        on = self.cw * tear > 0.02
        crack = np.where(on, np.maximum(0, 1 - self.dc / w), 0)
        lip = np.where(on, np.exp(-((self.dc - w) / 0.07) ** 2), 0) * tear
        r = 1 + self.fold * (1 - q) - q * (1.02 + 0.13 * self.lump) + np.minimum(crack * 2.2, 1) * 0.24 * tear - lip * 0.055
        if stent > 0:
            win = np.clip((2.75 - np.abs(self.y - self.PY + 0.2)) / 0.7, 0, 1)
            win = win * win * (3 - 2 * win)
            r = np.maximum(r, win * (stent + 0.03 + 0.02 * self.lump) + (1 - win) * r)
        return np.maximum(r, 0.04), q, np.minimum(crack * 2.5, 1)

    def mesh(self):
        K, N = self.NT, self.NY
        j, k = np.meshgrid(np.arange(N - 1), np.arange(K), indexing="ij")
        k2 = (k + 1) % K
        f = np.stack([j * K + k, j * K + k2, (j + 1) * K + k2, (j + 1) * K + k], -1).reshape(-1, 4)
        me = bpy.data.meshes.new("Artery")
        me.from_pydata(np.zeros((N * K, 3)).tolist(), [], f.tolist())
        me.polygons.foreach_set("use_smooth", [True] * len(f))
        for n in ("plaque", "crack"):
            me.attributes.new(n, "FLOAT", "POINT")
        o = bpy.data.objects.new("Artery", me)
        bpy.context.scene.collection.objects.link(o)
        self.me = me
        m = M("ArteryWall")
        v = m.coords("Object")
        at = lambda n: m.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]
        n1, n2 = m.noise(v, 2.2, 8, 0.62, 0.6), m.noise(v, 22, 8, 0.6)
        red = m.ramp(n1, (0.3, (0.36, 0.045, 0.035)), (0.7, (0.66, 0.19, 0.14)))
        fat = m.ramp(n1, (0.28, (0.62, 0.36, 0.12)), (0.5, (0.80, 0.58, 0.25)), (0.75, (0.90, 0.76, 0.46)))
        warp = m.n("ShaderNodeTexNoise", {"Vector": v, "Scale": 1.6, "Detail": 4}).outputs["Color"]
        vein = m.n("ShaderNodeTexVoronoi", {"Vector": m.n("ShaderNodeVectorMath", {0: v, 1: warp}, operation="ADD").outputs[0], "Scale": 1.5}, feature="DISTANCE_TO_EDGE").outputs[0]
        red = m.mix(m.ramp(vein, (0.0, 0.55), (0.035, 0.0)), red, (0.28, 0.01, 0.015))
        k = m.n("ShaderNodeMapRange", {"Value": m.math("ADD", at("plaque"), m.math("MULTIPLY", m.math("SUBTRACT", n1, 0.5), 0.5)), "From Min": 0.12, "From Max": 0.42}, interpolation_type="SMOOTHSTEP").outputs[0]
        col = m.mix(at("crack"), m.mix(k, red, fat), m.ramp(n2, (0.35, (0.20, 0.012, 0.01)), (0.62, (0.55, 0.12, 0.04)), (0.75, (0.85, 0.55, 0.2))))
        m.bsdf(Base_Color=col, Roughness=m.n("ShaderNodeMapRange", {"Value": n2, "To Min": 0.22, "To Max": 0.46}).outputs[0], Coat_Weight=0.5, Coat_Roughness=0.1,
               Subsurface_Weight=0.25, Subsurface_Radius=(1, .35, .15), Subsurface_Scale=0.12, Normal=m.bump(n2, 0.35, 0.03, m.bump(n1, 0.3, 0.08)))
        me.materials.append(m.m)

    def clots(self):
        g = M("Clot")
        v = g.coords("Object")
        n1, n2 = g.noise(v, 3.5, 8, 0.65, 0.8), g.noise(v, 26, 8, 0.65)
        g.bsdf(Base_Color=g.ramp(n1, (0.3, (0.07, 0.004, 0.006)), (0.6, (0.24, 0.012, 0.012)), (0.78, (0.42, 0.07, 0.05))), Roughness=0.26, Coat_Weight=0.6, Coat_Roughness=0.08,
               Subsurface_Weight=0.2, Subsurface_Radius=(1, .15, .1), Subsurface_Scale=0.08, Normal=g.bump(n2, 0.5, 0.04, g.bump(n1, 0.5, 0.12)))
        self.gap = gap = V((math.cos(self.TOP) * 0.55, 0, math.sin(self.TOP) * 0.55))
        self.clot = [(blob("Clot", (0, 0, 0), (0.80, 1.0, 0.66), g.m, 3, 0.35, 7), V((gap.x, self.PY - 0.75, gap.z))),
                     (blob("Clot", (0, 0, 0), (0.40, 0.62, 0.34), g.m, 9, 0.25, 6), V((gap.x * 0.1 - 0.12, self.PY - 1.45, gap.z * 0.1 - 0.02)))]
        self.seed_at = V((math.cos(self.TOP + math.pi) * 0.25, self.PY - 1.6, math.sin(self.TOP + math.pi) * 0.25))

    def cells(self):
        cm = M("RedCell")
        oi = cm.n("ShaderNodeObjectInfo").outputs["Random"]
        cm.bsdf(Base_Color=cm.ramp(oi, (0.0, (0.30, 0.008, 0.008)), (1.0, (0.52, 0.03, 0.022))), Roughness=0.34, Coat_Weight=0.25, Coat_Roughness=0.2, Subsurface_Weight=0.35,
                Subsurface_Radius=(1, .2, .1), Subsurface_Scale=0.06, Normal=cm.bump(cm.noise(cm.coords("Object"), 9, 5), 0.18, 0.02))
        me = cell_mesh()
        me.materials.append(cm.m)
        n, R = 150, np.random.default_rng(11)
        self.L = 12.5
        self.c0 = np.stack([R.permutation(n) / n * self.L, R.uniform(0, 2 * math.pi, n), np.sqrt(R.uniform(0.02, 1, n)), R.uniform(0.21, 0.25, n), R.random(n) ** 0.8 * 2.6], 1)
        self.spin = R.uniform(-1.1, 1.1, (n, 3))
        self.rot0 = R.uniform(0, 6.28, (n, 3))
        self.co = []
        for i in range(n):
            o = bpy.data.objects.new("Cell", me)
            bpy.context.scene.collection.objects.link(o)
            o.scale = (self.c0[i, 3],) * 3
            self.co.append(o)

    def fibrin(self):
        rnd, gap = self.rnd, self.gap
        fm = M("Fibrin")
        fm.bsdf(Base_Color=(0.80, 0.62, 0.48), Roughness=0.35, Subsurface_Weight=0.3, Subsurface_Scale=0.03, Coat_Weight=0.3)
        r, _, _ = self.wall(1, 1, 0)
        cu = bpy.data.curves.new("Fibrin", "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 0.0058, 2
        for i in range(170):
            y = self.PY - 1.55 + rnd.gauss(0, 0.32)
            p0 = V((gap.x * 0.75 + rnd.gauss(0, 0.33), y - 0.25, gap.z * 0.6 + rnd.gauss(0, 0.31)))
            dr = V((rnd.gauss(0, 1), rnd.gauss(0, 0.45), rnd.gauss(0, 1))).normalized()
            L, pts, over = rnd.uniform(0.35, 1.0), [], 1.0
            for j in range(28):
                q = p0 + dr * L * (j / 27 - 0.5)
                q += V((noise.noise(q * 2.5 + V((i, 0, 0))), noise.noise(q * 2.5 + V((0, i, 0))), noise.noise(q * 2.5 + V((0, 0, i))))) * 0.13
                pts.append(q)
            c = V((gap.x * 0.7, 0, gap.z * 0.7))                   # pull a strand in whole, so it never kinks at the wall
            for _ in range(12):
                if all(math.hypot(q.x, q.z) < self.radius(r, q) - 0.012 for q in pts):
                    break
                pts = [V((c.x + (q.x - c.x) * 0.9, q.y, c.z + (q.z - c.z) * 0.9)) for q in pts]
            sp = cu.splines.new("POLY")
            sp.points.add(27)
            for j, (pt, q) in enumerate(zip(sp.points, pts)):
                pt.co, pt.radius = (*q, 1), 0.5 + 0.9 * abs(math.sin(i)) * (1 - abs(2 * j / 27 - 1))
        self.fib = bpy.data.objects.new("Fibrin", cu)
        bpy.context.scene.collection.objects.link(self.fib)
        cu.materials.append(fm.m)

    def crumbs(self):
        m = M("Crumb")
        m.bsdf(Base_Color=m.ramp(m.noise(m.coords("Object"), 5, 6), (0.3, (0.60, 0.32, 0.10)), (0.7, (0.90, 0.72, 0.40))), Roughness=0.35, Coat_Weight=0.4, Subsurface_Weight=0.3, Subsurface_Scale=0.03)
        self.cr = []
        for i in range(26):
            s = self.rnd.uniform(0.018, 0.055)
            o = blob("Crumb", (0, 0, 0), (s, s * 0.8, s * 0.7), m.m, i, s * 0.7, 3)
            d = V((self.rnd.gauss(0, 0.30), self.rnd.uniform(-0.15, 1.0), self.rnd.gauss(0, 0.30)))
            self.cr.append((o, d, self.rnd.uniform(-0.9, 0.9), self.rnd.uniform(0, 0.35)))

    def stent(self):
        m = M("Steel")
        m.bsdf(Base_Color=(0.72, 0.74, 0.77), Metallic=1.0, Roughness=0.16)
        cu = bpy.data.curves.new("Stent", "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 0.017, 3
        self.st_pts = []
        rings, n, pk = 11, 97, 9
        for i in range(rings):
            sp = cu.splines.new("POLY")
            sp.points.add(n - 1)
            self.st_pts.append([(2 * math.pi * k / (n - 1), -1.9 + 3.8 * i / (rings - 1) + 0.135 * math.sin(pk * 2 * math.pi * k / (n - 1) + (math.pi if i % 2 else 0))) for k in range(n)])
        for i in range(rings - 1):
            for k in range(3):
                a = 2 * math.pi * ((k * 3 + 0.25 + (0.5 if i % 2 else 0)) / pk)
                y0 = -1.9 + 3.8 * i / (rings - 1)
                sp = cu.splines.new("POLY")
                sp.points.add(1)
                self.st_pts.append([(a, y0 + 0.13), (a, y0 + 3.8 / (rings - 1) - 0.13)])
        cu.materials.append(m.m)
        self.stc = cu
        self.sto = bpy.data.objects.new("Stent", cu)
        bpy.context.scene.collection.objects.link(self.sto)
        b = M("Balloon")
        b.bsdf(Base_Color=(0.62, 0.74, 0.82), Roughness=0.12, Alpha=0.42, Coat_Weight=0.8, Coat_Roughness=0.05)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48)
        self.bal = bpy.context.object
        for v in self.bal.data.vertices:                           # a capsule along Y
            x, y, z = v.co.x, v.co.z, v.co.y
            k = min(1.0, (1 - abs(y) ** 9) ** 0.5) / max(math.hypot(x, z), 1e-6) if abs(y) < 0.999 else 0
            v.co = (x * k, y * 2.12, z * k)
        self.bal.data.polygons.foreach_set("use_smooth", [True] * len(self.bal.data.polygons))
        self.bal.data.materials.append(b.m)
        w = M("Catheter")
        w.bsdf(Base_Color=(0.10, 0.16, 0.24), Roughness=0.3, Coat_Weight=0.4)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.05, depth=9)
        self.cat = bpy.context.object
        self.cat.data.polygons.foreach_set("use_smooth", [True] * len(self.cat.data.polygons))
        self.cat.data.materials.append(w.m)

    def radius(self, r, q):
        j = min(max(int((q[1] - self.YA) / (self.YB - self.YA) * (self.NY - 1)), 0), self.NY - 1)
        return r[j, int((math.atan2(q[2], q[0]) % (2 * math.pi)) / (2 * math.pi) * self.NT) % self.NT]

    def set(self, plaque=1.0, tear=0.0, clot=0.0, flow=0.0, jam=0.0, burst=-1.0, stent=None):
        """stent = (how far in 0..1, radius, balloon radius, clear 0..1) or None."""
        sr = stent[1] if stent else 0
        r, q, c = self.wall(plaque, tear, sr if stent and sr > 0.2 else 0)
        co = np.stack([r * np.cos(self.th), self.y, r * np.sin(self.th)], -1).reshape(-1).astype(np.float32)
        self.me.vertices.foreach_set("co", co)
        self.me.attributes["plaque"].data.foreach_set("value", q.reshape(-1).astype(np.float32))
        self.me.attributes["crack"].data.foreach_set("value", c.reshape(-1).astype(np.float32))
        self.me.update()
        clear = stent[3] if stent else 0
        for i, (o, home) in enumerate(self.clot):
            k = clot * (1 - clear)
            o.hide_render = k < 0.02
            o.location = self.seed_at.lerp(home, ss(clot, 0, 0.9)) + V((0, clear * 2.5, 0))
            o.scale = (max(k, 0.01) ** 0.8,) * 3
        self.fib.hide_render = clot < 0.12 or clear > 0.35
        k = 0.12 + 0.88 * ss(clot, 0.1, 0.95)                      # the web spreads out of the tear as whole threads
        self.fib.scale = (k, k, k)
        self.fib.location = self.seed_at * (1 - k) + V((0, clear * 3, 0))
        # cells
        y0, th, rho, size, back = self.c0.T
        y = -1.2 + (y0 + flow) % self.L
        stop = self.PY - 1.55 - back
        y = np.where((y > stop) & (y < self.PY + 2.5), y + (stop - y) * jam, y)
        j = np.clip(((y - self.YA) / (self.YB - self.YA) * (self.NY - 1)).astype(int), 0, self.NY - 1)
        lim = r[j, ((th % (2 * math.pi)) / (2 * math.pi) * self.NT).astype(int) % self.NT] - size * 0.45
        keep = lim > 0.05
        P = np.stack([rho * np.maximum(lim, 0) * np.cos(th), y, rho * np.maximum(lim, 0) * np.sin(th)], 1)
        cam = np.array(self.cam.location)
        for _ in range(8):                                         # push overlapping cells apart, and off the lens
            d = P[:, None] - P[None]
            L = np.linalg.norm(d, axis=2) + np.eye(len(P)) * 9
            need = (size[:, None] + size[None]) * 0.40
            P += (d / L[..., None] * np.maximum(need - L, 0)[..., None] * 0.4).sum(1)
            v = P - cam
            lat = np.hypot(v[:, 0], v[:, 2])
            f = np.clip(1.5 - np.abs(v[:, 1]) / 1.0, 0, 1) * np.maximum(0.46 - lat, 0) / np.maximum(lat, 0.03)
            P[:, 0] += v[:, 0] * f
            P[:, 2] += v[:, 2] * f
            if stent:
                a = self.axis(stent)
                w, lt = P - np.array(a), np.hypot(P[:, 0] - a.x, P[:, 2] - a.z)
                g = np.maximum(max(stent[2], 0.05) + 0.13 - lt, 0) * (np.abs(w[:, 1]) < 2.4) / np.maximum(lt, 0.03)
                P[:, 0] += w[:, 0] * g
                P[:, 2] += w[:, 2] * g
            h = np.hypot(P[:, 0], P[:, 2])
            j = np.clip(((P[:, 1] - self.YA) / (self.YB - self.YA) * (self.NY - 1)).astype(int), 0, self.NY - 1)
            m = r[j, ((np.arctan2(P[:, 2], P[:, 0]) % (2 * math.pi)) / (2 * math.pi) * self.NT).astype(int) % self.NT] - size * 0.42
            s = np.minimum(1, np.maximum(m, 0.02) / np.maximum(h, 1e-4))
            P[:, 0] *= s
            P[:, 2] *= s
        for i, o in enumerate(self.co):
            o.location = P[i]
            o.rotation_euler = self.rot0[i] + self.spin[i] * flow
            o.hide_render = bool(not keep[i] or np.linalg.norm(P[i] - cam) < 0.33)
        for o, d, spin, late in self.cr:
            u = burst - late * 0.4
            o.hide_render = u <= 0
            if u > 0:
                k = 1 - math.exp(-u * 2.2)
                p = self.seed_at + V((0, -0.15 + late * 0.6, 0)) + V((-self.seed_at.x, 0, -self.seed_at.z)) * k * 1.6 + d * k + V((0, u * 0.9, 0))
                o.location = p
                o.rotation_euler = (spin * u * 3, u * 2, spin * 4)
        for o in (self.sto, self.bal, self.cat):
            o.hide_render = stent is None
        if stent:
            a = self.axis(stent)
            for sp, pts in zip(self.stc.splines, self.st_pts):
                sp.points.foreach_set("co", np.array([(math.cos(h) * sr, y, math.sin(h) * sr, 1) for h, y in pts], np.float32).reshape(-1))
            self.stc.update_tag()
            self.sto.location = a
            self.bal.location = a
            b = max(stent[2], 0.03)
            self.bal.scale = (b, 1, b)
            self.cat.rotation_mode = "QUATERNION"
            tail = V((0.42, -0.6, -0.62))                          # the catheter runs back past the lens
            self.cat.rotation_quaternion = (a - tail).to_track_quat("Z", "Y")
            self.cat.location = a - (a - tail).normalized() * 4.5
            self.cat.hide_render = stent[2] < 0.035

    def axis(self, stent):
        into, sr = stent[0], stent[1]
        k = ss(sr, 0.15, 0.9)
        return V((self.gap.x * 1.0 * (1 - k), self.PY - 0.2 - 5.0 * (1 - into), self.gap.z * 1.0 * (1 - k)))


FLOW = lambda t: 1.9 * t + 0.22 * math.sin(2 * math.pi * 1.8 * t)      # blood moves in pulses


def artery(kind):
    def build():
        A = Artery()
        P = Artery.PY

        def update(t):
            MARK["fat"] = V((-0.30, P - 1.7, -0.62))
            MARK["clot"] = V((A.gap.x * 0.4, P - 1.4, A.gap.z * 0.4))
            MARK["stent"] = V((0.62, P - 1.9, 0.62))
            home, at = V((0.10, 1.05, 0.22)), V((0, P - 1, -0.02))
            if kind == "fat":
                x = ss(t, 17.5, 21.6)
                A.cam.location = V((0.05, -0.9, 0.12)).lerp(home + V((0, 0.55, 0)), x)
                A.set(plaque=0.70 + 0.20 * ss(t, 18.2, 21.0), flow=FLOW(t))
                aim_camera(A.cam, A.cam.location + sway(t, 0.03), V((0, P, 0)).lerp(at + V((-0.08, 0, -0.16)), x), focus=(0, P - 1.9, 0), lens=25)
            elif kind == "tear":
                r = ss(t, 22.05, 22.75)
                jolt = V((noise.noise(V((t * 14, 1, 0))), 0, noise.noise(V((t * 14, 5, 0))))) * 0.10 * r * (1 - ss(t, 22.6, 23.5))
                A.cam.location = V((0.16, 1.9, 0.38)).lerp(V((0.13, 2.25, 0.34)), ss(t, 21.5, 23.7))
                A.set(plaque=0.90 + 0.10 * r, tear=r * (1 + 0.12 * math.sin(max(t - 22.6, 0) * 10) * (1 - ss(t, 22.6, 23.4))), flow=FLOW(t), burst=t - 22.15)
                aim_camera(A.cam, A.cam.location + jolt, V((-0.10, P - 1.75, -0.32)), lens=30)
            elif kind == "clot":
                c = ss(t, 23.8, 27.3)
                # the flow dies as the channel closes
                a = 24.6
                f = FLOW(min(t, a))
                if t > a:
                    u = min((t - a) / 2.6, 1)
                    f += 1.9 * 2.6 * (u - u * u / 2) * 0.75
                A.cam.location = V((0.13, 1.75, 0.32)).lerp(home, ss(t, 23.6, 26.5))
                A.set(plaque=1, tear=1, clot=c, flow=f, jam=ss(t, 25.0, 27.4), burst=t - 22.15)
                aim_camera(A.cam, A.cam.location + sway(t, 0.02), V((-0.06, P - 1.5, -0.18)).lerp(at, ss(t, 23.6, 26.5)), focus=(0, P - 1.9, 0), lens=27)
            else:
                into, grow = ss(t, 52.75, 53.45), ss(t, 53.5, 54.35)
                sr = 0.15 + 0.80 * grow
                bal = (0.13 + 0.79 * grow) * (1 - ss(t, 54.45, 54.75))
                go = max(t - 54.2, 0)
                A.cam.location = home + V((0, -0.35 + 0.5 * ss(t, 53, 55.1), 0))
                A.set(plaque=1 - 0.5 * grow, tear=1 - 0.7 * grow, clot=1, flow=4.0 + 3.4 * (go + 0.4 * go * go), jam=1 - ss(t, 54.15, 54.7), stent=(into, sr, bal, ss(t, 53.6, 54.35)))
                aim_camera(A.cam, A.cam.location + sway(t, 0.02), at.lerp(V((0, P, 0)), grow), focus=(0, P - 1.9, 0), lens=27)
        return update
    return build


# ---------- what to do ----------
def collapse():
    """33.72: he waits, and his legs give way."""
    street()
    root, meshes, r = nathan()
    skin_material(meshes, wet=0.55)
    light = key_light(None, 20)
    cam = camera((0, -2, 1.3), (0, 0, 1.2), 40, 2.4)

    def update(t):
        root.location = (0, 3, 0)
        r.play(36)
        upd()
        feet = {s: r.pos(f"foot_{s}").copy() for s in "lr"}
        k = ss(t, 34.75, 35.55)
        k = k + 0.05 * math.sin(max(t - 35.5, 0) * 14) * math.exp(-max(t - 35.5, 0) * 7) * (t > 35.5)
        hip = r.pos("hip").z
        root.location.z = -(hip - 0.50) * k
        root.location.y = 3 - 0.10 * k
        upd()
        clutch(r, t, 27 + 13 * k)
        kneel(r, 0.5, feet, min(k, 1))
        if k > 0.3:                                               # the left hand catches the ground
            u = r.pos("upperarm_l")
            tgt = V((u.x + 0.10, u.y - 0.26, 0.10))

            def prop():
                r.limb("upperarm_l", "lowerarm_l", "hand_l", tgt, u + V((0.6, 0.4, -0.3)))
                r.curl("l", (-50, -62, -45))
                r.hand("l", (0.15, -0.95, -0.12), (0, 0, -1))
            r.blend(ss(k, 0.55, 1.0), prop)
        f = r.pos("head")
        light(f)
        x = ss(t, 33.7, 35.7)
        jolt = 0.007 * math.exp(-max(t - 35.5, 0) * 6) * (t > 35.5) * math.sin(t * 60)
        aim_camera(cam, V((-0.95, 0.62, 0.95)).lerp(V((-0.75, 1.05, 0.55)), x) + sway(t, 0.015) + V((0, 0, jolt)), V((0, 3, 1.10)).lerp(V((f.x, f.y + 0.1, max(f.z - 0.2, 0.5))), x * 0.9), focus=f)
    return update


def call():
    """36.92: a passer-by kneels beside him, already on the phone."""
    street()
    root, meshes, r = nathan()
    skin_material(meshes, wet=0.55)
    er, em, e = eric()
    ph = phone()
    light = key_light(None, 22)
    cam = camera((0, -2, 1.3), (0, 0, 1.2), 50, 2.4)

    def update(t):
        root.location = (0, 0, 0)
        r.play(36)
        feet = {s: r.pos(f"foot_{s}").copy() for s in "lr"}
        root.location = (-0.30, 0.12, -(r.pos("hip").z - 0.50))
        upd()
        clutch(r, t, 34)
        kneel(r, 0.5, feet, 1)
        rescuer(er, e, 16 + 1.5 * math.sin(t * 2), (0.34, 0.26))
        look_at = ss(t, 38.4, 39.1)                               # from the street back to him
        e.rot("neck", (0, 0, 1), -10 - 14 * look_at)
        e.rot("head", (0, 0, 1), 6 - 26 * look_at)
        e.rot("head", (1, 0, 0), 2 + 10 * look_at)
        talk = max(0, noise.noise(V((t * 7, 0, 3)))) * 11 * (0.4 + 0.6 * (math.sin(t * 9) > -0.4))
        x = (e.pos("eye_l") - e.pos("eye_r")).normalized()
        e.rot("jaw", x, talk)
        on_phone(e, "l", ph)
        sh = r.pos("upperarm_l")
        e.limb("upperarm_r", "lowerarm_r", "hand_r", sh + V((0.085, 0.075, -0.115)), e.pos("upperarm_r") + V((-0.2, 0.1, -0.8)))
        e.hand("r", (-0.30, -0.93, -0.05), (-0.95, 0.28, -0.1))      # steadying his upper arm
        e.curl("r", (30, 34, 20))
        f = e.pos("head")
        light(f, (-0.7, -1.4, 0.5))
        k = ss(t, 36.9, 40.8)
        aim_camera(cam, V((-0.12, -2.60, 1.02)).lerp(V((-0.04, -2.30, 1.05)), k) + sway(t, 0.018), V((-0.02, 0, 0.82)).lerp(V((0.01, 0, 0.85)), k) + sway(t, 0.01, 2), focus=f + V((0, -0.08, 0.05)))
    return update


def sit():
    """40.76: he is helped down to sit against the wall."""
    street()
    root, meshes, r = nathan()
    skin_material(meshes, wet=0.55)
    er, em, e = eric()
    ph = phone()
    light = key_light(None, 24)
    cam = camera((0, -2, 1.3), (0, 0, 1.2), 38, 2.8)

    def update(t):
        d = ss(t, 40.35, 41.45)
        root.rotation_euler = (0, 0, 0)
        root.location = (0, 0, 0)
        r.play(36)
        q = -90
        Z = Quaternion((0, 0, 1), math.radians(q))
        lean = -8 + 14 * (1 - d)
        br = 1.5 * math.sin(t * 3.6)
        for n in ("spine_01", "spine_02", "spine_03"):
            r.rot(n, (1, 0, 0), lean / 3 + br / 3)
        r.rot("neck", (1, 0, 0), 12)
        r.rot("head", (0, 0, 1), 16)
        c = r.pos("spine_03")
        Q = Quaternion((1, 0, 0), math.radians(lean))
        at = lambda x, y, z: c + Q @ V((x, y, z))
        r.limb("upperarm_r", "lowerarm_r", "hand_r", at(-0.03, -0.130, -0.03), at(-0.45, -0.1, -0.5))
        r.hand("r", Q @ V((0.95, 0.05, 0.28)), Q @ V((0.1, 1, 0.05)))
        r.curl("r", (14, 30, 22))
        pain(r, Quaternion((1, 0, 0), math.radians(lean + 10)), 14, 6)
        for s, k in (("l", 1), ("r", -1)):
            h = r.pos(f"upperleg_{s}")
            f = V((h.x + k * 0.05, h.y - 0.56, h.z + 0.022 - 0.26 * (1 - d)))
            r.limb(f"upperleg_{s}", f"lowerleg_{s}", f"foot_{s}", f, h + V((k * 0.25, -0.5, 1)))
            ft = r.pos(f"foot_{s}")
            r.aim(f"foot_{s}", f"ball_{s}", ft + V((k * 0.1, -0.9, -0.42)))
        kn = r.pos("lowerleg_l")
        r.limb("upperarm_l", "lowerarm_l", "hand_l", r.pos("upperleg_l").lerp(kn, 0.62) + V((0.02, 0, 0.085)), r.pos("upperarm_l") + V((0.6, 0.4, -0.4)))
        r.hand("l", (-0.1, -0.85, 0.35), (0, -0.3, -1))
        r.curl("l", (15, 20, 14))
        root.rotation_euler = (0, 0, math.radians(q))
        upd()
        move(root, r, "hip", (1.62 - 0.155 - 0.05 * (1 - d), 0.0, 0.078 + 0.26 * (1 - d)))
        rescuer(er, e, 24 + 6 * (1 - d), (1.06, 0.66))
        e.rot("neck", (0, 0, 1), 16)
        e.rot("head", (0, 0, 1), 22)
        e.rot("head", (1, 0, 0), 10)
        on_phone(e, "r", ph)
        sh = r.pos("upperarm_r")
        e.limb("upperarm_l", "lowerarm_l", "hand_l", sh + V((-0.075, 0.075, 0.055)), e.pos("upperarm_l") + V((0.3, 0.3, -0.8)))
        e.hand("l", (0.75, -0.45, -0.15), (0.35, -0.35, -0.9))
        e.curl("l", (18, 24, 16))
        light((1.0, 0.1, 0.7), (-1.2, -1.2, 0.9))
        k = ss(t, 40.7, 43.2)
        f = r.pos("head")
        aim_camera(cam, V((-0.35, -1.75, 0.98)).lerp(V((-0.15, -1.45, 0.90)), k) + sway(t, 0.015), V((1.08, 0.18, 0.60)).lerp(V((1.16, 0.18, 0.58)), k), focus=f)
    return update


def aspirin():
    """43.1: he holds the tablets, and waits for the operator's word."""
    street()
    er, em, e = eric()
    ph = phone()
    light = key_light(None, 20)
    pill = M("Tablet")
    pill.bsdf(Base_Color=(0.90, 0.89, 0.86), Roughness=0.55, Normal=pill.bump(pill.noise(pill.coords("Object", 1), 900, 4), 0.15, 0.0003))
    tabs = []
    for i in range(2):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.0058, depth=0.0038)
        o = bpy.context.object
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments = 0.0011, 4
        o.data.materials.append(pill.m)
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        tabs.append(o)
    cam = camera((0, -2, 1.3), (0, 0, 1.2), 50, 2.8)

    def update(t):
        rescuer(er, e, 12, (0.1, 0.4))
        e.rot("head", (0, 0, 1), 9)
        e.rot("head", (1, 0, 0), 12 - 7 * ss(t, 44.6, 45.2))
        on_phone(e, "r", ph)
        w = e.pos("spine_03") + V((0.15, -0.34 - 0.03 * ss(t, 43.1, 44.2), -0.10 + 0.002 * math.sin(t * 2.4)))
        e.limb("upperarm_l", "lowerarm_l", "hand_l", w, e.pos("upperarm_l") + V((0.5, 0.2, -0.8)))
        e.hand("l", (-0.93, -0.34, 0.10), (0.05, -0.55, 0.85))
        e.curl("l", (4, 9, 8))
        h, m1, pk = e.pos("hand_l"), e.pos("middle_01_l"), e.pos("ring_01_l")
        n = e.palm("l")
        mid = h.lerp(m1.lerp(pk, 0.4), 0.80)
        P = points(em)
        for i, (o, off) in enumerate(zip(tabs, (V((0.0085, 0.001, 0)), V((-0.0065, -0.004, 0))))):
            p = mid + off
            near = [q for q in P if (q - p - n * (q - p).dot(n)).length < 0.013 and 0 < (q - p).dot(n) < 0.05]
            top = sorted((q - p).dot(n) for q in near)
            lift = top[len(top) // 2] if top else 0.015
            o.location = p + n * (lift + 0.0022)
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = n.to_track_quat("Z", "Y") @ Quaternion((1, 0, 0), 0.10 - 0.2 * i)
        light(e.pos("head"), (-0.8, -1.3, 0.5))
        k = ss(t, 43.1, 46)
        f = e.pos("head")
        foc = tabs[0].location.lerp(f + V((0, -0.09, 0.06)), ss(t, 44.35, 44.85))
        aim_camera(cam, mid + V((-0.10, -0.80 + 0.06 * k, 0.36)) + sway(t, 0.006), mid.lerp(f, 0.44), focus=foc, lens=44)
    return update


def cpr():
    """45.96: he has collapsed. Push hard and fast, about 110 a minute, about 5 cm deep."""
    street()
    root, vm, r = nathan()
    skin_material(vm, wet=0.4)
    r.play(33)
    for s, k in (("l", 1), ("r", -1)):
        h = r.pos(f"upperleg_{s}")
        r.limb(f"upperleg_{s}", f"lowerleg_{s}", f"foot_{s}", (h.x + k * 0.05, 0.03, 0.09), (h.x + k * 0.3, -1, 0.5))
        u = r.pos(f"upperarm_{s}")
        r.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", (u.x + k * 0.24, 0.02, u.z - 0.46), (u.x + k * 0.6, 0.3, u.z - 0.2))
        r.hand(s, (k * 0.25, -0.02, -1), (-k * 0.35, -0.95, 0))
    r.rot("head", (0, 0, 1), -14)
    x = (r.pos("eye_l") - r.pos("eye_r")).normalized()
    up = (r.pos("head_end") - r.pos("head")).normalized()
    for s in "lr":                                                # eyes shut, face slack
        r.rot(f"eyelid_{s}", x, 50)
        r.shift(f"mouth_{s}", up * -0.009)
    r.rot("jaw", x, 6)
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = Matrix(((0, 0, -1), (1, 0, 0), (0, -1, 0))).to_quaternion()
    upd()
    P = points(vm)
    z = sorted(p.z for p in P)[len(P) // 200]
    ch = r.pos("spine_03")
    root.location = V((-0.12 - ch.x, -ch.y, -z))
    upd()
    ch = r.pos("spine_03")
    P = [p for p in points(vm) if abs(p.x - ch.x - 0.095) < 0.05 and abs(p.y - ch.y) < 0.04]
    chest = V((ch.x + 0.095, ch.y, max(p.z for p in P)))
    a, b = (bpy.data.objects.new(n, None) for n in ("PressA", "PressB"))
    for o in (a, b):
        bpy.context.scene.collection.objects.link(o)
        o.location = chest + V((0, -0.03, 0))                      # under the middle of the hands
    for o in vm:                                                  # the chest gives under the hands
        w = o.modifiers.new("Press", "WARP")
        w.object_from, w.object_to, w.falloff_radius, w.falloff_type = a, b, 0.27 / o.matrix_world.to_scale().x, "SMOOTH"      # radius is in the mesh's own units
        o.modifiers.move(len(o.modifiers) - 1, len(o.modifiers) - 2)
    er, em, e = eric()
    light = area((-1.1, -1.4, 2.0), (0, 0, 0.6), 0.8, 26, (1, 0.94, 0.88))
    cam = camera((0, -2, 1.3), (0, 0, 1.2), 35, 2.8)

    def update(t):
        T0 = 48.62
        on = ss(t, 47.3, 48.5)
        ph = max(t - T0, 0) * 110 / 60
        press = 0.0 if t < T0 else 0.5 - 0.5 * math.cos(2 * math.pi * (ph % 1))
        press = press ** 0.8 * 0.050
        b.location.z = chest.z - press
        lean = 20 + 44 * on
        e.put(e.rest)
        rescuer(er, e, lean, (chest.x, 0.33))
        # Knees beside him, shoulders over the hands.
        sh = (e.pos("upperarm_l") + e.pos("upperarm_r")) / 2
        want = V((chest.x, chest.y + 0.06, chest.z + 0.565 - press))
        er.location += V((want.x - sh.x, (want.y - sh.y) * on, 0))
        upd()
        for _ in range(3):                                        # bend at the hips until the shoulders are at height
            sh = (e.pos("upperarm_l") + e.pos("upperarm_r")) / 2
            hp = e.pos("hip")
            dz = (sh.z - want.z) * on
            e.rot("spine_01", (1, 0, 0), max(min(math.degrees(dz / max(abs(sh.y - hp.y), 0.15)), 12), -12))
        e.rot("neck", (1, 0, 0), -6 * on)
        for s, k, lift in (("r", -1, 0.066), ("l", 1, 0.098)):
            u = e.pos(f"upperarm_{s}")
            idle = V((chest.x + k * 0.17, 0.02 + chest.y, chest.z + 0.20))
            p = idle.lerp(chest + V((k * 0.012, 0.055, lift - press)), on)
            e.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", p, u + V((k * 1.0, 0.4, -0.5)))
            e.hand(s, (-k * 0.42 * on, -0.9, -0.12 - 0.3 * (1 - on)), (0, -0.1, -1))
            e.curl(s, (8, 14, 10))
        k = ss(t, 46, 51.5)
        aim_camera(cam, V((0.50, -2.05, 1.05)).lerp(V((0.30, -1.55, 0.88)), k) + sway(t, 0.02), V((0.02, 0.05, 0.52)).lerp(V((-0.04, 0.05, 0.50)), k) + sway(t, 0.008, 2), focus=chest + V((0, -0.05, 0.12)))
    return update


SHOTS = [(0.00, walk()), (5.30, grab()), (10.04, grab(True)), (13.96, push_in), (15.36, heart_shot("feeds")), (17.60, artery("fat")), (21.50, artery("tear")), (23.66, artery("clot")),
         (28.82, heart_shot("dying")), (33.72, collapse), (36.92, call), (40.76, sit), (43.10, aspirin), (45.96, cpr), (52.94, artery("stent")), (55.06, heart_shot("scar")), (59.30, walk(False))]
TISSUE = (4, 5, 6, 7, 8, 14, 15)


# What each label says, what it points at, when it shows, and where the text sits (share of width and height).
LABELS = [("Coronary artery", "artery", 15.75, 17.45, (0.29, 0.30)), ("Fatty plaque", "fat", 18.6, 21.35, (0.30, 0.79)), ("Blood clot", "clot", 26.3, 28.7, (0.70, 0.22)),
          ("Dying muscle", "muscle", 30.8, 33.6, (0.28, 0.79)), ("Stent", "stent", 53.95, 55.0, (0.74, 0.20))]


def label_track(out):
    """Save where each label's target is on screen, frame by frame, for overlay.py."""
    from bpy_extras.object_utils import world_to_camera_view
    data = []
    for text, mark, a, b, pos in LABELS:
        fa, fb = math.ceil(a * FPS), math.floor(b * FPS)
        reset(108, 192, 1, 0)
        update, pts = SHOTS[shot_of(fa)][1](), []
        for f in range(fa, fb + 1):
            update(f / FPS)
            upd()
            p = world_to_camera_view(bpy.context.scene, bpy.context.scene.camera, MARK[mark])
            pts.append([round(p.x, 4), round(1 - p.y, 4)])
        data.append({"text": text, "first": fa, "at": pos, "target": pts})
        print("LABEL", text, fa, fb, pts[0], pts[-1], flush=True)
    Path(out).write_text(json.dumps(data))


def shot_of(f):
    return max(i for i, (a, _) in enumerate(SHOTS) if f / FPS >= a - 1e-6)


# Ways to use the GPU, best first: ray tracing kind, and whether the denoiser runs on the GPU too.
# Nvidia's own denoiser is left out: Colab's driver does not include it.
GPU_WAYS = [("OPTIX", True), ("OPTIX", False), ("CUDA", True), ("CUDA", False)]


def use_gpu(way):
    kind, fast_denoise = GPU_WAYS[way]
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = kind
    pr.get_devices()
    got = [d for d in pr.devices if d.type == kind]
    if not got:
        return False
    for d in pr.devices:
        d.use = d.type == kind
    c = bpy.context.scene.cycles
    c.device, c.denoiser, c.denoising_use_gpu = "GPU", "OPENIMAGEDENOISE", fast_denoise
    print("GPU:", ", ".join(d.name for d in got), kind, "| denoising on the", "GPU" if fast_denoise else "CPU", flush=True)
    return True


def next_gpu(way):
    """The first way from `way` on that this machine offers."""
    while way < len(GPU_WAYS):
        if use_gpu(way):
            return way
        way += 1
    sys.exit("No GPU works here. In Colab choose Runtime > Change runtime type > GPU, then run the cells again.")


def ranges():
    """First and last frame of every shot."""
    a = [math.ceil(t * FPS - 1e-6) for t, _ in SHOTS] + [LAST + 1]
    return list(zip(a, [b - 1 for b in a[1:]]))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--list", action="store_true", help="write the frame range of every shot to out/shots.json and stop")
    p.add_argument("--labels", action="store_true", help="write the label positions to the file named by out and stop")
    p.add_argument("--frames", default=f"0-{LAST}", help="e.g. 0-300 or 75,280,900")
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--w", type=int, default=1080)
    p.add_argument("--samples", type=int, default=128)
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--part", default="1/1")
    p.add_argument("--textures", type=int, default=0, help="largest texture size, for quick previews")
    p.add_argument("--gpu", action="store_true")
    a = p.parse_args(argv)
    if a.labels:
        return label_track(a.out)
    todo = []
    for x in a.frames.split(","):
        lo, _, hi = x.partition("-")
        todo += range(int(lo), int(hi or lo) + 1, a.step)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.list:
        return (out / "shots.json").write_text(json.dumps(ranges()))
    name = lambda f: out / f"{f:05d}.png"
    i, n = map(int, a.part.split("/"))
    todo = [f for f in todo if not (name(f).exists() and name(f).stat().st_size)]
    todo = todo[len(todo) * (i - 1) // n: len(todo) * i // n]
    print(len(todo), "frames to render", flush=True)
    now, update, t0 = None, None, time.time()
    remember = out / "gpu-way.txt"                                # so later shots skip what failed
    way = int(remember.read_text()) if remember.exists() else 0
    for k, f in enumerate(todo):
        s = shot_of(f)
        if s != now:
            now = s
            sc = reset(a.w, a.w * 16 // 9, a.samples, a.threads)
            sc.render.use_persistent_data = True
            sc.cycles.use_auto_tile = False
            if a.textures:
                sc.render.use_simplify = True
                sc.cycles.texture_limit = sc.cycles.texture_limit_render = str(a.textures)
            sc.cycles.adaptive_threshold = 0.02
            update = SHOTS[s][1]()
            if s in TISSUE:                                       # deep bounces in tissue cost hours and change little
                sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 5, 3, 3
                sc.cycles.adaptive_threshold = 0.03
            if a.gpu:
                way = next_gpu(way)
        t1 = time.time()
        update(f / FPS)
        t1, t2 = time.time() - t1, time.time()
        tmp = out / f".{f:05d}.png"
        while True:
            try:
                render(tmp)
                break
            except RuntimeError as e:
                if not a.gpu:
                    raise
                print("GPU problem, trying another way:", str(e).strip().splitlines()[0], flush=True)
                way = next_gpu(way + 1)
                remember.write_text(str(way))
        tmp.replace(name(f))
        print(f"FRAME {f} shot {s + 1} ({k + 1}/{len(todo)}, {(time.time() - t0) / (k + 1):.1f} s each, this one {time.time() - t2 + t1:.1f} s)", flush=True)


if __name__ == "__main__":
    main()
