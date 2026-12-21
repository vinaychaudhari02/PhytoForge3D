import bpy, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sample import *


# Each equilibrium offset is a contact constraint on the rest shape.
# Transient contacts relax as damped modes with dry sliding resistance.
def modes():
    knots = [1, 17, 25, 31, 37, 43, 52, 59, 75, 88, 99, 113, 145]
    out = np.zeros((145, len(frames)))
    dt = 1 / 96
    omega = 2 * np.pi * 4.0
    for k, peak in enumerate(frames):
        values = np.array([float(j == peak) for j in knots])
        x = v = 0.0
        for step in range(1, 577):
            target = np.interp(1 + step / 4, knots, values)
            v += dt * (omega**2 * (target - x) - 2 * 0.78 * omega * v)
            # Coulomb-like resistance proportional to the imposed contact load.
            v = np.sign(v) * max(0.0, abs(v) - dt * 0.045 * omega**2 * target)
            x += dt * v
            if step % 4 == 0:
                out[step // 4, k] = max(0.0, x)
    out[-1] = 0
    return out


coeff = modes()
np.save(p / "modes.npy", coeff)
equilibrium = np.load(
    p / ("guarded.npy" if "--guarded" in sys.argv else "equilibrium.npy")
)
gusts = [np.load(p / f"bend{i}.npy") for i in frames]
bpy.ops.wm.open_mainfile(
    filepath=str(src / "Sorghum wind.blend"), load_ui=False, use_scripts=False
)
s = next(s for s in bpy.data.scenes if s.name.startswith("02"))
s.frame_set(1)
sources = {}
actions = {}


def deformed(x, angles, main):
    coords = x.copy()
    if main:
        q, r = bend(x[2031:3802], angles, x[3802:])
        coords[2031:3802] = q
        coords[3802:] = r
    else:
        coords[-715:] = bend(x[-715:], angles)[0]
    return coords


def setxyz(col, x):
    col.foreach_set("co", np.ascontiguousarray(x, dtype="f").ravel())


for j, row in enumerate(rows):
    ob = s.objects[row["object"]]
    if not np.any(equilibrium[j]) and not any(np.any(g[j]) for g in gusts):
        continue
    mesh = ob.data
    if mesh.name not in sources:
        x = np.empty((3, len(mesh.vertices), 3), "f")
        for k, b in enumerate(mesh.shape_keys.key_blocks):
            b.data.foreach_get("co", x[k].ravel())
        sources[mesh.name] = x.astype(float)
    original = sources[mesh.name]
    ob.data = mesh.copy()
    m = ob.data
    main = len(m.vertices) == 4561
    keys = m.shape_keys.key_blocks
    x, y, z = [deformed(q, equilibrium[j], main) for q in original]
    setxyz(m.vertices, x)
    for b, v in zip(keys, [x, y, z]):
        setxyz(b.data, v)
    for k, frame in enumerate(frames):
        b = ob.shape_key_add(name=f"Contact {frame}", from_mix=False)
        a1, a2 = weights[frame - 1, ids[j]]
        atpeak = x + (y - x) * a1 + (z - x) * a2
        setxyz(b.data, x + deformed(atpeak, gusts[k][j], main) - atpeak)
    actions[mesh.name] = m.shape_keys
    ob["leaf_flexion"] = "Pinned base, six contact modes"
    m.update()
    if j % 400 == 0:
        print(j, flush=True)
for key in actions.values():
    ad = key.animation_data
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    for k, frame in enumerate(frames):
        path = key.key_blocks[f"Contact {frame}"].path_from_id("value")
        curve = bag.fcurves.new(data_path=path, index=0)
        curve.keyframe_points.add(145)
        curve.keyframe_points.foreach_set(
            "co", np.column_stack([np.arange(1, 146), coeff[:, k]]).astype("f").ravel()
        )
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
        curve.update()
s["leaf_contact"] = (
    "Six sampled bend corrections, 4 Hz spring at 96 Hz, damping 0.78, load resistance 0.045, estimated"
)
s.frame_set(2)
s.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(p / "Sorghum leaves.blend"), compress=True)
