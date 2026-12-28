"""A3 insert drawing in the delivered, hole-side-up STEP coordinate system."""
from pathlib import Path
import math
import subprocess

import cadquery as cq
import pymupdf
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent / 'out'
MODEL = ROOT / '01_print' / 'P1_TOP_6xM3.step'
DEST = ROOT / '03_drawings'
PDF = DEST / 'P1_TOP_inserts.pdf'
PNG = PDF.with_suffix('.png')
INK = '#132C40'
DIM = '#006D75'
LIGHT = '#A1B7C0'
PALE = '#E4EEF0'
GOLD = '#AE450B'
BRASS = '#FFCD80'


def read_model():
    s = cq.importers.importStep(str(MODEL)).val()
    assert s.isValid() and len(s.Solids()) == 1
    b = s.BoundingBox()
    assert abs(b.center.x) + abs(b.center.y) + abs(b.zmin) < .001
    flat, seats = [], []
    for f in s.Faces():
        box = f.BoundingBox()
        if f.geomType() == 'PLANE' and box.zlen < .001 and box.zmin > .1:
            if f.Area() > 20:
                flat.append(f)
        if f.geomType() == 'CYLINDER' and abs(box.xlen-3.6) < .001 and abs(box.ylen-3.6) < .001:
            assert abs(box.zmax-b.zmax) < .001 and abs(box.zlen-5) < .001
            assert abs(f.Area()-math.pi*3.6*5) < .001
            x, y = box.center.x, box.center.y
            # Check the full 14.2 mm land over the depth of the pilot.
            land = cq.Solid.makeBox(14.2, 14.2, 5, (x-7.1, y-7.1, box.zmin))
            pilot = cq.Solid.makeCylinder(1.8, 5, (x,y,box.zmin))
            assert land.cut(pilot).cut(s).Volume() < 1.e-5
            assert pilot.intersect(s).Volume() < 1.e-5
            roof = cq.Solid.makeCylinder(5, box.zmin, (x,y,0))
            assert roof.cut(s).Volume() < 1.e-5
            seats.append((round(x,3),round(y,3)))
    seats.sort(key=lambda p: (-p[1],p[0]))
    assert seats == [(x,y) for y in (55.45,-55.45) for x in (-131.5,0,131.5)]
    assert abs(b.zlen-8.9) < .001
    # Detect an inadvertent Y inversion by probing the actual WKL blockers.
    for x in (-104.775,104.775):
        assert s.isInside((x, 38, 3)) and not s.isInside((x,-38,3))
    return b, flat, seats


def label(x,y,t,h=3.15,color=INK,bold=False,align='left',rot=0):
    C.saveState()
    C.translate(x,y)
    C.rotate(rot)
    C.setFont('B' if bold else 'R',h)
    C.setFillColor(HexColor(color))
    {'left':C.drawString,'middle':C.drawCentredString,'right':C.drawRightString}[align](0,0,t)
    C.restoreState()


def line(x1,y1,x2,y2,color=INK,w=.25):
    C.setStrokeColor(HexColor(color))
    C.setLineWidth(w)
    C.line(x1,y1,x2,y2)


def poly(points,fill=None,edge=INK,lw=.25,close=True):
    p=C.beginPath()
    for i,(x,y) in enumerate(points):
        (p.lineTo if i else p.moveTo)(x,y)
    if close:
        p.close()
    C.setLineWidth(lw)
    if fill:
        C.setFillColor(HexColor(fill))
    if edge:
        C.setStrokeColor(HexColor(edge))
    C.drawPath(p,stroke=int(bool(edge)),fill=int(bool(fill)))


def disk(x,y,r,fill,stroke=None,lw=.23):
    C.setFillColor(HexColor(fill))
    if stroke:
        C.setStrokeColor(HexColor(stroke))
    C.setLineWidth(lw)
    C.circle(x,y,r,fill=1,stroke=int(bool(stroke)))


def tip(x,y,dx,dy,color=DIM):
    poly([(x,y),(x+dx-dy*.185,y+dy+dx*.185),(x+dx+dy*.185,y+dy-dx*.185)],color,None)


def dim(a,b,y,ref,caption,vertical=False):
    if vertical:
        C.saveState()
        C.transform(0,1,-1,0,0,0)
        dim(a,b,-y,-ref,caption)
        C.restoreState()
        return
    sign=1 if y>ref else -1
    for x,d in ((a,1),(b,-1)):
        line(x,ref+.9*sign,x,y+1.4*sign,DIM,.15)
        tip(x,y,2.2*d,0)
    line(a,y,b,y,DIM,.17)
    label((a+b)/2,y+1,caption,3.15,DIM,True,'middle')


