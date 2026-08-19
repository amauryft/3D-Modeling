# Coldstar Commander — build notes

**Source:** `WARHAMMER/TaU/Commander + Coldstar.rar` (creator "Ross", CC-NC-SA). Weapons pack in `Commandant+Mech+Weapons+Pack+/files/`.

## ✅ FINISHED — **`Commander_HIDDEN_REINFORCED.stl`** (87.0 mm, 612,865 faces, 29.2 MB)
Final file. Built from the user's own Blender assembly (`Commander ready.stl`) — user placed the entire model. Claude added only strictly-internal reinforcement.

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

## Scale reference
87 mm as built (user's choice). GW T'au Commander ≈ 65–70 mm on a **50 mm round base**; uniform ~0.80 scale in the slicer reaches game scale. Superseded Claude-built version `Coldstar_50mm_FINAL.stl` = 71.1 mm on a generated 50 mm base (stance narrowed 14°/leg, 34 joint bridges).
