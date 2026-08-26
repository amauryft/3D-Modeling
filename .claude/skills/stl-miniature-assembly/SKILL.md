---
name: stl-miniature-assembly
description: Assemble, pose, scale, base and print-prep multi-part 3D-printable miniature kits (Warhammer/Tau/wargaming STLs) using trimesh in Python. Use when working with STL/OBJ/3MF model parts — fitting pieces to each other, mirroring parts for the opposite side, posing limbs at ball joints, transferring a user's Blender placement back into code, adding bases, checking scale/base legality, or reinforcing joints for printing. Triggers on: STL, OBJ, 3MF, miniature, battlesuit, kitbash, pose the model, mirror the part, attach the arm, put it on a base, is it print-ready, reinforce the joints.
---

# Multi-part miniature assembly (STL kitbashing)

Hard-won from a full T'au XV86 Coldstar Commander build. Read the
**Collaboration loop** and **Reinforcement** sections before touching geometry —
both encode mistakes that cost hours.

---

## 1. The collaboration loop — the single most important lesson

**The user places. You do the mechanical work.** A human in Blender is far faster
and more accurate at artistic placement than you are guessing from renders. Trying
to pose parts blind by nudging angles and re-rendering is slow and frustrating for
everyone. Push placement to the user as soon as the task becomes "does this look
right".

The loop that worked:

1. You export parts in assembled positions as **OBJ with named objects**.
2. User opens in Blender (import with **"Split by Object"** ticked), poses/orients, exports OBJ back.
3. You parse by `o` lines and **register exactly** (see §3.1). Vertex order survives
   the round-trip, so registration is exact, not approximate.
4. You do: mirroring, seating, levelling, base fitting, reinforcement, verification.

**Your jobs:** exact registration, numeric seating/settling, mirroring, gap analysis,
scale/base compliance, hidden reinforcement, verification renders.
**User's jobs:** pose, artistic placement, what looks right.

---

## 2. File format handling

| Format | Notes |
|---|---|
| **OBJ** | Best exchange format. Blender imports natively; use "Split by Object". Parse `o` lines yourself. |
| **STL** | Fine for single deliverables. No object names — but *concatenation order is preserved*, so known face counts can be sliced back out (§3.4). |
| **3MF** | Keeps named objects, but **Blender does NOT import 3MF natively**. Don't send it as the editable format. |
| **GLB** | Blender-native, compact, keeps names — but user must **uncheck "+Y Up"** on import or it arrives rotated 90°. |
| **.blend** | **Readable when run locally** — drive the user's own Blender binary (`scripts/blender.sh`, see §2.1). Do *not* rely on `pip install bpy`; the pip build's version must match the file's, and the user's install already has their addons/prefs. If Blender isn't reachable, fall back to asking for OBJ/STL. |

**No upload cap when running locally.** The old 30 MB ceiling (and the decimate-to-fit
habit that came with it) does not apply — read and write the kit STLs at full
resolution, in place. Keep the compact writer below anyway for anything that goes
into git or gets sent elsewhere: 3-decimal precision is ~2.5× smaller than trimesh's
default writer, and 0.001 mm is far finer than any printer resolves.

```python
def compact_obj(objs, path):          # objs = [(name, trimesh.Trimesh), ...]
    out=[]; off=1
    for name,g in objs:
        out.append("o "+name)
        V=np.asarray(g.vertices); F=np.asarray(g.faces)
        out.append("\n".join("v %.3f %.3f %.3f"%tuple(p) for p in V))
        out.append("\n".join("f %d %d %d"%(a+off,b+off,c+off) for a,b,c in F))
        off+=len(V)
    open(path,"w").write("\n".join(out)+"\n")
```

### 2.1 Driving Blender headlessly

Call the user's real install, not a pip `bpy`:

```bash
scripts/blender.sh --background --python scripts/whatever.py -- ARGS
```

`--` separates Blender's args from the script's; read them with
`sys.argv[sys.argv.index("--")+1:]`. This gives the user's actual Blender version, so
`.blend` files open, and STL/OBJ import-export match what they see in the GUI.

---

## 3. Core geometry recipes

