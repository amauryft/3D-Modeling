# Ion Rifle — custom Blender model

Modeled from scratch in **Blender** (headless `bpy` 4.2 in the sandbox), from the user's reference photos (a red/black Tau ion rifle proxy). The Pathfinder torso set has NO ion rifle, so this fills the gap.

## Design (final)
Symmetric two-handed ion rifle, ~28-30mm (matches rail rifle length ~27-29mm):
- Boxy ribbed barrel shroud + rounded muzzle cap + under-barrel rod
- Big open trigger guard, pistol grip, under-grip canister magazine
- **Twin accelerator coil** discs (both sides, mirror-symmetric) with slotted-screw hubs
- Faceted **green ion gem** centered on top (raised crystal → user paints green)
- Angular blade stock kicking up at the rear
- Mirror-symmetric across the centerline (no one-handed fist)

## Files (in WARHAMMER/TaU/ and out_pf/)
- `IonRifle_28mm.stl` — single, 28mm (scale to taste in slicer)
- `IonRifle_x3_plate.stl` — 3 copies laid flat, one per rail Pathfinder
- Source script: `/tmp/archerfish/ion_rifle.py` (parametric; helpers: cube/cyl/rounded_box/flatpoly; final Mirror+Bevel; `bpy.ops.wm.stl_export`)

## Plan: arm the 3 rail Pathfinders with ion rifles
Decision = **physical kitbash** (weapon is molded into the hands; a clean digital re-grip isn't possible). User prints the ion rifles, trims the rail rifle off each of the 3 rail Pathfinders (rail1_kneel / rail2_stand / railaim_advance), and glues an ion rifle into the hands. Rail rifle held length ~27-29mm so the 28mm ion rifle matches.

## Note
`pip install bpy==4.2.0` works on Python 3.11 in this sandbox — enables real Blender modeling headlessly. Bevel attr is `use_clamp_overlap` (not `clamp_overlap`) in 4.2.
