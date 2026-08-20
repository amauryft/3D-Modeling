# Coldstar Commander — build notes

**Source:** `WARHAMMER/TaU/Commander + Coldstar.rar` (creator "Ross", CC-NC-SA). Weapons pack in `Commandant+Mech+Weapons+Pack+/files/`.

## ✅ FINISHED — **`Commander_HIDDEN_REINFORCED.stl`** (87.0 mm, 612,865 faces, 29.2 MB)
Final file. Built from the user's own Blender assembly (`Commander ready.stl`) — user placed the entire model. Claude added only strictly-internal reinforcement.

## ✅ Print deliverable on this machine — `coldstar_print/`
Two-plate ball-and-socket kit at **32% of source scale**, 33 parts, both plates fit the A2L.
- `Coldstar_PLATE1_body.stl` — 13 pieces + base. **Superseded: has the wrong 50 mm base.**
- **`Coldstar_PLATE1_body_60mm.stl`** — same plate with the correct **60 mm** base. 232,816 tris,
  210.8 × 114.8 × 47.4 mm. **This is the one to print.**
- `Coldstar_PLATE2_limbs.stl` — 20 pieces (L + mirrored R). Unaffected by the base fix.
- `ColdstarBase_60mm.stl` — standalone 60 mm base.
- Build script: `scripts/coldstar_base_60mm.py`.

The base is a plain flat cylinder (h = 3 mm, 160 sections, 640 tris) sitting alone at
Y 60.8–110.8 while every other part is in Y 6–54.8, so the swap is a clean bbox lift-and-
replace — no other geometry is touched. Verified: tri count and body count identical
before and after (232,816 / 27), new disc measures exactly 60.00 × 60.00 × 3.00 mm, and
the script hard-fails if the bbox selection catches anything other than the 640 disc faces
or if the enlarged disc would overlap a neighbouring part.

## ✅ 92 mm variant — print-checked and base-fixed (2026-08-19)

**Deliverable: `TaU/coldstar_print/Commander_92mm_60mmBASE_CLEAN.stl`** (base fix + sliver cleanup).
Intermediate `Commander_92mm_60mmBASE_FIXED.stl` is the base fix alone.
On Drive as `Commander_1.1_claude_base-fix.stl` and **`Commander_1.2_claude_sliver-cleanup.stl`**. — 612,379 faces,
68.56 × 88.40 × **91.65 mm**, resting on Z = 0.
Source was the user's own Blender export `~/Downloads/Commander_92mm_60mmBASE.stl` (92.00 mm).
Build script: `scripts/commander_92mm_base_fix.py`.

### The bug: two stacked base discs
The export carried **two concentric discs**, both centred at (6.80, 12.90):

| disc | dia | z range |
|---|---|---|
| correct | 60.00 mm | 0.350 .. 4.350 |
| leftover | 58.00 mm | 0.000 .. 4.600 |

The 58 mm one was taller in *both* directions — 0.35 mm proud below, 0.25 mm above. Printed
as-is that is a 58 mm plateau standing inside a 1 mm ledge, with only the 58 mm disc touching
the plate. Almost certainly the 60 mm disc was added in Blender without deleting the original.

**Fix:** drop the 58 mm disc; drop the 16 degenerate 1–2 face shells (24 faces) that sat at
z 0.000–1.469 and would otherwise have become the lowest geometry and made the model rock;
translate everything −0.350 mm. Verified: plate contact exactly **60.000 mm** dia at
(6.80, 12.90), both hooves still sunk 1.02 mm into the disc, min z = 0.

**Lesson: check for a duplicate base after any user Blender round-trip.** A bbox-based base
swap leaves the old disc behind if the user re-added the new one manually. Cheap test —
count shells whose XY extents are within a few mm of the target base diameter.

### Print check results (92 mm, unchanged by the fix)
- **No reinforcement needed** — survives 0.8 mm erosion as one connected fragment
  (largest 440,368 of 440k kept voxels), so all joint necks ≥ 1.6 mm. Same as the 87 mm build.
  The standing "never fillet this model again" rule holds at this scale too.
- Overhangs: 18.7% of surface area steeper than 45°, of which **9.3% above the base** —
  arms, thrusters, wing tips. Supports required, normal for the pose.
