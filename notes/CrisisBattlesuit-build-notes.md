# Crisis Battlesuit (XV8) — build notes

**Kit:** `crisis_battlesuit/` in WARHAMMER/TaU. 14 component STLs (t-*.stl). User is printing + gluing a full suit IRL.

## Critical facts
- **Parts are modeled at ~1 unit (tiny, ~1mm).** Must scale ~**×23** for a normal ~50mm suit. All 14 parts share the same tiny scale.
- Parts are roughly pre-positioned (assembled layout, Y-up-ish) but for a print plate they're each re-centered and laid flat.
- **One of each part in the raw kit** — a full biped suit needs **2 legs + 2 arms** (duplicate + MIRROR the 2nd: flip X and reverse winding). Body/head/antenna are single. Weapons: burst/fusion/missile (mount 2-3).
- **Official base = 50mm round.**

## Deliverables (in crisis_battlesuit/)
- `CrisisBattlesuit_FULL_plate.stl` — **complete suit**: body (torso f/m/b, head, antenna) + legs ×2 (thigh/shin/foot, 2nd mirrored) + arms ×2 (shoulder/forearm/pin, 2nd mirrored) + 3 weapons + 50mm base. 172x198mm, fits A2L. **This is the one to print.**
- `CrisisBattlesuit_plate.stl` — earlier: 1 of each part + base (NOT enough for full suit).
- `CrisisBase_50mm.stl` — standalone 50mm base.
- Scale factor S=23 in the build script (adjust to resize). Layout: small parts grid (5 cols, cell 39) + base below.

## Assembly order
Body sandwich (torso f+m+b) -> legs (thigh>shin>foot, ×2) -> arms (shoulder>pin>forearm, ×2) -> head+antenna -> weapons -> pin to 50mm base. Supports on antenna/pins/barrels.

## Related finds
- **Cadre Fireblade**: NOT in the folder. Best proxy match = "Greater Good Infantry Commander / 40k Tau Fireblade torso" by toasty on Cults3D ($1.50) — same fish-people line, comes with legs. Fireblade base = 40mm round.
