#!/usr/bin/env python3
"""
Multi-view mesh renderer — painter's algorithm, no GPU, no Blender.

The point of this script: you cannot see the model, so render it and open the PNG
before claiming anything works. Colour-code new/changed parts so errors jump out.

Usage:
    python3 scripts/render.py part.stl
    python3 scripts/render.py part.stl -o check.png --views front,back,side,iso
    python3 scripts/render.py body.stl arm.stl --colors default,new   # arm highlighted
    python3 scripts/render.py plate.stl --views front --zoom 12,0,30,18

Views assume the project frame: Z up, FRONT = +Y, model's RIGHT = +X.
So "front" looks along -Y at the model's face. Every panel is labelled with its
view name and the mm extents, so a mixed-up front/back is obvious immediately.
"""

import argparse
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

import trimesh

# Colour presets. "new" is the loud one — use it for whatever you just changed.
PALETTES = {
    "default": (0.60, 0.60, 0.62),
    "new": (0.85, 0.35, 0.20),
    "alt": (0.30, 0.55, 0.80),
    "green": (0.35, 0.70, 0.40),
    "dark": (0.35, 0.35, 0.38),
}

# view -> (horizontal axis, vertical axis, depth axis, h_flip, depth_sign)
# depth_sign = +1 means larger depth-coord is FARTHER from camera.
#
# The frame is Z up, FRONT = +Y, model's RIGHT = +X. So the model FACES +Y, and a
# true front view puts the camera at +Y looking back along -Y. That mirrors X: the
# model's right hand lands on the VIEWER'S LEFT, exactly as when you face a person.
# Getting this backwards is the classic error — sanity-check every new view against
# a part you know is on the model's right.
VIEWS = {
    "front":  (0, 2, 1, True,  -1),   # camera at +Y looking -Y  (sees the face)
    "back":   (0, 2, 1, False, +1),   # camera at -Y looking +Y  (sees the backpack)
    "right":  (1, 2, 0, False, -1),   # camera at +X, model's right; face points screen-right
    "left":   (1, 2, 0, True,  +1),   # camera at -X; face points screen-left
    "side":   (1, 2, 0, False, -1),   # alias for right
    "top":    (0, 1, 2, False, -1),   # camera above; +Y (front) is up on screen
    "bottom": (0, 1, 2, True,  +1),
}

LIGHT = np.array([0.35, -0.50, 0.79])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def load(path):
    m = trimesh.load(path, force="mesh")
    if isinstance(m, trimesh.Scene):
        m = trimesh.util.concatenate(tuple(m.geometry.values()))
    return m


def iso_rotate(v, yaw=35.0, pitch=22.0):
    """Rotate vertices for a 3/4 view, keeping Z up."""
    ry, rp = np.radians(yaw), np.radians(pitch)
    Rz = np.array([[np.cos(ry), -np.sin(ry), 0],
                   [np.sin(ry), np.cos(ry), 0],
                   [0, 0, 1]])
    Rx = np.array([[1, 0, 0],
                   [0, np.cos(rp), -np.sin(rp)],
                   [0, np.sin(rp), np.cos(rp)]])
    return v @ Rz.T @ Rx.T


