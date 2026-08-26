# T'au 3D-print workshop

Multi-part 3D-printable miniature kits (mostly Warhammer 40k T'au proxies), assembled,
posed, scaled, based and print-prepped for a Bambu A2L (FDM). Kits live under `TaU/`,
one folder per model.

## Read before touching geometry

1. `.claude/skills/stl-miniature-assembly/SKILL.md` — the working method. Loads
   automatically, but read it properly the first time; §1 (collaboration loop) and
   §5 (reinforcement) each encode mistakes that cost hours.
2. `notes/` — one file per model, with what was built, what the deliverable is, and
   what already went wrong. **Read the relevant model's note before starting work on
   it.** See `notes/00-INDEX.md`.

## The one rule that matters most

**The user places. Claude does the mechanical work.** A human in Blender is far faster
and more accurate at artistic placement than Claude guessing from renders. Do not try
to pose parts blind by nudging angles and re-rendering. As soon as the question becomes
"does this look right", hand it back.

Claude's jobs: exact registration, mirroring, numeric seating/levelling, gap analysis,
scale and base compliance, verified hidden reinforcement, verification renders.
User's jobs: pose, artistic placement, what looks right.

## The printer

**Bambu Lab A2L, 0.2 mm nozzle.** Bed **330 × 320 mm**, 325 mm of height. Read out of
the user's own Bambu project file (`Metadata/project_settings.config`:
`printer_settings_id = Bambu Lab A2L 0.2 nozzle`, `nozzle_diameter = ['0.2']`,
`printable_area = 330x320`), confirmed by the user 2026-08-25.

**0.2, not 0.4.** Everything printable is judged against one extrusion width, so getting
this wrong shifts every neck, wall and thin-feature verdict by a factor of two — in the
pessimistic direction, which quietly invents problems. A 0.8 mm neck is *four* extrusion
widths here, not two. Older notes that reason from a 0.4 mm nozzle predate this being
checked; their conclusions are all conservative rather than wrong.

The bed is big. Five 32 mm miniatures with 15 mm of clearance use under 130 mm of it —
plate layout is never the constraint on this machine.

## Environment

**First run on a machine, or anything broken: use the `workshop-setup` skill.** It
drives the whole bootstrap — venv, dependencies, locating Blender, permissions, git
hygiene, smoke test. Diagnose any time with:

```bash
python3 .claude/skills/workshop-setup/doctor.py
```

Once set up:

- Python: `source .venv/bin/activate` at the start of each shell. Deps in
  `requirements.txt` (trimesh, scipy, numpy, manifold3d, fast-simplification, matplotlib).
- Blender: **call the user's real install**, not `pip install bpy`.
  `scripts/blender.sh --background --python scripts/foo.py -- ARGS`.
  Set `BLENDER_BIN` if the wrapper can't find it. This is what makes `.blend` readable.
- Renders: `python3 scripts/render.py part.stl -o check.png --views front,back,side,iso`
  then **open the PNG and actually look at it** before claiming anything works.

Running locally means **no upload cap and no 2-minute job limit**. Work on the kit
files at full resolution and in place. The decimate-to-fit habit in the older notes
(Archerfish at 365k tris, Orca collapsed to 155k) was a delivery workaround, not a
requirement — those were viewing proxies. Full-res printing always used the original
kit parts.

## Frame conventions

**Z up, FRONT = +Y, model's RIGHT = +X.** State the frame in every render title.
Confirm front/back from the geometry itself (face lenses and chest panelling vs engine
intakes), never from assumption — getting this backwards has wasted real time here.

T'au legs are **digitigrade**: knee leads forward, shin sweeps back, hoof planted with
a heel spur trailing. A human-style forward knee bend reads instantly wrong.

## Standing rules

- **Measure before reinforcing.** Usually it is not needed. Erosion test first
  (SKILL §5). Overlapping shells fuse fine in the slicer.
- **Never add fillets to the Coldstar Commander again.** Measured: every joint neck is
  ≥1.6 mm and there is essentially no hidden void at the seams. A previous round of
  visible fillets was rejected by the user. See `notes/Coldstar-Commander-notes.md`.
