# Validation record

[Home](../README.md) · [Automatic fitting](fitting.md) · [Field audit](../examples/sorghum/docs/quality.md)

## What passed

The reference run used macOS and Blender 5.3.1. All six profiles built at seed 42 and their saved scenes reopened. The [scene test](../tests/verify_scene.py) checks vertex counts, a fixed first root ring and matching key weights over 97 frames. The maximum sampled weight was 0.9682 and the final residual was 0.00079. These are dimensionless animation weights. The procedure does not test all organ intersections, branch stiffness or field accuracy.

### Controlled recovery

We varied one parameter in the wheat-like model, moving leaf length from 24 cm to either 19.2 or 28.8 cm. The six tests used three seeds and the same seed for target and candidate. The fitter saw a 30° projection. A 105° projection was evaluated separately. All six runs recovered the target parameter and reached IoU 1.0 on both projections. The target values are exactly one search step away. Both projections use the same generator and rasterizer, making this a software check with a known answer.

[Experiment code](../examples/fitting/recovery.py) · [All six results](../examples/fitting/recovery-results.json)

### A real photograph that failed

We tried the generic sorghum profile against the earlier G06 IS 6705 reference, page 30 in the project photo index. A neutral-background colour selection and a crop to the upper 84% attempted to exclude the label. The image contains tied shoots and a strongly hanging head. The generic profile has a single upright panicle. The starting overlap was 0.1051. Changing camera direction alone reached 0.1561. Leaf edits reached approximately 0.183. The run returned **review** and exported no fitted model. There is no verified segmentation or independent dimension measurement. This result applies to the portable starter profile only.

[Recorded attempt](../examples/fitting/field-photo-result.json) · [Original photo notes](../examples/sorghum/evidence/photo-review.csv)

To repeat with an authorized copy of the same photograph, check its SHA-256 against the saved report and run the following from the root.

```bash
python3 -m plantbuilder.fit examples/profiles/sorghum.json photo-30.jpg --mode chroma --roi 0 0 1 .84 --out outputs/photo30
```

## Repeat the tests

Use a fresh output directory with Blender on PATH and the optional Pillow dependency installed. The last command reads every immediate subfolder containing plant.blend. On macOS replace blender with the full executable path if needed.

```bash
python3 -m unittest discover -s tests -v
python3 -m examples.fitting.recovery
for p in examples/profiles/*.json
do
  python3 -m plantbuilder build "$p" --out "outputs/replay/$(basename "$p" .json)" --render || break
done
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P tests/verify_scene.py -- outputs/replay
```

The original sorghum study remains a separate pipeline. Its archived reports and base rebuild were checked after reorganizing the folders. Its later stages were tested under the earlier layout. The six starter profiles do not reproduce that study's detailed organ meshes.
