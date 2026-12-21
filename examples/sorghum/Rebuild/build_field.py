import bpy, bmesh, os, math, csv, random, sys, time
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from math import sin, cos, radians, pi, tau
import numpy as np

root = Path(__file__).resolve().parents[1]
os.chdir(root)
output = root / "Rebuilt"
output.mkdir(exist_ok=True)
design_file = output / "Panicle designs.csv"
if not design_file.exists():
    design_file = root / "Panicle designs.csv"
trial = "trial" in sys.argv
bpy.ops.wm.open_mainfile(
    filepath=str(root / "assets/tillers.blend"),
    load_ui=False,
    use_scripts=False,
)
s = bpy.context.scene
s.name = "02   Full field | 33 plots"


def load_csv(path, key):
    with open(path) as f:
        return {r[key]: r for r in csv.DictReader(f)}


profiles = load_csv("data/Genotypes.csv", "plot")
designs = load_csv(design_file, "plant_id")
Z = Vector((0, 0, 1))
X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))


def material(name, col, rough=0.55):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*col, 1)
    m.use_nodes = True
    shader = m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*col, 1)
    shader.inputs["Roughness"].default_value = rough
    return m


mats = []


def shade(name, rgb, rough=0.55):
    mats.append(material(name, rgb, rough))
    return len(mats) - 1


stem = shade("Panicle | rachis", (0.232, 0.247, 0.054))
straw = shade("Panicle | branch", (0.32, 0.228, 0.068))
chaff = shade("Panicle | companion", (0.42, 0.282, 0.107))
husk = {}
for k, v in {
    "tan": (0.29, 0.145, 0.045),
    "dark": (0.05, 0.018, 0.012),
    "purple": (0.092, 0.021, 0.026),
    "straw": (0.48, 0.323, 0.13),
    "red": (0.25, 0.048, 0.018),
}.items():
    husk[k] = shade("Glume | " + k, v, 0.63)
grains = {}
for k, v in {
    "cream": (0.75, 0.558, 0.301),
    "brown": (0.236, 0.071, 0.025),
    "russet": (0.353, 0.094, 0.029),
    "gold": (0.636, 0.309, 0.067),
}.items():
    grains[k] = [
        shade("Kernel | " + k + " " + str(i), tuple(c * scale for c in v), 0.425)
        for i, scale in enumerate([0.65, 0.84, 1, 1.14])
    ]


def basis(d):
    u = d.cross(Z if abs(d.z) < 0.94 else X).normalized()
    return u, d.cross(u)


rings = {
    n: [(cos(tau * i / n), sin(tau * i / n)) for i in range(n)]
    for n in [3, 4, 5, 6, 7, 8, 9, 10]
}


