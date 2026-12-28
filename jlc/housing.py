"""JLC P1 open-rib tray and assembly. Upper plate and frame are in design.py."""
from design import *
from references import udb_reference

BEARING={-1:SEAT-4.7,1:SEAT-12.7}
CB_R=3.7
THRU_R=2.2
SLOT_EXTRA=2.2
TRIM_W=W-15.8
TRIM_DEPTH=1.5
C3_DEPTH=4.5
FLOOR=2.8
C3_HOLES=[(PORT_X+dx,DB_Y+dy) for dx in (-7,7) for dy in (-6.25,6.25)]
# Cut from the inner side. The spine y=26.6..33.2 supports the cable.
BAYS=[(a,b,c,d) for a,b in ((-143.5,-49),(-45.5,45.5),(49,143.5))
      for c,d in ((-44,-9),(-5.5,26.6),(33.2,45.5)) if not (a==49 and c>30)]
BAYS.append((49,100,33.2,45.5))
BAYS.append((127,143.5,33.2,45.5))
# Axial slot at both end stations accommodates differential length shrinkage.
def slot(x,y,r,z0,z1):
    if x==0:
        return cyl(x,y,r,z0,z1)
    return (cq.Workplane('XY',origin=(x,y,z0)).slot2D(2*r+SLOT_EXTRA,2*r)
            .extrude(z1-z0).val())

def bearing(y):
    return BEARING[1 if y>0 else -1]

def trim():
    # 2 mm reveal with 0.2 mm adhesive, 0.4 mm vertical clearance at both edges.
    s=cross(TRIM_W,7.6,D/2-TRIM_DEPTH+.2,D/2+2,1.8,0,BAR_Z)
    return round_edges(s,1.5,[e for e in s.Edges() if e.Center().y>D/2+1.99])

def tray():
    shell=metal.wedge(W,D,SEAT,BASE)
    shell=round_edges(shell,1.5,[e for e in shell.Edges()
             if e.BoundingBox().zlen>2 and e.BoundingBox().ylen<.01])
    shell=round_edges(shell,1.5,[e for e in shell.Edges() if abs(desk(e).Center().z-BASE)<.01])
    floor_tool=local(block(400,240,-65,BASE+FLOOR))
    shell=shell.cut(block(288,96.4,-17.9,0,2.4).cut(floor_tool))
    wells=[]
    for a,b,c,d in BAYS:
        wells.append(block(b-a,d-c,-45,-17.6,2.7,(a+b)/2,(c+d)/2).cut(floor_tool))
    # Exposed pockets in the mating face lighten the solid nose and rear rail.
    # Leave the entire right rear port bay and clamp pads intact.
    for side in (-1,1):
        for l,r in ((-121,-9),(9,98 if side==1 else 121)):
            wells.append(block(r-l,7.4,-45,0,2.5,(l+r)/2,side*55)
                         .cut(floor_tool))
    shell=shell.cut(*wells).clean()
    shell=shell.cut(cross(W-13,8.4,D/2-TRIM_DEPTH,D/2+3,2.2,0,BAR_Z))
    # C3, USB relief and cable. Keep all four full support rings on the floor.
    # Flat rear of pocket spans the entire USB opening; avoid feather edges.
    shell=shell.cut(block(19.6,18.1,DB_Z,0,.8,PORT_X,DB_Y+.15))
    shell=shell.cut(cross(18.0,8.2,DB_Y+9.1,68,2.8,PORT_X,PORT_Z))
    shell=shell.cut(block(11,16,DB_Z,0,1.5,PORT_X,34))
    shell=shell.cut(*[cyl(x,y,.8,DB_Z-C3_DEPTH,0) for x,y in C3_HOLES])
    for x,y in SCREWS:
        shell=shell.cut(slot(x,y,THRU_R,-45,0),slot(x,y,CB_R,-45,bearing(y)))
    for x,y in FOOT:
        shell=shell.cut(local(block(12.6,10.6,BASE-2,BASE+.55,1.8,x,y)))
    return shell.clean()

def strips():
    for side in (-1,1):
        spans=[(-121,-10),(10,121)] if side<0 else [(-121,-10),(10,102)]
        for l,r in spans:
            for z in (SEAT,PZ):
                yield block(r-l,STRIP_W,z,z+.8,.35,(l+r)/2,side*STRIP_Y)

def parts():
    items={'01_TOP':rim(),'02_BOTTOM':tray(),'03_PLATE':plate_p1().translate((0,0,PZ)),
           '04_HANDLE':trim()}
    for i,(x,y) in enumerate(FOOT,1):
        items[f'06_FOOT_{i}']=local(block(12,10,TABLE,BASE+.55,1.5,x,y))
    for i,pad in enumerate(strips(),1):
        items[f'07_PAD_{i:02}']=pad
    return items

def export():
    a=cq.Assembly(name='F1_60_WKL_JLC_P1')
    colors={1:'#4d5156',2:'#494c51',3:'#839098',4:'#232527',6:'#252628',7:'#cd6547'}
    items=parts()
    for name,s in items.items():
        assert s.isValid() and len(s.Solids())==1, name
        print(name, round(s.Volume(),2))
        a.add(desk(s),name=name,color=cq.Color(colors[int(name[:2])]))
    assert len(items)==18
    a.export(str(OUT/'assembly.step'))
    for name,s in [('P1_BOTTOM',desk(items['02_BOTTOM'])),
                   ('P1_TRIM',items['04_HANDLE'].rotate(O,(1,0,0),90))]:
        s=s.translate((0,0,-s.BoundingBox().zmin))
        s.exportStep(str(PRINT/(name+'.step')))
        mesh(s,PRINT/(name+'.stl'))

if __name__=='__main__':
    export()
