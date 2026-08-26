# Stealth Suit (XV25) — build notes

**Base: 32 mm round.** Verified against the GW kit's own contents list — "49 plastic
components … 3x Citadel 32mm Round Bases, 1x Citadel 25mm Round Base" (the 25 mm is the
homing beacon, plus a small flying base for the drone). Not 40 mm; do not reason from
Crisis suits.

**The model on hand is not at that scale — see *Scale* below before printing for play.**

## Sources on hand

| Where | What |
|---|---|
| `~/Downloads/StealthSuitsFusion1.3mf` | Bambu Studio project, **one** suit — the fusion-blaster one — cut out of the 5-suit file (`cut_information.xml` carries a cut id). Single object `StealthSuitsAll5mabefixed.stl`, 168,064 faces. This is the job input. |
| Drive `TAU ARMY/StealthSuits/StealthSuitsAll5.3mf` | the 5-suit plate this was cut from. |
| Drive `TAU ARMY/StealthSuits/xv25_v30_*.stl` | the designer's loose kit parts — `BASE`, `LOWER_BODY`, `upper_body`, `head`, `LEG`/`LEG_RIGHT`, `arm_left`/`arm_RIGHT`, `burst_v4`, `FusionBlasterScaledV3`, feet. Use these for a loadout swap. |
| Drive `…/xv25_pose_1_v1.stl`, `xv25_POSE2..5.stl` | five pre-posed whole suits, 52 mm tall, no base. |
| Drive `…/xv25_v31.f3z` | the original Fusion 360 archive (41 MB). |

## 2026-08-25 — clean-and-close + reinforcement measurement (v1.1)

**Deliverable:** `StealthSuitFusion_1.1_claude_clean-and-close.stl`
(Drive `TAU ARMY/StealthSuits/`), local copy
`TaU/stealth_suit/work/StealthSuit_clean.stl`. Source kept as
`TaU/stealth_suit/work/StealthSuit_source.stl`.
Script: `scripts/ghostkeel_repair.py` (model-agnostic despite the name).
Checker: `scripts/ghostkeel_print_check.py --base 64 --deep`.

### What the source actually was

Much cleaner than the Ghostkeel. 16 shells: 15 real overlapping parts, the 64 mm base
among them, plus **one** 28-face garbage sliver (0.35 mm thick, 0.009 mm³ of hull
volume, fully buried inside another part). 114 open boundary edges in 22 loops, all
tiny — 16 loops of ≤4 verts, 6 of 5–10, **no loop over 20 verts**, i.e. cracks rather
than genuine openings. Zero non-manifold edges. Winding globally consistent, but the
29,706-face pelvis shell was wound **inside-out** (volume −1,185 mm³).

### What changed

| | source | v1.1 |
|---|---|---|
| shells | 16 | **15** (0 junk) |
| open boundary edges | 114 | **0** |
| shells with holes | 5 | **0** |
| inside-out shells | 1 | **0** |
| non-manifold edges | 0 | 17 |
| faces | 168,064 | 168,084 |
| bbox | 64.0 × 69.593 × 60.854 | **identical, delta 0.000000000 mm** |

The 17 non-manifold edges are all **multiplicity 4** — coincident surface where a face
folds onto itself, created by the lids. They are not openings; slicers resolve them by
winding. Same trade the Ghostkeel took, in the same direction: an open mesh is the
defect that matters, a fold is not.

**Solid unchanged:** voxel occupancy at 0.25 mm before vs after — 47.29 cm³ both ways,
+2.234 mm³ (the lids) / −0.016 mm³ (the sliver), symmetric difference **0.0048 %**.
Renders side by side are indistinguishable.

### Measurements — reinforcement was NOT needed, and none was added

Per the standing rule, measured before adding anything, on the file as delivered:

- erosion test: **one single fragment down to a 1.6 mm neck**. At 2.4 mm one 33 mm³
  appendage (a right-shoulder pod, ~[83, 270, 46]) separates; the body stays whole.
- material thinner than one 0.4 mm extrusion: the checker reports 0.0 mm³, but see
  *Dead ends* — **that metric is vacuous at its 0.25 mm pitch and can only ever
  return zero**. Measured properly on the welded v1.2 it is 0.18 % of the model,
  all of it edge discretisation.
- all **15 of 15** shells share material with a neighbour — nothing floats. The two
  feet sink 4.7 mm and 3.2 mm into a 7 mm base.
