# Piranha (TX-4 proxy) — build notes

Source kit: `TaU/Piranha/` — `piranha.stl` (1 442 454 faces), plus `Piranha.blend`,
three identical GLBs (`Piranha-1-original`, `-2-Remeshed`, `-clean` are byte-for-byte
the same file — md5 `8ac051a8…`, so ignore two of them) and `piranha.3mf`, which is the
user's own Bambu Studio project for the **first print**.

## Units — read this before touching the file

`piranha.stl` **is authored in inches.** The Bambu project records
`source_in_inches = 1` and then applies a further `0.94485931415983615` scale, so the
as-printed size is

    file units x 25.4 x 0.94485931415983615  =  113.4 x 120.0 x 61.5 mm

Every number in this file is in **as-printed mm**. `scripts/piranha_repair.py` bakes
that factor in as `SCALE`. The repaired STL is written **already at final mm scale and
bed-ready** — import at 100 %, do *not* re-apply the inch conversion, the 0.9449, or the
old project's ~3° orientation rotation.

## Why the first print failed — both causes measured

The user reported: (1) the base-to-model connection needed to be stronger, and (2) one
wing fell off along with the two weapons mounted on it. Both were confirmed numerically.

**The model is seven separate shells, and five of them float in mid-air.** Welding with
`process=True` and splitting gives 7 watertight bodies. Boolean intersection between
every add-on and its parent returned **zero volume**; a sampled-KD-tree distance check
gave the actual clearances:

| shell | what it is | attaches to | clearance |
|---|---|---|---|
| 0 | hull + one wing + pylon + rock base | — | — |
| 1 | **the wing that fell off** | 0 | **0.216 mm** |
| 2 | weapon pod, wing B inner | 1 | 0.309 mm |
| 4 | weapon pod, wing B outer | 1 | 0.634 mm |
| 3 | weapon pod, wing A inner | 0 | 0.545 mm |
| 5 | weapon pod, wing A outer | 0 | 0.781 mm |
| 6 | Ø64.6 base disc | 0 | **fused** — 3046 mm³ of real overlap |

Nothing joined the wing or any pod to anything. They printed attached only by
incidental extrusion smear where the gap was narrowest (0.216 mm ≈ one extrusion width
at 0.2 mm nozzle), which is exactly a joint that survives the print and fails in
handling. The base disc is the only genuinely fused joint in the whole model.

**The pylon necks to Ø2.60 mm at the top.** *(Corrected in v1.5 — it was first reported
as Ø3.09; see "The neck I under-measured" below.)* Isolating the pylon as its own component
and sectioning it: a vertical rod on the axis (0, 0) running z −24.1 → −3.4, tapering
from Ø4.6 at the foot to **Ø2.60 / 5.29 mm² at z = +0.25**, where it meets the fuselage.
The narrowest point is at the *top*, where the bending moment on a 113 × 120 mm
cantilevered ship is highest, and it is printed across layer lines. At z = −15 the
entire model's cross-section is that one Ø4.0 mm circle.

## What was built

`scripts/piranha_repair.py` — seats every floating shell into real interpenetration
along its measured closest-approach direction, and adds a coaxial Ø6.0 mm sleeve over
the pylon.

Result, verified by boolean intersection after the move:

| joint | bonded cross-section | movement |
|---|---|---|
| wing → hull | **143.6 mm²** (was 0) | 1.02 mm |
| pod C → wing | 15.9 mm² (was 0) | 1.31 mm |
| pod E → wing | 10.2 mm² (was 0) | 1.63 mm |
| pod D → hull | 17.2 mm² (was 0) | 1.55 mm |
| pod F → hull | 14.8 mm² (was 0) | 1.78 mm |
| pylon (v1.5) | Ø6.00 mm / 28.3 mm² (was Ø2.60 / 5.29) | ×5.3 area, **×12.3 bending** |

### Base disc refit to Ø60 (v1.2)

