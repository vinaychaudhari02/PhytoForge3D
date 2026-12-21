# Compare a plant to a reference without a hosted model

[Home](../README.md) · [Results](validation.md) · [Original visual review](agent/history.md)

## Offline outline search

Use an upright, isolated plant with a known viewing direction where possible. Install the optional image dependency once. From the project root run the following with your own foreground mask.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "Pillow>=10,<14"
python -m plantbuilder.fit examples/profiles/wheat.json reference.png --mode mask --out outputs/fit-01 --blend
```

Use white foreground on black for mask, or use `--mode alpha` for a transparent PNG. The experimental `--mode chroma` selects green and yellow pixels against neutral backgrounds. It is unreliable for soil, senescent plants and clutter. The optional `--roi X Y WIDTH HEIGHT` uses fractions from the top left. Only supply images you have permission to process.

1. Crop to foreground and normalize to 120 pixels high inside a 256 × 128 frame. Normalization discards absolute scale and the original position.
2. Project the rest geometry orthographically at 0°, 45°, 90° and 135° around the plant. Set `--azimuth 30` for a known view and `--elevation 12` for a raised camera.
3. Choose the best orientation by foreground intersection divided by union (IoU). Hold that orientation fixed. Search unlocked leaf length, initial angle, droop and width. Keep only improvements and halve the search steps each round.
4. Recheck the fitted specimen across the two gust poses and rest. Write fit.json with the input hash, view scores and edits. Release a candidate only if the geometry passes, overlap exceeds the best initial camera alignment, and IoU reaches 0.50. This threshold is a configurable design decision in [fit.py](../plantbuilder/fit.py), without biological calibration.

Exit code 2 means review. A rejected result preserves the attempted settings inside fit.json. Only accepted runs produce profile.json and exports. Use an image withheld from fitting for further tests. Occluded geometry, metric scale and genotype identity cannot be determined from this score.

## Human or local vision review

The [example review](../examples/fitting/review.json) is an explicit proposal based on a rendered portrait. Replay it without an AI model.

```bash
python3 -m plantbuilder build examples/profiles/sorghum.json --review examples/fitting/review.json --out outputs/revision --render
```

An optional adapter sends a reference and a Blender preview to the local Ollama endpoint on 127.0.0.1. Choose an already installed local vision model and check its data policy. The repository downloads no model. Set MODEL to its installed name. Use a local, non-cloud model for private images.

```bash
python3 -m plantbuilder.advisor examples/profiles/sorghum.json reference.jpg docs/images/sorghum.png proposal.json --model "$MODEL" --source "Own reference, side view"
```

Read the proposal before passing it to `--review`. The adapter only writes a proposed JSON change set. It cannot execute returned instructions. The validation layer rejects unknown fields and changes to protected measurements and mechanics. The adapter was tested with a simulated response only. The offline silhouette search was run independently.