### 3.1 Exact registration (Kabsch, reflection allowed)

Use when the user returns a file and you need the precise rigid transform, or to
transfer a fitted relationship (e.g. "hip↔thigh") onto another copy.

```python
def kabsch(src, dst):                 # same vertex ORDER required
    A=src-src.mean(0); B=dst-dst.mean(0)
    U,S,Vt=np.linalg.svd(A.T@B)
    R=Vt.T@U.T                        # do NOT force det=+1
    return R, src.mean(0), dst.mean(0)
```

- **Allowing `det(R) = -1` is a feature**: it recovers the *mirrored* copy for free.
- After applying a reflective transform, call `mesh.invert()` to fix winding.
- Verify with RMS — it should be ~0.0000 if order survived. If not, fall back to ICP.

### 3.2 Mirroring for the opposite side

The second of a symmetric pair must be **true mirrored geometry**, not a rotated
copy. Users notice immediately.

```python
def mirrorX(m):
    c=m.copy(); c.apply_scale([-1,1,1]); c.invert(); return c
```

**Mirror across the *body's* plane, not the world axis** — a posed model usually
has yaw, so world-X mirroring puts the twin subtly wrong.

### 3.3 Finding ball joints (Hough sphere fit)

Ball sockets are everywhere in battlesuit kits. Sphere centre from face centres +
normals, voting over candidate radii:

```python
def hough_sphere(mesh, sign, Rlo, Rhi, sel=None):
    """sign=-1 convex ball (c - R*n); sign=+1 concave cup (c + R*n)"""
    c=mesh.triangles_center; n=mesh.face_normals
    if sel is not None: c,n = c[sel],n[sel]
    best=None
    for R in np.arange(Rlo,Rhi+0.01,0.5):
        P=c+sign*R*n
        uniq,inv,cnt=np.unique(np.round(P,0),axis=0,return_inverse=True,return_counts=True)
        k=np.argmax(cnt)
        if best is None or cnt[k]>best[0]: best=(cnt[k],R,P[inv==k].mean(0))
    return best                        # (votes, R, centre)
```

**Ball joints constrain position only — orientation IS the pose.** To attach an arm,
translate its cup centre onto the ball centre and leave rotation alone.

### 3.4 Splitting a merged mesh back into parts

Three techniques, cheapest first:

**(a) Known face counts.** Concatenation order survives OBJ/STL round-trips:
```python
mask=np.zeros(len(M.faces),bool); mask[off:off+n]=True
part=M.submesh([mask],append=True)
```

**(b) Cumulative face-area signature** — identify known parts inside a merged mesh
in O(1) per test (a naive per-face scan takes minutes; this takes seconds):
```python
a=M.area_faces; cs=np.concatenate([[0],np.cumsum(a)])
# part matches at offset if cs[off+n]-cs[off] ≈ part.area_faces.sum()
```

**(c) Contiguous face-index runs** inside a spatial box — isolates one object.
Blender writes objects sequentially, so **the last block is the last object**.

### 3.5 Levelling feet / seating on a surface

Iterate: rotate the high leg about its hip joint, re-flatten the sole, repeat.
One pass is not enough — flattening changes the height.

```python
for _ in range(10):
    if abs(zA-zB) < 0.03: break
    # rotate higher leg about hip pivot -> re-flatten sole -> re-measure
```

Sole flattening = minimal rotation mapping the sole's plane normal (SVD of the
lowest ~18% of vertices) onto `[0,0,-1]`, applied about the ankle.

---

## 4. Always verify with renders

You cannot see the model. Render before claiming anything, then actually open the PNG
and look at it. `scripts/render.py` wraps the recipe below — `python3 scripts/render.py
part.stl -o out.png --views front,back,side,iso` — but the recipe is here so you can
inline it when you need something custom (colour-coding, zoomed detail, overlays).
Painter's algorithm is enough and needs no GPU:

```python
tri=m.vertices[m.faces]
order=np.argsort(tri[:,:,1].mean(1))          # depth sort
n=m.face_normals; L=np.array([0.35,-0.5,0.79]); L/=np.linalg.norm(L)
s=np.clip(np.abs(n@L),0,1)*0.55+0.35          # lambert-ish shading
ax.add_collection(PolyCollection(tri[order][:,:,[0,2]],
    facecolors=np.clip(np.column_stack([0.6*s+0.15]*3),0,1)[order], edgecolors='none'))
```

