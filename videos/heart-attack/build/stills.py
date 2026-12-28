"""Key stills. python stills.py <shot> out.png [--w 1080] [--samples 128] [--threads 0]"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import *


def s1_walk(a):
    """Line 1: he walks towards us and his chest opens to show the beating heart."""
    street(a.turn)
    root, meshes, arm = person("man-walking", 20)
    r = Rig(arm)
    c = r.pos("spine_03")
    print("SPINE", c, "NECK", r.pos("neck"), "SHO", r.pos("upperarm_l"), r.pos("upperarm_r"))
    hair(r, meshes)
    e = bpy.data.objects.new("Open", None)
    bpy.context.scene.collection.objects.link(e)
    mid = V((c.x + 0.012, c.y - 0.10, 1.32))
    e.location, e.scale = mid, (0.165, 0.2, 0.195)
    skin_material(meshes, e)
    hole = bpy.data.objects.new("Hole", None)
    bpy.context.scene.collection.objects.link(hole)
    hole.location, hole.scale = (c.x + 0.012, c.y - 0.13, 1.30), (0.078, 0.13, 0.098)
    rb, keep = ribs(cut=hole)
    rb.location += V((c.x, c.y - 0.03, 0.0))
    piv, hm = heart(0.50)
    piv.location = (c.x + 0.012, c.y - 0.05, 1.30)
    lung = flesh("Lung", (0.42, 0.16, 0.15), (0.66, 0.34, 0.31), 0.45, 1, 0.5)
    for s in (-1, 1):
        blob("Lung", (c.x + s * 0.094, c.y + 0.012, 1.325), (0.042, 0.058, 0.125), lung, s, 0.004)
    dark = flesh("Dark", (0.05, 0.008, 0.007), (0.13, 0.02, 0.016), 0.5, 1, 0.5, 0.2, 0)
    blob("Back", (c.x, c.y + 0.045, 1.31), (0.135, 0.04, 0.19), dark, 4, 0.004)
    area((c.x - 0.5, c.y - 1.2, 1.7), mid, 0.4, 22, (1, 0.93, 0.86))
    camera((c.x - 0.25, c.y - 2.1, 1.30), (c.x, c.y, 1.23), 45, 2.0, focus=mid)


def s3_heart(a):
    """Line 4: inside the chest, the arteries on the heart."""
    flat_world((0.02, 0.006, 0.005), 0.6)
    piv, hm = heart(1.0, dead=a.dead)
    lung = flesh("Lung", (0.33, 0.10, 0.09), (0.56, 0.24, 0.21), 0.4, 0.22, 0.22)
    blob("LungR", (-0.262, 0.05, 0.05), (0.13, 0.17, 0.36), lung, 1, 0.012, 7)
    blob("LungL", (0.222, 0.075, 0.10), (0.13, 0.17, 0.35), lung, 2, 0.012, 7)
    dia = flesh("Diaphragm", (0.20, 0.03, 0.025), (0.42, 0.09, 0.07), 0.4, 0.5, 0.6)
    blob("Diaphragm", (0, 0.05, -0.36), (0.42, 0.34, 0.20), dia, 3, 0.03, 7)
    shell = flesh("Shell", (0.06, 0.008, 0.007), (0.13, 0.018, 0.015), 0.62, 0.3, 0.35, 0.05, 0)
    blob("Shell", (0, 0.45, 0.0), (0.62, 0.22, 0.8), shell, 5, 0.02, 7)
    area((-0.45, -0.8, 0.65), (0, 0, 0), 0.35, 22, (1, 0.9, 0.82))
    area((0.65, -0.25, 0.25), (0.05, 0, -0.02), 0.2, 9, (1, 0.62, 0.5))
    area((0.0, -0.75, -0.5), (0, 0, -0.05), 0.4, 3.5, (0.75, 0.85, 1))
    camera((0.13, -0.98, 0.06), (0.012, 0, -0.018), 82, 5.6, focus=(0.03, -0.09, 0))


def s2_grab(a):
    """Line 2: the pain hits and he grips his chest."""
    street(a.turn)
    root, meshes, arm = person("man-walking", 33)
    skin_material(meshes)
    r = Rig(arm)
    r.freeze()
    for n, d in (("spine_01", 7), ("spine_02", 7), ("spine_03", 6), ("neck", 6)):
        r.rot(n, (1, 0, 0), d)
    r.rot("head", (1, 0, 0), -4)
    r.rot("head", (0, 1, 0), 7)
    lean = Quaternion((1, 0, 0), math.radians(20))
    c = r.pos("spine_03")
    at = lambda x, y, z: c + lean @ V((x, y, z))
    r.rot("shoulder_r", (0, 1, 0), 6)
    r.rot("shoulder_l", (0, 1, 0), -6)
    print("R", r.limb("upperarm_r", "lowerarm_r", "hand_r", at(-0.035, -0.150, -0.015), at(-0.45, -0.10, -0.50)))
    r.hand("r", lean @ V((0.95, -0.02, 0.22)), lean @ V((0.12, 1, 0.05)))
    r.curl("r", (34, 58, 42))
    print("L", r.limb("upperarm_l", "lowerarm_l", "hand_l", at(0.30, -0.13, -0.37), at(0.6, 0.35, -0.3)))
    r.hand("l", (-0.15, -0.5, -0.85), (-0.95, 0.1, 0.1))
    r.curl("l", (55, 65, 45))
    pain(r, Quaternion((1, 0, 0), math.radians(22)))
    hair(r, meshes)
    f = r.pos("head")
    area((f.x - 0.9, f.y - 1.3, 1.9), f, 0.7, 16, (1, 0.94, 0.88))
    if a.face:
        camera(f + V((-0.1, -0.62, -0.0)), f + V((0, -0.05, 0.05)), 50, 8)
    else:
        camera((f.x - 0.40, f.y - 1.20, 1.30), (f.x + 0.0, f.y + 0.05, 1.43), 56, 2.2, focus=f + V((0, -0.08, 0)))


def cell_mesh():
    """A red blood cell: a disc, dimpled on both sides, 1 unit across."""
    prof = []
    for i in range(25):
        x = i / 24
        t = 0.5 * math.sqrt(max(1 - x * x, 0)) * (0.207 + 2.003 * x * x - 1.123 * x ** 4)
        prof.append((x * 0.5, t * 0.62))
    pts = prof + [(x, -z) for x, z in reversed(prof[:-1])]
    n, vs, fs = 40, [], []
    for x, z in pts:
        vs += [(x * math.cos(2 * math.pi * k / n), x * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    for i in range(len(pts) - 1):
        fs += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    me = bpy.data.meshes.new("Cell")
    me.from_pydata(vs, [], fs)
    me.polygons.foreach_set("use_smooth", [True] * len(fs))
    import bmesh
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(me)
    b.free()
    return me


def s4_artery(a):
    """Line 6: inside the artery. The plaque has torn, and a clot plugs what was left of the channel."""
    import random
    from mathutils import noise
    rnd = random.Random(4)
    flat_world((0.05, 0.008, 0.006), 0.5)
    Y0, Y1, N, K, PY = -3.0, 16.0, 420, 420, 5.6
    top = math.radians(72)                          # the side of the wall still open

    def wall(th, y):
        d = math.atan2(math.sin(th - top), math.cos(th - top))
        side = 0.5 - 0.5 * math.cos(min(abs(d) / math.pi, 1) * math.pi)          # 0 at the open side, 1 opposite
        plaque = math.exp(-((y - PY) / 2.0) ** 4) * side ** 0.8
        p = V((math.cos(th) * 1.4, math.sin(th) * 1.4, y * 0.9))
        lump = noise.fractal(p * 1.3, 0.9, 2.0, 4)
        fold = 0.022 * math.sin(th * 17 + 1.5 * noise.noise(V((y * 0.5, th, 0)))) + 0.05 * noise.noise(p * 0.8)
        zig = math.pi + top + 0.20 * math.sin(y * 3.1) + 0.12 * noise.noise(V((y * 4, 3, 1)))
        dc = abs(math.atan2(math.sin(th - zig), math.cos(th - zig)))
        w = 0.27 * max(1 - ((y - PY + 1.75) / 1.25) ** 2, 0) ** 0.5
        crack = max(0, 1 - dc / w) if w > 0.02 else 0
        lip = math.exp(-((dc - w) / 0.07) ** 2) if w > 0.02 else 0
        r = 1 + fold * (1 - plaque) - plaque * (1.02 + 0.13 * lump) + min(crack * 2.2, 1) * 0.24 - lip * 0.055
        return max(r, 0.04), plaque, min(crack * 2.5, 1)

    vs, fs, pl, cr = [], [], [], []
    for j in range(N):
        y = Y0 + (Y1 - Y0) * j / (N - 1)
        for k in range(K):
            th = 2 * math.pi * k / K
            r, q, c = wall(th, y)
            vs.append((r * math.cos(th), y, r * math.sin(th)))
            pl.append(q)
            cr.append(c)
    for j in range(N - 1):
        fs += [(j * K + k, j * K + (k + 1) % K, (j + 1) * K + (k + 1) % K, (j + 1) * K + k) for k in range(K)]
    me = bpy.data.meshes.new("Artery")
    me.from_pydata(vs, [], fs)
    me.polygons.foreach_set("use_smooth", [True] * len(fs))
    for n, d in (("plaque", pl), ("crack", cr)):
        me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", d)
    o = bpy.data.objects.new("Artery", me)
    bpy.context.scene.collection.objects.link(o)
    m = M("ArteryWall")
    v = m.coords("Object")
    at = lambda n: m.n("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]
    n1, n2 = m.noise(v, 2.2, 8, 0.62, 0.6), m.noise(v, 22, 8, 0.6)
    red = m.ramp(n1, (0.3, (0.36, 0.045, 0.035)), (0.7, (0.66, 0.19, 0.14)))
    fat = m.ramp(n1, (0.28, (0.62, 0.36, 0.12)), (0.5, (0.80, 0.58, 0.25)), (0.75, (0.90, 0.76, 0.46)))
    vein = m.n("ShaderNodeTexVoronoi", {"Vector": m.n("ShaderNodeVectorMath", {0: v, 1: m.n("ShaderNodeTexNoise", {"Vector": v, "Scale": 1.6, "Detail": 4}).outputs["Color"]}, operation="ADD").outputs[0], "Scale": 1.5}, feature="DISTANCE_TO_EDGE").outputs[0]
    red = m.mix(m.ramp(vein, (0.0, 0.55), (0.035, 0.0)), red, (0.28, 0.01, 0.015))
    k = m.n("ShaderNodeMapRange", {"Value": m.math("ADD", at("plaque"), m.math("MULTIPLY", m.math("SUBTRACT", n1, 0.5), 0.5)), "From Min": 0.12, "From Max": 0.42}, interpolation_type="SMOOTHSTEP").outputs[0]
    col = m.mix(k, red, fat)
    col = m.mix(at("crack"), col, m.ramp(n2, (0.35, (0.20, 0.012, 0.01)), (0.62, (0.55, 0.12, 0.04)), (0.75, (0.85, 0.55, 0.2))))
    m.bsdf(Base_Color=col, Roughness=m.n("ShaderNodeMapRange", {"Value": n2, "To Min": 0.22, "To Max": 0.46}).outputs[0], Coat_Weight=0.5, Coat_Roughness=0.1,
           Subsurface_Weight=0.25, Subsurface_Radius=(1, .35, .15), Subsurface_Scale=0.12, Normal=m.bump(n2, 0.35, 0.03, m.bump(n1, 0.3, 0.08)))
    me.materials.append(m.m)

    # The clot: a dark, stringy jelly wedged in the remaining gap.
    g = M("Clot")
    v = g.coords("Object")
    n1, n2 = g.noise(v, 3.5, 8, 0.65, 0.8), g.noise(v, 26, 8, 0.65)
    g.bsdf(Base_Color=g.ramp(n1, (0.3, (0.07, 0.004, 0.006)), (0.6, (0.24, 0.012, 0.012)), (0.78, (0.42, 0.07, 0.05))), Roughness=0.26, Coat_Weight=0.6, Coat_Roughness=0.08,
           Subsurface_Weight=0.2, Subsurface_Radius=(1, .15, .1), Subsurface_Scale=0.08, Normal=g.bump(n2, 0.5, 0.04, g.bump(n1, 0.5, 0.12)))
    gap = V((math.cos(top) * 0.55, 0, math.sin(top) * 0.55))
    blob("Clot", (gap.x * 1.0, PY - 0.75, gap.z * 1.0), (0.80, 1.0, 0.66), g.m, 3, 0.35, 7)
    blob("Clot", (gap.x * 0.1 - 0.12, PY - 1.45, gap.z * 0.1 - 0.02), (0.40, 0.62, 0.34), g.m, 9, 0.25, 6)

    cellm = M("RedCell")
    oi = cellm.n("ShaderNodeObjectInfo").outputs["Random"]
    cv = cellm.coords("Object")
    cellm.bsdf(Base_Color=cellm.ramp(oi, (0.0, (0.30, 0.008, 0.008)), (1.0, (0.52, 0.03, 0.022))), Roughness=0.34, Coat_Weight=0.25, Coat_Roughness=0.2, Subsurface_Weight=0.35,
               Subsurface_Radius=(1, .2, .1), Subsurface_Scale=0.06, Normal=cellm.bump(cellm.noise(cv, 9, 5), 0.18, 0.02))
    cm = cell_mesh()
    cm.materials.append(cellm.m)
    cam = V((0.10, 1.05, 0.22))

    def cell(p, size):
        o = bpy.data.objects.new("Cell", cm)
        bpy.context.scene.collection.objects.link(o)
        o.location, o.scale = p, (size, size, size * rnd.uniform(0.9, 1.15))
        o.rotation_euler = [rnd.uniform(0, 6.28) for _ in range(3)]

    placed = []
    tries = 0
    while len(placed) < 95 and tries < 60000:       # cells jam up behind the clot
        tries += 1
        y = PY - 1.2 - 3.2 * rnd.random() ** 1.3
        th, rr = rnd.uniform(0, 6.28), math.sqrt(rnd.random())
        size = rnd.uniform(0.21, 0.25)
        lim = wall(th, y)[0] - size * 0.42
        p = V((rr * lim * math.cos(th), y, rr * lim * math.sin(th)))
        off = math.hypot(p.x - cam.x, p.z - cam.z)
        if lim < 0.12 or (p - cam).length < 0.75 or p.y < cam.y + 0.3:
            continue
        if y < PY - 1.7 and (off < 0.55 and rnd.random() < 0.95 or rnd.random() < 0.45):   # keep a clear view of the clot
            continue
        if any((p - q).length < (size + z) * 0.36 for q, z in placed):
            continue
        placed.append((p, size))
        cell(p, size)
    print("CELLS", len(placed))

    # Fibrin: fine pale strands that net the cells into the clot.
    fm = M("Fibrin")
    fm.bsdf(Base_Color=(0.80, 0.62, 0.48), Roughness=0.35, Subsurface_Weight=0.3, Subsurface_Scale=0.03, Coat_Weight=0.3)
    cu = bpy.data.curves.new("Fibrin", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 0.0062, 2
    for i in range(170):
        y = PY - 1.55 + rnd.gauss(0, 0.32)
        p0 = V((gap.x * 0.75 + rnd.gauss(0, 0.36), y - 0.25, gap.z * 0.6 + rnd.gauss(0, 0.34)))
        dr = V((rnd.gauss(0, 1), rnd.gauss(0, 0.45), rnd.gauss(0, 1))).normalized()
        L = rnd.uniform(0.35, 1.0)
        sp = cu.splines.new("POLY")
        sp.points.add(27)
        for j, pt in enumerate(sp.points):
            t = j / 27 - 0.5
            q = p0 + dr * L * t
            q += V((noise.noise(q * 2.5 + V((i, 0, 0))), noise.noise(q * 2.5 + V((0, i, 0))), noise.noise(q * 2.5 + V((0, 0, i))))) * 0.13
            h = math.hypot(q.x, q.z)
            lim = wall(math.atan2(q.z, q.x), q.y)[0] - 0.01
            if h > lim:
                q.x, q.z = q.x * lim / h, q.z * lim / h
            pt.co = (*q, 1)
            pt.radius = 0.5 + 0.9 * abs(math.sin(i)) * (1 - abs(2 * t))
    fo = bpy.data.objects.new("Fibrin", cu)
    bpy.context.scene.collection.objects.link(fo)
    cu.materials.append(fm.m)

    area((0.45, 0.9, 0.62), (-0.05, PY - 1.5, -0.1), 0.3, 34, (1, 0.93, 0.85))
    area((-0.6, 1.6, 0.35), (0, PY - 1, 0), 0.2, 9, (1, 0.72, 0.58))
    area((0.6, 2.6, -0.35), (0, PY - 1, 0.1), 0.2, 6, (1, 0.6, 0.45))
    camera(cam, (0.0, PY - 1, -0.02), 27, 4.0, focus=(0, PY - 1.9, 0))
    bpy.context.scene.camera.data.dof.aperture_fstop = 0.35


def s6_cpr(a):
    """Line 11: a passer-by pushes on the centre of his chest."""
    street(a.turn)
    # He lies on his back across the pavement, head to the left of frame.
    root, vm, arm = person("man-walking", 33)
    skin_material(vm)
    r = Rig(arm)
    r.freeze()
    for s, k in (("l", 1), ("r", -1)):
        h = r.pos(f"upperleg_{s}")
        r.limb(f"upperleg_{s}", f"lowerleg_{s}", f"foot_{s}", (h.x + k * 0.05, 0.03, 0.09), (h.x + k * 0.3, -1, 0.5))
        u = r.pos(f"upperarm_{s}")
        r.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", (u.x + k * 0.24, 0.02, u.z - 0.46), (u.x + k * 0.6, 0.3, u.z - 0.2))
        r.hand(s, (k * 0.25, -0.02, -1), (-k * 0.35, -0.95, 0))
    r.rot("head", (0, 0, 1), -14)
    for s in "lr":
        r.rot(f"eyelid_{s}", (1, 0, 0), 30)
    r.rot("jaw", (1, 0, 0), 5)
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = Matrix(((0, 0, -1), (1, 0, 0), (0, -1, 0))).to_quaternion()
    upd()
    P = points(vm)
    z = sorted(p.z for p in P)[len(P) // 200]
    ch = r.pos("spine_03")
    root.location = V((-0.12 - ch.x, 0.0 - ch.y, -z + 0.0))
    upd()
    ch = r.pos("spine_03")
    # Pushed-in chest under the hands.
    P = [p for p in points(vm) if abs(p.x - ch.x - 0.085) < 0.05 and abs(p.y - ch.y) < 0.04]
    chest = V((ch.x + 0.085, ch.y, max(p.z for p in P)))
    print("CHEST", chest)

    r2, em, ea = person("man-eric")
    skin_material(em)
    e = Rig(ea)
    e.freeze()
    for n, d in (("spine_01", 16), ("spine_02", 15), ("spine_03", 11)):
        e.rot(n, (1, 0, 0), d)
    e.rot("hip", (1, 0, 0), 22)
    e.rot("neck", (1, 0, 0), -6)
    e.rot("head", (1, 0, 0), -14)
    for s, k in (("l", 1), ("r", -1)):
        h = e.pos(f"upperleg_{s}")
        L = (e.pos(f"lowerleg_{s}") - h).length
        e.aim(f"upperleg_{s}", f"lowerleg_{s}", h + V((k * 0.10, -0.42, -0.90)) * L)
        n = e.pos(f"lowerleg_{s}")
        e.aim(f"lowerleg_{s}", f"foot_{s}", n + V((-k * 0.05, 1, -0.02)))
        f = e.pos(f"foot_{s}")
        e.aim(f"foot_{s}", f"ball_{s}", f + V((0, 0.8, -0.6)))
    for s, k in (("l", 1), ("r", -1)):               # a serious face, not the scan's half smile
        e.shift(f"mouth_{s}", (-k * 0.004, 0, -0.009))
        e.shift(f"eyebrow_{s}", (-k * 0.004, 0, -0.005))
    sh = (e.pos("upperarm_l") + e.pos("upperarm_r")) / 2
    kn = min(e.pos("lowerleg_l").z, e.pos("lowerleg_r").z)
    r2.location += V((chest.x - sh.x, chest.y + 0.05 - sh.y, 0.065 - kn))
    upd()
    print("SHO", e.pos("upperarm_l"), "KNEE", e.pos("lowerleg_l"))
    for s, k, lift in (("r", -1, 0.045), ("l", 1, 0.075)):
        t = chest + V((k * 0.012, 0.055, lift))
        print("reach", s, e.limb(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", t, e.pos(f"upperarm_{s}") + V((k * 1.0, 0.4, -0.5))))
        e.hand(s, (-k * 0.42, -0.9, -0.12), (0, -0.1, -1))
        e.curl(s, (8, 14, 10))
    hair(r, vm)
    hair(e, em, seed=2)
    area((-1.1, -1.4, 2.0), (0, 0, 0.6), 0.8, 26, (1, 0.94, 0.88))
    camera((0.42, -1.85, 0.98), (-0.02, 0.05, 0.50), 35, 2.8, focus=(chest.x, chest.y - 0.05, chest.z + 0.1))


SHOTS = {"walk": s1_walk, "grab": s2_grab, "heart": s3_heart, "artery": s4_artery, "cpr": s6_cpr}
if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("shot", choices=SHOTS)
    p.add_argument("out")
    p.add_argument("--w", type=int, default=1080)
    p.add_argument("--samples", type=int, default=128)
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--turn", type=float, default=0)
    p.add_argument("--dead", type=float)
    p.add_argument("--face", action="store_true")
    a = p.parse_args()
    reset(a.w, a.w * 16 // 9, a.samples, a.threads)
    SHOTS[a.shot](a)
    if a.shot in ("artery", "heart"):       # tissue scenes: deep bounces cost hours and change little
        c = bpy.context.scene.cycles
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.adaptive_threshold = 5, 3, 3, 0.04
    render(a.out)
