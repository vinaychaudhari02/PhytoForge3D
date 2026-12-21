"""Run with Blender -b --factory-startup --disable-autoexec -P tests/verify_scene.py -- outputs/v2"""

import json
import sys
from pathlib import Path

import bpy

root = Path(sys.argv[-1])
models = sorted(root.glob("*/plant.blend"))
assert models
for model in models:
    bpy.ops.wm.open_mainfile(filepath=str(model.resolve()), use_scripts=False, load_ui=False)
    s = bpy.context.scene
    stats = json.loads((model.parent / "report.json").read_text())
    meshes = [obj for obj in s.objects if obj.type == "MESH"]
    assert sum(len(o.data.vertices) for o in meshes) == stats["poses"]["rest"]["vertices"]
    assert s.frame_end == 97 and s.render.fps == 24
    motion = []
    for f in range(1, 98):
        s.frame_set(f)
        keys = s.objects["stem"].data.shape_keys.key_blocks
        motion.append(max(keys[1].value, keys[2].value))
        assert all(
            abs(o.data.shape_keys.key_blocks[i].value - keys[i].value) < 1e-6
            for o in meshes
            for i in (1, 2)
        )
    assert motion[0] == 0 and max(motion) > 0.1 and motion[-1] < 0.05
    assert all(
        (keys[i].data[j].co - keys[0].data[j].co).length < 1e-6 for i in (1, 2) for j in range(10)
    )
    print("VERIFIED", model.parent.name, len(meshes), max(motion), motion[-1])
