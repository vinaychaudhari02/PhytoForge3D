# A 3D sorghum field in Blender

![IS 6705 panicle in the Blender field](docs/images/Cover.jpg)

**33 genotype profiles · 1,056 main plants · 1,699 tillers · 2,057 panicles**

How do you keep a field convincing when the camera moves from above the plots to a few centimetres from a grain? This project follows one sorghum field through nine build stages. It connects a plant ID to its design parameters, the geometry visible in Blender, and the tests used to catch errors.

[Browse all 33 genotypes](docs/gallery.md) · [Follow the build](docs/methods.md) · [Reproduce it](docs/rebuild.md) · [Inspect the evidence](docs/quality.md)

## First look

| From the plot | Inside the canopy |
|---|---|
| ![Base field study of G06](docs/images/base.png) | ![Blade geometry from the rover perspective](docs/images/row.png) |
| The G06 study plot has four rows of eight plants. | The leaf study shows how the same field looks near ground level. |

![Packed panicle with grains, glumes and fine branches](docs/images/grain.png)

The panicle was the first convincing part of the plant. Uniform stems and repeated leaf curves were still visible at rover height. Later passes changed the leaf shoulders, sheath seams, internode widths, surface shading and motion. Moving a leaf also changed when it touched the rover, so the contact calculation had to be repeated.

## Try it

From the top level of the downloaded repository, enter this study folder and run the checks. The first check needs Python 3. The base build also needs Blender 5.3.1 and Bash.

```bash
cd examples/sorghum
python3 check.py
bash run.sh base
```

Open **Rebuilt/Sorghum Field.blend**. Scene 01 shows IS 6705. Switch to scene 02 for the complete planting. Press Space to play frames 1–145 at 24 fps. Use scene 01 first on laptops.

The included [starter scene](assets/tillers.blend) already contains placed plants, tillers and packed textures. The base build adds the new panicles, outdoor scene and wind. The [remaining stages](docs/rebuild.md) produce the detailed field used for the final film, including branch flex and a rover pass. The repository preserves the source and selected renders instead of every intermediate Blender file.

![Blender views across the field, portraits, canopy, rovers and lighting conditions](docs/images/Overview.jpg)

## What the numbers mean

The 32 plants in each plot are synthetic variants of a named profile. Some dimensions draw on accession and trial records. Others are design choices. The model uses shared meshes, estimated mechanics and a scripted rover route. Its geometry checks tell us which parts touch, move or remain connected. Biological accuracy, real sensor performance and field navigation still require independent measurements.

See [source notes and limitations](docs/methods.md#sources-and-scope). No separate reuse license has been granted in this repository.
