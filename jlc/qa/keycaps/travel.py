"""Key travel checks. The sweep bounds complement exact STEP surface distances."""
import csv
import itertools
import math
from concurrent.futures import ProcessPoolExecutor
import cadquery as cq
from fit import HERE, WORK, NAMES, TRAVEL, SKIRT, d, legacy, profile, read_caps


def sep(a,b,coords='xyz'):
    return math.hypot(*(max(0, getattr(a,axis+'min')-getattr(b,axis+'max'),
                            getattr(b,axis+'min')-getattr(a,axis+'max')) for axis in coords))


def table(name, fields, rows):
    with (HERE/name).open('w', newline='',encoding='utf-8') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow(fields.split())
        for row in rows:
            writer.writerow([round(x,6) if isinstance(x,float) else x for x in row])


def setup():
    global top, faces, cache
    top=cq.Shape.importBrep(str(WORK/'frame.brep'))
    faces=[(f,f.BoundingBox()) for f in top.Faces()]
    cache={}


def nearest(shape):
    # Minimize exact face distance. Bounding-box pruning never drops a closer face.
    b=shape.BoundingBox()
    candidates=sorted([(sep(b,bb),j) for j,(_,bb) in enumerate(faces)])
    best=math.inf
    for bound,j in candidates:
        if bound>best+.0001:
            break
        best=min(best,shape.distance(faces[j][0]))
    return best


def key(i):
    x,y,w=d.KEYS[i]
    label=profile(y,w)
    if label not in cache:
        cache[label]=cq.Shape.importBrep(str(WORK/f'{label}.brep'))
    cap=cache[label].translate((x,y,0))
    b=cap.BoundingBox()
    # Box encloses all points of the actual cap for continuous axial motion.
    sweep=cq.Solid.makeBox(b.xlen,b.ylen,b.zlen+TRAVEL,(b.xmin,b.ymin,b.zmin-TRAVEL))
    bound=sweep.distance(top)
    assert bound>0 and b.zmin-TRAVEL>d.PZ
    sample=[nearest(cap.moved(cq.Location((0,0,-z)))) for z in (0,2,4)]
    assert min(sample)>bound-.0002
    print(NAMES[i],*[round(q,5) for q in (*sample,bound)], flush=True)
    return (i+1,NAMES[i],label,x,y,b.xlen,b.ylen,*sample,bound,b.zmin-TRAVEL-d.PZ)


def audit(caps, axes):
    d.rim().exportBrep(str(WORK/'frame.brep'))
    for label,s in caps.items():
        s.exportBrep(str(WORK/f'{label}.brep'))
    with ProcessPoolExecutor(max_workers=3,initializer=setup) as pool:
        tasks=[pool.submit(key,i) for i in range(len(NAMES))]
        boxes=[]
        dirs=[]
        centers=[]
        for i,(x,y,w) in enumerate(d.KEYS):
            label=profile(y,w)
            s=caps[label].translate((x,y,0))
            boxes.append(s.BoundingBox())
            rad=max(math.hypot(u-x,v-y) for u,v in itertools.product(
                (boxes[-1].xmin,boxes[-1].xmax),(boxes[-1].ymin,boxes[-1].ymax)))
            dirs.append(.2+2*rad*math.sin(math.radians(.2)/2))
            for a,b in axes[label]:
                if abs(a)<.1: continue
                actual=(x+a,y+b)
                by_version=[]
                for rev in (legacy,d):
                    points=[(u,v) for u,v,_ in rev._STAB_SPECS]
                    dist,pt=min((math.dist(actual,p),p) for p in points)
                    by_version.extend((*pt,dist))
                centers.append((NAMES[i],*actual,*by_version))
        table('stems.csv','key socket_x socket_y old_x old_y old_delta P12_x P12_y P12_delta',centers)
        assert len(centers)==8 and max(row[-1] for row in centers)<.001
        assert [r[0] for r in centers if r[5]>.01]==['Space','Space']
        pairs=[]
        for i,j in itertools.combinations(range(len(boxes)),2):
            # Projecting to XY bounds all relative Z offsets including 1-up/1-down.
            m=sep(boxes[i],boxes[j],'xy')
            pairs.append((NAMES[i],NAMES[j],m,m-dirs[i]-dirs[j]))
        assert len(pairs)==1711 and min(r[-1] for r in pairs)>0
        table('pairs.csv','key_a key_b sweep_lower stress_lower',pairs)
        rows=[]
        for i,task in enumerate(tasks):
            measured=task.result()
            rows.append(measured+(measured[-2]-dirs[i],))
        assert min(r[-1] for r in rows)>0
        table('travel.csv','id key model x y width depth rest mid bottom sweep_lower plate_lower stress_lower',rows)
        for k in (2,3):
            print('pairs',min(pairs,key=lambda r:r[k]))
        for k in (7,8,9,10,12):
            print('rim',min(rows,key=lambda r:r[k]))


if __name__=='__main__':
    audit(*read_caps())
