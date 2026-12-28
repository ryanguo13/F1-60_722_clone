"""Fit reference for JLC P1.2. Run from anywhere with the repo's CadQuery venv."""
import hashlib
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = ROOT / 'work' / 'keys'
WORK.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, str(ROOT / 'jlc'))
import design as d
import plate as legacy
from housing import parts

REV = '3b94e3c7f8ed465917c1975ae0802d8965d5066b'
URL = f'https://raw.githubusercontent.com/endeavoursc/cherry-mx-keycaps/{REV}/Cherry%20Keycaps%20Full.stp'
SHA = '614f1b1a8cda2d83b25c15b84aa3a8953b134e6a50b341c4e1f727d8c57a2b1c'
SKIRT = d.PZ + legacy.PCB_TOP + 0.430 * 25.4
TRAVEL = 4.
STEP = WORK / 'P1_2_with_caps.step'
NAMES = ('Esc 1 2 3 4 5 6 7 8 9 0 Minus Equal Backspace '
         'Tab Q W E R T Y U I O P LBrack RBrack Backslash '
         'Caps A S D F G H J K L Semicolon Quote Enter '
         'LShift Z X C V B N M Comma Dot Slash RShift Fn '
         'LCtrl LAlt Space RAlt RCtrl').split()
assert len(NAMES) == len(d.KEYS) == 59


def profile(y, w):
    row = min(4, 3 - round(y / legacy.U))
    return 'Convex_7u' if w == 7 else f'R{row}_{w:g}u'


def read_caps():
    lib = WORK / 'library.stp'
    if not lib.exists():
        data = urllib.request.urlopen(URL, timeout=90).read()
        assert hashlib.sha256(data).hexdigest() == SHA
        lib.write_bytes(data)
    assert hashlib.sha256(lib.read_bytes()).hexdigest() == SHA
    labels = re.findall(r"=PRODUCT\('([^']*)'", lib.read_text(encoding='ascii'))
    solids = cq.importers.importStep(str(lib)).solids().vals()
    assert len(labels) == len(solids) == 67
    shapes, axes = {}, {}
    for _, y, w in d.KEYS:
        label = profile(y, w)
        if label in shapes:
            continue
        s = solids[labels.index(label)]
        assert s.isValid() and s.Volume() > 500
        # The centered 5.5 mm stem collars are extracted from the STEP, not the grid.
        flats = [f for f in s.Faces() if abs(f.Center().z-1.) < 1e-4
                 and len(f.Wires()) == 2 and abs(f.BoundingBox().xlen-5.5) < 1e-4]
        centers = sorted([f.BoundingBox().center for f in flats], key=lambda a:a.x)
        assert len(centers) == (3 if w >= 2 else 1)
        c = centers[len(centers)//2]
        axes[label] = [(p.x-c.x,p.y-c.y) for p in centers]
        shape = s.translate((-c.x,-c.y,SKIRT))
        bb = shape.BoundingBox()
        assert abs(bb.xlen-(legacy.U*w-.95)) < .001 and abs(bb.zmin-SKIRT) < .001
        shapes[label] = shape
    print('Loaded',len(shapes),'different keycap solids.',flush=True)
    return shapes,axes


def build(shapes):
    a = cq.Assembly(name='P1_2_WKL_FIT_ONLY')
    colors = {1:'#CED5DA',2:'#9AA8B3',3:'#637988',4:'#313D46',6:'#20242A',7:'#B56647'}
    for name, s in parts().items():
        a.add(d.desk(s),name=name,color=cq.Color(colors[int(name[:2])]))
    for i,(x,y,w) in enumerate(d.KEYS):
        label = profile(y,w)
        color = '#E49E5A' if NAMES[i] in ('Esc','Enter') else ('#195D61' if w!=1 and w!=7 else '#93C9BF')
        cap = shapes[label].translate((x,y,0))
        a.add(d.desk(cap),name=f'K{i+1:02}_{NAMES[i]}_{label}',color=cq.Color(color))
    a.export(str(STEP))
    print('Wrote', STEP,flush=True)
    with zipfile.ZipFile(HERE / 'P1_2_with_caps.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        z.write(STEP,STEP.name)
        z.write(HERE/'LICENSE-Castelo.txt','LICENSE-Castelo.txt')


if __name__ == '__main__':
    shapes, axes = read_caps()
    build(shapes)
