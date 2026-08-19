# Setup (delete this file once you're done)

## 1. Put it in place

Unzip so these land at the folder you want as the project root — most likely
`WARHAMMER/`, with your existing kits under `WARHAMMER/TaU/`:

```
WARHAMMER/
├── CLAUDE.md
├── .gitignore
├── requirements.txt
├── .claude/skills/
│   ├── stl-miniature-assembly/SKILL.md
│   └── workshop-setup/{SKILL.md, doctor.py}
├── notes/
├── scripts/
└── TaU/          <- your existing kits, untouched
```

If you'd rather root at `TaU/` itself, move everything down one level and fix the last
section of `CLAUDE.md`, which references `TaU/` as a subfolder.

## 2. Let Claude do the rest

Open Claude Code in that folder and say:

> set up the workshop environment

The `workshop-setup` skill handles the venv, dependencies, finding your Blender,
permissions, git hygiene and a smoke test. It pauses to ask before four things: editing
your shell profile, `git init`, anything needing sudo, and removing macOS quarantine.

To check the environment yourself at any point:

```bash
python3 .claude/skills/workshop-setup/doctor.py
```

Read-only, standard-library only, safe to run before anything is installed.

## 3. What changed vs. your originals

The six model notes in `notes/` are **byte-identical copies** of yours. The assembly
skill is your original with four environment-specific edits, since those sections
described the old sandbox rather than your machine:

- **`.blend` row (§2)** — was "cannot be read"; now points at `scripts/blender.sh` to
  drive your real Blender.
- **30 MB upload cap (§2)** — removed as a constraint; the compact OBJ writer is kept
  as a nicety for git/sharing.
- **"Uploads silently fail" (§2)** — replaced with a new §2.1 on headless Blender
  invocation.
- **Performance limits (§7)** — the 0.32 mm voxel OOM and 2-minute bash cap were
  sandbox limits; rewritten as RAM-bound guidance with the old timings kept as
  reference points.

Everything else — the geometry recipes, the reinforcement method, the
metrics-that-lie section, the base table — is untouched. Worth a skim to confirm you
agree with the four edits before relying on them.

New files, none of which existed before: `CLAUDE.md`, `notes/00-INDEX.md`,
`scripts/render.py`, `scripts/blender.sh`, `.claude/skills/workshop-setup/`,
`requirements.txt`, `.gitignore`.

## 4. One thing to resolve

Your assembly skill's base table says the T'au Commander takes a **60 mm** round base;
the Coldstar note says **50 mm**. One is wrong, and the skill itself flags this exact
Commander/Crisis confusion as having caused a bad deliverable once. Worth pinning down
before the next Commander scale pass. It's called out in `CLAUDE.md` and
`notes/00-INDEX.md` so it doesn't get lost.