class Mesh:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.colors = []
        self.kernels = 0

    def tube(self, points, radii, color, n=4):
        offset = len(self.verts)
        d = (points[-1] - points[0]).normalized()
        u, v = basis(d)
        for i, (p, r) in enumerate(zip(points, radii)):
            if len(points) > 2:
                d = (
                    points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
                ).normalized()
                v = d.cross(u).normalized()
                u = v.cross(d)
            self.verts.extend(tuple(p + r * (x * u + y * v)) for x, y in rings[n])
            if i:
                base = offset + (i - 1) * n
                for a in range(n):
                    b = (a + 1) % n
                    self.faces.append((base + a, base + b, base + b + n, base + a + n))
                self.colors.extend([color] * n)

    def grain(self, p, d, u, r, color, glume, high):
        self.kernels += 1
        v = d.cross(u)
        n = 8 if high else 5
        offset = len(self.verts)
        sections = (
            [
                (0, 0.12),
                (0.47, 0.69),
                (1.35, 1),
                (2.05, 0.89),
                (2.45, 0.53),
                (2.55, 0.06),
            ]
            if high
            else [(0, 0.19), (0.9, 0.89), (1.91, 0.94), (2.45, 0.3)]
        )
        for i, (z, w) in enumerate(sections):
            center = p + d * (z * r)
            self.verts.extend(
                tuple(center + (u * x + v * (y * 0.82)) * (r * w)) for x, y in rings[n]
            )
            if i:
                base = offset + (i - 1) * n
                for a in range(n):
                    b = (a + 1) % n
                    self.faces.append((base + a, base + b, base + b + n, base + a + n))
                self.colors.extend([color if i > 1 else glume] * n)
        base = len(self.verts) - n
        self.faces.append(tuple(range(base, base + n)))
        self.colors.append(color)
        for sign in [-1, 1]:
            a = len(self.verts)
            for z, w, h in [
                (0, 0.08, 0.08),
                (0.9, 0.78, 0.64),
                (1.65, 0.61, 0.84),
                (2.22, 0.02, 0.78),
            ]:
                mid = p + d * (z * r) + v * (sign * h * r)
                self.verts.extend(
                    (
                        tuple(mid - u * (w * r) - v * (sign * w * r * 0.43)),
                        tuple(mid + v * (sign * 0.09 * r)),
                        tuple(mid + u * (w * r) - v * (sign * w * r * 0.43)),
                    )
                )
            for j in range(3):
                for k in range(2):
                    b = a + 3 * j + k
                    face = (b, b + 1, b + 4, b + 3)
                    self.faces.append(face if sign == -1 else face[::-1])
                    self.colors.append(glume)

    def finish(self, name):
        m = bpy.data.meshes.new(name)
        m.from_pydata(self.verts, [], self.faces)
        for mat in mats:
            m.materials.append(mat)
        m.polygons.foreach_set("material_index", np.array(self.colors, dtype=np.int32))
        m.polygons.foreach_set("use_smooth", np.ones(len(self.faces), dtype=bool))
        m["kernel_count"] = self.kernels
        m.update()
        return m


