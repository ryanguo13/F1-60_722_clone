"""Independent pin-map, housing travel, and authoritative switch/cutout check, in deck mm."""
import csv
import hashlib
import json
import math
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
JLC = HERE.parents[1]
REPO = JLC.parent
sys.path[:0] = [str(JLC), str(HERE.parent / 'keycaps')]

import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
from design import _STAB_SPECS, KEYS, PORT_X, DB_Y, DB_Z, OUT, O, PZ, block, cyl, local, plate_p1, verify_dxf
from plate import _drills, PCB_TOP, pcb_reference, _rectangle
from fit import read_caps, NAMES, profile
from references import udb_reference

PCB_TOP_TO_PLATE_BOT = 3.50
PLATE_T = 1.50
PLATE_TOP_Z = 5.00

BASELINE_SPEC = {
    'id': 'sw_baseline_schillebeeckx',
    'path': REPO / 'work' / 'monitor' / 'mx.step',
    'commit': 'faa0924ff4f1477f390a99956e143c1a055426a5',
    'license': 'MIT',
    'url': 'https://raw.githubusercontent.com/ConstantinoSchillebeeckx/cherry-mx-switch/faa0924ff4f1477f390a99956e143c1a055426a5/switch.step',
    'sha256': '700ee38946c61af4b575afbdbbf3c6b964d19fd1ed14da898c40971494e90d31',
}

AUTHORITATIVE_SPECS = [
    {
        'id': 'sw_koktoh_silent_alpaca',
        'path': REPO / 'work' / 'models' / 'switches' / 'koktoh_silent_alpaca.step',
        'commit': '2b6bcfac0032f1547e27b18b9a897e065e544b37',
        'license': 'CC-BY-NC-SA-4.0',
        'url': 'https://raw.githubusercontent.com/koktoh/keyswitch_model/2b6bcfac0032f1547e27b18b9a897e065e544b37/mx/silent_alpaca/step/silent_alpaca.step',
        'sha256': 'fe101fa1f8a1c467dc5b3a22c5363f0c6d976acb25a55f66ab588f38ff6d6601',
        'rotate_x_deg': 0.0,
        'z_pcb_raw': 0.0,
        'housing_indices': [0, 7],
        'pin_indices': [0, 1, 2],
        'stem_index': 4,
    },
    {
        'id': 'sw_kiswitch_mx_pcb',
        'path': REPO / 'work' / 'models' / 'switches' / 'kiswitch_SW_Cherry_MX_PCB.stp',
        'commit': 'aefcf65038d48d2666ff14530d482be3c350fa6e',
        'license': 'MIT / CC-BY-SA-4.0 (KiCad library exception)',
        'url': 'https://raw.githubusercontent.com/kiswitch/kiswitch/aefcf65038d48d2666ff14530d482be3c350fa6e/library/3dmodels/3d-library.3dshapes/SW_Cherry_MX_PCB.stp',
        'sha256': 'ddf0fb3a776faa6105303efb98e39645e044c43b3ac03cbfe75d8eda28e297f4',
        'rotate_x_deg': 0.0,
        'z_pcb_raw': 0.0425,
        'housing_indices': [0, 1],
        'pin_indices': [0, 3, 4],
        'stem_index': 2,
    },
]

DALCO_PLATE_PATH = REPO / 'ref' / 'dalco' / 'PLATE_ANSI_V2.step'
DALCO_CUTOUT_XY = (214.6442, 71.8110)

# A/B/C manufacturing trial coupon holes (x offset, width, corner radius, dogbone radius, label)
COUPON_SPECS = [
    (-19.05, 14.00, 0.30, 0.00, 'A_14.00_R0.30_laser'),
    (0.00, 14.00, 0.50, 0.00, 'B_14.00_R0.50_dalco_cnc'),
    (19.05, 14.00, 0.50, 0.50, 'C_14.00_R0.50_dogbone_R0.50'),
]


def ensure_verified_file(spec):
    dst = Path(spec['path'])
    dst.parent.mkdir(exist_ok=True, parents=True)
    if not dst.exists():
        print(f"downloading {spec['id']} -> {dst}", flush=True)
        dst.write_bytes(urllib.request.urlopen(spec['url'], timeout=60).read())
    digest = hashlib.sha256(dst.read_bytes()).hexdigest()
    assert digest == spec['sha256'], (spec['id'], digest, spec['sha256'])
    return dst, digest