- legs: two islands the whole way up, minimum cross-section **63 mm²** per leg at
  z ≈ 9–11 mm. No ankle risk.
- centre of mass **3.1 mm** from the base centre (r/R = 0.10 on a 32 mm radius) — will
  not tip.

Nothing to reinforce. Beads here would be visible material for no structural gain.

### Shell map — nothing in this model is welded

`python3 scripts/shell_map.py <file> -o out.png --labels ...` (written for this job,
model-agnostic) colours every connected component and reports the joints. Output:
`TaU/stealth_suit/work/StealthSuit_shells.png`.

All 15 shells are separate, held together only by overlap. Labels below are inferred
from position, not from part names — the STL carries none.

| # | part | faces | own mm³ | attached to |
|---|---|---|---|---|
| 0 | torso + backpack | 43,418 | 9,996 | pelvis, both upper arms, L thigh, L shoulder pod |
| 1 | pelvis | 29,744 | 1,186 | torso, both thighs |
| 2 | L upper arm | 18,546 | 695 | torso, L forearm |
| 3 | R upper arm | 14,406 | 679 | torso, R forearm |
| 4 | R thigh | 12,034 | 800 | pelvis, R shin |
| 5 | L thigh | 11,970 | 800 | torso, pelvis, L shin |
| 6 | L shoulder pod | 7,156 | 248 | **torso only** |
| 7 | R forearm | 6,360 | 1,099 | R upper arm, fusion blaster |
| 8 | L forearm | 6,254 | 1,226 | **L upper arm only** |
| 9 | L shin | 5,350 | 1,334 | L thigh, L foot, base |
| 10 | R shin | 5,350 | 1,334 | R thigh, R foot, base |
| 11 | fusion blaster | 4,176 | 2,068 | **R forearm only** |
| 12 | L foot | 1,598 | 464 | L shin, base |
| 13 | R foot | 1,598 | 464 | R shin, base |
| 14 | base (64 mm) | 124 | 22,375 | both shins, both feet |

4/5 and 9/10 and 12/13 are exact mirrored pairs (identical volumes to 3 dp).

**Judge these joints by depth, not by shared volume.** Shared volume is dominated by
how big the contact patch is; depth is how far one part is buried in the other, and
that is what survives a rescale. Thinnest first:

| joint | shared | depth | at 0.5× |
|---|---|---|---|
| R shin + base | 3.3 mm³ | 0.50 mm | 0.25 mm |
| L shin + L foot | 31.3 mm³ | 0.71 mm | 0.36 mm |
| L thigh + L shin | 17.2 mm³ | 1.00 mm | 0.50 mm |
| torso + pelvis | 63.1 mm³ | 1.12 mm | 0.56 mm |
| L upper arm + L forearm | 29.1 mm³ | 1.12 mm | 0.56 mm |
| torso + L thigh | 6.6 mm³ | 1.12 mm | 0.56 mm |
| R thigh + R shin | 28.8 mm³ | 1.22 mm | 0.61 mm |
| pelvis + R thigh | 27.7 mm³ | 1.22 mm | 0.61 mm |
| R forearm + fusion blaster | 43.3 mm³ | 1.22 mm | 0.61 mm |
| torso + R upper arm | 31.4 mm³ | 1.41 mm | 0.71 mm |
| R shin + R foot | 38.9 mm³ | 1.50 mm | 0.75 mm |
| torso + L upper arm | 21.1 mm³ | 1.66 mm | 0.83 mm |
| R upper arm + R forearm | 39.2 mm³ | 1.80 mm | 0.90 mm |
| torso + L shoulder pod | 86.4 mm³ | 1.87 mm | 0.94 mm |
| pelvis + L thigh | 155.7 mm³ | 2.92 mm | 1.46 mm |
| R foot + base | 329.5 mm³ | 3.50 mm | 1.75 mm |
| L foot + base | 466.4 mm³ | 4.50 mm | 2.25 mm |

The two shallow leg joints are not a risk: both legs are also buried in the base
independently, so the base carries them. The parts to watch are the three with a
**single** attachment — L forearm (1.12 mm), fusion blaster (1.22 mm), L shoulder pod
(1.87 mm). Lose that one joint and the part prints as a loose island.

Note this is a *pairwise* number and the union's own neck is what actually prints; the
erosion test on the union says 1.6 mm, and that is the figure to scale.

