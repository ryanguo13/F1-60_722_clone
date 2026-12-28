"""Run locally with Python while Fusion MCP is running. Always open a new document."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'tools'))
from fusion import run_script

SCRIPT=r'''
import adsk.core,adsk.fusion,traceback,os

def run(c):
    try:
        app=adsk.core.Application.get()
        im=app.importManager
        folder=__FOLDER__
        doc=im.importToNewDocument(im.createSTEPImportOptions(os.path.join(folder,'assembly.step')))
        des=adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
        root=des.rootComponent
        bodies=list(root.bRepBodies)
        for occurrence in root.allOccurrences:
            bodies.extend(list(occurrence.component.bRepBodies))
            print(occurrence.name,occurrence.component.bRepBodies.count)
        print('Bodies:',len(bodies),'solid:',sum(int(b.isSolid) for b in bodies))
        assert len(bodies)==18 and all(b.isSolid for b in bodies)
        bottom=next(o for o in root.allOccurrences if o.name.startswith('02_BOTTOM'))
        print('Base volume mm3:',bottom.component.bRepBodies.item(0).volume*1000)
        doc.name='F1-60 722 MX WKL - JLC P1.2 - 114.30 mm spacebar'
        view=app.activeViewport
        cam=view.camera
        cam.isSmoothTransition=False
        cam.cameraType=adsk.core.CameraTypes.OrthographicCameraType
        cam.target=adsk.core.Point3D.create(0,0,-.8)
        cam.eye=adsk.core.Point3D.create(14,-48,37)
        cam.upVector=adsk.core.Vector3D.create(0,0,1)
        cam.isFitView=True
        view.camera=cam
        view.fit()
        view.refresh()
        ex=des.exportManager
        print('F3D',ex.execute(ex.createFusionArchiveExportOptions(os.path.join(folder,'F1-60_JLC_P1.f3d'))))
    except Exception:
        print(traceback.format_exc())
'''
if __name__=='__main__':
    print(run_script(SCRIPT.replace('__FOLDER__',repr(str(HERE/'out')))))


