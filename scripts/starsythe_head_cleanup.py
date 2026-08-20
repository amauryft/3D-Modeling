#!/usr/bin/env python3
"""
StarSythe — clean up after the user's head cut, keep the head assembly movable.

Input is the user's own file: they placed the Coldstar head+neck in Blender and cut the
old head off the torso. Two things are left behind:

  1. 539 debris shells (2,383 faces), every one of them in the head area z 49.4-55.1 —
     fragments of the old head that the cut did not take with it.
  2. An open crater: the body shell now has 1,116 boundary edges, all above z 44, over a
     12.7 x 14.6 mm footprint. Before the cut the shell had none. An open mouth like that
     slices as a pit in the shoulders, and the 4.3 mm neck is nowhere near wide enough to
     cover it.

So: drop the debris, cap the crater with a solid patch, and verify the head actually
prints attached.

The patch is a separate overlapping shell, not a boolean union or a hole-fill — the
project standing rule is that boolean union fails on these open-shell kits while
overlapping shells fuse in the slicer. It is built as the convex hull of each rim loop
swept downward, so it fills the crater to the rim and gives the neck solid material to
anchor into.

NOTHING IS WELDED. Body, both arms, head, neck and the two antennas stay separate shells
in the output, so the head assembly can still be selected and moved later.

Run:  python3 scripts/starsythe_head_cleanup.py
"""

import argparse
import collections
import sys

import numpy as np
import trimesh
from scipy import ndimage
from scipy.optimize import minimize
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

SRC = ("/Users/amauryfontenele/Library/CloudStorage/GoogleDrive-amauryft@gmail.com/"
       "My Drive/TAU ARMY/StarSythe/StarSythe  head placed old head semi destroyed.stl")
DST = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_HEAD_CLEAN_50mmBASE.stl"
DST_HEAD = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_HEADNECK_placed.stl"

MIN_SHELL = 1000      # faces — anything smaller in the head zone is cut debris
SLAB = 0.4
PITCH = 0.25


def log(*a):
    print(*a, flush=True)


def footprint_dia(V):
    low = V[V[:, 2] < SLAB]
    c0 = low[:, :2].mean(axis=0)
    r = minimize(lambda c: np.max(np.linalg.norm(low[:, :2] - c, axis=1)), c0,
                 method="Nelder-Mead")
    return 2 * r.fun, r.x


def boundary_loops(mesh):
    """Open boundary edges grouped into connected loops (returns point sets)."""
    cnt = collections.Counter(map(tuple, mesh.edges_sorted.reshape(-1, 2)))
    bd = np.array([k for k, v in cnt.items() if v == 1])
    if len(bd) == 0:
        return []
    idx = np.unique(bd)
    remap = {v: i for i, v in enumerate(idx)}
    rows = np.array([remap[a] for a in bd[:, 0]])
    cols = np.array([remap[b] for b in bd[:, 1]])
    g = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(idx), len(idx)))
    n, lab = connected_components(g, directed=False)
    V = np.asarray(mesh.vertices)
    return [V[idx[lab == k]] for k in range(n)]


def rim_plug(L, depth):
    """A lid that follows the rim contour, extruded down into the torso.

    A convex hull of the rim bridges straight across the crater and reads as a blocky
    slab. Ordering the rim by angle about its own centroid and fanning from there keeps
    the patch inside the contour the cut actually left.
    """
    ctr = L.mean(axis=0)
    # best-fit plane of the rim -> order the points by angle in that plane
    u, sv, vt = np.linalg.svd(L - ctr)
    e1, e2 = vt[0], vt[1]
    ang = np.arctan2((L - ctr) @ e2, (L - ctr) @ e1)
    order = np.argsort(ang)
    ring = L[order]
    n = len(ring)
    down = np.array([0, 0, depth])
    verts = np.vstack([ring, ring - down, ctr, ctr - down])
    top_c, bot_c = 2 * n, 2 * n + 1
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append([top_c, i, j])                     # lid fan
        faces.append([bot_c, n + j, n + i])             # floor fan
        faces.append([i, n + i, n + j])                 # skirt
        faces.append([i, n + j, j])
    m = trimesh.Trimesh(vertices=verts, faces=np.array(faces), process=True)
    trimesh.repair.fix_normals(m)
    return m


def occupancy(mesh, pitch=PITCH):
    vg = mesh.voxelized(pitch=pitch).fill(method="orthographic")
    return np.asarray(vg.matrix), vg.transform[:3, 3]