### Scale — the one open problem

The model is at the **designer's native scale, roughly 2× tabletop**: 64.0 mm round
base (legal is 32 mm), 7 mm base thickness (standard is 3.5 mm), 53.9 mm of suit above
the base. The designer's own `BASE` part measures ~64 mm across too, so this is how the
kit was authored — it is not a unit slip introduced in Bambu Studio.

Base size is the regulated dimension, and 64 mm is not even a Citadel size. If it is
going to be played with, it needs halving. **Halving changes the reinforcement verdict**
— every neck halves with it:

| | as delivered | at 0.5× (32 mm base) |
|---|---|---|
| model holds together down to | 1.6 mm neck | 0.8 mm = 2 extrusion widths |
| shoulder-pod neck | 2.4 mm | 1.2 mm |
| min leg cross-section | 63 mm² | 15.8 mm² |
| base thickness | 7 mm | 3.5 mm |

0.8 mm is printable on a 0.4 mm nozzle but it is the floor, not comfort. **Re-run the
erosion test after any rescale** rather than assuming this pass carries over.

### Print notes (Bambu A2L, 0.4 mm nozzle), at the delivered 2× scale

- 64.0 × 69.6 × 60.9 mm, 47.3 cm³ of solid. Rests on z = 0 exactly; prints base-down.
- Supports: 25.9 % of surface area is steeper than a 45° overhang, 2,508 mm² of it
  above z = 10 — the fusion blaster and its arm, the shoulder pods, the underside of
  the crouched torso. (That counts faces buried inside overlapping parts, so the real
  burden is lower.)
- The suit overhangs the base rim by **9.5 mm** at the widest — the fusion blaster
  reaches out to r = 41.5 mm on a 32 mm base radius. Tippy to handle until glued down.
- **Frame: this file's suit faces −Y**, not +Y. The fusion blaster points to −Y and the
  jetpack/vents face +Y, so `render.py`'s "front" panel is actually the model's back.
  Confirmed from the geometry, per the frame rule.

## 2026-08-25 — Blender export, rescale to 32 mm, weld (v1.2)

**Deliverables:**
- `TaU/stealth_suit/work/StealthSuit_clean.blend` — the 2× multi-shell model as 15
  named Blender objects (`00_torso_backpack` … `14_base_64mm`), Z up, unrotated.
  Script: `scripts/stealthsuit_to_blend.py` (trimesh writes a named-object OBJ at 3 dp,
  Blender imports it split-by-object and saves). Verified through Blender 5.2:
  15 objects, 168,084 tris, extents 64.000004 × 69.593994 × 60.854 — the 3 dp OBJ
  writer is the only deviation, ≤ 0.001 mm.
- `StealthSuitFusion_1.2_claude_rescale-32mm-weld.stl` (Drive `TAU ARMY/StealthSuits/`),
  local `TaU/stealth_suit/work/StealthSuit_32mm_welded.stl`. Script:
  `scripts/stealthsuit_rescale_weld.py`.

### Boolean union still fails — and now we know exactly why

Worth retrying, because the standing rule's stated reason (parts are open shells) no
longer held after v1.1 closed all 15. manifold3d still refuses: **"Not all meshes are
volumes!"** Four shells — torso, pelvis, both upper arms — carry multiplicity-4 folds.
A fold is not a hole, but it is not a manifold volume either. So the rule stands, with
a sharper reason: *closing the holes is not sufficient for a boolean; the folds have to
go too.*

### What the weld is

Voxel remesh, the documented path. Transform (base centre → XY origin, min z → 0,
uniform 0.5×) → per-shell orthographic voxel fill at **0.1 mm** onto one lattice →
`binary_fill_holes` → marching cubes at level 0.5 → `(v - 1) * pitch + origin` to get
back to mm → invert → Taubin (lamb 0.5, nu 0.53, 12 it) → one uniform ×0.996645 so the
base measures exactly 32.000 → re-seat.

| | pre-weld (v1.1, ×0.5) | v1.2 welded |
|---|---|---|
| shells / bodies | 15 | **1** |
| watertight | no | **yes** |
| open boundary edges | 0 | 0 |
| non-manifold edges | 17 | **0** |
| faces | 168,084 | 1,293,844 |
| base | 64 mm → 32 mm | **32.000 mm** |
| extents | 31.89 × 34.68 × 30.32 | 32.01 × 34.78 × 30.42 |
| file | 8.4 MB | 64.7 MB |

