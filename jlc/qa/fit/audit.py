"""Audit the shipped JLC assembly, in deck coordinates. Units mm and mm^3.
Expected failures are negative controls, never manufacturing acceptance.
Run with work/cad/Scripts/python.exe jlc/qa/fit/audit.py (without -O).
"""
from pathlib import Path
import hashlib
import itertools
import json
import math
import sys

if not __debug__:
    raise RuntimeError("Re-run without -O to enable geometry assertions")
HERE = Path(__file__).resolve().parent
JLC = HERE.parents[1]
sys.path.insert(0, str(JLC))
import cadquery as cq
from design import (_STAB_SPECS, KEYS, PZ, SCREWS, SEAT, PILOT, DEPTH, PORT_X, PORT_Z,
                    DB_Y, DB_Z, BAR_Z, STRIP_W, STRIP_Y, block, cyl, cross, local)
from housing import THRU_R, CB_R, SLOT_EXTRA, C3_DEPTH, C3_HOLES, bearing
from references import udb_reference
from plate import pcb_reference, _drills
from route import route

ASSEMBLY = JLC / 'out/assembly.step'
EPS = 1e-5
RESULT = {}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clash(a, b):
    return abs(a.intersect(b).Volume())


def clean(x):
    if isinstance(x, float):
        return round(x, 6) if abs(x) > 5e-7 else 0.
    if isinstance(x, (list, tuple)):
        return [clean(i) for i in x]
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    return x


def log(name, **values):
    RESULT[name] = clean(values)
    print(name, RESULT[name], flush=True)


def tol(span):
    return .30 if span <= 100 else .004 * span


def check_lock(top, tray, feet):
    # A pair of opposite dimensional errors means twice the pitch tolerance
    # divided equally between the two ends when the pattern is centred.
    dx = tol(max(x for x, y in SCREWS) * 2)
    dy = tol(max(y for x, y in SCREWS) * 2)
    locks = []
    for (x, y), foot in zip(SCREWS, feet):
        z = bearing(y)
        length = 8 if y < 0 else 16
        assert abs(z + length - SEAT - 3.3) < EPS
        hole = cyl(x, y, PILOT/2, SEAT, SEAT+DEPTH)
        collar = block(14.2, 14.2, SEAT, SEAT+DEPTH, 0, x, y).cut(hole)
        assert clash(hole, top) < EPS and collar.cut(top).Volume() < EPS
        assert clash(block(14.2, 14.2, -45, SEAT, 0, x, y), top) < EPS
        assert cyl(x, y, 5, SEAT+DEPTH, 0).cut(top).Volume() < EPS
        # Probe all quadrants on the actual STEP at nominal bore sizes.
        stats = []
        for u, v in [(0, 0), *itertools.product((-dx, dx) if x else (0,), (-dy, dy))]:
            head = cyl(x+u, y+v, 3, z-2.4, z)
            shank = cyl(x+u, y+v, 1.5, z, SEAT)
            driver = cyl(x+u, y+v, 3, -55, z-2.4)
            assert all(clash(g, tray) < EPS for g in (head, shank, driver))
            area = clash(head.translate((0, 0, .01)), tray)/.01
            stats.append((head.distance(foot), area))
        # Shrink the round ends and slot width by 0.30, shorten the straight
        # by 0.30. Equivalent on this straight extrusion to inflating the
        # probes by 0.15 radially and moving the end probes out by 0.15.
        ux = math.copysign(dx+.15, x) if x else 0.
        vy = math.copysign(dy, y)
        assert clash(cyl(x+ux, y+vy, 1.65, z, SEAT), tray) < EPS
        assert clash(cyl(x+ux, y+vy, 3.15, -55, z), tray) < EPS
        assert clash(cyl(x+ux, y+vy, 3.325, -55, z-2.4), tray) > EPS
        assert min(v for v, _ in stats) > .8 and min(a for _, a in stats) > 0
        locks.append(dict(x=x, y=y, length=length, states=len(stats), foot=stats[0][0],
                          min_foot=min(v for v, _ in stats), min_seat_mm2=min(a for _, a in stats)))
    # Pitch and diameters are independent dimensions in this screen.
    # Extra tests reduce the distance between the semicircle centres as well.
    def margins(thru, cb, land):
        miss = math.hypot(max(0, dx-land/2), dy)
        return dict(at_center=(thru-3-.30)/2-dy,
                    at_end=(thru-3-.30)/2-miss, head_at_end=(cb-6-.30)/2-miss,
                    driver_6_35=(cb-6.35-.30)/2-miss)
    nominal = margins(2*THRU_R, 2*CB_R, SLOT_EXTRA)
    reduced = margins(2*THRU_R, 2*CB_R, SLOT_EXTRA-.30)
    assert reduced['at_end'] > 0 and reduced['head_at_end'] > 0
    # Assume 0.2 length variation, 0.1 recess, 0.3 seat, no debris.
    entry_lo, entry_hi = 3.3-.2-.3, 3.3+.2+.3
    log('locks', screw_positions=locks, opposed_dx=dx, opposed_dy=dy,
        P11=margins(3.8, 7., 1.6), P12=nominal, P12_short_slot=reduced,
        min_overlap=min(3., entry_lo-.10), min_tip_gap=DEPTH-.30-entry_hi,
        M3_pilot_range=[PILOT-.3, PILOT+.3], insert_outer_diameter=4.,
        M3_nominal_tip_gap=DEPTH-3.3, M3_engagement_geometric=min(3.3, 3.))


