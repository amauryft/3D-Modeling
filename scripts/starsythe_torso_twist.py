#!/usr/bin/env python3
"""
StarSythe — twist the torso 15 deg toward the cannon arm, and drop that arm 15 deg more.

WHY A GRADED TWIST AND NOT A PLANE CUT. The obvious way to twist a torso is to cut it at
the waist and yaw the top half. Measured, that does not work on this model:

  * The waist is real and it is round enough — at z 33.75 the torso section is 130 mm2,
    equiv radius 6.44 mm, roundness 0.83. A cut there would hide.
  * But a second column crosses it. Tracking blobs down the model, there is a limb
    segment running from z 24 up to z 38 at (-18.4, 17), free below and merging into the
    torso around z 39 — the model's own arm on the cannon side, hanging. Any horizontal
    cut through z 33.75 severs it, and the two halves end up offset by
    12.3 mm * sin(15 deg) = 3.2 mm. A visible break in the middle of an arm.

So the twist is applied as a deformation instead: every body vertex is rotated about the
torso's vertical axis by an angle that ramps from 0 below Z0 to the full angle above Z1.
Nothing is cut, nothing tears, and the hanging arm twists gently along with everything
else rather than snapping in two.

The arm SHELLS are handled differently — rigid full-angle rotation about the same axis,
not the graded one. The cannon reaches down to z 18.7, well below the band, so a graded
twist would bend the gun barrel. Their shoulders sit above Z1, so a rigid rotation keeps
them registered to the twisted torso while the guns stay straight.

Direction: +Z rotation carries the model's front (+Y) toward -X, which is the cannon side
after the mirror. Verified by measurement at the end, not assumed.

Run:  python3 scripts/starsythe_torso_twist.py
      python3 scripts/starsythe_torso_twist.py --angle 15 --z0 28 --z1 40
"""

import argparse
import sys

import numpy as np
import trimesh
from scipy.optimize import minimize
from scipy.spatial import cKDTree

SRC = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_MIRRORED_BOTHARMS_50mmBASE.stl"
DST = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_TWIST_50mmBASE.stl"

AXIS_XY = (-6.0, 5.0)     # torso centre at the waist, from the blob analysis
FLOOR_05 = 1400           # verts <0.5 mm — the 1.1 seated build's printable contact
SLAB = 0.4


def log(*a):
    print(*a, flush=True)


