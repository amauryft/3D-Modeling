#!/usr/bin/env python3
"""
Pack several STLs into one .blend as named objects, each in its own collection.

Generalises `stealthsuit_to_blend.py`, which only ever handled one mesh split by shell.
Two stages, because Blender cannot read trimesh objects and trimesh cannot write .blend:

  stage 1 (this venv)  write ONE OBJ with an `o <name>` line per object
  stage 2 (Blender)    import split-by-object, sort into collections, save

Objects keep the coordinates they have in the input files — pass meshes already in
their plate positions if you want the plate layout back.

  --split-shells   one object per connected shell, named <stem>__NN (91 objects on the
                   5-suit plate — good for working, cluttered for just looking)

Run:  python3 scripts/stls_to_blend.py a.stl b.stl -o out.blend [--split-shells]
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
# Ours is already in the project frame (Z up); the OBJ importer's Y-forward default
# would tip every object onto its face.
bpy.ops.wm.obj_import(filepath=obj_path, use_split_objects=True,
                      forward_axis="Y", up_axis="Z")

scene = bpy.context.scene
for o in list(scene.objects):
    o.select_set(False)
    group = o.name.split("__")[0]
    coll = bpy.data.collections.get(group)
    if coll is None:
        coll = bpy.data.collections.new(group)
        scene.collection.children.link(coll)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)

bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("BLEND_COLLECTIONS %d  OBJECTS %d" % (len(bpy.data.collections), len(scene.objects)))
for c in sorted(bpy.data.collections, key=lambda x: x.name):
    n = sum(len(o.data.polygons) for o in c.objects)
    print("  %-24s %2d object(s)  %8d tris" % (c.name, len(c.objects), n))
'''


def compact_obj(objs, path):
    """SKILL §2 writer: named objects at 3 dp — 0.001 mm, finer than any printer."""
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
    ap.add_argument("files", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--split-shells", action="store_true")
    a = ap.parse_args()

    import trimesh
    objs = []
    for f in a.files:
        stem = os.path.splitext(os.path.basename(f))[0].replace(" ", "_")
        m = trimesh.load(f, process=True)
        if a.split_shells:
            cc = sorted(trimesh.graph.connected_components(
                m.face_adjacency, nodes=np.arange(len(m.faces))), key=len, reverse=True)
            for i, idx in enumerate(cc):
                objs.append((f"{stem}__{i:02d}",
                             m.submesh([idx], append=True, repair=False)))
        else:
            objs.append((stem, m))
        print(f"  {stem:<26} {len(m.faces):>8,} tris"
              + (f" -> {len(cc)} shells" if a.split_shells else ""))

    tmp = os.path.join(tempfile.mkdtemp(), "objects.obj")
    compact_obj(objs, tmp)
    print(f"intermediate {tmp} ({os.path.getsize(tmp)/1e6:.1f} MB)")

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
    print(f"wrote {a.out} ({os.path.getsize(a.out)/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
