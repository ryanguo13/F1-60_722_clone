"""Nominal low-profile cable gauge. X/Y/Z are deck coordinates in millimetres."""
import cadquery as cq
import math
from case import block, cyl, desk, OUT

def route():
    # Exit horizontally from the main PCB, ramp down and turn into C3 from the front.
    # Radius 6 at the centre of the 90-degree bend. Use a section of an annulus.
    z=-16.65
    t=.90
    y=29.94
    r=6
    w=4.5
    z0=z-t/2
    z1=z+t/2
    corner=cyl(108,y+r,r+w/2,z0,z1).cut(cyl(108,y+r,r-w/2,z0-1,z1+1))
    corner=corner.intersect(block(12,12,-18,-15,0,114,y+r-6))
    a=cq.Workplane('XZ',origin=(0,y+w/2,0)).polyline(
        [(-89,-15.15),(-80,z0),(108,z0),(108,z1),(-80,z1),(-89,-14.25)]
    ).close().extrude(w).val()
    h=a.fuse(corner).clean()
    # Approximate the plugs outside the board-mounted sockets.
    left=block(3.12,5.5,-15.8,-13.65,.2,-90.56,y)
    # The board model has contact tails projecting 0.398 past the plastic.
    # Leave the mating/contact region out of this external gauge.
    left=left.cut(block(1,8,-14.75,-13,0,-92.18,y))
    right=block(5.5,3.93,-18.1,-16.1,.2,114,y+r+3.93/2)
    return [left,h,right]

if __name__=='__main__':
    a=cq.Assembly(name='CABLE_GAUGE_ONLY')
    shapes=route()
    for name,s in zip(['PCB_END','R6_BEND','C3_END'],shapes):
        assert s.isValid() and len(s.Solids())==1
        a.add(desk(s),name=name,color=cq.Color('#e67e22'))
    assert shapes[0].distance(shapes[1])<1e-5 and shapes[1].distance(shapes[2])<1e-5
    print('Centre path, approx mm',round(3.12+math.hypot(9,1.95)+188+math.pi*3+3.93,2))
    a.export(str(OUT/'cable_gauge.step'))
