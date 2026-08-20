# StarSythe (Crisis-suit proxy) — build notes

**Source:** `TAU ARMY/StarSythe/` on the user's Google Drive (mounted locally at
`~/Library/CloudStorage/GoogleDrive-amauryft@gmail.com/My Drive/`). Two near-identical
files: `StarSytheCrisisSuitHealed.stl` (from tmandogft@gmail.com) and
`StarSythe Rexport.stl` (the user's own re-export, one triangle apart). **Work from the
Rexport.**

## ✅ FINISHED — `TaU/starsythe/StarSythe_SEATED_50mmBASE.stl`
1,990,329 faces, **53.57 × 51.77 × 56.94 mm**, resting on Z = 0, base a true **50.00 mm** round.
On Drive as **`TAU ARMY/StarSythe/StarSythe_1.1_claude_seat-and-scale.stl`**.
Build scripts, in order: `scripts/starsythe_seat_arms.py` then `scripts/starsythe_scale_50mm_base.py`.
Intermediate `StarSythe_SEATED.stl` (48.30 mm base) is kept locally as the pre-scale state.

## ⚠️ KEY FINDING: the fix was seating, not reinforcement

The export is **3 real shells** and the two outer ones **never touched the body**:

| shell | faces | nearest approach to body |
|---|---|---|
| body (incl. base + rocks) | 1,494,518 | — |
| arm 1 — raised right arm + weapon | 309,674 | **0.4958 mm** |
| arm 2 — flat shoulder / armour plate | 186,120 | **0.3765 mm** |

Both gaps are under one 0.4 mm extrusion width, so the slicer would not have fused them —
they would have printed as loose pieces.

**Hidden reinforcement could not fix this, and the measurement says why.** A distance
transform of the closed occupancy grid gives the available *hidden crevice depth* at each
candidate seat:

```
arm 1: max 1.03 mm, p90 0.56, median 0.25   ->  11 / 2,330 seats >= 1.00 mm
arm 2: max 0.94 mm, p90 0.56, median 0.25   ->   0 / 1,429 seats >= 1.00 mm
```

A bead needs `radius + hidden margin` of depth. At the 0.50 mm margin the Commander build
used, arm 2 admits nothing above r ≈ 0.44 mm. **A flat plate parked 0.38 mm off a flat
torso has no pocket to hide material in** — unlike the Commander's deep ball-socket
crevices. This is a geometric ceiling, not a tuning problem.

### The erosion test, three ways

```
ORIGINAL  0.8mm neck: 2 real frags [271903, 22694] | 1.6mm: 3 | 2.4mm: 3
BEADS     0.8mm neck: 1 real frag  [294731]        | 1.6mm: 2 | 2.4mm: 3
SEATED    0.8mm neck: 1 real frag  [295298]        | 1.6mm: 1 | 2.4mm: 1
```

Seating wins outright: **one fragment at 2.4 mm erosion**, i.e. every joint neck ≥ 2.4 mm.
Better than the Coldstar Commander manages, with zero added material.

### What seating did
Translate each shell along its own mean gap-crossing axis by `gap + 0.60 mm`:

| shell | move | axis |
|---|---|---|
| arm 1 | 1.096 mm | [−0.972, −0.069, −0.223] |
| arm 2 | 0.976 mm | [+0.990, −0.139, +0.033] |

No rotation, pose untouched. Bbox X shrinks 52.81 → 51.75 mm because arm 1 defined the
+X extreme and moved inward. Renders before/after are indistinguishable at model scale.

## Lessons worth keeping

- **Check for detached shells before reaching for reinforcement.** Split the mesh and
  measure shell-to-shell distance first. If parts float, seating is the fix and it is
  strictly better than filling — it costs no material and produces a thicker joint.
- **Measure the available hidden depth before tuning bead parameters.**
  `ndimage.distance_transform_edt(CLOSED, sampling=PITCH)` at the candidate seats gives
  the maximum bead radius that can ever hide there. Two failed parameter rounds would
  have been avoided by running this first. It answers "is invisible reinforcement even
  possible here" in one shot.
- **A cluster-averaged peg axis is wrong for a curved joint.** Single-linkage clustering
  put all 1,814 contact points of arm 1 in one cluster; the averaged axis pointed into
  air for most sites and only 1 peg of 6 fitted. Use each seat's *own* gap-crossing
  direction (`nearest_body_point − arm_point`).
- Superseded: `StarSythe_REINFORCED.stl` (bead version, deleted). Its method survives in
  `scripts/starsythe_reinforce.py` — useful where a real crevice exists.

## ✅ Base — scaled to a true 50 mm round (2026-08-19)

The integral base measured **48.2972 mm** (centre −2.02, −0.93; 14,019 plate-contact
verts). A Crisis suit wants **50 mm** (`SKILL.md` §6). The user confirmed the rock outcrop
is meant to *be* the base, so the fix was a uniform **×1.035257** scale about the world
origin — the underside already sat at z = 0, so nothing needed re-levelling.

Verified: base **49.9999 mm**, min z 0.000000, face count unchanged (scaling must not
alter topology). Height 55.00 → **56.94 mm**, which is legal — base size is the regulated
thing, height is not.

Scaling up thickens every neck by the same factor, so the seated model's "one fragment at
2.4 mm erosion" becomes **2.48 mm**. No re-verification needed.

## Geometry facts
- Frame: Z up, FRONT = +Y, model's RIGHT = +X. Confirmed from the render (face and chest
  panelling forward, backpack aft).