def pins():
    drills = list(_drills())
    used = set()
    rows = []
    probes = []

    def nearest(size, x, y):
        return min((math.hypot(x - u, y - v), i) for i, (d, u, v) in enumerate(drills) if d == size)

    def add(name, feature, size, x, y):
        err, i = nearest(size, x, y)
        if name == 'Caps' and feature == 'locating' and x < -130:
            # Alternate stepped Caps center hole swallows the left pin.
            err, i = nearest(4., x, y)
            assert err + size / 2 < 2.
            feature = 'free_in_D4'
        else:
            assert err < .02, (name, feature, x, y, err)
        assert i not in used
        used.add(i)
        rows.append([name, feature, size, x, y, round(err, 7)])
        probes.append(cyl(x, y, size / 2 - .025, PCB_TOP - 1.8, PCB_TOP + .2))

    directions = []
    for name, (x, y, w) in zip(NAMES, KEYS, strict=True):
        add(name, 'post', 4, x, y)
        for side in (-1, 1):
            add(name, 'locating', 1.7, x + side * 5.08, y)
        offsets = [(2.54, 5.08), (-3.81, 2.54)]
        ok = [s for s in (1, -1) if all(nearest(1.5, x + s * a, y + s * b)[0] < .02 for a, b in offsets)]
        assert ok
        directions.append(ok[0])
        for a, b in offsets:
            add(name, 'contact', 1.5, x + ok[0] * a, y + ok[0] * b)
    for i, (x, y, s) in enumerate(_STAB_SPECS):
        add('stab' + str(i), 'large', 4, x, y + s * 8.255)
        add('stab' + str(i), 'small', 3.048, x, y - s * 6.985)
    assert len(used) == 311
    with (HERE / 'holes.csv').open('w', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['key', 'kind', 'drill_d', 'x', 'y', 'center_error'])
        out.writerows(rows)
    max_err = max(r[-1] for r in rows if r[1] != 'free_in_D4')
    print('pins', len(rows), max_err, directions, flush=True)
    pcb = pcb_reference()
    bare = max(pcb.Solids(), key=lambda a: a.Volume())
    v = bare.intersect(cq.Compound.makeCompound(probes)).Volume()
    print('PCB overlap', v, flush=True)
    assert abs(v) < 1e-6
    return directions, dict(total=len(rows), max_error=max_err, probe_overlap_mm3=v), pcb.translate((0, 0, PZ))


def insert(pcb):
    asm_path = OUT / 'assembly.step'
    top, tray = [local(s) for s in cq.importers.importStep(str(asm_path)).solids().vals()[:2]]
    db = udb_reference(PORT_X, DB_Y, DB_Z)

    # Swept AABBs bound a continuous vertical approach in the deck coordinate system.
    def swept(s):
        b = s.BoundingBox()
        return cq.Solid.makeBox(b.xlen, b.ylen, 10 - b.zmin, (b.xmin, b.ymin, b.zmin))

    def hits(movers, obstacles):
        failures = []
        for i, s in enumerate(movers):
            tool = swept(s)
            a = tool.BoundingBox()
            for j, b in enumerate(obstacles):
                c = b.BoundingBox()
                if any(getattr(a, k + 'min') >= getattr(c, k + 'max') - 1.e-6
                       or getattr(c, k + 'min') >= getattr(a, k + 'max') - 1.e-6 for k in 'xyz'):
                    continue
                v = tool.intersect(b).Volume()
                if v > 1e-5:
                    failures.append((i, j, round(v, 6)))
        return failures

    assert tray.BoundingBox().zmin < -20 and top.BoundingBox().zmax > -.01
    checks = {'C3_into_tray': hits(db.Solids(), [tray]), 'PCB_into_tray_C3': hits(pcb.Solids(), [tray, *db.Solids()])}
    print('sweep', checks, flush=True)
    assert not any(checks.values()), checks
    return checks


