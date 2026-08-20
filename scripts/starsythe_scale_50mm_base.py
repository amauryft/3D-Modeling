#!/usr/bin/env python3
"""
StarSythe — uniform scale so the integral base is a true 50 mm round.

The model stands on a sculpted rock outcrop that is part of the body shell, so there is
no separate base disc to swap. Measured across the plate-contact footprint it is
48.30 mm, and a Crisis suit wants a 50 mm round (SKILL.md §6). The user confirmed this
outcrop is meant to *be* the base.

Fix is a uniform scale about the world origin. The model's underside already sits at
z = 0, so scaling about the origin keeps it planted — no re-levelling needed. Height
goes 55 -> ~56.9 mm, which is legal: base size is the regulated thing, model height is
not (40k uses true line of sight, so taller is self-penalising).

Scaling up only thickens every joint neck by the same factor, so the seated model's
"one fragment at 2.4 mm erosion" result carries over unharmed.

Input is the SEATED file — run `starsythe_seat_arms.py` first.
"""

import os
import sys

import numpy as np
import trimesh
from scipy.optimize import minimize

SRC = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_SEATED.stl"
DST = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_SEATED_50mmBASE.stl"

TARGET_DIA = 50.0
SLAB = 0.4       # mm — vertices this close to z=0 define the plate footprint
TOL = 0.02


def footprint_dia(V):
    """Diameter of the minimum enclosing circle of the plate-contact footprint."""
    low = V[V[:, 2] < SLAB]
    if len(low) == 0:
        sys.exit("FAIL: no geometry within {SLAB} mm of z=0")
    c0 = low[:, :2].mean(axis=0)
    r = minimize(lambda c: np.max(np.linalg.norm(low[:, :2] - c, axis=1)), c0,
                 method="Nelder-Mead")
    return 2 * r.fun, r.x, len(low)


def main():
    m = trimesh.load(SRC, process=True)
    V = np.asarray(m.vertices)
    print(f"loaded {len(m.faces):,} faces  extents {np.round(m.extents,3)}")
    if abs(m.bounds[0][2]) > 1e-6:
        sys.exit(f"FAIL: input does not rest on z=0 (min z {m.bounds[0][2]})")

    dia, ctr, n = footprint_dia(V)
    print(f"  base footprint: {dia:.4f} mm dia at ({ctr[0]:.2f}, {ctr[1]:.2f}), {n} verts")

    S = TARGET_DIA / dia
    print(f"  scale factor: {TARGET_DIA} / {dia:.4f} = {S:.6f}")

    out = m.copy()
    out.apply_scale(S)          # about the world origin; min z = 0 stays 0

    Vo = np.asarray(out.vertices)
    dia2, ctr2, n2 = footprint_dia(Vo)
    print("\nverification")
    print(f"  base footprint: {dia2:.4f} mm dia at ({ctr2[0]:.2f}, {ctr2[1]:.2f}), {n2} verts")
    print(f"  extents {np.round(m.extents,3)} -> {np.round(out.extents,3)}")
    print(f"  height {m.extents[2]:.3f} -> {out.extents[2]:.3f} mm")
    print(f"  min z {out.bounds[0][2]:.6f} (must be 0.000000)")
    print(f"  faces {len(out.faces):,} (unchanged: {len(out.faces)==len(m.faces)})")

    if abs(dia2 - TARGET_DIA) > TOL:
        sys.exit(f"FAIL: base is {dia2:.4f} mm, wanted {TARGET_DIA} +/- {TOL}")
    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit(f"FAIL: no longer rests on z=0 (min z {out.bounds[0][2]})")
    if len(out.faces) != len(m.faces):
        sys.exit("FAIL: face count changed — scaling must not alter topology")

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    out.export(DST)
    print(f"  wrote {DST}")
    print(f"\n  joint necks scale with the model: 2.4 mm -> {2.4*S:.2f} mm")


if __name__ == "__main__":
    main()
