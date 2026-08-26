#!/usr/bin/env python3
"""
Run the whole Stealth Suit pipeline over every figure on the 5-suit plate.

Per figure:  repair -> seat feet into the base -> 0.5x -> voxel weld -> decimate

The seating step is the one that is not just a re-run of the single-suit job. The
sculptor dropped each foot into the base by a different amount — measured on the plate,
engagement depth runs from 0.87 mm to 4.71 mm, and the two feet of a single figure
differ by up to 1.5 mm. After a 0.5x rescale the shallowest of those is 0.43 mm, which
is the thinnest link in the whole model and the first place it would snap.

Fix, and its deliberate limit:

  * the figure is translated DOWN as a rigid whole until its shallowest foot is engaged
    by TARGET mm. Rigid translation, so the pose is untouched and nothing is re-posed.
  * it does NOT equalise the two feet of one figure against each other. That would mean
    moving one leg relative to the other, which is a pose change and therefore the
    user's call, not this script's (CLAUDE.md: the user places).

The base itself never moves; only the figure sinks into it. Afterwards the whole thing
is re-seated so min z is exactly 0.

Run:  python3 scripts/stealthsuit_batch.py FIG.stl [FIG.stl ...] -o OUTDIR
"""

import argparse
import importlib.util
import os

import numpy as np
import trimesh
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = 2.0          # mm of foot-into-base engagement, at the incoming 2x scale.
                      # Mid-range of the measured 1.00-3.50 spread, so no figure
                      # moves more than 1.5 mm (0.75 mm at final scale).
SEAT_PITCH = 0.25     # mm, for measuring engagement


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GK = _load("gk", os.path.join(HERE, "ghostkeel_repair.py"))
RW = _load("rw", os.path.join(HERE, "stealthsuit_rescale_weld.py"))


def log(*a):
    print(*a, flush=True)


def shells(mesh):
    cc = trimesh.graph.connected_components(mesh.face_adjacency,
                                            nodes=np.arange(len(mesh.faces)))
    cc = sorted(cc, key=len, reverse=True)
    return [mesh.submesh([f], append=True, repair=False) for f in cc]


def find_base(subs):
    for i, s in enumerate(subs):
        e = s.extents
        if s.bounds[0, 2] < 0.05 and e[2] < 9 and min(e[0], e[1]) > 50:
            return i
    raise SystemExit("no base puck found")


def _grid(s, lo, dims, pitch):
    g = np.zeros(dims, bool)
    vg = s.voxelized(pitch=pitch).fill(method="orthographic")
    idx = np.rint((vg.points - lo) / pitch).astype(int)
    ok = np.all((idx >= 0) & (idx < np.array(dims)), axis=1)
    j = idx[ok]
    g[j[:, 0], j[:, 1], j[:, 2]] = True
    return g


def engagements(subs, bidx, pitch=SEAT_PITCH):
    """Depth (mm) to which each ground-touching shell is buried in the base."""
    base = subs[bidx]
    allm = trimesh.util.concatenate(subs)
    lo = allm.bounds[0] - 2 * pitch
    dims = tuple(np.ceil((allm.bounds[1] + 2 * pitch - lo) / pitch).astype(int) + 1)
    gb = _grid(base, lo, dims, pitch)
    top = base.bounds[1, 2]
    out = {}
    for i, s in enumerate(subs):
        if i == bidx or len(s.faces) < 50 or s.bounds[0, 2] > top + 0.5:
            continue
        inter = gb & _grid(s, lo, dims, pitch)
        if not inter.any():
            continue
        out[i] = float(2 * ndimage.distance_transform_edt(inter, sampling=pitch).max())
    return out


def feet(subs, eng, span=12.0):
    """Of the shells that touch the base, the terminal one on each leg.

    Not every base-touching shell is a foot. On fig 0 the shins graze the base too, by
    0.5 mm and 2.0 mm, and taking the shallowest contact overall picked a *shin* — which
    sank the figure 1.5 mm to seat it and buried both feet 4.5 mm deep, the opposite of
    the intent. Cluster the contacts by XY (the two legs are ~26 mm apart, a shin sits
    ~4 mm from its own foot) and keep the lowest shell in each cluster.
    """
    pts = {i: subs[i].centroid[:2] for i in eng}
    groups = []
    for i in eng:
        for g in groups:
            if any(np.linalg.norm(pts[i] - pts[j]) < span for j in g):
                g.append(i)
                break
        else:
            groups.append([i])
    return [min(g, key=lambda i: subs[i].bounds[0, 2]) for g in groups]


