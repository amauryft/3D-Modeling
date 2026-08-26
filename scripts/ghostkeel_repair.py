#!/usr/bin/env python3
"""
Mesh cleanup and hole closing for the assembled Ghostkeel (XV95).

The source file (Drive `TAU ARMY/Ghostkeel/Ghostkeel.stl`) is a 449-shell assembly:
70 real parts overlapping each other plus 379 zero-volume garbage shells left over
from whatever produced it. It slices, but it is not clean — 2,148 open boundary
edges across 311 loops, inconsistent winding, degenerate faces.

What this does, in order:

  1. weld coincident vertices (`process=True`)
  2. drop duplicate faces and faces with a repeated vertex index, then unreferenced
     vertices — but NOT flat triangles, which here are the lids on sliver gaps
     (see `degenerate_mask`)
  3. drop junk shells — classified by thickness and enclosed volume, NOT face count.
     This kit has genuine 12- and 82-face sub-parts; a "<=100 faces = sliver" rule
     would have deleted real thruster nozzles. See `is_junk`.
  4. cap every boundary loop, per shell: order the cycle, fit a plane, project, ear-cut,
     and validate that the lid is a clean topological disc — falling back to a centroid
     fan when the projected rim self-intersects (see `_cap_faces`).
  5. re-wind each shell consistently and flip any that came out inside-out
  6. repeat 1-5 until a sweep changes nothing

What this deliberately does NOT do:

  * no reinforcement beads. Measured first, as the standing rule requires: the erosion
    test keeps the model a single fragment down to a 1.6 mm neck, every one of the 70
    shells shares material with a neighbour, there is 0.0 mm3 of sub-nozzle material,
    and the thinner leg's minimum cross-section is 61 mm2. Nothing to reinforce.
  * no smoothing, no remeshing, no decimation. Capping only adds faces inside existing
    boundaries, so the bounding box must come out bit-identical — the script asserts it.

Run:  python3 scripts/ghostkeel_repair.py IN.stl -o OUT.stl
"""

import argparse
import collections

import mapbox_earcut
import numpy as np
import trimesh


def log(*a):
    print(*a, flush=True)


def is_junk(c):
    """Zero-volume garbage, as opposed to a small but real part.

    On this kit the two populations are three orders of magnitude apart: the junk tops
    out at 0.0002 mm3 of convex-hull volume and 0.05 mm of thickness, while the
    smallest real shell (a thruster nozzle) holds 1.9 mm3.
    """
    if np.sort(c.extents)[0] < 0.05:
        return True
    try:
        return c.convex_hull.volume < 0.01
    except Exception:
        return True


def _has_no_holes(mesh):
    """True when no edge is used by only one face.

    Weaker than `is_watertight`, which also demands that no edge is used by more than
    two. A shell whose only defect is a multiplicity-4 fold (coincident surface, not an
    opening) still encloses a volume, so its winding is still meaningful and the sign of
    that volume still tells you whether it is inside-out. Using `is_watertight` here left
    the Stealth Suit's 29,744-face pelvis shell inverted, because it carries 11 folds.
    """
    cnt = collections.Counter(map(tuple, mesh.edges_sorted.reshape(-1, 2)))
    return not any(v == 1 for v in cnt.values())


def degenerate_mask(mesh):
    """Faces that are not faces at all — a repeated vertex index, i.e. a line.

    Deliberately narrower than trimesh's nondegenerate_faces(height=...), and narrower
    than "zero area" too. The 22 flat triangles in the source ARE the lids on 22 sliver
    gaps whose three corners happen to be collinear. Delete them and the gaps open;
    re-lid the gaps and the new lids are just as flat, so the next sweep deletes those.
    The repair oscillated at 21 holes forever until this stopped throwing them away.
    A zero-area triangle is inert in a slicer; an open mesh is not.
    """
    F = np.asarray(mesh.faces)
    return (F[:, 0] == F[:, 1]) | (F[:, 1] == F[:, 2]) | (F[:, 0] == F[:, 2])


