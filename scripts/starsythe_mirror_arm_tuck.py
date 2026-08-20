#!/usr/bin/env python3
"""
StarSythe mirror — lower and close the cannon arm.

Asked for: on the mirrored model, lower the arm 20 deg and close it 20 deg so it sits
more perpendicular to the torso. Two independent rigid rotations about the shoulder:

  LOWER  20 deg about the horizontal axis perpendicular to the arm  -> muzzle drops
  CLOSE  20 deg about the model's fore-aft axis (Y) through the shoulder
         -> muzzle swings in toward the torso centreline (adduction)

Which arm: the cannon, the shell drawn on the right of a front-view render. After the
mirror it is physically the model's LEFT arm (X -30.5 .. -14.8; the pod arm is the one at
X +3.2 .. +13.0). "Lower" only means anything for the cannon — the pod already hangs
straight down — so the cannon is what this moves. ARM = "pod" switches it.

Source is the plain mirror (1.3), not the mirror+shift (1.4), so these angles are the
whole change from the mirrored neutral pose.

Signs are resolved by measurement, never hardcoded — see notes/StarSythe-notes.md, where
a hardcoded sign from an earlier build would have swung the cannon the wrong way once the
mirror flipped the sense of rotations about Z.

Run:  python3 scripts/starsythe_mirror_arm_tuck.py
"""

import argparse
import sys
import time

import numpy as np
import trimesh
from scipy import ndimage
from scipy.optimize import minimize
from scipy.spatial import cKDTree

SRC = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_MIRRORED_50mmBASE.stl"
DST = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_MIRRORED_ARMTUCK_50mmBASE.stl"

ARM = "cannon"     # "cannon" (model's left after the mirror) or "pod"
LOWER = 20.0       # deg — drop the muzzle
CLOSE = 20.0       # deg — bring the arm in toward the torso centreline

CONTACT = 1.5
SLAB = 0.4
PITCH = 0.25
NECKS = [0.8, 1.6, 2.4]


def log(*a):
    print(*a, flush=True)


def footprint_dia(V):
    low = V[V[:, 2] < SLAB]
    if len(low) == 0:
        sys.exit(f"FAIL: no geometry within {SLAB} mm of z=0")
    c0 = low[:, :2].mean(axis=0)
    r = minimize(lambda c: np.max(np.linalg.norm(low[:, :2] - c, axis=1)), c0,
                 method="Nelder-Mead")
    return 2 * r.fun, r.x, len(low)


def tip_of(arm, piv):
    av = np.asarray(arm.vertices)
    return av[np.argsort(np.linalg.norm(av - piv, axis=1))[-500:]].mean(0)


def gaps(arm, tree):
    d, _ = tree.query(np.asarray(arm.vertices), workers=-1)
    return d


def rotate_toward(arm, piv, axis, deg, better):
    """Apply +deg or -deg about `axis`; keep whichever scores higher under `better`."""
    R = trimesh.transformations.rotation_matrix
    before = tip_of(arm, piv)
    best = None
    for s in (+1.0, -1.0):
        cand = arm.copy()
        cand.apply_transform(R(np.radians(s * deg), axis, piv))
        score = better(tip_of(cand, piv), before)
        if best is None or score > best[0]:
            best = (score, cand, s * deg)
    return best[1], best[2], before


def erosion_test(mesh, label):
    vg = mesh.voxelized(pitch=PITCH).fill(method="orthographic")
    edt = ndimage.distance_transform_edt(np.asarray(vg.matrix), sampling=PITCH)
    for neck in NECKS:
        lab, _ = ndimage.label(edt > neck / 2.0)
        sizes = np.bincount(lab.ravel())[1:]
        real = np.sort(sizes[sizes > 100])[::-1]
        log(f"    {label} neck>={neck:.1f}mm: {len(real)} real frag(s) {real[:3].tolist()}")


