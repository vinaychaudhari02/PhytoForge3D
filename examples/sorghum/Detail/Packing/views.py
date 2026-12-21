from pathlib import Path
import bpy, math, numpy as np
from mathutils import Vector, Matrix

p = Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(
    filepath=str(p / "Sorghum packed.blend"), load_ui=False, use_scripts=False
)
D = bpy.data
full = next(s for s in D.scenes if s.name.startswith("02"))
bpy.context.window.scene = full
full.frame_set(1)
bpy.context.view_layer.update()
obs = sorted(
    [
        o
        for o in full.objects
        if o.get("class") == "sorghum" and str(o.get("plant_id")).endswith("_R1_P01")
    ],
    key=lambda o: o["plant_id"],
)
assert len(obs) == 33
s = D.scenes.new("Inspection")
s.world = D.worlds.new("Softbox")
s.world.color = (0.55, 0.55, 0.55)
s.render.engine = "CYCLES"
s.cycles.samples = 4
s.cycles.use_denoising = True
s.cycles.max_bounces = 3
s.render.film_transparent = True
s.render.resolution_percentage = 100
s.render.resolution_x = 720
s.render.resolution_y = 800
cam = D.objects.new("Ortho", D.cameras.new("Ortho"))
s.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 1
cam.location = (0, -4, 0)
cam.rotation_euler = (math.pi / 2, 0, 0)
s.camera = cam
sun = D.objects.new("Light", D.lights.new("Light", "SUN"))
s.collection.objects.link(sun)
sun.data.energy = 3
sun.rotation_euler = (0.7, -0.6, 0)
for ob in obs:
    if ob["plant_id"][:3] not in "G06 G10 G13 G16 G22 G26 G28 G30 G32".split():
        continue
    heads = sorted(
        [c for c in ob.children if c.get("organ") == "panicle"], key=lambda o: o["tier"]
    )

    def frame(items, x, w, h, axis):
        mat = Matrix.Rotation(-math.atan2(axis.y, axis.x), 4, "Z")
        coords = []
        for o in items:
            a = np.empty(len(o.data.vertices) * 3, "f")
            o.data.vertices.foreach_get("co", a)
            M = np.array(mat @ o.matrix_world)
            coords.append(a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        a = np.vstack(coords)
        mid = Vector((a.min(0) + a.max(0)) / 2)
        scale = min(w / np.ptp(a[:, 0]), h / np.ptp(a[:, 2]))
        T = (
            Matrix.Translation((x, 0, 0))
            @ Matrix.Scale(scale, 4)
            @ Matrix.Translation(-mid)
            @ mat
        )
        for o in items:
            q = D.objects.new("Part", o.data)
            s.collection.objects.link(q)
            q.matrix_world = T @ o.matrix_world
            if o == ob:
                mod = q.modifiers.new("Smooth", "SUBSURF")
                mod.render_levels = 1

    a = ob.matrix_world.to_3x3() @ (
        ob.data.vertices[2031 + 5 * 161 + 157].co
        - ob.data.vertices[2031 + 5 * 161 + 3].co
    )
    frame([ob] + heads, -0.225, 0.42, 0.95, a)
    frame(
        heads,
        0.225,
        0.42,
        0.92,
        heads[0].matrix_world.translation - heads[-1].matrix_world.translation,
    )
    s.render.filepath = str(p / (ob["plant_id"][:3] + ".png"))
    bpy.ops.render.render(write_still=True, scene=s.name)
    for q in list(s.objects):
        if q.type == "MESH":
            D.objects.remove(q, do_unlink=True)
