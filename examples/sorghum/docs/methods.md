# From accession records to a moving field

[Home](../README.md) · [Portraits](gallery.md) · [Run each stage](rebuild.md) · [Quality checks](quality.md)

## 1. Lay out the plants and assign identities

The starting Blender scene holds 33 plots. Rows advance along X at 0.81 m spacing. The eight positions along each row advance along Y at 0.36 m spacing. Each main plant carries an instance index from 1 to 1,056. A tiller inherits its parent's index, so an object-index image can group shoots by plant. The environment uses index zero. Check the object properties in Blender against [Plants.csv](../data/Plants.csv).

The original model used available plot means for tiller number, weighting each distinct numeric plot mean equally. It multiplied the target by 32, rounded and distributed the shoots across a plot. For the headed fraction it used paired measurements, excluding 15 records with more headed than total tillers and one missing headed count. The original model notes report three exceptions without matched field means.

| Plot | Basis used by the starter model |
|---|---|
| G04 Wray | 0.36 side shoots per plant from a literature estimate. Side shoots were left unheaded because the fraction was unknown. |
| G26 IS 11257 | A provisional 18-week greenhouse record of six tillers and four headed tillers. |
| G27 Djofela | Basal tiller score of one with a greenhouse heading fraction of 10/10. |

The starter used height targets from field means where available and accession values for those three exceptions. Tiller height defaults to 78% of the main height when no plot estimate is available. Diameter cues at internodes 3 and 6 include approximations. These choices explain the asset's construction. The raw field workbooks and the original placement generator are outside this release. The distributed build starts with the saved mesh and assignments.

## 2. Give each main panicle a traceable design

[Genotypes.csv](../data/Genotypes.csv) records the accession, visual form, colour palette, model dimensions and selected GRIN attributes. Blank values mean unavailable. The columns beginning with `model_` are targets. Length and spread are in centimetres, stem diameters in millimetres and angles in degrees. The plant table uses metres for position and height.

[design.py](../Rebuild/design.py) seeds a separate random stream with 70000 plus the instance index. In order, it multiplies nominal length by plant scale and a uniform factor from 0.96 to 1.04, multiplies radius by scale and a factor from 0.91 to 1.09, then adds a uniform angle from −5° to +5° and clamps at zero. These bounds are artistic choices. They do not estimate natural within-genotype variance.

**Worked example.** G06_R1_P01 is IS 6705, accession PI660557. The model starts at 29 cm length, 5.2 cm radius and 112° bend. Scale 1.05199 and seed 70161 give 31.146 cm, 5.866 cm and 115.13°. The GRIN length cell is blank. This example illustrates why a precise output can still be a design estimate.

## 3. Construct the head from attached parts

[build_field.py](../Rebuild/build_field.py) replaces the original head above the stem anchor. Four successive tiers follow the bending axis. Each tier carries primary branches, racemes, pedicels, spikelet structures and grains with paired glumes. Awn geometry depends on the profile. Headed tillers receive smaller dimensions. Their length factor is 0.57–0.80 and their radius factor is 0.55–0.79 relative to the parent design.

[panicles.py](../Detail/panicles.py) builds the detailed templates. Branch extent depends on height and form. A loose drooping outline needs different attachment directions and reach from a columnar head. [The revision](../Detail/Revision/revise.py) rebuilt eight templates and adjusted the G06 arrangement. The [gallery](gallery.md) shows the initial detailed portraits and the nine later views. The field shares 132 tier meshes across instances. Per-plant transforms vary, while fine branching can repeat.

## 4. Correct grain collisions

The packing stage extracts kernel vertices and transforms for all 32 main plants per plot. It tries rotations around attachments, carrying each kernel's glumes and awn along with it. A pose index of −1 omits that grain assembly. This changed grain counts, so the gallery and the counts must be interpreted together. The [solver](../Detail/Packing/solve.cpp) and [application step](../Detail/Packing/apply.py) preserve the plan separately from the original head.

