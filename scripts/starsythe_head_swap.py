#!/usr/bin/env python3
"""
StarSythe — mount the Coldstar Commander head + neck.

The StarSythe body shell has no head that can be identified from renders with enough
confidence to cut (see notes/StarSythe-notes.md), so instead of turning the existing one
this bolts on the Coldstar kit's head, which is a separate part with a real neck joint.

Source parts, from the Commander + Coldstar kit on Drive:
    Head_with_Antennas.stl   49.24 x 77.41 x 43.39 mm at 100%
    Neck.stl                 20.46 x 22.68 x 23.01 mm at 100%
Both are already Z-up / +Y-forward, the same frame as this project, so no reorientation.

SCALE. The kit prints at 32% (its own README) and the user's Commander is 87 mm tall at
that setting. Scaling by height for a 56.94 mm suit gives 0.32 * 56.94 / 87 = 20.9%.
The Coldstar notes also record that ~0.80 of the user's Commander is GW game scale, so a
GW-scale head off the same kit is 32% * 0.80 = 25.6%. Both are defensible; 20.9% makes
the head proportional to THIS model, 25.6% makes it the size GW would print. Which one
looks right is a look question — render both and let the user pick.

PLACEMENT IS THE USER'S JOB. The --at point below is a starting guess, not a considered
placement. The real deliverable is the head+neck exported as a separate part already in
the model's coordinate frame and at the chosen scale: open it alongside the model in
Blender, drag it where it belongs, and hand the transform back (SKILL 4).

Run:  python3 scripts/starsythe_head_swap.py
      python3 scripts/starsythe_head_swap.py --scale 0.256 --at -2.1,12,54 --yaw 20 --pitch 10
"""

import argparse
import os
import sys

import numpy as np
import trimesh
from scipy import ndimage
from scipy.optimize import minimize
from scipy.spatial import cKDTree

KIT = os.path.expanduser(
    "~/Library/CloudStorage/GoogleDrive-amauryft@gmail.com/My Drive/TAU ARMY/"
    "SLOW ASSEMBLY/Commander + Coldstar/files")
BODY = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_MIRRORED_BOTHARMS_50mmBASE.stl"
OUT_PART = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_HEADNECK_part.stl"
OUT_FULL = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_BOTHARMS_HEAD_50mmBASE.stl"

