"""Export closed STL files in mm. Make the flat mating faces parallel to the bed."""
from case import OUT, parts, desk
import trimesh
def make():
    folder=OUT/'stl'
    folder.mkdir(exist_ok=True)
    for name,s in parts().items():
        if name.startswith(('06_','07_')):
            continue
        if name.startswith('01_'):
            s=s.rotate((0,0,0),(1,0,0),180)
        if name.startswith("02_"):
            s=desk(s)
        if name.startswith('04_'):
            s=s.rotate((0,0,0),(1,0,0),90)
        s=s.translate((0,0,-s.BoundingBox().zmin))
        fn=folder/(name[3:].lower()+'.stl')
        s.exportStl(str(fn),.012,.09,relative=False)
        m=trimesh.load_mesh(fn)
        # Remove zero-area polar triangles produced by fillet tessellation.
        m.update_faces(m.nondegenerate_faces())
        m.update_faces(m.unique_faces())
        m.remove_unreferenced_vertices()
        m.export(fn)
        m=trimesh.load_mesh(fn)
        print(fn.name,len(m.faces),m.is_volume,round(m.volume,2))
        assert m.is_volume and abs(m.volume/s.Volume()-1)<.001
if __name__=='__main__':
    make()