`binary_fill_holes` matters: the orthographic fill leaves **280 sealed air pockets**
(3.96 mm³) between overlapping parts, and marching cubes turns every one into an
inverted inner surface — 280 extra bodies in the output. Filling them first is what
makes the result a single body.

**Fidelity, measured** (60 k samples on the welded surface, distance to the pre-weld
surface): median **0.069 mm**, p95 0.128 mm, p99 0.267 mm, max 1.12 mm. The max sits
where the weld deliberately bridges a crevice between two overlapping parts. Median
deviation is about a sixth of a nozzle width. Renders show stairstep banding on the
big smooth panels; the amplitude is ≤ 0.05 mm, which no 0.4 mm nozzle resolves — the
flat-shaded render exaggerates it badly.

### Reinforcement — measured again on the welded solid, still not needed

The weld *improved* the necks, because fusing the shallow overlaps turns them into
solid material:

| | v1.1 multi-shell at ×0.5 | v1.2 welded |
|---|---|---|
| single fragment down to | 1.0 mm neck | **1.6 mm neck** |

At 1.6 mm it splits off one 1.4 mm³ appendage; everything else stays whole. 1.2 mm is
three extrusion widths on a 0.4 mm nozzle. Features thinner than 0.4 mm total
**10.97 mm³ (0.18 %)** in 4,537 clusters, none over 0.5 mm³ — edge discretisation, not
walls. Nothing was added.

## 2026-08-25 — decimation (v1.3, the one to print)

**Deliverable:** `StealthSuitFusion_1.3_claude_decimate-400k.stl` (Drive
`TAU ARMY/StealthSuits/`), local `TaU/stealth_suit/work/StealthSuit_32mm_welded_400k.stl`.
Tool: `scripts/decimate_check.py` (general — decimates to several targets and reports
two-sided sampled deviation against the full-res mesh).

The 0.1 mm remesh produced 1.29 M faces / 64.7 MB for a 32 mm model, which is far more
than a 0.4 mm nozzle can use. Four targets measured, deviation sampled **both ways** —
one direction alone lies, because a decimated mesh can lie entirely on the original's
surface while having flattened a spike the original had:

| target | MB | folds | p95 dec→full | max | p95 full→dec | max |
|---|---|---|---|---|---|---|
| 600 k | 30.0 | 3 | 0.0017 | 0.0075 | 0.0017 | 0.0086 |
| **400 k** | **20.0** | **9** | **0.0032** | **0.0155** | **0.0032** | **0.0139** |
| 250 k | 12.5 | 259 | 0.0051 | 0.0235 | 0.0050 | 0.0189 |
| 150 k | 7.5 | 451 | 0.0081 | 0.0333 | 0.0082 | 0.0320 |

Chose 400 k. Deviation from the full-res weld is **0.0032 mm at p95, 0.016 mm worst
case** — two orders of magnitude under a nozzle width, and the zoom renders are
indistinguishable. Cumulative deviation from the pre-weld multi-shell surface is
unchanged from v1.2 (p50 0.068, p95 0.127), i.e. decimation added nothing measurable
on top of the weld.

**The cost is folds, not holes.** `fast_simplification` collapses two surfaces onto
each other in thin regions, so multiplicity-4 edges appear and grow fast below 400 k
(9 at 400 k, 259 at 250 k). Open boundary edges stay at **0** at every level. So v1.3
is not strictly watertight where v1.2 was — but it has no openings, one body, identical
volume to 4 dp, and 9 folds is better hygiene than v1.1 shipped with. Print v1.3; keep
v1.2 as the reference master.

Two post-steps `fast_simplification` needed and does not do itself:

- it left **three 2-face flakes** as separate shells (0.0007 mm² each). Stripped.
- it moved min z to 0.000102. Re-seated to exactly 0.

Necks and thin material re-checked on v1.3 and match v1.2: one fragment down to a
1.2 mm neck, 10.9 mm³ (0.18 %) thinner than 0.4 mm.

## 2026-08-25 — identifying our suit in the 5-suit plate

Drive `StealthSuitsAll5.3mf` — 764,900 faces, five figures on five 64 mm bases (same
2× scale as ours). Isolated per the standing rule: **weld first, then group shells by
nearest base centroid** — never a bounding-box crop; the 64 mm bases are wider than the
per-figure slot and a crop would slice them. Render:
`TaU/stealth_suit/work/StealthSuits_all5_figures.png`.

