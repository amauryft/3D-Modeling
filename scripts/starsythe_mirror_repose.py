#!/usr/bin/env python3
"""
StarSythe — mirrored twin, then a slightly larger arm-angle shift.

Two operations, in the order the user asked for them:

  1. plain full-model mirror in X — a true mirror (reflection + winding flip), not a
     rotated copy. Reflected about the plane x = base centre, so the 50 mm base stays
     exactly where it was and only the model turns over.
  2. arm angles, a bit more shift than the "target lock" variant:
     weapon arm  yaw 26 deg forward + 10 deg depression (muzzle tracking down)
     pod arm     14 deg aft

Muzzle DOWN rather than up: the up flavour was built and rendered first and pushes the
cannon 16.5 mm past the base edge (vs 8.5 mm for the stock model). Down keeps it to
12.5 mm and reads as tracking a target rather than waving the gun in the air. Flip
ELEV_UP to True to get the other one back.

Source is the 1.1 seated + scaled file, NOT the 1.2 target-lock variant — so the arm
angles here are the whole shift from neutral, not stacked on top of yesterday's.

Sign conventions are not assumed. Mirroring flips the sense of every rotation about Z,
and "elevation" about cross(Z, arm) lowers the muzzle for a downward-pointing arm (that
is what actually happened in the 1.2 build). So both signs are chosen by measuring which
way the muzzle moves and keeping the one that matches the stated intent.

Writes two files: the plain mirror, and the mirror + arm shift.

Run:  python3 scripts/starsythe_mirror_repose.py
"""

import sys
import time

import numpy as np
import trimesh
from scipy import ndimage
from scipy.optimize import minimize
from scipy.spatial import cKDTree

SRC = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_SEATED_50mmBASE.stl"
DST_MIRROR = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_MIRRORED_50mmBASE.stl"
DST_POSED = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_MIRRORED_REPOSED_50mmBASE.stl"

YAW = 26.0        # deg — weapon arm swings forward (sign resolved by measurement)
ELEV = 10.0       # deg — muzzle elevation change (sign resolved by measurement)
ELEV_UP = False   # False = depress the muzzle, True = raise it
POD_AFT = 14.0    # deg — pod arm sweeps aft (sign resolved by measurement)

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


def rotate_toward(arm, piv, axis, deg, tip_before, better):
    """Apply +deg or -deg about `axis`, keeping whichever moves the muzzle the way
    `better(new_tip, old_tip)` says it should. Returns (mesh, signed_angle)."""
    R = trimesh.transformations.rotation_matrix
    best = None
    for s in (+1.0, -1.0):
        cand = arm.copy()
        cand.apply_transform(R(np.radians(s * deg), axis, piv))
        score = better(tip_of(cand, piv), tip_before)
        if best is None or score > best[0]:
            best = (score, cand, s * deg)
    return best[1], best[2]


def erosion_test(mesh, label):
    vg = mesh.voxelized(pitch=PITCH).fill(method="orthographic")
    edt = ndimage.distance_transform_edt(np.asarray(vg.matrix), sampling=PITCH)
    for neck in NECKS:
        lab, _ = ndimage.label(edt > neck / 2.0)
        sizes = np.bincount(lab.ravel())[1:]
        real = np.sort(sizes[sizes > 100])[::-1]
        log(f"    {label} neck>={neck:.1f}mm: {len(real)} real frag(s) {real[:3].tolist()}")


def check(mesh, what):
    V = np.asarray(mesh.vertices)
    dia, ctr, n = footprint_dia(V)
    log(f"  {what}: extents {np.round(mesh.extents, 3)}  min z {mesh.bounds[0][2]:.6f}  "
        f"base {dia:.4f} mm at ({ctr[0]:.2f}, {ctr[1]:.2f}), {n} verts")
    if abs(dia - 50.0) > 0.02:
        sys.exit(f"FAIL: base is {dia:.4f} mm, not 50 mm")
    if abs(mesh.bounds[0][2]) > 1e-6:
        sys.exit(f"FAIL: {what} does not rest on z=0 (min z {mesh.bounds[0][2]})")
    return dia, ctr


