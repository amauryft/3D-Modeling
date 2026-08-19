# Pathfinder Squad — Assembly Notes

**Kit:** RiversideMinis "Fish People Scout / Pathfinder" assembled torsos + "Tuna Beef Legs" + Breacher (Greater Good Strike Team) head. Tau Pathfinder proxies for Bambu A2L (FDM).

## Build
10 complete fused figures = **torso + legs + head + uniform base**. Official base = **25mm** (INF=25/27.4=0.9124; native build uses r=13.7 → 27.4mm then scaled). Loadout: **3 rail rifles + 7 pulse carbines** (NO pistols, NO dual-wield per user). **No grenade launcher on the squad anymore** — removed from #9 Aug 2026 (kept only as a loose part file).

| # | Torso | Legs | Head look (yaw, pitch-as-built) |
|---|-------|------|------|
| 1 | Rail_1 | Kneel (+3mm lift) | 0.05,0.12 |
| 2 | Rail_2 | Standing | -0.28,0 |
| 3 | Rail_Aim_1 | WeirdForward | 0.12,0.08 |
| 4 | Pulse_Aim_1 | Run | -0.33,0.02 |
| 5 | Pulse_Aim_2 | Kicking | 0.30,0.05 |
| 6 | Pulse_Resting | Standing | -0.20,-0.10 |
| 7 | ReloadPulse | Kneel (+3mm lift) | 0.26,0.06 |
| 8 | Pulse_Aim_1 | Legup | -0.16,0 |
| 9 | Pulse_Aim_2 | Run | 0.22,0.03 |
| 10 | Pulse_Resting | Legup | -0.26,-0.06 |

Pitch column above is the ORIGINAL table; the corrected build NEGATES pitch (see head section).

