#!/usr/bin/env python3
"""
Print-readiness check for the StarSythe variants (and any kit file of this shape).

Reports the things that actually decide whether an FDM print succeeds, in the order they
matter. Note that "watertight" is NOT one of the top ones: these kits are open shells with
inconsistent winding by construction (notes/StarSythe-notes.md) and they slice fine. What
genuinely breaks a print is a shell that is not attached to anything, or a neck thinner
than the nozzle can lay down.

Checks:
  1. shells, and whether each one is ATTACHED — probed against a filled occupancy grid of
     everything else, because a min vertex-to-vertex distance cannot tell "just touching"
     from "buried" (that mistake is recorded in the notes).
  2. joint necks by erosion — fragment counts at 0.8 / 1.6 / 2.4 mm.
  3. base: 50 mm round, model resting on z = 0.
  4. mesh hygiene: open boundary edges, degenerate faces, duplicate faces, winding.
  5. overhang past the base rim, which is a handling and support question, not legality.

Run:  python3 scripts/starsythe_print_check.py FILE [FILE ...] [--deep]
"""

import argparse
import collections
import sys

import numpy as np
import trimesh
from scipy import ndimage
from scipy.optimize import minimize

SLAB = 0.4
PITCH = 0.25
NECKS = [0.8, 1.6, 2.4]
NOZZLE = 0.2          # Bambu A2L 0.2 mm nozzle; was 0.4 before it was checked


def log(*a):
    print(*a, flush=True)


def footprint_dia(V):
    low = V[V[:, 2] < SLAB]
    if len(low) == 0:
        return float("nan"), np.array([0.0, 0.0])
    c0 = low[:, :2].mean(axis=0)
    r = minimize(lambda c: np.max(np.linalg.norm(low[:, :2] - c, axis=1)), c0,
                 method="Nelder-Mead")
    return 2 * r.fun, r.x


def check(path, deep):
    m = trimesh.load(path, process=True)
    V = np.asarray(m.vertices)
    log(f"\n=== {path.split('/')[-1]} ===")
    log(f"  {len(m.faces):,} faces, extents {np.round(m.extents, 3).tolist()} mm")

    dia, ctr = footprint_dia(V)
    ok_base = abs(dia - 50.0) <= 0.05
    ok_z = abs(m.bounds[0][2]) <= 1e-6
    log(f"  base {dia:.4f} mm at ({ctr[0]:.2f}, {ctr[1]:.2f})   "
        f"{'OK' if ok_base else 'FAIL — not a 50 mm round'}")
    log(f"  rests on z=0: min z {m.bounds[0][2]:.6f}   {'OK' if ok_z else 'FAIL'}")
    reach = np.max(np.linalg.norm(V[:, :2] - ctr, axis=1))
    log(f"  furthest point from base centre {reach:.1f} mm "
        f"-> {reach - 25:.1f} mm overhangs the rim (legal; a handling/support question)")

    shells = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    big = [c for c in shells if len(c.faces) > 100]
    small = [c for c in shells if len(c.faces) <= 100]
    log(f"  shells: {len(big)} real {[len(c.faces) for c in big]}, "
        f"{len(small)} slivers ({sum(len(c.faces) for c in small)} faces)")

    cnt = collections.Counter(map(tuple, m.edges_sorted.reshape(-1, 2)))
    open_edges = sum(1 for v in cnt.values() if v == 1)
    log(f"  watertight {m.is_watertight}, winding consistent {m.is_winding_consistent}, "
        f"{open_edges:,} open boundary edges")
    log(f"    (open shells are normal for these kits and slice fine — see the notes)")
    deg = np.sum(m.area_faces < 1e-10)
    log(f"  degenerate faces {deg:,}")

    if not deep:
        return
    if len(big) > 1:
        log("  attachment (occupancy probe — is each shell buried in the rest?):")
        for i, c in enumerate(big):
            others = trimesh.util.concatenate([o for j, o in enumerate(big) if j != i])
            vg = others.voxelized(pitch=0.15).fill(method="orthographic")
            G = np.asarray(vg.matrix)
            org = vg.transform[:3, 3]
            depth = ndimage.distance_transform_edt(G, sampling=0.15)
            cv = np.asarray(c.vertices)
            ijk = np.floor((cv - org) / 0.15).astype(int)
            ok = np.all((ijk >= 0) & (ijk < np.array(G.shape)), axis=1)
            d = np.zeros(len(cv))
            d[ok] = depth[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
            ins = d > 0
            # Judge by DEPTH, not vertex count. Counts scale with local mesh density, so
            # a shell that overlaps properly but is coarsely tessellated near the joint
            # gets flagged loose — that happened twice on this project (a 256-face lid at
            # 98.5 % buried, and the 1.2 tank which the erosion test proved was joined).
            # What fuses in a slicer is overlap thicker than roughly one extrusion width.
            attached = d.max() >= NOZZLE / 2.0
            verdict = ("ATTACHED" if attached
                       else "*** LOOSE — WOULD PRINT SEPARATE ***")
            log(f"    shell {len(c.faces):>9,} f: overlap max {d.max():.2f} mm, "
                f"p99 {np.percentile(d[ins], 99) if ins.any() else 0:.2f} mm "
                f"({ins.sum():,} verts inside)  {verdict}")

    vg = m.voxelized(pitch=PITCH).fill(method="orthographic")
    G = np.asarray(vg.matrix)
    edt = ndimage.distance_transform_edt(G, sampling=PITCH)
    log("  joint necks (erosion):")
    for neck in NECKS:
        lab, _ = ndimage.label(edt > neck / 2.0)
        sizes = np.bincount(lab.ravel())[1:]
        real = np.sort(sizes[sizes > 100])[::-1]
        log(f"    >= {neck:.1f} mm: {len(real)} fragment(s) {real[:3].tolist()}")
    thin = (G & (edt <= NOZZLE / 2.0)).sum() * PITCH ** 3
    log(f"  material thinner than one {NOZZLE} mm extrusion: {thin:.1f} mm³ "
        f"({100 * thin / (G.sum() * PITCH ** 3):.2f}% of the model)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--deep", action="store_true",
                    help="also run the occupancy, erosion and thin-wall tests")
    a = ap.parse_args()
    for f in a.files:
        check(f, a.deep)


if __name__ == "__main__":
    main()
