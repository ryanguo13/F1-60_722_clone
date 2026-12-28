"""A3 review set. Orthogonal views use OCCT hidden-line removal on the solids."""
from housing import *
from design import KEYS,SLOTS
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir
from OCP.BRepLib import BRepLib
from OCP.HLRBRep import HLRBRep_Algo,HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector

for f,n in [('R','msyh'),('B','msyhbd')]:
    pdfmetrics.registerFont(TTFont(f,'C:/Windows/Fonts/'+n+'.ttc',subfontIndex=0))
folder=OUT/'03_drawings'
folder.mkdir(exist_ok=True)
C=Canvas(str(folder/'P1_assembly_A3.pdf'),pagesize=(420*mm,297*mm),invariant=True)
C.setTitle('F1-60 722   /   MX WKL   /   JLC P1.2')
C.setAuthor('F1-60 722 clone')
ink='#172C3C'; blue='#026E69'; muted='#455C69'; light='#A6BAC0'; amber='#AC5526'
def label(x,y,t,size=3.1,col=ink,font='R',align='left',rot=0):
    C.saveState(); C.translate(x,y); C.rotate(rot); C.setFillColor(HexColor(col))
    C.setFont(font,size)
    {'left':C.drawString,'center':C.drawCentredString,'right':C.drawRightString}[align](0,0,str(t))
    C.restoreState()

def line(x,y,u,v,col=ink,w=.24):
    C.setStrokeColor(HexColor(col)); C.setLineWidth(w); C.line(x,y,u,v)

def rect(x,y,w,h,r=0,fill=None,edge=ink,lw=.22):
    C.setLineWidth(lw)
    if edge: C.setStrokeColor(HexColor(edge))
    if fill: C.setFillColor(HexColor(fill))
    C.roundRect(x,y,w,h,r,stroke=int(bool(edge)),fill=int(bool(fill)))

def dim(a,b,y,at,t,vert=False):
    if vert:
        C.saveState();C.transform(0,1,-1,0,0,0)
        dim(a,b,-y,-at,t)
        C.restoreState();return
    k=1 if y>at else -1
    for x,sign in ((a,1),(b,-1)):
        line(x,at+.7*k,x,y+1.3*k,blue,.14)
        for side in (-1,1):line(x,y,x+sign*2.1,y+side*.42,blue,.21)
    line(a,y,b,y,blue,.17)
    label((a+b)/2,y+1.05,t,3.05,blue,'B','center')

def note(x,y,title,rows):
    label(x,y,title,3.6,blue,'B')
    for i,t in enumerate(rows):label(x,y-6.2*(i+1),t,3.05,ink)

def page(n,t,eng):
    C.scale(mm,mm);C.setLineCap(1);C.setLineJoin(1)
    label(13,281,'F1-60   /   722',6.3,ink,'B')
    label(72,281,t,5.6,ink,'B')
    label(406,281,eng,3.6,blue,'B','right')
    line(13,276,407,276,ink,.46)
    line(13,17,407,17,ink,.3)
    label(13,10,'MX   /   WKL    •    P1.2      |      MJF PA12    ·    试装图',3.1,ink,'B')
    label(185,10,'A3    /    mm       实线为可见轮廓，未注细节以 STEP 为准。按实际大小打印。',2.9,muted)
    label(406,10,f'0{n}   /   03',3.35,blue,'B','right')

def view(s,x,y,scale=1,normal=(0,0,1),ax=(1,0,0)):
    hl=HLRBRep_Algo();hl.Add(s.wrapped)
    hl.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(),gp_Dir(*normal),gp_Dir(*ax))))
    hl.Update();hl.Hide()
    sh=HLRBRep_HLRToShape(hl)
    for raw,w,col in [(sh.Rg1LineVCompound(),.12,light),(sh.VCompound(),.25,ink),(sh.OutLineVCompound(),.25,ink)]:
        if raw.IsNull():continue
        BRepLib.BuildCurves3d_s(raw,1e-6)
        p=C.beginPath()
        for e in cq.Shape.cast(raw).Edges():
            if e.Length()<.001:continue
            pts=e.sample(.015)[0] if e.geomType()!='LINE' else [e.startPoint(),e.endPoint()]
            for i,v in enumerate(pts): (p.lineTo if i else p.moveTo)(x+v.x*scale,y+v.y*scale)
            if e.IsClosed():p.close()
        C.setStrokeColor(HexColor(col));C.setLineWidth(w);C.drawPath(p)

