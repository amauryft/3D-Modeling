#!/usr/bin/env python3
"""
Print-readiness check for the Ghostkeel (XV95), and any single-file assembled kit.

Same philosophy as scripts/starsythe_print_check.py: "watertight" is not the top
question — these kits are open shells by construction and slice fine. What breaks a
print is a shell attached to nothing, a neck thinner than the nozzle, or a hole big
enough that the slicer's own healing invents the wrong lid.

Differences from the StarSythe version:
  * base is a 105 x 70 mm oval (Ghostkeel), not a 50 mm round
  * hole census: boundary loops grouped by size, so we can tell "sliver crack" from
    "genuine opening that needs a lid"
  * per-shell report includes open-edge count, so cleanup can be targeted

Run:  python3 scripts/ghostkeel_print_check.py FILE [FILE ...] [--deep]
"""

import argparse
import collections

import numpy as np
import trimesh
from scipy import ndimage

SLAB = 1.0
PITCH = 0.25
NECKS = [0.8, 1.6, 2.4]
NOZZLE = 0.2          # Bambu A2L, 0.2 mm nozzle (CLAUDE.md). Was 0.4 until
                      # 2026-08-25, which judged every wall twice as harshly
                      # as reality. Override with --nozzle.
ATT_PITCH = 0.25
MIN_OVERLAP = 0.05     # mm3 of shared material; below this a shell prints loose
BASE = (105.0, 70.0)          # default: Ghostkeel 105 x 70 mm oval; override with --base


def log(*a):
    print(*a, flush=True)


def is_junk(c):
    """Zero-volume garbage, as opposed to a small but real part.

    Do NOT classify by face count. On the Ghostkeel there are genuine 12- and 82-face
    sub-parts (vents, thruster nozzles, ~475 mm2 of surface) that a "<=100 faces =
    sliver" rule would have thrown away. Thickness and enclosed volume separate the two
    cleanly here: the junk tops out at 0.0002 mm3 of hull volume, the smallest real
    shell holds 1.9 mm3 — three orders of magnitude of daylight between them.
    """
    if np.sort(c.extents)[0] < 0.05:
        return True
    try:
        return c.convex_hull.volume < 0.01
    except Exception:
        return True


def boundary_loops(mesh):
    """Return the boundary edge loops as lists of vertex indices (order not guaranteed
    to be a clean cycle on non-manifold junctions, which is why we report sizes only)."""
    cnt = collections.Counter(map(tuple, mesh.edges_sorted.reshape(-1, 2)))
    edges = [e for e, v in cnt.items() if v == 1]
    if not edges:
        return []
    adj = collections.defaultdict(list)
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    seen = set()
    loops = []
    for start in adj:
        if start in seen:
            continue
        stack, comp = [start], []
        seen.add(start)
        while stack:
            v = stack.pop()
            comp.append(v)
            for w in adj[v]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        loops.append(comp)
    return loops


