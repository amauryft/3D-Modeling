#!/usr/bin/env python3
"""
Piranha reprint repair — close the floating joints, thicken the pylon.

The first print failed in exactly two places, both measured (see
notes/Piranha-notes.md):

  1. The model is SEVEN separate shells and five of them float in mid-air.
     The wing clears the hull by 0.216 mm and the four weapon pods clear their
     mounts by 0.31-0.78 mm.  Nothing joins them -- they were held only by
     incidental extrusion smear at the nearest point, which is why the wing and
     its two weapons fell off.
  2. The whole model hangs off one tapered pylon that necks down to
     Ø3.09 mm / 7.5 mm^2 at its TOP, where the bending moment peaks.

This script:
  - seats each floating shell into real interpenetration along its measured
    closest-approach direction, so the slicer fuses it into the parent;
  - adds a coaxial sleeve taking the pylon to Ø6.0 mm, with conical fillets
    buried in the rock base and in the fuselage keel.

Overlapping shells slice fine (CLAUDE.md) -- no boolean union is attempted.

Usage:
    python3 scripts/piranha_repair.py TaU/Piranha/piranha.stl OUTDIR
"""
import sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

# piranha.stl is authored in inches; the user's Bambu project applies 0.94486.
SCALE = 25.4 * 0.94485931415983615

PEN_WING = 0.8      # mm of interpenetration for the wing root
PEN_WEAPON = 1.0    # mm for each weapon pod
# The pylon is NOT on the model's centreline -- its axis sits at about (+1.59, +0.11),
# measured from raw vertices.  A sleeve centred on (0, 0) leaves the original rod
# breaking out through one side by up to 0.84 mm, which prints as a ridge down the
# stem.  Everything that keys off the stem -- sleeve, mushroom, base disc, rim pull --
# is placed on the measured axis instead.  Measure it from vertices, never from
# to_planar() loop centroids: those are in that call's own 2D frame and lie.
PYLON_AXIS_BAND = (-19.0, -5.0)   # model z where the pylon is the only thing near it
PYLON_R = 3.0       # mm -> Ø6.0 pylon, up from Ø3.09 at the neck
PYLON_BOTTOM = -26.5        # buried in the base disc; no bottom flare -- a cone there
                            # hangs clear of the rock and prints as a floating skirt.

# The pylon's real neck is at its TOP, where it meets the hull: Ø2.60 / 5.29 mm^2.
# A column alone does not fix that -- it has to carry all the way up and flare into the
# hull's underside, or the last few mm stay at Ø2.6 and the ship still snaps there.
# So the sleeve ends in a mushroom: a concave fillet opening out to Ø13 exactly at the
# hull's underside (found by ray casting at run time, not hard-coded), then a short
# Ø13 cap buried in the solid hull above it.  The hull IS solid here -- checked with
# containment along the axis -- so the cap is a fillet and a stress-riser killer rather
# than a spreader plate; there is no cavity for it to spread load into.
MUSHROOM_R = 6.5            # mm -> Ø13 cap
MUSHROOM_BURY = 5.0         # mm of cap buried in the solid hull above the underside.
                            # The hull is 100 % solid through the cap footprint from
                            # z +2.5 to +12.7, so burying deeper is free -- the union is
                            # unchanged up there. What earns its keep is covering the
                            # z +0.56 to +2.5 transition, where the hull is only
                            # 4-93 % solid.

# The base disc (shell 6) as authored is a 32-sided cylinder Ø64.55, tilted 3.065 deg
# off the model's +Z -- 3.464 deg off the pylon axis -- and sitting 2.237 mm off that
# axis.  That tilt is why the user's Bambu project carries a matching ~3 deg rotation.
# It is SQUARED UP instead: the disc is rebuilt normal to the model's +Z, so its bottom
# face is perpendicular to the stem and parallel with the model's own geometry, and the
# ship stands upright on it.  The fitted pylon axis is itself 0.419 deg off model +Z,
# which is inside its own straightness scatter (0.137 mm over 17 mm), so model +Z is the
# more robust reference of the two and is what is used.
BASE_DIA = 60.0             # GW large flying base, verified against the kit contents
BASE_SIDES = 128            # 32 as authored facets visibly at this diameter

