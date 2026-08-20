#!/usr/bin/env python3
"""Swap the Coldstar Commander plate's 50 mm base for the correct 60 mm one.

Kit contents for the GW T'au Commander box (XV85 Enforcer / XV86 Coldstar) read
"77 components ... and one Citadel 60mm Round base". The plate shipped with a
50 mm disc, which was the Crisis Battlesuit size. See notes/Coldstar-Commander-notes.md.

The base is a plain flat cylinder (r=25, h=3, 160 sections, 640 tris) sitting alone
at Y 60.8-110.8 on the plate; every other part is in Y 6-54.8. So it can be lifted
out by bbox and replaced without touching any geometry.
"""
import sys
import numpy as np
import trimesh

SRC = "TaU/coldstar_print/Coldstar_PLATE1_body.stl"
OUT = "TaU/coldstar_print/Coldstar_PLATE1_body_60mm.stl"
BASE_OUT = "TaU/coldstar_print/ColdstarBase_60mm.stl"

OLD_R, NEW_R, H, SECTIONS = 25.0, 30.0, 3.0, 160
MARGIN = 6.0            # plate margin the original layout uses
BED = 256.0             # Bambu A2L

m = trimesh.load(SRC, process=False)
V, F = np.asarray(m.vertices), np.asarray(m.faces)

# --- locate the old base by its own shell, then by bbox -----------------------
w = trimesh.load(SRC, process=True)
discs = [s for s in w.split(only_watertight=False)
         if len(s.faces) == 640 and np.allclose(s.extents, [2 * OLD_R, 2 * OLD_R, H], atol=1e-2)]
if len(discs) != 1:
    sys.exit(f"expected exactly one 50 mm disc, found {len(discs)}")
lo, hi = discs[0].bounds
print(f"old base  bounds X {lo[0]:.2f}..{hi[0]:.2f}  Y {lo[1]:.2f}..{hi[1]:.2f}  Z {lo[2]:.2f}..{hi[2]:.2f}")

inside = np.all((V >= lo - 1e-3) & (V <= hi + 1e-3), axis=1)
drop = inside[F].all(axis=1)
print(f"dropping {drop.sum()} faces (expect 640)")
if drop.sum() != 640:
    sys.exit("bbox selection did not isolate the disc cleanly — aborting")

kept = trimesh.Trimesh(vertices=V, faces=F[~drop], process=False)
kept.remove_unreferenced_vertices()

# --- new 60 mm disc, bottom-left corner pinned to the old one ----------------
disc = trimesh.creation.cylinder(radius=NEW_R, height=H, sections=SECTIONS)
disc.apply_translation([lo[0] + NEW_R, lo[1] + NEW_R, H / 2.0])
print(f"new base  bounds X {disc.bounds[0][0]:.2f}..{disc.bounds[1][0]:.2f} "
      f" Y {disc.bounds[0][1]:.2f}..{disc.bounds[1][1]:.2f}  "
      f"diam {disc.extents[0]:.2f} x {disc.extents[1]:.2f} x {disc.extents[2]:.2f}")

# --- guard: the enlarged disc must not land on any other part ----------------
others = kept.vertices
hit = others[(others[:, 0] <= disc.bounds[1][0]) & (others[:, 1] >= disc.bounds[0][1])]
if len(hit):
    sys.exit(f"enlarged base overlaps {len(hit)} vertices of other parts — re-layout needed")
print("clearance: no other part inside the new base footprint")

out = trimesh.util.concatenate([kept, disc])
out.export(OUT)
disc.export(BASE_OUT)

e = out.extents
print(f"\n{OUT}\n  {len(out.faces)} tris, footprint {e[0]:.2f} x {e[1]:.2f} x {e[2]:.2f} mm")
print(f"  A2L bed {BED:.0f}x{BED:.0f}: {'FITS' if e[0] < BED and e[1] < BED else 'DOES NOT FIT'} "
      f"({BED - e[0]:.1f} mm spare in X, {BED - e[1]:.1f} mm in Y)")
print(f"{BASE_OUT}\n  standalone 60 mm base, {len(disc.faces)} tris")
