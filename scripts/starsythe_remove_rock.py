#!/usr/bin/env python3
"""
StarSythe — delete the rock outcrop from the base, keep the base disc.

The rock is not a separate shell; it is welded into the body along with the base disc and
the legs (notes: "a sculpted rock outcrop that is part of the body shell"). So it has to
be found geometrically and cut out.

Finding it, from the occupancy grid slice by slice:

    z 0.5 - 4.0   one blob of 1,950 -> 1,758 mm2 at (-2.0, -1.0)   the 50 mm base disc
    z 6.0         six blobs; the largest 136 mm2 at (-10.2, -12.9)
    z 8.0         131 mm2, still there
    z 10.0         70 mm2, shrinking
    z 13.0        gone

The two blobs that persist above z 13 — near (-11.5, 9.1) and (8.4, -3.7) — carry on up
into the shins, so they are the legs. The one at (-10.2, -12.9) tops out around z 12 and
is rooted only in the base: that is the rock. The user confirmed no hoof stands on it, so
removing it leaves nothing floating.

Method: flood-fill the rock in the occupancy grid above the disc, delete every body face
whose centroid falls inside that region, then cap the scar with a flat lid at the disc's
top surface so the base is not left open where the rock used to join it.

The lid goes in as a separate overlapping shell — boolean union fails on these open-shell
kits (standing rule) and overlapping shells fuse in the slicer.

Run:  python3 scripts/starsythe_remove_rock.py
"""

import argparse
import sys

import numpy as np
import trimesh
from scipy import ndimage
from scipy.optimize import minimize

SRC = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_TWIST_ARMDOWN_50mmBASE.stl"
DST = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_TWIST_NOROCK_50mmBASE.stl"