- Standing on a sculpted rock outcrop that is part of the body shell — there is no
  separate base disc component, so a "find the disc by extents" search returns nothing.
- 6 degenerate sliver shells (1–4 faces, near-zero extents) scattered through the mesh.
  Left in place; harmless, may draw a slicer warning.
- Not watertight, winding inconsistent — normal for these kits, slices fine.

## ✅ Pose variant — "target lock" (2026-08-19)

A second squad-mate from the same suit, built without cutting anything.
`TaU/starsythe/StarSythe_REPOSED_TARGETLOCK_50mmBASE.stl`, on Drive as
**`TAU ARMY/StarSythe/StarSythe_1.2_claude_repose-target-lock.stl`**.
Script: `scripts/starsythe_repose_target_lock.py` (runs off the 1.1 seated+scaled file).

**What is actually poseable.** Only the two detached arm shells move rigidly — the body
shell is one welded piece carrying torso, head, legs, jetpack *and* the rock. Any leg or
torso change needs a plane cut, which this build did not do.

Posing advice for battlesuits is contrast between the arms (the Spikey Bits Riptide
article: "the left shield arm is thrust back as the weapon on the right arm is thrust
forward"). The reference pose has both weapons swept aft, so:

| shell | rotation | pivot | effect |
|---|---|---|---|
| arm 1 — right burst cannon | yaw **+20°** about Z, then **+8°** about [0.737, 0.676, 0] | [12.26, 7.55, 44.71] | muzzle [24.1, −21.1, 31.7] → [31.8, −13.7, 27.6], **moved 11.4 mm** to the right flank, barrel **depressed 4.1 mm** |
| arm 2 — left pod | **−10°** about X | [−8.62, 10.61, 42.86] | tip swings 3.4 mm aft |

Pivots are each shell's own contact centroid (verts within 1.5 mm of the body).

**Correction:** that second rotation *lowers* the muzzle, it does not raise it. A positive
angle about `cross(Z, arm_direction)` depresses the tip of a downward-pointing arm — the
measured Z went 31.7 → 27.6 mm. The model is as intended; only the first description of it
was wrong. Do not assume the sign of a rotation on this kit: measure where the tip lands
and pick the sign from that (`rotate_toward()` in `scripts/starsythe_mirror_repose.py`
does exactly this).

### Rotation is the operation that can undo the seating fix — so it is re-measured

These shells only stay attached because they interpenetrate the torso (see the seating
section above). A rotation about a pivot inside the contact patch can lift one edge of
that patch out. Measured contact, before → after:

```
arm 1:  1,397 -> 2,548 verts <0.5 mm   (3,857 -> 5,313 <1.0 mm)   min gap ~0
arm 2:    796 ->   764 verts <0.5 mm   (1,939 -> 1,872 <1.0 mm)   min gap ~0
```

Arm 1 buries deeper as it swings forward; arm 2 loses 4 %, immaterial against 764 seats.
The script hard-fails if either count drops. Erosion test (EDT-based, no closing step —
absolute numbers differ from the binary-erosion figures above, but it is like-for-like
between the two files): **reference and reposed are identical at 0.8 / 1.6 / 2.4 mm.**
No joint got thinner.

Base **49.9999 mm**, min z **0.000000**, both unchanged — no body vertex moved. Bbox X
grows 53.57 → **59.86 mm** because the cannon now reaches further outboard; height and
depth unchanged. That is ~10 mm of weapon overhanging the 50 mm base on the model's
right: legal (base size is the regulated thing), but it is the fragile part on the sprue
and the thing that will clash with a neighbouring model in a tight rank.

The 13 degenerate sliver shells (35 faces total, near-zero extent) were dropped this
time — two of them sat inside arm 1 and rotating the arm would have left them behind.

### Angles that were tried

Yaw 12 / 22 / 32° were rendered before settling on 20°. Bbox X goes 58.1 / 60.8 / 63.0 mm
respectively; past ~25° the cannon reads as pointing sideways rather than coming to bear,
and the overhang gets silly. Renders in the session scratchpad, not kept.

### Still available if a bigger change is wanted

- **Waist twist.** Plane-cut the body at the waist and yaw the upper half 8–12° — head,
  chest and both arms then move relative to the planted legs. Much stronger read than an
  arm angle, but it is a cut, and the cut line has to fall on a panel line to stay hidden.
- Legs cannot be re-angled without cutting *and* re-seating the hooves on the rock.

## ✅ Mirrored twin + larger arm shift (2026-08-20)

Two more squad-mates off the same suit. Script: `scripts/starsythe_mirror_repose.py`,
run off the 1.1 seated + scaled file (**not** off 1.2 — the angles below are the whole
shift from neutral, not stacked on the target-lock variant).

| file | local | Drive |
|---|---|---|
| plain mirror | `TaU/starsythe/StarSythe_MIRRORED_50mmBASE.stl` | `StarSythe_1.3_claude_mirror-x.stl` |
| mirror + arm shift | `TaU/starsythe/StarSythe_MIRRORED_REPOSED_50mmBASE.stl` | `StarSythe_1.4_claude_mirror-repose.stl` |

### 1. The mirror

True mirror — reflection + `invert()`, per the project rule; a rotated copy is not a
mirror. Reflected about **x = −2.086 mm, the base centre**, not about x = 0, so the base
stays exactly where it was and only the model turns over. Verified identical to the
source in every scalar that must not change: extents 53.570 × 51.768 × 56.939, min z
0.000000, base 49.9999 mm at (−2.09, −0.96), face count 1,990,329. **This alone is the
cheapest strong variation available on this kit** — it flips the whole stance, both
weapons and the rock, with zero risk.

### 2. Arm shift on top of it

| shell | rotation | effect |
|---|---|---|
| weapon arm | yaw **−26°** about Z, then **+10°** about [0.662, −0.75, 0] | muzzle Y −21.1 → −13.0 (forward), Z 31.7 → 26.6 (**down**); moved 14.5 mm total |
| pod arm | **−14°** about X | tip Y 11.5 → 6.8, swings 4.7 mm aft |

Signs are not hardcoded — `rotate_toward()` applies both ±angle and keeps whichever moves
the tip the intended way. Mirroring flips the sense of every rotation about Z, so a
hardcoded sign from the 1.2 build would have swung the cannon backwards here.

Contact after rotation: weapon arm 1,397 → **3,483** verts <0.5 mm (buries deeper as it
swings forward), pod arm 796 → 745 (−6 %). Base 49.9999 mm, min z 0.000000, both
unchanged. Extents X 53.57 → **61.26 mm**.

### Overhang past the base edge — the number that decides the angle

| variant | extent X | furthest point from base centre | overhang past the 25 mm edge |
|---|---|---|---|
| 1.1 stock | 53.57 | 33.5 | **8.5 mm** |
| 1.2 target lock | 59.86 | 36.7 | 11.7 mm |
| 1.3 plain mirror | 53.57 | 33.5 | 8.5 mm |
| 1.4 mirror + shift, **muzzle down** | 61.26 | 37.5 | 12.5 mm |
| mirror + shift, muzzle **up** (rejected) | 64.57 | 41.5 | **16.5 mm** |

The muzzle-up flavour was built and rendered first. It reads as waving the gun in the air
and puts the cannon 16.5 mm off the base — twice the stock overhang, and the first thing
that will snap or clash with a neighbouring model. Down it is. `ELEV_UP = True` in the
script brings the up version back.

### Erosion test — read the fragment counts with care

Mirror and reposed both match the reference at 0.8 / 1.6 / 2.4 mm necks, with one
exception that is **not real**: at 1.6 mm the mirrored files show an extra ~600-voxel
fragment. A reflection is isometric and cannot change internal thickness, so this was
checked — translating the *unmirrored* reference by half a voxel (0.125 mm in X)
reproduces it exactly:

```
reference, grid offset 0.000 mm  -> 1 frag [1062742]
reference, grid offset 0.125 mm X-> 2 frags [1062115, 604]   <- same artifact, no mirror involved
reference, grid offset 0.125 mm Y-> 1 frag [1062899]
```

It is voxel-grid alignment, not geometry. Worth remembering before reporting any small
erosion-test difference as a real one.

## ✅ Mirror + cannon arm lowered and closed (2026-08-20)

`TaU/starsythe/StarSythe_MIRRORED_ARMTUCK_50mmBASE.stl`, Drive
`StarSythe_1.5_claude_mirror-arm-tuck.stl`. Script:
`scripts/starsythe_mirror_arm_tuck.py`, run off the **plain mirror (1.3)**.

Asked for: lower 20° and close 20° on "the right arm" of the mirror version.

**Which arm "right" means, after a mirror.** The cannon is the shell drawn on the *right*
of a front-view render but is physically the model's **left** arm once mirrored
(X −30.5 … −14.8); the pod is the model's right (X +3.2 … +13.0). Front views flip X, so
screen-right = model's left. Tie-breaker: "lower" only parses for the cannon — the pod
already hangs straight down. Colour-coded identification render before touching anything;
do that every time on this model, the mirror makes side-naming genuinely ambiguous.

| rotation | axis | result |
|---|---|---|
| lower **+20°** | [0.924, −0.383, 0] (horizontal, ⊥ to the arm) | muzzle Z 31.7 → 21.9 mm |
| close **−20°** | Y (fore-aft), adduction toward the centreline | muzzle X −25.9 → −17.5 mm, Z → 20.1 |

Muzzle travels **16.9 mm** total. Arm-to-torso angle **67.3° → 42.8°** (0° = hanging
straight down, 90° = straight out). Note this is *away* from perpendicular — "closing"
brings the arm toward the torso. If the intent was the arm out at a true right angle,
it is the opposite sign on the close rotation.

**This is the most compact variant of the lot.** Extents X 53.57 → **49.88 mm**, overhang
past the base edge **7.7 mm** — tighter than the stock model's 8.5 mm, where the other
pose variants run 11.7–16.5 mm. Best of the set for printing and for ranking up.

Joint after the move: contact 1,397 → **3,661** verts <0.5 mm. Interpenetration measured
against a filled occupancy grid of the torso (EDT inside the body): **1.0 % of cannon
verts inside, max depth 1.03 mm**, up from 0.56 mm. Shallow, healthy overlap — fuses in
the slicer, nowhere near sunk-into-the-body. That measurement is the one that answers
"does closing an arm 20° bury it"; run it rather than eyeballing a render.

Base 49.9999 mm, min z 0.000000, erosion test equal to or better than the mirror at every
neck width.

## ✅ Both arms tucked (2026-08-20)

`TaU/starsythe/StarSythe_MIRRORED_BOTHARMS_50mmBASE.stl`, Drive
`StarSythe_1.6_claude_both-arms-tuck.stl`. Built on **1.5**, so the cannon keeps its
20°/20° and the pod arm adds 10° down + 10° in. `starsythe_mirror_arm_tuck.py` is now
parameterised — `--src --dst --arm {cannon,pod} --lower --close` — so this was one run:

```bash
python3 scripts/starsythe_mirror_arm_tuck.py \
  --src TaU/starsythe/StarSythe_MIRRORED_ARMTUCK_50mmBASE.stl \
  --dst TaU/starsythe/StarSythe_MIRRORED_BOTHARMS_50mmBASE.stl \
  --arm pod --lower 10 --close 10
```

**"Lower" barely does anything to the pod, and the geometry says why.** The pod hangs at
**13.2° from vertical**; the lower rotation turns about `cross(Z, arm)`, which for a
near-vertical arm is almost the Y axis — so it swings the tip sideways, not down. Measured
muzzle Z 23.5 → 23.0 mm, i.e. **0.5 mm**. The 10° close did the visible work: tip X 5.5 →
2.1 mm, arm-to-torso angle 13.2° → **6.9°**, total tip travel 6.9 mm. If a hanging arm
needs to move fore/aft, rotate about X directly — do not expect "lower" to mean anything
on an arm that already points at the floor.

Contact 796 → 3,216 verts <0.5 mm. Interpenetration into the torso **1.7 % of pod verts,
max 1.25 mm** (was 0.4 % / 0.79 mm) — still shallow. Extents, base and overhang unchanged
from 1.5 (49.88 mm wide, 7.7 mm overhang) since the pod moved inward.

## ⛔ Head turn — blocked on identifying the head

Asked for: turn the head to look where the arm points. **Not done**, and not for a
mechanical reason — the rotation itself is easy. The head is welded into the body shell,
so it has to be cut out first, and **the head cannot be identified from renders with
enough confidence to cut**. Tried: slab profile of cross-sections from z 38–57 (no clear
neck waist — the shoulder assemblies dominate every slab), a z > 42 crop, a centred
z > 45.5 crop, and a 220-dpi front zoom. What is visible around z 45–55 is the chest
collar with the chevron, both raised shoulder assemblies and a weapon barrel; no
unambiguous sensor head.

Cutting the wrong lump out of the torso is destructive, so this is a hand-back — the
project rule (`CLAUDE.md`: the user places, Claude does the mechanical work) covers
exactly this. A grid-annotated render was produced to make pointing cheap:
`scripts/render.py` drawn with mm axes (front view X/Z, right view Y/Z, upper body only,
arms removed) — the throwaway generator lived in the session scratchpad.

**When the head's location is known, the mechanical half is:** face-mask crop around it
(no `shapely` in this venv, so `mesh.slice_plane` raises `ModuleNotFoundError` — select
faces by centroid instead), rotate about the vertical neck axis, verify the neck still
overlaps the torso with the same interpenetration probe used for the arms. A yaw of
10–20° is usually hidden by a roughly cylindrical neck; more than that and the cut ring
shows.

## ✅ Head + neck from the Coldstar kit — part delivered for user placement (2026-08-20)

**Why a swap and not a turn.** The StarSythe model is AI-generated (user's own account of
it) and reproduces none of the source kit's assembly features — no separable head, no neck
socket. Both were searched for and neither exists:

- head: cross-section profiles z 38–57, three crops, a 220-dpi zoom — the lump at
  (−5, 10, 49–54) that looked like a candidate turned out to be a weapon barrel.
- socket: scanned every up-facing planar patch z 35–56 for a disc. All scattered, none
  circular. The Coldstar `Main_Body.stl` does have one (visible in a top-view render);
  this model does not.

So there is nothing to cut off, and the head comes from the Coldstar kit instead.

**Files.** `scripts/starsythe_head_swap.py`, parts from
`TAU ARMY/SLOW ASSEMBLY/Commander + Coldstar/files/`:
`Head_with_Antennas.stl` + `Neck.stl`. Output
`TaU/starsythe/StarSythe_HEADNECK_part.stl` — Drive
`StarSythe_1.7_claude_headneck-part.stl`, 11.21 × 15.90 × 14.70 mm. Pairs with the body
`StarSythe_1.6_claude_both-arms-tuck.stl`; both in the same coordinate frame, so they
open in Blender already aligned.

**Scale = 20.9%.** The kit prints at 32% and the user's Commander is 87 mm at that
setting, so 0.32 × 56.94 / 87 = 0.209 makes the head proportional to this model. The
alternative anchor is GW game scale off the same kit, 0.32 × 0.80 = 25.6% — bigger head.
`--scale` switches.

**The kit parts are Z-up / +Y-forward**, same frame as this project, so no reorientation.
The head's back half is the taller one (z max 25.44 vs 21.29 — a T'au head wedges down to
the visor) and the antennas lean **aft, 53° from vertical**, in the file and as mounted:
lean vector [0.16, −7.38, +5.60]. Measure this rather than reading it off a render — at
model scale the antennas are 3 mm long and the render is ambiguous.

