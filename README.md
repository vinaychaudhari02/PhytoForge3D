# Plant Builder

Generate an animated plant from a JSON profile, or rebuild a **33-genotype sorghum field** in Blender.

[Quick start](#quick-start) · [Genotype atlas](examples/sorghum/docs/gallery.md) · [Field methods](examples/sorghum/docs/methods.md) · [Agent workflow](docs/agent/history.md) · [Validation](docs/validation.md)

![IS 6705 sorghum panicle rendered in the Blender field](examples/sorghum/docs/images/Cover.jpg)

## Sorghum field

The field contains **1,056 main plants**, **1,699 tillers** and **2,057 panicles**. Each of the 33 plots contains four rows of eight plants. A plant ID links its position and accession to the geometry used in the scene.

| G06 · IS 6705 | G10 · IS 7173 | G26 · IS 11257 |
|:---:|:---:|:---:|
| ![Pendant head](examples/sorghum/docs/images/G06.png) | ![Drooping branches](examples/sorghum/docs/images/G10.png) | ![Loose oval head](examples/sorghum/docs/images/G26.png) |
| Pendant | Drooping | Loose oval |

[Explore all 33 profiles →](examples/sorghum/docs/gallery.md) &nbsp; · &nbsp; [Rebuild the field →](examples/sorghum/docs/rebuild.md)

## Quick start

### Generate one plant

From the repository root, run the following with Python 3.9 or later. The OBJ export runs offline with the Python standard library.

```bash
python3 -m plantbuilder build examples/profiles/sunflower.json --out outputs/first
```

For an animated Blender scene and a rendered preview, run this command with Blender 5.3.1 installed.

```bash
python3 -m plantbuilder build examples/profiles/sunflower.json --out outputs/portrait --render
```

Open **outputs/portrait/plant.blend** and press Space. Each run needs a fresh output folder. [Browse the six starter models](examples/profiles/README.md) or [design your own plant](docs/design.md).

### Rebuild the original field

This separate workflow starts from the included tiller scene and adds detailed panicles, outdoor lighting and wind. Run from the repository root on macOS with Blender 5.3.1.

```bash
cd examples/sorghum
python3 check.py
bash run.sh base
```

Open **Rebuilt/Sorghum Field.blend**. Scene 01 shows IS 6705. Scene 02 contains every plot. The [full build guide](examples/sorghum/docs/rebuild.md) continues through grain packing, blade deformation and rover contact.

## What the checks cover

| Four rows of IS 6705 | Camera view inside the canopy |
|:---:|:---:|
| ![G06 plot](examples/sorghum/docs/images/base.png) | ![Low camera among the stems](examples/sorghum/docs/images/row.png) |

The field study checks attachments, wind motion and intersections. Adjusting leaf angles reduced the average number of intersecting blade pairs per frame from 11,599 to 1,826. **Some leaves still overlap.** The model uses estimated mechanics and shared geometry. Real-world accuracy remains unverified.

[Field measurements and limitations](examples/sorghum/docs/quality.md) · [Automatic image fitting](docs/fitting.md) · [Original prompts](docs/agent/prompts.md)