| plate figure | base centre | faces | real shells | weapon shell | z height |
|---|---|---|---|---|---|
| **fig 0 — OURS** | (79.5, 198.0) | 168,064 | 15 | 2,068 mm³ fusion blaster | 60.85 |
| fig 1 | (262.4, 198.0) | 91,472 | 8 | pre-merged, can't read | 63.28 |
| fig 2 | (173.2, 198.0) | 168,064 | 15 | 2,068 mm³ fusion blaster | 73.70 |
| fig 3 | (222.6, 110.3) | 169,880 | 15 | 5,732 mm³ burst cannon | 82.46 |
| fig 4 | (133.7, 115.4) | 167,420 | 16 | 5,732 mm³ burst cannon | 62.54 |

**Ours is fig 0**, proved not by eye but by a rotation- and translation-invariant
fingerprint: identical per-shell face-count multiset *and* inter-shell centroid distance
**RMS 0.0000 mm**. Base centre (79.5, 198.0) on the plate.

### There are no duplicate figures

The obvious plan — process one suit, delete its identical twins, drop copies of the
processed one in their place — has nothing to work on. **No two of the five are rigid
copies.**

- fig 0 and fig 2 have *identical shell face counts* — same part library, right down to
  the triangle — but their inter-shell distances differ by **RMS 1.39 mm**. Different
  pose, not a copy. Their z heights (60.85 vs 73.70) settle it independently: a Z-yaw
  cannot change height.
- fig 1 is structurally different again: 8 shells with one 87,154-face merged body. It
  has already been welded or decimated by someone.
- fig 4 carries a 70,309-face merged torso plus 20 junk slivers.

So face count alone does not identify a figure here, and neither does bounding box.
**Use the invariant fingerprint** (sorted real-shell face counts + sorted inter-shell
centroid distances); it separates pose from identity in one number.

Loadout split is **2 fusion (fig 0, fig 2) and 3 burst cannon (fig 1, 3, 4)** — the
right counts, but ours is one of the *two*, not one of the three.

### Looking at all five in Blender

`TaU/stealth_suit/work/StealthSuits_ALL5.blend` — all five at their **plate
coordinates**, one object per figure, each in its own named collection
(`plate_fig0_OURS_fusion` … `plate_fig4_burst`). 18.1 MB. Built with
`scripts/stls_to_blend.py`, which generalises the single-mesh
`stealthsuit_to_blend.py`; pass `--split-shells` for the 91-object version.

Watch out: **`StealthSuit_clean.blend` contains only fig 0.** It is the single-suit
working file, 15 objects, and opening it looking for five suits finds one. Different
file, different job.

Round-trip check through Blender: every figure's extents and base centre come back
exact. fig 4 loses **4 triangles** of 167,420 — the 3 dp OBJ writer collapses four of
its 19 junk sliver flakes (0.01–0.07 mm², 0.02–0.06 mm thick) to zero area and Blender
drops them. Nothing visible; the bounding box is unchanged.

### Pose comparison — every one of the five is posed differently

`scripts/pose_match.py` (written for this): each figure sits on its own base at z = 0,
so the only free parameter between two of them is a yaw. Sweep yaw, then measure the
residual. **The base is excluded** — it is a rotationally-symmetric 64 mm disc and ~80 %
of the sampled surface, so leaving it in makes every pair look like a match.

| pair | best yaw | mean | p95 | verdict |
|---|---|---|---|---|
| fig 2 ↔ fig 3 | 2.25° | 0.95 | 3.35 | same parts, different pose |
| fig 1 ↔ fig 4 | 1.75° | 2.18 | 9.64 | different pose |
| fig 0 ↔ fig 4 | 315.50° | 2.50 | 7.29 | different pose |
| fig 0 ↔ fig 1 | 323.50° | 3.04 | 9.46 | different pose |
| fig 2 ↔ fig 4 | 150.25° | 3.63 | 12.58 | different pose |
| fig 0 ↔ fig 2 | 43.50° | 3.65 | 13.42 | different pose |
| fig 1 ↔ fig 2 | 340.00° | 3.84 | 16.91 | different pose |
| fig 0 ↔ fig 3 | 47.25° | 4.26 | 16.01 | different pose |
| fig 3 ↔ fig 4 | 147.00° | 4.33 | 14.36 | different pose |
| fig 1 ↔ fig 3 | 342.75° | 4.54 | 21.41 | different pose |

