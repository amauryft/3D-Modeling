#!/usr/bin/env python3
"""
StarSythe — strictly-hidden reinforcement of the two detached arm shells.

Measured first (SKILL §5). Unlike the Coldstar Commander, this model DOES need it:

    erosion 0.4mm (neck >= 0.8mm) -> 3 frags, top3 [271903, 22694, 2]
    erosion 0.8mm (neck >= 1.6mm) -> 4 frags, top3 [199780, 16549, 15630]

The mesh is 3 real shells and the two outer ones never touch the body — nearest
approach 0.4958 mm (arm 1, right weapon) and 0.3765 mm (arm 2, left). Both are below
one 0.4 mm extrusion width, so the slicer will not fuse them.

Method — SKILL §5 hidden-bead recipe, adapted for a genuine air gap:

  G      = orthographic voxel fill of the whole mesh @ PITCH
  CLOSED = binary_closing(G, CLOSE_IT)   bridges the measured crevice so it reads solid
  SAFE   = binary_erosion(CLOSED, ERODE_IT)
                                         everything here is >= ERODE_IT*PITCH inside the
                                         closed envelope — deep in the crevice, never
                                         within reach of an exposed surface

ERODE_IT*PITCH is held at 0.5 mm, the same hidden margin the Commander build used
(erosion of 1 voxel @ 0.5 mm pitch), but at a finer pitch so small beads can be
resolved and placed densely.

Two primitives are fitted at every seat, largest-first:

  peg  — a capped cylinder on the *local* gap-crossing axis (arm point -> its nearest
         body point). Most of its length is buried inside solid material on both sides,
         so it bites far harder than a sphere sitting in the gap. Tried first.
  bead — an icosphere, the SKILL's original primitive, as the fallback where no peg fits.

A primitive is kept only if every sampled point on its surface tests inside SAFE.

The closing is only ever a *placement mask*; it is never applied to the geometry, so
the standing rule against global morphological closing (it fills panel lines and
destroys surface detail) is not in play — not one original triangle is touched.

Primitives are added as separate shells. Overlapping shells fuse in the slicer, and
boolean union fails on these open-shell kits (project standing rule).
"""

import os
import sys
import time

import numpy as np
import trimesh
from scipy import ndimage
from scipy.spatial import cKDTree

SRC = ("/Users/amauryfontenele/Library/CloudStorage/GoogleDrive-amauryft@gmail.com/"
       "My Drive/TAU ARMY/StarSythe/StarSythe Rexport.stl")
DST = "/Users/amauryfontenele/3D Modeling/TaU/starsythe/StarSythe_REINFORCED.stl"

PITCH = 0.25
CLOSE_IT = 2          # closes gaps up to 2*2*0.25 = 1.0 mm (measured max 0.50 mm)
ERODE_IT = 2          # hidden margin = 0.50 mm, same as the Commander build
CONTACT = 1.6         # mm — arm verts this close to the body define the contact zone
DECIMATE = 0.5        # mm — seat grid spacing

PEG_R = [1.10, 0.90, 0.75, 0.60, 0.50, 0.40]
PEG_L = [5.0, 4.0, 3.2, 2.4, 1.8, 1.2]
BEAD_R = [1.10, 0.90, 0.75, 0.60, 0.50, 0.40, 0.35]

N_THETA, N_AXIAL = 10, 7
DIRS = np.asarray(trimesh.creation.icosphere(subdivisions=1, radius=1.0).vertices)  # 42


def log(*a):
    print(*a, flush=True)


def grid_decimate(pts, cell):
    keys = np.floor(pts / cell).astype(np.int64)
    _, idx = np.unique(keys, axis=0, return_index=True)
    return np.sort(idx)


def inside(mask, pts, origin, pitch):
    ijk = np.floor((pts - origin) / pitch).astype(np.int64)
    ok = np.all((ijk >= 0) & (ijk < np.array(mask.shape)), axis=1)
    out = np.zeros(len(pts), dtype=bool)
    sel = ijk[ok]
    out[ok] = mask[sel[:, 0], sel[:, 1], sel[:, 2]]
    return out


def peg_points(centre, axis, r, L):
    """Barrel + end-cap sample points of a capped cylinder."""
    tmp = np.array([1.0, 0.0, 0.0])
    if abs(np.dot(tmp, axis)) > 0.9:
        tmp = np.array([0.0, 1.0, 0.0])
    u = np.cross(axis, tmp); u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    th = np.linspace(0, 2 * np.pi, N_THETA, endpoint=False)
    ring = np.outer(np.cos(th), u) + np.outer(np.sin(th), v)
    pts = [centre + axis * t + ring * r for t in np.linspace(-L / 2, L / 2, N_AXIAL)]
    for t in (-L / 2, L / 2):
        for f in (0.0, 0.55, 1.0):
            pts.append(centre + axis * t + ring * (r * f))
    return np.vstack(pts)