### Seating rules that came out of the measurements

- **Seat the neck by its own plug shoulder, not by a burial depth.** The neck is a plain
  cylinder (dia 20.5 mm at 100%) for its bottom 16.5 of 23 mm, then a dome. The plug goes
  in the torso, the dome stays proud — that is how the kit's own socket works.
- **Never seat on the local hull maximum.** The first attempts perched the assembly on a
  barrel edge: 12–32 % of the neck inside. The fix is to search *downward* from the local
  hull top for the highest z at which ≥95 % of the plug lands in solid material. Result:
  **97 % of the plug in solid, 88 % of the neck inside the torso, max depth 3.40 mm.**
- **Anchor points can be found mechanically.** Sampling a plug-sized cylinder against the
  occupancy grid over the upper torso returns every spot where the plug can be fully
  buried; (−3, 11) came from that scan.
- **The kit's antennas are separate shells that only touch the head** — 0.003 and 0.050 mm.
  Under one 0.4 mm extrusion width they print as loose sticks. Same fix as the original
  floating arms: push each along its own gap-crossing axis by `gap + 0.4 mm`.
- **Min vertex-to-vertex gap cannot verify any of this.** After seating, the antenna gaps
  read 0.050 and 0.040 mm — barely changed — because once two shells interpenetrate the
  nearest-vertex distance stops moving. The occupancy probe tells the truth: every shell
  now has 140–320 verts inside the others (antennas 9–10 %, neck 5.2 %). Use it.

