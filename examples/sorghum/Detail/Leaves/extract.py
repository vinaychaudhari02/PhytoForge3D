import bpy, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solve import *

bpy.ops.wm.open_mainfile(
    filepath=str(p / "Sorghum leaves.blend"), load_ui=False, use_scripts=False
)
s = next(s for s in bpy.data.scenes if s.name.startswith("02"))
bpy.context.window.scene = s
plants = [s.objects[r["object"]] for r in rows]
coeff = np.load(p / "modes.npy")
n = sum(len(grids[i][0]) for i in ids)
arr = np.lib.format.open_memmap(
    p / "control.npy", mode="w+", dtype="f", shape=(9, n, 3)
)
start = 0
count = 0
for j, o in enumerate(plants):
    keys = o.data.shape_keys.key_blocks
    end = start + len(grids[ids[j]][0])
    count += len(keys) > 3
    for k, key in enumerate(keys):
        xyz = np.empty((len(key.data), 3), "f")
        key.data.foreach_get("co", xyz.ravel())
        section = xyz[2031:3802] if len(xyz) == 4561 else xyz[-715:]
        arr[k, start:end] = section if k == 0 else section - arr[0, start:end]
    if len(keys) == 3:
        arr[3:, start:end] = 0
    start = end
print(count, "personalized shoots", flush=True)
arr.flush()
for t in range(145):
    s.frame_set(t + 1)
    coords = np.array([np.asarray(o.matrix_world) for o in plants])
    assert np.max(abs(coords - mat[t])) < 1e-5
    vals = np.zeros((len(plants), 8))
    for j, o in enumerate(plants):
        blocks = o.data.shape_keys.key_blocks
        vals[j, : len(blocks) - 1] = [b.value for b in list(blocks)[1:]]
    assert np.max(abs(vals[:, :2] - weights[t, ids])) < 1e-5
    if t == 0:
        changed = np.array([len(o.data.shape_keys.key_blocks) > 3 for o in plants])
    assert np.max(abs(vals[changed, 2:] - coeff[t])) < 1e-5
    if t % 24 == 0:
        print(t + 1, flush=True)
print("verified", flush=True)