def build_coupon():
    """Build 60x22x1.5 mm A/B/C trial coupon with left semicircle notch and verify DXF."""
    holes = [_rectangle(w, w, r).translate((x, 0, 0)) for x, w, r, _, _ in COUPON_SPECS]
    coupon = cq.Solid.extrudeLinear(_rectangle(60, 22, 1.5), holes, (0, 0, -PLATE_T))
    cuts = [cyl(-30, 0, 1.5, -2.0, 1.0)]
    for x, w, _, dog_r, _ in COUPON_SPECS:
        if dog_r > 0:
            d_off = dog_r / math.sqrt(2.0)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    cuts.append(cyl(x + sx * (w / 2 - d_off), sy * (w / 2 - d_off), dog_r, -2.0, 1.0))
    coupon = coupon.cut(*cuts).clean()
    assert coupon.isValid() and len(coupon.Solids()) == 1

    # Confirm exact single closed wire per hole and sharp-corner clearance for C dogbone
    top_face = max(coupon.Faces(), key=lambda f: (round(f.Area(), 3), f.Center().z))
    inner_wires = top_face.innerWires()
    assert len(inner_wires) == 3, len(inner_wires)
    for w_obj in inner_wires:
        assert w_obj.IsClosed()
    dog_x = COUPON_SPECS[2][0]
    sharp_probe = cq.Solid.makeBox(0.02, 0.02, 1.0, (dog_x + 6.979, 6.979, -1.2))
    dog_probe_vol = abs(coupon.intersect(sharp_probe).Volume())
    assert dog_probe_vol < 1e-6, dog_probe_vol

    result_dxf = HERE / 'TEST_MX_ABC.dxf'
    verify_dxf(coupon, result_dxf, 3)

    # Extract individual centered cutouts in PCB-local frame (Z in [3.50, 5.00])
    hole_coupons_pcb = {}
    for x, _, _, _, label in COUPON_SPECS:
        cutout = coupon.intersect(block(18, 18, -3, 1, 0, x, 0)).translate((-x, 0, PLATE_TOP_Z)).clean()
        cb = cutout.BoundingBox()
        assert len(cutout.Solids()) == 1
        assert abs(cb.zmin - PCB_TOP_TO_PLATE_BOT) < 1e-5 and abs(cb.zmax - PLATE_TOP_Z) < 1e-5
        hole_coupons_pcb[label] = cutout

    meta = {
        'dimensions_mm': [60.0, 22.0, PLATE_T],
        'notch': 'left semicircle R1.50 at (-30, 0)',
        'dxf_file': result_dxf.name,
        'dxf_closed_loops': 4,
        'labels': [c[4] for c in COUPON_SPECS],
        'cutouts': [
            dict(label=lbl, x_mm=x, width_mm=w, corner_r_mm=r, dogbone_r_mm=dr)
            for x, w, r, dr, lbl in COUPON_SPECS
        ],
        'dogbone_sharp_corner_probe_overlap_mm3': round(dog_probe_vol, 6),
    }
    return coupon, hole_coupons_pcb, meta


