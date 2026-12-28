"""Reopen the delivered STEP and test selected adjacent pairs on its actual surfaces."""
import zipfile
from fit import HERE, STEP, NAMES, SKIRT, d, legacy, parts, cq
from travel import table


def run():
    with zipfile.ZipFile(HERE/'P1_2_with_caps.zip') as a:
        assert a.testzip() is None
        assert a.read('LICENSE-Castelo.txt')==(HERE/'LICENSE-Castelo.txt').read_bytes()
        STEP.write_bytes(a.read(STEP.name))
    read=cq.importers.importStep(str(STEP)).solids().vals()
    assert len(read)==77
    for source,restored in zip(parts().values(),read[:18]):
        assert restored.isValid() and abs(source.Volume()-restored.Volume())<max(.001,source.Volume()*.000001)
        assert (d.desk(source).Center()-restored.Center()).Length<.001
    print('18 mechanical parts verified',flush=True)
    caps={}
    for restored,name,(x,y,w) in zip(read[18:],NAMES,d.KEYS):
        assert restored.isValid(),name
        s=d.local(restored)
        b=s.BoundingBox()
        assert abs(b.zmin-SKIRT)<.001 and abs(b.xlen-legacy.U*w+.95)<.001
        sockets=[face for face in s.Faces() if len(face.Wires())==2
                 and abs(face.Center().z-SKIRT-1)<.001 and abs(face.BoundingBox().xlen-5.5)<.001]
        assert len(sockets)==(3 if w>=2 else 1)
        for f in sockets:
            c=f.BoundingBox().center
            inner=f.innerWires()[0].BoundingBox()
            assert (c-inner.center).Length<.002 and abs(inner.xlen-4.6)<.002 and abs(inner.ylen-4.6)<.002
            if abs(c.x-x)<.001:
                assert abs(c.y-y)<.001
            else:
                assert any(abs(c.x-X)<.001 and abs(c.y-Y)<.001 for X,Y,_ in d._STAB_SPECS)
        assert len(s.Shells())==1
        caps[name]=s.Shells()[0]
    print('59 keycaps, 67 sockets verified',flush=True)
    pairs=[('Esc','1'),('Esc','Tab'),('Backspace','Equal'),('Backspace','Backslash'),
           ('Enter','Quote'),('LShift','Z'),('RShift','Fn'),('RShift','RAlt'),
           ('Space','LAlt'),('Space','RAlt'),('Space','B'),('RAlt','Slash')]
    out=[]
    for a,b in pairs:
        # XY projections are disjoint, so take shell distance without solid classifiers.
        gaps=[caps[a].translate((0,0,-z)).distance(caps[b]) for z in (-4,0,4)]
        print(a,b,gaps,flush=True)
        assert min(gaps)>.90
        out.append((a,b,*gaps))
    table('contact.csv','key_a key_b b_down rest a_down',out)
    print('All targeted contacts passed')


if __name__=='__main__':
    run()