- Thin members reappear as separate crumbs at 2.4 mm erosion (barrels, wing tips, hands) —
  design-inherent, print with good supports rather than thickening.
- Stable: centre of mass 4.97 mm off base centre, base radius 30 mm.
### Sliver cleanup — `Commander_92mm_60mmBASE_CLEAN.stl` (final)
On Drive as **`TAU ARMY/Commander/Commander_1.2_claude_sliver-cleanup.stl`**.
611,338 faces. Script: `scripts/commander_92mm_sliver_cleanup.py`.

Removed **541 shells of ≤8 faces (1,041 faces, 0.170% of the model)** — export debris:
largest members are single floating triangles, two have a literally zero dimension, 460
of 541 are under 0.2 mm in their smallest dimension, only 4 are watertight. None can
print; they only make the slicer emit non-manifold warnings.

**Do not widen the threshold past 8 faces.** The 9–50 face band (2,775 shells) looks like
junk by count but is *real detail* — median span 1.63 mm, 2,419 of them over 1 mm across,
clustered around (25, −1, 53), i.e. the hand and weapon. An earlier framing of this
cleanup called all ~3,270 sub-50-face shells slivers; deleting them would have destroyed
weapon geometry. Always check span, not just face count.

**Two traps found while writing this, both worth remembering:**
1. **Never `split()` + `concatenate` to filter shells.** On a mesh this non-manifold,
   `split()` hands the same face to more than one shell (its shell face-counts sum to
   *more* than the mesh has), so rebuilding from the kept shells re-welds into a
   different mesh — the first attempt left 44 slivers behind and lost 45 extra faces.
   Mask faces on the original instead:
   `trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(m.faces)))`
   then `update_faces(mask)`.
2. **Do not verify by comparing shell sizes before/after.** Deleting faces renumbers
   vertices, and the connected-component grouping legitimately reshuffles on a
   non-manifold mesh — parts that graphed separately can graph as one, with no geometry
   change at all. That false alarm read as "a real part changed". Verify instead that
   the retained triangles are bit-identical: `np.array_equal(m.triangles[mask], out.triangles)`.

