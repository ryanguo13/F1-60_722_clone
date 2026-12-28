"""Repeatable B-rep interference tests. Use the same dimensions as the generator."""
from itertools import combinations
from housing import *
from route import route
from plate import pcb_reference, _drills
from design import _STAB_SPECS

def check():
    parts_in=parts()
    check_rim(parts_in['01_TOP'],plate_p1())
    assert PORT_Z-4.1-(BAR_Z+4.2)>2.1
    print('Rear lip',round(PORT_Z-4.1-(BAR_Z+4.2),2))
    bottom=parts_in['02_BOTTOM']
    # Check all six screw/driver approach paths before the feet are installed.
    for i,(x,y) in enumerate(SCREWS):
        z=bearing(y)
        length=8 if y<0 else 16
        assert abs(z+length-SEAT-3.3)<1e-6 and SEAT+DEPTH-z-length>1.69
        for dx in ((-SLOT_EXTRA/2,0,SLOT_EXTRA/2) if x else (0,)):
            probe=cyl(x+dx,y,3,-50,z).fuse(cyl(x+dx,y,1.5,z,SEAT))
            assert bottom.intersect(probe).Volume()<1e-6
        gap=parts_in[f'06_FOOT_{i+1}'].distance(cyl(x,y,3,z-2.4,z))
        print('M3',x,y,'head to foot',round(gap,3))
        assert gap>.8
    archive=cq.importers.importStep(str(OUT/'assembly.step')).solids().vals()
    assert len(archive)==len(parts_in)
    for loaded,expected in zip(archive,parts_in.values()):
        assert loaded.isValid() and abs(loaded.Volume()-expected.Volume())<max(.001,expected.Volume()*1e-6)
        assert (loaded.Center()-desk(expected).Center()).Length<.001
    print('STEP round trip',len(archive),'valid solids, matching volumes and centroids',flush=True)
    # Check an actual annular seat around each daughterboard hole.
    for dx in (-7,7):
        for dy in (-6.25,6.25):
            x,y=PORT_X+dx,DB_Y+dy
            ring=cyl(x,y,1.6,DB_Z-.3,DB_Z).cut(cyl(x,y,1.10,DB_Z-1,DB_Z+1))
            assert ring.cut(parts_in['02_BOTTOM']).Volume()<1e-6
    print('4 complete C3 seats, annuli D2.2 to D3.2')
    parts_in['C3']=udb_reference(PORT_X,DB_Y,DB_Z)
    parts_in['PCB']=pcb_reference().translate((0,0,PZ))
    pcb_z=max(parts_in['PCB'].Solids(),key=lambda s:s.Volume()).BoundingBox().zmin
    heads=[cyl(x,y+sign*d,2.25,pcb_z-2,pcb_z) for x,y,sign in _STAB_SPECS
           for d in (8.255,-6.985)]
    parts_in['stab_hardware']=cq.Compound.makeCompound(heads)
    gap=min(h.distance(parts_in['C3']) for h in heads)
    print('16 stabilizer envelopes D4.5 x 2 vs C3 minimum gap',round(gap,5))
    assert gap>.65
    parts_in['caps']=cq.Compound.makeCompound([block(w*19.05-.65,18.4,-5.5,12,.75,x,y)
                                               for x,y,w in KEYS])
    # Individual pin envelopes below the PCB, with orientation from Excellon.
    holes=[(x,y) for d,x,y in _drills() if d==1.5]
    pins=[]
    for x,y,w in KEYS:
        pins.append(cyl(x,y,1.8,PZ-9.5,PZ-6.60))
        for sign in (1,-1):
            pts=[(x+sign*a,y+sign*b) for a,b in ((2.54,5.08),(-3.81,2.54))]
            if all(min(math.dist(p,q) for q in holes)<.02 for p in pts):
                pins.extend(cyl(u,v,.65,PZ-10.0,PZ-6.60) for u,v in pts)
                break
        else:
            raise ValueError((x,y))
    parts_in['pin_gauge']=cq.Compound.makeCompound(pins)
    # M3 button/low head, shank extends into the nominal pre-install hole.
    parts_in['bolts']=cq.Compound.makeCompound([shape for x,y in SCREWS
        for z in [bearing(y)]
        for shape in (cyl(x,y,3,z-2.4,z),cyl(x,y,1.5,z,SEAT+3.3))])
    parts_in['plug']=cross(14,6,DB_Y+8.25,68,2.2,PORT_X,PORT_Z)
    parts_in['udb_heads']=cq.Compound.makeCompound([cyl(PORT_X+dx,DB_Y+dy,1.8,DB_Z+1.6,DB_Z+3.1)
                          for dx in (-7,7) for dy in (-6.25,6.25)])
    parts_in["JST_route"]=cq.Compound.makeCompound(route())
    # Broad-phase culling at solid level for the 406-component PCB.
    components={k:[(s,s.BoundingBox()) for s in a.Solids()] for k,a in parts_in.items()}
    def overlap(A,B):
        return all(getattr(A,d+'min')<getattr(B,d+'max')-1e-5 and
                   getattr(B,d+'min')<getattr(A,d+'max')-1e-5 for d in 'xyz')
    clashes=[]
    n=0
    for (k,a),(l,b) in combinations(parts_in.items(),2):
        for sa,A in components[k]:
            for sb,B in components[l]:
                if not overlap(A,B):
                    continue
                n+=1
                v=sa.intersect(sb).Volume()
                if abs(v)>1e-5:
                    print('CLASH',k,l,v,sa.Center(),sb.Center(),flush=True)
                    clashes.append((k,l,v))
    print('Checks',len(parts_in),'groups',n,'boolean intersections',len(clashes),'clashes')
    assert not clashes,clashes

if __name__=='__main__':
    check()

