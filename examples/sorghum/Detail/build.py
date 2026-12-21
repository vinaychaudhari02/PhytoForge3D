from pathlib import Path
import bpy, csv, sys, numpy as np, json, gzip
from mathutils import Vector

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
import panicles as P

bpy.ops.wm.open_mainfile(
    filepath=str(root.parent / "Rebuilt/Sorghum Field.blend"), load_ui=False, use_scripts=False
)
D = bpy.data
profiles = {
    r["plot"]: r
    for r in csv.DictReader(
        open(
            root.parent / "data/Genotypes.csv",
            encoding="utf-8-sig",
        )
    )
}
s, full = [next(s for s in D.scenes if s.name.startswith(i)) for i in ["01", "02"]]
bpy.context.window.scene = full
full.frame_set(1)
P.prepare(D.meshes["G06 | panicle tier 2"])
for m in list(D.meshes):
    n = len(m.vertices)
    if n not in [4561, 1421, 1353] or not m.shape_keys or m.name[:3] not in profiles:
        continue
    a, b, h, w = (2031, 3802, 23, 7) if n == 4561 else (n - 715, n, 13, 5)
    l, t, u = np.mgrid[0:11, 0 : 1 : complex(h), -1 : 1 : complex(w)]
    phase = l * 17.3 + sum(map(ord, m.name))
    off = (
        (
            0.0037 * np.sin(42 * t + phase + 2 * u)
            + 0.002 * np.sin(23 * t - phase + 5 * u)
        )
        * u**2
        * np.sin(np.pi * t) ** 0.6
    )
    age = np.zeros(n, "f")
    age[a:b] = np.clip(
        (1 - l / 10) ** 3 * (0.21 + 0.34 * abs(u) ** 4 + 0.43 * t**6)
        + 0.26 * t**10
        + 0.09 * u**4,
        0,
        1,
    ).flatten()
    m.attributes.new("Weathering", "FLOAT", "POINT").data.foreach_set("value", age)
    for col in [m.vertices] + [k.data for k in m.shape_keys.key_blocks]:
        xyz = np.empty(n * 3, "f")
        col.foreach_get("co", xyz)
        xyz.reshape(n, 3)[a:b, 2] += off.flatten()
        col.foreach_set("co", xyz)
    m.update()


def texture(mat, blade=False):
    tree = mat.node_tree
    bs = next(x for x in tree.nodes if x.type == "BSDF_PRINCIPLED")

    def node(kind, x, y):
        v = tree.nodes.new("ShaderNode" + kind)
        v.location = (x + bs.location.x, y + bs.location.y)
        return v

    link = tree.links.new
    base = bs.inputs["Base Color"]
    tex = node("TexCoord", -1080, -760)
    noise = node("TexNoise", -860, -760)
    link(tex.outputs["Object"], noise.inputs[0])
    noise.inputs["Scale"].default_value = 65 if blade else 580
    noise.inputs["Detail"].default_value = 4
    mix = node("MixRGB", -260, -570)
    if base.is_linked:
        link(base.links[0].from_socket, mix.inputs[1])
    else:
        mix.inputs[1].default_value = base.default_value
    if blade:
        attr = node("Attribute", -850, -1190)
        attr.attribute_name = "Weathering"
        mul = node("Math", -530, -820)
        mul.operation = "MULTIPLY"
        link(noise.outputs[0], mul.inputs[0])
        link(attr.outputs["Fac"], mul.inputs[1])
        link(mul.outputs[0], mix.inputs[0])
        mix.inputs[2].default_value = (0.45, 0.23, 0.045, 1)
        for sh in tree.nodes:
            if sh.type == "BSDF_TRANSLUCENT":
                link(mix.outputs[0], sh.inputs[0])
    else:
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 0.68
        ramp = node("ValToRGB", -580, -650)
        for el, k in zip(ramp.color_ramp.elements, [0.34, 1.42]):
            el.color = (k, k * 0.98, k * 0.94, 1)
        link(noise.outputs[0], ramp.inputs[0])
        link(ramp.outputs[0], mix.inputs[2])
    link(mix.outputs[0], base)
    bump = node("Bump", -220, -960)
    bump.inputs["Strength"].default_value = 0.27
    bump.inputs["Distance"].default_value = 0.00016 if blade else 0.000055
    if bs.inputs["Normal"].is_linked:
        link(bs.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    link(noise.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], bs.inputs["Normal"])