def build(r, section):
    plot = r["plot"]
    high = plot in ["G04", "G05", "G06"]
    rng = random.Random(720 * int(plot[1:]) + section)
    rand = rng.uniform
    color = grains[r["model_palette"]]
    glume = husk[
        {
            "Black": "dark",
            "Red": "red",
            "Purple": "purple",
            "Purple / Red": "purple",
            "Straw": "straw",
            "Sienna": "red",
        }.get(r["grin_glume"], "dark" if plot == "G04" else "tan")
    ]
    awn = {"Short": 0.005, "Long": 0.015}.get(r["grin_awn"], 0)
    L = float(r["model_panicle_cm"]) / 100
    R = float(r["model_spread_radius_cm"]) / 100
    form = r["model_form"]
    loose = form in ["effuse", "drooping", "open", "loose oval"]
    droop = form in ["drooping", "effuse"]
    m = Mesh()
    h = L * 0.25
    m.tube(
        [-Z * 0.001, Z * (h + 0.0004)],
        [0.0036 - 0.00069 * section, 0.00291 - 0.00069 * section],
        stem,
        9,
    )
    levels = 4 if L >= 0.33 or plot == "G06" else 3
    for level in range(levels):
        tier = levels * section + level
        branches = rng.randint(3, 5) if loose else rng.randint(4, 6)
        if plot == "G06":
            branches = 6
        for b in range(branches):
            t = (tier + rand(0.02, 0.54)) / (4 * levels)
            a = tier * 2.39996 + tau * (b + rand(-0.12, 0.12)) / branches
            radial = Vector((cos(a), sin(a), 0))
            lateral = Vector((-sin(a), cos(a), 0))
            origin = Z * (L * t - section * h)
            width = {
                "oval": 0.37 + 0.63 * sin(pi * t) ** 0.62,
                "loose oval": 0.44 + 0.56 * sin(pi * t) ** 0.7,
                "pendant": 0.61 + 0.39 * sin(pi * t) ** 0.75,
                "column": 0.93 - 0.22 * t,
                "pyramid": 1.04 - 0.91 * t,
                "tapered": 0.94 - 0.69 * t,
                "open": 1 - 0.52 * t,
            }.get(form, 1 - 0.65 * t)
            length = R * width * rand(0.66, 1.02) * min(1, (1 - t) * 8 + 0.12)
            forward = min(L * rand(0.12, 0.28), L * (1 - t) * 0.79)
            if form == "pendant":
                length *= 0.73 + 0.17 * sin(pi * t)
                forward *= 0.77
            if droop:
                forward *= 0.44
            hang = length * rand(0.78, 1.62) if droop else length * rand(0.04, 0.24)
            side = rand(-0.21, 0.21) * length

            def point(f):
                return (
                    origin
                    + radial * length * (f * (1.43 - 0.43 * f))
                    + Z * (forward * f - hang * f * f)
                    + lateral * side * f * f
                )

            pts = [point(k / 8) for k in range(9)]
            m.tube(
                pts,
                [0.00081 - 0.00048 * k / 8 for k in range(9)],
                stem if t < 0.6 else straw,
                5,
            )
            for j in range(3 if loose else 2, 9):
                p = pts[j]
                d = (p - pts[j - 1]).normalized()
                side = (-1) ** j
                shoot = (
                    d * 0.79
                    + side * lateral * rand(0.23, 0.84)
                    + radial * rand(0.04, 0.47)
                    + Z * rand(-0.17, 0.22)
                ).normalized()
                if j == 8:
                    shoot = d
                q = p + shoot * rand(0.002, 0.008)
                m.tube([p, q], [0.00043, 0.00031], straw, 4)
                u, v = basis(shoot)
                spin = rand(0, tau)
                count = rng.randint(4, 6) if not loose else rng.randint(3, 5)
                if plot == "G06":
                    count += 1
                step = rand(0.0028, 0.0041)
                m.tube([q, q + shoot * (step * (count - 1))], [0.00035, 0.00019], straw)
                for k in range(count):
                    knot = q + shoot * (k * step)
                    spin += rand(2.64, 3.44)
                    outward = u * cos(spin) + v * sin(spin)
                    axis = (
                        (shoot + outward * rand(0.5, 1.02)).normalized()
                        if k < count - 1
                        else shoot
                    )
                    cross = axis.cross(outward).normalized()
                    rad = rand(0.00161, 0.00216)
                    m.grain(knot, axis, cross, rad, rng.choice(color), glume, high)
                    if awn and rng.random() < 0.76:
                        m.tube(
                            [
                                knot + axis * rad,
                                knot + axis * (0.004 + awn * rand(0.74, 1.26)),
                            ],
                            [0.000105, 0.000025],
                            glume,
                            3,
                        )
                    if high or k == count - 1:
                        for direction in [-1, 1] if k == count - 1 else [-1]:
                            tip = knot + (outward * direction * 0.002 + shoot * 0.0018)
                            m.tube([knot, tip], [0.00022, 0.00015], straw, 3)
                            m.tube(
                                [
                                    tip,
                                    tip + shoot * 0.0017,
                                    tip + shoot * 0.0042 + outward * direction * 0.0006,
                                ],
                                [0.00013, 0.00049, 0.000025],
                                chaff if glume == husk["tan"] else glume,
                                4,
                            )
    return m.finish(plot + " | panicle tier " + str(section + 1))


plots = ["G06"] if trial else list(profiles)
heads = {}
for plot in plots:
    heads[plot] = [build(profiles[plot], j) for j in range(4)]
    print("Built", plot, sum(m["kernel_count"] for m in heads[plot]), flush=True)
anchors = {}
for m in list(bpy.data.meshes):
    if m.get("kernel_count") is not None or m.name[:3] not in plots or m.name[-1] not in "01H":
        continue
    tiller = m.name.endswith("H")
    split = 1421 if tiller else 4561
    end = 706 if tiller else 1751
    v = np.array([p.co[:] for p in m.vertices])
    base = Vector(v[end - 9 : end].mean(0))
    centers = v[split : split + 84].reshape(12, 7, 3)[:, :6].mean(1)
    direction = centers[-1] - centers[0]
    anchors[m.name] = (base, math.atan2(direction[1], direction[0]))
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.delete(bm, geom=list(bm.verts)[split:], context="VERTS")
    bm.to_mesh(m)
    bm.free()
    m.update()
    assert len(m.vertices) == split