## ⚠️ KEY FINDING: this model did NOT need reinforcement — the joints were already solid
Measured, not assumed. **Do not add fillets to this model again.**
- Voxel-fill @0.4 mm + `binary_erosion`: the model survives **0.8 mm erosion as ONE connected fragment**. Every part-to-part joint has a neck ≥ ~1.6 mm.
- Strictly-hidden reinforcement (2,746 beads) added only **+32 voxels = +2 mm³**, i.e. there is essentially **no hidden void at the seams to fill** — the parts genuinely interpenetrate.
- **Misleading metric to avoid:** "engagement %" (fraction of a part's vertices within 1 mm of its neighbour) reads LOW for solidly-joined big parts simply because most of a large part is far from the seam. It does NOT indicate tangential contact. Trusting it led to the mistake below.

### Mistake made (Aug 14) — visible fillets, rejected by user
First attempt placed 1,508 fillet beads (r 0.6–0.85 mm) **on the seam line**, pushed only 0.35 mm inward. Bounding box was unchanged and mean "exposure" was 7%, but they **bulged visibly** in the shallow crevices and "messed up the geometry". Lesson: a bead centred on the seam necessarily protrudes into the crevice; bbox-unchanged ≠ invisible.

### What worked — strictly-hidden reinforcement (the reusable recipe)
1. Voxel-fill original @0.5 mm, `fill(method='orthographic')` → occupancy grid G.
2. **`SAFE = binary_erosion(G, 1)`** — everything in SAFE is ≥0.5 mm inside the material-or-occluded-pocket envelope, so nothing placed there can reach a visible surface. (Orthographic fill's 6-axis rule conveniently marks hidden pockets as filled.)
3. Seat candidates: seam crevice bisector `w = −(nA+nB)` (skip if `|w|<0.30` = anti-parallel/already solid), pushed **0.8 / 1.1 / 1.4 mm** deep (NOT 0.35). Grid-decimate at 1.0 mm.
4. Keep only seats inside SAFE; then **shrink radius per bead** (0.90→0.40) until *all 42 icosphere surface directions* also test inside SAFE. Drop if <0.40.
5. Result 2,746 beads, 20-face icospheres (appearance irrelevant — buried), 55k faces, file under the 30 MB cap.
6. Verified: bbox delta **0.000000 mm**; side-by-side zoom renders of neck/shoulders/hip/feet **pixel-indistinguishable**.

## Where this model IS genuinely thin (design-inherent, cannot be fixed invisibly)
From erosion at 1.2–1.6 mm + component lookup:
- **Fusion projector barrels** (comp 5, 6×24×11 mm) — thinnest features.
- **Thruster wing tips** (comps 2 & 3, the 46,724-face wings).
- **Hand / weapon area** around (26.8, −10, 49) and (34.8, −5, 57) (comp 4).
- Base-to-feet neck separates only at 1.6 mm erosion → ~3.2 mm thick, fine.
These are slender *members*, not joints. Thickening them would change the silhouette. Print with good supports instead.

## Pipeline that worked (reuse for any model)
**User places in Blender ↔ Claude does mechanical work.** User is far faster/more accurate at artistic placement. Claude should do: exact registration (Kabsch, reflection allowed → det −1 gives mirrored geometry free; remember `.invert()`), numeric seating/levelling, *verified* hidden reinforcement, and verification renders. `.blend` unreadable here (container Blender 4.0 vs user 5.2) — always ask for OBJ/STL. Keep OBJ <30 MB via a custom 3-decimal writer. Uploads silently fail sometimes — if the file isn't in the uploads dir, just ask for a re-send.

**Memory limits:** global voxelization OOM-kills at 0.32 mm (14.3 M voxels). 0.4 mm (7.3 M) works but takes ~75 s; 0.5 mm (3.7 M) ~55 s. Run long voxel jobs with `nohup … &` + `sleep`, since single Bash calls cap at 2 min. Never attempt a global morphological closing for fillets — it fills panel lines (visible detail loss).

## Key geometry facts (kit)
- Frame: Z up, FRONT = +Y, suit's RIGHT = +X. Legs digitigrade (knee forward, shin sweeps back, hoof + heel spur).
- Hip piece ×2; second must be a TRUE MIRROR, not a rotated copy. Ball into waist side socket, notch outward, long flat face forward (thigh mounts there).
- Torso shoulder balls **R = 10.0** (Hough sphere fit: convex `c − R·n`, concave cup `c + R·n`). Ball joints → position-only match; orientation *is* the pose.
- **Upper arm missing from kit** — modeled a Tau tube (collar rings, recessed panel band, taper); shoulder cowl covers down over it.
- Backpack per GW photos: **×2 mirrored** thruster wings (V, up-and-out), **×2** air intakes, **×2** engine bells. Mirror across the BODY's back plane — the pose has yaw, so world-X mirroring is wrong.
- Identification tricks: **cumulative face-area signature** to find known parts in a merged mesh; **contiguous face-index runs** to isolate one object (Blender writes objects sequentially → last block = last object; that's how the head was found at faces 420219–520076).
- Parts are open shells → boolean union fails; multi-shell overlap slices fine. For a watertight solid, voxel-remesh (remember `apply_transform(vg.transform)` — marching_cubes output is in voxel-index units).

## Base size — **60 mm round** (resolved 2026-08-19)

The GW T'au Commander box (XV85 Enforcer / XV86 Coldstar) ships **"77 components ... and
one Citadel 60mm Round base"**. Checked against two independent retailer listings of the
kit's own contents line. `SKILL.md` §6 was right; the 50 mm figure that used to sit in
this file was wrong — that is the **Crisis** suit's base. Commander ≠ Crisis.

Everything built before that date carried a 50 mm disc. Corrected deliverable below.

## Scale reference
87 mm as built (user's choice). GW T'au Commander ≈ 65–70 mm on a **60 mm round base**; uniform ~0.80 scale in the slicer reaches game scale. The superseded Claude-built `Coldstar_50mm_FINAL.stl` (71.1 mm, stance narrowed 14°/leg, 34 joint bridges) sits on a 50 mm base and is wrong on that count — it is not on this machine anyway.
