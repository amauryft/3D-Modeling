#!/usr/bin/env python3
"""
Decimate a mesh to several targets and measure what each one costs.

A voxel-remesh weld comes out with far more triangles than an FDM printer can use
(1.29 M for a 32 mm Stealth Suit). Decimating is safe *if you measure it* — so this
reports, per target, the two-sided surface deviation against the full-resolution mesh
rather than asking you to trust a face count.

Deviation is sampled both ways. One direction alone lies: a decimated mesh can sit
entirely on the original's surface (tiny A->B distance) while having flattened a whole
spike the original had (large B->A distance).

Run:  python3 scripts/decimate_check.py IN.stl --targets 600000,400000,250000 \
          [--outdir DIR] [--samples 60000] [--keep 400000]
"""

import argparse
import os

import fast_simplification
import numpy as np
import trimesh


def log(*a):
    print(*a, flush=True)


def deviation(a, b, n, seed=0):
    """Sampled distance from surface of `a` to surface of `b`, in mm."""
    pts, _ = trimesh.sample.sample_surface(a, n, seed=seed)
    return trimesh.proximity.closest_point(b, pts)[1]


def base_diameter(mesh, zlo=0.6, zhi=2.6):
    V = np.asarray(mesh.vertices)
    slab = V[(V[:, 2] > zlo) & (V[:, 2] < zhi)]
    if not len(slab):
        return float("nan")
    return float(max(np.ptp(slab[:, 0]), np.ptp(slab[:, 1])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--targets", default="600000,400000,250000,150000")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--samples", type=int, default=60000)
    ap.add_argument("--keep", type=int, default=None,
                    help="write only this target as <src>_dec.stl")
    a = ap.parse_args()

    full = trimesh.load(a.src, process=True)
    log(f"in : {len(full.faces):,} faces, {os.path.getsize(a.src)/1e6:.1f} MB, "
        f"watertight {full.is_watertight}, bodies {full.body_count}")
    log(f"     extents {np.round(full.extents, 4).tolist()}, "
        f"base {base_diameter(full):.4f} mm, volume {full.volume/1000:.4f} cm3")

    outdir = a.outdir or os.path.dirname(os.path.abspath(a.src))
    stem = os.path.splitext(os.path.basename(a.src))[0]

    log(f"\n{'target':>9} {'faces':>9} {'MB':>6} {'wt':>5} {'bodies':>6} "
        f"{'vol cm3':>8} {'base mm':>8} | dev->full  p50    p95    p99     max | "
        f"full->dev p95    max")
    for t in [int(x) for x in a.targets.split(",")]:
        red = 1.0 - t / len(full.faces)
        v, f = fast_simplification.simplify(np.asarray(full.vertices, dtype=np.float32),
                                            np.asarray(full.faces, dtype=np.int32),
                                            target_reduction=red)
        d = trimesh.Trimesh(vertices=v, faces=f, process=True)
        p = os.path.join(outdir, f"{stem}_{t//1000}k.stl")
        d.export(p)
        d1 = deviation(d, full, a.samples)
        d2 = deviation(full, d, a.samples)
        log(f"{t:>9,} {len(d.faces):>9,} {os.path.getsize(p)/1e6:>6.1f} "
            f"{str(d.is_watertight):>5} {d.body_count:>6} {d.volume/1000:>8.4f} "
            f"{base_diameter(d):>8.4f} | "
            f"{np.percentile(d1,50):>10.4f} {np.percentile(d1,95):.4f} "
            f"{np.percentile(d1,99):.4f} {d1.max():.4f} | "
            f"{np.percentile(d2,95):>14.4f} {d2.max():.4f}")

    if a.keep:
        src = os.path.join(outdir, f"{stem}_{a.keep//1000}k.stl")
        dst = os.path.join(outdir, f"{stem}_dec.stl")
        os.replace(src, dst)
        log(f"\nkept {dst}")


if __name__ == "__main__":
    main()
