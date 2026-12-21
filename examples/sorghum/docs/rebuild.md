# Rebuild the field on macOS

[Home](../README.md) · [How the plants were made](methods.md) · [Expected results](quality.md)

## Before starting

This workflow starts from a supplied Blender scene with positioned plants. It reproduces the subsequent modeling steps. It does not infer an entire field from raw GRIN records or photographs.

**Working directory** — Start in the top-level project folder, then enter the study directory once. Run all later commands from there.

```bash
cd examples/sorghum
```

Use a fresh checkout. Stage outputs replace previous outputs of the same name. Keep manual Blender edits in a separate folder. The packed starter scene contains the original mesh layout, so the reconstruction does not need the trial spreadsheets, reference photos, a Blender add-on or a cloud account.

The tested configuration uses Blender 5.3.1, Python 3.12, Bash, Node.js, and Apple command line tools with clang++. The C++ stages build macOS dynamic libraries. Other operating systems would need changes to the compile commands and library paths. The final scene is over 800 MB compressed. Allow several GB for intermediate scenes and arrays and extra space for renders. Close other Blender scenes before opening the full field.

## Start with the base field

```bash
python3 check.py
bash run.sh base
```

If Blender is installed elsewhere, set `BLENDER` to the absolute executable path. The launcher uses two Blender threads by default. Set `THREADS=1` for a smaller thread pool. This setting does not cap memory. The base build uses the Python standard library and Blender's bundled NumPy.

| File | What to inspect |
|---|---|
| `data/Genotypes.csv` | 33 design profiles, units in column names |
| `data/Plants.csv` | 1,056 identities, positions, scale, tiller assignments |
| `Rebuilt/Panicle designs.csv` | Seed and generated head parameters per main plant |
| `Rebuilt/Sorghum Field.blend` | G06 close-up and complete field with baked wind |

Use the scene selector to switch from 01 to 02. In the Outliner, search for `G06_R1_P01`. Inspect the main plant's custom properties and four tier children. Scrub frames 1, 40, 84 and 145. Check the base under wind and compare the final pose with frame 1. Switch from Solid to Rendered shading to see the materials.

## Build the detailed field

Stay in `examples/sorghum` after the base build. Python packages for the external solver are separate from Blender's bundled interpreter. Ensure `node` and `clang++` are on PATH.

```bash
# Set PY312 to the absolute path of a Python 3.12 interpreter if needed.
"${PY312:-python3.12}" -m venv .venv
export PYTHON="$PWD/.venv/bin/python"
"$PYTHON" -m pip install -r requirements.txt
nice -n 15 bash run.sh detailed
```

The detailed command runs the eight stages below in order. It exits on the first failure and runs `compare.py` after the final stage. To run one stage separately, use `bash run.sh heads` or substitute its name from the table. The archived comparison is for the unmodified reference design. Edits can intentionally change the outputs.

| Step | Output to open | Main operation |
|---|---|---|
| heads | `Detail/Revision/Sorghum revised.blend` | Detailed organs, eight rebuilt templates and the G06 adjustment |
| pack | `Detail/Packing/Sorghum packed.blend` | Rotate or omit conflicting grain assemblies |
| contacts | `Detail/Contacts/Fitted/Sorghum fitted.blend` | Fit headed tillers and retest the saved geometry |
| wind | `Detail/Wind/Sorghum wind.blend` | Adjust rooted shoot response to neighboring heads |
| leaves | `Detail/Leaves/Sorghum leaves.blend` | Solve bending, check all saved frames, guard and repeat |
| rover | `Rover/Contact/Sorghum rover.blend` | Run the G06 rover pass |
| surface | `Production/Variation/Sorghum variation.blend` | Rework sheaths, stems, blades, surface detail and variation |
| motion | `Production/Flex/Sorghum flex.blend` | Update rover contact and add branch, stalk, tiller and blade response |

The last row is the film scene. The intermediate variation scene still has the old contact motion. Always run the motion step after surface edits.

If a stage fails, inspect its first error, correct it and rerun that stage and all later ones. Keep the intermediate arrays until finished. The scripts use the starter's mesh names, vertex order and control grid topology. Arbitrary remeshing or decimation can invalidate both attachments and checks. Editing a height or position in the CSV alone does not rebuild the starter mesh. Changes to panicle design parameters require rerunning the base stage onwards.

## Inspect or render

To render the original detailed portraits, run the first command after heads. The second gives the nine packed portraits after pack. The third renders the opening 4K shot after motion. An EEVEE-capable graphics device is needed for that shot.

```bash
B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
"$B" -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P Detail/Review/views.py
"$B" -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P Detail/Packing/views.py
"$B" -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P Production/Flex/take.py -- 0
```

Shot numbers are zero-based row indices in [plan.csv](../Production/Flex/plan.csv). The script sets 3840 × 2160 on output. Earlier planning fields such as source_pixels and elapsed_s describe prior captures. The renderer skips existing frames. Move previous outputs before changing a shot. Labels, video encoding and the full film are outside this build.

[prepare_base.py](../Rebuild/prepare_base.py) records how the maintainer exported the starter from the earlier tiller model. It is unnecessary for a normal checkout.
