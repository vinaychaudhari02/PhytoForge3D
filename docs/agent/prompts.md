# Prompt record and reusable task briefs

[Project history](history.md) · [Run the agent](../../AGENTS.md)

## Selected original requests

These excerpts preserve the project owner's wording. They show the decisions that changed the field. Routine acknowledgments, login messages and personal conversation are excluded.

| Stage | Original user wording |
|---|---|
| Initial goal | “Can you create a rendering sorghum plant model for robot training for issac” |
| Field layout | “Can you create a pangenome sorghum differnt varities check how many are there and create a filed with each genotype 4 rows with 8 plants each row making 4*8 per genotype first give total genotypes and total plants” |
| Tiller number | “can you check tillers of each gentoptye every plant will not have accurate but an average per genotype check that data” |
| Organ design | “Create blueprints for all the parts of the pannicle” |
| Individual differences | “also all gentypes replica cannot be same right also we know that differnt genotypes are also not same” |
| Reference review | “check online iimages” |
| Close-up criticism | “Okay I told you what is bad the leaves dont look real and the stem its low quality resolution” |
| Motion | “also there is no physics in the pannicle branches, stem and tillers and leaves” |
| Render provenance | “Do not add AI stuff from you end everything should be from blender you can only add names or labels” |
| Reproducibility | “Also put all the codes you did methods in the folders so I can rebuilt it” |
| Generalization | “I want the codes but proper agentic framework so anyone can use it to create any plant 3d model” |

## Reusable prompts for a new project

These are new instructions derived from the workflow. They are intended for a human operator or coding assistant. Replace the bracketed fields before use.

### 1. Plan the specimen

> Build [species, cultivar and growth stage] for [camera distance and use]. Inventory [available sources]. State whether each dimension comes from a measurement, reference description or design choice. Keep missing values visible. Identify organs that the current generator cannot represent. Choose the closest starting profile and explain the mismatch.

**Deliverable** — A source note, editable JSON and a list of unsupported features.

### 2. Translate architecture into geometry

> Define primary and secondary axes, node count, leaf arrangement, reproductive structures and organ attachments. Use centimetres and degrees in the profile. Lock measured parameters. Build a single specimen with seed [seed]. Record the resolved profile and geometry report. Stop when a required organ is unsupported.

**Deliverable** — A reproducible baseline mesh, report and Blender portrait.

### 3. Compare to references

> Compare [reference image and source] with the same view of the model. Record the organ, discrepancy, camera mismatch and confidence. Account for ties, overlapping shoots and missing scale. Propose at most five changes. Keep measurements and wind settings fixed. Reserve a separate image for evaluation if available.

**Deliverable** — A [review proposal](../../examples/fitting/review.json) or an explicit reason to withhold edits.

### 4. Test a revision

> Run original and revised profiles with the same seed. Compare silhouette overlap after camera selection. Check positive and negative wind poses, attachments, crossings and any new ground violations. Save both outputs. State where a higher overlap could still conceal a wrong shape.

**Deliverable** — Before and after results with a disposition of candidate, revise or reject.

### 5. Scale from one plant to a field

> Establish a plot map and plant identifiers. Distinguish observed variation from procedural variation. Track linked organ templates to prevent treating replicas as independent measurements. Recheck spacing and contact after geometry changes. Use the sorghum study as a reference for the work required.

**Deliverable** — A species-specific field extension. The portable generator currently builds one specimen per invocation.

### 6. Package the work

> Run tests from a clean checkout. Confirm every published number against a report. Include a replay command, dependency versions, Blender-only render provenance, remaining failures and source credits. Exclude private material. Describe what readers can reproduce at each stage.

**Deliverable** — Documentation, code, parameter files and a record of the checks actually run.