# The disc is only a hidden plinth: the rock ground plate above it is wider and
# irregular (r 29.0-34.0, i.e. Ø58-68) and is what actually reads as the base.  Pull
# its rim in so the whole footprint fits the Ø60 disc.  Graded radial compression about
# the disc axis: nothing inside RIM_R0 moves, and the effect fades out above RIM_H_FULL
# so the mounds and everything above the base are untouched.  Verified that the only
# geometry in this band is the rock rim itself -- no other shell has a vertex in it.
RIM_R0 = 22.0               # mm; inside this radius nothing moves
RIM_TARGET = 29.6           # mm; 0.4 mm inside the Ø60 disc rim
RIM_H_FULL = 3.5            # full effect below this height above the disc mid-plane
RIM_H_ZERO = 4.5            # no effect above this

# With the base squared to the model no rotation is needed -- only a translation putting
# the base face on z = 0 and the stem axis on the origin, so the file drops onto the bed
# flat.  Do NOT re-apply the old project's ~3 deg rotation after this.
DROP_TO_BED = True

# (child, parent, penetration) -- child rides on parent
JOINTS = [(1, 0, PEN_WING), (2, 1, PEN_WEAPON), (4, 1, PEN_WEAPON),
          (3, 0, PEN_WEAPON), (5, 0, PEN_WEAPON)]
RIDERS = {1: [2, 4]}        # shells that must move with shell 1
SEATED_DIRS = {}            # child -> unit seating direction, filled in by main()


def crop(mesh, lo, hi):
    c = mesh.triangles_center
    k = np.all((c >= lo) & (c <= hi), axis=1)
    return mesh.submesh([np.where(k)[0]], append=True) if k.any() else None


def gap_and_direction(child, parent):
    """Closest approach and the unit vector that moves child toward parent."""
    pc = crop(parent, child.bounds[0] - 4, child.bounds[1] + 4)
    n = int(min(4_000_000, max(300_000, pc.area * 600)))
    pts, _ = trimesh.sample.sample_surface(pc, n)
    pts = np.vstack([pts, pc.vertices])
    tree = cKDTree(pts)
    ctr = child.triangles_center
    d, idx = tree.query(ctr, workers=-1)
    k = np.argsort(d)[:2000]                     # the facing patch
    w = child.area_faces[k][:, None]
    v = ((pts[idx[k]] - ctr[k]) * w).sum(0) / w.sum()
    return float(d.min()), v / np.linalg.norm(v)


def fit_disc_frame(disc):
    """The authored disc's own plane: axis, thickness, radius, and the centre slid
    within that plane onto the pylon axis. The 3 deg tilt is real and is kept."""
    v = disc.vertices
    c = v.mean(0)
    axis = np.linalg.svd(v - c)[2][2]          # smallest-variance dir = cylinder axis
    if axis[2] < 0:
        axis = -axis
    h = (v - c) @ axis
    thick = h.max() - h.min()
    r_old = np.linalg.norm((v - c) - np.outer(h, axis), axis=1).mean()
    return axis, c, thick, r_old


def square_base_frame(authored_axis, c, ax):
    """The corrected base frame: normal to the model's +Z, on the measured pylon axis,
    at the authored disc's own mid-plane height."""
    axis = np.array([0.0, 0.0, 1.0])
    ctr = np.array([ax[0], ax[1], c[2]])
    print(f'base squared up: disc normal was {np.degrees(np.arccos(authored_axis[2])):.4f}° '
          f'off model +Z (3.4644° off the stem) -> now 0.0000°; '
          f'mid-plane kept at z = {c[2]:.3f}, centre on the pylon axis')
    return axis, ctr


def cyl_coords(pts, axis, ctr):
    """(height along the disc axis, in-plane offset vector, radius)."""
    h = (pts - ctr) @ axis
    d = (pts - ctr) - np.outer(h, axis)
    return h, d, np.linalg.norm(d, axis=1)


