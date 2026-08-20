# Model notes — index

One file per model. **Read the relevant one before starting work on that model.**
Update it after any build that produces a deliverable or teaches something.

| Model | Note | Status | Base |
|---|---|---|---|
| **Coldstar Commander** (XV86) | `Coldstar-Commander-notes.md` | ✅ finished — plates `Coldstar_PLATE1_body_60mm.stl` + `Coldstar_PLATE2_limbs.stl`; 92 mm variant `Commander_92mm_60mmBASE_CLEAN.stl` | **60 mm round** ✅ resolved |
| **Pathfinder squad** ×10 | `Pathfinder-squad-notes.md` | ✅ finished — plates A + B, heads fixed, launcher & ions removed | 25 mm round |
| **StarSythe** (Crisis-suit proxy) | `StarSythe-notes.md` | ✅ arms seated + scaled — `StarSythe_SEATED_50mmBASE.stl`; variants: `StarSythe_REPOSED_TARGETLOCK_50mmBASE.stl`, `StarSythe_MIRRORED_50mmBASE.stl`, `StarSythe_MIRRORED_REPOSED_50mmBASE.stl`, `StarSythe_MIRRORED_ARMTUCK_50mmBASE.stl`, `StarSythe_MIRRORED_BOTHARMS_50mmBASE.stl`; **twist + no rock** `StarSythe_TWIST_NOROCK_50mmBASE.stl`; head swap parked (`StarSythe_HEAD_CLEAN_50mmBASE.stl`) | **50 mm round** ✅ resolved |
| **Crisis Battlesuit** (XV8) | `CrisisBattlesuit-build-notes.md` | ✅ plate ready — `CrisisBattlesuit_FULL_plate.stl` | 50 mm round |
| **Archerfish** (XV88 Broadside) | `Archerfish-assembly-notes.md` | ✅ assembled, shoulder rail rifles | not recorded |
| **Orca / Scorpionfish** dropship | `Orca-assembly-notes.md` | ✅ assembled + base/socket | 120×92 mm oval |
| **Ion Rifle** (scratch-modelled) | `IonRifle-model-notes.md` | ✅ modelled, 28 mm; physical kitbash planned | n/a (part) |

## Open threads

- **Archerfish** — hands omitted (open wrist sockets); other loadouts, 4-arm, braced
  legs and alternate heads all still buildable with the same pipeline.
- **Ion rifles** — 3 printed rifles to be physically kitbashed onto the 3 rail
  Pathfinders (trim the rail rifle, glue the ion rifle into the moulded hands).
- **Cadre Fireblade** — not owned. Candidate proxy identified on Cults3D; 40 mm base.
- **Orca full-size** — `Orca_SHIP_socket.stl` is the whole 397 mm ship in one piece and
  only prints as-is scaled down. Full-size needs the belly socket cup as a separate
  glue-on adapter.

## Skill provenance — four edits vs. the original assembly skill

`.claude/skills/stl-miniature-assembly/SKILL.md` is the original working method with
four environment-specific changes, made because those sections described the old
sandbox rather than this machine. Everything else — the geometry recipes, the
reinforcement method, the metrics-that-lie section, the base table — is untouched.
**Worth a skim to confirm you agree with these before relying on them.**

| § | Was | Now |
|---|---|---|
| §2 — `.blend` row | "cannot be read" | points at `scripts/blender.sh` to drive the real Blender |
| §2 — 30 MB upload cap | a hard constraint | removed; the compact OBJ writer is kept as a nicety for git/sharing |
| §2 — "uploads silently fail" | sandbox failure mode | replaced by a new §2.1 on headless Blender invocation |
| §7 — performance limits | 0.32 mm voxel OOM, 2-minute bash cap | rewritten as RAM-bound guidance, old timings kept as reference points |

Running locally there is **no upload cap and no 2-minute job limit** — work on kit files
at full resolution and in place. The decimate-to-fit habit in the older notes
(Archerfish at 365k tris, Orca collapsed to 155k) was a delivery workaround, not a
requirement; those were viewing proxies. Full-res printing always used the original
kit parts.

*(Recorded here when `SETUP.md` was removed after bootstrap — original at git `166edf4`.)*
