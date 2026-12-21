# Astra project record

[Overview](../../README.md) · [Prompt record](prompts.md) · [Original field methods](../../examples/sorghum/docs/methods.md)

## What the collaboration looked like

The project owner calls the original OpenAI-assisted workflow **Astra**. The retained project records include a ChatGPT conversation and a Codex work session beginning in December 2026. They document the user's requests, iterative reviews, scripts and artifacts. They do not identify a verified model version called Astra or provide a roster of independently running agents.

The owner set the goals and judged the renders. The assistant helped inspect inputs, write and run code, compare outputs and document results. Blender generated the geometry and imagery. The table groups responsibilities by task so another team can reproduce the division of work. It is a reconstruction of roles, not a log of separately launched agents.

## Task ledger

| Role | Task and handoff | Evidence or remaining gap |
|---|---|---|
| Project lead | Move from one plant to a 48-plant prototype and then 33 plots with four rows of eight. Require distinct individuals and request close-up reviews. | [Field assignments](../../examples/sorghum/data/Plants.csv) identify 1,056 main plants. Earlier placement code is unavailable. |
| Trait curator | Match profiles to accessions, separate GRIN inputs from design values and record fallbacks for missing tiller observations. | [Profiles](../../examples/sorghum/data/Genotypes.csv) and [input assumptions](../../examples/sorghum/docs/methods.md). |
| Architecture designer | Turn main-stem identities, panicle dimensions and plant scale into seeded individual designs. | [Design generator](../../examples/sorghum/Rebuild/design.py). Seeded variation is synthetic. |
| Organ modeler | Build the panicle axis, tiers, branches, racemes, pedicels, glumes, awns and grains. Keep them attached as the head bends. | [Detailed head construction](../../examples/sorghum/Detail/panicles.py). |
| Visual reviewer | Compare silhouettes and branching against photographs. Flag discrepancies, tied shoots and missing references. | [All 33 decisions](../../examples/sorghum/evidence/photo-review.csv). |
| Geometry reviewer | Rework eight templates and G06 orientation, pack grains, fit differently scaled tiller heads and repeat intersection tests. | [Nine revised portraits](../../examples/sorghum/docs/gallery.md) and [counts](../../examples/sorghum/evidence/summary.csv). |
| Leaf and stem modeler | Address repeated outlines, sheath openings, blade shoulders, midribs, node width and ageing. | [Anatomy](../../examples/sorghum/Production/Anatomy/build.py) and [variation](../../examples/sorghum/Production/Variation/build.py). |
| Motion and contact engineer | Preserve roots, bend stalks, move leaf bases and attached grains, solve G06 rover contact after geometry changes. | [Organ motion](../../examples/sorghum/Production/Flex/flex.py) and [residual intersections](../../examples/sorghum/evidence/blade_audit.csv). |
| Camera and production lead | Show the plot and individual heads, then move through the canopy with the rover in different light. Use Blender imagery and labels. | [Shot plan](../../examples/sorghum/Production/Flex/plan.csv). Additional rovers were animated for the film. |
| Reproducibility reviewer | Rebuild scenes, reopen stored poses and compare generated reports. Preserve failed checks and caveats. | [Report comparison](../../examples/sorghum/compare.py) and [validation notes](../../examples/sorghum/docs/quality.md). |
| Framework maintainer | Extract a smaller general plant workflow with typed inputs, bounded edits and optional image fitting. | [New engine](../../plantbuilder/engine.py) and [decision loop](../../plantbuilder/agent.py). This is a later implementation. |

## Two decisions that changed the model

### The panicle looked convincing from one angle

The first detailed G06 model projected its terminal cluster sideways. The reference showed a more steeply hanging cluster, but tied stalks obscured the natural angle. G10 showed longer, hanging strands. Those observations led to different changes for each plot. The saved review lists nine priority plots, twelve for inspection, ten with broadly similar outlines, one limited comparison and one missing image (G04 Wray).

| G06 before | G06 after revision and packing | G10 before | G10 after revision and packing |
|---|---|---|---|
| ![G06 early](../../examples/sorghum/docs/images/early/G06.png) | ![G06 packed](../../examples/sorghum/docs/images/G06.png) | ![G10 early](../../examples/sorghum/docs/images/early/G10.png) | ![G10 packed](../../examples/sorghum/docs/images/G10.png) |

These are Blender portraits at individually framed scales. Source photographs came from the project's [Morris et al. supplementary data reference](https://doi.org/10.1038/s41586-026-10229-9), Supplementary Data 13. They informed design and cannot establish independent accuracy.

### More pixels did not fix the stems

The owner flagged the stem and leaf surfaces even after the resolution increased. [Earth@Home's leaf views](https://evolution.earthathome.org/grasses/andropogoneae/sorghum-morphology/) informed the sheath opening, taper and blade shoulders. The team revised geometry and shaders. Previous rover motion no longer cleared the altered blades, so the contact pass was recalculated. The final check only covers sampled vertices against the rover proxy.

![Blender view of the leaf study from the row](../../examples/sorghum/docs/images/row.png)

## Scope of the record

The public project omits private conversations, account details, authentication steps, private filesystem paths and third-party photographs. Related LiDAR feasibility work and synthetic rover-model experiments are separate studies. They supply no independent validation of these species profiles. The automatic silhouette fitting experiment came after the original visual review.
