"""Optional samples cut directly from the production assembly."""
from housing import *

def run():
    root=OUT/'04_trial'
    root.mkdir(exist_ok=True)
    # Retain the full right side wall, both M3 stacks, C3 and matching foot cut-outs.
    items=parts()
    mask=block(57,140,-50,5,0,123.5,0)
    a=cq.Assembly(name='P1_RIGHT_END_TEST')
    for name in ('01_TOP','02_BOTTOM','04_HANDLE'):
        s=items[name].intersect(mask)
        assert s.isValid() and len(s.Solids())==1
        a.add(desk(s),name=name)
        if name.startswith('01'):
            s=s.rotate(O,(1,0,0),180)
        elif name.startswith('02'):
            s=desk(s)
        else:
            s=s.rotate(O,(1,0,0),90)
        s=s.translate((-95,0,-s.BoundingBox().zmin))
        mesh(s,root/('TEST_'+name[3:]+'.stl'))
    a.export(str(root/'right_end.step'))
    # Short strip for plate material, MX clips, stabilizer and insert relief.
    p=plate_p1().intersect(block(57.15,21.7,-2,1,0,114.5,39.55))
    assert p.isValid() and len(p.Solids())==1
    verify_dxf(p,root/'TEST_backspace.dxf',4)
    mesh(p,root/'TEST_backspace.stl')
    space=plate_p1().intersect(block(142.875,21.7,-2,1,0,0,-39.55))
    assert space.isValid() and len(space.Solids())==1
    verify_dxf(space,root/'TEST_space_7u.dxf',3)
    mesh(space,root/'TEST_space_7u.stl')
    mesh(plate_p1(),root/'OPTION_full_plate.stl')

if __name__=='__main__':
    run()