def pull_rock_rim(rock, axis, ctr):
    """Compress the rock ground plate's rim radially so it fits inside the Ø60 disc.

    A pure in-plane move: each vertex keeps its height, so the plate's flat underside
    and its thickness are untouched. The compression fades to nothing inside RIM_R0
    and above RIM_H_FULL, so the pylon foot, the mounds and the whole ship above are
    left exactly as authored.
    """
    v = rock.vertices.copy()
    h, d, r = cyl_coords(v, axis, ctr)
    band = (r > RIM_R0) & (h < RIM_H_ZERO)
    r_max = r[(r > RIM_R0) & (h < RIM_H_FULL)].max()
    k = (RIM_TARGET - RIM_R0) / (r_max - RIM_R0)
    w = np.clip((RIM_H_ZERO - h) / (RIM_H_ZERO - RIM_H_FULL), 0.0, 1.0)
    factor = k * w + 1.0 * (1.0 - w)           # k where full, 1.0 (no change) above
    scale = np.ones_like(r)
    scale[band] = (RIM_R0 + (r[band] - RIM_R0) * factor[band]) / r[band]
    rock.vertices = ctr + np.outer(h, axis) + d * scale[:, None]
    print(f'rock rim: Ø{2*r_max:.2f} -> Ø{2*RIM_TARGET:.1f}, compressing r {RIM_R0}'
          f'-{r_max:.1f} by x{k:.3f}; {int(band.sum())} of {len(v)} vertices moved, '
          f'max shift {(r[band] - (RIM_R0 + (r[band]-RIM_R0)*factor[band])).max():.2f} mm')
    return rock


def refit_base_disc(axis, ctr, thick, r_old, off, dia=BASE_DIA, sides=BASE_SIDES):
    """Rebuild the base disc at `dia`, concentric with the pylon axis."""
    e1 = np.array([1.0, 0.0, 0.0]) - axis * axis[0]
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(axis, e1)

    th = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.outer(np.cos(th), e1) + np.outer(np.sin(th), e2)
    lo = ctr - axis * thick / 2 + ring * dia / 2
    hi = ctr + axis * thick / 2 + ring * dia / 2
    V = np.vstack([lo, hi, ctr - axis * thick / 2, ctr + axis * thick / 2])
    b, t = 2 * sides, 2 * sides + 1
    F = []
    for j in range(sides):
        k = (j + 1) % sides
        F += [[j, k, sides + k], [j, sides + k, sides + j],   # wall
              [b, k, j],                                       # bottom cap
              [t, sides + j, sides + k]]                       # top cap
    m = trimesh.Trimesh(V, np.array(F), process=True)
    m.fix_normals()
    print(f'base disc: Ø{2*r_old:.2f} -> Ø{dia:.1f}, centre moved '
          f'{off:.3f} mm onto the pylon axis, '
          f'tilt {np.degrees(np.arccos(axis[2])):.3f}° and {thick:.3f} mm thickness kept')
    return m


def pylon_axis(hull, band=PYLON_AXIS_BAND):
    """The pylon's real centreline, from raw vertices in the band where nothing else
    is near it. Slab bbox centres, averaged -- robust and frame-free."""
    v = hull.vertices
    cs = []
    for z0 in np.arange(band[0], band[1], 0.5):
        k = ((v[:, 2] >= z0) & (v[:, 2] < z0 + 0.5)
             & (np.hypot(v[:, 0], v[:, 1]) < 8.0))
        if not k.any():
            continue
        vv = v[k]
        cs.append([(vv[:, 0].min() + vv[:, 0].max()) / 2,
                   (vv[:, 1].min() + vv[:, 1].max()) / 2])
    ax = np.array(cs).mean(0)
    r = np.hypot(v[:, 0] - ax[0], v[:, 1] - ax[1])
    k = (v[:, 2] > band[0] - 3) & (v[:, 2] < band[1] + 2) & (r < 8.0)
    print(f'pylon axis measured at ({ax[0]:+.4f}, {ax[1]:+.4f}); '
          f'max rod radius about it {r[k].max():.3f} mm '
          f'(verify() checks the rod against the actual sleeve profile)')
    return ax


def hull_underside(hull, cx, cy, r_lo=3.0, r_hi=10.0, z_from=-3.0):
    """Height of the hull's underside around the stem, by ray casting straight up.

    Measured rather than assumed: guessing this wrong is exactly how the first sleeve
    ended 3 mm short of the hull and left the Ø2.6 neck in place.
    """
    zs = []
    th = np.radians(np.arange(0, 360, 10))
    for r in np.arange(r_lo, r_hi + 0.01, 0.5):
        o = np.column_stack([cx + r * np.cos(th), cy + r * np.sin(th),
                             np.full(len(th), z_from)])
        d = np.tile([0.0, 0.0, 1.0], (len(th), 1))
        loc, idx, _ = hull.ray.intersects_location(o, d, multiple_hits=True)
        for i in range(len(th)):
            hits = loc[idx == i]
            hits = hits[hits[:, 2] > z_from + 0.5]
            if len(hits):
                zs.append(hits[:, 2].min())
    zh = float(np.percentile(zs, 2))          # robust "lowest", ignores stray facets
    print(f'hull underside above the stem: z = {zh:.3f} '
          f'(from {len(zs)} rays over r {r_lo}-{r_hi} mm)')
    return zh