Packing the main plants left intersections in the differently scaled tiller heads. [fit.py](../Detail/Contacts/fit.py) compares 32 main-head arrangements from the same plot. It aligns the tangent and bend plane, scales to preserve local axis length, and penalizes displaced tier endpoints and changes in transverse scale. That correction can reduce variation.

## 5. Give the canopy a rest shape and wind response

The base scene includes raised rows, surrounding terrain, a sky and sunlight. Gravity is represented by the resting curves. The first wind pass uses three pulses with nominal speeds of 3.4, 2.8 and 2.0 m/s. A damped response rotates stalks around their roots. The detailed [wind pass](../Detail/Wind/response.py) uses envelopes computed from grain vertices to adjust neighboring heads. It preserves the root position.

The [blade solver](../Detail/Leaves/solve.py) rotates sections progressively along each leaf, keeping the first section fixed. It samples additional corrections at frames 25, 31, 37, 43, 75 and 99. A 4 Hz spring with damping ratio 0.78 follows the changing load. The saved control grids are checked again. The guard step reduces equilibrium bending where the first pass created contacts within a shoot.

## 6. Fix what the rover sees

At ground level a small repeated edge or identical node spacing becomes conspicuous. The [foliage shaders](../Production/Foliage/organs.py) follow blade fibres and soften midrib colour toward the tip. [Anatomy](../Production/Anatomy/build.py) widens the blade shoulders around the central rib and opens the sheath seam. The [render detail pass](../Production/Detail/build.py) adds vein and stem relief, with higher subdivision and edge detail concentrated in the rover plot.

[Variation](../Production/Variation/build.py) changes node widths and leaf cupping, twist, droop and drying with stable mesh-level seeds. It moves the blade bases with the stalk and applies corresponding edits to the animation shapes. The same seed can recur wherever a mesh is reused. The [comparison](../Production/Variation/verify.py) checks the stored panicle vertices, blade lengths and animation offsets before contact is solved again.

## 7. Recalculate motion and record the field

[flex.py](../Production/Flex/flex.py) integrates a damped response at 96 Hz and stores a key every fourth step. The six-second interval includes both endpoints, giving 145 poses. Three pressure peaks near 1.17, 2.97 and 4.29 seconds have local phase and lag. These are assumed frequencies and damping ratios.

| Deformation | Frequency in Hz | Damping ratio |
|---|---:|---:|
| Stalk | 0.83–1.29 | 0.32 |
| Tiller | 1.30–1.95 | 0.32 |
| Blade | 1.70–3.25 | 0.26 |
| Branch group | 2.20–3.70 | 0.28 |

Stalks bow between moving endpoints. Leaves bend and twist toward the tip. Nine sections along each of 2,051 template branch paths carry the racemes and kernels with them. Two branch groups per tier share responses. The model does not integrate a separate rigid body for each kernel.

The G06 route uses a rounded rover body and mast as contact proxies. The [contact simulation](../Production/Flex/physics.js) runs again after the geometry changes. Additional fleet vehicles are animated copies for the film. The [shot list](../Production/Flex/plan.csv) covers portraits, rows, a wide field view, the rover and daylight, overcast and low-sun lighting. Workbench is used for portraits and wide views. EEVEE handles closer canopy and rover views. Rendering is offline.

## Sources and scope

- The accession links in [Genotypes.csv](../data/Genotypes.csv) point to USDA GRIN records. The selected entries preserve the project's historical inputs. They have not been refreshed against the live database.
- The original design notes cite [Morris et al., supplementary materials](https://doi.org/10.1038/s41586-026-10229-9) for trial information and photo comparisons. Those photographs helped choose the shapes, so they cannot serve as an independent test. No reference photographs or raw supplementary workbooks are included.
- [Earth@Home sorghum morphology](https://evolution.earthathome.org/grasses/andropogoneae/sorghum-morphology/) informed the blade shoulders and sheath opening. The model omits fine ligule hairs.
- The field is synthetic. No scan was assigned to a named accession. Neither the motion coefficients nor the camera output have been calibrated against physical rover measurements.
