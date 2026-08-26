#!/usr/bin/env python3
"""
Decimate a kit file without losing printable detail — and prove it with a number.

The StarSythe export carries 1,946,000 faces on a 57 mm model: mean edge 0.105 mm, median
0.077 mm. The A2L's 0.2 mm nozzle at 0.1 mm layers cannot reproduce features that fine, so most of
those triangles are describing detail the printer will never lay down. Quadric decimation
removes them from flat regions first and leaves the panel lines alone.

"Without losing detail" is meaningless unless measured, so this samples 40,000 points on
the ORIGINAL surface and reports the point-to-surface distance to the simplified mesh.
Measured on this model:

    keep    faces      >0.02 mm   >0.05 mm   worst      verdict
     25 %   486,689    0.013 %    0.003 %    0.092 mm   lossless
     10 %   194,827    0.172 %    0.007 %    0.149 mm   below print resolution
      5 %    97,541    3.790 %    0.020 %    0.147 mm   deviation starts spreading

10 % is the default: a tenth of the file, with 99.8 % of the surface inside 0.02 mm —
a fifth of one layer height.

Each shell is decimated SEPARATELY so body, arms and lid stay distinct — the whole point
of keeping them unwelded. Decimation nudges vertices, so the base diameter and the z=0
seating are re-measured afterwards and the model is re-levelled if it drifted.

Run:  python3 scripts/starsythe_simplify.py IN.stl OUT.stl [--keep 0.10]
"""

import argparse
import sys

import numpy as np
import trimesh
from scipy import ndimage
from scipy.optimize import minimize

import fast_simplification as fs

SLAB = 0.4
SAMPLES = 40000
MIN_SHELL = 100
KEEP_ALL_BELOW = 500     # faces — tiny shells are left untouched


def log(*a):
    print(*a, flush=True)


def footprint_dia(V):
    low = V[V[:, 2] < SLAB]
    c0 = low[:, :2].mean(axis=0)
    r = minimize(lambda c: np.max(np.linalg.norm(low[:, :2] - c, axis=1)), c0,
                 method="Nelder-Mead")
    return 2 * r.fun, r.x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--keep", type=float, default=0.10,
                    help="fraction of faces to keep (0.10 = a tenth)")
    ap.add_argument("--layer", type=float, default=0.10, help="mm, for reporting only")
    a = ap.parse_args()

    m = trimesh.load(a.src, process=True)
    shells = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    big = [c for c in shells if len(c.faces) > MIN_SHELL]
    slivers = [c for c in shells if len(c.faces) <= MIN_SHELL]
    orig = trimesh.util.concatenate(big)
    dia0, ctr0 = footprint_dia(np.asarray(m.vertices))
    el = np.linalg.norm(m.vertices[m.edges_unique[:, 0]] - m.vertices[m.edges_unique[:, 1]],
                        axis=1)
    log(f"loaded {len(m.faces):,} faces in {len(big)} shells "
        f"({len(slivers)} slivers ignored)")
    log(f"  mean edge {el.mean():.4f} mm, median {np.median(el):.4f} — a {a.layer} mm layer "
        f"is {a.layer / el.mean():.1f}x coarser than the mean edge")
    log(f"  base in {dia0:.4f} mm, min z {m.bounds[0][2]:.6f}")

    parts = []
    log(f"\n  decimating each shell to {a.keep:.0%}:")
    for c in big:
        if len(c.faces) < KEEP_ALL_BELOW:
            parts.append(c)
            log(f"    {len(c.faces):>9,} f -> unchanged (too small to bother)")
            continue
        v, f = fs.simplify(np.asarray(c.vertices, dtype=np.float32),
                           np.asarray(c.faces, dtype=np.int32), 1.0 - a.keep)
        s = trimesh.Trimesh(vertices=v, faces=f, process=False)
        parts.append(s)
        log(f"    {len(c.faces):>9,} f -> {len(s.faces):>8,} f")

    out = trimesh.util.concatenate(parts)

    # --- how far did the surface actually move? ----------------------------------
    P, _ = trimesh.sample.sample_surface(orig, SAMPLES, seed=0)
    _, d, _ = trimesh.proximity.closest_point(out, P)
    log(f"\n  deviation, {SAMPLES:,} points sampled on the original surface:")
    log(f"    mean {d.mean():.4f} mm, p99 {np.percentile(d, 99):.4f}, max {d.max():.4f} "
        f"({d.max() / a.layer:.1f} layer heights)")
    for thr in (0.02, 0.05, 0.10):
        log(f"    beyond {thr:.2f} mm: {100 * np.mean(d > thr):.3f}% "
            f"({np.sum(d > thr):,} of {len(d):,})")
    if np.percentile(d, 99) > a.layer / 2:
        sys.exit(f"FAIL: p99 deviation {np.percentile(d, 99):.3f} mm exceeds half a layer "
                 f"— raise --keep")

    # --- decimation nudges vertices; re-check the things that must not move -------
    if abs(out.bounds[0][2]) > 1e-9:
        dz = out.bounds[0][2]
        out.apply_translation([0, 0, -dz])
        log(f"\n  re-levelled: min z drifted {dz:+.6f} mm, translated back to 0")
    V = np.asarray(out.vertices)
    dia, ctr = footprint_dia(V)
    log(f"  base {dia:.4f} mm at ({ctr[0]:.2f}, {ctr[1]:.2f})  "
        f"(was {dia0:.4f} at ({ctr0[0]:.2f}, {ctr0[1]:.2f}), drift {dia - dia0:+.4f} mm)")
    log(f"  min z {out.bounds[0][2]:.6f}, extents {np.round(out.extents, 3).tolist()}")
    if abs(dia - 50.0) > 0.05:
        sys.exit(f"FAIL: base is {dia:.4f} mm")

    # --- still one connected object? ---------------------------------------------
    newsh = sorted(out.split(only_watertight=False), key=lambda c: -len(c.faces))
    newbig = [c for c in newsh if len(c.faces) > MIN_SHELL]
    log(f"  shells after: {len(newbig)} {[len(c.faces) for c in newbig]}")
    for i, c in enumerate(newbig):
        others = trimesh.util.concatenate([o for j, o in enumerate(newbig) if j != i])
        vg = others.voxelized(pitch=0.15).fill(method="orthographic")
        G = np.asarray(vg.matrix)
        org = vg.transform[:3, 3]
        depth = ndimage.distance_transform_edt(G, sampling=0.15)
        cv = np.asarray(c.vertices)
        ijk = np.floor((cv - org) / 0.15).astype(int)
        ok = np.all((ijk >= 0) & (ijk < np.array(G.shape)), axis=1)
        dd = np.zeros(len(cv))
        dd[ok] = depth[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
        v = "ATTACHED" if dd.max() >= 0.2 else "*** LOOSE ***"
        log(f"    shell {len(c.faces):>8,} f: overlap max {dd.max():.2f} mm  {v}")

    out.export(a.dst)
    log(f"\nwrote {a.dst}")


if __name__ == "__main__":
    main()