for mat in [*P.mats, D.materials["Blades"], D.materials["Culm"]]:
    texture(mat, mat.name == "Blades")
plants = sorted(
    [o for o in full.objects if o.get("class") == "sorghum" and o.get("plant_id")],
    key=lambda o: o["plant_id"],
)
print("Plants", len(plants), flush=True)
assert len(plants) == 1056
for o in full.objects:
    if (
        o.type == "MESH"
        and o.data.attributes.get("Weathering") is not None
        and not any(m.type == "SUBSURF" for m in o.modifiers)
    ):
        mod = o.modifiers.new("Smooth blade margins", "SUBSURF")
        mod.levels = 0
        mod.render_levels = 1
        mod.show_only_control_edges = True
data = {}
for plot, r in profiles.items():
    obs = [o for o in plants if o["plant_id"].startswith(plot + "_")]
    assert len(obs) == 32
    mats = [
        [
            np.array(c.matrix_world).tolist()
            for c in sorted(
                [c for c in o.children if c.get("organ") == "panicle"],
                key=lambda c: c["tier"],
            )
        ]
        for o in obs
    ]
    assert np.shape(mats) == (32, 4, 4, 4)
    ob = obs[0]
    xyz = np.array([tuple(v.co) for v in ob.data.vertices])
    M = np.array(ob.matrix_world)
    data[plot] = dict(
        profile=r,
        ids=[o["plant_id"] for o in obs],
        matrices=mats,
        blades=(xyz[2031:3802] @ M[:3, :3].T + M[:3, 3]).reshape(11, 23, 7, 3).tolist(),
        base=M[:3, 3].tolist(),
    )
    if plot == "G06":
        data[plot]["stem"] = xyz[:2031].tolist()
        data[plot]["edges"] = [
            tuple(e.vertices) for e in ob.data.edges if max(e.vertices) < 2031
        ]
        data[plot]["localblade"] = xyz[2031:3802].reshape(11, 23, 7, 3)[5].tolist()
for plot, r in profiles.items():
    for j in range(4):
        name = plot + " | panicle tier " + str(j + 1)
        old = D.meshes[name]
        new = P.build(r, j)
        old.user_remap(new)
        D.meshes.remove(old)
        new.name = name
    data[plot]["tiers"] = [P.traces[plot, j] for j in range(4)]
    print(plot, sum(len(t["grains"]) for t in data[plot]["tiers"]), flush=True)
with gzip.open(root / "geometry.json.gz", "wt", compresslevel=2) as f:
    json.dump(data, f, separators=(",", ":"))
bpy.context.window.scene = s
s.frame_set(1)
cam = D.cameras.new("Row inspection")
rover = D.objects.new("Detail | rover", cam)
s.collection.objects.link(rover)
rover.location = (0, -6.26, 0.611)
rover.rotation_euler = Vector((0, 1, -0.12)).to_track_quat("-Z", "Y").to_euler()
cam.lens = 22
s.camera = next(
    o for o in s.objects if o.type == "CAMERA" and "grain and branches" in o.name
)
s.render.filepath = "//"
s.render.engine = "CYCLES"
s.render.resolution_percentage = 100
s.render.resolution_x = 1200
s.render.resolution_y = 1050
s.cycles.samples = 32
s.cycles.use_denoising = True
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(
    filepath=str(root / "Sorghum detailed.blend"), compress=True
)
