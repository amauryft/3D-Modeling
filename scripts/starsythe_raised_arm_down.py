#!/usr/bin/env python3
"""
StarSythe — drop the raised arm that is welded into the body shell.

This is the arm the user circled: model's RIGHT (+X), raised, barrel sweeping up and aft.
It is NOT one of the two detached shells — the 309k-face shell is the cannon and the
186k-face one is a tank on the model's back, not an arm. This one is part of the body.

Isolating it, by flood-filling the occupancy grid above a cut plane and seeding inside the
arm at (17.6, -10.7, 50):

    cut z 45.50  ->  one component, x -22.2..23.0   still fused to the torso
    cut z 46.00  ->  two components, arm = 798 mm3, x 4.5..23.0, y -22.0..7.8   isolated

So z 46.0 is where it comes free. Everything in that component (dilated 0.5 mm) above the
plane is the arm.

Rotating a cut-out piece opens the seam: the rim turns with the arm while the torso's rim
stays put, so the two no longer meet. A collar is therefore built as the convex hull of
the two rims — the arm's rim after rotation, and the body's rim where it was — which
bridges them exactly and reads as a shoulder sleeve. Separate overlapping shell, never a
boolean union (standing rule).

Run:  python3 scripts/starsythe_raised_arm_down.py --down 30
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

SRC = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_ARMDOWN25_50mmBASE.stl"
DST = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_RAISEDARM_DOWN_50mmBASE.stl"

PITCH = 0.25
SLAB = 0.4
ZCUT = 46.0
SEED = (17.6, -10.7, 50.0)


def log(*a):
    print(*a, flush=True)


def footprint_dia(V):
    low = V[V[:, 2] < SLAB]
    c0 = low[:, :2].mean(axis=0)
    r = minimize(lambda c: np.max(np.linalg.norm(low[:, :2] - c, axis=1)), c0,
                 method="Nelder-Mead")
    return 2 * r.fun, r.x


def boundary_loops(mesh, zlo=None, zhi=None, near=None, radius=None):
    """Open boundary edge loops, filtered by a z band or by distance from a point.

    The arm's rim moves when the arm rotates, so a fixed z band misses it — filter that
    one by distance from the pivot instead.
    """
    cnt = collections.Counter(map(tuple, mesh.edges_sorted.reshape(-1, 2)))
    bd = np.array([k for k, v in cnt.items() if v == 1])
    if len(bd) == 0:
        return []
    idx = np.unique(bd)
    remap = {v: i for i, v in enumerate(idx)}
    rows = np.array([remap[x] for x in bd[:, 0]])
    cols = np.array([remap[x] for x in bd[:, 1]])
    g = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(idx), len(idx)))
    n, lab = connected_components(g, directed=False)
    V = np.asarray(mesh.vertices)
    out = []
    for k in range(n):
        pts = V[idx[lab == k]]
        if len(pts) < 12:
            continue
        c = pts.mean(axis=0)
        if near is not None:
            if np.linalg.norm(c - near) <= radius:
                out.append(pts)
        elif zlo <= c[2] <= zhi:
            out.append(pts)
    return out


def rim_plug(L, depth, along):
    """Lid following the rim contour, extruded along `along` — closes an open cut face."""
    ctr = L.mean(axis=0)
    u, sv, vt = np.linalg.svd(L - ctr)
    e1, e2 = vt[0], vt[1]
    ang = np.arctan2((L - ctr) @ e2, (L - ctr) @ e1)
    ring = L[np.argsort(ang)]
    n = len(ring)
    off = np.asarray(along) * depth
    verts = np.vstack([ring, ring - off, ctr, ctr - off])
    tc, bc = 2 * n, 2 * n + 1
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [[tc, i, j], [bc, n + j, n + i], [i, n + i, n + j], [i, n + j, j]]
    m = trimesh.Trimesh(vertices=verts, faces=np.array(faces), process=True)
    trimesh.repair.fix_normals(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--dst", default=DST)
    ap.add_argument("--down", type=float, default=30.0, help="deg to lower the free end")
    ap.add_argument("--zcut", type=float, default=ZCUT)
    ap.add_argument("--rim", type=float, default=1.5,
                    help="mm band above the cut counted as the joint rim")
    ap.add_argument("--insert", type=float, default=2.5,
                    help="mm the rotated arm is pushed back along its own axis into the "
                         "shoulder, so the open cut mouth ends up inside the torso")
    ap.add_argument("--stub-cap", action="store_true", default=True,
                    help="plug the flat top of the torso stub left by the cut (default on)")
    ap.add_argument("--no-stub-cap", dest="stub_cap", action="store_false")
    ap.add_argument("--caps", action="store_true",
                    help="cap the cut rims. OFF by default: the main rim is an 805-point "
                         "boundary that is not a simple ring, and fan-triangulating it "
                         "produced flat sheets that stuck out at the back of the model. "
                         "Burying the cut with --insert is the better fix.")
    ap.add_argument("--depth", type=float, default=6.0,
                    help="mm the pivot sits INSIDE the shoulder, along the arm axis. A "
                         "pivot on the cut rim swings the rim out of the torso and opens "
                         "the seam; a pivot buried in the shoulder keeps it inside, the "
                         "way a ball joint does.")
    a = ap.parse_args()

    m = trimesh.load(a.src, process=True)
    shells = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    body, others = shells[0], shells[1:]
    log(f"loaded {len(m.faces):,} faces — body {len(body.faces):,}, {len(others)} shells")
    dia0, _ = footprint_dia(np.asarray(m.vertices))

    vg = body.voxelized(pitch=PITCH).fill(method="orthographic")
    G = np.asarray(vg.matrix)
    org = vg.transform[:3, 3]
    above = G.copy()
    above[:, :, : int(round((a.zcut - org[2]) / PITCH))] = False
    lab, n = ndimage.label(above)
    seed = tuple(int(round((SEED[i] - org[i]) / PITCH)) for i in range(3))
    aid = lab[seed]
    if aid == 0:
        sys.exit("FAIL: the seed is not inside solid geometry")
    region = ndimage.binary_dilation(lab == aid, iterations=2)
    log(f"  arm component isolated at z {a.zcut}: {(lab == aid).sum() * PITCH ** 3:.0f} mm³, "
        f"{n} components above the plane")

    C = body.triangles_center
    ijk = np.floor((C - org) / PITCH).astype(int)
    ok = np.all((ijk >= 0) & (ijk < np.array(G.shape)), axis=1)
    sel = np.zeros(len(C), bool)
    sel[ok] = region[ijk[ok, 0], ijk[ok, 1], ijk[ok, 2]]
    sel &= C[:, 2] > a.zcut
    log(f"  arm faces: {sel.sum():,} of {len(C):,}")

    arm = trimesh.Trimesh(vertices=body.vertices.copy(), faces=body.faces[sel], process=True)
    arm.remove_unreferenced_vertices()
    rest = trimesh.Trimesh(vertices=body.vertices.copy(), faces=body.faces[~sel], process=True)
    rest.remove_unreferenced_vertices()

    AV = np.asarray(arm.vertices)
    rim_arm = AV[AV[:, 2] < a.zcut + a.rim]
    if len(rim_arm) < 20:
        sys.exit("FAIL: no rim found at the cut")
    rim_c = rim_arm.mean(axis=0)
    tip0 = AV[np.argsort(np.linalg.norm(AV - rim_c, axis=1))[-500:]].mean(axis=0)
    u = (tip0 - rim_c) / np.linalg.norm(tip0 - rim_c)
    piv = rim_c - u * a.depth          # bury the pivot in the shoulder
    tip = AV[np.argsort(np.linalg.norm(AV - piv, axis=1))[-500:]].mean(axis=0)
    log(f"\n  cut rim centroid {np.round(rim_c, 2).tolist()}, pivot buried {a.depth} mm "
        f"along the arm axis at {np.round(piv, 2).tolist()}")
    log(f"  pivot {np.round(piv, 2).tolist()}, "
        f"free end {np.round(tip, 2).tolist()}, reach {np.linalg.norm(tip - piv):.1f} mm")
    log(f"  arm currently {np.degrees(np.arccos(np.dot(u, [0, 0, 1.0]))):.1f}° from straight UP")

    axis = np.cross([0, 0, 1.0], u)
    axis /= np.linalg.norm(axis)
    R = trimesh.transformations.rotation_matrix
    best = None
    for s in (+1.0, -1.0):
        cand = arm.copy()
        cand.apply_transform(R(np.radians(s * a.down), axis, piv))
        cv = np.asarray(cand.vertices)
        t = cv[np.argsort(np.linalg.norm(cv - piv, axis=1))[-500:]].mean(axis=0)
        if best is None or t[2] < best[0]:
            best = (t[2], cand, s * a.down, t)
    _, arm_r, used, tip_new = best
    log(f"  rotated {used:+.0f}° about {np.round(axis, 3).tolist()} -> free end "
        f"{np.round(tip_new, 2).tolist()}  (z {tip[2]:.1f} -> {tip_new[2]:.1f}, "
        f"dropped {tip[2] - tip_new[2]:.1f} mm)")

    # No collar bridging the two rims — a convex hull of them rendered as a 919 mm3 flat
    # sail across the shoulder. With the pivot buried in the shoulder the arm stays
    # engaged on its own. What DOES need fixing is that both cut faces are open: these
    # are hollow shells, so the cut looks straight into the interior. Cap each rim with a
    # contour-following plug, pushed along the arm axis so it sits inside the joint.
    if a.insert:
        arm_r.apply_translation(-u * a.insert)
        log(f"  pushed the arm {a.insert} mm back along its axis into the shoulder")
    plugs = []
    if a.stub_cap:
        # Cap ONLY the torso stub's flat top, and with a convex hull rather than a fan.
        # At this cut the stub cross-section is a simple ~115 mm2 ring, so its hull is a
        # small prism that plugs it. The fan was only a disaster on the 805-point rim at
        # z 46, which is not a simple ring and got triangulated into flat sails.
        loops = boundary_loops(rest, zlo=a.zcut - 3.0, zhi=a.zcut + 6.0)
        if loops:
            L = max(loops, key=len)
            pts = np.vstack([L, L - np.array([0, 0, 1.5])])
            cap = trimesh.points.PointCloud(pts).convex_hull
            plugs.append(cap)
            log(f"  stub cap: hull of {len(L)} rim pts -> {len(cap.faces):,} f, "
                f"{cap.volume:.1f} mm3 at {np.round(L.mean(axis=0), 1).tolist()}")
    if a.caps:
        jobs = ((rest, "torso", u, dict(zlo=a.zcut - 3.0, zhi=a.zcut + 6.0)),
                (arm_r, "arm", -u, dict(near=piv, radius=16.0)))
        for m_, lab_, along, filt in jobs:
            for L in boundary_loops(m_, **filt):
                pl = rim_plug(L, 1.2, along)
                plugs.append(pl)
                log(f"  capped {lab_} rim: {len(L)} pts at "
                    f"{np.round(L.mean(axis=0), 1).tolist()} -> {len(pl.faces):,} f, "
                    f"{pl.volume:.1f} mm3")
    out = trimesh.util.concatenate([rest, arm_r] + plugs + others)

    log("\nverification:")
    V = np.asarray(out.vertices)
    dia, ctr = footprint_dia(V)
    log(f"  base {dia:.4f} mm (was {dia0:.4f}), min z {out.bounds[0][2]:.6f}, "
        f"extents {np.round(out.extents, 2).tolist()}")
    if abs(dia - 50.0) > 0.05:
        sys.exit(f"FAIL: base is {dia:.4f} mm")
    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit("FAIL: model no longer rests on z=0")

    # is the arm still attached? probe the collar+rest occupancy
    trunk = rest
    tvg = trunk.voxelized(pitch=0.2).fill(method="orthographic")
    TG = np.asarray(tvg.matrix)
    torg = tvg.transform[:3, 3]
    av = np.asarray(arm_r.vertices)
    aijk = np.floor((av - torg) / 0.2).astype(int)
    aok = np.all((aijk >= 0) & (aijk < np.array(TG.shape)), axis=1)
    ins = np.zeros(len(av), bool)
    ins[aok] = TG[aijk[aok, 0], aijk[aok, 1], aijk[aok, 2]]
    log(f"  arm verts inside the torso: {ins.sum():,} of {len(av):,} "
        f"({100 * ins.mean():.1f}%)")
    if ins.sum() < 200:
        sys.exit("FAIL: the arm is not attached — increase --depth so the rim stays buried")

    out.export(a.dst)
    log(f"\nwrote {a.dst}  ({len(out.faces):,} faces)")


if __name__ == "__main__":
    main()
