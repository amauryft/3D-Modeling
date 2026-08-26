#!/usr/bin/env python3
"""
Arrange finished figures onto print plates.

Bed and nozzle are read from the Bambu project file rather than assumed — the
StealthSuits project turned out to be a **330 x 320 mm A2L with a 0.2 mm nozzle**, not
the 0.4 mm the notes had been reasoning with.

Each figure keeps min z = 0 and is only translated in XY, never rotated or rescaled, so
nothing measured about it changes. Figures are laid in a row, centred on the bed, with
GAP mm of clear air between bounding boxes — enough that auto-brims (5 mm each, plus
2 mm skirt distance) cannot merge.

Writes both:
  PLATE.stl   one merged mesh, the project's existing plate convention
  PLATE.3mf   the same figures as separate named objects, which is what you want in
              Bambu Studio if you plan to move or re-arrange any of them

Run:  python3 scripts/make_plates.py -o OUTDIR --name PLATE_x --bed 330x320 a.stl b.stl
"""

import argparse
import os

import numpy as np
import trimesh

GAP = 15.0            # mm of clear air between figure bounding boxes


def log(*a):
    print(*a, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("figs", nargs="+")
    ap.add_argument("-o", "--outdir", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--bed", default="330x320")
    ap.add_argument("--gap", type=float, default=GAP)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    bw, bh = (float(v) for v in a.bed.split("x"))

    meshes, names = [], []
    for f in a.figs:
        m = trimesh.load(f, process=True)
        meshes.append(m)
        names.append(os.path.splitext(os.path.basename(f))[0]
                     .replace("_4_final_400k", ""))

    widths = [m.extents[0] for m in meshes]
    total = sum(widths) + a.gap * (len(meshes) - 1)
    x = bw / 2.0 - total / 2.0
    placed = []
    for m, n, w in zip(meshes, names, widths):
        dx = x - m.bounds[0, 0]
        dy = bh / 2.0 - (m.bounds[0, 1] + m.bounds[1, 1]) / 2.0
        dz = -m.bounds[0, 2]
        g = m.copy()
        g.apply_translation([dx, dy, dz])
        placed.append((n, g))
        log(f"  {n:<24} {len(g.faces):>7,} f  footprint "
            f"{g.extents[0]:>5.1f} x {g.extents[1]:>5.1f} mm  "
            f"x {g.bounds[0,0]:>6.1f}..{g.bounds[1,0]:<6.1f} "
            f"y {g.bounds[0,1]:>6.1f}..{g.bounds[1,1]:<6.1f} "
            f"z {g.bounds[0,2]:.3f}..{g.bounds[1,2]:.2f}")
        x += w + a.gap

    # --- verify ----------------------------------------------------------
    log("  checks:")
    ok = True
    for i in range(len(placed)):
        for j in range(i + 1, len(placed)):
            bi, bj = placed[i][1].bounds, placed[j][1].bounds
            sep = max(bi[0, 0] - bj[1, 0], bj[0, 0] - bi[1, 0],
                      bi[0, 1] - bj[1, 1], bj[0, 1] - bi[1, 1])
            flag = "OK" if sep > 0 else "*** OVERLAP ***"
            if sep <= 0:
                ok = False
            log(f"    {placed[i][0]} <-> {placed[j][0]}: {sep:.1f} mm clear  {flag}")
    allm = trimesh.util.concatenate([g for _, g in placed])
    b = allm.bounds
    inside = b[0, 0] >= 0 and b[0, 1] >= 0 and b[1, 0] <= bw and b[1, 1] <= bh
    log(f"    plate bbox {np.round(b[0], 1).tolist()} .. {np.round(b[1], 1).tolist()} "
        f"on {bw:g} x {bh:g} bed  {'OK' if inside else '*** OFF THE BED ***'}")
    log(f"    margin: {b[0,0]:.1f} left, {bw-b[1,0]:.1f} right, "
        f"{b[0,1]:.1f} front, {bh-b[1,1]:.1f} back")
    log(f"    min z {b[0,2]:.6f}, tallest {b[1,2]:.2f} mm")
    if not (ok and inside):
        raise SystemExit("layout failed its own checks")

    sp = os.path.join(a.outdir, a.name + ".stl")
    allm.export(sp)
    scene = trimesh.Scene()
    for n, g in placed:
        scene.add_geometry(g, geom_name=n, node_name=n)
    tp = os.path.join(a.outdir, a.name + ".3mf")
    scene.export(tp)
    log(f"  wrote {sp} ({os.path.getsize(sp)/1e6:.1f} MB)")
    log(f"  wrote {tp} ({os.path.getsize(tp)/1e6:.1f} MB, {len(placed)} named objects)")


if __name__ == "__main__":
    main()