The authored disc is a 32-sided cylinder, **Ø64.55 x 3.470 mm, tilted 3.065° off the
model's +Z and 2.237 mm off the pylon axis**. *The tilt is not an error* — it is what
makes the disc parallel to the print bed once the ship is oriented, and it matches the
~3° rotation in the user's own Bambu build transform. `refit_base_disc()` therefore
keeps the authored plane, normal and thickness exactly, and changes only the diameter
and the in-plane centre: **Ø60.000, centred on the pylon axis to 0.00000 mm**, rebuilt
at 128 sides because 32 facets visibly at this size. Still fused to the rock base
(2550 mm³ of interpenetration, was 3046) and still the lowest point of the model
(z −32.05 vs the rock's −29.42), so it remains the table contact.

Penetration depths (`PEN_WING = 0.8`, `PEN_WEAPON = 1.0`) were picked from a sweep —
see the table in the sweep output; bonded area grows steadily with depth because the
mating faces are oblique, not flat. 0.8 mm on the wing buys 143 mm², which is already
an order of magnitude more than the ~4 g wing needs; going to 1.2 mm would buy 187 mm²
at the cost of 1.4 mm of span, so it was not worth it.

**Cosmetic cost, stated plainly:** the wing sits 1.0 mm further inboard, so that half of
the span is 1.0 mm shorter (0.85 % — sub-millimetre, not visible in hand). The pods sit
1.3–1.8 mm higher, which *closes* the visible float gap they had before. The pylon is a
straight Ø6 column instead of an organic Ø3–4.6 taper: the most visible change, and the
one to revisit if the user dislikes it (`PYLON_R` in the script).

### Dead end worth not repeating

The first sleeve profile had a conical foot flare (Ø9.2 at z = −23). The rock surface
near the pylon is *lower* than that, so the flare hung ~1 mm clear of the rock as a
floating skirt — a pointless overhang and an ugly mushroom. Fixed by deleting the
bottom flare and running the column straight down to z = −26.5, inside the base disc.
**Render the foot before believing a flare is buried.**

Also: tracking the pylon by "the section loop nearest the axis" chains together
unrelated features (rock spikes, the fuselage keel) and produced a fake 30 mm lean.
Isolating the pylon as a connected component first and sectioning *that* gave the truth
— a dead-straight vertical rod. Don't trust loop-to-loop tracking by area or centroid.

## The base: disc *and* rock rim (v1.2, v1.3)

The disc is only a hidden plinth — the **rock ground plate above it is what reads as the
base**. As authored it was irregular, r = 29.0–34.0 about the disc centre (**Ø58.1–68.0,
median Ø63.5**), and it overhung even the authored Ø64.55 disc on 10 of 24 sectors.
Shrinking the disc alone (v1.2) left it overhanging on **18 of 24 sectors by up to
3.99 mm**, so the model still did not read as a 60 mm base.

`pull_rock_rim()` (v1.3) fixes that with a graded radial compression about the disc
axis: nothing inside r = 22 mm moves, the band beyond it is scaled by ×0.634, and the
effect fades to zero between h = 3.5 and 4.5 mm above the disc mid-plane. It is a pure
**in-plane** move — every vertex keeps its height — so the plate's flat underside and
thickness are untouched, and the pylon foot, the mounds and the entire ship above are
left exactly as authored.

Result: rock rim **Ø53.0–59.2, median Ø56.3, 0 of 24 sectors overhanging**, 0.40 mm
clearance inside the disc rim at the tightest point. 59 071 of 518 918 shell-0 vertices
moved, max shift 4.39 mm.

**Before deforming, the band was checked** (CLAUDE.md's rule about graded deformations
shearing whatever crosses them): shells 1–5 and the pylon sleeve have **zero** vertices
with r > 22 and h < 4.5, and the disc is rebuilt separately rather than deformed. The
rock rim was the only thing in the band.

Trade-off worth knowing: the compression is uniform over the band, so sectors that were
*already* inside Ø60 got pulled in too — the rock is now a median Ø56.3 inside a Ø60
disc, leaving a ~1.8 mm ledge of visible disc rim. That preserves the rock outline's
*shape* proportionally, which reads naturally. Clamping only the offending lobes instead
would keep the rock bigger but push its outline toward a circle and crease where the
clamp bites. Judged the uniform version better; easy to revisit via `RIM_R0` /
`RIM_TARGET`.

## Squaring the base to the model (v1.4)

The authored disc was **3.0647° off the model's +Z and 3.4644° off the stem**, which is
exactly why the user's Bambu project carries a matching ~3° rotation: the tilt made the
disc parallel to the bed while the *ship* banked 3°. v1.4 does it the other way round —
the disc is rebuilt **normal to the model's +Z**, so the base face is perpendicular to
the stem and parallel with the model's own geometry, and the ship stands upright.

**Which reference:** the pylon axis was fitted from 69 slice centroids over z −22 to −5
and comes out at `[0.00701, −0.00208, 0.99997]` — **0.4192° off model +Z**, straight to
within 0.137 mm over 17 mm. That fit's own scatter is ~0.46°, i.e. the same size as the
discrepancy, so **model +Z is the more robust reference** and is what the base is
squared to. Result: base face 0.0000° to model −Z, 0.4190° to the fitted stem.

Then a **translation only** (no rotation — the base is already square) puts the face on
z = 0 with the stem axis on the origin. So the file drops straight onto the bed.
**Do not re-apply the old project's ~3° rotation.**

Final base numbers: face is 129 vertices at z = 0.000000000 (flat to 0 mm), Ø60.0000,
3.4702 mm thick, centred (+0.00000, +0.00000). Rock's lowest point is 0.9156 mm above
the bed, so the disc is the sole table contact. Model z range 0 to 59.7563 mm.

## The neck I under-measured, and the mushroom that fixes it (v1.5)

**The original neck is Ø2.60 / 5.29 mm² at model z = +0.25, not Ø3.09 at z = −4.75.**
The pylon was isolated with a crop of `z < -4.0`, so the scan stopped 4 mm below the
rod's actual top and never saw the thinnest part. Everything downstream inherited it:
the sleeve was built to end at z = −2.5 on the assumption the hull was there, but the
hull's underside is at **z = +0.56**. So v1.1–v1.4 all shipped with the Ø2.60 neck still
in place and a **conical flare hanging in mid-air 3 mm below the hull**, joined to it by
nothing but the original thin rod. The user spotted it by asking for the mushroom.

Two measurement traps caused and then hid this, both now guarded in `verify()`:

1. **`to_planar()` picks its own 2D frame.** A mask disc at "(0, 0)" is applied in *that*
   frame, not world XY, so it lands somewhere else. Pass
   `to_2D=translation_matrix([0, 0, -z])` to force the planar frame to world XY. This is
   also why early attempts to track the pylon by loop centroid produced a fake 30 mm
   lean.
2. **`polygons_full` on a merged mesh reads an enclosed shell's loop as a HOLE and
   subtracts it.** With the Ø4 pylon inside the Ø6 sleeve it reported 29.39 − 6.12 =
   23.27 mm², *less than the sleeve alone*. Section each solid **separately** and
   `unary_union` the polygons afterwards.

**The fix** — `hull_underside()` ray-casts 540 rays up from below to find the hull's
underside (z = 0.562, measured, not assumed), and `mushroom_profile()` keys the sleeve
to it: Ø6 column to z = zh−2.3, a concave fillet opening through Ø7.2, Ø9.2, Ø11.6 to
**Ø13 exactly at the underside**, then Ø13 capped 2.6 mm up inside the hull.

**The hull is solid there** — containment along the axis gives solid from z = +2.16 to
+12.66, and 96 % of the area within r < 12 mm is material. So the cap is a *fillet and
stress-riser killer*, not a spreader plate: there is no cavity for it to spread load
into, and a bigger hat would buy nothing. What buys the strength is simply that the
column now reaches the hull at full diameter instead of tapering to Ø2.60.

Load path after, measured the honest way, from base to inside the hull:
**narrowest 28.26 mm² / Ø6.00** — and it rises monotonically from there into the hull
(29.97 → 57 → 119 → 235 → 433 mm²), so there is no neck anywhere.
**×5.3 area, ×12.3 bending** against the original Ø2.60.

## The stem is not on the centreline (v1.6)

The user saw a ridge running down the printed stem: the original rod breaking out
through the side of the sleeve. Cause — **the pylon's axis is at (+1.5899, +0.1086),
not (0, 0)**, and I had placed the sleeve, the mushroom, the base disc and the rim-pull
centre all on the origin. The rod protruded by up to **0.84 mm** on the +X side at the
bottom of the column, tapering to 0.05 mm near the top. That is the bump.

Why the axis was wrong: the early "pylon is centred on (0,0) to within 0.2 mm" reading
came from `to_planar()` loop centroids, which are in that call's own 2D frame. **Measure
an axis from raw vertices, never from `to_planar()` centroids.** Same root cause as the
fake 30 mm lean.

v1.6 puts everything that keys off the stem on the measured axis — sleeve, mushroom,
hull-underside ray cast, base disc, rim-pull centre. The column stays Ø6.0; no extra
bulk was needed, it just had to be in the right place. `verify()` now proves it:
**worst breakout −0.115 mm** (the rod sits *inside* the sleeve everywhere on the visible
column). The sleeve also gains a Ø6.8 foot taper below z −20, buried in the rock and
the disc.

Side effects, both improvements: the base now sits on the true stem axis (it moved
0.891 mm, not the 2.234 mm reported in v1.2–v1.5, which was measured from the origin),
and the rim pull needs less compression about the better centre — ×0.714 instead of
×0.634, so the rock keeps more of its size.

**Cap burial raised to 5.0 mm.** The hull is 100 % solid through the Ø13 cap footprint
from z +2.5 to +12.7, so going deeper is geometrically free — the union up there is
unchanged. What earns its keep is covering z +0.56 to +2.5, where the hull is only
4–93 % solid.

## Deliverables## The neck I under-measured, and the mushroom that fixes it (v1.5)

**The original neck is Ø2.60 / 5.29 mm² at model z = +0.25, not Ø3.09 at z = −4.75.**
The pylon was isolated with a crop of `z < -4.0`, so the scan stopped 4 mm below the
rod's actual top and never saw the thinnest part. Everything downstream inherited it:
the sleeve was built to end at z = −2.5 on the assumption the hull was there, but the
hull's underside is at **z = +0.56**. So v1.1–v1.4 all shipped with the Ø2.60 neck still
in place and a **conical flare hanging in mid-air 3 mm below the hull**, joined to it by
nothing but the original thin rod. The user spotted it by asking for the mushroom.

Two measurement traps caused and then hid this, both now guarded in `verify()`:

1. **`to_planar()` picks its own 2D frame.** A mask disc at "(0, 0)" is applied in *that*
   frame, not world XY, so it lands somewhere else. Pass
   `to_2D=translation_matrix([0, 0, -z])` to force the planar frame to world XY. This is
   also why early attempts to track the pylon by loop centroid produced a fake 30 mm
   lean.
2. **`polygons_full` on a merged mesh reads an enclosed shell's loop as a HOLE and
   subtracts it.** With the Ø4 pylon inside the Ø6 sleeve it reported 29.39 − 6.12 =
   23.27 mm², *less than the sleeve alone*. Section each solid **separately** and
   `unary_union` the polygons afterwards.

**The fix** — `hull_underside()` ray-casts 540 rays up from below to find the hull's
underside (z = 0.562, measured, not assumed), and `mushroom_profile()` keys the sleeve
to it: Ø6 column to z = zh−2.3, a concave fillet opening through Ø7.2, Ø9.2, Ø11.6 to
**Ø13 exactly at the underside**, then Ø13 capped 2.6 mm up inside the hull.

**The hull is solid there** — containment along the axis gives solid from z = +2.16 to
+12.66, and 96 % of the area within r < 12 mm is material. So the cap is a *fillet and
stress-riser killer*, not a spreader plate: there is no cavity for it to spread load
into, and a bigger hat would buy nothing. What buys the strength is simply that the
column now reaches the hull at full diameter instead of tapering to Ø2.60.

Load path after, measured the honest way, from base to inside the hull:
**narrowest 28.26 mm² / Ø6.00** — and it rises monotonically from there into the hull
(29.97 → 57 → 119 → 235 → 433 mm²), so there is no neck anywhere.
**×5.3 area, ×12.3 bending** against the original Ø2.60.

## The stem is not on the centreline (v1.6)

The user saw a ridge running down the printed stem: the original rod breaking out
through the side of the sleeve. Cause — **the pylon's axis is at (+1.5899, +0.1086),
not (0, 0)**, and I had placed the sleeve, the mushroom, the base disc and the rim-pull
centre all on the origin. The rod protruded by up to **0.84 mm** on the +X side at the
bottom of the column, tapering to 0.05 mm near the top. That is the bump.

Why the axis was wrong: the early "pylon is centred on (0,0) to within 0.2 mm" reading
came from `to_planar()` loop centroids, which are in that call's own 2D frame. **Measure
an axis from raw vertices, never from `to_planar()` centroids.** Same root cause as the
fake 30 mm lean.

v1.6 puts everything that keys off the stem on the measured axis — sleeve, mushroom,
hull-underside ray cast, base disc, rim-pull centre. The column stays Ø6.0; no extra
bulk was needed, it just had to be in the right place. `verify()` now proves it:
**worst breakout −0.115 mm** (the rod sits *inside* the sleeve everywhere on the visible
column). The sleeve also gains a Ø6.8 foot taper below z −20, buried in the rock and
the disc.

Side effects, both improvements: the base now sits on the true stem axis (it moved
0.891 mm, not the 2.234 mm reported in v1.2–v1.5, which was measured from the origin),
and the rim pull needs less compression about the better centre — ×0.714 instead of
×0.634, so the rock keeps more of its size.

**Cap burial raised to 5.0 mm.** The hull is 100 % solid through the Ø13 cap footprint
from z +2.5 to +12.7, so going deeper is geometrically free — the union up there is
unchanged. What earns its keep is covering z +0.56 to +2.5, where the hull is only
4–93 % solid.

## Deliverables## The neck I under-measured, and the mushroom that fixes it (v1.5)

**The original neck is Ø2.60 / 5.29 mm² at model z = +0.25, not Ø3.09 at z = −4.75.**
The pylon was isolated with a crop of `z < -4.0`, so the scan stopped 4 mm below the
rod's actual top and never saw the thinnest part. Everything downstream inherited it:
the sleeve was built to end at z = −2.5 on the assumption the hull was there, but the
hull's underside is at **z = +0.56**. So v1.1–v1.4 all shipped with the Ø2.60 neck still
in place and a **conical flare hanging in mid-air 3 mm below the hull**, joined to it by
nothing but the original thin rod. The user spotted it by asking for the mushroom.

Two measurement traps caused and then hid this, both now guarded in `verify()`:

1. **`to_planar()` picks its own 2D frame.** A mask disc at "(0, 0)" is applied in *that*
   frame, not world XY, so it lands somewhere else. Pass
   `to_2D=translation_matrix([0, 0, -z])` to force the planar frame to world XY. This is
   also why early attempts to track the pylon by loop centroid produced a fake 30 mm
   lean.
2. **`polygons_full` on a merged mesh reads an enclosed shell's loop as a HOLE and
   subtracts it.** With the Ø4 pylon inside the Ø6 sleeve it reported 29.39 − 6.12 =
   23.27 mm², *less than the sleeve alone*. Section each solid **separately** and
   `unary_union` the polygons afterwards.

**The fix** — `hull_underside()` ray-casts 540 rays up from below to find the hull's
underside (z = 0.562, measured, not assumed), and `mushroom_profile()` keys the sleeve
to it: Ø6 column to z = zh−2.3, a concave fillet opening through Ø7.2, Ø9.2, Ø11.6 to
**Ø13 exactly at the underside**, then Ø13 capped 2.6 mm up inside the hull.

**The hull is solid there** — containment along the axis gives solid from z = +2.16 to
+12.66, and 96 % of the area within r < 12 mm is material. So the cap is a *fillet and
stress-riser killer*, not a spreader plate: there is no cavity for it to spread load
into, and a bigger hat would buy nothing. What buys the strength is simply that the
column now reaches the hull at full diameter instead of tapering to Ø2.60.

Load path after, measured the honest way, from base to inside the hull:
**narrowest 28.26 mm² / Ø6.00** — and it rises monotonically from there into the hull
(29.97 → 57 → 119 → 235 → 433 mm²), so there is no neck anywhere.
**×5.3 area, ×12.3 bending** against the original Ø2.60.

## The stem is not on the centreline (v1.6)

The user saw a ridge running down the printed stem: the original rod breaking out
through the side of the sleeve. Cause — **the pylon's axis is at (+1.5899, +0.1086),
not (0, 0)**, and I had placed the sleeve, the mushroom, the base disc and the rim-pull
centre all on the origin. The rod protruded by up to **0.84 mm** on the +X side at the
bottom of the column, tapering to 0.05 mm near the top. That is the bump.

Why the axis was wrong: the early "pylon is centred on (0,0) to within 0.2 mm" reading
came from `to_planar()` loop centroids, which are in that call's own 2D frame. **Measure
an axis from raw vertices, never from `to_planar()` centroids.** Same root cause as the
fake 30 mm lean.

v1.6 puts everything that keys off the stem on the measured axis — sleeve, mushroom,
hull-underside ray cast, base disc, rim-pull centre. The column stays Ø6.0; no extra
bulk was needed, it just had to be in the right place. `verify()` now proves it:
**worst breakout −0.115 mm** (the rod sits *inside* the sleeve everywhere on the visible
column). The sleeve also gains a Ø6.8 foot taper below z −20, buried in the rock and
the disc.

Side effects, both improvements: the base now sits on the true stem axis (it moved
0.891 mm, not the 2.234 mm reported in v1.2–v1.5, which was measured from the origin),
and the rim pull needs less compression about the better centre — ×0.714 instead of
×0.634, so the rock keeps more of its size.

**Cap burial raised to 5.0 mm.** The hull is 100 % solid through the Ø13 cap footprint
from z +2.5 to +12.7, so going deeper is geometrically free — the union up there is
unchanged. What earns its keep is covering z +0.56 to +2.5, where the hull is only
4–93 % solid.

## Deliverables

| what | where |
|---|---|
| repaired single-piece model | `TaU/Piranha/Piranha_fixed.stl` |
| **current**, on Drive | `TAU ARMY/Piranha/Piranha_1.6_claude_stem-on-true-axis.stl` |
| superseded (rod ridge on the stem) | `Piranha_1.5_claude_stem-mushroom.stl` |
| superseded (Ø2.60 neck present) | `Piranha_1.4_claude_square-base-bed-ready.stl` |
| superseded (base tilted, Ø2.60 neck) | `Piranha_1.3_claude_rock-rim-pull.stl` |
| superseded (rock overhung the disc) | `Piranha_1.2_claude_base-60mm-recentre.stl` |
| superseded (Ø64.55 base) | `Piranha_1.1_claude_seat-and-reinforce.stl` |

All kept on Drive at the user's request — **1.6 is the one to print**.
| the 7 shells, unmodified, for a print-flat-and-glue build | `TaU/Piranha/parts/Piranha_part_*.stl` |

1 443 866 faces, 113.4 × 119.0 × 59.8 mm, 8 bodies (7 shells + sleeve), watertight,
sitting on z = 0.
Overlapping shells slice fine — no boolean union attempted (CLAUDE.md).

## Open threads

- **Base: done in v1.2 — disc is now Ø60.000, concentric with the stem.** Official size
  verified 2026-08-26 against the GW Piranha kit's own contents list, which supplies
  *1x large flying base* (the Piranha) plus *2x small flying bases* (its two gun
  drones), 4x long and 2x short flying stems; GW's large flying base is 60 mm round.
  Gameplay note: in 10th edition a model that *has* a base is measured base-to-base, so
  the base is the measuring reference even though the 113 mm hull overhangs it hugely.
  The rock ground plate was pulled in to match in v1.3 — footprint is now genuinely
  60 mm. Closed.
- **Steel pin option, not built.** A Ø2.1 mm bore down the pylon axis from under the
  base into the fuselage would let a 2 mm steel rod carry the load instead of PLA.
  Strictly stronger than any amount of plastic and invisible; costs a hole in the
  underside of the base and a trip to the hardware shop.
- **Glue route, not needed but available.** The parts set exists, but the shells have no
  mating features — they float with a gap and no locator, so gluing them is fiddlier
  than printing the fused file. Recommend the fused file unless print orientation
  demands otherwise.
- `shapely` was added to `requirements.txt` for this work (trimesh needs it for
  `section(...).polygons_full`, which nothing in the project had used before).
