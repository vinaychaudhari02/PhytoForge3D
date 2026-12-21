# Starter profiles

[Home](../../README.md) · [Edit dimensions and branching](../../docs/design.md)

These Blender portraits use seed 42. The six editable profiles illustrate plant forms. The original [high-detail sorghum field](../sorghum/README.md) has its own geometry and solver.

| [Sorghum](sorghum.json) | [Wheat-like culm](wheat.json) | [Flower head](sunflower.json) |
|:---:|:---:|:---:|
| ![Sorghum](../../docs/images/sorghum.png) | ![Wheat](../../docs/images/wheat.png) | ![Flower](../../docs/images/sunflower.png) |
| [Fruiting shrub](shrub.json) | [Trifoliate herb](clover.json) | [Needle-leaved sapling](conifer.json) |
| ![Shrub](../../docs/images/shrub.png) | ![Herb](../../docs/images/clover.png) | ![Sapling](../../docs/images/conifer.png) |

From the repository root, replace the filename in this example with your chosen profile. Use a new output directory for each run.

```bash
python3 -m plantbuilder build examples/profiles/shrub.json --seed 42 --out outputs/shrub --render
```