def main():
    global SRC, DST, ARM, LOWER, CLOSE
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--dst", default=DST)
    ap.add_argument("--arm", default=ARM, choices=["cannon", "pod"])
    ap.add_argument("--lower", type=float, default=LOWER)
    ap.add_argument("--close", type=float, default=CLOSE)
    a = ap.parse_args()
    SRC, DST, ARM, LOWER, CLOSE = a.src, a.dst, a.arm, a.lower, a.close

    t0 = time.time()
    m = trimesh.load(SRC, process=True)
    V = np.asarray(m.vertices)
    dia0, ctr0, _ = footprint_dia(V)
    log(f"loaded {len(m.faces):,} faces  extents {np.round(m.extents, 3)}  base {dia0:.4f} mm")

    comps = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    body, cannon, pod = comps[0], comps[1], comps[2]
    slivers = [c for c in comps[3:] if len(c.faces) <= 1000]
    arm = cannon if ARM == "cannon" else pod
    other = pod if ARM == "cannon" else cannon
    log(f"  moving the {ARM} arm  (X {arm.bounds[0][0]:.2f} .. {arm.bounds[1][0]:.2f}, "
        f"base centre X {ctr0[0]:.2f})")

    tree = cKDTree(np.asarray(body.vertices))
    d0 = gaps(arm, tree)
    piv = np.asarray(arm.vertices)[d0 <= CONTACT].mean(axis=0)
    t_in = tip_of(arm, piv)
    log(f"  pivot {np.round(piv, 2).tolist()}  muzzle {np.round(t_in, 1).tolist()}")
    log(f"  before: {np.sum(d0 < 0.5):,} verts <0.5mm, {np.sum(d0 < 1.0):,} <1.0mm")

    # angle between the arm and the torso's own axis (straight down), for the record
    def torso_angle(tip):
        v = tip - piv
        return np.degrees(np.arccos(np.dot(v / np.linalg.norm(v), [0, 0, -1.0])))

    log(f"  arm-to-torso angle in : {torso_angle(t_in):.1f} deg "
        f"(0 = hanging straight down, 90 = straight out)")

    # LOWER — about the horizontal axis perpendicular to the arm, muzzle down
    ax = np.cross([0, 0, 1.0], (t_in - piv) / np.linalg.norm(t_in - piv))
    ax /= np.linalg.norm(ax)
    a, a_low, t0_ = rotate_toward(arm, piv, ax, LOWER, lambda new, old: old[2] - new[2])
    t_low = tip_of(a, piv)
    log(f"  lower {a_low:+.0f} deg about {np.round(ax, 3).tolist()} -> "
        f"muzzle Z {t_in[2]:.1f} -> {t_low[2]:.1f} mm")

    # CLOSE — adduction about the fore-aft axis, muzzle toward the torso centreline
    cx = ctr0[0]
    a, a_close, _ = rotate_toward(a, piv, [0, 1, 0], CLOSE,
                                  lambda new, old: abs(old[0] - cx) - abs(new[0] - cx))
    t_out = tip_of(a, piv)
    log(f"  close {a_close:+.0f} deg about Y -> muzzle X {t_low[0]:.1f} -> {t_out[0]:.1f} mm "
        f"(centreline {cx:.1f}), Z -> {t_out[2]:.1f} mm")
    log(f"  arm-to-torso angle out: {torso_angle(t_out):.1f} deg")

    d1 = gaps(a, tree)
    log(f"  after : {np.sum(d1 < 0.5):,} verts <0.5mm, {np.sum(d1 < 1.0):,} <1.0mm  "
        f"muzzle {np.round(t_out, 1).tolist()} (moved {np.linalg.norm(t_out - t_in):.1f} mm)")
    if np.sum(d1 < 0.5) < 0.9 * np.sum(d0 < 0.5):
        sys.exit("FAIL: rotation reduced joint contact — it would print loose")
    if a.bounds[0][2] < 0.0:
        sys.exit(f"FAIL: arm now dips below the base plane (min z {a.bounds[0][2]:.3f})")

    out = trimesh.util.concatenate([body, a, other])
    V = np.asarray(out.vertices)
    dia1, ctr1, n1 = footprint_dia(V)
    reach = np.max(np.linalg.norm(V[:, :2] - ctr1, axis=1))
    log(f"\nreassembled {len(out.faces):,} faces "
        f"({sum(len(c.faces) for c in slivers)} sliver faces dropped)")
    log(f"  extents {np.round(out.extents, 3)}  min z {out.bounds[0][2]:.6f}  "
        f"base {dia1:.4f} mm at ({ctr1[0]:.2f}, {ctr1[1]:.2f}), {n1} verts")
    log(f"  furthest point from base centre {reach:.1f} mm "
        f"-> overhang past the 25 mm edge {reach - 25:.1f} mm")
    if abs(dia1 - 50.0) > 0.02:
        sys.exit(f"FAIL: base is {dia1:.4f} mm, not 50 mm")
    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit(f"FAIL: result does not rest on z=0 (min z {out.bounds[0][2]})")

    log("\nerosion test (joint necks):")
    erosion_test(m, "mirror ")
    erosion_test(out, "tucked ")

    out.export(DST)
    log(f"\nwrote {DST}  in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
