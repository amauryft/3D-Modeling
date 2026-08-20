#!/usr/bin/env python3
"""
Commander 92 mm — remove the degenerate sliver shells left by the Blender export.

Runs on the output of `commander_92mm_base_fix.py`.

A "shell" here is a set of triangles connected to each other but to nothing else. The
file has 3,457 of them; 37 are the real parts (averaging 14,335 faces each). The tail is
export debris:

    <=8 faces   541 shells, 1,041 faces   median span 0.295 mm   <- removed here
    9-50 faces  2,775 shells              median span 1.63 mm    <- KEPT, real detail

The 9-50 band is NOT junk — 2,419 of those are over 1 mm across, clustered around
(25, -1, 53), i.e. the hand and weapon area. They are modelled greebles. An earlier pass
of this cleanup nearly deleted them; do not widen the threshold past 8 faces without
re-measuring.

The <=8 band is unambiguous: the largest members are single floating triangles (1-2
faces, so no enclosed volume at all), two have a literally zero dimension, 460 of 541 are
under 0.2 mm in their smallest dimension, and only 4 are watertight — sub-millimetre
tetrahedra. None can print; they only make the slicer emit non-manifold warnings.

Hard-fails if the bounding box moves (which would mean a removed shell was actually part
of the silhouette) or if more than MAX_FACES faces would be dropped.
"""

import os
import sys

import numpy as np
import trimesh

SRC = "/Users/amauryfontenele/3D Modeling/TaU/coldstar_print/Commander_92mm_60mmBASE_FIXED.stl"
DST = "/Users/amauryfontenele/3D Modeling/TaU/coldstar_print/Commander_92mm_60mmBASE_CLEAN.stl"

MAX_SHELL_FACES = 8      # a shell this small cannot be authored detail in this kit
MAX_FACES = 1200         # refuse to drop more than this many faces in total


def main():
    m = trimesh.load(SRC, process=True)
    bbox_before = m.bounds.copy()
    print(f"loaded {len(m.faces):,} faces  bounds {np.round(m.bounds[0],3)} .. {np.round(m.bounds[1],3)}")

    # Face-index connected components, then delete by mask.
    # NOTE: do NOT use m.split() + concatenate here. split() can hand the same face to
    # more than one shell on a mesh this non-manifold (its shell face-counts sum to more
    # than the mesh has), so rebuilding from the kept shells re-welds into a different
    # mesh and leaves slivers behind. Masking faces on the original touches nothing else.
    groups = trimesh.graph.connected_components(
        m.face_adjacency, nodes=np.arange(len(m.faces)))
    sizes = np.array([len(g) for g in groups])
    print(f"  {len(groups):,} shells (by face adjacency); "
          f"largest {sizes.max():,} faces, {(sizes <= MAX_SHELL_FACES).sum()} of "
          f"<={MAX_SHELL_FACES} faces")

    junk_groups = [g for g in groups if len(g) <= MAX_SHELL_FACES]
    junk_faces = np.concatenate(junk_groups) if junk_groups else np.array([], dtype=int)
    dropped = len(junk_faces)
    print(f"  dropping {len(junk_groups)} shells = {dropped:,} faces")
    if dropped > MAX_FACES:
        sys.exit(f"FAIL: would drop {dropped:,} faces, over the {MAX_FACES:,} guard")
    if dropped == 0:
        sys.exit("FAIL: nothing to remove — has this already been run?")

    # describe what is going: extents of each junk shell
    V = np.asarray(m.vertices)
    spans = []
    for g in junk_groups:
        vi = np.unique(np.asarray(m.faces)[g])
        spans.append((V[vi].max(axis=0) - V[vi].min(axis=0)).max())
    spans = np.array(spans)
    print(f"  removed shells: max span {spans.max():.3f} mm, median {np.median(spans):.3f} mm")

    out = m.copy()
    mask = np.ones(len(m.faces), dtype=bool)
    mask[junk_faces] = False
    out.update_faces(mask)
    out.remove_unreferenced_vertices()

    print("\nverification")
    delta = np.abs(out.bounds - bbox_before).max()
    print(f"  bbox delta: {delta:.6f} mm  (must be 0.000000 — else a real part was cut)")
    if delta > 1e-6:
        sys.exit(f"FAIL: bounding box moved {delta} mm")
    print(f"  faces {len(m.faces):,} -> {len(out.faces):,} "
          f"({len(out.faces)-len(m.faces):+,}, {100*dropped/len(m.faces):.3f}% of the model)")
    if len(m.faces) - len(out.faces) != dropped:
        sys.exit(f"FAIL: expected to drop exactly {dropped} faces")
    print(f"  min z {out.bounds[0][2]:.6f} (must be 0.000000)")
    if abs(out.bounds[0][2]) > 1e-6:
        sys.exit("FAIL: no longer rests on z=0")

    g2 = trimesh.graph.connected_components(
        out.face_adjacency, nodes=np.arange(len(out.faces)))
    s2 = np.array([len(g) for g in g2])
    print(f"  shells {len(groups):,} -> {len(g2):,}; "
          f"remaining <={MAX_SHELL_FACES} faces: {(s2 <= MAX_SHELL_FACES).sum()}")
    if (s2 <= MAX_SHELL_FACES).sum() != 0:
        sys.exit("FAIL: slivers still present")
    # The real invariant: every retained triangle is untouched. Comparing shell sizes
    # instead does NOT work — deleting faces renumbers vertices, and on a mesh this
    # non-manifold the connected-component grouping legitimately reshuffles (parts that
    # graphed as separate can graph as one afterwards) without any geometry changing.
    kept_before = m.triangles[mask]
    if kept_before.shape != out.triangles.shape:
        sys.exit(f"FAIL: kept {out.triangles.shape[0]} triangles, expected {kept_before.shape[0]}")
    if not np.array_equal(kept_before, out.triangles):
        worst = np.abs(kept_before - out.triangles).max()
        sys.exit(f"FAIL: a retained triangle moved (max delta {worst})")
    print(f"  all {len(out.faces):,} retained triangles bit-identical to the original")

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    out.export(DST)
    print(f"  wrote {DST}")


if __name__ == "__main__":
    main()
