"""60% enclosure. Work in deck coordinates. Rotate once for the table assembly."""
import math
from pathlib import Path
import cadquery as cq
from references import udb_reference
from plate import make_plate

OUT=Path(__file__).resolve().parent/'out'
OUT.mkdir(exist_ok=True)
W,D=295.05,120.0
ANGLE=9.0
SIN,COS=math.sin(math.radians(ANGLE)), math.cos(math.radians(ANGLE))
FRONT=17.0                         # theoretical front edge to metal base
BASE=-FRONT-D/2*SIN
TABLE=BASE-1.0
PZ=-6.6
SEAT=-8.9
PORT_X=114
BAR_Z=-26.0
DB_Z=-20.4
DB_Y=47.7
PORT_Z=DB_Z+3.23
SCREWS=[(x,y) for x in (-136,0,136) for y in (-53.4,53.4)]
WEIGHTS=[-92,0,92]
O=(0,0,0)
def desk(s):
    return s.rotate(O,(1,0,0),ANGLE)

def local(s):
    return s.rotate(O,(1,0,0),-ANGLE)

def block(w,d,z0,z1,r=0,x=0,y=0):
    wire=cq.Workplane().rect(w,d).val()
    if r:
        wire=wire.fillet2D(r,wire.Vertices())
    return cq.Solid.extrudeLinear(wire,[],(0,0,z1-z0)).translate((x,y,z0))

def cyl(x,y,r,z0,z1):
    return cq.Solid.makeCylinder(r,z1-z0,(x,y,z0))

def cross(w,h,y0,y1,r,x,z):
    return block(w,h,-y1,-y0,r,x,z).rotate(O,(1,0,0),90)

def wedge(w,d,top,base,cy=0):
    return block(w,d,-48,top,0,0,cy).cut(local(block(400,250,-90,base)))

def round_edges(s,r,edges=None):
    return s.Solids()[0].fillet(r,edges if edges is not None else s.Edges())

def cut_window():
    # Switch clearance 0.5 outside grid. The two islands join the front rail.
    x,y=143.375,48.125
    a,b=104.775-9.025,104.775+9.025
    tip=-29.075
    path=[(-x,y),(-x,-y),(-b,-y),(-b,tip),(-a,tip),(-a,-y),
          (a,-y),(a,tip),(b,tip),(b,-y),(x,-y),(x,y)]
    w=cq.Workplane().polyline(path).close().val()
    w=w.fillet2D(1.5,[v for v in w.Vertices() if abs(v.X)>140])
    w=w.fillet2D(.55,[v for v in w.Vertices() if 90<abs(v.X)<120])
    return cq.Solid.extrudeLinear(w,[],(0,0,14)).translate((0,0,-10))

def handle():
    b=cross(W-13.4,7.65,D/2-1.8,D/2+2,1.85,0,BAR_Z)
    return round_edges(b,1.5,[e for e in b.Edges() if e.Center().y>D/2+1.99])

def top():
    shell=round_edges(wedge(W,D,0,BASE),1.5)
    # Concealed skirt and a continuous mechanical stop around the plate.
    shell=shell.cut(block(W-5.6,D-5.6,-60,SEAT,2))
    shell=shell.cut(block(287.3,101.6,SEAT-.1,-5.8,2.75))
    shell=shell.cut(cut_window())
    edge=[e for e in shell.Edges() if abs(e.Center().z)<1e-5
          and abs(e.Center().x)<144 and abs(e.Center().y)<49]
    shell=round_edges(shell,.8,edge)
    shell=shell.cut(cross(W-13,8,58,65,2,0,BAR_Z))
    shell=shell.cut(cross(17,7.6,55,65,2.6,PORT_X,PORT_Z))
    # M2.5 x 0.45 blind tap drills from the underside.
    shell=shell.cut(*[cyl(x,y,1.025,SEAT-.2,-2.8) for x,y in SCREWS])
    return shell.clean()