def mushroom_profile(zh):
    """Foot -> column -> concave fillet -> cap, keyed to the measured hull underside."""
    return [(PYLON_BOTTOM, 3.4),          # wider foot, buried in the rock and the disc
            (-20.0, PYLON_R),
            (zh - 2.3, PYLON_R),
            (zh - 1.3, 3.6),
            (zh - 0.7, 4.6),
            (zh - 0.3, 5.8),
            (zh, MUSHROOM_R),
            (zh + MUSHROOM_BURY, MUSHROOM_R)]


def make_sleeve(profile, cx, cy, sections=64):
    rings = []
    th = np.linspace(0, 2 * np.pi, sections, endpoint=False)
    for z, r in profile:
        rings.append(np.column_stack(
            [cx + r * np.cos(th), cy + r * np.sin(th), np.full(sections, z)]))
    V = np.vstack(rings)
    F = []
    n = sections
    for i in range(len(rings) - 1):
        a, b = i * n, (i + 1) * n
        for j in range(n):
            j2 = (j + 1) % n
            F += [[a + j, a + j2, b + j2], [a + j, b + j2, b + j]]
    bot, top = len(V), len(V) + 1
    V = np.vstack([V, [cx, cy, profile[0][0]], [cx, cy, profile[-1][0]]])
    a = (len(rings) - 1) * n
    for j in range(n):
        j2 = (j + 1) % n
        F += [[bot, j2, j], [top, a + j, a + j2]]
    m = trimesh.Trimesh(V, np.array(F), process=True)
    m.fix_normals()
    return m


def verify(sh, sleeve, zh, pax, profile):
    """Prove every joint is really fused. Zero here means the part will fall off."""
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union
    from trimesh.transformations import translation_matrix
    print('\nverification — bonded cross-section per joint:')
    for child, parent, _ in JOINTS:
        I = trimesh.boolean.intersection([sh[child], sh[parent]], engine='manifold')
        if len(I.faces) == 0:
            print(f'  shell {child} -> {parent}: *** NO OVERLAP — WILL FALL OFF ***')
            continue
        n = SEATED_DIRS[child]
        e1 = np.cross(n, [0, 0, 1.0]); e1 /= np.linalg.norm(e1)
        e2 = np.cross(n, e1)
        polys = [Polygon([[t @ e1, t @ e2] for t in tri]) for tri in I.triangles]
        area = unary_union([q for q in polys if q.is_valid and q.area > 0]).area
        print(f'  shell {child} -> {parent}: {area:7.2f} mm^2 bonded '
              f'({I.volume:6.2f} mm^3 interpenetration)')
    I = trimesh.boolean.intersection([sh[6], sh[0]], engine='manifold')
    print(f'  base disc -> rock base: {I.volume:8.2f} mm^3 interpenetration')

    # Scan the WHOLE load path, base to hull, restricted to the stem's own
    # neighbourhood. Three things matter here and all three have bitten already:
    #   - to_planar() picks its own 2D frame, so the mask must be applied in a frame
    #     forced to world XY, or it lands somewhere else entirely;
    #   - section each solid SEPARATELY and union afterwards. Sectioning the merged
    #     mesh makes polygons_full read an enclosed shell's loop as a HOLE and subtract
    #     it, so the sleeve reads smaller than it is;
    #   - the scan has to run past the hull underside. Stopping short is what hid the
    #     Ø2.60 neck through four revisions.
    # Does the original rod break out of the sleeve anywhere it would be visible?
    v = sh[0].vertices
    rr = np.hypot(v[:, 0] - pax[0], v[:, 1] - pax[1])
    zs = np.array([p[0] for p in profile])
    rs = np.array([p[1] for p in profile])
    worst = (-9.9, 0.0)
    for z0 in np.arange(-20.0, zh - 2.0, 0.5):
        k = (v[:, 2] >= z0) & (v[:, 2] < z0 + 0.5) & (rr < 8.0)
        if not k.any():
            continue
        d = rr[k].max() - np.interp(z0 + 0.25, zs, rs)
        if d > worst[0]:
            worst = (d, z0 + 0.25)
    verdict = 'clean' if worst[0] <= 0.05 else '*** VISIBLE RIDGE ***'
    print(f'  old rod vs sleeve, worst breakout over the visible column: '
          f'{worst[0]:+.3f} mm at z={worst[1]:.2f}  -> {verdict}')

    mask = Point(pax[0], pax[1]).buffer(12.0, quad_segs=64)
    parts = sh + [sleeve]
    best = (1e9, 0.0)
    for z in np.arange(-26.0, zh + 3.01, 0.25):
        polys = []
        for m in parts:
            sec = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
            if sec is None:
                continue
            p, _ = sec.to_planar(to_2D=translation_matrix([0, 0, -z]))
            polys.extend(p.polygons_full)
        if not polys:
            continue
        a = unary_union(polys).intersection(mask).area
        if 0 < a < best[0]:
            best = (a, z)
    print(f'  stem load path, narrowest anywhere from the base to inside the hull: '
          f'{best[0]:.2f} mm^2 (Ø{2*np.sqrt(best[0]/np.pi):.2f}) at z={best[1]:.2f}')
    print(f'    original: 5.29 mm^2 / Ø2.60 at z=+0.25, right at the hull junction '
          f'-> area x{best[0]/5.29:.1f}, bending x{(2*np.sqrt(best[0]/np.pi)/2.60)**3:.1f}')


