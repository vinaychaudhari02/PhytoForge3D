# Design a new plant

[Home](../README.md) · [Reference fitting](fitting.md) · [Test results](validation.md)

Start with a plant sharing the same branching pattern. Copy its JSON, change its name and source, then change one group of traits at a time. Run from the repository root.

```bash
cp examples/profiles/shrub.json my-plant.json
python3 -m plantbuilder inspect my-plant.json --seed 7 --rounds 0
python3 -m plantbuilder build my-plant.json --seed 7 --out outputs/shrub-07 --render
```

## Profile fields

| Field | Meaning |
|---|---|
| name, source | A label and a provenance note listing measured and assumed values. |
| height_cm, radius_cm | Primary axis length and base radius. The organ at the tip can extend above this height. |
| nodes, bare_pct | Attachment count and lower fraction without leaves on a terminal axis. |
| divergence_deg | Rotation between successive attachment groups. |
| arrangement | alternate has one leaf per group, opposite has two and whorled has four. |
| leaf | blade, ovate, trifoliate or needle. |
| leaf_length_cm, leaf_width_cm | Nominal dimensions before rank and seeded variation. |
| leaf_angle_deg, droop_deg | Initial angle above horizontal and progressive downward rotation. |
| tip, head_cm | none, panicle, spike, berry or daisy, with a nominal dimension. Keep a positive placeholder for none. |
| branches | List of up to three levels. Each rule uses count, length_pct relative to its parent, angle_deg from its parent and nodes on the child. |
| wind_m_s, stiffness | A nominal wind input and a dimensionless bending control. |
| variation_pct | Range for the seeded perturbations. Fixed seed and profile reproduce the same variant. |
| locked | Numeric profile keys that the correction loop cannot edit. A locked nominal value can still undergo the declared geometry variation and taper. |

[spec.py](../plantbuilder/spec.py) defines the numeric bounds and resource limits. The engine caps terminal axes at 60, or six for panicles, and estimated blades at 950. Leaves and reproductive structures grow on terminal axes. New growth habits, roots, detailed anatomy and interactions between plants require additional code.

## How the offline agent decides

The [decision loop](../plantbuilder/agent.py) generates rest, positive gust and negative gust poses. The largest ground penetration beyond 0.5 mm is the error. When positive, it considers increasing the initial leaf angle by 12°, raising the bare fraction by 10 percentage points or reducing droop by 20°. It skips locked fields, stops on a zero-error candidate, otherwise keeps the best strict improvement. The default budget is three rounds. Use `--rounds 0` to inspect the exact request. A failed build writes a report and withholds the mesh.

The Blender animation samples a damped mode at 96 Hz for four seconds. Shape keys interpolate the two gust shapes around rest at 24 fps. The whole specimen shares a mode. Stem and leaf centreline steps use unit directions, and droop is prescribed. This is a visual approximation, with no calibrated stiffness, drag, structural stress or collision response. The detailed sorghum solver has its own [motion controls](../examples/sorghum/docs/methods.md).

## Extend the generator

For a new terminal organ, add a name to OPTIONS in [spec.py](../plantbuilder/spec.py) and a constructor in [organs.py](../plantbuilder/organs.py). Anchor it to the supplied base and axis. Use only the supplied random stream. Keep vertex and face order invariant across wind states. Register new material names in [export.py](../plantbuilder/export.py), add a small profile and test it at zero and nonzero wind. A new leaf shape also needs its taper curve and blade budget. For architecture outside the existing branching grammar, adapt [engine.py](../plantbuilder/engine.py) rather than relabeling a profile.
