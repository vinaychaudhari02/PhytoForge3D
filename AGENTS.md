# Operating Plant Builder

Use this file as the working instructions for a coding assistant or a human operator. Start from the repository root. The workflow works without a hosted AI service.

## Inputs

Record the species, cultivar if known, growth stage, objective, reference rights and available measurements. Ask for a missing value only if the task depends on it. When illustrative defaults are acceptable, identify them in the profile's source field. Never promote a visual estimate to measured data.

## Decision sequence

1. Inspect [available forms](docs/design.md). Select a compatible JSON in examples/profiles. Save a copy for the requested plant. If a required organ is absent, report the missing geometry and implement and test a constructor before claiming support.
2. Use `python3 -m plantbuilder inspect PROFILE --seed 42`. Parse the JSON status and actions. Respect locked fields. Exit 1 means input or runtime failure. Exit 2 means review. Preserve failed reports. Do not call a failed candidate finished.
3. Run `python3 -m plantbuilder build PROFILE --out outputs/baseline --render` in a fresh folder. Record the output directory, seed and program version. Inspect the actual image. Do not substitute generated pictures for Blender results.
4. If there is an authorized reference, use [offline fitting](docs/fitting.md) or document a review proposal. Keep the seed fixed when comparing geometry. Do not fit to a held-out image or interpret a projected silhouette as true scale.
5. Rebuild into a separate output. Inspect roots, organ attachments, rest and wind poses. Check deformation after edits. Report untested collisions, missing structures and apparent camera effects.
6. Run `python3 -m unittest discover -s tests -v`. Check the relevant saved Blender scenes when available. Record failures and the last command needed to reproduce them.
7. Return the actual model and a brief outcome with file links. Never silently overwrite an earlier run. Preserve the high-detail field study separately.

## Handoffs

The profile, optional review JSON, fit.json, report.json and the Blender file are the handoff between roles. The [task briefs](docs/agent/prompts.md) can be run sequentially. A human approves biological plausibility. A passing software check only covers its explicit assertions.