subjects = {}
for ob in list(s.objects):
    if ob.type != "MESH" or ob.data.name not in anchors:
        continue
    tiller = ob.data.name.endswith("H")
    pid = ob.get("parent_plant_id") if tiller else ob["plant_id"]
    row = designs[pid]
    plot = row["plot"]
    cfg = profiles[plot]
    rng = random.Random(ob.name if tiller else int(row["seed"]))
    base, azimuth = anchors[ob.data.name]
    scale = ob.scale.x
    length = float(row["proposed_length_cm"]) / 100
    radius = float(row["proposed_radius_cm"]) / 100
    bend = float(row["proposed_bend_deg"])
    if tiller:
        length *= rng.uniform(0.57, 0.8)
        radius *= rng.uniform(0.55, 0.79)
        bend += rng.uniform(-9, 9)
    ob["head_length_cm"] = length * 100
    ob["head_radius_cm"] = radius * 100
    ob["head_bend_deg"] = bend
    azimuth += rng.uniform(-0.11, 0.11)
    factor = length * 100 / float(cfg["model_panicle_cm"]) / scale
    spread = radius * 100 / float(cfg["model_spread_radius_cm"]) / scale
    start = base.copy()
    points = [base.copy()]
    for j, m in enumerate(heads[plot]):
        section = bpy.data.objects.new(ob.name + " | head " + str(j + 1), m)
        ob.users_collection[0].objects.link(section)
        section.parent = ob
        section.location = start
        section.rotation_mode = "QUATERNION"
        fraction = [0.58, 0.79, 0.98, 1.15][j]
        bend_angle = radians(bend * fraction + rng.uniform(-1.6, 1.6))
        frame = Quaternion(Z, azimuth) @ Quaternion(Y, bend_angle)
        section.rotation_quaternion = frame @ Quaternion(Z, rng.uniform(0, tau))
        section.scale = (
            spread * rng.uniform(0.96, 1.04),
            spread * rng.uniform(0.96, 1.04),
            factor,
        )
        section.pass_index = ob.pass_index
        section["parent_plant_id"] = pid
        section["organ"] = "panicle"
        section["is_tiller"] = tiller
        section["tier"] = j + 1
        start = start + (frame @ Z) * (length * 0.25 / scale)
        points.append(start.copy())
    if not tiller:
        subjects[pid] = (ob, points, azimuth)
print("Main plants", len(subjects), flush=True)
bpy.context.view_layer.update()
focus = bpy.data.scenes.new("01   IS 6705 | panicle study")
focus.collection.children.link(bpy.data.collections["G06 • IS 6705"])
focus.collection.children.link(bpy.data.collections["Site"])
focus.world = s.world


def camera(scene, name, pos, target, lens, stop):
    data = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, data)
    scene.collection.objects.link(cam)
    cam.location = pos
    cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
    data.lens = lens
    data.clip_start = 0.005
    data.clip_end = 250
    data.dof.use_dof = True
    data.dof.focus_distance = (target - pos).length
    data.dof.aperture_fstop = stop
    data.dof.aperture_blades = 9
    data.display_size = 0.08
    return cam


def macro(pid, name, side=1):
    ob, pts, azimuth = subjects[pid]
    center = ob.matrix_world @ pts[2]
    a = azimuth + ob.rotation_euler.z
    view = Vector((sin(a) * side, -cos(a) * side, 0.44)).normalized()
    target = center - Vector((0, 0, 0.019))
    return camera(focus, name, target + view * 1.03, target, 84, 10)


focus.camera = macro("G06_R1_P01", "01   IS 6705 | grain and branches", -1)
macro("G06_R1_P08", "02   IS 6705 | second plant", -1)
camera(
    focus,
    "03   IS 6705 | plot",
    Vector((-4.6, -9.7, 1.5)),
    Vector((0, -5.25, 1.22)),
    46,
    14,
)
for scene in [s, focus]:
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.resolution_x = 1680
    scene.render.resolution_y = 1120
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.15
    scene.render.filepath = "//Sorghum_render_"
    scene.view_layers[0].use_pass_object_index = True
    scene.view_layers[0].use_pass_z = True