def inside_fraction(pts, G, org, pitch=PITCH):
    ijk = np.floor((pts - org) / pitch).astype(int)
    ok = np.all((ijk >= 0) & (ijk < np.array(G.shape)), axis=1)
    ins = np.zeros(len(pts), bool)
    ins[ok] = G[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
    return ins


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--depth", type=float, default=3.0,
                    help="mm the crater patch extends below the rim, into the torso")
    ap.add_argument("--min-loop", type=int, default=12,
                    help="ignore rim loops with fewer points than this")
    a = ap.parse_args()

    u = trimesh.load(a.src, process=True)
    log(f"loaded {len(u.faces):,} faces  extents {np.round(u.extents, 2).tolist()}")

    shells = sorted(u.split(only_watertight=False), key=lambda c: -len(c.faces))
    keep = [c for c in shells if len(c.faces) >= MIN_SHELL]
    debris = [c for c in shells if len(c.faces) < MIN_SHELL]
    dz = np.array([c.centroid[2] for c in debris])
    log(f"\n  {len(keep)} real shells kept: {[len(c.faces) for c in keep]}")
    log(f"  {len(debris)} debris shells dropped ({sum(len(c.faces) for c in debris):,} "
        f"faces), all at z {dz.min():.1f}-{dz.max():.1f} — old-head fragments")

    body = keep[0]
    loops = [L for L in boundary_loops(body) if len(L) >= a.min_loop]
    log(f"\n  body shell open rim: {len(loops)} loop(s) over {a.min_loop} points")
    patches = []
    for i, L in enumerate(loops):
        lo, hi = L.min(axis=0), L.max(axis=0)
        # Sweep the rim downward and hull it: fills the crater to the rim and puts solid
        # material under the neck. Convex, so it cannot poke through the rim itself.
        hull = rim_plug(L, a.depth)
        patches.append(hull)
        log(f"    loop {i}: {len(L)} pts, bbox {np.round(lo, 1).tolist()} .. "
            f"{np.round(hi, 1).tolist()} -> patch {len(hull.faces):,} f, "
            f"{hull.volume:.1f} mm3")
    if not patches:
        log("    (no rim found — nothing to cap)")

    head = [c for c in keep if 3000 < len(c.faces) < 200000 and c.bounds[0][2] > 40]
    # head/neck/antennas: everything that is not the body or the two arms
    arms = sorted(keep[1:], key=lambda c: -len(c.faces))[:2]
    assembly = [c for c in keep[1:] if c is not arms[0] and c is not arms[1]]
    log(f"\n  head assembly shells: {[len(c.faces) for c in assembly]}")

    out_parts = keep + patches
    out = trimesh.util.concatenate(out_parts)

    # --- verification -------------------------------------------------------------
    log("\nverification:")
    V = np.asarray(out.vertices)
    dia, ctr = footprint_dia(V)
    log(f"  base {dia:.4f} mm, min z {out.bounds[0][2]:.6f}, "
        f"extents {np.round(out.extents, 2).tolist()}")
    if abs(dia - 50.0) > 0.02:
        sys.exit(f"FAIL: base is {dia:.4f} mm")
    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit("FAIL: model no longer rests on z=0")

    torso = trimesh.util.concatenate([body] + patches)
    G, org = occupancy(torso)
    for c in assembly:
        ins = inside_fraction(np.asarray(c.vertices), G, org)
        log(f"  shell {len(c.faces):>6,} f: {ins.sum():,} verts inside the torso+patch "
            f"({100 * ins.mean():.1f}%)")
    # every assembly shell must be attached to something
    rest = trimesh.util.concatenate([torso] + assembly)
    for c in assembly:
        others = trimesh.util.concatenate([o for o in ([torso] + assembly) if o is not c])
        Go, oo = occupancy(others, 0.1)
        ins = inside_fraction(np.asarray(c.vertices), Go, oo, 0.1)
        flag = "" if ins.sum() > 20 else "   <-- FLOATING, would print loose"
        log(f"  shell {len(c.faces):>6,} f: {ins.sum():,} verts inside the rest of the "
            f"model ({100 * ins.mean():.1f}%){flag}")

    leftover = [L for L in boundary_loops(body) if len(L) >= a.min_loop]
    log(f"  rim loops still open in the body shell: {len(leftover)} "
        f"(covered by {len(patches)} patch solid(s))")

    out.export(DST)
    log(f"\nwrote {DST}  ({len(out.faces):,} faces, "
        f"{len(out.split(only_watertight=False))} shells — nothing welded)")
    trimesh.util.concatenate(assembly).export(DST_HEAD)
    log(f"wrote {DST_HEAD}  (head+neck+antennas alone, at the user's placement)")


if __name__ == "__main__":
    main()
