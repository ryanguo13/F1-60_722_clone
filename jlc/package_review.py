"""Validate the test records and package the physical trial separately from CAD.
This lightweight consistency gate does not replace running the geometry tests.
"""
import csv
import hashlib
import json
from pathlib import Path
import zipfile

BASE = Path(__file__).resolve().parent
OUT = BASE/'out'
QA = BASE/'qa'
DEST = BASE.parent/'work'
if not __debug__:
    raise RuntimeError("Run without -O")

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def records(name, count):
    with (QA/'keycaps'/name).open(encoding='utf-8',newline='') as f:
        data=list(csv.DictReader(f))
    assert len(data)==count,name
    return data

def check():
    dfm=json.loads((QA/'dfm/results.json').read_text(encoding='utf-8'))
    fit=json.loads((QA/'fit/results.json').read_text(encoding='utf-8'))
    path=json.loads((QA/'path/results.json').read_text(encoding='utf-8'))
    assert len(dfm['sha256'])==18
    for name,sha in dfm['sha256'].items():
        assert digest(OUT/name)==sha,name
    assert digest(OUT/'assembly.step')==fit['inputs']['sha256']['jlc/out/assembly.step']
    assert fit['locks']['P11']['at_end']<0<fit['locks']['P12_short_slot']['at_end']
    assert path['holes']['total']==311 and not any(path['approach_aabb_hits'].values())
    a,b,c=path['community_switch_screen']['trial_clash_mm3']
    assert a>b>1.e-5>c
    travel=records('travel.csv',59)
    assert len(set(r['key'] for r in travel))==59
    assert min(float(r['sweep_lower']) for r in travel)>.90
    assert min(float(r['stress_lower']) for r in records('pairs.csv',1711))>0
    assert all(abs(float(r['P12_delta']))<.001 for r in records('stems.csv',8))
    corner=records('corner.csv',40)
    assert sum(float(r['overlap_mm3'])>1.e-5 for r in corner if r['window_width']=='286.75')==8
    new=[float(r['gap']) for r in corner if r['window_width']=='287.25']
    assert len(new)==20 and min(new)>.14
    assert len(records('contact.csv',12))==12
    with zipfile.ZipFile(QA/'keycaps/P1_2_with_caps.zip') as caps:
        assert caps.testzip() is None and 'P1_2_with_caps.step' in caps.namelist()
        assert caps.read('LICENSE-Castelo.txt')==(QA/'keycaps/LICENSE-Castelo.txt').read_bytes()
    print('CAD and test record checks passed. Physical trial pending.')

def pack(name,files):
    dst=DEST/('F1-60_JLC_P1.2_'+name+'.zip')
    with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for arc,p in sorted(files.items()):
            archive.write(p,arc)
        archive.writestr('SHA256.txt',''.join(f'{digest(p)}  {arc}\n' for arc,p in sorted(files.items())))
    with zipfile.ZipFile(dst) as archive:
        assert archive.testzip() is None
        for arc,p in files.items():
            assert archive.read(arc)==p.read_bytes()
    print(dst,len(files),dst.stat().st_size)

if __name__=='__main__':
    check()
    DEST.mkdir(exist_ok=True)
    trial=OUT/'04_trial'
    prints=[trial/('TEST_'+part+'.stl') for part in ('TOP','BOTTOM','HANDLE')]
    prints.append(OUT/'03_drawings/TEST_TOP_inserts_A4.pdf')
    sheets=[trial/'TEST_backspace.dxf',trial/'TEST_space_7u.dxf',QA/'path/TEST_MX_ABC.dxf']
    files={'01_MJF_PA12/'+p.name:p for p in prints}
    files.update({'02_PLATE_1p50/'+p.name:p for p in sheets})
    files['TRIAL.md']=BASE/'TRIAL.md'
    pack('TRIAL',files)
    report={p.relative_to(BASE).as_posix():p for p in BASE.rglob('*')
            if p.is_file() and p.suffix.lower() in {'.md','.f3d','.stl','.step','.pdf','.png','.dxf','.csv','.json','.txt','.zip'}}
    pack('REVIEW',report)