def projection(x,y,flat,seats,b):
    for face in sorted(flat,key=lambda f:f.Center().z):
        path=C.beginPath()
        for wire in face.Wires():
            for i,v in enumerate(wire.sample(.006)[0]):
                (path.lineTo if i else path.moveTo)(x+v.x,y+v.y)
            path.close()
        C.setFillColor(HexColor(PALE if face.Center().z>8 else '#FFFFFF'))
        C.setStrokeColor(HexColor(INK))
        C.setLineWidth(.25)
        C.drawPath(path,stroke=1,fill=1,fillMode=0)
    for n,(u,v) in enumerate(seats,1):
        a,b1=x+u,y+v
        dx=9 if u<0 else (-9 if u>0 else 40)
        dy=-23 if v>0 else 23
        length=math.hypot(dx,dy)
        line(a+dx*4/length,b1+dy*4/length,a+dx,b1+dy,GOLD,.28)
        disk(a+dx,b1+dy,4.3,GOLD)
        label(a+dx,b1+dy-1.2,f'{n:02}',3.25,'#FFFFFF',True,'middle')
        disk(a,b1,3.65,'#FFFFFF',GOLD,.33)
        disk(a,b1,1.8,BRASS,GOLD,.3)
        line(a-2.9,b1,a+2.9,b1,INK,.19)
        line(a,b1-2.9,a,b1+2.9,INK,.19)
    # Centre datum in the projected opening.
    line(x-4,y,x+15,y,DIM,.28)
    line(x,y-4,x,y+12,DIM,.28)
    tip(x+15,y,-2.4,0)
    tip(x,y+12,0,-2.4)
    label(x+17,y-1.2,'+X',3.25,DIM,True)
    label(x,y+14,'+Y',3.25,DIM,True,'middle')
    label(x-2,y-4.5,'O',3.1,DIM,True,'right')
    label(x,y+34,'空格侧    /    WKL 挡块',3.75,INK,True,'middle')
    label(x,y-36,'数字行侧',3.75,INK,True,'middle')
    xx=[x+a for a,_ in seats[:3]]
    yl,yh=y+seats[-1][1],y+seats[0][1]
    dim(x-b.xlen/2,x+b.xlen/2,270,y+b.ylen/2,f'{b.xlen:.2f}')
    for a,d in zip(xx,xx[1:]):
        dim(a,d,261,yh+3.6,f'{d-a:.2f}')
    dim(y-b.ylen/2,y+b.ylen/2,13.5,x-b.xlen/2,f'{b.ylen:.2f}',True)
    dim(yl,yh,328,x+b.xlen/2,f'{yh-yl:.2f}',True)
    line(xx[-1]+4.5,yl,x+b.xlen/2,yl,DIM,.15)
    line(xx[-1]+4.5,yh,x+b.xlen/2,yh,DIM,.15)
    dim(x-b.xlen/2,xx[0],116.5,y-b.ylen/2,f'{xx[0]-x+b.xlen/2:.3f}')
    line(xx[0],yl-4,xx[0],y-b.ylen/2,DIM,.15)
    label(x,116,'嵌件安装面俯视图    1:1',3.6,INK,True,'middle')


def table(seats):
    label(340,263,'孔心坐标',4.8,INK,True)
    label(408,263,'mm',3.4,DIM,True,'right')
    line(340,258,408,258,DIM,.5)
    for x,t in ((341,'孔号'),(368,'X'),(395,'Y')):
        label(x,251,t,3.2,DIM,True)
    for n,(x,y) in enumerate(seats):
        h=247.5-n*10.3
        line(340,h,408,h,DIM if n==3 else LIGHT,.18)
        label(342,h-6.6,f'{n+1:02}',3.5,GOLD,True)
        label(378,h-6.6,f'{x:+.2f}' if x else '0.00',3.45,INK,False,'right')
        label(407,h-6.6,f'{y:+.2f}',3.45,INK,False,'right')
    line(340,185.7,408,185.7,DIM,.4)
    label(340,174,'定位基准',3.9,DIM,True)
    for i,t in enumerate(['原点 O 为上盖外框中心。','孔口朝上，从 +Z 向下看。','+X 向右，+Y 指向空格侧。','孔轴垂直于安装面。']):
        label(340,166-i*6.9,t,3.2)
    label(340,132,'橙圈标出全部 6 个孔位。',3.45,GOLD,True)