def boundary_cycles(mesh):
    """Ordered vertex cycles for every open boundary of `mesh`.

    Returns (cycles, skipped) where a skipped component is one whose boundary vertices
    are not all degree 2 — a branching boundary, which has no single well-defined lid.
    """
    cnt = collections.Counter(map(tuple, mesh.edges_sorted.reshape(-1, 2)))
    bedges = [e for e, v in cnt.items() if v == 1]
    if not bedges:
        return [], []
    adj = collections.defaultdict(list)
    for a, b in bedges:
        adj[a].append(b)
        adj[b].append(a)

    seen, cycles, skipped = set(), [], []
    for start in list(adj):
        if start in seen:
            continue
        # collect the connected component of the boundary graph
        stack, comp = [start], []
        seen.add(start)
        while stack:
            v = stack.pop()
            comp.append(v)
            for w in adj[v]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        deg = collections.Counter(len(adj[v]) for v in comp)
        ends = [v for v in comp if len(adj[v]) == 1]
        if deg[2] + deg[1] != len(comp) or len(ends) not in (0, 2):
            # a boundary that branches: no single well-defined lid, leave it
            skipped.append(comp)
            continue
        if ends:
            # An open path, which a manifold boundary cannot be — it dead-ends at a
            # non-manifold vertex. Close it by joining the two loose ends and lidding
            # the result. On this model that is one 0.28 mm crack in the left wing.
            start = ends[0]
        cyc, prev, cur = [start], None, start
        while True:
            nbr = [w for w in adj[cur] if w != prev]
            if not nbr or nbr[0] == start:
                break
            cyc.append(nbr[0])
            prev, cur = cur, nbr[0]
        cycles.append(cyc)
    return cycles, skipped


def _cap_faces(V, cyc):
    """Ear-cut a boundary cycle in its own best-fit plane.

    Returns face indices, or None if the result is not a clean topological disc —
    which happens when the projected rim self-intersects. The Ghostkeel's debris rock
    has a 1,327-vertex rim that wanders 0.7 mm out of plane and does exactly that:
    ear-cut emitted overlapping triangles, those made non-manifold edges, and the cap
    fell off the shell as 55 loose 2-face fragments. Hence the check, and the fan below.
    """
    P = V[cyc]
    c = P.mean(axis=0)
    _, _, vt = np.linalg.svd(P - c)
    uv = (P - c) @ vt[:2].T
    tri = mapbox_earcut.triangulate_float64(uv, np.array([len(uv)]))
    if len(tri) != 3 * (len(cyc) - 2):
        return None
    f = np.asarray(cyc, dtype=np.int64)[tri.reshape(-1, 3)]

    # every rim edge used exactly once by the cap (pairing with the shell's one use),
    # every edge interior to the cap used exactly twice
    rim = {tuple(sorted((cyc[i], cyc[(i + 1) % len(cyc)]))) for i in range(len(cyc))}
    cnt = collections.Counter()
    for a, b, d in f:
        for e in ((a, b), (b, d), (d, a)):
            cnt[tuple(sorted(e))] += 1
    for e, k in cnt.items():
        if k != (1 if e in rim else 2):
            return None
    if any(cnt[e] != 1 for e in rim):
        return None
    return f


