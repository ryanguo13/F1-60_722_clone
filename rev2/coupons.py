"""Cut local tests from the actual R2 bodies. No shrink or kerf compensation."""
import cadquery as cq
import trimesh
import ezdxf
from ezdxf import edgesmith, edgeminer
from case import parts, block, OUT, desk

def verify_dxf(shape,fn,n):
    f=max(shape.Faces(),key=lambda f:(round(f.Area(),3),f.Center().z))
    assert len(f.innerWires())==n
    cq.exporters.exportDXF(cq.Workplane().newObject([f]),str(fn))
    doc=ezdxf.readfile(fn)
    assert doc.units==4 and not doc.audit().has_errors
    db=edgeminer.Deposit(list(edgesmith.edges_from_entities_2d(doc.modelspace())))
    chains=edgeminer.find_all_simple_chains(db)
    assert len(chains)==n+1 and all(edgeminer.is_loop(c) for c in chains)
    print(fn.name,len(chains),'closed loops')

def mesh(s,fn):
    s=s.translate((0,0,-s.BoundingBox().zmin))
    s.exportStl(str(fn),.012,.09,relative=False)
    m=trimesh.load_mesh(fn)
    m.update_faces(m.nondegenerate_faces())
    m.update_faces(m.unique_faces())
    m.remove_unreferenced_vertices()
    m.export(fn)
    chk=trimesh.load_mesh(fn)
    assert chk.is_volume and abs(chk.volume/s.Volume()-1)<.001
    print(fn.name,'closed',chk.extents.round(2))

def build():
    folder=OUT/'coupons'
    folder.mkdir(exist_ok=True)
    pieces=parts()
    plate=pieces['03_PLATE']
    # Isolate the right end of the number row and the full spacebar span.
    for name,x,y,w,h,n in [('mx_backspace',114.3,39.55,57.15,21.7,4),
                           ('space_7u',0,-39.55,142.875,21.7,3)]:
        s=plate.intersect(block(w,h,-12,0,0,x,y))
        b=s.BoundingBox()
        s=s.translate((-b.center.x,-b.center.y,-b.zmax))
        assert s.isValid() and len(s.Solids())==1
        verify_dxf(s,folder/(name+'.dxf'),n)
        mesh(s,folder/(name+'.stl'))
    # Keep the rear right screw, corner, USB port and both C3 hole rows.
    mask=block(54,46,-45,5,0,123,45)
    a=cq.Assembly(name='USB_CORNER_TEST')
    for k in ['01_TOP','02_BOTTOM','04_HANDLE']:
        s=pieces[k].intersect(mask)
        assert s.isValid() and len(s.Solids())==1
        a.add(desk(s),name=k)
        if k=='01_TOP':
            s=s.rotate((0,0,0),(1,0,0),180)
        elif k=='02_BOTTOM':
            s=desk(s)
        else:
            s=s.rotate((0,0,0),(1,0,0),90)
        mesh(s,folder/('usb_'+k[3:].lower()+'.stl'))
    fn=folder/'usb_corner.step'
    a.export(str(fn))
    assert len(cq.importers.importStep(str(fn)).solids().vals())==3
if __name__=='__main__':
    build()
