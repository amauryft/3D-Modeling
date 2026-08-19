---
name: workshop-setup
description: Bootstrap and repair the T'au workshop's local environment — Python venv, geometry dependencies (trimesh/scipy/manifold3d), locating and wiring up the user's Blender install, script permissions, git hygiene for a repo full of large STLs, and an end-to-end smoke test. Use this skill whenever the user asks to set up, install, configure, bootstrap, or initialise the project, when they say the environment is broken or a script won't run, when imports fail, when Blender can't be found or BLENDER_BIN is unset, on a fresh clone or a new machine, or any time a geometry task fails for what looks like an environment reason rather than a geometry reason. Also use it proactively before the first real build in a session if you have any doubt the environment is ready.
---

# Workshop setup

Gets a fresh checkout from "just unzipped" to "can render a kit STL and drive Blender
headlessly", in one pass, without the user typing commands.

**Default posture: do the work.** The user asked for this to be handled for them. Run
the steps, fix what's broken, and only stop at the four confirm points marked
**[ASK]** below — those change things outside this folder or are expensive to undo.
Everything else, just do.

**Re-run the doctor after every fix.** Do not assume a step worked because the command
exited 0; pip in particular can "succeed" while installing nothing useful.

---

## 0. Orient

```bash
pwd && ls
```

You need to be at the project root — the folder containing `CLAUDE.md`, `notes/`,
`scripts/`, and ideally the kit folders (`TaU/`). If you're one level off, `cd`. If
`CLAUDE.md` is nowhere nearby, stop and ask where the project lives rather than
scaffolding a new one.

## 1. Run the doctor

```bash
python3 .claude/skills/workshop-setup/doctor.py
```

Read-only, standard library only, safe to run at any time. It prints PASS / WARN /
FAIL for every prerequisite with a suggested fix, and finds the project root itself if
you run it from elsewhere. `--json` if you want to parse it.

Work the FAILs top to bottom. WARNs are judgement calls — `venv` and `git` warnings are
worth fixing, a `kits` warning just means the STLs aren't in place yet.

## 2. Python and virtualenv

Need ≥ 3.10. If the doctor reports an older interpreter, check whether a newer one
exists (`ls /usr/bin/python3.*`, `brew list | grep python`, `py -0p` on Windows) before
suggesting an install.

Create and activate a venv unless the user has said they don't want one:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
```

**The venv only persists inside a single shell.** Each `bash` tool call may start
fresh, so prefix subsequent commands with `source .venv/bin/activate && …` rather than
activating once and assuming it sticks. Verify with `which python3` — it must point
inside `.venv`.

## 3. Dependencies

```bash
source .venv/bin/activate && pip install -r requirements.txt
```

Then re-run the doctor and confirm `packages` flips to PASS.

**If pip refuses with `externally-managed-environment` (PEP 668)** — that is Debian /
Ubuntu / Homebrew protecting the system interpreter. The correct fix is the venv from
step 2, not `--break-system-packages`. Only reach for that flag if the user has
explicitly declined a venv, and tell them it writes into the system Python.

**If a single package fails to build:**

- `rtree` — needs libspatialindex on some distros: `sudo apt install libspatialindex-dev` **[ASK]** (sudo).
- `manifold3d` — no wheel for some Python/arch combos. **Not a blocker.** This project's
  own notes record that boolean union fails on these kits anyway (open shells, not
  closed volumes); the working method is voxel remesh. Note it and move on.
- `fast-simplification` — decimation only, used for viewing proxies. Also not a blocker.

Anything else failing, read the actual compiler error rather than retrying blindly.

## 4. Blender

The whole point of running locally is using the user's real Blender, so `.blend` files
open and versions match. **Never `pip install bpy`** — that installs a second,
different Blender as a Python module and reintroduces the exact version mismatch this
setup exists to remove.

The doctor searches `BLENDER_BIN`, `PATH`, and the usual install locations. If it
found one but `BLENDER_BIN` is unset, verify it first:

```bash
scripts/blender.sh --version
```

Then persist it. **[ASK]** before editing a shell profile — that is a change outside
this folder:

```bash
echo 'export BLENDER_BIN="/path/to/blender"' >> ~/.zshrc    # or ~/.bashrc
```

If the doctor found nothing, search before giving up:

```bash
ls -d /Applications/Blender*.app 2>/dev/null          # macOS
find / -name "blender" -type f -maxdepth 6 2>/dev/null | head   # slow, last resort
```

Platform notes:

- **macOS** — the binary is *inside* the bundle: `/Applications/Blender.app/Contents/MacOS/Blender`.
  If it's quarantined, `xattr -d com.apple.quarantine /Applications/Blender.app` **[ASK]**.
- **Windows** — `blender.sh` is bash; run it under WSL or Git Bash, or call
  `blender.exe` directly. Under WSL, a Windows Blender can't read `/home/...` paths
  cleanly — prefer a Linux Blender inside WSL if the kits live there.
- **Flatpak/snap** — the wrapper handles both, but sandboxed builds may not see paths
  outside `$HOME`. If a headless script can't find its input file, that's why.

Confirm headless execution actually works, not just that the binary reports a version:

```bash
scripts/blender.sh --background --python-expr "import bpy; print('BPY OK', bpy.app.version_string)"
```

**Blender's bundled Python is not the project venv.** Scripts run *inside* Blender get
`bpy` and none of the venv packages; scripts run outside get trimesh and no `bpy`.
Don't try to pip install into Blender's interpreter to bridge them — pass data between
the two as files instead.

## 5. Script permissions

```bash
chmod +x scripts/render.py scripts/blender.sh
```

## 6. Git **[ASK]**

Optional, and worth explaining before doing: the value is versioning the build scripts,
not the meshes. Confirm with the user before `git init`.

**The landmine:** this folder can hold gigabytes of STLs. Never run `git add .` without
first proving `.gitignore` is doing its job:

```bash
git check-ignore -v TaU/<some>.stl        # must print a matching rule
git status --short | wc -l                 # sanity-check the count
git status --short | head -20              # eyeball what would be staged
```

If STLs appear in `git status`, stop and fix `.gitignore` first. Committing them once
bloats the repo permanently — history keeps the blobs even after a later delete.

If the doctor reports binaries already tracked, offer `git rm --cached` (keeps the
files on disk, drops them from the index) or migration to git-lfs. Don't rewrite
history unless the user explicitly asks.

## 7. Smoke test

Two things must actually work. Use a real kit file — the doctor names the smallest STL
it found as a candidate.

```bash
source .venv/bin/activate && python3 scripts/render.py TaU/<candidate>.stl \
    -o /tmp/smoke.png --views front,side,iso
```

**Then open `/tmp/smoke.png` and look at it.** A PNG existing is not a passing test;
this project's convention is that you verify renders visually before claiming anything
works. Check the reported bbox is a plausible size in mm and the shape isn't empty or
inside-out.

Then the Blender path from step 4, if it hasn't been run yet.

## 8. Re-run the doctor and report

```bash
python3 .claude/skills/workshop-setup/doctor.py
```

Report back:

- what's now passing,
- anything still WARN or FAIL and whether it actually blocks work (a missing
  `manifold3d` does not; a missing Blender does),
- exactly what was changed outside this folder (profile lines added, system packages
  installed) so the user knows what to undo,
- the one command they need to remember: `source .venv/bin/activate`.

Then point them at `notes/00-INDEX.md` for where the model work stands, and mention the
unresolved 50 mm vs 60 mm Commander base discrepancy flagged in `CLAUDE.md` if it's
still open.