def check(path, deep):
    m = trimesh.load(path, process=True)
    V = np.asarray(m.vertices)
    log(f"\n=== {path.split('/')[-1]} ===")
    log(f"  {len(m.faces):,} faces / {len(m.vertices):,} verts, "
        f"extents {np.round(m.extents, 3).tolist()} mm")

    # --- base -------------------------------------------------------------
    low = V[V[:, 2] < SLAB]
    if len(low):
        bx = low[:, 0].max() - low[:, 0].min()
        by = low[:, 1].max() - low[:, 1].min()
        ok = abs(bx - BASE[0]) <= 0.5 and abs(by - BASE[1]) <= 0.5
        log(f"  base footprint {bx:.2f} x {by:.2f} mm  "
            f"{f'OK — {BASE[0]:g} x {BASE[1]:g}' if ok else f'CHECK — expected {BASE[0]:g} x {BASE[1]:g}'}")
    log(f"  rests on z=0: min z {m.bounds[0][2]:.6f}  "
        f"{'OK' if abs(m.bounds[0][2]) <= 1e-3 else 'FAIL'}")

    # --- shells -----------------------------------------------------------
    shells = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    big = [c for c in shells if not is_junk(c)]
    small = [c for c in shells if is_junk(c)]
    log(f"  shells: {len(big)} real, {len(small)} degenerate slivers "
        f"({sum(len(c.faces) for c in small)} faces, "
        f"{sum(c.area for c in small):.3f} mm2 total area)")

    # --- hygiene ----------------------------------------------------------
    cnt = collections.Counter(map(tuple, m.edges_sorted.reshape(-1, 2)))
    open_edges = sum(1 for v in cnt.values() if v == 1)
    nonman = sum(1 for v in cnt.values() if v > 2)
    log(f"  watertight {m.is_watertight}, winding consistent {m.is_winding_consistent}")
    log(f"  open boundary edges {open_edges:,}, non-manifold edges {nonman:,}, "
        f"degenerate faces {int((m.area_faces < 1e-10).sum()):,}")

    loops = boundary_loops(m)
    if loops:
        sizes = sorted((len(l) for l in loops), reverse=True)
        log(f"  hole census: {len(loops)} boundary loop(s); largest {sizes[:12]}")
        log(f"    <=4 verts (cracks): {sum(1 for s in sizes if s <= 4)}, "
            f"5-20: {sum(1 for s in sizes if 4 < s <= 20)}, "
            f">20 (real openings): {sum(1 for s in sizes if s > 20)}")

    if not deep:
        return

    # --- attachment -------------------------------------------------------
    # Fast version of the StarSythe occupancy probe. Voxelising "everything except
    # shell i" once per shell means one full-model voxelisation per shell and takes
    # forever on a 420 k-face file. Instead: voxel-fill each shell ONCE onto a shared
    # lattice, keep its filled cells as sparse linear indices, and count how much
    # material each shell shares with the union of the others. Same question, one pass.
    if len(big) > 1:
        log(f"  attachment (shared occupancy at {ATT_PITCH} mm over {len(big)} real shells):")
        org = m.bounds[0] - 2 * ATT_PITCH
        dims = np.ceil((m.bounds[1] - org) / ATT_PITCH).astype(int) + 4
        cells = []
        for c in big:
            vg = c.voxelized(pitch=ATT_PITCH).fill(method="orthographic")
            idx = np.argwhere(np.asarray(vg.matrix))
            idx = idx + np.rint((vg.transform[:3, 3] - org) / ATT_PITCH).astype(int)
            cells.append(np.ravel_multi_index(idx.T, dims))
        uniq, counts = np.unique(np.concatenate(cells), return_counts=True)
        shared = uniq[counts > 1]
        vox = ATT_PITCH ** 3
        loose = []
        for c, ci in zip(big, cells):
            ov = np.isin(ci, shared).sum() * vox
            if ov < MIN_OVERLAP:
                loose.append((c, ov, len(ci) * vox))
        log(f"    {len(big) - len(loose)} of {len(big)} share material with a neighbour")
        for c, ov, own in sorted(loose, key=lambda t: -len(t[0].faces)):
            log(f"    *** LOOSE: {len(c.faces):>7,} f, own {own:8.1f} mm3, "
                f"overlap {ov:.3f} mm3, z {c.bounds[0][2]:.2f}-{c.bounds[1][2]:.2f}, "
                f"centroid {np.round(c.centroid, 1).tolist()}")
        if not loose:
            log("    no free-floating shells")

    # --- necks and thin walls --------------------------------------------
    vg = m.voxelized(pitch=PITCH).fill(method="orthographic")
    G = np.asarray(vg.matrix)
    edt = ndimage.distance_transform_edt(G, sampling=PITCH)
    log("  joint necks (erosion):")
    for neck in NECKS:
        lab, _ = ndimage.label(edt > neck / 2.0)
        sizes = np.bincount(lab.ravel())[1:]
        real = np.sort(sizes[sizes > 100])[::-1]
        log(f"    >= {neck:.1f} mm: {len(real)} fragment(s) {real[:5].tolist()}")
    # Thin material, by morphological opening: a feature is thinner than t if no ball
    # of radius t/2 fits inside it. The old formula here was `G & (edt <= NOZZLE/2)`,
    # which at PITCH = 0.25 can only ever return 0.0 mm3 — the smallest non-zero EDT
    # an interior cell can have IS the pitch, and 0.25 > 0.4/2. It reported a clean
    # 0.0 on every model it was ever run on, which is not a measurement.
    #
    # A lattice cannot speak to walls thinner than about two of its own cells, so the
    # threshold is max(nozzle, 2 * pitch) and it is stated in the output.
    t = max(NOZZLE, 2 * PITCH)
    r = t / 2.0 / PITCH
    n = int(np.ceil(r))
    zz, yy, xx = np.ogrid[-n:n + 1, -n:n + 1, -n:n + 1]
    ball = (xx * xx + yy * yy + zz * zz) <= r * r + 1e-9
    thin = (G & ~ndimage.binary_dilation(edt >= t / 2.0, structure=ball))
    tv = thin.sum() * PITCH ** 3
    lab, nc = ndimage.label(thin, structure=np.ones((3, 3, 3)))
    sizes = np.bincount(lab.ravel())[1:] if nc else np.zeros(0)
    log(f"  material thinner than {t:.2f} mm "
        f"({'one nozzle' if t == NOZZLE else f'2 voxels @ {PITCH} mm — the lattice floor'}): "
        f"{tv:.1f} mm3 ({100 * tv / (G.sum() * PITCH ** 3):.2f}% of the model)")
    if nc:
        log(f"    {nc:,} clusters, largest {sizes.max() * PITCH ** 3:.2f} mm3, "
            f"{int((sizes * PITCH ** 3 > 0.5).sum())} over 0.5 mm3 "
            f"(scattered sub-mm3 clusters are edge discretisation, not walls)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--deep", action="store_true")
    ap.add_argument("--pitch", type=float,
                    help="voxel pitch in mm for the neck and thin-wall tests "
                         "(default 0.25, tuned for a 105 mm Ghostkeel). Scale it with "
                         "the model: 0.25 on a 32 mm mini is 3x coarser in relative "
                         "terms and will over-report connectivity.")
    ap.add_argument("--nozzle", type=float,
                    help="extrusion width in mm for the thin-material test "
                         "(default 0.2, the A2L's fitted nozzle)")
    ap.add_argument("--base", metavar="WxH",
                    help="expected base footprint in mm, e.g. 105x70 or 50 for a round "
                         "(default: the Ghostkeel's 105x70 oval)")
    a = ap.parse_args()
    if a.pitch:
        global PITCH
        PITCH = a.pitch
    if a.nozzle:
        global NOZZLE
        NOZZLE = a.nozzle
    if a.base:
        global BASE
        w, _, h = a.base.partition("x")
        BASE = (float(w), float(h or w))
    for f in a.files:
        check(f, a.deep)


if __name__ == "__main__":
    main()
