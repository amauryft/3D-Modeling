#!/usr/bin/env python3
"""
Do two figures share a pose? — pairwise rigid-pose comparison for a multi-figure plate.

Face counts do not answer this. On the Stealth Suit plate two figures had *identical*
per-shell face counts — the same parts down to the triangle — and were still posed
differently. And two others had merged shells, so per-shell comparison could not be run
on them at all. This works on any pair regardless of shell structure.

Method: every figure is seated on its own base at z = 0, so the only free parameter
between two of them is a yaw about Z. Sample both surfaces, sweep yaw coarse then fine,
and report the best mean nearest-neighbour distance.

**The base is excluded.** It is a 64 mm rotationally-symmetric disc and it is ~80 % of
the sampled surface at any yaw — leave it in and every pair looks like a match.

Two stages, and the second one is not optional. A KD-tree over *sampled points* finds
the right yaw quickly, but its residual has a floor: two independent random samples of
the SAME surface sit about one sample spacing apart, ~0.7 mm at 6 k samples here. That
floor once made a figure look 0.71 mm away from a bit-identical copy of itself. So the
yaw is found point-to-point, and the residual is then re-measured point-to-*surface*,
both directions, which has no such floor.

Residual reading (on a ~60 mm figure):
    < 0.02 mm   the same mesh, rigidly placed — a true duplicate
    0.1-1 mm    same parts, slightly different pose
    > 2 mm      a different pose or a different sculpt

Run:  python3 scripts/pose_match.py fig0.stl fig1.stl ... [--samples 6000]
"""

import argparse
import itertools
import os

import numpy as np
import trimesh
from scipy.spatial import cKDTree


def log(*a):
    print(*a, flush=True)


def figure_points(path, n, seed=0):
    """Surface samples of the figure with its base shell removed, centred on the base."""
    m = trimesh.load(path, process=True)
    cc = sorted(trimesh.graph.connected_components(m.face_adjacency,
                                                   nodes=np.arange(len(m.faces))),
                key=len, reverse=True)
    subs = [m.submesh([f], append=True, repair=False) for f in cc]
    base = None
    for s in subs:
        e = s.extents
        if s.bounds[0, 2] < 0.05 and e[2] < 9 and min(e[0], e[1]) > 50:
            base = s
            break
    keep = [s for s in subs if s is not base]
    body = trimesh.util.concatenate(keep)
    if base is not None:
        body.apply_translation([-base.centroid[0], -base.centroid[1], 0])
    pts, _ = trimesh.sample.sample_surface(body, n, seed=seed)
    return np.asarray(pts), body


def yaw(pts, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    R = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    return pts @ R.T


def best_yaw(A, B):
    """Yaw of A that best lands on B, found point-to-point (fast, floor irrelevant)."""
    tree = cKDTree(B)
    best = (1e18, 0.0)
    for d in np.arange(0, 360, 5.0):
        r = float(tree.query(yaw(A, d))[0].mean())
        if r < best[0]:
            best = (r, d)
    lo = best[1]
    for d in np.arange(lo - 5, lo + 5, 0.25):
        r = float(tree.query(yaw(A, d))[0].mean())
        if r < best[0]:
            best = (r, float(d))
    return best[1]


def residual(A, mA, B, mB, deg, n):
    """True two-way point-to-SURFACE distance at yaw `deg`. No sampling floor."""
    rot = trimesh.transformations.rotation_matrix(np.radians(deg), [0, 0, 1])
    a = mA.copy()
    a.apply_transform(rot)
    pa, _ = trimesh.sample.sample_surface(a, n, seed=1)
    pb, _ = trimesh.sample.sample_surface(mB, n, seed=2)
    d1 = trimesh.proximity.closest_point(mB, pa)[1]
    d2 = trimesh.proximity.closest_point(a, pb)[1]
    d = np.concatenate([d1, d2])
    return float(d.mean()), float(np.percentile(d, 95))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--samples", type=int, default=6000)
    a = ap.parse_args()

    names = [os.path.splitext(os.path.basename(f))[0] for f in a.files]
    pts, bodies = {}, {}
    for n, f in zip(names, a.files):
        pts[n], bodies[n] = figure_points(f, a.samples)
        b = bodies[n]
        log(f"  {n:<8} {len(b.faces):>7,} f (base removed), "
            f"height {b.bounds[1,2]:.2f} mm, "
            f"reach {np.abs(b.vertices[:, :2]).max():.2f} mm")

    log(f"\npairwise best-yaw fit, base excluded, {a.samples} samples:")
    log(f"  {'pair':<22} {'yaw':>7}  {'mean':>9} {'p95':>9}   verdict")
    for x, y in itertools.combinations(names, 2):
        d = best_yaw(pts[x], pts[y])
        r, p95 = residual(pts[x], bodies[x], pts[y], bodies[y], d, min(a.samples, 3000))
        v = ("SAME POSE (rigid copy)" if r < 0.02 else
             "same parts, different pose" if r < 2.0 else
             "different pose / sculpt")
        log(f"  {x + ' vs ' + y:<22} {d:>6.2f}° {r:>9.4f} {p95:>9.4f}   {v}")


if __name__ == "__main__":
    main()
