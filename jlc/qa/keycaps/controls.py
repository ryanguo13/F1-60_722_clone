"""Regression controls for a wrong multi-layout slot pair and exaggerated yaw."""
from fit import d,legacy,read_caps,TRAVEL
from travel import table


def check(shapes,axes):
    label='Convex_7u'
    x,y,w=next(key for key in d.KEYS if key[2]==7)
    old=legacy.make_plate()
    current=d.plate_p1()
    results=[]
    for a,b in axes[label]:
        if abs(a)<.001:
            continue
        # Clearance probe under the socket axis. This does not model a stabilizer.
        pin=d.cyl(x+a,y+b,2.75,-2,.5)
        v0=pin.intersect(old).Volume()
        v1=pin.intersect(current).Volume()
        assert v0>35 and v1<1e-6
        results.extend([(f'old_axis_{a:.2f}',v0), (f'new_axis_{a:.2f}',v1)])
    frame=d.rim()
    base=shapes[label].translate((x,y,-TRAVEL))
    for ang in (0.,.2,1.,-1.):
        s=base.rotate((x,y,0),(x,y,1),ang)
        volume=s.intersect(frame).Volume()
        assert (volume>1e-4 if abs(ang)==1 else abs(volume)<1e-6)
        results.append((f'space_yaw_{ang:+.1f}',volume))
    table('controls.csv','scenario overlap_mm3',results)
    print(results)


if __name__=='__main__':
    check(*read_caps())