def cap(mesh):
    """Close every boundary cycle of `mesh` in place. Returns (n_capped, n_branching)."""
    cycles, skipped = boundary_cycles(mesh)
    if not cycles:
        return 0, len(skipped)

    V = np.asarray(mesh.vertices)
    extra = []          # apex vertices added by fan fallbacks
    new = []
    for cyc in cycles:
        n = len(cyc)
        if n < 3:
            continue
        if n == 3:
            new.append(np.asarray([cyc], dtype=np.int64))
            continue
        f = _cap_faces(V, cyc)
        if f is None:
            # Fan to a new apex at the rim centroid. Geometrically cruder than an
            # ear-cut, topologically bulletproof: n triangles, every rim edge used
            # once, every spoke twice. The apex sits inside the rim's own bounding
            # box, so the silhouette cannot move.
            apex = len(V) + len(extra)
            extra.append(V[cyc].mean(axis=0))
            c = np.asarray(cyc, dtype=np.int64)
            f = np.column_stack([c, np.roll(c, -1), np.full(n, apex)])
        new.append(f)

    if not new:
        return 0, len(skipped)
    VV = np.vstack([V, np.asarray(extra).reshape(-1, 3)]) if extra else V
    FF = np.vstack([np.asarray(mesh.faces)] + new)
    # NOTE: no degeneracy filter here. An earlier version ran nondegenerate_faces()
    # after capping and deleted the single-triangle lids it had just put on 23 sliver
    # holes, re-opening every one of them.
    out = trimesh.Trimesh(vertices=VV, faces=FF, process=False)
    mesh.vertices = out.vertices
    mesh.faces = out.faces
    return len(cycles), len(skipped)


def one_pass(m, n):
    """One clean-and-close sweep. Returns (mesh, junk_dropped, still_open)."""
    log(f"  pass {n}:")
    nd = ~degenerate_mask(m)
    ndrop = len(m.faces) - int(nd.sum())
    m.update_faces(nd)
    uf = m.unique_faces()
    udrop = len(m.faces) - int(uf.sum())
    m.update_faces(uf)
    m.remove_unreferenced_vertices()
    log(f"    faces dropped: {ndrop:,} degenerate, {udrop:,} duplicate")

    shells = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    keep = [c for c in shells if not is_junk(c)]
    junk = [c for c in shells if is_junk(c)]
    log(f"    shells {len(shells)} -> {len(keep)} kept, {len(junk)} junk dropped "
        f"({sum(len(c.faces) for c in junk):,} faces, "
        f"{sum(c.area for c in junk):.3f} mm2 of surface)")

    caps = branch = 0
    open_before = sum(1 for c in keep if not c.is_watertight)
    for c in keep:
        a, b = cap(c)
        caps += a
        branch += b
        trimesh.repair.fix_winding(c)
        if _has_no_holes(c) and c.volume < 0:
            c.invert()
    open_after = sum(1 for c in keep if not c.is_watertight)
    log(f"    boundary loops capped: {caps}"
        + (f"  ({branch} branching, left open)" if branch else ""))
    log(f"    shells not watertight: {open_before} -> {open_after}")

    out = trimesh.util.concatenate(keep)
    out.merge_vertices()          # so the next pass sees what a reload would see
    return out, len(junk), open_after


def repair(src, dst, passes=4):
    m = trimesh.load(src, process=True)
    bbox0 = m.bounds.copy()
    log(f"in : {len(m.faces):,} faces, {len(m.vertices):,} verts, "
        f"extents {np.round(m.extents, 3).tolist()}")

    # Capping can itself create work for the next sweep — a lid on one hole can leave a
    # sliver, and dropping junk can expose more. Sweep until a pass changes nothing.
    prev = None
    for n in range(1, passes + 1):
        m, junked, _ = one_pass(m, n)
        here = (len(m.faces), len(m.vertices), junked)
        if here == prev:                 # a sweep that changed nothing; done
            break
        prev = here

    log(f"out: {len(m.faces):,} faces, {len(m.vertices):,} verts, "
        f"extents {np.round(m.extents, 3).tolist()}")
    d = np.abs(m.bounds - bbox0).max()
    log(f"  bbox delta vs input: {d:.9f} mm  {'OK' if d == 0 else 'CHANGED — investigate'}")
    assert d == 0, "cleanup must never move the silhouette"

    m.export(dst)
    log(f"wrote {dst}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    repair(a.src, a.out)


if __name__ == "__main__":
    main()
