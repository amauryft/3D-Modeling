# Archerfish (XV88 Broadside) — single-piece assembly

**Done:** Assembled the PiperMakes Archerfish kit into one printable STL.
Config chosen: shoulder twin rail rifles, 2-arm, standing (no brace), single-ear head.
Output: `Archerfish_Assembled_ShoulderRailRifles.stl` (saved into the kit folder).
Final model: 69 × 39 × 112 mm, one connected object (verified).

## How this kit is structured (useful for the other models too)
- The **RawSTL / Main Suit** structural parts (torso, hip, head, shoulders, ball
  joints, shoulder armor, upper/lower arms, all leg segments, feet) are exported in
  a **single shared coordinate frame** — load them together and they snap into place.
- The model is modeled as **one half**; symmetry plane is **X = −2.8**. Lateral parts
  exist only for the right side and must be **mirrored** (reflect X across −2.8 and
  reverse triangle winding) to make the left side. Central parts (torso, hip, head,
  back-hydraulic mount) sit on the plane and are used as-is.
- **Weapons, hands, and back-hydraulics are NOT in assembly position** — each is
  parked off to the side in its own file and must be manually rotated + seated onto
  its mount point. The shoulder rail rifle is parked ~80 mm out in X and rotated
  roughly inverted (breech up); it was re-seated hub-on-ball and rotated barrel
  up/forward/out to match the kit's reference render.

## Method used
- Pure headless Python (numpy-stl + fast-simplification + a custom numpy software
  rasterizer for preview renders). Blender was not needed for the core assembly.
- "Single printable piece" = all parts positioned to overlap, concatenated into one
  STL. Verified as one physically connected component via voxel connectivity. Slicers
  treat the overlapping shells as one fused solid — no boolean union required.
- File size capped at delivery: decimated to ~365k triangles (18 MB) to fit the
  20 MB folder-save limit; still far more resolution than the print needs.

## Not yet done / options to offer
- Hands (fists etc.) omitted — arms end in open wrist sockets. Can be seated like the
  guns if wanted.
- Gun barrel angle is adjustable (currently barrel target ≈ [0.30, −0.27, 0.91]).
- Other loadouts (HYMP missile pods, held railgun, undermounts), 4-arm, braced legs,
  other heads all buildable with the same pipeline.
- Optional true boolean-union / watertight version if a slicer complains.
