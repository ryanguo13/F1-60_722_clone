"""Directional combined fit screen with the actual rim and four corner caps."""
from pathlib import Path
import sys,csv
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'keycaps'))
from fit import read_caps, profile, NAMES, d, TRAVEL
from travel import table

def run(window_half):
    caps,_=read_caps()
    frame=d.rim(window_half)
    rows=[]
    for key in ('Esc','Backspace','LCtrl','RCtrl'):
        x,y,w=d.KEYS[NAMES.index(key)]
        s=1 if x>0 else -1
        cap=caps[profile(y,w)].translate((x,y,-TRAVEL))
        # Move the cap towards the side. Only the local relative shift is
        # represented; this is not a predicted anisotropic print deformation.
        for width_loss,carrier,play,yaw in ((0,0,0,0),(.004,0,.2,0),(.004,.1,.2,.2),
                                             (.004,.2,.2,.2),(.004,.3,.2,0)):
            dx=window_half*width_loss+carrier+play
            p=cap.rotate((x,y,0),(x,y,1),yaw*s*(1 if y<0 else -1)).translate((s*dx,0,0))
            volume=abs(p.intersect(frame).Volume())
            gap=p.distance(frame) if volume<1e-6 else 0
            rows.append((key,width_loss,carrier,play,yaw,dx,gap,volume))
            print(*rows[-1],flush=True)
    assert all(r[-1]<1e-6 for r in rows if r[2]==0)
    if window_half==143.375:
        assert all(r[-1]>.001 for r in rows if r[2]>=.2)
    else:
        assert all(r[-1]<1e-6 for r in rows)
    return [(2*window_half,*r) for r in rows]

def main():
    rows=run(143.375)+run(d.WINDOW_HALF)
    table('corner.csv','window_width key width_loss_fraction carrier_dx cap_play yaw_deg_magnitude shift_x gap overlap_mm3',rows)

if __name__=='__main__':main()
