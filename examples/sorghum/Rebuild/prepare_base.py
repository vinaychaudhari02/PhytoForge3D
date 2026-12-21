"""Optional maintainer export from the original tiller scene, run inside Blender."""
import bpy
from pathlib import Path
d = bpy.data
assert len([o for o in d.objects if o.get("class") == "sorghum"]) == 1056
for text in list(d.texts):
    d.texts.remove(text)
for scene in d.scenes:
    scene.render.filepath = "//renders/"
    for key in list(scene.keys()):
        if key != "cycles":
            del scene[key]
for o in d.objects:
    if "target_source" in o:
        del o["target_source"]
assert not d.libraries and not list(bpy.utils.blend_paths())
assert all(i.packed_file for i in d.images)
out = Path(__file__).resolve().parents[1] / "assets" / "tillers.blend"
assert not out.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, relative_remap=False)