Combined preview `TaU/starsythe/StarSythe_BOTHARMS_HEAD_50mmBASE.stl`, height 56.94 →
58.30 mm, base still 49.9999 mm, min z 0.

**Placement is with the user.** The mount at (−3, 11), yaw 20° toward the pod arm,
pitch 10° down, is a mechanically-valid anchor, not a considered pose. The user is placing
it in Blender and handing the transform back.

## ✅ Cleanup after the user's head placement (2026-08-20)

The user placed the Coldstar head+neck in Blender and cut the old head off the torso
themselves, delivering `StarSythe  head placed old head semi destroyed.stl` (2,048,615 f).
Cleaned by `scripts/starsythe_head_cleanup.py` into
`TaU/starsythe/StarSythe_HEAD_CLEAN_50mmBASE.stl` plus
`StarSythe_HEADNECK_placed.stl` (the assembly alone, at their placement).

**What the cut left behind**, both measured rather than eyeballed:

- **539 debris shells, 2,383 faces, every one between z 49.4 and 55.1** — fragments of the
  old head. Dropped by shell size (<1000 faces); the threshold is safe because all 539 sit
  in the head zone.
- **An open crater.** The body shell went from **0 boundary edges to 1,116**, in 7 loops
  over a 12.7 × 13.3 × 4.8 mm footprint. That is a pit in the shoulders, and the 4.3 mm
  neck covers nowhere near it.

