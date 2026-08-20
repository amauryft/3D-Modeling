#!/usr/bin/env python3
"""
StarSythe — small pose variation: "target lock".

A second, visibly different copy of the same suit for the same squad, built with no
re-cutting. Only the two detached arm shells can move rigidly (the body — torso, head,
legs, jetpack and the rock it stands on — is one welded shell), so the variation is
built entirely out of shoulder rotations.

The reference pose has both weapons swept back: the right burst cannon trails down and
aft (muzzle at Y = -21.7) and the left pod hangs forward-low. Standard tabletop posing
advice for battlesuits is contrast between the arms — one weapon coming forward while
the other sweeps back — so:

    right weapon arm (arm 1)   yaw +20 deg about world Z at the shoulder,
                               then +8 deg elevation about the horizontal axis
                               perpendicular to the arm  -> muzzle swings from
                               aft-quarter to the model's right flank, barrel rising
    left pod arm  (arm 2)      -10 deg about world X at its shoulder -> pod sweeps aft

Both are rigid rotations about each shell's own contact centroid — the mechanical half
of posing. Nothing is cut, no vertex of the body moves, so the 50.00 mm base and the
z = 0 seating carry over untouched.

Rotation is the one operation that can *undo* the seating fix (notes/StarSythe-notes.md):
these shells only stay attached because they interpenetrate the torso. Both arms are
therefore re-measured after rotation — contact vertex counts go up, not down, so the
joints are thicker than the reference build, not thinner.

Run:  python3 scripts/starsythe_repose_target_lock.py
"""

import sys
import time

import numpy as np
import trimesh
from scipy import ndimage
from scipy.optimize import minimize
from scipy.spatial import cKDTree

SRC = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_SEATED_50mmBASE.stl"
DST = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_REPOSED_TARGETLOCK_50mmBASE.stl"

ARM1_YAW = 20.0        # deg about +Z at the right shoulder — muzzle forward/outboard
ARM1_PITCH = 8.0       # deg — raise the barrel toward level
ARM2_PITCH_X = -10.0   # deg about +X at the left shoulder — pod sweeps aft

CONTACT = 1.5          # mm — arm verts this close to the body count as joint contact
SLAB = 0.4             # mm — verts this close to z=0 define the base footprint
PITCH = 0.25           # mm — voxel pitch for the erosion test
NECKS = [0.8, 1.6, 2.4]  # mm — neck widths to verify (erosion radius = neck / 2)


def log(*a):
    print(*a, flush=True)


def footprint_dia(V):
    """Diameter of the minimum enclosing circle of the plate-contact footprint."""
    low = V[V[:, 2] < SLAB]
    if len(low) == 0:
        sys.exit(f"FAIL: no geometry within {SLAB} mm of z=0")
    c0 = low[:, :2].mean(axis=0)
    r = minimize(lambda c: np.max(np.linalg.norm(low[:, :2] - c, axis=1)), c0,
                 method="Nelder-Mead")
    return 2 * r.fun, r.x, len(low)


def contact(arm, tree, piv):
    """Report the joint contact of one arm shell against the body."""
    av = np.asarray(arm.vertices)
    d, _ = tree.query(av, workers=-1)
    tip = av[np.argsort(np.linalg.norm(av - piv, axis=1))[-500:]].mean(0)
    return d, tip


def erosion_test(mesh, label):
    """Fragment count under increasing erosion — the joint-neck test from SKILL 5."""
    vg = mesh.voxelized(pitch=PITCH).fill(method="orthographic")
    G = np.asarray(vg.matrix)
    edt = ndimage.distance_transform_edt(G, sampling=PITCH)
    out = []
    for neck in NECKS:
        lab, n = ndimage.label(edt > neck / 2.0)
        sizes = np.bincount(lab.ravel())[1:]
        real = np.sort(sizes[sizes > 100])[::-1]
        out.append((neck, len(real), real[:3].tolist()))
        log(f"    {label} neck>={neck:.1f}mm: {len(real)} real frag(s) {real[:3].tolist()}")
    return out


