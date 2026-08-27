# Model notes — index

One file per model. **Read the relevant one before starting work on that model.**
Update it after any build that produces a deliverable or teaches something.

| Model | Note | Status | Base |
|---|---|---|---|
| **Coldstar Commander** (XV86) | `Coldstar-Commander-notes.md` | ✅ finished — plates `Coldstar_PLATE1_body_60mm.stl` + `Coldstar_PLATE2_limbs.stl`; 92 mm variant `Commander_92mm_60mmBASE_CLEAN.stl` | **60 mm round** ✅ resolved |
| **Pathfinder squad** ×10 | `Pathfinder-squad-notes.md` | ✅ finished — plates A + B, heads fixed, launcher & ions removed | 25 mm round |
| **StarSythe** (Crisis-suit proxy) | `StarSythe-notes.md` | ✅ 6 variants, all 50 mm base / z=0. Current pick **`StarSythe_BOTHARMS_NOROCK_50mmBASE.stl`** (Drive 1.8). See the notes' *Deliverables* table for what exists where. | **50 mm round** ✅ resolved |
| **Crisis Battlesuit** (XV8) | `CrisisBattlesuit-build-notes.md` | ✅ plate ready — `CrisisBattlesuit_FULL_plate.stl` | 50 mm round |
| **Archerfish** (XV88 Broadside) | `Archerfish-assembly-notes.md` | ✅ assembled, shoulder rail rifles | not recorded |
| **Orca / Scorpionfish** dropship | `Orca-assembly-notes.md` | ✅ assembled + base/socket | 120×92 mm oval |
| **Ghostkeel** (XV95) | `Ghostkeel-notes.md` | ✅ cleaned + holes closed — `Ghostkeel_1.1_claude_clean-and-close.stl` (Drive `TAU ARMY/Ghostkeel/`). No reinforcement needed; measured. | **105 × 70 mm oval** ✅ verified |
| **Stealth Suits** (XV25) ×5 | `StealthSuit-notes.md` | ✅ cleaned, rescaled and welded — **all five done** — `StealthSuitFusion_1.4` (ours) + `StealthSuitFig1Burst_1.1` / `Fig2Fusion` / `Fig3Burst` / `Fig4Burst`, all 400 k faces / 20 MB, 1 body, exact 32 mm base, feet unified 1.0 mm into the base. v1.4 supersedes v1.3 (seating changed). Loadout: 2 fusion, 3 burst. Plated for print: `PLATE_StealthSuits_A_burst_x3` (3) + `PLATE_StealthSuits_B_fusion_x2` (2), STL and 3MF. No reinforcement needed; measured twice. | **32 mm round** ✅ verified |
| **Piranha** (TX-4) | `Piranha-notes.md` | ✅ reprint-ready — `Piranha_fixed.stl` (Drive `Piranha_1.6_claude_stem-on-true-axis.stl`). First print lost a wing: five of the seven shells were floating in mid-air with 0.22–0.78 mm gaps, and the pylon necked to Ø2.60 mm at the hull junction. Both fixed and measured. | **60 mm round** (large flying base) ✅ verified & fitted — disc Ø60.000 on the stem axis, rock rim pulled inside it |
| **Ion Rifle** (scratch-modelled) | `IonRifle-model-notes.md` | ✅ modelled, 28 mm; physical kitbash planned | n/a (part) |

## Open threads

- **Archerfish** — hands omitted (open wrist sockets); other loadouts, 4-arm, braced
  legs and alternate heads all still buildable with the same pipeline.
- **Ion rifles** — 3 printed rifles to be physically kitbashed onto the 3 rail
  Pathfinders (trim the rail rifle, glue the ion rifle into the moulded hands).
- **Ghostkeel** — the assembled file's loadout is fixed. A loadout swap (fusion
  collider, burst cannons) means re-assembling from `TaU/ghostkeel/files/`. The GW
  kit's two stealth drones are absent from the model. Drive also holds an unrelated
  second Ghostkeel under `TAU ARMY/Ghostkeel suit 3/` — resin-plated, untouched.
- **Stealth Suits** — all five processed. Left undone deliberately: equalising the two
  feet *within* a figure (fig 0 is 2.0/3.5 mm, fig 3 is 2.0/2.5 mm) — that is a pose
  change, not a mechanical one.
- **Piranha** — base is done and bed-ready: Ø60 disc square to the model (was 3.4644°
  off the stem), rock rim pulled inside it, face flat on z = 0 and centred on the stem.
  Import at 100 % and do **not** re-apply the old project's ~3° rotation. The
  steel-pin-through-the-pylon option is designed but not built. See `Piranha-notes.md`.
- **Boolean union** — still unavailable on these kits even after every shell is closed:
  multiplicity-4 folds make four Stealth Suit shells non-volumes. Voxel remesh remains
  the only weld. Removing folds would change that; nobody has tried.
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