def drop_to_bed(sh, sleeve):
    """Put the base face on z = 0 and the stem axis on the origin.

    Translation only -- the base is already square to the model, so nothing rotates and
    every measurement taken above still holds exactly.
    """
    parts = sh + [sleeve]
    v = sh[6].vertices
    T = np.array([-v[:, 0].mean(), -v[:, 1].mean(), -v[:, 2].min()])
    for m in parts:
        m.apply_translation(T)
    v = sh[6].vertices
    face = v[v[:, 2] < 0.05]
    spread = face[:, 2].max() - face[:, 2].min()
    print(f'dropped to bed: base face z {face[:, 2].min():.6f}..{face[:, 2].max():.6f} '
          f'(flat to {spread:.9f} mm), centred on '
          f'({v[:, 0].mean():+.4f}, {v[:, 1].mean():+.4f})')
    return parts


def main(src, outdir):
    m = trimesh.load(src, process=True)
    m.apply_scale(SCALE)
    sh = sorted(m.split(only_watertight=False), key=lambda p: -len(p.faces))
    assert len(sh) == 7, f'expected 7 shells, got {len(sh)}'
    print(f'loaded {len(m.faces)} faces -> {len(sh)} shells, {np.round(m.extents,2)} mm\n')

    pax = pylon_axis(sh[0])
    authored_axis, c, thick, r_old = fit_disc_frame(sh[6])
    axis, ctr = square_base_frame(authored_axis, c, pax)
    off = float(np.linalg.norm(c[:2] - pax))
    sh[0] = pull_rock_rim(sh[0], axis, ctr)
    sh[6] = refit_base_disc(axis, ctr, thick, r_old, off)

    for child, parent, pen in JOINTS:
        gap, d = gap_and_direction(sh[child], sh[parent])
        t = d * (gap + pen)
        print(f'shell {child} -> {parent}: gap {gap:.3f} mm, '
              f'dir {np.round(d,3)}, translate {np.round(t,3)} '
              f'(|t| = {np.linalg.norm(t):.3f} mm)')
        SEATED_DIRS[child] = d
        for s in [child] + RIDERS.get(child, []):
            sh[s].apply_translation(t)


    zh = hull_underside(sh[0], *pax)
    profile = mushroom_profile(zh)
    sleeve = make_sleeve(profile, *pax)
    print(f'pylon sleeve: Ø{2*PYLON_R:.1f} column z {profile[0][0]:.1f} to '
          f'{profile[1][0]:.2f}, mushroom to Ø{2*MUSHROOM_R:.1f} at the hull underside '
          f'(z {zh:.2f}), capped at z {profile[-1][0]:.2f}; '
          f'{len(sleeve.faces)} faces, watertight={sleeve.is_watertight}')

    verify(sh, sleeve, zh, pax, profile)   # model frame, so numbers stay comparable

    if DROP_TO_BED:
        drop_to_bed(sh, sleeve)

    out = trimesh.util.concatenate(sh + [sleeve])
    dst = f'{outdir}/Piranha_fixed.stl'
    out.export(dst)
    print(f'\nwrote {dst}: {len(out.faces)} faces, {np.round(out.extents,2)} mm')
    for i, s in enumerate(sh):
        s.export(f'{outdir}/fixed_shell{i}.stl')
    sleeve.export(f'{outdir}/fixed_sleeve.stl')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
