# What was actually checked

[Home](../README.md) · [Methods](methods.md) · [Rebuild](rebuild.md)

Each check describes a particular saved scene. Later geometry and motion edits can invalidate earlier collision counts. Run `python3 check.py` to verify the archived input and evidence checksums and recalculate summary statistics. Run the build stages to repeat the Blender and solver checks.

| Stage | Result | Boundary of the test |
|---|---|---|
| Base | All 1,056 main plants and 1,699 tillers present. 2,057 heads have four tiers each. Root displacement was zero at frames 1, 40, 84 and 145. | [Joint checks](../Rebuild/verify_field.py) use sampled control positions. |
| [Packing](../evidence/summary.csv) | 68,318 initial kernels across 33 templates. 12,676 rotated, 5,895 omitted, 62,423 retained. | Rotated kernels are included in the retained total. G25 retained 1,670 of 2,160. The geometry cannot support a yield estimate. |
| [Main heads](../evidence/heads.csv) | Zero intersecting kernel pairs detected in the 1,056 packed main heads. | A [second convex-hull test](../evidence/crosscheck.csv) agreed on 330 within-tier and 298 cross-tier pairs. All were negative, so the comparison does not establish sensitivity to true overlaps. |
| [Tiller fitting](../evidence/fitted.csv) | [Before fitting](../evidence/before-fit.csv), 14,260 kernels on 973 heads had grain conflicts. After fitting, zero within-head grain conflicts were detected across 3,892,397 kernel instances. | Instances share meshes. Glumes and supporting organs can still intersect. |
| [Wind](../evidence/wind_frames.csv) | Zero detected between-head grain intersections at 145 saved poses in the wind scene. | This predates final branch flex. It does not cover continuous time. |
| [Blade adjustment](../evidence/blade_audit.csv) | Across 30,305 blades the mean intersecting pair count per frame fell from 11,598.61 to 1,825.88. The worst frame retained 2,948 pairs. | Triangle crossings on control grids exclude coplanar contacts, self-intersections and subdivision. No same-shoot crossings were detected after the guard pass. |
| [Shape variation](../evidence/verification.json) | Compared 2,685 unique shoot meshes, 25,082 animation shapes and 29,535 blade anchors. Maximum centreline length discrepancy was about 0.00024 mm. | Mesh reuse explains why there are fewer unique meshes than shoot instances. These are numerical consistency checks. |
| [G06 rover](../evidence/rover.csv) | 27 blades experienced model contact. The [saved overlap report](../evidence/overlap.csv) has no penetration rows. | Tests sampled blade control vertices against a rounded body and mast. They omit face interiors, render relief, detailed hardware and between-frame contacts. |

## What remains uncertain

**Trait coverage.** In [Genotypes.csv](../data/Genotypes.csv), 12 of 33 profiles have a nonblank GRIN panicle length, eight have a glume descriptor and ten have an awn descriptor. A linked accession does not imply that every dimension was measured. Each profile occupies one synthetic plot. Its 32 variants share a template and cannot establish field replication or isolate genotype effects from plot position.

**Contact scope.** The fitted scene has 664,589 of 3,892,397 kernel instances (17.1%) flagged in the [any_other column](../evidence/fitted.csv). The [contact code](../Detail/Contacts/contacts.py) counts a kernel once if it intersects another tested structure, excluding its own support category. These flags include other glumes and branches. They do not establish that each contact is biologically impossible. The zero count in the table concerns grain against grain within a head only.

**Residual overlap.** The adjusted leaf scene still had 1,140–2,948 intersecting blade pairs per frame. Its 145 frames are successive poses of the same field, not independent trials. The counts cannot certify collision-free motion in the final film scene.

## Final motion

The [G06 trace](../evidence/motion-check.csv) records the largest local contribution for each mode over 145 frames. Peak contributions were 95.90 mm for blades, 34.70 mm for stalks, 42.31 mm for tillers and 8.00 and 9.44 mm for the two branch groups. Each mode returned within 0.01 mm of rest at the endpoints. The peaks can occur on different plants and frames. Adding them would misrepresent whole-plant motion.

The model supports inspection and controlled synthetic experiments. A field accuracy claim would require independent plants, measured geometry, calibrated motion and sensor observations. No real-world rover score follows from these results.

## Recheck a completed build

Run `python3 compare.py` after the motion stage. It compares ten output files byte for byte, then compares the blade audit for each frame with a numerical tolerance for floating-point columns. The reference run completed all nine stages on macOS with Blender 5.3.1. Differences on another machine warrant inspection, especially for rounding, library versions and solver choices. The comparison covers reports, not pixel equality or binary Blender file identity.