- **Colour-code new parts** — this is how you and the user both spot errors fast.
- Render **front / back / side / 3-quarter**, and zoomed detail at the joint you changed.
- Clip RGB to 0–1 or matplotlib raises.
- **Establish front/back explicitly and state it in every title.** Getting this
  backwards wasted a lot of time: the legs were posed facing −Y while the head faced +Y.
  Confirm from the geometry itself (face lenses, chest paneling vs engine intake).

---

## 5. Reinforcement — read this before adding any material

**First: measure whether it's needed. Usually it is not.**

Overlapping shells union cleanly in the slicer. Parts that visibly interpenetrate
are already solid. Prove it with an erosion test rather than assuming:

```python
G=np.asarray(M.voxelized(pitch=0.4).fill(method='orthographic').matrix)
E=ndimage.binary_erosion(G,iterations=2)      # 0.8 mm
lab,n=ndimage.label(E)                        # still 1 fragment => all necks >= ~1.6 mm
```

### Metrics that lie

**"Engagement %"** (fraction of a part's vertices within 1 mm of its neighbour)
reads LOW for solidly-joined large parts, simply because most of a big part is far
from the seam. It does **not** indicate tangential contact. Trusting it produced a
whole round of unnecessary, visible fillets.

**Bounding-box unchanged ≠ invisible.** A bead can bulge badly in a shallow crevice
without moving the bbox by a micron.

**A voxel metric finer than its own pitch is not a measurement.** `G & (edt <= 0.2)`
— "material thinner than one extrusion" — returns exactly 0.0 mm³ on every
model when the lattice pitch is 0.25 mm, because the smallest non-zero distance an
interior cell can have IS the pitch. It read a clean 0.0 on the Ghostkeel and on the
Stealth Suit and meant nothing either time. Measure thinness by *opening* (no ball of
radius t/2 fits inside), and never ask a lattice about features under ~2 of its cells.

**Nearest-neighbour distance between two point samples has a floor.** Two independent
random samples of the *same* surface sit about one sample spacing apart — ~0.7 mm at
6 k samples on a 60 mm figure — so a point-to-point residual can never read zero, even
for a bit-identical copy. It once scored a figure 0.71 mm away from itself. Use it to
*locate* a best fit (fast, and the floor is constant), then re-measure the residual
point-to-**surface**, both directions, which has no floor. See `scripts/pose_match.py`.

**Pitch has to scale with the model.** 0.25 mm on a 105 mm Ghostkeel is not 0.25 mm on
a 32 mm mini — it is three times coarser in relative terms, and coarse voxels merge
what fine ones separate. The Stealth Suit's welded solid read "one fragment down to a
2.4 mm neck" at 0.25 mm pitch and "splits at 1.6 mm" at 0.08 mm. The finer answer is
the true one.

### If reinforcement is genuinely needed: strictly-hidden method

Anything centred *on* a seam protrudes into the crevice and will be seen. Instead:

1. Voxel-fill the original, `fill(method='orthographic')` — its 6-axis rule
   conveniently marks occluded pockets as filled.
2. `SAFE = binary_erosion(G, 1)` — everything here is ≥1 voxel inside the
   material-or-hidden-pocket envelope and **cannot reach a visible surface**.
3. Seat candidates along the crevice bisector `w = -(nA+nB)`; skip if `|w| < 0.30`
   (anti-parallel = already solid face-to-face). Push **0.8–1.4 mm deep**, not 0.35.
4. Per bead, **shrink the radius** (0.9 → 0.4) until *all* icosphere surface
   directions also test inside SAFE. Drop it if nothing fits.
5. Buried beads can be 20-face icosahedra — appearance is irrelevant and it keeps
   the file under the size cap.

Verify: bbox delta must be 0.000000, and side-by-side zoom renders must be
indistinguishable.

**Never do a global morphological closing to make fillets** — it fills panel lines
and destroys surface detail.

---

## 6. Warhammer 40k scale and base reference

**Base size is the regulated thing. Model height is not.** Datasheets and
tournaments specify base size; there is no legal maximum height.

| Unit | Base |
|---|---|
| T'au Commander (XV85 Enforcer / XV86 Coldstar) | **60 mm round** |
| XV8 Crisis Battlesuits | **50 mm round** |
| Tau Fire Warriors / Pathfinders | 25 mm round |
| Ghostkeel | 105×70 mm oval |
| Riptide | 120×92 mm oval |

Commander ≠ Crisis — this specific mix-up caused a wrong deliverable. **Verify base
size by web search against the kit's own contents list** ("N components and one
Citadel 60 mm Round base") rather than reasoning from a related unit.

Reference heights: Coldstar Commander ≈ 89 mm; Crisis suit ≈ 60–70 mm.

**Taller-than-stock is legal and uncontroversial** — 40k uses true line of sight, so
a taller model is *easier* to see and shoot, i.e. self-penalising. "Modelling for
advantage" concerns target models made unusually *short*.

### Fitting a model to a base

```python
# minimum enclosing circle of the sole contact points
r=minimize(lambda c: np.max(np.linalg.norm(feet[:,:2]-c,axis=1)), c0, method="Nelder-Mead")
```
Aim for ~3 mm clearance per side. Limbs and weapons overhanging the base edge are
normal and legal. If the stance is too wide, rotate each leg group inward about its
hip ball (see §3.5), then re-level.

**Scale the figure but keep the base true size** by scaling about a pivot at the
base's top-surface centre — the feet stay planted:
```python
piv=np.array([base_cx, base_cy, base_top_z])
Fs.vertices=(np.asarray(F.vertices)-piv)*S+piv
```
Solve S from the target: `S = (TARGET_H - (base_top - sink)) / (fig_top - feet_bottom)`.

Clip stray geometry below the base underside or it inflates the height and makes
the model rock:
```python
trimesh.intersections.slice_mesh_plane(F, plane_normal=[0,0,1], plane_origin=[0,0,0], cap=False)
```

---

## 7. Performance and memory limits

- **Voxel pitch is now RAM-bound, not capped.** The old sandbox OOM-killed at 0.32 mm
  (~14 M voxels) on an 87 mm model; locally that ceiling is whatever the machine has.
  Cost scales as pitch⁻³ — measure with `free -g` and start coarse (0.5 mm) before
  committing to a fine pass. Reference timings from the old box: 0.4 mm (7.3 M) ~75 s,
  0.5 mm (3.7 M) ~55 s; local runs should beat these.
- **Long jobs are fine** — no 2-minute wall. Still write real `.py` files rather than
  heredocs (re-runnable, diffable, and they belong in `scripts/`), and for anything
  over a few minutes background it with `nohup … &` and poll the log so the session
  stays responsive.
- `mesh.split()` on an unwelded STL is catastrophically slow (every triangle
  becomes its own shell). **Load with `process=True` (the default) to weld first**;
  use `process=False` only when you must preserve vertex order.
- Boolean union fails on these kits — parts are open shells, not closed volumes.
  Multi-shell overlap slices fine. For a genuinely watertight solid use voxel remesh,
  and remember `mc.apply_transform(vg.transform)` — marching-cubes output is in
  voxel-index units, not mm.

---

## 8. Kit-specific notes (T'au / Coldstar family)

- Frame convention: **Z up, FRONT = +Y, model's RIGHT = +X**.
- Legs are **digitigrade**: knee leads forward, shin sweeps *back*, hoof planted with
  heel spur trailing. A human-style forward knee bend reads instantly wrong.
- Hip piece is used **×2, mirrored**. Ball into the waist side socket, notch faces
  **outward**, long flat face points **front** — that face is where the thigh mounts.
- The Coldstar kit has **no upper arm part**; model a tube (collar rings top and
  bottom, recessed panel band, slight taper) and let the shoulder cowl cover down
  over it.
- Backpack is **paired**: ×2 mirrored thruster wings in an up-and-out V, ×2 air
  intakes, ×2 engine bells. Check reference photos for what is doubled — single
  copies of paired parts is an easy miss.