**Recovering their transform by vertex correspondence does not work** — Blender reorders
vertices on export, so Kabsch on same-count shells returns nonsense (rms 2–3 mm, rotations
of 77–175°). Do not bother; work on their mesh directly, or register with ICP.

**Patching the crater.** First attempt was a convex hull of each rim swept downward. It is
solid and it verified fine, but a hull bridges straight across the opening and renders as
a blocky slab behind the head. Replaced with a rim-following plug: order the rim points by
angle about their own centroid in the rim's best-fit plane, fan-triangulate a lid, extrude
it down into the torso, skirt the sides. It stays inside the contour the cut actually left.
Added as separate overlapping shells — never a boolean union (standing rule), never a
global hole-fill.

**Nothing is welded**, as asked: body, both arms, head, neck and the two antennas stay
distinct shells so the head assembly can still be selected and moved later.

**Print-solidity check at the user's placement** — occupancy probe against the torso:

```
neck      12,084 f: 6,028 / 6,028 verts inside the torso  (100 %)
head      81,522 f: 2,252 verts inside  (7.2 %)
antenna A  3,192 f:   757 verts inside  (47.5 %)
antenna B  3,058 f: 1,236 verts inside  (80.7 %)
```

Every shell is anchored; nothing prints loose. Base 49.9999 mm, min z 0.000000, height
60.54 mm.

