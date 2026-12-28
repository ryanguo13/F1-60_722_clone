"""JLC P1, mm in the R2.1 typing plane. Do not write into the metal output tree."""
from pathlib import Path
import sys
import math
import cadquery as cq

HERE=Path(__file__).resolve().parent
OUT=HERE/'out'
PRINT=OUT/'01_print'
FLAT=OUT/'02_plate'
for folder in (PRINT,FLAT):
    folder.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(HERE.parent/'rev2'))
import case as metal
from case import block, cyl, cross, local, desk, round_edges, O, COS, SIN, ANGLE
from case import W, PZ, SEAT, PORT_X, PORT_Z, DB_Z, DB_Y
from plate import make_plate
from coupons import mesh,verify_dxf

D=125.6
FRONT=17.0
BASE=-FRONT-D/2*SIN
TABLE=BASE-1
XS=(-131.5,0,131.5)
YS=(-55.45,55.45)
SCREWS=[(x,y) for y in YS for x in XS]
PILOT=3.6
DEPTH=5
STRIP_Y=49.4
BAR_Z=-27.6   # 2.13 mm between port and trim slot
FOOT=[(x,(y-BASE*SIN)/COS) for x,y in SCREWS]

def plate_p1():
    plate=make_plate()
    tools=[block(18,8,-3,1,.85,x,math.copysign(47.55+4,y)) for x,y in SCREWS]
    return plate.cut(*tools).clean()

def rim():
    s=block(W,D,SEAT,0,1.5)
    s=round_edges(s,1.5,[e for e in s.Edges() if abs(e.Center().z)<.001])
    # Six lands extend to the window. The embedding tool contacts a flat surface.
    pocket=block(288.3,102.4,SEAT-1,-5.8,2.9)
    lands=[block(16.4,14,SEAT-2,-4,0,x,y-math.copysign(1.0,y)) for x,y in SCREWS]
    pocket=pocket.cut(*lands)
    s=s.cut(pocket).cut(metal.cut_window()).clean()
    edges=[e for e in s.Edges() if abs(e.Center().z)<.001 and
           abs(e.Center().x)<144 and abs(e.Center().y)<49]
    s=round_edges(s,.8,edges)
    return s.cut(*[cyl(x,y,PILOT/2,SEAT-.3,SEAT+DEPTH) for x,y in SCREWS]).clean()

def check_rim(top,plate):
    for s in (top,plate):
        assert s.isValid() and len(s.Solids())==1
    gap=plate.translate((0,0,PZ)).distance(top)
    print('Plate gap',round(gap,4))
    assert gap>.54
    for x,y in SCREWS:
        hole=cyl(x,y,PILOT/2,SEAT-.1,SEAT+DEPTH)
        collar=block(14.2,14.2,SEAT,SEAT+DEPTH,0,x,y).cut(hole)
        assert collar.cut(top).Volume()<1e-5
        assert hole.intersect(top).Volume()<1e-5
        assert block(14.2,14.2,-45,SEAT,0,x,y).intersect(top).Volume()<1e-5
        assert cyl(x,y,5,SEAT+DEPTH,0).cut(top).Volume()<1e-5
    print('6 open 14.2 mm square lands, pilot D3.6 x 5, roof',-SEAT-DEPTH)

def export_rim():
    t,p=rim(),plate_p1()
    check_rim(t,p)
    verify_dxf(p,FLAT/'P1_MX_WKL_1p50.dxf',67)
    p.exportStep(str(FLAT/'P1_MX_WKL_1p50.step'))
    t=t.rotate(O,(1,0,0),180)
    t.exportStep(str(PRINT/'P1_TOP_6xM3.step'))
    mesh(t,PRINT/'P1_TOP_6xM3.stl')

if __name__=='__main__':
    export_rim()
