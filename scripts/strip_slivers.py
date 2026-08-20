#!/usr/bin/env python3
"""
Drop degenerate sliver shells from a kit file.

These exports carry a handful of 1-4 face shells with near-zero extent — leftovers from
whatever produced the mesh. They contain no printable volume but they do draw slicer
warnings, and on this project they have caused one real bug: two of them sat inside an arm
that later got rotated, so they were left floating behind (notes/StarSythe-notes.md).

Refuses to drop anything with real extent, so it cannot quietly delete a small but genuine
part such as an antenna or a base lid.

Run:  python3 scripts/strip_slivers.py IN.stl OUT.stl [--max-faces 100] [--max-extent 0.5]
"""

import argparse
import sys

import numpy as np
import trimesh
from scipy.optimize import minimize

SLAB = 0.4


def footprint_dia(V):
    low = V[V[:, 2] < SLAB]
    c0 = low[:, :2].mean(axis=0)
    r = minimize(lambda c: np.max(np.linalg.norm(low[:, :2] - c, axis=1)), c0,
                 method="Nelder-Mead")
    return 2 * r.fun, r.x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--max-faces", type=int, default=100)
    ap.add_argument("--max-extent", type=float, default=0.5,
                    help="mm — a shell bigger than this in any axis is never dropped, "
                         "however few faces it has")
    a = ap.parse_args()

    m = trimesh.load(a.src, process=True)
    dia0, ctr0 = footprint_dia(np.asarray(m.vertices))
    print(f"loaded {len(m.faces):,} faces, extents {np.round(m.extents, 3).tolist()}, "
          f"base {dia0:.4f} mm", flush=True)

    shells = sorted(m.split(only_watertight=False), key=lambda c: -len(c.faces))
    keep, drop, spared = [], [], []
    for c in shells:
        if len(c.faces) > a.max_faces:
            keep.append(c)
        elif max(c.extents) > a.max_extent:
            keep.append(c)
            spared.append(c)
        else:
            drop.append(c)

    print(f"  {len(shells)} shells -> keeping {len(keep)}, dropping {len(drop)}", flush=True)
    for c in drop:
        print(f"    drop {len(c.faces):>3} f, extent {np.round(c.extents, 3).tolist()} mm "
              f"at {np.round(c.centroid, 1).tolist()}")
    for c in spared:
        print(f"    SPARED {len(c.faces):>4} f — extent {np.round(c.extents, 2).tolist()} mm "
              f"is real geometry, not a sliver")
    if not drop:
        print("  nothing to strip")
        return

    out = trimesh.util.concatenate(keep)
    V = np.asarray(out.vertices)
    dia, ctr = footprint_dia(V)
    print(f"\n  out: {len(out.faces):,} faces ({len(m.faces) - len(out.faces)} removed), "
          f"extents {np.round(out.extents, 3).tolist()}")
    print(f"  base {dia:.4f} mm (was {dia0:.4f}), min z {out.bounds[0][2]:.6f}")
    if abs(dia - dia0) > 1e-3:
        sys.exit("FAIL: the base changed — a dropped shell was holding part of the rim")
    if not np.allclose(out.extents, m.extents, atol=1e-6):
        sys.exit(f"FAIL: extents changed {out.extents} vs {m.extents}")
    out.export(a.dst)
    print(f"\nwrote {a.dst}")


if __name__ == "__main__":
    main()