def section(x,y,cut,scale=2,world=True):
    f=cq.Face.makePlane(260,260,(cut,0,0),(1,0,0))
    colors=['#C7D4DA','#93AFB9','#475866','#7E7068','#DA9965','#40494D','#BC5544']
    for name,s in pieces.items():
        b=s.BoundingBox()
        if b.xmin>cut or b.xmax<cut:continue
        for face in f.intersect(desk(s) if world else s).Faces():
            p=C.beginPath()
            for wire in face.Wires():
                pts=wire.sample(.012)[0]
                for i,v in enumerate(pts):(p.lineTo if i else p.moveTo)(x+scale*v.y,y+scale*v.z)
                p.close()
            C.setFillColor(HexColor(colors[int(name[:2])-1]));C.setStrokeColor(HexColor(ink))
            C.setLineWidth(.17);C.drawPath(p,stroke=1,fill=1,fillMode=0)
def centre(x,y,size=2):
    line(x-size,y,x+size,y,blue,.12);line(x,y-size,x,y+size,blue,.12)
pieces=parts()
shell,base,plate,bar=list(pieces.values())[:4]


def base_view(s):
    view(s,186,188)
    dim(186-W/2,186+W/2,261,188+D/2,'295.05')
    dim(188-D/2,188+D/2,26,186-W/2,'125.60',True)

def sidebar(items):
    line(346,117,346,269,light)
    for i,(title,rows) in enumerate(items):
        note(352,260-i*48,title,rows)

def below(title):
    line(13,112,407,112,light)
    label(13,104,title,3.7,blue,'B')

page(1,'总装与打字面剖视','ASSEMBLY     /     A3')
base_view(cq.Compound.makeCompound([shell,plate]))
line(186,118,186,256,amber,.17)
for y in (118,254): label(189,y,'A',3.4,amber,'B')
label(38,118,'打字面俯视   1 : 1     /     上方为数字行，省略轴体和键帽',3.1,muted)
sidebar([
    ('01   坐标与倾角',['键阵中心为 XY 原点。','Z = 0 为上盖顶面。','打字面倾角 9°。','前缘理论高 17，不含脚垫。']),
    ('02   装配顺序',['先试装 C3 和线束。','内胆沿打字面法向落下。','对齐合壳，分次轻锁。','通电确认后再贴脚垫。']),
    ('03   首件复核',['59 键，7u 空格，WKL。','先切退格与空格小样。','实测压条厚度及边缘翘曲。','本图未作量产放行。'])])
below('A — A     /     X = 0，桌面姿态     2 : 1')
section(169,82,0,2)
line(31,82+2*TABLE,307,82+2*TABLE,muted,.18)
note(316,90,'六处底部锁紧',[
    '前排 3 × M3 × 8，后排 3 × M3 × 16。','平底低头，头径约 6，头高 ≤ 2.4。','上盖每孔热熔一颗 M3 × 4 × 3 铜螺母。','嵌件方向与孔位见单独位置图。'])
note(316,54,'软垫和脚垫',['上下各四段，压后每层 0.80，宽 1.50。','脚垫 12 × 10 × 1.55，含胶，角 R1.5。','槽深 0.55，理论露出 1.00。'])
C.showPage()