def check_db(tray, db):
    tests = []
    for dz in [0, .25, .5, *range(1, 13)]:
        tests.append(clash(db.translate((0, 0, dz)), tray))
    assert max(tests) < EPS
    tools = []
    for x, y in C3_HOLES:
        # Check the 1.6 mm pilot and 2.2 to 3.2 mm support ring on the tray.
        hole = cyl(x, y, .8, DB_Z-C3_DEPTH, DB_Z)
        assert clash(hole, tray) < EPS
        assert abs(clash(hole.translate((0, 0, -.1)), tray) - math.pi*.8**2*.1) < EPS
        ring = cyl(x,y,1.6,DB_Z-.3,DB_Z).cut(cyl(x,y,1.1,DB_Z-1,DB_Z+1))
        assert ring.cut(tray).Volume() < EPS
        # Board PCB holes are clearance holes. No thread helix is modelled.
        head = cyl(x, y, 1.8, DB_Z+1.6, DB_Z+3.1)
        assert max(clash(head, part) for part in (db, tray)) < EPS
        shank = cyl(x,y,1,DB_Z,DB_Z+1.6)
        assert clash(shank, db) < EPS
        for dia in (4., 5., 6.35):
            tool = cyl(x, y, dia/2, DB_Z+3.1, 6)
            v1, v2 = clash(tool, db), clash(tool, tray)
            if dia <= 5:
                assert max(v1, v2) < EPS
            if dia == 6.35 and y > DB_Y:
                assert min(v1, v2) > EPS
            tools.append(dict(x=x, y=y, diameter=dia, gap=min(tool.distance(db), tool.distance(tray)),
                              db_clash=v1, tray_clash=v2))
    # Board hole pitch errors in one direction. A 0.30 pitch mismatch puts
    # 0.15 on each side even after centring, vs only 0.10 available radially.
    log('daughterboard', insertion_samples=len(tests), max_clash=max(tests), tools=tools,
        M2_4_entry=4-1.6, raw_pilot_remainder=C3_DEPTH-(4-1.6),
        pitch_margin_if_0_30_mismatch=(2.2-2-.3)/2, pilot_range=[1.3, 1.9])
    usb = []
    for height in (6., 5.5):
        plug = cross(14, height, DB_Y+8.25, 68, 2.2, PORT_X, PORT_Z)
        for dz in (0, -.3, -.5, 1.2):
            q = plug.translate((0,0,dz))
            usb.append(dict(height=height, dz=dz, gap=q.distance(tray), clash=clash(q,tray)))
    assert usb[0]['clash'] < EPS and usb[1]['clash'] > EPS and usb[5]['clash'] < EPS
    log('usb', tests=usb)


def check_stack(top, tray, plate, trim, pads):
    supported = []
    for i, pad in enumerate(pads):
        bb = pad.BoundingBox()
        assert abs(bb.ylen-STRIP_W) < EPS and abs(abs(bb.center.y)-STRIP_Y) < EPS
        assert abs(bb.zlen-.8) < EPS
        areas = []
        for axis, obj in [(1 if i%2 else -1, top if i%2 else tray),
                          (-1 if i%2 else 1, plate)]:
            assert clash(pad, obj) < EPS
            contact = clash(pad.translate((0,0,axis*.01)), obj)/.01
            fraction = contact/(pad.Volume()/bb.zlen)
            assert abs(fraction-1) < EPS
            areas.append(contact)
        supported.append(min(areas))
    # Gap is the rigid housing stop. Independent total depth and plate errors.
    gap = max(p.BoundingBox().zmax for p in pads) - min(p.BoundingBox().zmin for p in pads)
    thickness = plate.BoundingBox().zlen
    assert abs(gap-3.1) < EPS and abs(thickness-1.5) < EPS
    offsets = [(0, 0), (.526, .222), (.526,.3), (.526,.4), (.8,0), (0,.65)]
    stress = []
    for dx,dy in offsets:
        v = max(clash(plate.translate((a*dx,b*dy,0)),top)
                for a,b in itertools.product((-1,1) if dx else (1,), (-1,1) if dy else (1,)))
        stress.append(dict(dx=dx, dy=dy, max_clash=v))
    assert stress[0]['max_clash'] < EPS and stress[-1]['max_clash'] > EPS
    log('stack', plate_top_gap=plate.distance(top), plate_tray_gap=plate.distance(tray),
        plate_translation=stress, pad_contact_mm2=supported, stop=gap,
        nominal_compression=1-(gap-thickness)/2,
        min_compression=1-(gap+.3-thickness+.05)/1.9,
        max_compression=1-(gap-.3-thickness-.05)/2.1,
        pad_edge_Y=plate.BoundingBox().ymax-STRIP_Y-STRIP_W/2,
        tray_pad_Y=STRIP_Y-STRIP_W/2-48.2)
    bed = max((f.BoundingBox() for f in tray.Faces() if f.geomType()=='PLANE'
               and abs(f.Center().z-BAR_Z)<EPS and f.BoundingBox().ylen<EPS),
              key=lambda bb: bb.xlen)
    bar = trim.BoundingBox()
    assert trim.distance(tray) > .19 and clash(trim, tray) < EPS
    assert clash(trim.translate((0, 0, .45)), tray) > EPS
    log('trim', slot=bed.xlen, length=bar.xlen, adhesive=bar.ymin-bed.ymax,
        nominal_side=(bed.xlen-bar.xlen)/2, nominal_top=(bed.zlen-bar.zlen)/2,
        old_total_X=bed.xlen*.996-280.45*1.004,
        min_total_X=bed.xlen*.996-bar.xlen*1.004, min_total_Z=bed.zlen-bar.zlen-.6,
        clash_dz_045=clash(trim.translate((0, 0, .45)), tray))