# Environment
world = s.world.node_tree
sky = world.nodes.new("ShaderNodeTexSky")
sky.location = (-450, 180)
sky.sun_elevation = radians(51)
sky.sun_rotation = radians(34)
sky.sun_disc = False
sky.aerosol_density = 1.45
bg = world.nodes.get("Background")
world.links.new(sky.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = 0.14
sun = bpy.data.objects["Afternoon sun"]
sun.data.energy = 4.3
sun.data.angle = radians(0.85)
sun.data.color = (1, 0.893, 0.737)
for k, clr in [
    ("Soil", (0.24, 0.138, 0.08)),
    ("Culm", (0.22, 0.30, 0.067)),
    ("Blades", (0.138, 0.27, 0.039)),
]:
    bpy.data.materials[k].diffuse_color = (*clr, 1)
back = bpy.data.objects["Backdrop • hide for sensors"]
back.data.materials[0] = bpy.data.materials["Soil"]
for item in back.data.uv_layers.active.data:
    item.uv *= 65
# Give blades a thin translucent component and a little plant-to-plant variation.
nodes = bpy.data.materials["Blades"].node_tree
shader = nodes.nodes["Principled BSDF"]
source = shader.inputs["Base Color"].links[0].from_socket
mix = nodes.nodes.new("ShaderNodeMixRGB")
mix.blend_type = "MULTIPLY"
mix.inputs[2].default_value = (0.68, 0.87, 0.43, 1)
mix.location = (-365, 470)
info = nodes.nodes.new("ShaderNodeObjectInfo")
info.location = (-610, 665)
nodes.links.new(info.outputs["Random"], mix.inputs[0])
nodes.links.new(source, mix.inputs[1])
nodes.links.new(mix.outputs[0], shader.inputs["Base Color"])
trans = nodes.nodes.new("ShaderNodeBsdfTranslucent")
trans.location = (0, -410)
nodes.links.new(mix.outputs[0], trans.inputs[0])
thin = nodes.nodes.new("ShaderNodeMixShader")
thin.location = (370, 20)
thin.inputs[0].default_value = 0.155
nodes.links.new(shader.outputs[0], thin.inputs[1])
nodes.links.new(trans.outputs[0], thin.inputs[2])
nodes.nodes["Material Output"].location = (590, 20)
nodes.links.new(thin.outputs[0], nodes.nodes["Material Output"].inputs[0])
# Low field boundary and distant ridges, outside the planted plots.
site = bpy.data.collections["Site"]
rng = random.Random(107)
earth = material("Pasture | distant grasses", (0.126, 0.149, 0.035))
boundary = material("Headland | dry grass", (0.225, 0.178, 0.061))
for mat in (earth, boundary):
    tree = mat.node_tree
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 12
    noise.inputs["Detail"].default_value = 6
    noise.location = (-570, 80)
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-310, 80)
    for e, mult in zip(ramp.color_ramp.elements, [0.16, 1.52]):
        e.color = tuple(c * mult for c in mat.diffuse_color[:3]) + (1,)
    tree.links.new(noise.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], tree.nodes["Principled BSDF"].inputs[0])