def section_components_xy(shape, z):
    """Exact horizontal B-rep cross-section clustered into connected XY components."""
    pln = gp_Pln(gp_Pnt(0.0, 0.0, float(z)), gp_Dir(0.0, 0.0, 1.0))
    sec = BRepAlgoAPI_Section(shape.wrapped, pln, False)
    sec.ComputePCurveOn1(True)
    sec.Approximation(True)
    sec.Build()
    assert sec.IsDone(), f'Section failed at z={z}'
    edges = cq.Shape.cast(sec.Shape()).Edges()
    pts = []
    for e in edges:
        p0, p1 = e.startPoint(), e.endPoint()
        pts.append((p0.x, p0.y, p1.x, p1.y, e))
    parent = list(range(len(pts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(pts)):
        ax0, ay0, ax1, ay1, _ = pts[i]
        for j in range(i + 1, len(pts)):
            bx0, by0, bx1, by1, _ = pts[j]
            if (math.hypot(ax0 - bx0, ay0 - by0) < 0.05
                    or math.hypot(ax0 - bx1, ay0 - by1) < 0.05
                    or math.hypot(ax1 - bx0, ay1 - by0) < 0.05
                    or math.hypot(ax1 - bx1, ay1 - by1) < 0.05):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj
    groups = {}
    for i in range(len(pts)):
        groups.setdefault(find(i), []).append(pts[i][4])
    comps = []
    for es in groups.values():
        cb = cq.Compound.makeCompound(es).BoundingBox()
        comps.append(dict(cx=cb.center.x, cy=cb.center.y, xlen=cb.xlen, ylen=cb.ylen))
    comps.sort(key=lambda c: -(c['xlen'] * c['ylen']))
    return comps


def match_pins_cherry(pin_comps):
    """Match 5 pin cross-sections at z=-1.0 to the standard +1 Cherry MX 5-pin footprint."""
    targets = [
        ('post', 0.0, 0.0),
        ('loc_L', -5.08, 0.0),
        ('loc_R', 5.08, 0.0),
        ('contact_A', 2.54, 5.08),
        ('contact_B', -3.81, 2.54),
    ]
    best = None
    for rot_deg in (0, 90, 180, 270):
        rad = math.radians(rot_deg)
        c, s = math.cos(rad), math.sin(rad)
        used = set()
        max_err = 0.0
        for _, tx, ty in targets:
            best_d, best_i = 1e9, -1
            for i, pc in enumerate(pin_comps):
                if i in used:
                    continue
                rx = pc['cx'] * c - pc['cy'] * s
                ry = pc['cx'] * s + pc['cy'] * c
                err = math.hypot(rx - tx, ry - ty)
                if err < best_d:
                    best_d, best_i = err, i
            assert best_i >= 0
            used.add(best_i)
            max_err = max(max_err, best_d)
        if best is None or max_err < best['max_err']:
            best = dict(rot_deg=rot_deg, max_err=max_err, n_matched=len(used))
    return best


def find_flange_underside_z(housing):
    """Find the downward-facing mounting flange underside around Z=5.00 mm."""
    candidates = []
    for f in housing.Faces():
        b = f.BoundingBox()
        if b.zlen < 2e-3 and 4.4 <= b.zmin <= 5.5 and f.Area() >= 0.5:
            if f.normalAt(f.Center()).z < -0.9:
                if (4.5 <= b.xlen <= 5.8 and 1.8 <= b.ylen <= 2.3) or (
                    1.8 <= b.xlen <= 2.3 and 4.5 <= b.ylen <= 5.8
                ):
                    candidates.append((b.zmin, -f.Area()))
    assert candidates, 'Could not locate switch flange underside faces'
    candidates.sort()
    return candidates[0][0]


def classify_authoritative_overlap(model_id, sol):
    """Decompose overlap solids into elastic retention/crush/clip features vs rigid body/corner."""
    b = sol.BoundingBox()
    if model_id == 'sw_koktoh_silent_alpaca':
        if abs(b.xmin) <= 1.05 and abs(b.xmax) <= 1.05 and 6.999 <= abs(b.center.y) <= 7.10 \
                and b.zmin >= 4.50 and b.zmax <= 5.01:
            return 'elastic_retention_rib'
        if 0.95 <= abs(b.center.x) <= 1.90 and 6.999 <= abs(b.center.y) <= 7.30 \
                and b.zmin >= 3.49 and b.zmax <= 3.75:
            return 'elastic_snap_clip'
        return 'rigid_corner_or_body'
    if model_id == 'sw_kiswitch_mx_pcb':
        if 6.999 <= abs(b.center.x) <= 7.06 and 3.30 <= abs(b.center.y) <= 5.80 \
                and b.zmin >= 3.49 and b.zmax <= 5.01:
            return 'elastic_crush_rib'
        if abs(b.xmin) <= 2.05 and abs(b.xmax) <= 2.05 and 6.999 <= abs(b.center.y) <= 7.12 \
                and b.zmin >= 3.49 and b.zmax <= 5.01:
            return 'elastic_snap_clip'
        return 'rigid_corner_or_body'
    raise ValueError(f'Unknown authoritative model: {model_id}')


def decompose_interference(model_id, housing, cutout):
    inter = housing.intersect(cutout)
    sols = inter.Solids()
    total = sum(abs(s.Volume()) for s in sols)
    by_cat = {}
    regions = []
    for s in sols:
        sv = abs(s.Volume())
        if sv < 1e-6:
            continue
        kind = classify_authoritative_overlap(model_id, s)
        by_cat[kind] = by_cat.get(kind, 0.0) + sv
        sb = s.BoundingBox()
        regions.append(dict(
            kind=kind,
            vol_mm3=round(sv, 6),
            xmin=round(sb.xmin, 4), xmax=round(sb.xmax, 4),
            ymin=round(sb.ymin, 4), ymax=round(sb.ymax, 4),
            zmin=round(sb.zmin, 4), zmax=round(sb.zmax, 4),
        ))
    regions.sort(key=lambda r: -r['vol_mm3'])
    by_cat_rounded = {k: round(v, 6) for k, v in sorted(by_cat.items())}
    rigid = sum(v for k, v in by_cat.items() if k == 'rigid_corner_or_body')
    elastic = sum(v for k, v in by_cat.items() if k.startswith('elastic_'))
    # Conservation check: every significant solid is accounted for
    assert abs((rigid + elastic) - total) < 1e-4, (model_id, rigid, elastic, total)
    return dict(
        total_mm3=round(total, 6),
        rigid_corner_or_body_mm3=round(rigid, 6),
        elastic_total_mm3=round(elastic, 6),
        by_category_mm3=by_cat_rounded,
        n_solids=len(regions),
        overlaps=regions,
    )


def extract_plate_cutout_pcb(plate_shape, cx, cy, z_shift_to_pcb, half=12.0):
    pb = plate_shape.BoundingBox()
    box = cq.Solid.makeBox(2 * half, 2 * half, pb.zlen + 2.0, (cx - half, cy - half, pb.zmin - 1.0))
    coupon = plate_shape.intersect(box).translate((-cx, -cy, z_shift_to_pcb)).clean()
    assert len(coupon.Solids()) >= 1
    cb = coupon.BoundingBox()
    assert abs(cb.zmin - PCB_TOP_TO_PLATE_BOT) < 0.01 and abs(cb.zmax - PLATE_TOP_Z) < 0.01, (cb.zmin, cb.zmax)
    return coupon


def switches(directions, pcb, coupon, hole_coupons_pcb, p12_cutout_pcb, dalco_cutout_pcb):
    """Preserve original Constantino baseline checks (with updated A/B/C manufacturing coupon)."""
    dst, digest = ensure_verified_file(BASELINE_SPEC)
    sw = cq.importers.importStep(str(dst)).val().rotate(O, (1, 0, 0), 90)
    b = sw.Solids()[0].BoundingBox()
    sw = sw.translate((0, -b.center.y, PZ + PCB_TOP - b.zmin))
    bare = max(pcb.Solids(), key=lambda s: s.Volume())
    pins_all = [
        pin.rotate(O, (0, 0, 1), 0 if direction > 0 else 180).translate((x, y, 0))
        for (x, y, w), direction in zip(KEYS, directions)
        for pin in sw.Solids()[1:6]
    ]
    assert len(pins_all) == 295
    pin_volume = abs(bare.intersect(cq.Compound.makeCompound(pins_all)).Volume())
    print('5-pin STEP to bare board (baseline)', pin_volume, flush=True)
    assert pin_volume < 1.e-5

    shoe = sw.Solids()[0]
    shoulder = min(f.Center().z for f in shoe.Faces() if f.BoundingBox().zlen < 1e-5 and f.Center().z > PZ - 1)
    offset = PZ - shoulder
    print('baseline shoulder difference', offset, flush=True)
    assert abs(offset - 0.27) < 0.005

    plate_deck = plate_p1().translate((0, 0, PZ))
    test_deck = plate_deck.intersect(block(18, 18, -10, 0, 0, 0, -38.1)).translate((0, 38.1, 0))
    v = [shoe.translate((0, 0, z)).intersect(test_deck).Volume() for z in (0, offset)]
    print('baseline plate interference raw, flange aligned', v, flush=True)

    # Evaluate against new A/B/C manufacturing coupon (deck->coupon top is Z=0, plate Z=-1.5..0)
    option_volumes = [
        abs(shoe.translate((x, 0, offset - PZ)).intersect(coupon).Volume())
        for x, _, _, _, _ in COUPON_SPECS
    ]
    print('baseline A B C overlap (flange aligned)', option_volumes, flush=True)
    # Physical expectation for sharp-cornered R0 Constantino baseline:
    # B (Dalco R0.50) clashes MORE than A (P1.2 R0.30); C (dogbone R0.50) clears completely!
    assert abs(v[1] - option_volumes[0]) < 1e-5
    assert option_volumes[1] > option_volumes[0] > 1e-5, option_volumes
    assert option_volumes[2] < 1e-5, option_volumes

    # Also test baseline vs Dalco actual STEP cutout (PCB-local)
    shoe_pcb = shoe.translate((0, 0, -(PZ + PCB_TOP)))
    dalco_v = None
    if dalco_cutout_pcb is not None:
        dalco_raw = abs(shoe_pcb.intersect(dalco_cutout_pcb).Volume())
        dalco_aln = abs(shoe_pcb.translate((0, 0, offset)).intersect(dalco_cutout_pcb).Volume())
        assert abs(dalco_aln - option_volumes[1]) < 1e-3, (dalco_aln, option_volumes[1])
        dalco_v = [round(dalco_raw, 6), round(dalco_aln, 6)]

    # 12-cap × 3-travel upper-housing checks (unchanged)
    caps, _ = read_caps()
    upper_result = {}
    for (_, y, w), s in zip(KEYS, directions):
        kind = profile(y, w)
        key = kind + ('_plus' if s > 0 else '_minus')
        if key in upper_result:
            continue
        cap = caps[kind]
        body = sw.Solids()[6].rotate(O, (0, 0, 1), 0 if s > 0 else 180)
        clash = [cap.translate((0, 0, -t)).intersect(body).Volume() for t in (0, 2, 4)]
        assert max(map(abs, clash)) < 1.e-5
        upper_result[key] = [round(abs(n), 6) for n in clash]
        print(key, upper_result[key], flush=True)

    return dict(
        source=BASELINE_SPEC['url'],
        commit=BASELINE_SPEC['commit'],
        license=BASELINE_SPEC['license'],
        sha256=digest,
        pins_overlap_mm3=pin_volume,
        flange_offset=offset,
        plate_overlap_mm3=v,
        dalco_actual_overlap_raw_aligned_mm3=dalco_v,
        upper_overlap_0_2_4_mm3=upper_result,
        trial_labels=[c[4] for c in COUPON_SPECS],
        trial_width_radius=[[c[1], c[2]] for c in COUPON_SPECS],
        trial_dogbone_r=[c[3] for c in COUPON_SPECS],
        trial_clash_mm3=option_volumes,
    )


def find_plus1_1u_key():
    drills = list(_drills())

    def has_drill(size, x, y):
        return any(d0 == size and math.hypot(u - x, v - y) < 0.025 for d0, u, v in drills)

    for kx, ky, kw in KEYS:
        if kw == 1 and has_drill(1.5, kx + 2.54, ky + 5.08) and has_drill(1.5, kx - 3.81, ky + 2.54):
            return kx, ky
    raise RuntimeError('No +1 oriented 1u key found')


def authoritative_switches(pcb, hole_coupons_pcb, p12_cutout_pcb, dalco_cutout_pcb):
    """Audit koktoh Silent Alpaca and kiswitch SW_Cherry_MX_PCB using exact orientation normalization."""
    bare_pcb_deck = max(pcb.Solids(), key=lambda s: s.Volume())
    test_kx, test_ky = find_plus1_1u_key()
    bare_pcb_at_0 = bare_pcb_deck.translate((-test_kx, -test_ky, -(PZ + PCB_TOP)))

    cutouts = {
        'P1.2_actual_R0.30': p12_cutout_pcb,
    }
    if dalco_cutout_pcb is not None:
        cutouts['Dalco_actual_R0.50'] = dalco_cutout_pcb
    for label, shape in hole_coupons_pcb.items():
        cutouts[label] = shape

    results = {}
    for spec in AUTHORITATIVE_SPECS:
        mid = spec['id']
        dst, digest = ensure_verified_file(spec)
        sw = cq.importers.importStep(str(dst)).val()
        norm_notes = []
        if spec['rotate_x_deg']:
            sw = sw.rotate(O, (1, 0, 0), spec['rotate_x_deg'])
            norm_notes.append(f"rotate_x({spec['rotate_x_deg']}deg)")
        sw = sw.translate((0, 0, -spec['z_pcb_raw']))
        norm_notes.append(f"translate_z({-spec['z_pcb_raw']:+.4f})")

        # Exact XY centering on center post at z=-1.0 (same method as work/models/audit_candidates.py)
        pin_sec0 = section_components_xy(sw, -1.0)
        post_c = pin_sec0[0]
        dx, dy = -post_c['cx'], -post_c['cy']
        if abs(dx) > 1e-4 or abs(dy) > 1e-4:
            sw = sw.translate((dx, dy, 0))
            norm_notes.append(f'translate_xy({dx:+.4f}, {dy:+.4f})')

        pin_sec1 = section_components_xy(sw, -1.0)
        pm = match_pins_cherry(pin_sec1)
        assert pm['n_matched'] == 5, pm
        if pm['rot_deg'] != 0:
            sw = sw.rotate(O, (0, 0, 1), pm['rot_deg'])
            norm_notes.append(f"rotate_z({pm['rot_deg']}deg)")
            pin_sec1 = section_components_xy(sw, -1.0)
            pm = match_pins_cherry(pin_sec1)
            assert pm['rot_deg'] == 0

        sols = sw.Solids()
        housing = cq.Compound.makeCompound([sols[i] for i in spec['housing_indices']])
        pin_solids = [sols[i] for i in spec['pin_indices']]
        stem_solid = sols[spec['stem_index']]

        # Flange datum check: must be 5.00 mm ± 0.01 mm above PCB top
        flange_z = find_flange_underside_z(housing)
        flange_err = flange_z - PLATE_TOP_Z
        assert abs(flange_err) < 0.01, (mid, flange_z, flange_err)

        # 5-pin bare-PCB overlap (z < -0.02 excludes flush Z=0 seating surface)
        pin_clip_box = cq.Solid.makeBox(20, 20, 10, (-10, -10, -10.02))
        under_pins = cq.Compound.makeCompound([
            s.intersect(pin_clip_box) for s in pin_solids if s.BoundingBox().zmin < -0.1
        ])
        pin_overlap = abs(under_pins.intersect(bare_pcb_at_0).Volume())
        if mid == 'sw_koktoh_silent_alpaca':
            assert pin_overlap < 1e-5, (mid, pin_overlap)
        elif mid == 'sw_kiswitch_mx_pcb':
            assert 0.10 < pin_overlap < 0.16, (mid, pin_overlap)

        # Decompose plate interference across P1.2, Dalco actual, and coupon A/B/C
        cutout_res = {}
        for cname, cshape in cutouts.items():
            cutout_res[cname] = decompose_interference(mid, housing, cshape)
            r = cutout_res[cname]
            print(
                f"{mid} | {cname}: total={r['total_mm3']:.6f} rigid={r['rigid_corner_or_body_mm3']:.6f} "
                f"elastic={r['elastic_total_mm3']:.6f} {r['by_category_mm3']}",
                flush=True,
            )

        # Physics assertions matching authoritative switch geometry
        if mid == 'sw_koktoh_silent_alpaca':
            assert cutout_res['P1.2_actual_R0.30']['rigid_corner_or_body_mm3'] < 1e-6
            assert cutout_res['A_14.00_R0.30_laser']['rigid_corner_or_body_mm3'] < 1e-6
            assert cutout_res['B_14.00_R0.50_dalco_cnc']['rigid_corner_or_body_mm3'] < 1e-6
            assert cutout_res['C_14.00_R0.50_dogbone_R0.50']['rigid_corner_or_body_mm3'] < 1e-6
            assert 0.12 < cutout_res['A_14.00_R0.30_laser']['elastic_total_mm3'] < 0.15
            if 'Dalco_actual_R0.50' in cutout_res:
                assert cutout_res['Dalco_actual_R0.50']['rigid_corner_or_body_mm3'] < 1e-3
        elif mid == 'sw_kiswitch_mx_pcb':
            assert cutout_res['P1.2_actual_R0.30']['rigid_corner_or_body_mm3'] < 1e-3
            assert cutout_res['A_14.00_R0.30_laser']['rigid_corner_or_body_mm3'] < 1e-3
            assert cutout_res['C_14.00_R0.50_dogbone_R0.50']['rigid_corner_or_body_mm3'] < 1e-3
            assert 0.005 < cutout_res['B_14.00_R0.50_dalco_cnc']['rigid_corner_or_body_mm3'] < 0.01
            assert abs(cutout_res['A_14.00_R0.30_laser']['by_category_mm3'].get('elastic_crush_rib', 0.0) - 0.69) < 0.01
            if 'Dalco_actual_R0.50' in cutout_res:
                assert 0.005 < cutout_res['Dalco_actual_R0.50']['rigid_corner_or_body_mm3'] < 0.01

        results[mid] = dict(
            provenance=dict(
                url=spec['url'],
                commit=spec['commit'],
                license=spec['license'],
                sha256=digest,
                local_path=str(dst.relative_to(REPO)).replace('\\', '/'),
            ),
            solid_count=len(sols),
            normalization=norm_notes,
            flange_datum_z_mm=round(flange_z, 4),
            flange_error_vs_5p00_mm=round(flange_err, 4),
            test_key_xy_mm=[test_kx, test_ky],
            pins_max_center_err_mm=round(pm['max_err'], 4),
            pins_overlap_bare_pcb_mm3=round(pin_overlap, 6),
            stem_top_z_above_pcb_mm=round(stem_solid.BoundingBox().zmax, 4),
            cutouts=cutout_res,
        )
        print(
            f"{mid} summary: flange_z={flange_z:.4f} err={flange_err:+.4f} "
            f"pin_err={pm['max_err']:.4f} pin_ov={pin_overlap:.6f}",
            flush=True,
        )
    return results


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be on')
    asm_sha = hashlib.sha256((OUT / 'assembly.step').read_bytes()).hexdigest()
    dirs, holes, pcb = pins()
    sweep = insert(pcb)

    coupon, hole_coupons_pcb, coupon_meta = build_coupon()
    p12_cutout_pcb = extract_plate_cutout_pcb(plate_p1(), 0.0, -38.1, PLATE_TOP_Z, half=12.0)

    dalco_meta = dict(
        path=str(DALCO_PLATE_PATH.relative_to(REPO)).replace('\\', '/'),
        exists=DALCO_PLATE_PATH.exists(),
        sha256=None,
        cutout_center_mm=list(DALCO_CUTOUT_XY),
        nominal_cutout='14.00 x 14.00 R0.50',
    )
    dalco_cutout_pcb = None
    if DALCO_PLATE_PATH.exists():
        dalco_meta['sha256'] = hashlib.sha256(DALCO_PLATE_PATH.read_bytes()).hexdigest()
        dalco_plate = cq.importers.importStep(str(DALCO_PLATE_PATH)).val()
        dalco_cutout_pcb = extract_plate_cutout_pcb(dalco_plate, *DALCO_CUTOUT_XY, PCB_TOP_TO_PLATE_BOT, half=12.0)

    baseline = switches(dirs, pcb, coupon, hole_coupons_pcb, p12_cutout_pcb, dalco_cutout_pcb)
    auth = authoritative_switches(pcb, hole_coupons_pcb, p12_cutout_pcb, dalco_cutout_pcb)

    report = dict(
        assembly_step_sha256=asm_sha,
        holes=holes,
        approach_aabb_hits=sweep,
        community_switch_screen=baseline,
        authoritative_switches=dict(
            coordinate_frame='PCB-local: Z=0 at PCB top, plate Z=[3.50, 5.00] mm (1.50 mm thick)',
            coupon=coupon_meta,
            dalco_reference_plate=dalco_meta,
            switches=auth,
        ),
    )
    (HERE / 'results.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('wrote', HERE / 'results.json', flush=True)


if __name__ == '__main__':
    main()
