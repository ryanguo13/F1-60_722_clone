"""Independent pin-map, housing travel and switch reference check, in deck mm."""
import csv, hashlib, json, math, sys, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent
JLC = HERE.parents[1]
sys.path[:0] = [str(JLC),str(HERE.parent/'keycaps')]
import cadquery as cq
from design import _STAB_SPECS, KEYS, PORT_X, DB_Y, DB_Z, OUT, O, PZ, block, cyl, local, plate_p1, verify_dxf
from plate import _drills, PCB_TOP, pcb_reference, _rectangle
from fit import read_caps, NAMES, profile
from references import udb_reference

def pins():
    drills=list(_drills())
    used=set()
    rows=[]
    probes=[]
    def nearest(size,x,y):
        return min((math.hypot(x-u,y-v),i) for i,(d,u,v) in enumerate(drills) if d==size)
    def add(name,feature,size,x,y):
        err,i=nearest(size,x,y)
        if name=='Caps' and feature=='locating' and x < -130:
            # Alternate stepped Caps center hole swallows the left pin.
            err,i=nearest(4.,x,y)
            assert err+size/2<2.
            feature='free_in_D4'
        else:
            assert err<.02,(name,feature,x,y,err)
        assert i not in used
        used.add(i)
        rows.append([name,feature,size,x,y,round(err,7)])
        probes.append(cyl(x,y,size/2-.025,PCB_TOP-1.8,PCB_TOP+.2))
    directions=[]
    for name,(x,y,w) in zip(NAMES,KEYS,strict=True):
        add(name,'post',4,x,y)
        for side in (-1,1):
            add(name,'locating',1.7,x+side*5.08,y)
        offsets=[(2.54,5.08),(-3.81,2.54)]
        ok=[s for s in (1,-1) if all(nearest(1.5,x+s*a,y+s*b)[0]<.02 for a,b in offsets)]
        assert ok
        directions.append(ok[0])
        for a,b in offsets:
            add(name,'contact',1.5,x+ok[0]*a,y+ok[0]*b)
    for i,(x,y,s) in enumerate(_STAB_SPECS):
        add('stab'+str(i),'large',4,x,y+s*8.255)
        add('stab'+str(i),'small',3.048,x,y-s*6.985)
    assert len(used)==311
    with (HERE/'holes.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['key','kind','drill_d','x','y','center_error'])
        out.writerows(rows)
    print('pins',len(rows),max(r[-1] for r in rows if r[1]!="free_in_D4"),directions,flush=True)
    pcb=pcb_reference()
    bare=max(pcb.Solids(),key=lambda a:a.Volume())
    v=bare.intersect(cq.Compound.makeCompound(probes)).Volume()
    print('PCB overlap',v,flush=True)
    assert abs(v)<1e-6
    return directions,dict(total=len(rows),max_error=max(r[-1] for r in rows if r[1]!="free_in_D4"),probe_overlap_mm3=v),pcb.translate((0,0,PZ))

def insert(pcb):
    top,tray=[local(s) for s in cq.importers.importStep(str(OUT/'assembly.step')).solids().vals()[:2]]
    db=udb_reference(PORT_X,DB_Y,DB_Z)
    # Swept AABBs bound a continuous vertical approach in the deck coordinate system.
    def swept(s):
        b=s.BoundingBox()
        return cq.Solid.makeBox(b.xlen,b.ylen,10-b.zmin,(b.xmin,b.ymin,b.zmin))
    def hits(movers,obstacles):
        failures=[]
        for i,s in enumerate(movers):
            tool=swept(s)
            a=tool.BoundingBox()
            for j,b in enumerate(obstacles):
                c=b.BoundingBox()
                if any(getattr(a,k+'min')>=getattr(c,k+'max')-1.e-6 or getattr(c,k+'min')>=getattr(a,k+'max')-1.e-6 for k in 'xyz'): continue
                v=tool.intersect(b).Volume()
                if v>1e-5: failures.append((i,j,round(v,6)))
        return failures
    assert tray.BoundingBox().zmin<-20 and top.BoundingBox().zmax>-.01
    checks={'C3_into_tray':hits(db.Solids(),[tray]),'PCB_into_tray_C3':hits(pcb.Solids(),[tray,*db.Solids()])}
    print('sweep',checks,flush=True)
    assert not any(checks.values()), checks
    return checks

def switches(directions,pcb):
    rev='faa0924ff4f1477f390a99956e143c1a055426a5'
    url=f'https://raw.githubusercontent.com/ConstantinoSchillebeeckx/cherry-mx-switch/{rev}/switch.step'
    dst=JLC.parent/'work'/'monitor'/'mx.step'
    dst.parent.mkdir(exist_ok=True,parents=True)
    if not dst.exists():dst.write_bytes(urllib.request.urlopen(url,timeout=60).read())
    assert hashlib.sha256(dst.read_bytes()).hexdigest()=='700ee38946c61af4b575afbdbbf3c6b964d19fd1ed14da898c40971494e90d31'
    sw=cq.importers.importStep(str(dst)).val().rotate(O,(1,0,0),90)
    b=sw.Solids()[0].BoundingBox()
    sw=sw.translate((0,-b.center.y,PZ+PCB_TOP-b.zmin))
    bare=max(pcb.Solids(),key=lambda s:s.Volume())
    pins=[pin.rotate(O,(0,0,1),0 if direction>0 else 180).translate((x,y,0))
          for (x,y,w),direction in zip(KEYS,directions) for pin in sw.Solids()[1:6]]
    assert len(pins)==295
    pin_volume=abs(bare.intersect(cq.Compound.makeCompound(pins)).Volume())
    print('5-pin STEP to bare board',pin_volume,flush=True)
    assert pin_volume<1.e-5
    shoe=sw.Solids()[0]
    shoulder=min(f.Center().z for f in shoe.Faces() if f.BoundingBox().zlen<1e-5 and f.Center().z>PZ-1)
    offset=PZ-shoulder
    print('shoulder difference',offset,flush=True)
    plate=plate_p1().translate((0,0,PZ))
    test=plate.intersect(block(18,18,-10,0,0,0,-38.1)).translate((0,38.1,0))
    v=[shoe.translate((0,0,z)).intersect(test).Volume() for z in (0,offset)]
    print('plate interference raw, flange aligned',v,flush=True)
    # Test both width and cutter radius separately. The left slot is the current plate.
    styles=[(14.,.30),(14.04,.30),(14.04,.08)]
    holes=[_rectangle(w,w,r).translate((x,0,0)) for (w,r),x in zip(styles,(-19.05,0,19.05))]
    coupon=cq.Solid.extrudeLinear(_rectangle(60,22,1.5),holes,(0,0,-1.5))
    coupon=coupon.cut(cyl(-30,0,1.5,-2,1)).clean()
    assert coupon.isValid() and len(coupon.Solids())==1
    result_dxf=HERE/'TEST_MX_ABC.dxf'
    verify_dxf(coupon,result_dxf,3)
    option_volumes=[abs(shoe.translate((x,0,offset-PZ)).intersect(coupon).Volume())
                    for x in (-19.05,0,19.05)]
    print('A B C overlap',option_volumes,flush=True)
    assert abs(v[1]-option_volumes[0])<1e-5 and option_volumes[0]>option_volumes[1]>1e-5 and option_volumes[2]<1e-5
    caps,_=read_caps()
    result={}
    for (_,y,w),s in zip(KEYS,directions):
        kind=profile(y,w)
        key=kind+('_plus' if s>0 else '_minus')
        if key in result:continue
        cap=caps[kind]
        body=sw.Solids()[6].rotate(O,(0,0,1),0 if s>0 else 180)
        clash=[cap.translate((0,0,-t)).intersect(body).Volume() for t in (0,2,4)]
        assert max(map(abs,clash))<1.e-5
        result[key]=[round(abs(n),6) for n in clash]
        print(key,result[key],flush=True)
    return dict(source=url,pins_overlap_mm3=pin_volume,flange_offset=offset,plate_overlap_mm3=v,upper_overlap_0_2_4_mm3=result,
                trial_width_radius=styles,trial_clash_mm3=option_volumes)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must be on')
    dirs,holes,pcb=pins()
    report=dict(holes=holes,approach_aabb_hits=insert(pcb),community_switch_screen=switches(dirs,pcb))
    (HERE/'results.json').write_text(json.dumps(report,indent=2)+'\n')