def landscape(name, vs, fs, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", np.ones(len(fs), dtype=bool))
    obj = bpy.data.objects.new(name, me)
    site.objects.link(obj)
    return obj


def ridge(a, f):
    length = 30 + 95 * f
    return Vector(
        (
            cos(a) * length,
            sin(a) * length,
            -0.19
            + f
            * (
                4.3
                + 2.6 * sin(a * 5 + 1.5 * f)
                + 1.2 * cos(13 * a - 3 * f)
                + 0.55 * sin(24 * a + f)
            ),
        )
    )


vs = []
fs = []
for j in range(25):
    for k in range(360):
        vs.append(tuple(ridge(k * pi / 180, j / 24)))
        if j:
            a = (j - 1) * 360 + k
            b = (j - 1) * 360 + (k + 1) % 360
            fs.append((a, a + 360, b + 360, b))
landscape("Beyond the trial | low hills", vs, fs, earth)
earth.node_tree.nodes["Principled BSDF"].inputs[
    "Specular IOR Level"
].default_value = 0.08
# Match short stubble to the relief of the soil.
ground = bpy.data.objects["Raised rows and alleys"]
from mathutils.bvhtree import BVHTree

bvh = BVHTree.FromObject(ground, bpy.context.evaluated_depsgraph_get())
vs = []
fs = []
for i in range(13500):
    x, y = rng.uniform(-26, 26), rng.uniform(-9.8, 9.8)
    p = bvh.ray_cast(Vector((x, y, 1)), Vector((0, 0, -1)))[0]
    if p is None:
        continue
    for j in range(rng.randrange(1, 5)):
        a = rng.uniform(0, tau)
        h = rng.uniform(0.017, 0.081)
        d = Vector((cos(a), sin(a), 0))
        w = Vector((-sin(a), cos(a), 0)) * rng.uniform(0.0007, 0.0023)
        b = p + Z * h * 0.39 + d * h * 0.22
        k = len(vs)
        vs.extend(
            [
                tuple(p - w - Z * 0.001),
                tuple(p + w - Z * 0.001),
                tuple(b + w),
                tuple(b - w),
                tuple(p + d * h + Z * rng.uniform(0.001, 0.038)),
            ]
        )
        fs.extend([(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)])
landscape("Dry stubble | surface litter", vs, fs, boundary)

rng = random.Random(458)
clrs = [
    (0.019, 0.041, 0.008),
    (0.047, 0.085, 0.016),
    (0.078, 0.132, 0.024),
    (0.107, 0.142, 0.029),
    (0.036, 0.079, 0.015),
    (0.16, 0.176, 0.036),
]
mats = []
for i, rgb in enumerate(clrs):
    mat = bpy.data.materials.new("Hedgerow | foliage %d" % i)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*rgb, 1)
    bs.inputs["Roughness"].default_value = 0.88
    bs.inputs["Specular IOR Level"].default_value = 0.08
    mats.append(mat)


def direction():
    a = rng.random() * tau
    z = rng.uniform(-1, 1)
    r = (1 - z * z) ** 0.5
    return Vector((r * cos(a), r * sin(a), z))


trees = []
for tree in range(9):
    vs = []
    fs = []
    colors = []
    for b in range(17):
        a = b * 2.4
        h = rng.uniform(0.1, 0.9)
        w = 0.28 * sin(pi * h) ** 0.6
        center = Vector((w * cos(a), w * sin(a), h))
        for i in range(10):
            p = center + direction() * rng.uniform(0.02, 0.19)
            r = rng.uniform(0.07, 0.18)
            shade = rng.choice([1, 2, 3, 4]) if h > 0.5 else rng.choice([0, 1, 4])
            for k in range(62):
                norm = direction()
                c = p + norm * (r * rng.uniform(0.42, 1.1))
                x = direction() * rng.uniform(0.022, 0.065)
                y = x.cross(norm).normalized() * rng.uniform(0.026, 0.074)
                j = len(vs)
                vs.extend([tuple(c - x), tuple(c - y), tuple(c + x), tuple(c + y)])
                fs.append((j, j + 1, j + 2, j + 3))
                colors.append(shade if rng.random() < 0.72 else rng.randrange(6))
    me = bpy.data.meshes.new("Shelterbelt foliage %d" % tree)
    me.from_pydata(vs, [], fs)
    for ma in mats:
        me.materials.append(ma)
    me.polygons.foreach_set("material_index", np.array(colors, dtype=np.int32))
    me.update()
    trees.append(me)
for i in range(455):
    a = rng.uniform(0, tau)
    f = rng.uniform(0.15, 0.31)
    length = 30 + 95 * f
    if sin(11 * a) + cos(5 * a) < -0.84:
        continue
    z = -0.19 + f * (
        4.3
        + 2.6 * sin(a * 5 + 1.5 * f)
        + 1.2 * cos(13 * a - 3 * f)
        + 0.55 * sin(24 * a + f)
    )
    ob = bpy.data.objects.new("Far hedgerow", rng.choice(trees))
    site.objects.link(ob)
    ob.location = (cos(a) * length, sin(a) * length, z - 0.2)
    h = rng.uniform(1.7, 4.8) * (0.85 + 0.25 * sin(17 * a))
    ob.scale = (h, h, h)
    ob.rotation_euler.z = a * 3
    ob.display_type = "BOUNDS"

