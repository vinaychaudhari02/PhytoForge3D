import bpy
from pathlib import Path

root = Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(
    filepath=str(root / "Sorghum packed.blend"), load_ui=False, use_scripts=False
)
s = next(s for s in bpy.data.scenes if s.name.startswith("01"))
bpy.context.window.scene = s
heads = [m for m in bpy.data.meshes if m.get("kernel_count") is not None]
print(
    "QA",
    len(heads),
    sum(m["kernel_count"] for m in heads),
    min(len(m.vertices) for m in heads),
    sum(m.attributes.get("Weathering") != None for m in bpy.data.meshes),
    flush=True,
)
assert len(heads) == 132 and all(
    len(m.vertices) > 75 * m["kernel_count"] and m.users for m in heads
)
s.cycles.device = "CPU"
s.cycles.max_bounces = 5
s.render.image_settings.file_format = "PNG"
s.render.use_border = False
for key, label, w, h, n in [
    ("grain and branches", "grain", 1200, 1050, 16),
]:
    s.camera = next(o for o in s.objects if o.type == "CAMERA" and key in o.name)
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.cycles.samples = n
    s.render.filepath = str(root / (label + ".png"))
    bpy.ops.render.render(write_still=True, scene=s.name)