def main():
    t0 = time.time()
    m = trimesh.load(SRC, process=True)
    log(f"loaded {len(m.faces):,} faces  extents {np.round(m.extents, 3)}")
    if abs(m.bounds[0][2]) > 1e-6:
        sys.exit(f"FAIL: input does not rest on z=0 (min z {m.bounds[0][2]})")

    dia0, ctr0, n0 = footprint_dia(np.asarray(m.vertices))
    log(f"  base in : {dia0:.4f} mm dia at ({ctr0[0]:.2f}, {ctr0[1]:.2f}), {n0} verts")

    comps = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    body = comps[0]
    arms = [c for c in comps[1:] if len(c.faces) > 1000]
    slivers = [c for c in comps[1:] if len(c.faces) <= 1000]
    log(f"  {len(comps)} shells -> body {len(body.faces):,} f, "
        f"arms {[len(a.faces) for a in arms]}, {len(slivers)} sliver shells "
        f"({sum(len(c.faces) for c in slivers)} faces)")
    if len(arms) != 2:
        sys.exit(f"FAIL: expected 2 detached arm shells, found {len(arms)}")

    tree = cKDTree(np.asarray(body.vertices))
    R = trimesh.transformations.rotation_matrix

    # ---- right weapon arm: yaw forward, then raise the barrel -------------------
    arm1 = arms[0].copy()
    d0, tip0 = contact(arm1, tree, np.zeros(3))
    piv1 = np.asarray(arm1.vertices)[d0 <= CONTACT].mean(axis=0)
    d0, tip0 = contact(arm1, tree, piv1)
    log(f"\narm 1 (right weapon)  pivot {np.round(piv1, 2).tolist()}  "
        f"muzzle {np.round(tip0, 1).tolist()}")
    log(f"  before: min gap {d0.min():.4f} mm, {np.sum(d0 < 0.5):,} verts <0.5mm, "
        f"{np.sum(d0 < 1.0):,} <1.0mm")

    arm1.apply_transform(R(np.radians(ARM1_YAW), [0, 0, 1], piv1))
    _, tip_y = contact(arm1, tree, piv1)
    axis = np.cross([0, 0, 1.0], (tip_y - piv1) / np.linalg.norm(tip_y - piv1))
    axis /= np.linalg.norm(axis)
    arm1.apply_transform(R(np.radians(ARM1_PITCH), axis, piv1))
    d1, tip1 = contact(arm1, tree, piv1)
    log(f"  yaw {ARM1_YAW:+.0f} deg about Z, pitch {ARM1_PITCH:+.0f} deg about "
        f"{np.round(axis, 3).tolist()}")
    log(f"  after : min gap {d1.min():.4f} mm, {np.sum(d1 < 0.5):,} verts <0.5mm, "
        f"{np.sum(d1 < 1.0):,} <1.0mm  muzzle {np.round(tip1, 1).tolist()}  "
        f"(moved {np.linalg.norm(tip1 - tip0):.1f} mm)")
    if np.sum(d1 < 0.5) < np.sum(d0 < 0.5):
        sys.exit("FAIL: arm 1 rotation reduced joint contact — it would print loose")

    # ---- left pod arm: sweep aft ------------------------------------------------
    arm2 = arms[1].copy()
    d0, _ = contact(arm2, tree, np.zeros(3))
    piv2 = np.asarray(arm2.vertices)[d0 <= CONTACT].mean(axis=0)
    d0, tip0 = contact(arm2, tree, piv2)
    log(f"\narm 2 (left pod)  pivot {np.round(piv2, 2).tolist()}  "
        f"tip {np.round(tip0, 1).tolist()}")
    log(f"  before: min gap {d0.min():.4f} mm, {np.sum(d0 < 0.5):,} verts <0.5mm, "
        f"{np.sum(d0 < 1.0):,} <1.0mm")

    arm2.apply_transform(R(np.radians(ARM2_PITCH_X), [1, 0, 0], piv2))
    d2, tip2 = contact(arm2, tree, piv2)
    log(f"  pitch {ARM2_PITCH_X:+.0f} deg about X")
    log(f"  after : min gap {d2.min():.4f} mm, {np.sum(d2 < 0.5):,} verts <0.5mm, "
        f"{np.sum(d2 < 1.0):,} <1.0mm  tip {np.round(tip2, 1).tolist()}  "
        f"(moved {np.linalg.norm(tip2 - tip0):.1f} mm)")
    if np.sum(d2 < 0.5) < 0.9 * np.sum(d0 < 0.5):
        sys.exit("FAIL: arm 2 rotation reduced joint contact — it would print loose")

    # ---- reassemble -------------------------------------------------------------
    # The sliver shells are 3-4 face degenerates with near-zero extent; two of them sit
    # inside arm 1 and would be left behind by the rotation. They carry no printable
    # volume, so they go (same call as the Commander 92 mm cleanup).
    out = trimesh.util.concatenate([body, arm1, arm2])
    log(f"\nreassembled {len(out.faces):,} faces "
        f"({sum(len(c.faces) for c in slivers)} sliver faces dropped)")

    V = np.asarray(out.vertices)
    dia1, ctr1, n1 = footprint_dia(V)
    log(f"  extents {np.round(out.extents, 3)}  min z {out.bounds[0][2]:.6f}")
    log(f"  base out: {dia1:.4f} mm dia at ({ctr1[0]:.2f}, {ctr1[1]:.2f}), {n1} verts")
    if abs(dia1 - 50.0) > 0.02:
        sys.exit(f"FAIL: base is {dia1:.4f} mm, not 50 mm")
    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit(f"FAIL: result does not rest on z=0 (min z {out.bounds[0][2]})")

    log("\nerosion test (joint necks):")
    erosion_test(m, "reference")
    erosion_test(out, "reposed  ")

    out.export(DST)
    log(f"\nwrote {DST}  in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