def check_internals(tray, db):
    pcb = pcb_reference().translate((0, 0, PZ))
    board = max(pcb.Solids(), key=lambda s:s.Volume())
    bz = board.BoundingBox().zmin
    assert len(pcb.Solids()) == 406 and len(db.Solids()) == 9
    cable = route()
    # Reduce false positives from unrelated parts and keep components separate.
    drills = list(_drills())
    holes = [(x,y) for d,x,y in drills if d == 1.5]
    errors = [min(math.hypot(u-x, v-y-sign*k) for d,u,v in drills if d == dia)
              for x,y,sign in _STAB_SPECS for dia,k in [(4.,8.255),(3.048,-6.985)]]
    assert len(errors) == 16 and max(errors) < .02
    pins = []
    for x,y,_ in KEYS:
        pins.append(cyl(x,y,1.8,PZ-9.5,PZ-6.60))
        for sign in (1,-1):
            pts = [(x+sign*a,y+sign*b) for a,b in ((2.54,5.08),(-3.81,2.54))]
            if all(min(math.dist(p,q) for q in holes)<.02 for p in pts):
                pins.extend(cyl(u,v,.65,PZ-10.0,PZ-6.60) for u,v in pts)
                break
    assert len(pins) == 177
    pin_set = cq.Compound.makeCompound(pins)
    harness = cq.Compound.makeCompound(cable)
    assert sorted(round(x,3) for x,y,_ in _STAB_SPECS if y < -30) == [-57.15,57.15]
    stabs = []
    for height in (2.,1.8):
        heads = [cyl(x,y+sign*d,2.25,bz-height,bz)
                 for x,y,sign in _STAB_SPECS for d in (8.255,-6.985)]
        assert len(heads) == 16
        target = min(heads, key=lambda h:h.distance(db))
        assert target.distance(db) > .65
        for down in (0., .7, .9):
            sample = target.translate((0,0,-down))
            stabs.append(dict(head_h=height, down=down, x=target.Center().x, y=target.Center().y,
                              gap=sample.distance(db), clash=clash(sample,db)))
    assert stabs[1]['clash'] > EPS and stabs[4]['clash'] < EPS and stabs[5]['clash'] > EPS
    hardware = cq.Compound.makeCompound(heads)
    log('hardware', max_stab_drill_error=max(errors), db_sensitivity=stabs, stabs_tray=hardware.distance(tray),
        stabs_wire=hardware.distance(harness), pins_tray=pin_set.distance(tray),
        pins_wire=pin_set.distance(harness), pins_db=pin_set.distance(db))
    log('cable', tray=[s.distance(tray) for s in cable], main=[s.distance(pcb) for s in cable],
        db=[s.distance(db) for s in cable])
    log('boards', pcb_tray=pcb.distance(tray), pcb_db=pcb.distance(db), pcb_bottom=bz)


def main():
    files = [ASSEMBLY, JLC.parent/'ref/udb_c3.step', JLC.parent/'ref/waffling60/waffling60-DB.step',
             JLC.parent/'ref/waffling60/waffling60-DB-gbr.zip', JLC.parent/'rev2/route.py']
    hashes = {str(f.relative_to(JLC.parent).as_posix()):digest(f) for f in files}
    log('inputs', sha256=hashes, units='mm, mm^2, mm^3', cadquery=cq.__version__,
        scope='P1.2: digital checks, stress cases and expected failures, no production release')
    solids = [local(s) for s in cq.importers.importStep(str(ASSEMBLY)).solids().vals()]
    assert len(solids)==18 and all(s.isValid() for s in solids)
    top, tray, plate, trim = solids[:4]
    db = udb_reference(PORT_X,DB_Y,DB_Z)
    check_lock(top, tray, solids[4:10])
    check_db(tray, db)
    check_stack(top, tray, plate, trim, solids[10:])
    check_internals(tray, db)
    assert all(hashes[f.relative_to(JLC.parent).as_posix()]==digest(f) for f in files)
    (HERE/'results.json').write_text(json.dumps(RESULT, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
