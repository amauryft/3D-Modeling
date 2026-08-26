# Ghostkeel (XV95) — build notes

**Base: 105 × 70 mm oval.** Verified against the GW kit's own contents list ("116
components and a Citadel 105 mm Oval base"), not inferred from a sibling unit. The
assembled file already sits on a correct 105.00 × 70.00 mm oval.

## Sources on hand

| Where | What |
|---|---|
| Drive `TAU ARMY/Ghostkeel/Ghostkeel.stl` | **the assembled model** — one 21 MB file, posed, based, resting on z = 0. This is the one being printed. |
| Drive `TAU ARMY/Ghostkeel suit 3/` | a *different, unrelated* Ghostkeel: 10 loose parts + `.3mf`s + its own `GhostKeel.zip`, plus pre-plated `Plate 1..5` / `Ready to Print` / `Supported photon files` folders (resin). Not touched. |
| `TaU/TAU_Ghost_keel_Sneaky+Boi.zip` | the multi-part kit the assembled file appears to come from — 37 STLs (`torso`, `calf_L/R`, `cyclic_ion_raker`, `fusion_colider`, `burst_cannon_x2`, `support_systems_1..4`, both `_hollowed` variants…). Extracted to `TaU/ghostkeel/files/`. Use this if a loadout swap is ever wanted. |

## 2026-08-20 — cleanup and hole closing (v1.1)

**Deliverable:** `Ghostkeel_1.1_claude_clean-and-close.stl` (Drive `TAU ARMY/Ghostkeel/`),
local copy `TaU/ghostkeel/work/Ghostkeel_clean.stl`.
Script: `scripts/ghostkeel_repair.py`. Checker: `scripts/ghostkeel_print_check.py`.
*(Both are model-agnostic and have since been reused on the Stealth Suit; the checker
gained a `--base WxH` flag and the repair script's inside-out test was widened from
`is_watertight` to "has no boundary edges". Neither changes the result here — this
model's two non-watertight shells both enclose positive volume.)*

### What the source actually was

449 shells: 70 real overlapping parts plus **379 zero-volume garbage shells**
(617 faces, 4.6 mm² of surface in total), 2,148 open boundary edges across 311 loops,
inconsistent winding, 475 non-manifold edges, 5 shells wound inside-out. Most of those
open edges belonged to the garbage shells, not to real parts.

### What changed

| | source | v1.1 |
|---|---|---|
| shells | 449 | **70** (0 junk) |
| open boundary edges | 2,148 | **0** |
| non-manifold edges | 475 | 56 |
| winding consistent | no | **yes** |
| shells watertight (of the 70 real) | 67 / 70 | **68 / 70** |
| inside-out shells | 5 | **0** |
| bbox | 105.0 × 100.813 × 69.291 | **identical, delta 0.000000000 mm** |

The two shells that are still not watertight have **no holes** — they carry
multiplicity-4 edges where a surface folds onto itself (55 in the left wing, 1 in a
thruster). That is coincident surface, not an opening; closing it would mean inventing
geometry. Slicers resolve it by winding.

### Measurements — reinforcement was NOT needed, and none was added

Per the standing rule, measured before adding anything:

- erosion test: **one single fragment down to a 1.6 mm neck** (splits into 5 only at
  2.4 mm, and the extra 4 are tiny appendages)
- **0.0 mm³** of material thinner than one 0.4 mm extrusion
- all **70 of 70** shells share material with a neighbour — nothing floats
- thinner leg's minimum cross-section **61 mm²** at z ≈ 18; other leg 177 mm². The feet
  sink ~1.9 mm into a 3.5 mm base. No ankle risk at this scale.
- centre of mass **0.7 mm** from the base centre (r = 0.017 of the oval) — will not tip

There is nothing to reinforce. Adding beads here would have been visible material for
no structural gain.

### Print notes (Bambu A2L, 0.4 mm nozzle)

- 105 × 101 × 69 mm, fits the plate with room to spare. 64.4 cm³ enclosed.
- Prints base-down as-is; min z is exactly 0.
- The base underside **is already flat** — a closed, solid 60-gon oval puck, 3.5 mm
  thick, one flat face at z = 0. Nothing pokes below it. (Checked because the odd
  `render.py` iso panel made it look otherwise; the iso camera is near top-down and the
  base reads as a dish. It isn't.)
- Supports required: 20.9 % of surface area is steeper than a 45° overhang, 4,298 mm²
  of it above z = 10 mm — the wings, the raised cannon and the underside of the
  forward-leaning torso. (That figure counts hidden faces buried inside overlapping
  parts too, so the real support burden is somewhat lower.)
- Model overhangs the base rim by 19.6 mm at the front and 11.2 mm at the back. Legal,
  but it makes the printed model tippy to handle before it is glued down.

## Dead ends worth not repeating

- **Do not classify sliver shells by face count on this kit.** The StarSythe rule
  ("≤ 100 faces = sliver") would have deleted genuine 12- and 82-face parts — thruster
  nozzles carrying 475 mm² of surface. Classify by *thickness and enclosed volume*: the
  junk here tops out at 0.0002 mm³ of hull volume, the smallest real shell holds
  1.9 mm³. Three orders of magnitude of daylight between the two populations.
- **Do not run a height-based degeneracy filter after capping holes.** trimesh's
  `nondegenerate_faces(height=…)` deletes the flat lids that seal sliver gaps, which
  re-opens them; capping them again produces equally flat lids. The repair oscillated
  at 21 holes for three runs before this was found. The 22 "degenerate faces" in the
  source *are* those lids — leave them alone. A zero-area triangle is inert in a
  slicer; an open mesh is not. (Measured: deleting the 22 opens 19 fresh boundary
  loops, 18 of them 3-vertex.)
- **Ear-cut needs validating on a big non-planar rim.** The debris rock's underside is
  a 1,327-vertex loop that wanders 0.7 mm out of plane; projected flat it
  self-intersects, and `mapbox_earcut` emitted overlapping triangles → non-manifold
  edges → the whole cap detached as **55 loose 2-face fragments**. `_cap_faces` now
  checks the lid is a clean topological disc (every rim edge used once, every interior
  edge twice) and falls back to a centroid fan, which is cruder geometrically and
  bulletproof topologically.
- The slow per-shell "voxelise everything except me" attachment probe from
  `starsythe_print_check.py` does not scale to a 420 k-face, 70-shell file. The
  Ghostkeel checker voxel-fills each shell **once** onto a shared lattice and counts
  shared cells instead — same question, one pass, seconds instead of forever.

## Open threads

- Loadout is fixed in the assembled file. Swapping to the fusion collider / burst
  cannons means going back to `TaU/ghostkeel/files/` and re-assembling.
- The two stealth drones that come with the GW kit are not in this model.