page(2,'底壳锁孔与 USB 子板','BOTTOM     /     C3')
base_view(base)
for u,v in SCREWS: centre(186+u,188+v,5.6)
for u,v in C3_HOLES: centre(186+u,188+v,1.6)
line(300,119,300,255,amber,.18)
for y in (119,254):label(302,y,'B',3.4,amber,'B')
label(38,118,'底壳内侧   1 : 1     /     锁点 X = −131.50、0、131.50     Y = ±55.45',3.1,muted)
sidebar([
    ('01   六个锁孔',['中央通孔 Ø4.4，沉孔 Ø7.4。','两端通槽 6.6 × 4.4。','沉槽 9.6 × 7.4，沿 X 延伸。','沉孔均从底面加工。']),
    ('02   子板安装',['板底 Z = −20.40。','孔 X = 107、121。','孔 Y = 41.45、53.95。','4 × Ø1.6，盲深 4.50。','试攻 M2 后试装 M2 × 4。']),
    ('03   后饰条',['槽深 1.50，高 8.40。','横条 279.25 × 7.60 × 3.30。','留胶层 0.20，外露 2.00。','试合后再粘接。'])])
below('B — B     /     X = 114，经过 USB 口中心     2 : 1     /     沿打字面剖切，省略子板')
section(166,94,PORT_X,2,False)
note(311,92,'USB-C 试插',['开口中心 Y 在后壁，Z = −17.17。','开口 18 × 8.2，角 R2.8。','试插 14 × 6 样规，另验所用线缆。','紧贴插座的包胶建议高度 ≤ 5.5。'])
note(311,56,'右后局部壁厚',['C3 后孔至 USB 槽 2.05。','USB 下沿至横条槽 2.13。','后排沉孔至横条槽 2.15。','以上为名义值，需实测。'])
C.showPage()

page(3,'定位板与大键核验','PLATE     /     WKL')
view(plate,187,191)
dim(187-143.25,187+143.25,259,241.4,'286.50')
dim(191-50.4,191+50.4,30,187-143.25,'100.80',True)
for x,y in SLOTS: centre(187+x,191+y,4)
dim(187-57.15,187+57.15,127,191-37.7,'114.30   /   7u')
label(44,117,'轴体面   1 : 1     /     十字标记为卫星轴槽中心。定位板采用专用 DXF 切割。',3.1,muted)
sidebar([
    ('01   板材切割',['板厚 1.50，平面去毛刺。','59 × 14.00 方孔，角 R0.30。','8 × 7.0 × 17.2，角 R0.5。','6 处让位槽宽 18.60。','按成品尺寸确认割缝补偿。']),
    ('02   卫星轴',['7u 的两轴在 X = ±57.15。','其余三组跨距均为 23.876。','槽向大孔一侧偏 0.40。','退格下紧固件含垫片','建议 ≤ Ø4.50 × 1.80。']),
    ('03   装配高度',['定位板顶面 Z = −6.60。','PCB 顶面 Z = −11.60。','板间净空 3.50。','按键回弹须逐键实测。'])])
below('局部试切件     /     与整板同材质、同刀路、同批次     1 : 1')
def trial(cx,cy,w,x,y,title):
    s=plate.intersect(block(w,22.9,-10,0,0,cx,cy))
    view(s,x-cx,y-cy)
    label(x,y+18,title,3.55,blue,'B','center')
    dim(x-w/2,x+w/2,y-22,y-11.45,f'{w:g}',False)
trial(0,-38.95,142.875,101,70,'7u 空格     /     深 22.90')
trial(114.5,38.95,57.15,231,70,'退格与 1u     /     深 22.90')
note(291,88,'按拟用轴体和卫星轴首件验证',['试扣轴体，确认卡扣回弹和轴座贴合。','核对空格柱距，禁用旧 133.35 跨距试片。','装齐钢丝，两端单按及交替按压。','检查退格紧固件与 C3 插头的动态间隙。','局部试片无法验证整板翘曲和全长缩差。'])
line(27,30,127,30,blue,.45)
for x in (27,127):line(x,28,x,32,blue)
label(132,29,'打印校尺 100 mm',3,blue,'B')
C.showPage()
C.save()