- **Never do a global morphological closing** to make fillets — it fills panel lines
  and destroys surface detail.
- **Boolean union fails on these kits** — parts are open shells, not closed volumes.
  Multi-shell overlap slices fine. For a genuinely watertight solid, voxel-remesh, and
  remember `mc.apply_transform(vg.transform)` (marching-cubes output is in voxel-index
  units, not mm). Easy to forget; has been forgotten.
- **To split a plate into figures: weld first (`process=True`), then isolate by
  connected shell / nearest base-centroid. Never a bounding-box crop.** A 25 mm base is
  wider than the per-figure X slot and staggered bases overlap — a crop slices bases and
  arms. This produced one busted deliverable already.
- **Welded geometry: delete or deform, never cut-and-repose.** These kits are hollow
  shells with no interior, so any cut opens a mouth on *both* sides and closing it means
  inventing geometry — a collar, a cap, a lid. Every invention reads as one (StarSythe
  shoulder: four passes, all rejected; see `notes/StarSythe-notes.md`). What *does* work
  on welded geometry: **deleting** a feature and plugging the scar (the StarSythe rock,
  one pass, invisible) and measuring anything at all. If a welded part must be *moved*,
  the user cuts it in Blender at the right place and hands it back — then Claude seats,
  verifies and print-preps it. That loop has been one pass every time it was used.
- **A graded twist is not a free alternative to cutting.** It opens no boundary, but it
  shears everything inside the ramp band — including rigid sub-objects and any separate
  shell that straddles the band. On the StarSythe 15° twist, 19 % of the body shell fell
  in the band and back-mounted tanks bent by up to 6.6 mm at the far edge, while the two
  detached shells (spanning z 22.8–47.1 and 18.7–53.3) were rotated rigidly and so no
  longer matched the torso below z 40. **Before twisting, check the band for rigid
  features and for shells that cross it.** On a hard-surface mech there usually are some,
  which means cutting — by the user — is the honest answer. A seam you can see beats
  shear you cannot.
- **Paired parts must be true mirrors** (`apply_scale([-1,1,1])` + `.invert()`), not
  rotated copies, and mirrored across the *body's* plane, not the world axis — posed
  models have yaw. Users notice immediately.
- **Base size is the regulated thing; model height is not.** Taller than stock is legal
  (true line of sight makes a tall model easier to shoot — self-penalising).
- **Verify base size by web search against the kit's own contents list**, not by
  reasoning from a related unit. Commander ≠ Crisis; that exact mix-up caused a wrong
  deliverable.

## Keeping notes current

After any build that produces a deliverable or teaches something, update the model's
file in `notes/` — what was built, the exact output filename, and any dead end worth
not repeating. These notes are the reason this project doesn't re-learn the same
lessons; treat writing them as part of the task, not an afterthought. If a lesson is
general rather than model-specific, put it in the skill instead.

## Layout

```
CLAUDE.md                  this file
.claude/skills/
  stl-miniature-assembly/  the working method — read before touching geometry
  workshop-setup/          environment bootstrap + doctor.py diagnostic
notes/                     per-model build notes  <- read the relevant one first
scripts/                   render.py, blender.sh, plus per-model build scripts
TaU/                       the kits themselves (gitignored — large binaries)
```

## Saving models to Google Drive

Drive is mounted locally at
`~/Library/CloudStorage/GoogleDrive-amauryft@gmail.com/My Drive/` — kit files live under
`TAU ARMY/<Model>/`. **Copy files in with `cp`**, never the Drive MCP upload tool: that
one base64s the whole STL into context and a 100 MB kit file will not fit.

**Naming convention for anything Claude saves there:**

```
[Name]_[major].[minor]_claude_[operation].stl
```

e.g. `StarSythe_1.1_claude_seat-and-scale.stl`, `Commander_1.1_claude_base-fix.stl`.
Major = model lineage (bump only when the source model changes), minor increments once
per Claude operation, operation is a short kebab-case description. Check the folder for
the highest existing minor and increment. Local working files under `TaU/` keep their
existing project names — this applies to Drive only. Record the exact Drive filename in
the model's `notes/` file alongside the local path.