FEET=[(x,(y-(BASE+.1)*SIN)/COS) for x in (-136,0,136) for y in (-52.2,52.2)]
def weight(x):
    # A single piece with two seat depths. Relief at the right rear for the C3.
    s=block(79.6,59.6,-21.6,-17.8,3.85,x,15.5)
    s=s.fuse(block(79.6,29.6,-25.6,-21.6,3.85,x,30.5)).clean()
    if x>0:
        s=s.cut(block(31,32,-30,-15,3,PORT_X,42))
    if x<0:
        for cx,cy,w,d in ((-97,28,17,9),(-116,27,10,7),(-116,7,10,7),(-74,7,10,7)):
            s=s.cut(block(w,d,-19.0,-16,1.5,cx,cy))
    for y in (6,36):
        s=s.cut(cyl(x,y,1.4,-30,-14),
                cq.Solid.makeCone(1.4,3.0,1.6,(x,y,-19.2)))
    return s

def base_shell():
    # 0.20 clearance to skirt. At the front the floor follows the table.
    b=wedge(W-6,D-6,SEAT,BASE+.1)
    b=round_edges(b,2.2,[e for e in b.Edges() if e.BoundingBox().zlen>4
                         and e.BoundingBox().ylen<.01])
    b=round_edges(b,.35,[e for e in b.Edges()
                 if abs(desk(e).Center().z-BASE-.1)<.01])
    void=block(286.4,96.2,-17.6,5,2)
    void=void.cut(local(block(400,250,-60,BASE+2.0)))
    b=b.cut(void)
    for x,y in SCREWS:
        bearing=-12.9 if y<0 else -20.9
        b=b.cut(cyl(x,y,1.4,-40,0),cyl(x,y,2.55,-42,bearing))
    for x,y in FEET:
        b=b.cut(local(block(10.4,8.4,BASE-2,BASE+.6,1.7,x,y)))
    for x in WEIGHTS:
        pocket=block(80,60,-21.6,0,4,x,15.5).fuse(block(80,30,-25.6,0,4,x,30.5))
        if x>0:
            pocket=pocket.cut(block(30,31.4,-30,5,3,PORT_X,42))
        b=b.cut(pocket)
        for y,h in ((6,4),(36,8)):
            b=b.cut(cyl(x,y,1.025,-17.6-h-3.4,-15))
    # C3 pocket, open connector tunnel and JST cable lead-in.
    b=b.cut(block(19.2,17.6,DB_Z,0,2,PORT_X,DB_Y))
    b=b.cut(cross(17,7.6,DB_Y+8.15,62,2.6,PORT_X,PORT_Z))
    b=b.cut(block(11,16,DB_Z,-12,1.5,PORT_X,34))
    b=b.cut(*[cyl(PORT_X+dx,DB_Y+dy,.8,DB_Z-4,0)
              for dx in (-7,7) for dy in (-6.25,6.25)])
    return b.clean()

def parts():
    items={'01_TOP':top(),'02_BOTTOM':base_shell(),
           '03_PLATE':make_plate().translate((0,0,PZ)), '04_HANDLE':handle()}
    for i,x in enumerate(WEIGHTS):
        items[f'05_WEIGHT_{i+1}']=weight(x)
    for i,(x,y) in enumerate(FEET):
        items[f'06_FOOT_{i+1}']=local(block(10,8,TABLE,BASE+.6,1.5,x,y))
    # Represent the compression state of the 1 mm upper/lower PORON strips.
    for y in (-49.3,49.3):
        spans=[(-139,139)] if y<0 else [(-139,PORT_X-11),(PORT_X+11,139)]
        for left,right in spans:
            for z in (SEAT,PZ):
                items[f'07_PAD_{len(items)-12:02}']=block(right-left,1.8,z,z+.8,.4,(left+right)/2,y)
    return items

def build():
    a=cq.Assembly(name='F1_60_MX_WKL_R2')
    colors=['#c6c7c9','#adb1b7','#3f4850','#5b504b','#b37351','#36393c','#a93330']
    for name,s in parts().items():
        print(name,round(s.Volume(),2),s.isValid(),len(s.Solids()),flush=True)
        assert s.isValid() and len(s.Solids())==1
        idx=int(name[:2])-1
        if idx<=4 and idx!=2:
            s.exportStep(str(OUT/(name[3:].lower()+'.step')))
        c=colors[idx]
        rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
        a.add(desk(s),name=name,color=cq.Color(*rgb))
    a.export(str(OUT/'assembly.step'))

if __name__=='__main__':
    build()