PITCH = 0.25
SLAB = 0.4
SEED_XY = (-10.2, -12.9)     # the rock, from the slice analysis
DISC_AREA = 1000.0           # mm2 — a slice bigger than this is still the base disc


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
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--dst", default=DST)
    ap.add_argument("--margin", type=float, default=0.5,
                    help="mm the delete region is grown by, to take the rock's skirt")
    ap.add_argument("--lid", type=float, default=1.0, help="mm thickness of the cap")
    a = ap.parse_args()

    m = trimesh.load(a.src, process=True)
    shells = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    body, others = shells[0], shells[1:]
    log(f"loaded {len(m.faces):,} faces — body {len(body.faces):,}, "
        f"{len(others)} other shell(s)")
    dia0, ctr0 = footprint_dia(np.asarray(m.vertices))
    log(f"  base in {dia0:.4f} mm at ({ctr0[0]:.2f}, {ctr0[1]:.2f})")

    vg = body.voxelized(pitch=PITCH).fill(method="orthographic")
    G = np.asarray(vg.matrix)
    org = vg.transform[:3, 3]
    zs = org[2] + np.arange(G.shape[2]) * PITCH

    # top of the base disc: the last slice still bigger than a disc-sized area
    area = G.sum(axis=(0, 1)) * PITCH * PITCH
    disc_k = int(np.max(np.where(area > DISC_AREA)[0]))
    disc_top = zs[disc_k]
    log(f"  base disc top at z {disc_top:.2f} mm "
        f"(slice area {area[disc_k]:.0f} mm2, next slice {area[disc_k + 1]:.0f} mm2)")

    # flood-fill the rock above the disc
    above = G.copy()
    above[:, :, : disc_k + 1] = False
    lab, n = ndimage.label(above)
    si = int(round((SEED_XY[0] - org[0]) / PITCH))
    sj = int(round((SEED_XY[1] - org[1]) / PITCH))
    col = lab[si, sj, :]
    ids = col[col > 0]
    if not len(ids):
        sys.exit(f"FAIL: nothing above the disc at the seed {SEED_XY}")
    rock_id = np.bincount(ids).argmax()
    rock = lab == rock_id
    rz = zs[np.any(rock, axis=(0, 1))]
    log(f"  rock component: {rock.sum():,} voxels, z {rz.min():.2f}..{rz.max():.2f} mm, "
        f"{rock.sum() * PITCH ** 3:.0f} mm3")
    ri, rj = np.where(rock.any(axis=2))
    log(f"    footprint x {org[0] + ri.min() * PITCH:.1f}..{org[0] + ri.max() * PITCH:.1f}, "
        f"y {org[1] + rj.min() * PITCH:.1f}..{org[1] + rj.max() * PITCH:.1f}")
    for other in (l for l in range(1, n + 1) if l != rock_id):
        pass

    # grow it a little so the rock's thin skirt goes too
    grow = int(round(a.margin / PITCH))
    rock_d = ndimage.binary_dilation(rock, iterations=grow) if grow else rock

    # delete body faces whose centroid is inside the region, but never below the disc top
    C = body.triangles_center
    ijk = np.floor((C - org) / PITCH).astype(int)
    ok = np.all((ijk >= 0) & (ijk < np.array(G.shape)), axis=1)
    kill = np.zeros(len(C), bool)
    kill[ok] = rock_d[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
    kill &= C[:, 2] > disc_top
    log(f"\n  deleting {kill.sum():,} of {len(C):,} body faces "
        f"({100 * kill.mean():.2f}%)")
    if kill.sum() == 0:
        sys.exit("FAIL: no faces selected — the seed or the disc top is wrong")

    kept = trimesh.Trimesh(vertices=body.vertices.copy(),
                           faces=body.faces[~kill], process=True)
    kept.remove_unreferenced_vertices()

    # cap the scar: a flat lid over the rock footprint, sitting in the disc's top surface
    fx = org[0] + np.array([ri.min(), ri.max()]) * PITCH
    fy = org[1] + np.array([rj.min(), rj.max()]) * PITCH
    cx, cy = fx.mean(), fy.mean()
    rad = 0.5 * max(fx[1] - fx[0], fy[1] - fy[0]) + a.margin
    lid = trimesh.creation.cylinder(radius=rad, height=a.lid, sections=64)
    lid.apply_translation([cx, cy, disc_top - a.lid / 2 + 0.1])
    log(f"  lid: r {rad:.2f} mm at ({cx:.2f}, {cy:.2f}), z "
        f"{disc_top - a.lid + 0.1:.2f}..{disc_top + 0.1:.2f} — sunk into the disc so the "
        f"shells overlap")

    out = trimesh.util.concatenate([kept, lid] + others)

    log("\nverification:")
    V = np.asarray(out.vertices)
    dia, ctr = footprint_dia(V)
    log(f"  base {dia:.4f} mm at ({ctr[0]:.2f}, {ctr[1]:.2f})  (was {dia0:.4f})")
    log(f"  min z {out.bounds[0][2]:.6f}, extents {np.round(out.extents, 2).tolist()}")
    if abs(dia - 50.0) > 0.05:
        sys.exit(f"FAIL: base is now {dia:.4f} mm — the rock was holding part of the rim")
    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit("FAIL: model no longer rests on z=0")
    # is anything left hovering where the rock was?
    left = np.asarray(kept.vertices)
    ij = np.floor((left - org) / PITCH).astype(int)
    okk = np.all((ij >= 0) & (ij < np.array(G.shape)), axis=1)
    inside = np.zeros(len(left), bool)
    inside[okk] = rock_d[ij[okk, 0], ij[okk, 1], ij[okk, 2]]
    inside &= left[:, 2] > disc_top + 0.5
    log(f"  vertices still inside the old rock volume: {inside.sum():,} "
        f"(expect ~0; a few are the cut rim)")

    out.export(a.dst)
    log(f"\nwrote {a.dst}  ({len(out.faces):,} faces)")


if __name__ == "__main__":
    main()