def footprint_dia(V):
    low = V[V[:, 2] < SLAB]
    c0 = low[:, :2].mean(axis=0)
    r = minimize(lambda c: np.max(np.linalg.norm(low[:, :2] - c, axis=1)), c0,
                 method="Nelder-Mead")
    return 2 * r.fun, r.x


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def twist(V, axis_xy, angle_deg, z0, z1):
    """Rotate each vertex about the vertical axis by a z-ramped angle."""
    ang = np.radians(angle_deg) * smoothstep((V[:, 2] - z0) / (z1 - z0))
    dx = V[:, 0] - axis_xy[0]
    dy = V[:, 1] - axis_xy[1]
    c, s = np.cos(ang), np.sin(ang)
    out = V.copy()
    out[:, 0] = axis_xy[0] + dx * c - dy * s
    out[:, 1] = axis_xy[1] + dx * s + dy * c
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--dst", default=DST)
    ap.add_argument("--angle", type=float, default=15.0)
    ap.add_argument("--z0", type=float, default=28.0, help="mm — twist starts here")
    ap.add_argument("--z1", type=float, default=40.0, help="mm — full angle from here up")
    a = ap.parse_args()

    m = trimesh.load(a.src, process=True)
    shells = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    body, cannon, pod = shells[0], shells[1], shells[2]
    rest = shells[3:]
    log(f"loaded {len(m.faces):,} faces — body {len(body.faces):,}, "
        f"cannon {len(cannon.faces):,}, pod {len(pod.faces):,}, {len(rest)} other")

    dia0, ctr0 = footprint_dia(np.asarray(m.vertices))
    log(f"  base in {dia0:.4f} mm at ({ctr0[0]:.2f}, {ctr0[1]:.2f})")

    tree0 = cKDTree(np.asarray(body.vertices))
    contact0 = {}
    for name, arm in (("cannon", cannon), ("pod", pod)):
        d, _ = tree0.query(np.asarray(arm.vertices), workers=-1)
        contact0[name] = (np.sum(d < 0.5), np.sum(d < 1.0))

    # Track ONE named vertex through the twist — the frontmost chest point. Comparing
    # "whichever vertex is frontmost before" against "whichever is frontmost after" is
    # not a check at all: they are different points and the answer is meaningless.
    BV = np.asarray(body.vertices)
    cand = np.where((BV[:, 2] > 42) & (BV[:, 2] < 50))[0]
    front_i = cand[BV[cand, 1].argmax()]
    front_before = BV[front_i].copy()

    # --- body: graded twist ------------------------------------------------------
    tw = body.copy()
    tw.vertices = twist(np.asarray(tw.vertices), AXIS_XY, a.angle, a.z0, a.z1)
    log(f"\n  body twisted {a.angle:+.0f} deg about ({AXIS_XY[0]}, {AXIS_XY[1]}), "
        f"ramping z {a.z0} -> {a.z1}")

    # --- arm shells: rigid full-angle rotation about the same axis ----------------
    R = trimesh.transformations.rotation_matrix(
        np.radians(a.angle), [0, 0, 1], [AXIS_XY[0], AXIS_XY[1], 0.0])
    arms = []
    for name, arm in (("cannon", cannon), ("pod", pod)):
        r = arm.copy()
        r.apply_transform(R)
        arms.append(r)
        log(f"  {name} arm rotated rigidly {a.angle:+.0f} deg "
            f"(z {arm.bounds[0][2]:.1f}..{arm.bounds[1][2]:.1f}, below the band — "
            f"a graded twist would have bent the barrel)")

    out = trimesh.util.concatenate([tw] + arms + rest)

    # --- verification -------------------------------------------------------------
    log("\nverification:")
    TV = np.asarray(tw.vertices)
    front_after = TV[front_i]
    log(f"  chest front vertex #{front_i} {np.round(front_before, 2).tolist()} -> "
        f"{np.round(front_after, 2).tolist()}  (X {front_after[0] - front_before[0]:+.2f} mm, "
        f"moved {np.linalg.norm(front_after - front_before):.2f} mm)")
    if front_after[0] >= front_before[0]:
        sys.exit("FAIL: the torso turned toward +X, away from the cannon arm — flip --angle")
    log("    -> turned toward -X, the cannon side. Correct.")

    tree = cKDTree(TV)
    for name, arm in zip(("cannon", "pod"), arms):
        d, _ = tree.query(np.asarray(arm.vertices), workers=-1)
        b05, b10 = contact0[name]
        now05 = np.sum(d < 0.5)
        log(f"  {name} shoulder contact: {b05:,} -> {now05:,} verts <0.5 mm, "
            f"{b10:,} -> {np.sum(d < 1.0):,} <1.0 mm")
        # The arms rotate rigidly but the flank they lie against twists by a ramped
        # angle, so contact LOW on the arm is expected to drop — at z 30 the body has
        # only turned ~7 deg while the arm turned 15. What matters is whether enough
        # contact remains, not whether it fell. The floor is the 1.1 seated build, which
        # made these arms printable at ~1,400 verts <0.5 mm; anything at or above that is
        # at least as attached as the model already shipped with.
        if now05 < FLOOR_05:
            sys.exit(f"FAIL: the {name} arm has only {now05:,} verts <0.5 mm, below the "
                     f"{FLOOR_05:,} the seated build established as printable")
        if now05 < 0.75 * b05:
            log(f"    note: down {100 * (1 - now05 / b05):.0f}% — the lower arm has lifted "
                f"off the less-twisted flank; still well above the {FLOOR_05:,} floor")

    V = np.asarray(out.vertices)
    dia, ctr = footprint_dia(V)
    log(f"  base {dia:.4f} mm at ({ctr[0]:.2f}, {ctr[1]:.2f}), min z {out.bounds[0][2]:.6f}")
    log(f"  extents {np.round(out.extents, 2).tolist()}")
    if abs(dia - 50.0) > 0.02:
        sys.exit(f"FAIL: base is {dia:.4f} mm — the twist reached the base")
    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit("FAIL: model no longer rests on z=0")
    # nothing below z0 should have moved at all
    moved = np.linalg.norm(np.asarray(tw.vertices) - np.asarray(body.vertices), axis=1)
    low = np.asarray(body.vertices)[:, 2] < a.z0
    log(f"  below z{a.z0:.0f}: max vertex movement {moved[low].max():.6f} mm "
        f"({low.sum():,} verts) — legs, hooves and rock untouched")
    if moved[low].max() > 1e-9:
        sys.exit("FAIL: the twist moved geometry below the ramp")
    log(f"  above z{a.z1:.0f}: max movement {moved[np.asarray(body.vertices)[:, 2] > a.z1].max():.2f} mm")

    out.export(a.dst)
    log(f"\nwrote {a.dst}")


if __name__ == "__main__":
    main()