**No pair is a rigid copy.** Closest is fig 2 ↔ fig 3 at 0.95 mm mean — and those two
carry different weapons, so that is "similar stance, different gun", not a duplicate.
Control: fig 0 vs our own `StealthSuit_source.stl` scores **0.0000 mm**, which is what a
real duplicate looks like.

Per-figure pose signature, base removed:

| | height | reach from base centre |
|---|---|---|
| fig 0 (ours) | 60.85 mm | 37.59 mm — crouched, gun forward-low |
| fig 1 | 63.28 mm | 54.38 mm — longest reach, cannon level |
| fig 2 | 73.70 mm | 33.39 mm — tallest of the fusion pair, gun raised |
| fig 3 | 82.46 mm | 42.50 mm — tallest overall, cannon up |
| fig 4 | 62.54 mm | 52.24 mm — cannon forward |

## 2026-08-25 — all five through the pipeline, feet unified (v1.4 / fig1-4 v1.1)

**Deliverables** (Drive `TAU ARMY/StealthSuits/`, 400 k faces / 20.0 MB each), local
`TaU/stealth_suit/batch/`:

| plate figure | Drive file | extents mm | folds |
|---|---|---|---|
| fig 0 (ours) | `StealthSuitFusion_1.4_claude_seat-weld-32mm.stl` | 32.01 × 34.79 × 31.21 | 8 |
| fig 1 | `StealthSuitFig1Burst_1.1_claude_seat-weld-32mm.stl` | 32.01 × 43.16 × 31.41 | **0** |
| fig 2 | `StealthSuitFig2Fusion_1.1_claude_seat-weld-32mm.stl` | 32.01 × 32.69 × 36.59 | 4 |
| fig 3 | `StealthSuitFig3Burst_1.1_claude_seat-weld-32mm.stl` | 32.01 × 38.48 × 40.67 | 2 |
| fig 4 | `StealthSuitFig4Burst_1.1_claude_seat-weld-32mm.stl` | 33.20 × 42.08 × 31.31 | 2 |

All five: **1 body, 0 open boundary edges, base exactly 32.000 mm, min z = 0.** fig 1
came out strictly watertight (0 folds). Driver: `scripts/stealthsuit_batch.py`
(repair → seat → 0.5× → weld → decimate, importing the existing scripts as modules).

**v1.4 supersedes v1.3.** Same figure, but the unified seating raised it 0.75 mm at
final scale, so v1.3's height (30.42) and v1.4's (31.21) differ. Print v1.4 with the
rest of the squad; v1.3 only matches itself.

### The seating problem, and what "unified" had to mean

The sculptor dropped every foot into its base by a different amount. Measured on the
plate at 2× scale, foot-into-base engagement ran **1.00 mm (fig 3) to 4.53 mm (fig 0)**,
and the two feet of one figure differed by up to 1.5 mm. Ours was the outlier, sunk
deepest — so "unify by sinking everything to a minimum" would have made it worse. The
fix moves each figure **as a rigid whole, up or down**, until its shallowest foot is at
exactly 2.00 mm (1.00 mm at final scale):

| | shallowest foot before | move | after |
|---|---|---|---|
| fig 0 | 3.50 mm | **raised** 1.50 | 2.00 / 3.50 |
| fig 1 | 1.50 mm | sunk 0.50 | 2.00 |
| fig 2 | 1.50 mm | sunk 0.50 | 2.00 / 2.00 |
| fig 3 | 1.00 mm | sunk 1.00 | 2.00 / 2.50 |
| fig 4 | 2.00 mm | none | 2.00 / 2.50 |

Rigid translation, so **no pose was changed**. What this deliberately does *not* do is
equalise the two feet of a single figure against each other — that means moving one leg
relative to the other, which is a pose change and the user's call.

### Two things that were nearly measured wrong

- **Not every shell that touches the base is a foot.** On fig 0 the *shins* graze the
  base too, by 0.5 mm and 2.0 mm. Taking the shallowest contact overall picked a shin,
  and seating on it sank the figure 1.5 mm — burying both feet 4.5 mm deep, the exact
  opposite of the intent. `feet()` now clusters base contacts by XY (the legs are ~26 mm
  apart, a shin sits ~4 mm from its own foot) and keeps the lowest shell per cluster.