# Six seconds, 24 fps, four integration steps per frame.
frames = np.arange(0, 145, 3)
t = np.arange(577) / 96


def response(frequency, damping, phase):
    speed = (
        3.4 * np.exp(-(((t - 1.38 - phase) / 0.52) ** 2))
        + 2.8 * np.exp(-(((t - 3.05 - phase) / 0.56) ** 2))
        + 2 * np.exp(-(((t - 4.04 - phase) / 0.37) ** 2))
    )
    load = (speed / 3.4) ** 2 * (1 + 0.10 * np.sin(14 * t + phase * 8))
    w = tau * frequency
    dt = 1 / 96
    x = v = 0.0
    out = []
    for i, F in enumerate(load):
        if i % 12 == 0:
            out.append(x)
        v += (w * w * (F - x) - 2 * damping * w * v) * dt
        x += v * dt
    return np.array(out) * np.clip((6 - frames / 24) / 0.65, 0, 1) ** 2


for sc in [s, focus]:
    sc.frame_start = 1
    sc.frame_end = 145
    sc.render.fps = 24
    sc.sync_mode = "FRAME_DROP"
    sc.gravity = (0, 0, -9.81)
    sc.timeline_markers.new("Still air", frame=1)
    sc.timeline_markers.new("Gust", frame=36)
    sc.timeline_markers.new("Second gust", frame=80)
    sc.timeline_markers.new("Recovery", frame=115)
    sc["peak_wind_m_s"] = 3.4
    sc["wind_model"] = "Damped bending modes, estimated parameters, baked keys"
for pid, (ob, _, _) in subjects.items():
    rng = random.Random(pid)
    height = ob["synthetic_height_m"]
    freq = rng.uniform(0.83, 1.18) * (1.8 / height) ** 0.62
    phase = 0.19 * sin(ob.location.x * 0.83 + ob.location.y * 0.39) + rng.uniform(
        -0.044, 0.044
    )
    displacement = response(freq, 0.33, phase)
    amplitude = rng.uniform(0.013, 0.022) * (height / 1.9) ** 0.65
    yaw = ob.rotation_euler.z
    for f, value in zip(frames, displacement):
        angle = amplitude * value
        direction = 0.28 - yaw + 0.065 * sin(f * 0.15 + phase)
        ob.rotation_euler.x = -angle * sin(direction)
        ob.rotation_euler.y = angle * cos(direction)
        for axis in [0, 1]:
            ob.keyframe_insert(data_path="rotation_euler", index=axis, frame=int(f) + 1)


def twist(v, axis, angle):
    co = np.cos(angle)
    si = np.sin(angle)
    return (
        v * co
        + np.cross(axis, v) * si
        + axis * (v * axis).sum(axis=-1, keepdims=True) * (1 - co)
    )