def seat(subs, bidx, target=TARGET):
    """Put the figure's shallowest foot at EXACTLY `target` mm into the base.

    Both directions. Measured on the plate, the shallowest foot ranges from 1.00 mm
    (fig 3) to 3.50 mm (fig 0, ours) — so "unify" means raising some figures and sinking
    others, not just sinking. Only sinking would have left ours the outlier it already
    is, sitting a millimetre and a half deeper into its base than any of the others.
    """
    eng = engagements(subs, bidx)
    if not eng:
        raise SystemExit("no shell touches the base — cannot seat")
    ft = feet(subs, eng)
    worst = min(eng[i] for i in ft)
    dz = target - worst                      # >0 sink, <0 raise
    log(f"    base contacts: {sorted(round(v,3) for v in eng.values())} mm; "
        f"feet are shells {sorted(ft)} at {sorted(round(eng[i],3) for i in ft)} mm")
    log(f"    shallowest foot {worst:.3f} -> {'sinking' if dz > 0 else 'raising'} figure "
        f"{abs(dz):.3f} mm to hit {target:.2f}")
    if abs(dz) > 1e-9:
        for i, s in enumerate(subs):
            if i != bidx:
                s.apply_translation([0, 0, -dz])
    return dz, eng


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("figs", nargs="+")
    ap.add_argument("-o", "--outdir", required=True)
    ap.add_argument("--target", type=float, default=TARGET)
    ap.add_argument("--pitch", type=float, default=0.10)
    ap.add_argument("--scale", type=float, default=0.5)
    ap.add_argument("--faces", type=int, default=400000)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)

    import fast_simplification
    for src in a.figs:
        stem = os.path.splitext(os.path.basename(src))[0].replace("plate_", "")
        log(f"\n########## {stem} ##########")

        rep = os.path.join(a.outdir, f"{stem}_1_repaired.stl")
        GK.repair(src, rep)

        m = trimesh.load(rep, process=True)
        subs = shells(m)
        bidx = find_base(subs)
        log("  seating:")
        drop, eng = seat(subs, bidx, a.target)
        after = engagements(subs, bidx)
        ft = feet(subs, after)
        log(f"    after:  feet at {sorted(round(after[i],3) for i in ft)} mm "
            f"(all contacts {sorted(round(v,3) for v in after.values())})")
        seated = trimesh.util.concatenate(subs)
        seated.apply_translation([0, 0, -seated.bounds[0, 2]])
        sp = os.path.join(a.outdir, f"{stem}_2_seated.stl")
        seated.export(sp)

        wp = os.path.join(a.outdir, f"{stem}_3_welded.stl")
        RW.run(sp, wp, pitch=a.pitch, scale=a.scale)

        w = trimesh.load(wp, process=True)
        red = 1.0 - a.faces / len(w.faces)
        v, f = fast_simplification.simplify(np.asarray(w.vertices, dtype=np.float32),
                                            np.asarray(w.faces, dtype=np.int32),
                                            target_reduction=red)
        d = trimesh.Trimesh(vertices=v, faces=f, process=True)
        cc = sorted(trimesh.graph.connected_components(
            d.face_adjacency, nodes=np.arange(len(d.faces))), key=len, reverse=True)
        if len(cc) > 1:
            keep = np.zeros(len(d.faces), bool)
            keep[cc[0]] = True
            log(f"    dropped {len(cc)-1} simplifier flake(s), "
                f"{sum(len(c) for c in cc[1:])} faces")
            d.update_faces(keep)
            d.remove_unreferenced_vertices()
        d.apply_translation([0, 0, -d.bounds[0, 2]])
        dp = os.path.join(a.outdir, f"{stem}_4_final_{a.faces//1000}k.stl")
        d.export(dp)
        log(f"  FINAL {stem}: {len(d.faces):,} f, "
            f"{os.path.getsize(dp)/1e6:.1f} MB, extents "
            f"{np.round(d.extents, 3).tolist()}, min z {d.bounds[0,2]:.6f}")


if __name__ == "__main__":
    main()
