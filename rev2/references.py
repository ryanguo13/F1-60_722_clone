"""Probe the original STEP files. All returned dimensions are mm."""
import math
from pathlib import Path
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'ref'


def solids(name):
    return cq.importers.importStep(str(REF / name)).solids().vals()


def udb_reference(x, y, z):
    """C3 board centre XY, bare board underside at z and port towards +Y."""
    items = solids('udb_c3.step')
    board = max(items, key=lambda s: s.Volume())
    b = board.BoundingBox()
    assert abs(b.xlen - 18) < .001 and abs(b.ylen - 16.5) < .001
    holes = []
    for f in board.Faces():
        bb = f.BoundingBox()
        if f.geomType() == 'CYLINDER' and abs(bb.xlen - 2.2) < .001:
            holes.append(tuple(round(v, 4) for v in (bb.center - b.center).toTuple()[:2]))
    assert sorted(holes) == [(a,b_) for a in (-7,7) for b_ in (-6.25,6.25)]
    return cq.Compound.makeCompound(items).translate((x-b.center.x,y-b.center.y,z-b.zmin))


def check():
    for file in ('geon/F1-8X_722_RENDER.stp', 'geon/F2-60_RENDER.stp'):
        top = max(solids(file), key=lambda s:s.BoundingBox().xlen)
        faces = [f for f in top.Faces() if f.geomType() == 'PLANE'
                 and .95 < f.normalAt().z < .999]
        n = max(faces, key=lambda f:f.Area()).normalAt()
        angle = math.degrees(math.acos(n.z))
        print(file, 'top width', round(top.BoundingBox().xlen,4),
              'normal', n, 'slope', round(angle,4))
        assert abs(angle-9) < .001
    u = udb_reference(0,0,0)
    print('UDB C3: 18 x 16.5, four D2.2 at 14 x 12.5. Overall height',
          round(u.BoundingBox().zlen,4))


if __name__ == '__main__':
    check()
