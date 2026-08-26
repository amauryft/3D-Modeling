#!/usr/bin/env python3
"""
Stealth Suit — rescale to a legal 32 mm base and weld the 15 shells into one solid.

The cleaned model is 15 separate closed shells that merely overlap (see
`scripts/shell_map.py`). That slices fine, but the user asked for a genuine weld.

**Boolean union is not available here even now.** The standing rule says it fails on
these kits because the parts are open shells; after `ghostkeel_repair.py` they are all
closed, so it was worth retrying — and manifold3d still rejects it with "Not all meshes
are volumes!", because four shells (torso, pelvis, both upper arms) carry
multiplicity-4 folds where a surface touches itself. A fold is not a hole, but it is
not a manifold volume either. So: voxel remesh, the documented path.

Pipeline:

  1. transform  base centre -> XY origin, min z -> 0, uniform 0.5x
  2. occupancy  voxel-fill each shell at PITCH onto one shared lattice, OR them
  3. fill       binary_fill_holes — the orthographic fill leaves ~280 sealed air
                pockets between overlapping parts (3.5 mm3 total). Harmless to print,
                but they come out of marching cubes as 280 inverted inner surfaces.
  4. surface    marching cubes at level 0.5, then apply the lattice transform by hand
                (marching-cubes output is in voxel-index units — the classic trap)
  5. winding    invert; marching cubes hands back inward-facing normals here
  6. smooth     Taubin, the Pathfinder recipe, to take the stairstep off
  7. fit        one uniform scale so the base measures exactly 32.000 mm. Level 0.5
                puts the surface half a voxel outside the filled cells, so the raw
                remesh is ~0.1 mm oversize in every direction.
  8. seat       base centre back to XY origin, min z back to 0

Run:  python3 scripts/stealthsuit_rescale_weld.py IN.stl -o OUT.stl
"""

import argparse

import numpy as np
import trimesh
from scipy import ndimage
from skimage import measure as skmeasure

PITCH = 0.10          # mm, at the FINAL size — 2x finer than the A2L's 0.2 mm nozzle
SCALE = 0.5
BASE_D = 32.0         # mm, Citadel round the XV25 kit ships with
TAUBIN = dict(lamb=0.5, nu=0.53, iterations=12)


def log(*a):
    print(*a, flush=True)


def shells(mesh):
    cc = trimesh.graph.connected_components(mesh.face_adjacency,
                                            nodes=np.arange(len(mesh.faces)))
    cc = sorted(cc, key=len, reverse=True)
    return [mesh.submesh([f], append=True, repair=False) for f in cc]


def base_diameter(mesh, zlo=0.6, zhi=2.6):
    """XY extent of the base slab, sampled clear of the smoothed chamfer at its rim.

    The base is a 3.5 mm puck at this scale; Taubin rounds its top and bottom edges by
    a couple of tenths, so measure the straight part in the middle.
    """
    V = np.asarray(mesh.vertices)
    slab = V[(V[:, 2] > zlo) & (V[:, 2] < zhi)]
    return float(max(np.ptp(slab[:, 0]), np.ptp(slab[:, 1]))), slab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--pitch", type=float, default=PITCH)
    ap.add_argument("--scale", type=float, default=SCALE)
    a = ap.parse_args()
    run(a.src, a.out, a.pitch, a.scale)


def run(src, out, pitch=PITCH, scale=SCALE):
    """Callable entry point, so a batch driver can import this instead of shelling out."""
    a = argparse.Namespace(src=src, out=out, pitch=pitch, scale=scale)
    _run(a)


def _run(a):
    m = trimesh.load(a.src, process=True)
    parts = shells(m)
    log(f"in : {len(m.faces):,} faces in {len(parts)} shells, "
        f"extents {np.round(m.extents, 3).tolist()}")

    # --- 1. transform ----------------------------------------------------
    base = min(parts, key=lambda p: len(p.faces))     # the 124-face puck
    bc = base.centroid[:2]
    T = np.eye(4)
    T[:3, :3] *= a.scale
    T[:3, 3] = -a.scale * np.array([bc[0], bc[1], m.bounds[0, 2]])
    parts = [p.copy() for p in parts]
    for p in parts:
        p.apply_transform(T)
    tgt = trimesh.util.concatenate(parts)
    log(f"  scaled {a.scale}x -> extents {np.round(tgt.extents, 4).tolist()}, "
        f"base centred on origin, min z {tgt.bounds[0, 2]:.4f}")

    # --- 2-3. occupancy --------------------------------------------------
    P = a.pitch
    lo = tgt.bounds[0] - 2 * P
    dims = tuple(np.ceil((tgt.bounds[1] + 2 * P - lo) / P).astype(int) + 1)
    U = np.zeros(dims, bool)
    for p in parts:
        vg = p.voxelized(pitch=P).fill(method="orthographic")
        idx = np.rint((vg.points - lo) / P).astype(int)
        ok = np.all((idx >= 0) & (idx < np.array(dims)), axis=1)
        i = idx[ok]
        U[i[:, 0], i[:, 1], i[:, 2]] = True
    before = int(U.sum())
    U = ndimage.binary_fill_holes(U)
    log(f"  lattice {dims} @ {P} mm: {before:,} cells, "
        f"+{U.sum()-before:,} sealed pockets filled "
        f"({(U.sum()-before)*P**3:.2f} mm3)")

    # --- 4-5. surface ----------------------------------------------------
    verts, faces, _, _ = skmeasure.marching_cubes(np.pad(U, 1).astype(np.float32),
                                                  level=0.5)
    verts = (verts - 1.0) * P + lo          # index units -> mm. Do not forget this.
    w = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    if w.volume < 0:
        w.invert()
    log(f"  marching cubes -> {len(w.faces):,} faces, watertight {w.is_watertight}, "
        f"bodies {w.body_count}, {w.volume/1000:.3f} cm3")
    assert w.is_watertight and w.body_count == 1, "weld must be one watertight body"

    # --- 6. smooth -------------------------------------------------------
    v0 = w.volume
    trimesh.smoothing.filter_taubin(w, **TAUBIN)
    log(f"  Taubin {TAUBIN['iterations']} it: volume {v0/1000:.3f} -> "
        f"{w.volume/1000:.3f} cm3 ({100*(w.volume-v0)/v0:+.2f} %), "
        f"extents {np.round(w.extents, 4).tolist()}")

    # --- 7-8. fit the base and seat --------------------------------------
    d, _ = base_diameter(w)
    k = BASE_D / d
    log(f"  base measures {d:.4f} mm -> uniform x{k:.6f} to hit {BASE_D:.3f}")
    w.apply_scale(k)
    d2, slab = base_diameter(w)
    w.apply_translation([-(slab[:, 0].max() + slab[:, 0].min()) / 2,
                         -(slab[:, 1].max() + slab[:, 1].min()) / 2,
                         -w.bounds[0, 2]])
    d3, _ = base_diameter(w)

    log(f"\nout: {len(w.faces):,} faces, watertight {w.is_watertight}, "
        f"bodies {w.body_count}, volume {w.volume/1000:.3f} cm3")
    log(f"  extents {np.round(w.extents, 4).tolist()}  min z {w.bounds[0,2]:.6f}")
    log(f"  base {d3:.4f} mm  (target {BASE_D:.3f}, delta {d3-BASE_D:+.4f})")
    w.export(a.out)
    log(f"wrote {a.out}")


if __name__ == "__main__":
    main()
