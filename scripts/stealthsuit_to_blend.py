#!/usr/bin/env python3
"""
Write a .blend of the assembled Stealth Suit with every shell as its own named object.

Two stages, because Blender cannot read our trimesh objects and trimesh cannot write
.blend:

  stage 1 (this venv)  split the STL into connected components and write ONE OBJ with
                       an `o <name>` line per shell (SKILL §2 compact writer, 3 dp)
  stage 2 (Blender)    import that OBJ with split-by-object, drop the import's own
                       rotation, and save the .blend

Run:  python3 scripts/stealthsuit_to_blend.py IN.stl -o OUT.blend [--labels a,b,c]
"""

import argparse
import os
import subprocess
import sys
import tempfile

import numpy as np

BLENDER_STAGE = r'''
import sys, bpy
argv = sys.argv[sys.argv.index("--") + 1:]
obj_path, blend_path = argv[0], argv[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
# forward_axis/up_axis Y/Z is the OBJ default and would tip the model on its face;
# ours is already in the project frame (Z up), so import it unrotated.
bpy.ops.wm.obj_import(filepath=obj_path, use_split_objects=True,
                      forward_axis="Y", up_axis="Z")
for o in bpy.context.scene.objects:
    o.select_set(False)
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("BLEND_OBJECTS %d" % len(bpy.context.scene.objects))
for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
    print("  %-24s %7d tris" % (o.name, len(o.data.polygons)))
'''


def compact_obj(objs, path):
    """SKILL §2 writer: named objects, 3 dp — 0.001 mm, finer than any printer."""
    out, off = [], 1
    for name, g in objs:
        out.append("o " + name)
        V = np.asarray(g.vertices)
        F = np.asarray(g.faces)
        out.append("\n".join("v %.3f %.3f %.3f" % tuple(p) for p in V))
        out.append("\n".join("f %d %d %d" % (a + off, b + off, c + off) for a, b, c in F))
        off += len(V)
    open(path, "w").write("\n".join(out) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--labels", default=None,
                    help="comma list, one per shell in descending face-count order")
    a = ap.parse_args()

    import trimesh
    m = trimesh.load(a.src, process=True)
    cc = sorted(trimesh.graph.connected_components(m.face_adjacency,
                                                   nodes=np.arange(len(m.faces))),
                key=len, reverse=True)
    labels = a.labels.split(",") if a.labels else []
    labels += [f"shell_{i}" for i in range(len(labels), len(cc))]

    objs = []
    for i, f in enumerate(cc):
        name = f"{i:02d}_" + labels[i].strip().replace(" ", "_").replace("+", "_")
        objs.append((name, m.submesh([f], append=True, repair=False)))
        print(f"  {name:<26} {len(f):>7,} tris")

    tmp = os.path.join(tempfile.mkdtemp(), "shells.obj")
    compact_obj(objs, tmp)
    print(f"wrote intermediate {tmp} ({os.path.getsize(tmp)/1e6:.1f} MB)")

    stage = os.path.join(os.path.dirname(tmp), "stage.py")
    open(stage, "w").write(BLENDER_STAGE)
    here = os.path.dirname(os.path.abspath(__file__))
    r = subprocess.run([os.path.join(here, "blender.sh"), "--background",
                        "--python", stage, "--", tmp, os.path.abspath(a.out)],
                       capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        sys.exit("blender failed")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