def flex(blade, rib, bend, roll):
    n, width, _ = blade.shape
    along = np.linspace(0, 1, n)
    mid = blade[:, width // 2].copy()
    width_dir = blade[:, -1] - blade[:, 0]
    width_dir /= np.maximum(1e-7, np.linalg.norm(width_dir, axis=1, keepdims=True))
    steps = np.diff(mid, axis=0)
    angles = (along[1:] ** 1.45 * bend)[:, None]
    new_steps = twist(steps, width_dir[1:], angles)
    center = np.vstack((mid[0], mid[0] + np.cumsum(new_steps, axis=0)))
    if center[:, 2].min() < 0.012 and center[:, 2].min() < mid[:, 2].min():
        return
    tangent = np.gradient(center, axis=0)
    tangent /= np.maximum(1e-7, np.linalg.norm(tangent, axis=1, keepdims=True))
    for grid in [blade, rib]:
        if grid is None:
            continue
        offset = grid - mid[:, None, :]
        offset = twist(
            offset, width_dir[:, None, :], (along**1.45 * bend)[:, None, None]
        )
        grid[:] = center[:, None, :] + twist(
            offset, tangent[:, None, :], (along**1.6 * roll)[:, None, None]
        )


seen = set()
for obj in list(s.objects):
    if (
        obj.type != "MESH"
        or obj.data.name[:3] not in plots
        or obj.get("class") not in ["sorghum", "tiller"]
    ):
        continue
    mesh = obj.data
    if mesh.name in seen:
        continue
    seen.add(mesh.name)
    rng = random.Random(mesh.name)
    obj.shape_key_add(name="Rest | gravity")
    original = np.array([v.co[:] for v in mesh.vertices])
    main = obj.get("class") == "sorghum"
    for index in range(2):
        coords = original.copy()
        if main:
            leaves = coords[2031:3802].reshape(11, 23, 7, 3)
            ribs = coords[3802:4561].reshape(11, 23, 3, 3)
        else:
            leaves = coords[-715:].reshape(11, 13, 5, 3)
            ribs = [None] * 11
        for j in range(index, 11, 2):
            flex(
                leaves[j],
                ribs[j],
                rng.uniform(0.095, 0.245) * rng.choice([-1, 1]),
                rng.uniform(-0.43, 0.43),
            )
        key = obj.shape_key_add(name="Wind | blades " + str(index + 1), from_mix=False)
        key.data.foreach_set("co", coords.astype("f").ravel())
        key.slider_min = -1
        key.slider_max = 2
        for f, value in zip(
            frames, response(rng.uniform(1.35, 2.5), 0.21, rng.uniform(-0.24, 0.24))
        ):
            key.value = float(value)
            key.keyframe_insert(data_path="value", frame=int(f) + 1)
print("Wind baked", len(seen), "leaf meshes", flush=True)
for sc in [s, focus]:
    sc.frame_set(1)

bpy.context.window.scene = focus
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            v = area.spaces.active
            v.clip_end = 350
            v.clip_start = 0.003
            v.camera = focus.camera
            v.use_local_camera = False
            v.overlay.show_overlays = False
            v.shading.type = "SOLID"
            v.shading.color_type = "MATERIAL"
            v.shading.show_cavity = True
            v.shading.cavity_type = "WORLD"
            v.region_3d.view_perspective = "CAMERA"
            v.region_3d.view_camera_zoom = 7
            v.region_3d.view_distance = 1.03
            v.region_3d.view_location = (
                focus.camera.location
                + focus.camera.rotation_euler.to_matrix() @ Vector((0, 0, -1.03))
            )
            v.region_3d.view_rotation = focus.camera.rotation_euler.to_quaternion()
if not trial:
    assert len(subjects) == 1056
    bpy.data.texts.new("Panicle designs.csv").write(design_file.read_text())
    bpy.data.texts.new("Start here").write("""SORGHUM | Panicle studies
Scene 01 opens on G06, IS 6705. F12 renders the close-up with packed textures.
Use the scene selector to switch to 02 for all 33 plots and the original cameras.
Each main plant has four linked panicle sections, parented to the stem.
Each section carries branches, racemes, kernels and glumes. G04-G06 include
extra detail on lateral spikelet companions. The 1,056 different arrangements
use synthetic variation in length, spread, inclination and branch orientation.
Shape and color follow the guide. Dimensions are design targets and the kernel
counts are illustrative. The field and tiller records describe the base model.
Press Space to play 6 seconds of baked wind at 24 fps. Main stalks use a\ndamped spring response to gusts at their rooted bases. Each head follows its\nstem. Linked leaves flex and twist in two groups relative to the original\ngravity-shaped rest pose. Mechanical values are assumed. No live collisions.
""")
    bpy.ops.wm.save_as_mainfile(
        filepath=str(output / "Sorghum Field.blend"), compress=True
    )
if trial or "render" in sys.argv:
    focus.render.resolution_percentage = 50 if trial else 85
    focus.cycles.samples = 6 if trial else 18
    focus.render.filepath = (
        str(output / "Still.png") if trial else str(output / "Sorghum preview.png")
    )
    bpy.ops.render.render(scene=focus.name, write_still=True)
    
    if trial:
        focus.frame_set(40)
        focus.render.filepath = str(output / "Gust.png")
        bpy.ops.render.render(scene=focus.name, write_still=True)
        focus.camera = bpy.data.objects["03   IS 6705 | plot"]
        focus.render.filepath = str(output / "Study plot.png")
        bpy.ops.render.render(scene=focus.name, write_still=True)