- **Pairwise overlap depth is not the printability number for a welded model.** The
  thinnest joint in the whole plate is shin↔foot at 0.71 mm (0.35 mm at final scale),
  which sounds alarming — but the weld only needs overlap larger than the voxel (0.1 mm),
  and the *union* at the ankle is the full width of the leg. Post-weld erosion confirms
  it: every figure holds together down to a 0.8 mm neck. Judge a multi-shell model by
  pairwise depth; judge a welded one by the union's neck.

### Remaining weak spot — one, and it is minor

fig 4 has a **0.72 mm³ web at [-2.2, -3.6, 18.3]** on a neck between 0.6 and 0.8 mm —
the only sub-0.8 mm neck across all five. Located by highlighting a 2.5 mm ball around
it and rendering (`nub_hl.png` workflow): it sits **in the crevice between the burst
cannon's rear housing and the chest**, on the model's forward-left.

**Decision: leave it.** Reasons, in order:

- **Not structural.** At a 1.6 mm neck threshold fig 4 is a single fragment — the cannon
  is carried by the arm, not by this web. Only 0.72 mm³ ever detaches.
- **Not something the pipeline invented.** It is a narrow throat in the sculpt. The weld
  reproduces exactly what a slicer would have unioned from the overlapping shells.
- 0.6–0.8 mm is 1.5–2 extrusion widths on a 0.4 mm nozzle, so material gets laid there.

Every alternative is worse: a hidden bead cannot hide in a *visible* crevice (SKILL §5);
deleting the web opens a visible gap between gun and chest; a local closing to thicken it
fills the panel line it sits in, which is the failure mode CLAUDE.md explicitly bans.
A coarser weld pitch would fatten it to ~0.85 mm but costs resolution everywhere else.

The one check worth doing is in the slicer, not here: preview fig 4 in Bambu Studio and
look at that spot. If it skips the web, it is a cosmetic film, not a break.

Caveat on the diagnosis: mapping the final-file coordinate back through the
scale-and-reseat chain landed ~2 mm off, so the *parent part* was never pinned by
coordinate. The render is unambiguous about the location; the part name is not claimed.

## 2026-08-25 — print plates, and a correction to the printer assumptions

**Deliverables** (Drive `TAU ARMY/StealthSuits/`, local `TaU/stealth_suit/plates/`):

| plate | contents | footprint | tallest | STL | 3MF |
|---|---|---|---|---|---|
| `PLATE_StealthSuits_A_burst_x3_1.1_claude_plate` | fig 1, fig 3, fig 4 | 127.2 × 43.2 mm | 40.67 mm | 60.0 MB | 23.5 MB |
| `PLATE_StealthSuits_B_fusion_x2_1.1_claude_plate` | fig 0 (ours), fig 2 | 79.0 × 34.8 mm | 36.58 mm | 40.0 MB | 15.6 MB |

Split by loadout, which is also the 3/2 split. Built by `scripts/make_plates.py`.
Figures are **translated in XY only** — never rotated or rescaled — so every measurement
already taken still holds. 15 mm of clear air between bounding boxes, verified pairwise,
which clears the 5 mm auto-brim plus 2 mm skirt on both sides. Both plates centred on the
bed with >100 mm of margin on every side.

Both formats written: the `.stl` follows the project's existing merged-plate convention,
the `.3mf` carries the figures as separate named objects, which is what you want in
Bambu Studio if you plan to move any of them. Verified by reloading the 3MFs — object
count, names and world bounds all come back correct.

### Correction: the printer is a 0.2 mm nozzle, not 0.4

`Metadata/project_settings.config` inside the user's own 3MF says
`printer_model = Bambu Lab A2L`, `printer_settings_id = Bambu Lab A2L 0.2 nozzle`,
`nozzle_diameter = ['0.2']`, `printable_area = 330 × 320`, `printable_height = 325`.

Every print judgement recorded above this section was reasoned against a 0.4 mm nozzle,
because that is what `CLAUDE.md` says. **The real numbers are better, not worse:**

| | as judged (0.4 nozzle) | actual (0.2 nozzle) |
|---|---|---|
| fig 4's thin web, 0.6–0.8 mm | 1.5–2 extrusion widths | **3–4 extrusion widths** |
| minimum neck, 1.2 mm | 3 widths | **6 widths** |
| "material thinner than one extrusion" threshold | 0.4 mm | 0.2 mm — the 10.9 mm³ figure is measured against the wrong, stricter bar |
| weld voxel pitch 0.1 mm | 4× finer than the nozzle | 2× finer — still under it, but less headroom |