def profile(x,y,installed):
    # Local cut along X through a pilot centre. True scale is 5:1.
    C.saveState()
    C.translate(x,y)
    p=[(-34,0),(-9,0),(-9,-25),(9,-25),(9,0),(34,0),
       (34,-18),(33,-20),(35,-23),(34,-25),(34,-44.5),(-34,-44.5),
       (-34,-25),(-35,-23),(-33,-20),(-34,-18)]
    poly(p,PALE,INK,.34)
    C.saveState()
    clip=C.beginPath()
    for i,(u,v) in enumerate(p):
        (clip.lineTo if i else clip.moveTo)(u,v)
    clip.close()
    C.clipPath(clip,stroke=0,fill=0)
    for u in range(-85,40,3):
        line(u,-45,u+46,1,LIGHT,.15)
    C.restoreState()
    if installed:
        for sign in (-1,1):
            poly([(10*sign,0),(10*sign,-15),(7.5*sign,-15),(7.5*sign,0)],BRASS,GOLD,.3)
            for v in range(1,15,2):
                line(sign*7.5,-v,sign*8.8,-v-1,GOLD,.18)
        line(-38,0,38,0,GOLD,.25)
        dim(-15,0,41,10,'3.00',True)
        label(0,5,'端面齐平',3.4,GOLD,True,'middle')
        label(0,-36.5,'孔底留空 2.00',3.05,INK,True,'middle')
        line(0,-32.8,0,-22,GOLD,.23)
        tip(0,-22,0,-2.4,GOLD)
    else:
        dim(-9,9,6.5,0,'Ø3.60')
        dim(-25,0,43,34,'5.00',True)
        dim(-44.5,-25,43,34,'3.90',True)
        dim(-44.5,0,-42,-34,'8.90',True)
        for v1,v2 in [(-2,-14),(-16,-17),(-19,-30)]:
            line(0,v1,0,v2,DIM,.17)
    C.restoreState()


def generate():
    global C
    b, flat, seats=read_model()
    for n,f in (('R','msyh'),('B','msyhbd')):
        pdfmetrics.registerFont(TTFont(n,'C:/Windows/Fonts/'+f+'.ttc',subfontIndex=0))
    DEST.mkdir(parents=True,exist_ok=True)
    C=Canvas(str(PDF),pagesize=(420*mm,297*mm),invariant=True)
    C.setTitle('P1_TOP_6xM3 | 上盖热熔铜螺母位置图')
    C.scale(mm,mm)
    label(12,281,'上盖热熔铜螺母位置图',6.6,INK,True)
    label(104,281,'P1_TOP_6xM3',4.6,DIM,True)
    label(408,281,'每件 6 颗    /    M3*4*3    /    嘉立创型号 4',5.0,GOLD,True,'right')
    line(12,277,408,277,INK,.45)
    projection(170,190,flat,seats,b)
    table(seats)
    line(12,108,408,108,INK,.44)
    label(13,98,'01 至 06    /    嵌装前盲孔剖面    5:1',4.1,DIM,True)
    label(131,98,'嵌装后局部剖面    5:1',4.1,DIM,True)
    profile(64,79,False)
    profile(175,79,True)
    label(64,24,'孔深自安装面量至平底，保留封底。',3.15,INK,False,'middle')
    label(175,24,'橙色为铜螺母，内螺纹示意。',3.15,INK,False,'middle')
    label(236,98,'热熔镶嵌要求',4.5,DIM,True)
    specs=[
        ('数量','每件上盖 6 颗，01 至 06 各 1 颗。'),
        ('规格','M3*4*3 铜螺母，内螺纹 M3，外径 Ø4.00，长度 3.00。'),
        ('孔型','6 × Ø3.60，盲孔深 5.00，无台阶，不攻牙，不钻通。'),
        ('安装面','每孔留 14.20 × 14.20 平面，孔周壁厚至少 3.00。'),
        ('方向','从图示孔口沿 −Z 垂直热熔压入，端面与安装面齐平。'),
        ('检验','检查 6 颗均无歪斜、松动或溢胶堵牙，外观面无顶痕。')]
    for i,(k,v) in enumerate(specs):
        y=87.5-11*i
        label(236,y,k,3.5,INK,True)
        label(259,y,v,3.45,INK)
        line(236,y-3.7,408,y-3.7,LIGHT,.15)
    line(12,17,408,17,INK,.35)
    label(12,10,'F1-60 722    /    MX WKL    /    P1',3.15,INK,True)
    label(151,10,'对应零件    P1_TOP_6xM3.step    /    P1_TOP_6xM3.stl',3.15)
    label(408,10,'A3     /     mm     /     1 of 1',3.15,DIM,True,'right')
    C.showPage()
    C.save()
    with pymupdf.open(PDF) as doc:
        assert len(doc)==1 and abs(doc[0].rect.width/mm-420)<.01
        txt=doc[0].get_text()
        assert 'M3*4*3' in txt and '安装面' in txt and '空格侧' in txt
    subprocess.run(['pdftoppm','-r','300','-singlefile','-png',str(PDF),str(PNG.with_suffix(''))],check=True)
    print(MODEL.name,seats,PDF.stat().st_size,PNG.stat().st_size)


if __name__=='__main__':
    generate()
