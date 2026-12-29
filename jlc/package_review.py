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
    # Coupon order: A=14.00 R0.30 (laser), B=14.00 R0.50 (Dalco CNC), C=14.00 R0.50 + dogbone R0.50
    a,b,c=path['community_switch_screen']['trial_clash_mm3']
    assert b>a>1.e-5>c
    auth_sw=path['authoritative_switches']['switches']
    for sw_id in ('sw_koktoh_silent_alpaca','sw_kiswitch_mx_pcb'):
        assert auth_sw[sw_id]['cutouts']['P1.2_actual_R0.30']['rigid_corner_or_body_mm3']<1.e-5,sw_id
    asm=json.loads((QA/'assembly/results.json').read_text(encoding='utf-8'))
    assert digest(OUT/'assembly.step')==asm['input_sha256']['jlc/out/assembly.step']
    for req_name in ('MODEL_AUDIT.md','sources.json','dalco_summary.json','README.md'):
        assert (QA/'assembly'/req_name).is_file(),req_name
    with (QA/'assembly/switches.csv').open(encoding='utf-8',newline='') as f:
        sw_rows=list(csv.DictReader(f))
    assert len(sw_rows)==59 and all(float(r['plate_rigid_clash_mm3'])<1.e-5 for r in sw_rows)
    with (QA/'assembly/stabilizers.csv').open(encoding='utf-8',newline='') as f:
        st_rows=list(csv.DictReader(f))
    assert len(st_rows)==8
    neg=asm['checks']['9_negative_controls']
    assert len(neg)==4 and all(v['triggered_as_expected'] for v in neg.values())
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
    prod=BASE.parent/'production'
    sums=prod/'SHA256SUMS.txt'
    assert sums.is_file(),'Missing production/SHA256SUMS.txt; run jlc/sync_production.py'
    lines=[line.strip() for line in sums.read_text(encoding='utf-8').splitlines() if line.strip()]
    assert lines,'Empty production/SHA256SUMS.txt'
    listed=set()
    for line in lines:
        expected,rel=line.split('  ',1)
        target=prod/rel
        assert target.is_file(),f'Missing production file: {rel}'
        assert digest(target)==expected,f'SHA mismatch in production/: {rel}'
        listed.add(rel)
    actual={p.relative_to(prod).as_posix() for p in prod.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'}
    assert listed==actual,f'Unlisted/missing files in production/: {listed ^ actual}'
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