def draw(ax, meshes, colors, view):
    if view == "iso":
        h, vv, d, flip, dsign = VIEWS["front"]
        verts = [iso_rotate(np.asarray(m.vertices)) for m in meshes]
    else:
        h, vv, d, flip, dsign = VIEWS[view]
        verts = [np.asarray(m.vertices) for m in meshes]

    tris, facecols, depths = [], [], []
    for m, V, cname in zip(meshes, verts, colors):
        F = np.asarray(m.faces)
        T = V[F]
        # Lambert-ish shading off the true face normals of the (possibly rotated) tri
        e1 = T[:, 1] - T[:, 0]
        e2 = T[:, 2] - T[:, 0]
        n = np.cross(e1, e2)
        ln = np.linalg.norm(n, axis=1, keepdims=True)
        n = np.divide(n, ln, out=np.zeros_like(n), where=ln > 1e-12)
        s = np.clip(np.abs(n @ LIGHT), 0, 1) * 0.55 + 0.35
        base = np.array(PALETTES.get(cname, PALETTES["default"]))
        cols = np.clip(s[:, None] * base[None, :] + 0.10, 0, 1)  # clip or mpl raises

        tris.append(T[:, :, [h, vv]])
        facecols.append(cols)
        depths.append(T[:, :, d].mean(1) * dsign)

    T = np.concatenate(tris)
    C = np.concatenate(facecols)
    D = np.concatenate(depths)

    order = np.argsort(-D)  # farthest first
    ax.add_collection(PolyCollection(T[order], facecolors=C[order], edgecolors="none"))

    allpts = np.concatenate([t.reshape(-1, 2) for t in tris])
    lo, hi = allpts.min(0), allpts.max(0)
    pad = 0.05 * max(hi - lo).max() if max(hi - lo) > 0 else 1.0
    x0, x1 = lo[0] - pad, hi[0] + pad
    if flip:
        ax.set_xlim(x1, x0)
    else:
        ax.set_xlim(x0, x1)
    ax.set_ylim(lo[1] - pad, hi[1] + pad)
    ax.set_aspect("equal")
    ax.axis("off")
    return lo, hi


def main():
    p = argparse.ArgumentParser()
    p.add_argument("meshes", nargs="+", help="STL/OBJ/PLY files; later ones draw over earlier")
    p.add_argument("-o", "--out", default="render.png")
    p.add_argument("--views", default="front,side,iso",
                   help="comma list: front,back,left,right,side,top,bottom,iso")
    p.add_argument("--colors", default=None,
                   help="comma list, one per mesh: default,new,alt,green,dark")
    p.add_argument("--zoom", default=None, help="x0,y0,x1,y1 in the panel's 2D coords")
    p.add_argument("--dpi", type=int, default=110)
    p.add_argument("--title", default=None)
    args = p.parse_args()

    meshes = [load(m) for m in args.meshes]
    if args.colors:
        colors = args.colors.split(",")
        if len(colors) != len(meshes):
            sys.exit("--colors must have one entry per mesh")
    else:
        # first mesh neutral, everything after it highlighted as "new"
        colors = ["default"] + ["new", "alt", "green", "dark"] * len(meshes)
        colors = colors[:len(meshes)]

    views = [v.strip() for v in args.views.split(",")]
    for v in views:
        if v not in VIEWS and v != "iso":
            sys.exit(f"unknown view {v!r}; choose from {sorted(VIEWS)} or 'iso'")

    n = len(views)
    fig, axes = plt.subplots(1, n, figsize=(4.2 * n, 4.6), dpi=args.dpi)
    if n == 1:
        axes = [axes]

    for ax, v in zip(axes, views):
        lo, hi = draw(ax, meshes, colors, v)
        if args.zoom:
            x0, y0, x1, y1 = [float(t) for t in args.zoom.split(",")]
            _, _, _, flip, _ = VIEWS.get(v, VIEWS["front"])
            ax.set_xlim((x1, x0) if flip else (x0, x1))
            ax.set_ylim(y0, y1)
        # State the frame explicitly in every title — front/back mix-ups cost hours.
        ax.set_title(f"{v}   [{hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f} mm]", fontsize=9)

    total = trimesh.util.concatenate(meshes)
    ext = total.extents
    head = args.title or " + ".join(args.meshes)
    fig.suptitle(f"{head}\nZ up, FRONT=+Y, RIGHT=+X   bbox {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm",
                 fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(args.out)
    print(f"wrote {args.out}")
    print(f"bbox mm: {ext[0]:.2f} x {ext[1]:.2f} x {ext[2]:.2f}")
    for m, f in zip(meshes, args.meshes):
        print(f"  {f}: {len(m.faces)} faces, watertight={m.is_watertight}, bodies={m.body_count}")


if __name__ == "__main__":
    main()