## Deliverables (current, use these)
- **`pathfinder_fixed_25mm/PLATE_pathfinders_A.stl`** (5 figs) + **`PLATE_pathfinders_B.stl`** (5 figs) = the **squad of 10**, official 25mm, heads FIXED (forward-facing). **Plate B reverted Aug 2026 to the pre-launcher original (389,994 faces)** — trooper #9 is carbine-only again, launcher removed per user.
- **`pathfinder_fixed_25mm/Pathfinder_single_watertight.stl`** — single running-aim trooper, **fully watertight single-solid manifold** (1 body, ~285k faces), carbine-only. 25×25×29mm. Made by solid voxel remesh (see fix note). Use this if you want zero cleanup in Blender.
- **`pathfinder_fixed_25mm/Pathfinder_single.stl`** — same figure, multi-shell (crisper detail, not watertight). Fine for FDM slicing; use if you want max surface fidelity over a clean manifold.
- **`pathfinder_fixed_25mm/EMP_grenade_launcher_part.stl`** — the launcher as a loose ~13mm part (kept in case it's wanted later). No longer attached to any squad figure.
- 2-piece kneeling rail: `pathfinder_kneel_rail/PF_KneelRail_legs_base.stl` + `PF_KneelRail_body_head.stl` (+ combined plate).
- Retired: `_superseded/PathfinderEMP_single.stl` (crop-busted), `_removed_ions/PLATE_ion_pathfinders_x3.stl`.

## ✅ SINGLE-FILE FIXES (Aug 2026)
**1. Clean re-extraction (fixed busted base + arm, removed launcher).** `PathfinderEMP_single.stl` had open/sliced geometry on the base + right arm because it had been built by a **face-centroid bbox CROP** of plate B (`x[9.2,26.75]`), but figure #9's base is a **25mm watertight disc `x[5.0,30.0]`** and the carbine reaches `x≈27.7` — both wider than the crop, so they got sliced. Fix (`work/extract.py`): load plate B **with welding (`process=True`)** so connected-components works (raw STL unwelded → split times out); `split(only_watertight=False)`; identify the 5 figures by their **base-disc centroids** (layout is staggered 2-row: front y≈−24 at x≈±17.5, back y≈+24 at x≈−35/0/35); assign each shell to nearest base centroid; keep those nearest (17.5,−24). Concatenate WHOLE shells → full base + full arm, no launcher. → `Pathfinder_single.stl` (76k faces, multi-shell). Only 154 residual boundary edges, all internal socket seams.

**2. Watertight single-solid (user wanted zero Blender cleanup).** Boolean union FAILED — the torso/arm/leg shells have intentional open sockets (not closed volumes), so a manifold union dropped them (kept only 84 detail bits). Instead used **solid voxel remesh** (`work/voxel2.py`): `m.voxelized(pitch=0.15).fill(method='orthographic')` → `marching_cubes` → **`apply_transform(vg.transform)` to rescale index→mm (marching_cubes output is in voxel-index units, easy to forget)** → keep largest body → light Taubin smoothing (lamb 0.5, nu −0.53, 12 it) to de-stairstep → recenter z=0. Result: **watertight, is_volume, 1 body, ~285k faces, 25.05×25.05×29.38mm.** 0.15mm pitch is finer than a 0.4mm FDM nozzle resolves, so practical detail loss ≈ none; slight softening vs the multi-shell. → `Pathfinder_single_watertight.stl`.

## EMP grenade launcher — REMOVED from squad (Aug 2026)
Was modeled procedurally (`work/build2.py` → `launcher_local2.stl`): Tau receiver, short barrel, round drum mag (semi-auto), sensor pod + markerlight; drop-leg holster on plate-B #9 front-left thigh at `translation [12.0,-29.8,9.5]`. **User later decided against it** — pulled from both the single and squad plate B. Regen recipe if ever wanted back: concatenate `launcher_local2.stl` at that transform onto plate B.

## ✅ IONS REMOVED (Aug 2026)
Ion trio dropped (group of 10). `PLATE_ion_pathfinders_x3.stl` → `pathfinder_fixed_25mm/_removed_ions/`. Older ion copies still at top-level `TaU/`, `TaU/official_scale/`, `TaU/IonRifle_*.stl`. Ions had been the Cyclic Ion Blaster bit (`TaU/Parts/Cyclic+Ion+Blaster...zip`) on pathfinder bodies.

## HEAD ORIENTATION — FIXED
Original squad + ion trio had the head **backwards** (`HEAD_FLIP=0`). Torso front = −Y; prepped_head face pointed +Y, so face landed on the body BACK. **Fix (`pf_fix_all.py`, all figures):** pre-rotate head 180° about Z so face → −Y (body front), recompute HNECK, apply look with **pitch negated**, yaw sign kept. Narrowing X*0.9 unchanged. Verified by front-view render.

## Other KEY fixes
- **Waist connection**: torsos have a central socket bore; gun/arms create false side-holes. Robust anchor = densest cluster of inscribed-circle bore centers across Z slabs, centrality-biased. `Pathfinder_Pulse_Resting.stl` override `[-85.5, 8.5]`. Waist Z = 2nd-pct of body Z within 6mm of axis. See `pf_connect.py`.
- **Head from Breacher** `strike_team/head.obj`: Y-up→Z-up remap `(x,-z,y)`. Antenna removed (cut faces X>2.6). Narrowed X*0.9 (0.72/0.8 TOO THIN per user). Seat neck 1.2mm into collar.
- **Kneel de-squash**: +3.0mm lift. Only Kneel.
- **Base centering**: on leg-plate/body axis, not a single toe.
- Multi-shell overlap (not boolean-unioned) — slices fine in Bambu Studio. For a **watertight** single, voxel-remesh (union won't work — shells aren't closed volumes).
- **Extraction gotcha:** to split a plate into figures, load with `process=True` (weld) FIRST, then isolate by **connected shells / nearest base-centroid**, never a bounding-box crop (the 25mm base is wider than the per-figure X-slot and staggered bases overlap).
- Scripts: `pf_connect.py`, `head_prep.py`, `pf_fix_all.py`, `pf_plates.py`, `pf_kneelrail_2pc_v2.py`; `work/build2.py` (launcher), `work/extract.py` (clean single), `work/voxel2.py` (watertight remesh).

## Print notes
Outstretched rail rifles need auto-supports in Bambu Studio.
