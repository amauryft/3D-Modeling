#!/usr/bin/env python3
"""
Show which parts of a model are separate shells — i.e. what is NOT welded.

These kits are assemblies of overlapping closed shells, not one fused solid. That
slices fine (the slicer unions them), but it matters before a rescale, a boolean or a
cut, so this makes the split visible instead of implied:

  * colour-codes every connected component and renders the standard views
  * reports, per shell, its size and how much material it shares with its neighbours
  * reports the pairwise overlaps, with the depth of each one

Overlap DEPTH is the number that matters, not shared volume. Two parts can share a lot
of volume across a wide, shallow contact patch and still pull apart under a rescale;
one buried 2 mm deep will not. Depth here is the largest distance from a shared cell to
the outside of the shared region, doubled — i.e. the thickness of the joint.

Run:  python3 scripts/shell_map.py MODEL.stl -o out.png [--pitch 0.25] [--labels a,b,c]
"""

import argparse

import matplotlib
import numpy as np
import trimesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy import ndimage

import render as R


def log(*a):
    print(*a, flush=True)


def shells(path):
    """Connected components, largest first, WITHOUT trimesh's submesh re-weld."""
    m = trimesh.load(path, process=True)
    cc = trimesh.graph.connected_components(m.face_adjacency,
                                            nodes=np.arange(len(m.faces)))
    cc = sorted(cc, key=len, reverse=True)
    return m, [m.submesh([f], append=True, repair=False) for f in cc]


def occupancy(parts, pitch):
    """Voxel-fill every shell once onto one shared lattice. Returns (grids, origin)."""
    lo = np.min([p.bounds[0] for p in parts], axis=0) - 2 * pitch
    hi = np.max([p.bounds[1] for p in parts], axis=0) + 2 * pitch
    dims = tuple(np.ceil((hi - lo) / pitch).astype(int) + 1)
    grids = []
    for p in parts:
        g = np.zeros(dims, bool)
        vg = p.voxelized(pitch=pitch).fill(method="orthographic")
        idx = np.rint((vg.points - lo) / pitch).astype(int)
        ok = np.all((idx >= 0) & (idx < np.array(dims)), axis=1)
        i = idx[ok]
        g[i[:, 0], i[:, 1], i[:, 2]] = True
        grids.append(g)
    return grids, lo


def joint_depth(inter, pitch):
    """Thickness of a shared region: 2x the deepest point of its distance transform."""
    if not inter.any():
        return 0.0
    return float(2 * ndimage.distance_transform_edt(inter, sampling=pitch).max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("-o", "--out", default="shells.png")
    ap.add_argument("--views", default="front,back,side,iso")
    ap.add_argument("--pitch", type=float, default=0.25)
    ap.add_argument("--labels", default=None,
                    help="comma list, one per shell in size order, for the legend")
    a = ap.parse_args()

    m, parts = shells(a.src)
    log(f"{a.src}: {len(m.faces):,} faces in {len(parts)} shells "
        f"(the model is NOT one welded solid)")

    labels = (a.labels.split(",") if a.labels else [])
    labels += [f"shell {i}" for i in range(len(labels), len(parts))]

    grids, _ = occupancy(parts, a.pitch)
    vox = a.pitch ** 3
    n = len(parts)

    pair = {}
    for i in range(n):
        for j in range(i + 1, n):
            inter = grids[i] & grids[j]
            c = int(inter.sum())
            if c:
                pair[(i, j)] = (c * vox, joint_depth(inter, a.pitch))

    log("\nper shell:")
    log(f"  {'#':>3} {'label':<22} {'faces':>7} {'own mm3':>9} {'shared':>8} "
        f"{'%own':>5}  touches")
    for i, p in enumerate(parts):
        own = float(np.abs(p.volume))
        sh = sum(v[0] for k, v in pair.items() if i in k)
        touch = sorted([k[1] if k[0] == i else k[0] for k in pair if i in k])
        log(f"  {i:>3} {labels[i]:<22} {len(p.faces):>7,} {own:>9.1f} {sh:>8.1f} "
            f"{100 * sh / own:>5.1f}  {touch}")

    log("\npairwise joints (shared material, and how thick that joint is):")
    for (i, j), (v, d) in sorted(pair.items(), key=lambda t: -t[1][0]):
        log(f"  {labels[i]:<22} + {labels[j]:<22} {v:>8.1f} mm3   joint depth {d:>5.2f} mm")

    lone = [i for i in range(n) if not any(i in k for k in pair)]
    log(f"\nshells sharing no material with any neighbour: "
        f"{[labels[i] for i in lone] if lone else 'none'}")

    # --- render -----------------------------------------------------------
    cmap = plt.get_cmap("tab20")
    names = []
    for i in range(n):
        key = f"_shell{i}"
        R.PALETTES[key] = tuple(cmap(i % 20)[:3])
        names.append(key)

    views = [v.strip() for v in a.views.split(",")]
    fig, axes = plt.subplots(1, len(views), figsize=(4.2 * len(views), 5.2), dpi=110)
    axes = np.atleast_1d(axes)
    for ax, v in zip(axes, views):
        lo, hi = R.draw(ax, parts, names, v)
        ax.set_title(f"{v}   [{hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f} mm]", fontsize=9)

    handles = [Line2D([], [], marker="s", ls="", markersize=8,
                      markerfacecolor=R.PALETTES[names[i]], markeredgecolor="none",
                      label=f"{i}  {labels[i]}  ({len(parts[i].faces):,} f)")
               for i in range(n)]
    fig.legend(handles=handles, loc="lower center", ncol=min(5, n), fontsize=7.5,
               frameon=False, bbox_to_anchor=(0.5, -0.01))
    ext = m.extents
    fig.suptitle(f"{a.src} — {n} separate shells, not welded\n"
                 f"Z up, FRONT=+Y, RIGHT=+X   bbox "
                 f"{ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm", fontsize=10)
    fig.tight_layout(rect=[0, 0.10, 1, 0.92])
    fig.savefig(a.out)
    log(f"\nwrote {a.out}")


if __name__ == "__main__":
    main()
