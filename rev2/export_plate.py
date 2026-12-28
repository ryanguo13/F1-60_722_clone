"""Manufacturing profiles in the plate plane. XY centred, number row up."""
from pathlib import Path
import cadquery as cq
import ezdxf
from ezdxf import edgesmith, edgeminer
from plate import make_plate

OUT = Path(__file__).resolve().parent / "out"
def export_plate():
    OUT.mkdir(exist_ok=True)
    s=make_plate()
    s.exportStep(str(OUT/'plate.step'))
    face=max(s.Faces(),key=lambda f:(round(f.Area(),3), f.Center().z))
    assert abs(face.Center().z)<1e-6 and len(face.innerWires())==67
    fn=OUT/'plate.dxf'
    cq.exporters.exportDXF(cq.Workplane().newObject([face]),str(fn))
    doc=ezdxf.readfile(fn)
    assert doc.units == 4 and not doc.audit().has_errors
    m=doc.modelspace()
    assert {e.dxftype() for e in m} == {'LINE','ARC'}
    db=edgeminer.Deposit(list(edgesmith.edges_from_entities_2d(m)))
    chains=edgeminer.find_all_simple_chains(db)
    assert len(chains)==68 and all(edgeminer.is_loop(c) for c in chains)
    print('DXF verified: 68 closed loops, mm.')
if __name__=='__main__':
    export_plate()