Confirmed by the user 2026-08-25 and recorded in `CLAUDE.md` under **The printer**.
`NOZZLE` corrected from 0.4 to 0.2 in `ghostkeel_print_check.py` (now also takes
`--nozzle`) and `starsythe_print_check.py`, plus the pitch comments in
`stealthsuit_rescale_weld.py` and `starsythe_simplify.py`. The docstrings in
`starsythe_seat_arms.py` and `starsythe_reinforce.py` still quote 0.4 — left alone
deliberately, they record what was measured and decided at the time, and their
conclusion (a 0.38–0.50 mm air gap will not fuse) only gets stronger with a finer nozzle.

Re-measured against the real 0.2 mm nozzle, all five finals:

| | thinner than 0.2 mm | % of model | largest cluster |
|---|---|---|---|
| fig 0 | 4.0 mm³ | 0.06 % | 0.08 mm³ |
| fig 1 | 5.5 mm³ | 0.08 % | 0.17 mm³ |
| fig 2 | 4.1 mm³ | 0.07 % | 0.04 mm³ |
| fig 3 | 5.1 mm³ | 0.08 % | 0.09 mm³ |
| fig 4 | 5.6 mm³ | 0.08 % | 0.26 mm³ |

Not one cluster above 0.5 mm³ on any figure — it is edge discretisation, not walls. The
earlier "10.9 mm³ / 0.18 %" figures were measured against the wrong 0.4 mm bar.

## Dead ends worth not repeating

- **The checker's "material thinner than one 0.4 mm extrusion: 0.0 mm³" was vacuous.**
  `G & (edt <= NOZZLE/2)` at PITCH 0.25 can only ever return zero — the smallest
  non-zero distance an interior cell can have is the pitch itself, and 0.25 > 0.2. It
  had reported a clean 0.0 on every model it was ever run on. Fixed in
  `ghostkeel_print_check.py` (opening-based, threshold stated in the output) and the
  general lesson is now in SKILL §5 *Metrics that lie*.
- **PITCH 0.25 is too coarse for a 32 mm model.** The welded solid reads "one fragment
  down to 2.4 mm" at 0.25 mm pitch and "splits at 1.6 mm" at 0.08 mm. Coarse voxels
  merge what fine ones separate. The checker now takes `--pitch`; use ~0.08 on a
  32 mm mini.
- **`skimage` was missing** and the voxel-remesh recipe needs it for marching cubes.
  Added to `requirements.txt` along with `lxml` (trimesh's 3MF reader).

- **`is_watertight` is the wrong test for "is this shell inside-out".** The pelvis shell
  has no holes but carries 11 multiplicity-4 folds, so `is_watertight` is False and
  `ghostkeel_repair.py`'s old `if c.is_watertight and c.volume < 0` never fired — it
  shipped the shell still inverted. A shell with no *boundary* edges still encloses a
  volume and the sign is still meaningful. Fixed: the script now uses `_has_no_holes()`.
- **Do not cap boundary loops on the whole mesh instead of per shell.** Tried it as a
  way to avoid the submesh round-trip: only 18 of 22 loops closed (4 branch at
  non-manifold vertices and have no well-defined lid), leaving 40 open edges. The
  per-shell path in `ghostkeel_repair.py` closes all 22, because the submesh re-weld
  merges the coincident rim vertices first. Slower, right answer.
- The 65 mm³ of "sub-0.4 mm material" an opening-based probe at 0.2 mm pitch reports is
  a **voxel-skin artifact** on sloped surfaces — 2,957 clusters, largest 0.9 mm³, spread
  over every curved edge in the model. The distance-transform metric the checker uses
  says 0.0 mm³, and that is the truthful one. Don't re-litigate this.

## Open threads

- **Rescale to a 32 mm base** — not done, deliberately: it is a scale decision, not a
  mechanical one, and it needs the erosion test re-run afterwards.
- The other four suits in `StealthSuitsAll5.3mf` have had none of this done to them.
  Same pipeline applies; expect the same class of defects.
- Loadout is baked in. Burst-cannon variants mean re-assembling from the loose
  `xv25_v30_*` parts in Drive.