## ✅ Torso twist + cannon arm lowered (2026-08-20)

`TaU/starsythe/StarSythe_TWIST_ARMDOWN_50mmBASE.stl`, built off **1.6** (mirror + both
arms tucked). Head work parked at the user's request; the head files remain on disk.
Scripts: `scripts/starsythe_torso_twist.py`, then `starsythe_mirror_arm_tuck.py
--arm cannon --lower 15 --close 0`.

### A plane cut at the waist would have broken the model

The waist is real and it is round enough to twist: at **z 33.75** the torso section is
130.3 mm², equiv radius 6.44 mm, **roundness 0.83** (equiv_r / r_max; 1.0 is a disc).
The user's visual estimate of the waistline agreed with the measurement.

But a horizontal cut there severs something else. Tracking cross-section blobs down the
model, a second column runs from **z 24 up to z 38** at (−18.4, 17) — free below, merging
into the torso around z 39. It is the model's own arm on the cannon side, hanging. Cut at
the waist and rotate the top, and that arm is severed mid-length with its halves offset by
12.3 mm × sin 15° = **3.2 mm**.

**So the twist is a graded deformation, not a cut.** Each body vertex rotates about the
torso axis (−6.0, 5.0) by an angle ramped with a smoothstep from 0 at z 28 to the full
15° at z 40. Nothing is cut, nothing tears, and the hanging arm twists along with the
torso instead of snapping.

**The arm shells are rotated rigidly, not graded.** The cannon reaches down to z 18.7,
far below the ramp; a graded twist would visibly bend a gun barrel. Their shoulders sit
above z 40, so a rigid 15° keeps them registered to the twisted torso.

### Direction, and a check that was lying

+15° about Z carries the front (+Y) toward −X, the cannon side after the mirror. The first
version of the check compared "frontmost chest vertex before" with "frontmost chest vertex
after" — two *different* vertices, so the answer was meaningless and it reported the twist
going the wrong way. Fixed by tracking one vertex **by index**: #208956 moved
[−20.64, 24.83, 42.02] → [−25.27, 20.37, 42.02], i.e. 4.63 mm toward −X. Track a named
point through a transform; never re-select it by the property you are testing.

### The contact check needed an absolute floor, not a relative one

Cannon contact fell 3,661 → 2,737 verts <0.5 mm and tripped a "lost 25%" guard. The drop
is *expected*: the arm rotates rigidly 15° while the flank it lies against has only turned
~7° at z 30, so the lower arm lifts off. What matters is whether enough contact remains.
The floor is the **1.1 seated build, ~1,400 verts <0.5 mm**, which is what made these arms
printable in the first place — 2,737 is nearly double it. Guard rewritten to fail below
that absolute floor and merely note a relative drop.

### Then the cannon arm, 15° further down

Arm-to-torso angle **47.6° → 32.6°**, muzzle z 20.3 → 15.2 mm, tip travel 7.8 mm, contact
back up to **4,384** verts <0.5 mm. Interpenetration into the body is 1.4 % of the arm's
verts overall and only **139 verts in the leg/hip zone below z 30** — it lies along the
flank, it is not jammed through the thigh.

### Final state

Extents **55.40 × 51.11 × 56.94 mm**, base **49.9999 mm**, min z **0.000000**, overhang
past the base edge **7.6 mm**. Legs, hooves and the rock moved **0.000000 mm** across all
296,110 vertices below z 28 — verified, not assumed. Erosion test unchanged from the
pre-twist model at every neck width.

## ✅ Rock removed from the base (2026-08-20)

`TaU/starsythe/StarSythe_TWIST_NOROCK_50mmBASE.stl`, script
`scripts/starsythe_remove_rock.py`, built off the twist.

The rock is welded into the body shell along with the base disc and the legs, so it had to
be found geometrically. Slice areas from the occupancy grid separate the three things:

```
z 0.5 - 4.0   one blob, 1,950 -> 1,758 mm2 at (-2.0, -1.0)     the 50 mm base disc
z 6.0         six blobs, largest 136 mm2 at (-10.2, -12.9)
z 8.0 / 10.0  131 / 70 mm2, shrinking
z 13.0        gone
```

The blobs near (−11.5, 9.1) and (8.4, −3.7) keep going up into the shins — those are the
legs. The one at (−10.2, −12.9) tops out at z 11 and is rooted only in the disc: **the
rock**. Disc top measured at **z 4.25** (slice area 1,730 mm² there, 208 mm² in the next
slice — a clean break).

