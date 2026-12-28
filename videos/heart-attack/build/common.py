"""Shared helpers for the heart attack video. Units are metres; people face -Y; +Z is up; a person's left is +X."""
import bpy, math, os, sys
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion, Euler

ROOT = Path(__file__).resolve().parents[3]
LIB = Path(os.environ.get("MODEL_LIBRARY") or ROOT / "library")
ASSETS = Path(os.environ.get("ASSETS") or LIB / "polyhaven")   # hdri/*.hdr and tex/*.jpg
V = Vector


def reset(w=1080, h=1920, samples=128, threads=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 30
    s.render.engine = "CYCLES"
    s.render.resolution_x, s.render.resolution_y = w, h
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.015
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 10
    s.cycles.transparent_max_bounces = 24
    s.cycles.sample_clamp_indirect = 6
    if threads:
        s.render.threads_mode, s.render.threads = "FIXED", threads
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.world = bpy.data.worlds.new("World")
    return s


def load(name):
    """Import a library model under one empty. Returns (empty, meshes, armature)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(LIB / name / "scene.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.type == "MESH" and o.name.startswith("Icosphere")]:
        new.remove(o)
        bpy.data.objects.remove(o)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    return root, [o for o in new if o.type == "MESH"], next((o for o in new if o.type == "ARMATURE"), None)


def upd():
    bpy.context.view_layer.update()


# ---------- materials ----------
class M:
    """Small node-tree helper."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.p = next(n for n in self.t.nodes if n.type == "BSDF_PRINCIPLED")

    def n(self, kind, inputs=None, **attrs):
        x = self.t.nodes.new(kind)
        for k, v in attrs.items():
            setattr(x, k, v)
        for k, v in (inputs or {}).items():
            self.set(x.inputs[k], v)
        return x

    def set(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, tuple) and sock.type == "RGBA" and len(v) == 3:
            sock.default_value = (*v, 1)
        else:
            sock.default_value = v

    def bsdf(self, **kw):
        for k, v in kw.items():
            self.set(self.p.inputs[k.replace("_", " ")], v)
        return self

    def coords(self, kind="Object", scale=1.0):
        c = self.n("ShaderNodeTexCoord").outputs[kind]
        return self.n("ShaderNodeMapping", {"Vector": c, "Scale": (scale,) * 3 if not isinstance(scale, tuple) else scale}).outputs[0]

    def noise(self, vec, scale, detail=8, rough=0.55, dist=0.0):
        return self.n("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist}).outputs["Fac"]

    def ramp(self, fac, *stops):
        r = self.n("ShaderNodeValToRGB", {"Fac": fac})
        e = r.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (p, c) in zip(e, stops):
            el.position = p
            el.color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        return r.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        x = self.n("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.set(x.inputs[0], fac)
        self.set(x.inputs[6], a)
        self.set(x.inputs[7], b)
        return x.outputs[2]

    def math(self, op, a, b=0.0, clamp=False):
        x = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.set(x.inputs[0], a)
        self.set(x.inputs[1], b)
        return x.outputs[0]

    def bump(self, height, strength=0.3, dist=0.001, normal=None):
        x = self.n("ShaderNodeBump", {"Height": height, "Strength": strength, "Distance": dist})
        if normal:
            self.set(x.inputs["Normal"], normal)
        return x.outputs[0]


def pbr(name, tex, size, tint=(1, 1, 1), bump=1.0):
    """Poly Haven texture set, box-mapped in metres."""
    m = M(name)
    c = m.n("ShaderNodeTexCoord").outputs["Object"]
    v = m.n("ShaderNodeMapping", {"Vector": c, "Scale": (1 / size,) * 3}).outputs[0]

    def img(kind, data):
        im = bpy.data.images.load(str(ASSETS / "tex" / f"{tex}_{kind}.jpg"), check_existing=True)
        if data:
            im.colorspace_settings.name = "Non-Color"
        return m.n("ShaderNodeTexImage", {"Vector": v}, image=im, projection="BOX", projection_blend=0.1).outputs[0]
    m.bsdf(Base_Color=m.mix(1.0, img("diff", False), tint, "MULTIPLY"), Roughness=img("rough", True))
    m.bsdf(Normal=m.n("ShaderNodeNormalMap", {"Color": img("nor_gl", True), "Strength": bump}).outputs[0])
    return m.m


# ---------- light and camera ----------
def hdri(name, turn=0.0, strength=1.0, sat=1.0):
    w = bpy.context.scene.world
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    c = t.nodes.new("ShaderNodeTexCoord")
    mp = t.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[2] = math.radians(turn)
    e = t.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(str(ASSETS / "hdri" / f"{name}.hdr"), check_existing=True)
    h = t.nodes.new("ShaderNodeHueSaturation")
    h.inputs["Saturation"].default_value = sat
    b = t.nodes.new("ShaderNodeBackground")
    b.inputs[1].default_value = strength
    o = t.nodes.new("ShaderNodeOutputWorld")
    for a, z in ((c.outputs["Generated"], mp.inputs[0]), (mp.outputs[0], e.inputs[0]), (e.outputs[0], h.inputs["Color"]),
                 (h.outputs[0], b.inputs[0]), (b.outputs[0], o.inputs[0])):
        t.links.new(a, z)


def flat_world(color=(0.01, 0.004, 0.004), strength=1.0):
    w = bpy.context.scene.world
    w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    b.inputs[0].default_value = (*color, 1)
    b.inputs[1].default_value = strength


def look(o, at, roll=0.0):
    q = (V(at) - o.matrix_world.translation).to_track_quat("-Z", "Y")
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(roll))


def area(loc, at, size, watts, color=(1, 1, 1)):
    l = bpy.data.lights.new("Area", "AREA")
    l.size, l.energy, l.color = size, watts, color
    o = bpy.data.objects.new("Area", l)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    upd()
    look(o, at)
    return o


def sun(direction, strength, color=(1, 0.95, 0.87), angle=1.5):
    l = bpy.data.lights.new("Sun", "SUN")
    l.energy, l.color, l.angle = strength, color, math.radians(angle)
    o = bpy.data.objects.new("Sun", l)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = V(direction).to_track_quat("-Z", "Y")
    return o


def camera(loc, at, lens=35, fstop=2.8, focus=None, roll=0.0, clip=0.001):
    c = bpy.data.cameras.new("Cam")
    c.lens, c.sensor_fit, c.sensor_height, c.clip_start = lens, "VERTICAL", 36, clip
    o = bpy.data.objects.new("Cam", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    o.location = loc
    upd()
    look(o, at, roll)
    if fstop:
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        c.dof.focus_distance = (V(focus if focus is not None else at) - V(loc)).length
    return o


def box(name, lo, hi, mat, bevel=0.0):
    me = bpy.data.meshes.new(name)
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    me.from_pydata([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [],
                   [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments = bevel, 3
    return o


# ---------- posing ----------
class Rig:
    """Poses a Renderpeople rig in world space, so targets can be given in metres."""
    def __init__(self, arm):
        self.a = arm
        self.b = {}
        for pb in arm.pose.bones:
            n = pb.name.split("_walking_")[-1]
            parts = n.split("_")
            self.b["_".join(parts[:-1]) if parts[-1].isdigit() else n] = pb

    def freeze(self):
        """Keep the current animated pose, but detach the clip so it can be edited."""
        upd()
        keep = {pb.name: pb.matrix_basis.copy() for pb in self.a.pose.bones}
        self.a.animation_data_clear()
        for pb in self.a.pose.bones:
            pb.matrix_basis = keep[pb.name]
        upd()

    def bake(self, last):
        """Read a clip into memory and detach it, so any pose can be layered on top."""
        self.clip = []
        for f in range(last + 1):
            bpy.context.scene.frame_set(f)
            upd()
            self.clip.append(self.snap())
        self.a.animation_data_clear()
        # One full stride that repeats without a jump: the closest-matching pair of poses, eased together.
        N = 9
        q = lambda f: [self.clip[f][n][1] for n in self.b]
        d = lambda a, b: sum(1 - abs(x.dot(y)) for x, y in zip(q(a), q(b)))
        cost, start, size = min((sum(d(a + L - k, a - k) for k in range(0, N, 2)), a, L) for L in range(30, 39) for a in range(N, last - L + 1))
        self.start, self.stride = start, []
        for i in range(size):
            k = max(i - (size - N), 0) / N
            a, b = self.clip[start + i], self.clip[start + i - size]
            self.stride.append({n: tuple(x.slerp(y, k) if j == 1 else x.lerp(y, k) for j, (x, y) in enumerate(zip(a[n], b[n]))) for n in a})

    def snap(self):
        return {n: pb.matrix_basis.decompose() for n, pb in self.b.items()}

    def put(self, a, b=None, w=0.0):
        for n, pb in self.b.items():
            l, q, s = a[n]
            if b is not None:
                l2, q2, s2 = b[n]
                l, q, s = l.lerp(l2, w), q.slerp(q2, w), s.lerp(s2, w)
            pb.matrix_basis = Matrix.LocRotScale(l, q, s)
        upd()

    def play(self, f):
        """Pose at clip frame f, looping."""
        n = len(self.clip) - 1
        f %= n
        self.put(self.clip[int(f)], self.clip[int(f) + 1], f % 1)

    def step(self, f):
        """Walk: like play, on the seamless stride."""
        n = len(self.stride)
        f = (f - self.start) % n
        self.put(self.stride[int(f)], self.stride[(int(f) + 1) % n], f % 1)

    def blend(self, w, fn):
        """Apply the pose changes made by fn, by the share w."""
        if w <= 0:
            return
        a = self.snap()
        fn()
        if w < 1:
            self.put(a, self.snap(), w)

    def pos(self, n):
        return (self.a.matrix_world @ self.b[n].matrix).translation

    def turn(self, n, q, pivot=None):
        """Rotate bone n by world-space quaternion q about its own head."""
        pb = self.b[n]
        w = self.a.matrix_world @ pb.matrix
        c = V(pivot) if pivot is not None else w.translation
        w = Matrix.Translation(c) @ q.to_matrix().to_4x4() @ Matrix.Translation(-c) @ w
        pb.matrix = self.a.matrix_world.inverted() @ w
        upd()

    def rot(self, n, axis, deg):
        self.turn(n, Quaternion(V(axis), math.radians(deg)))

    def shift(self, n, by):
        pb = self.b[n]
        pb.matrix = self.a.matrix_world.inverted() @ Matrix.Translation(V(by)) @ self.a.matrix_world @ pb.matrix
        upd()

    def aim(self, n, child, to):
        a = self.pos(n)
        self.turn(n, (self.pos(child) - a).rotation_difference(V(to) - a))

    def limb(self, up, low, end, target, pole):
        """Two-bone reach: put `end` on target with the middle joint towards pole."""
        a, b, c = self.pos(up), self.pos(low), self.pos(end)
        l1, l2 = (b - a).length, (c - b).length
        d = V(target) - a
        r = min(d.length, (l1 + l2) * 0.999)
        u = d.normalized()
        x = (l1 * l1 - l2 * l2 + r * r) / (2 * r)
        h = math.sqrt(max(l1 * l1 - x * x, 0))
        p = V(pole) - a
        p = (p - u * p.dot(u)).normalized()
        self.aim(up, low, a + u * x + p * h)
        self.aim(low, end, a + u * r)
        return (self.pos(end) - V(target)).length

    def hand(self, s, fingers, palm):
        """Point the fingers along `fingers` with the palm facing `palm`."""
        def frame():
            f = (self.pos(f"middle_01_{s}") - self.pos(f"hand_{s}")).normalized()
            k = self.pos(f"pinky_01_{s}") - self.pos(f"index_01_{s}")
            n = k.cross(f) if s == "l" else f.cross(k)
            n = (n - f * n.dot(f)).normalized()
            return Matrix((f, n, f.cross(n))).transposed()
        f = V(fingers).normalized()
        n = V(palm)
        n = (n - f * n.dot(f)).normalized()
        want = Matrix((f, n, f.cross(n))).transposed()
        self.turn(f"hand_{s}", (want @ frame().transposed()).to_quaternion())

    def palm(self, s):
        f = self.pos(f"middle_01_{s}") - self.pos(f"hand_{s}")
        k = self.pos(f"pinky_01_{s}") - self.pos(f"index_01_{s}")
        return (k.cross(f) if s == "l" else f.cross(k)).normalized()

    def curl(self, s, degs=(30, 35, 25), fingers=("index", "middle", "ring", "pinky")):
        for f in fingers:
            for i, d in enumerate(degs, 1):
                n = f"{f}_0{i}_{s}"
                nxt = f"{f}_0{i+1}_{s}" if i < 3 else f"{f}_end_{s}"
                if nxt not in self.b or n not in self.b:
                    continue
                along = (self.pos(nxt) - self.pos(n)).normalized()
                ax = along.cross(self.palm(s))
                if ax.length > 1e-4:
                    self.turn(n, Quaternion(ax.normalized(), math.radians(d)))


def person(name, frame=0, scale=0.01):
    root, meshes, arm = load(name)
    root.scale = (scale,) * 3
    for o in meshes:                                # rounder limbs, and no saw-tooth shadow edges
        import bmesh
        b = bmesh.new()                             # join the scan's seams, or smoothing opens cracks
        b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=max(o.dimensions) / max(o.matrix_world.to_scale()) * 1e-5)
        for f in b.faces:
            f.smooth = True
        b.to_mesh(o.data)
        b.free()
        if "custom_normal" in o.data.attributes:
            o.data.attributes.remove(o.data.attributes["custom_normal"])
        d = o.modifiers.new("Smooth", "SUBSURF")
        d.levels = d.render_levels = 1
        o.shadow_terminator_geometry_offset, o.shadow_terminator_normal_offset = 0.15, 0.01
    bpy.context.scene.frame_set(frame)
    upd()
    return root, meshes, arm


def skin_material(meshes, fade=None, wet=0.0):
    """Give a scanned person softer skin and cloth. `fade` = (empty, ) object whose unit sphere opens the body."""
    for mat in {s.material for o in meshes for s in o.material_slots}:
        t = mat.node_tree
        p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
        img = next(n for n in t.nodes if n.type == "TEX_IMAGE" and p.inputs["Base Color"].links and n.image and "baseColor" in n.image.name)
        h = M.__new__(M)
        h.m, h.t, h.p = mat, t, p
        hsv = h.n("ShaderNodeSeparateColor", {"Color": img.outputs[0]}, mode="HSV")
        # Skin and lips: warm hue with some saturation.
        warm = h.math("LESS_THAN", hsv.outputs[0], 0.075)
        satur = h.n("ShaderNodeMapRange", {"Value": hsv.outputs[1], "From Min": 0.28, "From Max": 0.42}).outputs[0]
        lit = h.n("ShaderNodeMapRange", {"Value": hsv.outputs[2], "From Min": 0.13, "From Max": 0.27}).outputs[0]   # not dark hair
        skin = h.math("MULTIPLY", h.math("MULTIPLY", warm, satur), lit)
        h.bsdf(Roughness=h.n("ShaderNodeMapRange", {"Value": skin, "To Min": 0.85, "To Max": 0.47}).outputs[0],
               Subsurface_Weight=h.math("MULTIPLY", skin, 0.12), Subsurface_Radius=(0.9, 0.3, 0.16), Subsurface_Scale=0.8,
               Specular_IOR_Level=h.n("ShaderNodeMapRange", {"Value": skin, "To Min": 0.2, "To Max": 0.45}).outputs[0])
        if wet:                                                   # a film of sweat in uneven patches
            patch = h.ramp(h.noise(h.coords("UV", 1), 55, 6, 0.65), (0.38, 0.25), (0.62, 1.0))
            h.bsdf(Coat_Weight=h.math("MULTIPLY", h.math("MULTIPLY", skin, patch), wet), Coat_Roughness=0.22, Coat_IOR=1.33)
        if not p.inputs["Normal"].links:
            v = h.coords("UV", 1)
            weave = h.noise(v, 900, 3)
            h.bsdf(Normal=h.bump(weave, 0.12, 0.05))
        if fade:
            v = h.n("ShaderNodeTexCoord", object=fade).outputs["Object"]
            d = h.n("ShaderNodeVectorMath", {0: v}, operation="LENGTH").outputs["Value"]
            wob = h.math("MULTIPLY", h.math("SUBTRACT", h.noise(v, 3.0, 4), 0.5), 0.25)
            a = h.n("ShaderNodeMapRange", {"Value": h.math("ADD", d, wob), "From Min": 0.72, "From Max": 1.0}, interpolation_type="SMOOTHSTEP").outputs[0]
            h.bsdf(Alpha=h.math("MAXIMUM", a, 0.02))


def flesh(name, deep, light, rough=0.38, scale=1.0, bump=0.5, coat=0.35, sss=0.15, radius=0.004):
    """Wet living tissue with mottled colour, fibres and fine bumps. Scale is features per metre / 100."""
    m = M(name)
    v = m.coords("Object")
    big = m.noise(v, 45 * scale, 6, 0.6, 0.4)
    fine = m.noise(v, 420 * scale, 6, 0.6)
    m.bsdf(Base_Color=m.ramp(big, (0.3, deep), (0.72, light)),
           Roughness=m.n("ShaderNodeMapRange", {"Value": fine, "To Min": rough - 0.1, "To Max": rough + 0.18}).outputs[0],
           Subsurface_Weight=sss, Subsurface_Radius=(1.0, 0.25, 0.15), Subsurface_Scale=radius, Coat_Weight=coat, Coat_Roughness=0.16,
           Normal=m.bump(fine, bump, 0.0006, m.bump(big, bump * 0.7, 0.002)))
    return m.m


def heart(scale=0.42, dead=None, frame=8):
    """The detailed heart, front towards -Y, centred on its muscle. dead = 0..1 spreads the dying patch past the
    blockage; set it later through the "Dead" value nodes. Scene frames 0 to 20 are one heartbeat."""
    root, meshes, _ = load("heart-a")
    bpy.context.scene.frame_set(frame)
    piv = bpy.data.objects.new("HeartPivot", None)
    bpy.context.scene.collection.objects.link(piv)
    root.parent = piv
    root.location = (0, 0, -3.27)
    piv.scale = (scale,) * 3
    for mat in {s.material for o in meshes for s in o.material_slots}:
        h = M.__new__(M)
        h.m, h.t = mat, mat.node_tree
        h.p = next(n for n in h.t.nodes if n.type == "BSDF_PRINCIPLED")
        v = h.n("ShaderNodeTexCoord", object=piv).outputs["Object"]
        fine = h.noise(v, 260, 7, 0.62)
        fib = h.noise(h.n("ShaderNodeMapping", {"Vector": v, "Rotation": (0, 0.7, 0), "Scale": (210, 210, 26)}).outputs[0], 1, 5)
        if mat.name.startswith("blinn"):
            img = next(n for n in h.t.nodes if n.type == "TEX_IMAGE").outputs[0]
            col = h.mix(0.62, img, h.ramp(h.noise(v, 14, 6, 0.6, 0.5), (0.3, (0.30, 0.055, 0.04)), (0.7, (0.62, 0.17, 0.12))), "OVERLAY")
            col = h.mix(h.math("MULTIPLY", fib, 0.35), col, (0.25, 0.02, 0.018))
            if dead is not None:
                # The patch fed by the front artery: front, left, lower part of the muscle.
                d = h.n("ShaderNodeVectorMath", {0: h.n("ShaderNodeVectorMath", {0: v, 1: (0.045, -0.075, -0.035)}, operation="SUBTRACT").outputs[0],
                                                 1: (15.5, 11, 12.5)}, operation="MULTIPLY").outputs[0]
                r = h.math("ADD", h.n("ShaderNodeVectorMath", {0: d}, operation="LENGTH").outputs["Value"], h.math("MULTIPLY", h.math("SUBTRACT", h.noise(v, 30, 8, 0.65), 0.5), 1.1))
                dn = h.n("ShaderNodeValue", name="Dead")
                dn.outputs[0].default_value = dead
                r = h.math("ADD", r, h.math("MULTIPLY", h.math("SUBTRACT", 1.0, dn.outputs[0]), 1.15))
                k = h.n("ShaderNodeMapRange", {"Value": r, "From Min": 1.08, "From Max": 0.62}, interpolation_type="SMOOTHSTEP").outputs[0]
                bad = h.ramp(h.noise(v, 38, 7, 0.65), (0.32, (0.022, 0.009, 0.016)), (0.62, (0.085, 0.03, 0.045)), (0.8, (0.23, 0.13, 0.12)))
                col = h.mix(k, col, bad)
            h.bsdf(Base_Color=col, Roughness=h.n("ShaderNodeMapRange", {"Value": fine, "To Min": 0.26, "To Max": 0.5}).outputs[0],
                   Normal=h.bump(fib, 0.35, 0.0016, h.bump(fine, 0.3, 0.0012)), Coat_Weight=0.5, Coat_Roughness=0.13, Metallic=0.0,
                   Subsurface_Weight=0.12, Subsurface_Radius=(1, .25, .15), Subsurface_Scale=0.012)
        else:
            c = {"arteries": ((0.33, 0.012, 0.012), (0.56, 0.05, 0.035)), "veins": ((0.06, 0.018, 0.05), (0.14, 0.05, 0.10))}.get(mat.name, ((0.5, 0.36, 0.28), (0.7, 0.55, 0.42)))
            h.bsdf(Base_Color=h.ramp(h.noise(v, 60, 5), (0.35, c[0]), (0.7, c[1])), Roughness=0.3, Metallic=0.0, Coat_Weight=0.5, Coat_Roughness=0.1,
                   Normal=h.bump(fine, 0.2, 0.001), Subsurface_Weight=0.1, Subsurface_Radius=(1, .25, .15), Subsurface_Scale=0.01)
    return piv, meshes


class Coronaries:
    """The heart's own arteries made see-through, with red blood cells streaming along every branch.

    The middle line of each branch is found from the mesh: points at equal distance from the inlet form rings, and
    the ring centres are the line. The rings belong to the mesh, so the stream follows the heartbeat."""
    RING = 0.0022

    def __init__(self, meshes, count=1900, seed=5):
        import heapq
        import numpy as np
        self.np = np
        self.o = [o for o in meshes if o.material_slots[0].material.name.startswith("arteries")]
        co, ed = self.read(edges=True)
        k, inv = np.unique(co.round(5), axis=0, return_inverse=True)
        self.inv, n = inv.ravel(), len(k)
        self.count = np.bincount(self.inv, minlength=n)
        ed = np.unique(np.sort(self.inv[ed], axis=1), axis=0)
        ed = ed[ed[:, 0] != ed[:, 1]]
        L = np.linalg.norm(k[ed[:, 0]] - k[ed[:, 1]], axis=1)
        near = [[] for _ in range(n)]
        for (a, b), l in zip(ed.tolist(), L.tolist()):
            near[a].append((b, l))
            near[b].append((a, l))
        dist, isl = np.full(n, np.inf), np.full(n, -1)
        aorta = np.array((0.0, 0.0, 0.10))                         # arteries start where the great vessels leave the heart
        order = np.argsort(np.linalg.norm(k - aorta, axis=1))
        num = 0
        for r in order.tolist():
            if isl[r] >= 0:
                continue
            dist[r], isl[r], q = 0.0, num, [(0.0, r)]
            while q:
                d, a = heapq.heappop(q)
                if d > dist[a]:
                    continue
                for b, l in near[a]:
                    if d + l < dist[b]:
                        dist[b], isl[b] = d + l, num
                        heapq.heappush(q, (d + l, b))
            num += 1
        band = (dist / self.RING).astype(int)
        # One node per connected piece of each ring.
        same = (band[ed[:, 0]] == band[ed[:, 1]])
        p, e = np.arange(n), ed[same]
        while True:
            q = p.copy()
            np.minimum.at(q, e[:, 0], p[e[:, 1]])
            np.minimum.at(q, e[:, 1], p[e[:, 0]])
            q = q[q]
            if (q == p).all():
                break
            p = q
        _, self.node = np.unique(p, return_inverse=True)
        N = self.node.max() + 1
        self.size = np.bincount(self.node, minlength=N)
        nb = np.zeros(N, int)
        nb[self.node] = band
        up = ed[~same]
        a, b = self.node[up[:, 0]], self.node[up[:, 1]]
        flip = nb[a] > nb[b]
        a[flip], b[flip] = b[flip], a[flip].copy()
        kids, parent = [[] for _ in range(N)], np.full(N, -1)
        pair, c = np.unique(np.stack([a, b], 1), axis=0, return_counts=True)
        for (x, y), _c in sorted(zip(pair.tolist(), c.tolist()), key=lambda z: -z[1]):
            if parent[y] < 0 and nb[x] < nb[y]:
                parent[y] = x
                kids[x].append(y)
        self.mid = np.array([parent[x] >= 0 and len(kids[x]) == 1 for x in range(N)])
        self.par = np.maximum(parent, 0)
        self.kid = np.array([z[0] if z else 0 for z in kids])
        C, R = self.centres(k)
        self.R = np.minimum(R, 0.006)
        below = np.ones(N)
        for x in np.argsort(-nb):
            if parent[x] >= 0:
                below[parent[x]] += below[x]
        rng = np.random.default_rng(seed)
        roots = [x for x in range(N) if parent[x] < 0 and below[x] > 12]
        w = np.array([below[x] for x in roots])
        self.path = []
        for x in rng.choice(roots, 420, p=w / w.sum()):
            line = [x]
            while kids[line[-1]]:
                z = kids[line[-1]]
                pw = np.array([below[i] for i in z])
                line.append(z[rng.choice(len(z), p=pw / pw.sum())])
            if len(line) > 6:
                self.path.append(np.array(line))
        ln = np.array([len(x) for x in self.path])
        self.which = rng.choice(len(self.path), count, p=ln / ln.sum())
        self.s0, self.len = rng.random(count) * ln[self.which], ln[self.which]
        self.off = rng.normal(size=(count, 3))
        self.off /= np.linalg.norm(self.off, axis=1)[:, None]
        self.off *= rng.random(count)[:, None] ** 0.5 * 0.34
        self.pace = 1.15 - 0.9 * np.linalg.norm(self.off, axis=1)  # faster in the middle
        cm = M("StreamCell")
        cm.bsdf(Base_Color=(0.50, 0.012, 0.010), Roughness=0.3, Coat_Weight=0.4, Coat_Roughness=0.15, Emission_Color=(0.7, 0.02, 0.015, 1), Emission_Strength=0.25)
        # All cells are one mesh, moved together each frame. A light shape: each is only a few pixels wide.
        m, prof = 14, [(0.0, 0.055), (0.22, 0.075), (0.36, 0.13), (0.46, 0.10), (0.5, 0.0), (0.46, -0.10), (0.36, -0.13), (0.22, -0.075), (0.0, -0.055)]
        self.cv = np.array([(x * math.cos(2 * math.pi * i / m), x * math.sin(2 * math.pi * i / m), z) for x, z in prof for i in range(m)])
        fs = np.array([(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(prof) - 1) for j in range(m)])
        nv = len(self.cv)
        me = bpy.data.meshes.new("Stream")
        me.from_pydata(np.zeros((count * nv, 3)).tolist(), [], (fs[None] + np.arange(count)[:, None, None] * nv).reshape(-1, 4).tolist())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(cm.m)
        self.me, self.ob = me, bpy.data.objects.new("Stream", me)
        bpy.context.scene.collection.objects.link(self.ob)
        self.ang, self.rate = rng.uniform(0, 6.28, (count, 2)), rng.uniform(-1.5, 1.5, (count, 2))
        for mat in {o.material_slots[0].material for o in self.o}:
            h = M.__new__(M)
            h.m, h.t = mat, mat.node_tree
            h.p = next(x for x in h.t.nodes if x.type == "BSDF_PRINCIPLED")
            edge = h.n("ShaderNodeLayerWeight", {"Blend": 0.35}).outputs["Facing"]
            h.bsdf(Alpha=h.n("ShaderNodeMapRange", {"Value": edge, "From Min": 0.2, "From Max": 0.85, "To Min": 0.16, "To Max": 0.95}).outputs[0], Base_Color=(0.62, 0.05, 0.035), Subsurface_Weight=0.0)

    def nearest(self, p):
        """The middle-line point closest to world position p."""
        k = self.weld(self.read())
        return int(self.np.linalg.norm(self.centres(k)[0] - self.np.array(p), axis=1).argmin())

    def weld(self, co):
        np = self.np
        return np.stack([np.bincount(self.inv, co[:, i], len(self.count)) for i in range(3)], 1) / self.count[:, None]

    def flow(self, t, moved, block=None, held=0.0):
        """Put every cell where it is after the stream has moved `moved` metres. With `block` (a middle-line point),
        cells on that artery stop after `held` metres and the vessel beyond the block runs empty."""
        np = self.np
        co = self.read()
        C, _ = self.centres(self.weld(co))
        for _ in range(3):                                         # even out ring-to-ring jitter
            C = np.where(self.mid[:, None], 0.5 * C + 0.25 * (C[self.par] + C[self.kid]), C)
        self.C = C
        far, end = np.full(len(self.s0), float(moved)), self.len - 1.001
        if block is not None:
            at = np.array([next(iter(np.flatnonzero(p == block)), -1) for p in self.path])[self.which]
            far, end = np.where(at > 0, held, far), np.where(at > 0, np.maximum(at, 1.0), end)
        s = (self.s0 + far / self.RING * self.pace) % end
        i, f = s.astype(int), (s % 1)[:, None]
        a = np.array([self.path[w][j] for w, j in zip(self.which, i)])
        b = np.array([self.path[w][j + 1] for w, j in zip(self.which, i)])
        rad = self.R[a] * (1 - f[:, 0]) + self.R[b] * f[:, 0]
        size = np.minimum(rad * 1.12, 0.0023) * np.clip(np.minimum(s, self.len - 1 - s) / 2, 0.01, 1)
        P = C[a] * (1 - f) + C[b] * f + self.off * rad[:, None]
        u, v = (self.ang + self.rate * t * 2).T
        z = np.stack([np.cos(u) * np.sin(v), np.sin(u) * np.sin(v), np.cos(v)], 1)
        x = np.cross(z, np.where(np.abs(z[:, :1]) < 0.8, [[1.0, 0, 0]], [[0, 1.0, 0]]))
        x /= np.linalg.norm(x, axis=1)[:, None]
        y = np.cross(z, x)
        c = self.cv
        V_ = P[:, None] + size[:, None, None] * (c[None, :, :1] * x[:, None] + c[None, :, 1:2] * y[:, None] + c[None, :, 2:] * z[:, None])
        self.me.vertices.foreach_set("co", V_.reshape(-1).astype(np.float32))
        self.me.update()


    def read(self, edges=False):
        """World positions of every artery vertex at the current heartbeat."""
        np = self.np
        upd()
        dg = bpy.context.evaluated_depsgraph_get()
        out, es, n = [], [], 0
        for o in self.o:
            e = o.evaluated_get(dg)
            m = e.to_mesh()
            c = np.empty(len(m.vertices) * 3, np.float32)
            m.vertices.foreach_get("co", c)
            mw = np.array(e.matrix_world)
            out.append(c.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
            if edges:
                x = np.empty(len(m.edges) * 2, int)
                m.edges.foreach_get("vertices", x)
                es.append(x.reshape(-1, 2) + n)
            n += len(m.vertices)
            e.to_mesh_clear()
        return (np.concatenate(out), np.concatenate(es)) if edges else np.concatenate(out)

    def centres(self, k):
        np = self.np
        C = np.stack([np.bincount(self.node, k[:, i], len(self.size)) for i in range(3)], 1) / self.size[:, None]
        R = np.bincount(self.node, np.linalg.norm(k - C[self.node], axis=1), len(self.size)) / self.size
        return C, R
def ribs(bone_scale=0.0468, cut=None):
    """Only the rib cage and spine, standing on z=0 at person size. `cut` = empty whose unit sphere opens the bone."""
    root, meshes, arm = load("skeleton")
    root.scale = (bone_scale,) * 3
    root.location = (0, 0, 3.24 * bone_scale)
    keep = []
    for o in meshes:
        if o.material_slots[0].material.name.startswith(("Ribcage", "Bone_Proc")):
            keep.append(o)
        else:
            o.hide_render = True
    m = M("Bone")
    v = m.coords("Object", 1)
    n = m.noise(v, 1.6, 8, 0.6)
    m.bsdf(Base_Color=m.ramp(n, (0.3, (0.52, 0.33, 0.23)), (0.6, (0.75, 0.6, 0.46))), Roughness=0.42, Coat_Weight=0.3, Coat_Roughness=0.2,
           Subsurface_Weight=0.15, Subsurface_Scale=0.01, Subsurface_Radius=(1, .5, .3), Normal=m.bump(m.noise(v, 12, 8), 0.35, 0.02))
    if cut:
        w = m.n("ShaderNodeTexCoord", object=cut).outputs["Object"]
        d = m.n("ShaderNodeVectorMath", {0: w}, operation="LENGTH").outputs["Value"]
        d = m.math("ADD", d, m.math("MULTIPLY", m.math("SUBTRACT", m.noise(w, 9, 3), 0.5), 0.12))
        back = m.n("ShaderNodeNewGeometry").outputs["Backfacing"]
        base = m.p.inputs["Base Color"].links[0].from_socket
        m.bsdf(Alpha=m.math("GREATER_THAN", d, 1.0), Base_Color=m.mix(back, base, (0.25, 0.03, 0.025)))
    for o in keep:
        o.material_slots[0].material = m.m
    return root, keep


def blob(name, loc, size, mat, seed=0, amount=0.012, sub=6):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
    o = bpy.context.object
    o.name = name
    from mathutils import noise
    for vv in o.data.vertices:
        p = vv.co.copy()
        vv.co = V((p.x * size[0], p.y * size[1], p.z * size[2])) + p * amount * noise.fractal(p * 2.2 + V((seed * 7.1, 0, 0)), 0.8, 2.0, 5)
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    o.location = loc
    o.data.materials.append(mat)
    return o


# ---------- the street ----------
def street(turn=0.0, hdr="urban_street_03", strength=1.6, sun_dir=(-0.45, 0.55, -0.7), sun_power=2.6):
    hdri(hdr, turn, strength)
    if sun_power:
        sun(sun_dir, sun_power)
    pave = pbr("Paving", "large_grey_tiles", 2.4)
    road = pbr("Road", "asphalt_02", 3.0, (0.8, 0.8, 0.82))
    brick = pbr("Brick", "red_brick_03", 1.5)
    stone = pbr("Stone", "concrete_floor_02", 1.6, (0.95, 0.93, 0.88))
    box("Pavement", (-1.45, -12, -0.2), (1.62, 60, 0), pave)
    y = -12.0
    while y < 50:                                  # kerb stones
        box("Kerb", (-1.62, y, -0.3), (-1.46, y + 0.905, 0.004), stone, 0.012)
        y += 0.915
    box("Road", (-9, -12, -0.4), (-1.6, 60, -0.13), road)
    box("Wall", (1.62, -12, -0.1), (1.86, 45, 0.92), brick)
    y = -12.0
    while y < 45:
        box("Coping", (1.57, y, 0.92), (1.91, y + 0.595, 0.99), stone, 0.012)
        y += 0.6


def render(path):
    s = bpy.context.scene
    s.render.filepath = str(path)
    s.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def points(meshes):
    """World-space vertices of posed meshes."""
    upd()
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in meshes:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        out += [e.matrix_world @ v.co for v in me.vertices]
        e.to_mesh_clear()
    return out


def pain(r, q=None, eyes=17, jaw=9):
    """Squeezed eyes, brows pulled down and together, mouth stretched. q = how the head is turned from facing -Y."""
    q = q or Quaternion()
    x, up, fwd = q @ V((1, 0, 0)), q @ V((0, 0, 1)), q @ V((0, -1, 0))
    r.rot("jaw", x, jaw)
    for s, k in (("l", 1), ("r", -1)):
        r.rot(f"eyelid_{s}", x, eyes)
        r.shift(f"eyebrow_{s}", up * -0.011 - x * k * 0.008 + fwd * 0.003)
        r.shift(f"mouth_{s}", up * -0.012 - x * k * 0.002)


def head_points(r, meshes, count, seed=1):
    """Random points on the head: position, normal, scanned colour, and the head's up, forward and side axes."""
    import numpy as np
    upd()
    rng = np.random.default_rng(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    pos = {n: np.array(r.pos(n)) for n in ("head", "head_end", "eye_l", "eye_r")}
    up = pos["head_end"] - pos["head"]
    up /= np.linalg.norm(up)
    eye = (pos["eye_l"] + pos["eye_r"]) / 2
    side = pos["eye_l"] - pos["eye_r"]
    side = side - up * side.dot(up)
    side /= np.linalg.norm(side)
    fwd = np.cross(side, up)                       # out of the face
    if fwd.dot(eye - pos["head"]) < 0:
        fwd = -fwd
    o = meshes[0]
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    mw = np.array(e.matrix_world)
    co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    tv = np.empty(len(me.loop_triangles) * 3, int)
    tl = tv.copy()
    me.loop_triangles.foreach_get("vertices", tv)
    me.loop_triangles.foreach_get("loops", tl)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    T, U = co[tv.reshape(-1, 3)], uv[tl.reshape(-1, 3)]
    e.to_mesh_clear()
    ctr = T.mean(1) - eye
    ok = (ctr @ up > -0.075) & (np.linalg.norm(ctr, axis=1) < 0.26)
    T, U = T[ok], U[ok]
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ar = np.linalg.norm(cr, axis=1)
    pick = rng.choice(len(T), count, p=ar / ar.sum())
    a, b = rng.random((2, count))
    f = a + b > 1
    a[f], b[f] = 1 - a[f], 1 - b[f]
    w = np.stack([1 - a - b, a, b], 1)[..., None]
    P, u, N = (T[pick] * w).sum(1), (U[pick] * w).sum(1), cr[pick] / ar[pick, None]
    im = next(x.image for x in o.material_slots[0].material.node_tree.nodes if x.type == "TEX_IMAGE" and x.image and "baseColor" in x.image.name)
    im = im.copy()                                  # a small copy: reading the 8K scan as floats needs a gigabyte
    im.scale(1024, 1024)
    W, H = im.size
    px = np.empty(W * H * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    c = px.reshape(H, W, 4)[(u[:, 1] % 1 * (H - 1)).astype(int), (u[:, 0] % 1 * (W - 1)).astype(int), :3]
    C = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return P, N, C, eye, up, fwd, side, rng


def pin(o, r, bone="head"):
    """Attach an object, built in world space at the current pose, to a bone."""
    o.parent, o.parent_type, o.parent_bone = r.a, "BONE", r.b[bone].name
    upd()
    o.matrix_world = Matrix.Identity(4)
    upd()


def hair(r, meshes, count=26000, length=0.017, seed=1):
    """Grow short strands over the scanned hair, coloured by the scan, and pin them to the head bone."""
    import numpy as np
    P, N, C, eye, up, fwd, side, rng = head_points(r, meshes, count * 4, seed)
    q = P - eye
    z, y = q @ up, q @ fwd
    keep = (C.max(1) < 0.13) & ((z > 0.038) | ((y < -0.055) & (z > -0.06)))
    P, N, C = P[keep][:count], N[keep][:count], C[keep][:count]
    n, K = len(P), 6
    top = np.clip((N @ up) * 1.4, 0, 1)[:, None]
    flow = top * (fwd * 0.8 + side * 0.5) + (1 - top) * (-up * 1.0 - fwd * 0.55)
    flow += rng.normal(0, 0.24, (n, 3))
    flow -= N * (flow * N).sum(1)[:, None]
    flow /= np.linalg.norm(flow, axis=1)[:, None]
    L = length * (0.45 + 0.75 * top[:, 0]) * rng.uniform(0.6, 1.15, n)
    t = np.linspace(0, 1, K)[None, :, None]
    lift = 0.42 * top[:, 0] + 0.16
    pts = P[:, None] - N[:, None] * 0.0008 + flow[:, None] * (L[:, None, None] * t) + N[:, None] * ((L * lift)[:, None, None] * (t * 1.25 - t ** 2 * 0.75))
    cu = bpy.data.hair_curves.new("Hair")
    cu.add_curves([K] * n)
    cu.attributes["position"].data.foreach_set("vector", pts.reshape(-1).astype(np.float32))
    ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    ra.data.foreach_set("value", np.tile(np.linspace(0.000055, 0.000015, K), n).astype(np.float32))
    ca = cu.attributes.new("tone", "FLOAT_COLOR", "CURVE")
    ca.data.foreach_set("color", np.concatenate([C, np.ones((n, 1))], 1).reshape(-1).astype(np.float32))
    m = M("HairStrand")
    col = m.n("ShaderNodeAttribute", attribute_name="tone").outputs["Color"]
    hb = m.n("ShaderNodeBsdfHairPrincipled", {"Color": m.mix(0.55, col, (0.016, 0.008, 0.005)), "Roughness": 0.38, "Radial Roughness": 0.45, "Random Roughness": 0.2}, parametrization="COLOR")
    m.t.links.new(hb.outputs[0], next(x for x in m.t.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
    cu.materials.append(m.m)
    ho = bpy.data.objects.new("Hair", cu)
    bpy.context.scene.collection.objects.link(ho)
    pin(ho, r)
    return ho


# ---------- time ----------
def ss(t, a, b):
    """0 before a, 1 after b, smooth between."""
    x = min(max((t - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def path(t, *keys):
    """Smooth value through (time, vector) keys."""
    keys = [(k, V(v)) for k, v in keys]
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b:
            return p.lerp(q, ss(t, a, b))
    return keys[-1][1]


def sway(t, amount=0.006, seed=0):
    """Hand-held camera drift."""
    from mathutils import noise
    return V([noise.noise(V((t * 0.9 + i * 11.3, seed * 5.7, i))) + 0.35 * noise.noise(V((t * 2.7 + i * 3.1, seed, i + 9))) for i in range(3)]) * amount


def aim_camera(cam, loc, at, focus=None, lens=None):
    cam.location = loc
    upd()
    look(cam, at)
    cam.data.dof.focus_distance = max((V(focus if focus is not None else at) - V(loc)).length, 0.02)
    if lens:
        cam.data.lens = lens
