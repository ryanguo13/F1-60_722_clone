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
from plate import KEYS, _rectangle, MX, MX_R, H, T, R, SLOT_W, SLOT_H, SLOT_R, SLOT_SHIFT
from plate import W as PLATE_W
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
STRIP_Y=49.3
STRIP_W=1.5
BAR_Z=-27.6   # 2.13 mm between port and trim slot
FOOT=[(x,(y-BASE*SIN)/COS) for x,y in SCREWS]

# CHERRY MX Series p. 10-4. Multiple spacings exist on the same PCB.
# Keep R2 archive reproducible while using 4.50" spacing on the 7u here.
_STAB_SPECS = [
    (cx + side * (57.15 if w == 7 else 11.938), cy, 1 if w == 7 else -1)
    for cx, cy, w in KEYS if w >= 2 for side in (-1, 1)
]
SLOTS = [(x, y + sign * SLOT_SHIFT) for x, y, sign in _STAB_SPECS]

def plate_p1():
    mx,stab=_rectangle(MX,MX,MX_R),_rectangle(SLOT_W,SLOT_H,SLOT_R)
    holes=[mx.translate((x,y,0)) for x,y,_ in KEYS]
    holes.extend(stab.translate((x,y,0)) for x,y in SLOTS)
    plate=cq.Solid.extrudeLinear(_rectangle(PLATE_W,H,R),holes,(0,0,-T))
    tools=[block(18.6,8,-3,1,.85,x,math.copysign(47.55+4,y)) for x,y in SCREWS]
    return plate.cut(*tools).clean()

WINDOW_HALF=143.625

def print_window(x):
    # Extend only the two end walls. Keep WKL islands, end radii and Y.
    y=48.125
    a,b=104.775-9.025,104.775+9.025
    tip=-29.075
    path=[(-x,y),(-x,-y),(-b,-y),(-b,tip),(-a,tip),(-a,-y),
          (a,-y),(a,tip),(b,tip),(b,-y),(x,-y),(x,y)]
    w=cq.Workplane().polyline(path).close().val()
    w=w.fillet2D(1.5,[v for v in w.Vertices() if abs(v.X)>140])
    w=w.fillet2D(.55,[v for v in w.Vertices() if 90<abs(v.X)<120])
    return cq.Solid.extrudeLinear(w,[],(0,0,14)).translate((0,0,-10))

def rim(window_half=WINDOW_HALF):
    s=block(W,D,SEAT,0,1.5)
    s=round_edges(s,1.5,[e for e in s.Edges() if abs(e.Center().z)<.001])
    # Six lands extend to the window. The embedding tool contacts a flat surface.
    pocket=block(288.3,102.4,SEAT-1,-5.8,2.9)
    lands=[block(16.4,14,SEAT-2,-4,0,x,y-math.copysign(1.0,y)) for x,y in SCREWS]
    pocket=pocket.cut(*lands)
    s=s.cut(pocket).cut(print_window(window_half)).clean()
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