Flood-filled that component above the disc (46,072 voxels, **720 mm³**, footprint x −17.8
… −3.8, y −20.8 … −5.8), dilated 0.5 mm to catch its skirt, and deleted every body face
whose centroid landed inside — **44,550 faces, 2.98 % of the body**. The scar is capped
with an r = 8 mm, 1 mm lid sunk into the disc's top surface so the shells overlap and fuse.

Verified: base **49.9999 mm** (unchanged — the rock sat ~22 mm from the base centre, well
inside the 25 mm rim, so it was never holding the silhouette), min z **0.000000**,
**0 vertices left inside the old rock volume**. The user confirmed beforehand that no hoof
stood on it, so nothing was left floating.

## ⚠️ The pod arm cannot be "lowered" — measured

Asked to drop the pod arm 15° like the cannon. It cannot be done, and the reason is
geometric. Measuring each arm from a proper shoulder — the centroid of the **top quarter**
of its contact patch, not the whole patch:

| arm | shoulder | free end | reach | hang angle from straight down |
|---|---|---|---|---|
| cannon | [−16.55, 3.99, 45.43] | [−12.99, −11.60, 15.09] | 34.3 mm | **27.8°** |
| pod | [2.71, 13.15, 43.07] | [0.27, 12.72, 23.14] | 20.1 mm | **7.1°** |

The pod already hangs 7° off vertical; 15° more "down" swings it past vertical and back up
the far side. If that arm needs to move it has to be a different axis — aft, or outboard.

**Use the top of the contact patch as the shoulder, not its centroid.** The pod contacts
the torso along its whole length (contact z 26.4 … 45.9), so the centroid lands at z 36.0
— the middle of the arm. A first run pivoted there and rotated the arm about its own
waist, swinging the top down and the bottom up. The numbers looked plausible; the motion
was nonsense.

**Do not pipe a long build script through `head`.** Doing so closed the pipe, the script
took SIGPIPE partway through, and it died before `export` — leaving no output file while
appearing to have run fine.

## ⛔ Raised arm (welded) — abandoned after four passes

The arm the user circled — model's right, raised, barrel sweeping up and aft — is part of
the **body shell**, not one of the detached shells. (Also corrected here: the 186k-face
shell is a **tank on the model's back**, not an arm. Only the 309k-face cannon is a real
separable arm.)

Isolating it worked fine: flood-filling the occupancy grid above a cut plane, the arm
comes free at **z 46.0** (798 mm³, x 4.5…23.0) and is still fused at z 45.5. Rotating it
30° down worked too — free end dropped 13.6 mm.

**Closing the joint is what failed, four different ways:**

1. Pivot on the cut rim + a convex-hull collar between the two rims → a **919 mm³ flat
   sail** across the shoulder.
2. Pivot buried 6 mm inside the shoulder (ball-joint style), no collar → arm stays
   engaged on its own, but both cut faces are open and you see into the hollow shell.
3. Fan-triangulated lids on both rims → **flat sheets sticking out of the model's back**.
   The main rim is 805 points and is *not* a simple ring; fanning it from a centroid
   spans geometry that should not be spanned. The contour fan only works on a rim that is
   genuinely a ring (it was fine on the head crater).
4. Cut raised to z 48 (smaller hole), arm pushed 2.5 mm in, stub plugged with a small
   convex hull → down to a **156 mm³ flat plate**, still visibly not sculpt.

Dropped at the user's call: not cost-effective. The general rule went into `CLAUDE.md` —
delete or deform welded geometry, never cut-and-repose it.

## 📋 Deliverables — what exists, as of 2026-08-20

The user cleared out the local folder after the session, so several models built above no
longer exist on disk. **The repo never held any of them** — `TaU/` is gitignored and
`git ls-files` shows zero STLs — so nothing needed removing from git. Only this table did.

| model | local `TaU/starsythe/` | Drive `TAU ARMY/StarSythe/` |
|---|---|---|
| seated + scaled (1.1 baseline) | `StarSythe_SEATED_50mmBASE.stl` | `StarSythe_1.1_claude_seat-and-scale.stl` |
| target-lock repose | `StarSythe_REPOSED_TARGETLOCK_50mmBASE.stl` | `1.2_claude_repose-target-lock` |
| plain mirror | `StarSythe_MIRRORED_50mmBASE.stl` | ~~`1.3_claude_mirror-x`~~ deleted — superseded by 1.9 |
| mirror + arm shift | `StarSythe_MIRRORED_REPOSED_50mmBASE.stl` | `1.4_claude_mirror-repose` |
| mirror + cannon tucked | `StarSythe_MIRRORED_ARMTUCK_50mmBASE.stl` | `1.5_claude_mirror-arm-tuck` |
| mirror + both arms tucked | `StarSythe_MIRRORED_BOTHARMS_50mmBASE.stl` | `1.6_claude_both-arms-tuck` |
| Coldstar head+neck part | — *(deleted)* | `1.7_claude_headneck-part` |
| **mirror + both arms + no rock** | **`StarSythe_BOTHARMS_NOROCK_50mmBASE.stl`** | **`1.8_claude_both-arms-norock`** (+ `.glb`) |
| plain mirror, slivers stripped | `StarSythe_MIRRORED_CLEAN_50mmBASE.stl` | `1.9_claude_mirror-sliver-cleanup` |

