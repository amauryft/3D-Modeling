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
