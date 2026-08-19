# Scorpionfish / Orca — assembly notes

**Kit:** Scorpionfish / Orca Tau Proxy (Kyanmi_Design, Thingiverse thing:2404366). Big Tau dropship, ~45 STL parts. In `WARHAMMER/TaU/Scorpionfish__Orca_Tau_Proxy/`.

## Key facts
- Parts are **pre-positioned in one shared coordinate frame** — assembling = load all + combine (no manual placement). Frame: Z up, Y = front/back (nose +Y), X = width. Full size **~282 x 397 x 184 mm** (prints in parts for bed size).
- **Alternates (include only ONE):** Backdoor / Backdoor2 / Backdoor3 (rear ramp variants); Turret / Turret2 (turret variants).
- **Hatch_1..4** = 4 separate top panels (different X) — include all.
- **FLOATING JUNK to EXCLUDE** (parked at bottom of file, Z 0-29, not attached in assembled pose): the 4 `Foot_*` (landing feet), the 4 `Jet_Hinge_*`, and `Turret_Clip`. User wanted these gone. Also skip `Stand` (kit flight stand — user wanted a proper base).
- Ventral turret (`Turret` + `Turret_Gun_L/R` + `Turret_Post`) sits under the nose at Z~49-64 — KEEP (real weapon).
- Belly (central underside) Z = 63.

## Deliverables (in the Orca folder)
- `Orca_assembled.stl` — clean full assembly (feet/hinges/clip removed), optimized ~7MB for viewing.
- `Orca_BASE_stem.stl` — **120x92mm official oval base + stem + peg on top** (one print). 120x92 = GW large oval flying base (official gameplay size, user's requirement).
- `Orca_SHIP_socket.stl` — clean ship with a **blind socket cup in the belly**; drops onto the base peg. Peg r5.0 into socket hole r5.3 (~0.3mm radial friction fit).
- (Superseded: Orca_BASE_clip / Orca_SHIP_clip — earlier reversed clip design.)

## Tech
- Combined models are grid-collapsed (quantize to 1.5mm + drop degenerate/dupe faces) to cut 15.8M raw tris -> ~155k for viewing (fast_simplification fails on non-manifold soup). Full-res printing = use the original kit parts.
- Base/stem/socket built with trimesh primitives + boolean difference (manifold3d) for the socket hole.
- FULL-SIZE caveat: `Orca_SHIP_socket` is the whole 397mm ship in one piece — only prints as-is if SCALED DOWN. For full-size (kit parts on the bed), provide the belly socket cup as a separate glue-on adapter.