SLAB = 0.4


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
    ap.add_argument("--scale", type=float, default=0.209,
                    help="uniform scale of the kit parts (0.209 = proportional to this "
                         "model, 0.256 = GW game scale off the same kit)")
    ap.add_argument("--at", default="-2.09,12,54",
                    help="x,y,z in model mm — where the BOTTOM of the neck sits")
    ap.add_argument("--yaw", type=float, default=20.0,
                    help="deg, + turns the head toward the model's RIGHT (the pod arm)")
    ap.add_argument("--pitch", type=float, default=10.0, help="deg, + tips the face down")
    ap.add_argument("--head", default="antennas", choices=["antennas", "plain"])
    ap.add_argument("--antenna-seat", type=float, default=0.4,
                    help="mm each antenna shell is buried into the head after closing "
                         "its gap, so it fuses instead of printing as a loose stick")
    ap.add_argument("--sink", type=float, default=0.5,
                    help="mm the head sinks onto the neck dome so the two shells overlap "
                         "and fuse in the slicer instead of merely touching")
    ap.add_argument("--bury", type=float, default=1.0,
                    help="mm of the neck sunk into the torso so the shells fuse "
                         "(ignored when --seat is on)")
    ap.add_argument("--seat", action="store_true", default=True,
                    help="drop the assembly until the NECK IS INSIDE the torso and the "
                         "head's underside meets the hull (default on)")
    ap.add_argument("--no-seat", dest="seat", action="store_false")
    ap.add_argument("--overlap", type=float, default=0.0,
                    help="extra mm to sink past the plug/dome shoulder")
    ap.add_argument("--probe", type=float, default=3.0,
                    help="mm radius used to find the hull height under the mount point")
    a = ap.parse_args()

    at = np.array([float(t) for t in a.at.split(",")])
    head_file = "Head_with_Antennas.stl" if a.head == "antennas" else "Head.stl"

    head = trimesh.load(os.path.join(KIT, head_file), process=True)
    neck = trimesh.load(os.path.join(KIT, "Neck.stl"), process=True)
    log(f"head {head_file}: {len(head.faces):,} f, {np.round(head.extents, 2).tolist()} mm at 100%")
    log(f"neck Neck.stl    : {len(neck.faces):,} f, {np.round(neck.extents, 2).tolist()} mm at 100%")

    for part in (head, neck):
        part.apply_scale(a.scale)          # uniform — never per-axis
    log(f"\nscaled to {a.scale:.1%}: head {np.round(head.extents, 2).tolist()}, "
        f"neck {np.round(neck.extents, 2).tolist()} mm")

    # Stack the assembly on its own axis first: neck bottom at z=0, head sitting on the
    # neck's dome, both centred in X/Y on the neck's axis.
    neck.apply_translation(-neck.bounds[0])
    neck_axis = np.append((neck.bounds[0][:2] + neck.bounds[1][:2]) / 2.0, 0.0)
    neck.apply_translation([-neck_axis[0], -neck_axis[1], 0.0])
    neck_top = neck.bounds[1][2]

    # The neck is a plain cylindrical plug with a dome on top. The plug is what goes
    # inside the torso; the dome is the exposed ball the head sits on. Find the shoulder
    # between them from the radius profile rather than guessing a burial depth.
    NV = np.asarray(neck.vertices)
    rad = np.linalg.norm(NV[:, :2], axis=1)
    zs = np.arange(0, neck_top, neck_top / 60.0)
    prof = np.array([np.percentile(rad[(NV[:, 2] >= z) & (NV[:, 2] < z + neck_top / 60.0)], 95)
                     if np.any((NV[:, 2] >= z) & (NV[:, 2] < z + neck_top / 60.0)) else np.nan
                     for z in zs])
    cyl_r = np.nanmedian(prof[: len(prof) // 2])
    plug_top = zs[np.where(prof > 0.97 * cyl_r)[0][-1]]
    log(f"  neck: plug dia {2 * cyl_r:.2f} mm, plug top at {plug_top:.2f} of "
        f"{neck_top:.2f} mm -> {neck_top - plug_top:.2f} mm of dome stays proud")

    head_ctr = (head.bounds[0] + head.bounds[1]) / 2.0
    head.apply_translation([-head_ctr[0], -head_ctr[1],
                            -head.bounds[0][2] + neck_top - a.sink])
    log(f"  neck height {neck_top:.2f} mm, head sits on top -> assembly "
        f"{neck.extents[2] + head.extents[2]:.2f} mm tall")

    # Pose the head on its joint: yaw about Z, pitch about X, both through the neck top.
    R = trimesh.transformations.rotation_matrix
    joint = np.array([0.0, 0.0, neck_top])
    head.apply_transform(R(np.radians(-a.yaw), [0, 0, 1], joint))   # -Z yaw turns +Y toward +X
    head.apply_transform(R(np.radians(-a.pitch), [1, 0, 0], joint))  # -X pitch drops the face
    log(f"  head yaw {a.yaw:+.0f} deg (toward the model's right), pitch {a.pitch:+.0f} deg (face down)")

    model = trimesh.load(BODY, process=True)
    MV = np.asarray(model.vertices)

    # Build the occupancy grid up front — surface distance cannot tell inside from
    # outside, and the local hull maximum is often a spike (a barrel edge) that would
    # perch the whole assembly above the torso.
    P = 0.25
    vg = model.voxelized(pitch=P).fill(method="orthographic")
    G = np.asarray(vg.matrix)
    org = vg.transform[:3, 3]

    def plug_solid_fraction(x, y, base_z):
        """Fraction of the plug cylinder that lands in solid material."""
        pts = []
        for dz in np.arange(0.15, plug_top, 0.3):
            for rr in (0.0, cyl_r * 0.6, cyl_r * 0.95):
                for th in np.arange(0, 2 * np.pi, np.pi / 4):
                    pts.append((x + rr * np.cos(th), y + rr * np.sin(th), base_z + dz))
        pts = np.array(pts)
        ijk = np.floor((pts - org) / P).astype(int)
        ok = np.all((ijk >= 0) & (ijk < np.array(G.shape)), axis=1)
        solid = np.zeros(len(pts), bool)
        solid[ok] = G[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
        return solid.mean()

    if a.seat:
        near = MV[np.linalg.norm(MV[:, :2] - at[:2], axis=1) < a.probe]
        if len(near) == 0:
            sys.exit(f"FAIL: no hull within {a.probe} mm of ({at[0]}, {at[1]}) — "
                     "move --at over the torso")
        hull_z = near[:, 2].max()
        # Highest seating at which the plug is genuinely buried. Searching down from the
        # local hull top means a spike costs a millimetre, not the whole mount.
        target, frac = None, 0.0
        for cand in np.arange(hull_z - plug_top, hull_z - plug_top - 8.0, -0.25):
            f = plug_solid_fraction(at[0], at[1], cand)
            if f >= 0.95:
                target, frac = cand, f
                break
        if target is None:
            sys.exit(f"FAIL: no depth under ({at[0]}, {at[1]}) buries the plug — the hull "
                     "is a thin shell or a recess there. Pick another mount point.")
        log(f"\n  hull under ({at[0]:.1f}, {at[1]:.1f}) tops out at z {hull_z:.2f} mm")
        log(f"  seated: neck base z {target:.2f}, plug {target:.2f} .. {target + plug_top:.2f}, "
            f"{frac:.0%} of the plug in solid material, dome above from "
            f"{target + plug_top:.2f}")
        shift = np.array([at[0], at[1], target])
    else:
        shift = at - np.array([0, 0, a.bury])
    for part in (head, neck):
        part.apply_translation(shift)

    assembly = trimesh.util.concatenate([neck, head])
    # Drop the degenerate slivers the kit files carry, then check every shell actually
    # touches another one — the antennas are separate shells and a floating antenna
    # prints as a loose stick.
    shells = sorted(assembly.split(only_watertight=False), key=lambda c: -len(c.faces))
    keep = [c for c in shells if len(c.faces) > 100]
    dropped = len(shells) - len(keep)
    log(f"\n  assembly shells: {[len(c.faces) for c in keep]} ({dropped} slivers dropped)")

    # The kit's antennas are separate shells that only touch the head — under one 0.4 mm
    # extrusion width they print as loose sticks. Same fix as the original StarSythe arms
    # (notes: seating beats reinforcing): push each along its own gap-crossing axis until
    # it genuinely interpenetrates.
    trunk = trimesh.util.concatenate(keep[:2])          # head + neck
    ttree = cKDTree(np.asarray(trunk.vertices))
    for c in keep[2:]:
        cv = np.asarray(c.vertices)
        d, j = ttree.query(cv, workers=-1)
        near = d <= max(1.0, d.min() + 0.6)
        axis = (np.asarray(trunk.vertices)[j[near]] - cv[near]).mean(axis=0)
        n = np.linalg.norm(axis)
        if n < 1e-9:
            continue
        move = d.min() + a.antenna_seat
        c.apply_translation(axis / n * move)
        d2, _ = ttree.query(np.asarray(c.vertices), workers=-1)
        log(f"    seated a {len(c.faces):,}-face antenna: moved {move:.3f} mm along "
            f"{np.round(axis / n, 3).tolist()}, gap {d.min():.4f} -> {d2.min():.4f} mm")

    assembly = trimesh.util.concatenate(keep)
    # Min vertex-to-vertex distance cannot tell "just touching" from "buried" — once two
    # shells interpenetrate it stays small and stops changing. Probe occupancy instead.
    for i, c in enumerate(keep):
        others = trimesh.util.concatenate([o for j, o in enumerate(keep) if j != i])
        ovg = others.voxelized(pitch=0.1).fill(method="orthographic")
        OG = np.asarray(ovg.matrix)
        oorg = ovg.transform[:3, 3]
        cv = np.asarray(c.vertices)
        ijk = np.floor((cv - oorg) / 0.1).astype(int)
        ok = np.all((ijk >= 0) & (ijk < np.array(OG.shape)), axis=1)
        ins = np.zeros(len(cv), bool)
        ins[ok] = OG[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
        flag = "" if ins.sum() > 20 else "   <-- FLOATING, would print loose"
        log(f"    shell {i} ({len(c.faces):>6,} f): {ins.sum():,} verts inside the other "
            f"shells ({100 * ins.mean():.1f}%){flag}")
    assembly.export(OUT_PART)
    log(f"\nwrote {OUT_PART}")
    log(f"  assembly bounds {np.round(assembly.bounds[0], 2).tolist()} .. "
        f"{np.round(assembly.bounds[1], 2).tolist()}")

    # Verify against the same grid: how deep is the plug actually sitting?
    depth = ndimage.distance_transform_edt(G, sampling=P)
    nv = np.asarray(neck.vertices)
    ijk = np.floor((nv - org) / P).astype(int)
    ok = np.all((ijk >= 0) & (ijk < np.array(G.shape)), axis=1)
    dd = np.zeros(len(nv))
    dd[ok] = depth[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
    inside = dd > 0
    log(f"\n  neck inside the torso: {inside.sum():,}/{len(nv):,} verts "
        f"({100 * inside.mean():.0f}%), max depth {dd.max():.2f} mm")
    tree = cKDTree(MV)
    d, _ = tree.query(nv, workers=-1)
    log(f"  neck-to-hull min gap {d.min():.3f} mm, {np.sum(d < 0.5):,} verts <0.5 mm")
    if inside.mean() < 0.5:
        log("  WARNING: less than half the neck is inside the hull — lower --at z, or "
            "move --at over solid torso rather than a recess.")

    out = trimesh.util.concatenate([model, assembly])
    V = np.asarray(out.vertices)
    dia, ctr = footprint_dia(V)
    log(f"\ncombined {len(out.faces):,} faces  extents {np.round(out.extents, 2).tolist()}")
    log(f"  base {dia:.4f} mm, min z {out.bounds[0][2]:.6f}, height "
        f"{model.extents[2]:.2f} -> {out.extents[2]:.2f} mm")
    if abs(dia - 50.0) > 0.02:
        sys.exit(f"FAIL: base is {dia:.4f} mm, not 50 mm")
    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit(f"FAIL: result does not rest on z=0")
    out.export(OUT_FULL)
    log(f"wrote {OUT_FULL}")


if __name__ == "__main__":
    main()