def main():
    t0 = time.time()
    m = trimesh.load(SRC, process=True)
    bbox_before = m.bounds.copy()
    log(f"loaded {len(m.faces):,} faces  bounds {np.round(m.bounds[0],3)} .. {np.round(m.bounds[1],3)}")

    comps = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    body = comps[0]
    arms = [c for c in comps[1:] if len(c.faces) > 1000]
    log(f"  {len(comps)} shells -> body {len(body.faces):,} f, arms {[len(a.faces) for a in arms]}")
    if len(arms) != 2:
        sys.exit(f"FAIL: expected 2 detached arm shells, found {len(arms)}")

    t = time.time()
    vg = m.voxelized(pitch=PITCH).fill(method="orthographic")
    G = np.asarray(vg.matrix)
    origin = vg.transform[:3, 3]
    log(f"\nvoxelized @{PITCH} mm in {time.time()-t:.0f}s  grid {G.shape}  filled {G.sum():,}")
    CLOSED = ndimage.binary_closing(G, iterations=CLOSE_IT)
    SAFE = ndimage.binary_erosion(CLOSED, iterations=ERODE_IT)
    log(f"  SAFE {SAFE.sum():,} voxels — primitives stay >= {ERODE_IT*PITCH:.2f} mm inside")

    body_v = np.asarray(body.vertices)
    tree = cKDTree(body_v)
    prims, report = [], []

    for ai, arm in enumerate(arms, 1):
        av = np.asarray(arm.vertices)
        d, j = tree.query(av)
        near = d <= CONTACT
        a_pts, b_pts = av[near], body_v[j[near]]
        mids = (a_pts + b_pts) / 2.0
        keep = grid_decimate(mids, DECIMATE)
        log(f"\narm {ai}: {len(arm.faces):,} f  min gap {d.min():.4f} mm  "
            f"contact verts {near.sum():,} -> {len(keep):,} seats @ {DECIMATE} mm")

        n_peg = n_bead = 0
        peg_r, bead_r = [], []
        for k in keep:
            c = mids[k]
            ax = b_pts[k] - a_pts[k]
            n = np.linalg.norm(ax)
            if n < 1e-9:
                continue
            ax = ax / n

            fitted = None
            for r in PEG_R:                                  # peg first — it bites harder
                for L in PEG_L:
                    if L <= 2 * r:
                        continue
                    if inside(SAFE, peg_points(c, ax, r, L), origin, PITCH).all():
                        fitted = ("peg", r, L)
                        break
                if fitted:
                    break
            if fitted is None:                               # fall back to a bead
                for r in BEAD_R:
                    if inside(SAFE, c + DIRS * r, origin, PITCH).all():
                        fitted = ("bead", r, None)
                        break
            if fitted is None:
                continue

            kind, r, L = fitted
            if kind == "peg":
                p = trimesh.creation.cylinder(radius=r, height=L, sections=12)
                p.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], ax))
                p.apply_translation(c)
                n_peg += 1; peg_r.append(r)
            else:
                p = trimesh.creation.icosphere(subdivisions=0, radius=float(r))
                p.apply_translation(c)
                n_bead += 1; bead_r.append(r)
            prims.append(p)

        log(f"   pegs {n_peg}"
            + (f" (r {min(peg_r):.2f}-{max(peg_r):.2f})" if peg_r else "")
            + f", beads {n_bead}"
            + (f" (r {min(bead_r):.2f}-{max(bead_r):.2f})" if bead_r else ""))
        if n_peg + n_bead == 0:
            sys.exit(f"FAIL: arm {ai} — nothing fits inside SAFE")
        report.append((ai, float(d.min()), n_peg, n_bead))

    add = trimesh.util.concatenate(prims)
    log(f"\ntotal primitives {len(prims):,}  ({len(add.faces):,} faces, {add.volume/1000:.4f} cm^3)")

    out = trimesh.util.concatenate([m, add])

    log("\nverification")
    delta = np.abs(out.bounds - bbox_before).max()
    log(f"  bbox delta: {delta:.6f} mm  (must be 0.000000)")
    if delta > 1e-6:
        sys.exit(f"FAIL: bounding box moved {delta} mm — reinforcement is not hidden")
    log(f"  faces {len(m.faces):,} -> {len(out.faces):,} (+{len(out.faces)-len(m.faces):,})")

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    out.export(DST)
    log(f"  wrote {DST}")

    log("\nper-arm summary")
    for ai, gap, npg, nbd in report:
        log(f"   arm {ai}: gap {gap:.3f} mm -> {npg} pegs + {nbd} beads")
    log(f"\ntotal {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