**Deleted and existing nowhere** — rebuild from the scripts if wanted, each is one run:

| gone | rebuild with |
|---|---|
| cannon 25° down, pre-twist | `starsythe_mirror_arm_tuck.py --arm cannon --lower 25 --close 0` |
| 15° torso twist (+ cannon down, + no rock) | `starsythe_torso_twist.py`, then the arm and rock scripts |
| head placement cleaned up | `starsythe_head_cleanup.py` — **needs the user's placed file**, which is still on Drive |
| raised-arm-down experiments | `starsythe_raised_arm_down.py` — abandoned, see the section above |

The rock removal is lineage-independent: the rock sits below z 11 and nothing above z 28
ever moved it, so the same seed (−10.2, −12.9) and disc top (z 4.25) work on any of these.

## ⚠️ Correction: the 15° torso twist damaged the back tanks

Spotted by the user in a Blender screengrab — the back tanks are visibly twisted. Two
distinct errors, both mine, and neither caught by any check I ran:

**1. The detached shells should not have been rotated rigidly.** Both straddle the ramp
band: tank z 22.8…47.1, cannon z 18.7…53.3, ramp 28 → 40. I rotated each rigidly by the
full 15°, so each matched the torso only above z 40 — below that the torso had turned
less (0° at z 28). The tank in particular is mounted on the back, not the twisting upper
torso, so it should not have moved at all. The cannon's contact dropping 25 % was the
symptom; I explained it away as expected instead of treating it as the warning it was.

**2. Rigid features inside the band were sheared.** 140,309 body vertices — **19 % of the
shell** — sit between z 28 and 40, averaging 10.9 mm from the twist axis and reaching
25.4 mm. Anything rigid spanning the band takes the full 15° across its own height: at
25.4 mm that is **6.6 mm of sideways displacement**. Boxy tanks welded to the back bent.

**The lesson, now in `CLAUDE.md`:** a graded twist is not a free alternative to cutting.
It trades a visible seam for invisible shear, and invisible is worse — it damaged parts
that were never inspected, and the verification I did run (base, min z, legs unmoved,
erosion) all passed while it happened. Before twisting, check the ramp band for rigid
features and for shells that cross it. On a hard-surface mech there always are.

The user's own conclusion is the right one: cut the model at the correct place. Cutting is
cheap and accurate when *they* do it in Blender, and every time that loop has been used
here it has taken one pass.

## ✅ Final print-readiness pass (2026-08-20)

`scripts/starsythe_print_check.py FILE... --deep`. All published variants pass:
base **49.9999 mm**, resting on **z = 0.000000**, every shell **attached**, and
**0.0 mm³** of material thinner than a single 0.4 mm extrusion. Erosion gives **one
fragment at a 0.8 mm neck** on every one — the whole model survives as a single connected
mass when eroded by half a nozzle width.

**No reinforcement, and none is possible.** The joints already exceed what beads would add,
and the original build measured the ceiling: hidden crevice depth maxes at 1.03 mm on one
arm, 0.94 mm on the other, with zero seats reaching 1.00 mm on the second. At the 0.50 mm
hidden margin nothing above r ≈ 0.44 mm can be concealed. `starsythe_reinforce.py` stays
unused on this model — seating replaced it and the erosion numbers say it held.

**Watertightness is a red herring here.** Every variant reports `watertight False` with
consistent winding and few or no open boundary edges. These kits are open shells by
construction and slice correctly. What decides an FDM print is whether a shell is
unattached and whether anything is thinner than the nozzle — neither is true of any file.

### The checker lied twice before it was right

Both times by judging attachment on **vertex count**:

- a 256-face base lid, **98.5 % buried**, had only 128 verts inside and failed a flat
  `> 200` threshold;
- the 1.2 back tank was called LOOSE while the erosion test on the same file reported one
  fragment at a **1.6 mm** neck. Measured properly, it overlaps by **0.75 mm** — nearly
  two extrusion widths.

Counts scale with local mesh density, so a correctly-overlapping but coarsely tessellated
joint reads as loose. **Judge attachment by interpenetration depth** (≥ half an extrusion
width), and treat a disagreement between two checks as a bug in one of them, not as a
finding. The erosion test was right both times.

### Sliver strip

1.3 carried 13 degenerate shells (35 faces, largest extent 0.073 mm). Removed with
`scripts/strip_slivers.py`, which refuses to drop any shell with real extent so it cannot
quietly delete a small genuine part. Verified afterwards: extents and base **identical**,
1,990,329 → 1,990,294 faces.
