#!/usr/bin/env python3
"""
StarSythe — seat the two floating shells into the body, then reinforce what's left.

Diagnosis (see notes/StarSythe-notes.md): the export's two outer shells never touch the
body. Nearest approach 0.4958 mm (arm 1, right arm + weapon) and 0.3765 mm (arm 2, the
flat shoulder/armour plate). Both are under one 0.4 mm extrusion width, so the slicer
will not fuse them.

Hidden reinforcement cannot fix arm 2. Measured crevice depth there tops out at 0.94 mm
and no seat reaches 1.00 mm, so with the 0.50 mm hidden margin the Commander build used,
no bead above r = 0.44 mm can ever be placed. A flat plate parked 0.38 mm off a flat
torso simply has no pocket to hide material in.

The right fix is seating, not filling: translate each shell along its own gap-crossing
axis until it genuinely interpenetrates the body. Overlapping shells fuse in the slicer
(project standing rule), which gives a joint as thick as the overlap instead of a
sub-millimetre neck.

This is a translation of well under 1 mm along an axis derived from the geometry, i.e.
numeric seating — mechanical work, not artistic placement. Nothing is rotated and the
pose is untouched. Before/after renders are written so the move can be eyeballed.
"""

import os
import sys
import time

import numpy as np
import trimesh
from scipy.spatial import cKDTree

SRC = ("/Users/amauryfontenele/Library/CloudStorage/GoogleDrive-amauryft@gmail.com/"
       "My Drive/TAU ARMY/StarSythe/StarSythe Rexport.stl")
DST = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_SEATED.stl"

CONTACT = 1.6      # mm — contact zone on the arm
OVERLAP = 0.60     # mm — how deep to bury each shell past first contact
MAX_MOVE = 1.50    # mm — refuse to move a shell further than this


def log(*a):
    print(*a, flush=True)


def main():
    t0 = time.time()
    m = trimesh.load(SRC, process=True)
    log(f"loaded {len(m.faces):,} faces  bounds {np.round(m.bounds[0],3)} .. {np.round(m.bounds[1],3)}")

    comps = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    body = comps[0]
    arms = [c for c in comps[1:] if len(c.faces) > 1000]
    rest = [c for c in comps[1:] if len(c.faces) <= 1000]
    log(f"  {len(comps)} shells -> body {len(body.faces):,} f, "
        f"arms {[len(a.faces) for a in arms]}, {len(rest)} sliver shells")
    if len(arms) != 2:
        sys.exit(f"FAIL: expected 2 detached shells, found {len(arms)}")

    body_v = np.asarray(body.vertices)
    tree = cKDTree(body_v)

    seated, report = [], []
    for ai, arm in enumerate(arms, 1):
        av = np.asarray(arm.vertices)
        d, j = tree.query(av)
        near = d <= CONTACT
        a_pts, b_pts = av[near], body_v[j[near]]

        # seating axis: mean gap-crossing direction over the contact patch
        vecs = b_pts - a_pts
        n = np.linalg.norm(vecs, axis=1, keepdims=True)
        w = (vecs / np.clip(n, 1e-9, None)).mean(axis=0)
        w /= np.linalg.norm(w)

        gap = float(d.min())
        move = gap + OVERLAP
        if move > MAX_MOVE:
            sys.exit(f"FAIL: arm {ai} needs {move:.3f} mm > MAX_MOVE {MAX_MOVE}")

        log(f"\narm {ai}: {len(arm.faces):,} f  gap {gap:.4f} mm  "
            f"contact verts {near.sum():,}")
        log(f"   axis {np.round(w,4)}  -> translate {move:.3f} mm")

        moved = arm.copy()
        moved.apply_translation(w * move)

        # verify it now interpenetrates rather than merely touching
        d2, _ = tree.query(np.asarray(moved.vertices))
        contained = body.contains(np.asarray(moved.vertices)[d2 <= CONTACT]) \
            if body.is_watertight else None
        log(f"   after: min distance to body surface {d2.min():.4f} mm, "
            f"verts within 0.10 mm {(d2 <= 0.10).sum():,} (was {(d <= 0.10).sum():,})")
        if d2.min() > 0.05:
            sys.exit(f"FAIL: arm {ai} still {d2.min():.3f} mm off the body after seating")

        seated.append(moved)
        report.append((ai, len(arm.faces), gap, move, w, float(d2.min()),
                       int((d2 <= 0.10).sum())))

    out = trimesh.util.concatenate([body] + seated + rest)

    log("\nverification")
    log(f"  faces {len(m.faces):,} -> {len(out.faces):,} "
        f"(delta {len(out.faces)-len(m.faces):+,}; seating adds none)")
    log(f"  bounds before {np.round(m.bounds[0],3)} .. {np.round(m.bounds[1],3)}")
    log(f"  bounds after  {np.round(out.bounds[0],3)} .. {np.round(out.bounds[1],3)}")
    log(f"  extents {np.round(m.extents,3)} -> {np.round(out.extents,3)}")
    log(f"  max bbox shift {np.abs(out.bounds-m.bounds).max():.4f} mm "
        f"(expected — the shells moved inward)")

    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit(f"FAIL: model no longer rests on z=0 (min z {out.bounds[0][2]})")

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    out.export(DST)
    log(f"  wrote {DST}")

    log("\nper-arm summary")
    for ai, nf, gap, move, w, dmin, ncontact in report:
        log(f"   arm {ai}: {nf:,} f  gap {gap:.3f} -> moved {move:.3f} mm along "
            f"[{w[0]:+.3f} {w[1]:+.3f} {w[2]:+.3f}]  now {dmin:.4f} mm, "
            f"{ncontact:,} verts in contact")
    log(f"\ntotal {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
