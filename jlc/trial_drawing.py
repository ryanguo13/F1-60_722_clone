# Standalone A4 supplier sheet for the cropped top. Use the STL export transform.
from housing import rim, O, OUT, SCREWS, block
import trimesh
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

for f,n in [('R','msyh'),('B','msyhbd')]:
    pdfmetrics.registerFont(TTFont(f,'C:/Windows/Fonts/'+n+'.ttc',subfontIndex=0))

dest=OUT/'03_drawings'/'TEST_TOP_inserts_A4.pdf'
model=rim().intersect(block(57,140,-50,5,0,123.5,0)).rotate(O,(1,0,0),180).translate((-95,0,0))
stl=trimesh.load_mesh(OUT/'04_trial'/'TEST_TOP.stl')
assert abs(stl.volume-model.Volume())<.001*stl.volume
centers=sorted((x-95,-y) for x,y in SCREWS if x>95)
assert centers==[(36.5,-55.45),(36.5,55.45)]
C=Canvas(str(dest),pagesize=(297*mm,210*mm),invariant=True)
C.setTitle("P1.2  /  TEST_TOP  /  M3 x 2")
C.scale(mm,mm)
ink,teal,red='#17354A','#007B73','#B6451C'
def text(x,y,t,size=3.6,col=ink,f='R'):
    C.setFont(f,size);C.setFillColor(HexColor(col));C.drawString(x,y,t)
def line(x,y,u,v,c=teal):
    C.setLineWidth(.25);C.setStrokeColor(HexColor(c));C.line(x,y,u,v)
text(14,194,'P1.2    /    右端试打上盖 · 热熔铜螺母位置',6,ink,'B')
text(219,194,'TEST_TOP.stl    /    2 颗',5,red,'B')
line(14,189,283,189,ink)
x,y=30,103
for face in sorted(model.Faces(),key=lambda f:f.Center().z):
    if face.geomType()!='PLANE' or face.normalAt().z<.999: continue
    p=C.beginPath()
    for w in face.Wires():
        for i,v in enumerate(w.sample(.01)[0]):
            (p.lineTo if i else p.moveTo)(x+v.x,y+v.y)
        p.close()
    C.setLineWidth(.24)
    C.setStrokeColor(HexColor(ink))
    C.setFillColor(HexColor('#DAE9EB' if face.Center().z>8 else '#F4F7F8'))
    C.drawPath(p,stroke=1,fill=1,fillMode=0)
for a,b in centers:
    u,v=x+a,y+b
    C.setStrokeColor(HexColor(red));C.setLineWidth(.52);C.circle(u,v,3.6)
    line(u-5,v,u+5,v,red);line(u,v-5,u,v+5,red)
    line(u+5.5,v,103,v)
    text(86,v+1.7,f'{b:+.2f}',3.5,teal,'B')
line(101,y-55.45,101,y+55.45)
C.saveState();C.translate(99,96);C.rotate(90);text(0,0,'110.90',3.6,teal,'B');C.restoreState()
line(x,32,x+36.5,32);line(x,30,x,39);line(x+36.5,30,x+36.5,42)
text(42,33.5,'36.50',3.3,teal,'B')
text(30,174,'+Y    空格侧',3.5,teal,'B')
text(30,23,'−Y    数字行',3.5,teal,'B')
text(119,173,'仅用于右端小样，整件上盖另有六孔图。',5,red,'B')
for i,(t,d) in enumerate([
    ('材料与数量','MJF PA12 上盖 1 件，两处各装 1 颗。'),
    ('嘉立创型号 4','M3 × 4 × 3，内螺纹 M3，外径 4，长度 3。'),
    ('孔径与孔深','Ø3.60 盲孔，深 5.00。不得钻通。'),
    ('位置与方向','文件坐标 X = 36.50，Y = ±55.45，Z = 8.90。沿 −Z 压入。'),
    ('安装平面','每处已校核 14.20 × 14.20 平面，实物请复测。'),
    ('交付检查','端面齐平，螺纹清洁。检查偏轴、松动、裂纹和溢料。')]):
    text(119,151-18*i,t,3.6,teal,'B');text(158,151-18*i,d)
text(119,38,'左图从孔口面观察，左侧直边为裁切面 X = 0。红圈为安装位置。',3.5,ink)
text(119,29,'底壳上的四个 Ø1.6 孔供子板使用，不植入铜螺母。',3.6,ink,'B')
line(14,17,283,17,ink)
text(14,10,'F1-60   /   722      •      MX WKL     P1.2      /      TEST_TOP.stl',3.2,ink,'B')
text(210,10,'A4      /      mm      /      1 : 1      /      按实际大小打印',3.1)
C.showPage();C.save()