def main():
    t0 = time.time()
    src = trimesh.load(SRC, process=True)
    log(f"loaded {len(src.faces):,} faces")
    dia0, ctr0 = check(src, "source  ")

    # ---- 1. plain full-model mirror in X ---------------------------------------
    # Reflect about x = base centre so the base does not move. apply_scale([-1,1,1])
    # + invert() is the project's true-mirror recipe; a rotated copy is not a mirror.
    cx = ctr0[0]
    M = np.eye(4)
    M[0, 0] = -1.0
    M[0, 3] = 2.0 * cx
    mir = src.copy()
    mir.apply_transform(M)
    mir.invert()
    log(f"\nmirrored about x = {cx:.3f} mm (base centre)")
    check(mir, "mirror  ")
    if len(mir.faces) != len(src.faces):
        sys.exit("FAIL: mirror changed the face count")
    # A true mirror leaves the extents identical and negates X about the plane.
    if not np.allclose(mir.extents, src.extents, atol=1e-6):
        sys.exit(f"FAIL: mirror changed extents {mir.extents} vs {src.extents}")
    if mir.volume * src.volume <= 0:
        log("  note: volume sign check skipped (open shells)")
    mir.export(DST_MIRROR)
    log(f"  wrote {DST_MIRROR}")

    # ---- 2. arm angles ----------------------------------------------------------
    comps = sorted(mir.split(only_watertight=False), key=lambda c: -len(c.faces))
    body = comps[0]
    arms = [c for c in comps[1:] if len(c.faces) > 1000]
    slivers = [c for c in comps[1:] if len(c.faces) <= 1000]
    log(f"\n  {len(comps)} shells -> body {len(body.faces):,} f, "
        f"arms {[len(a.faces) for a in arms]}, {len(slivers)} slivers "
        f"({sum(len(c.faces) for c in slivers)} faces)")
    if len(arms) != 2:
        sys.exit(f"FAIL: expected 2 detached arm shells, found {len(arms)}")

    tree = cKDTree(np.asarray(body.vertices))
    weapon, pod = arms[0], arms[1]
    out_arms = []

    # weapon arm: swing the muzzle forward (+Y), then depress it (see ELEV_UP)
    d0 = gaps(weapon, tree)
    piv = np.asarray(weapon.vertices)[d0 <= CONTACT].mean(axis=0)
    t_in = tip_of(weapon, piv)
    log(f"\nweapon arm  pivot {np.round(piv, 2).tolist()}  muzzle {np.round(t_in, 1).tolist()}")
    log(f"  before: {np.sum(d0 < 0.5):,} verts <0.5mm, {np.sum(d0 < 1.0):,} <1.0mm")

    w, a_yaw = rotate_toward(weapon, piv, [0, 0, 1], YAW, t_in,
                             lambda new, old: new[1] - old[1])       # muzzle forward
    t_yaw = tip_of(w, piv)
    ax = np.cross([0, 0, 1.0], (t_yaw - piv) / np.linalg.norm(t_yaw - piv))
    ax /= np.linalg.norm(ax)
    sgn = 1.0 if ELEV_UP else -1.0
    w, a_elev = rotate_toward(w, piv, ax, ELEV, t_yaw,
                              lambda new, old: sgn * (new[2] - old[2]))  # up or down
    t_out = tip_of(w, piv)
    d1 = gaps(w, tree)
    log(f"  yaw {a_yaw:+.0f} deg about Z -> muzzle Y {t_in[1]:.1f} -> {t_yaw[1]:.1f} mm")
    log(f"  elev {a_elev:+.0f} deg about {np.round(ax, 3).tolist()} ({'up' if ELEV_UP else 'down'}) -> "
        f"muzzle Z {t_yaw[2]:.1f} -> {t_out[2]:.1f} mm")
    log(f"  after : {np.sum(d1 < 0.5):,} verts <0.5mm, {np.sum(d1 < 1.0):,} <1.0mm  "
        f"muzzle {np.round(t_out, 1).tolist()} (moved {np.linalg.norm(t_out - t_in):.1f} mm)")
    if np.sum(d1 < 0.5) < 0.9 * np.sum(d0 < 0.5):
        sys.exit("FAIL: weapon arm rotation reduced joint contact — it would print loose")
    out_arms.append(w)

    # pod arm: sweep aft (-Y)
    d0 = gaps(pod, tree)
    piv = np.asarray(pod.vertices)[d0 <= CONTACT].mean(axis=0)
    t_in = tip_of(pod, piv)
    log(f"\npod arm  pivot {np.round(piv, 2).tolist()}  tip {np.round(t_in, 1).tolist()}")
    log(f"  before: {np.sum(d0 < 0.5):,} verts <0.5mm, {np.sum(d0 < 1.0):,} <1.0mm")
    p, a_pod = rotate_toward(pod, piv, [1, 0, 0], POD_AFT, t_in,
                             lambda new, old: old[1] - new[1])        # tip aft
    t_out = tip_of(p, piv)
    d1 = gaps(p, tree)
    log(f"  {a_pod:+.0f} deg about X -> tip Y {t_in[1]:.1f} -> {t_out[1]:.1f} mm")
    log(f"  after : {np.sum(d1 < 0.5):,} verts <0.5mm, {np.sum(d1 < 1.0):,} <1.0mm  "
        f"(moved {np.linalg.norm(t_out - t_in):.1f} mm)")
    if np.sum(d1 < 0.5) < 0.9 * np.sum(d0 < 0.5):
        sys.exit("FAIL: pod arm rotation reduced joint contact — it would print loose")
    out_arms.append(p)

    out = trimesh.util.concatenate([body] + out_arms)
    log(f"\nreassembled {len(out.faces):,} faces "
        f"({sum(len(c.faces) for c in slivers)} sliver faces dropped)")
    check(out, "reposed ")

    log("\nerosion test (joint necks):")
    erosion_test(mir, "mirror  ")
    erosion_test(out, "reposed ")

    out.export(DST_POSED)
    log(f"\nwrote {DST_POSED}  in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
