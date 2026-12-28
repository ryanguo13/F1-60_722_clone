"""Optional digital fit model. Use assembly.step for the bare mechanical kit."""
from case import OUT, parts, desk, DB_Y, DB_Z, PORT_X, PZ, udb_reference
from plate import pcb_reference
import cadquery as cq
from zipfile import ZipFile, ZIP_DEFLATED

def build():
    items=parts()
    pcb=pcb_reference().translate((0,0,PZ))
    udb=udb_reference(PORT_X,DB_Y,DB_Z)
    assembly=cq.Assembly(name='R2_FIT_REFERENCE')
    count=0
    for name,s in items.items():
        color=['#c6c7c9','#adb1b7','#3f4850','#5b504b','#b37351','#36393c','#a93330'][int(name[:2])-1]
        assembly.add(desk(s),name=name,color=cq.Color(color))
        count+=1
    for tag,s in [('08_WAFFLING60_DB',pcb),('09_UDB_C3',udb)]:
        bodies=sorted(s.Solids(),key=lambda so:-so.Volume())
        assembly.add(desk(bodies[0]),name=tag+'_FR4',color=cq.Color('#19715a'))
        assembly.add(desk(cq.Compound.makeCompound(bodies[1:])),name=tag+'_COMPONENTS',color=cq.Color('#929a9c'))
        count+=len(bodies)
        print(tag,len(bodies))
    fn=OUT/'fit_reference.step'
    assembly.export(str(fn))
    imported=cq.importers.importStep(str(fn)).solids().vals()
    assert len(imported)==count
    print('Fit assembly',count,'solids')
    for original,loaded in zip(items.values(),imported):
        assert (desk(original).Center()-loaded.Center()).Length<.001
    assert (desk(max(pcb.Solids(),key=lambda b:b.Volume())).Center()-imported[19].Center()).Length<.001
    assert (desk(max(udb.Solids(),key=lambda b:b.Volume())).Center()-imported[19+len(pcb.Solids())].Center()).Length<.001
    with ZipFile(fn.with_suffix('.zip'),'w',compression=ZIP_DEFLATED) as z:
        z.write(fn,fn.name)
    with ZipFile(fn.with_suffix('.zip')) as z:
        assert z.testzip() is None

if __name__=='__main__':
    build()
