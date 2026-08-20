#!/usr/bin/env python3
"""
Commander 92 mm — remove the leftover 58 mm base disc and re-seat on the 60 mm disc.

The user's Blender export carries TWO concentric base discs, both centred at
(6.80, 12.90):

    60.00 mm dia x 4.00 mm tall,  z 0.350 .. 4.350   <- the correct Commander base
    58.00 mm dia x 4.60 mm tall,  z 0.000 .. 4.600   <- leftover from the older build

The 58 mm one is taller in both directions, so it pokes 0.35 mm below and 0.25 mm
above the real base: printed as-is you get a 58 mm plateau standing proud inside a
1 mm ledge, and only the 58 mm disc touches the plate.

This script deletes the 58 mm disc, deletes the degenerate junk shells that would
otherwise be left as the lowest geometry (they sit at z 0.000..1.469 and would make
the model rock), then translates everything down so the 60 mm disc underside is at
z = 0.

Hard-fails if the two discs are not found exactly as described, or if anything other
than junk is left below the 60 mm disc underside.
"""

import sys
import numpy as np
import trimesh

SRC = "/Users/amauryfontenele/Downloads/Commander_92mm_60mmBASE.stl"
DST = "/Users/amauryfontenele/3D Modeling/TaU/coldstar_print/Commander_92mm_60mmBASE_FIXED.stl"

DISC_60 = dict(dia=60.0, h=4.0, z0=0.350)
DISC_58 = dict(dia=58.0, h=4.6, z0=0.000)
TOL = 0.02


def is_disc(c, spec):
    e = c.extents
    return (
        abs(e[0] - spec["dia"]) < TOL
        and abs(e[1] - spec["dia"]) < TOL
        and abs(e[2] - spec["h"]) < TOL
        and abs(c.bounds[0][2] - spec["z0"]) < TOL
    )


def main():
    m = trimesh.load(SRC, process=True)
    print(f"loaded {len(m.faces):,} faces, {len(m.vertices):,} verts")
    print(f"  bounds {np.round(m.bounds[0], 3)} .. {np.round(m.bounds[1], 3)}")

    comps = m.split(only_watertight=False)
    print(f"  {len(comps)} connected shells")

    keep_60 = [c for c in comps if is_disc(c, DISC_60)]
    drop_58 = [c for c in comps if is_disc(c, DISC_58)]
    if len(keep_60) != 1:
        sys.exit(f"FAIL: expected exactly one 60 mm disc, found {len(keep_60)}")
    if len(drop_58) != 1:
        sys.exit(f"FAIL: expected exactly one 58 mm disc, found {len(drop_58)}")

    disc60, disc58 = keep_60[0], drop_58[0]
    print(f"  60 mm disc: {len(disc60.faces)} faces, z {disc60.bounds[0][2]:.3f}..{disc60.bounds[1][2]:.3f}  KEEP")
    print(f"  58 mm disc: {len(disc58.faces)} faces, z {disc58.bounds[0][2]:.3f}..{disc58.bounds[1][2]:.3f}  DROP")

    floor = disc60.bounds[0][2]  # 0.350 — the real base underside

    kept, dropped_junk = [], []
    for c in comps:
        if c is disc58 or is_disc(c, DISC_58):
            continue
        # junk shells poking below the real base underside would make the model rock
        if c.bounds[0][2] < floor - 1e-6 and not is_disc(c, DISC_60):
            if len(c.faces) > 8:
                sys.exit(
                    f"FAIL: non-junk shell ({len(c.faces)} faces, z "
                    f"{c.bounds[0][2]:.3f}..{c.bounds[1][2]:.3f}) sits below the 60 mm "
                    f"base underside — refusing to delete it blindly"
                )
            dropped_junk.append(c)
            continue
        kept.append(c)

    print(f"  dropped 1 disc + {len(dropped_junk)} degenerate shells "
          f"({sum(len(c.faces) for c in dropped_junk)} faces) that sat below the base")

    out = trimesh.util.concatenate(kept)
    out.apply_translation([0, 0, -floor])

    # ---- verification ----
    b = out.bounds
    print("\nverification")
    print(f"  faces {len(out.faces):,}  (was {len(m.faces):,}, delta {len(out.faces) - len(m.faces):+,})")
    print(f"  bounds {np.round(b[0], 4)} .. {np.round(b[1], 4)}")
    print(f"  height {out.extents[2]:.3f} mm   footprint {out.extents[0]:.2f} x {out.extents[1]:.2f} mm")

    if abs(b[0][2]) > 1e-6:
        sys.exit(f"FAIL: model does not rest on z=0 (min z = {b[0][2]})")

    V = np.asarray(out.vertices)
    contact = V[V[:, 2] < 0.01]
    from scipy.optimize import minimize
    r = minimize(
        lambda c: np.max(np.linalg.norm(contact[:, :2] - c, axis=1)),
        contact[:, :2].mean(axis=0),
        method="Nelder-Mead",
    )
    print(f"  plate contact: {len(contact)} verts, enclosing dia {2 * r.fun:.3f} mm "
          f"at centre ({r.x[0]:.2f}, {r.x[1]:.2f})")
    if abs(2 * r.fun - 60.0) > 0.05:
        sys.exit(f"FAIL: plate contact is {2 * r.fun:.3f} mm, expected 60.00 mm")

    # feet must still be seated in the disc
    disc_top = DISC_60["h"]
    nonbase = [c for c in out.split(only_watertight=False)
               if len(c.faces) > 1000 and c.bounds[0][2] < disc_top]
    print(f"  shells >1000 faces penetrating the base top (z<{disc_top}): {len(nonbase)}")
    for c in nonbase:
        print(f"     {len(c.faces):,} f  z {c.bounds[0][2]:.3f}..{c.bounds[1][2]:.2f}  "
              f"(sunk {disc_top - c.bounds[0][2]:.2f} mm into base)")
    if len(nonbase) < 2:
        sys.exit("FAIL: expected both hooves seated in the base")

    out.export(DST)
    print(f"\nwrote {DST}")


if __name__ == "__main__":
    main()
