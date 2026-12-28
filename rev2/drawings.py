"""A3 review set. Orthogonal views use OCCT hidden-line removal on the solids."""
from case import *
from plate import KEYS,SLOTS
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
C=Canvas(str(OUT/'F1-60_R2_A3.pdf'),pagesize=(420*mm,297*mm))
C.setTitle('F1-60 722   /   MX WKL   /   R2')
C.setAuthor('F1-60 722 clone')
ink='#172C3C'; blue='#007871'; muted='#455C69'; light='#A6BAC0'; amber='#AC5526'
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
    label(13,10,'MX   /   WKL    •    R2      |      个人复刻    ·    试装校核版',3.1,ink,'B')
    label(185,10,'A3    /    mm       实线为可见轮廓，未注细节以 STEP 为准。按实际大小打印。',2.9,muted)
    label(406,10,f'0{n}   /   05',3.35,blue,'B','right')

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
page(1,'总装与外形','GENERAL ARRANGEMENT    /    01')
x,y=174,195
view(shell,x,y)
for a,b,u in KEYS:
    w=u*19.05-.65
    rect(x+a-w/2,y+b-9.2,w,18.4,1,'#E1F4F0',blue,.16)
    if u!=1: label(x+a,y+b-1,str(u)+'u',2.7,blue,'R','center')
dim(x-W/2,x+W/2,263,255,'295.05')
dim(y-60,y+60,18,x-W/2,'120.00',True)
C.setDash(3,1.4);line(x+15,130,x+15,259,amber,.26);C.setDash()
for yy in (129,256):label(x+17,yy,'A',3.1,amber,'B')
note(331,249,'俯视图   /   1∶1',['沿打字面法向观察。','上方为后壁，右后接 USB-C。','青色轮廓表示键帽检验范围。'])
note(331,211,'外形依据',['原型剖面标注前高 17.00。','宽、深与倾角由画面估算，','并与同系列实体核对。','9° 为本版采用值。'])
note(331,168,'坐标基准',['原点在键区中心的壳顶平面。','X 向右，Y 向后，Z 垂直向上。','各分件的 Z 值依图中说明。'])
label(14,119,'A–A   /   X = +15     纵剖面   2∶1',3.9,ink,'B')
x,y=166,92
section(x,y,15)
line(28,y+2*TABLE,303,y+2*TABLE,muted,.2)
dim(y+BASE*2,y-120*SIN,27,x-120*COS,'17.00',True)
dim(y+BASE*2,y+120*SIN,312,x+120*COS,'35.77',True)
line(47,73.228,96,73.228,blue,.17);label(77,74.5,'9°',3.2,blue,'B')
label(115,31,'剖面未含 PCB、轴体与紧固件',2.9,muted);label(46,31,'前缘',3.1,muted);label(285,31,'后壁',3.1,muted)
note(331,108,'剖面基准',['前后高取倒圆前理论交点，','量至金属壳底，不含脚垫。','脚垫使机壳再抬高 1.00。','横条向后凸出 2.00。'])
for j,(color,t) in enumerate([('#C7D4DA','上壳'),('#93AFB9','底壳'),('#DA9965','配重'),('#475866','定位板'),('#BC5544','缓冲条')]):
    rect(332,61-j*7,5,3,0,color,None);label(340,61-j*7,t,2.9)
C.showPage()

page(2,'上壳与后横条','TOP SHELL   /   HANDLE')
x,y=174,195
view(shell,x,y,1,(0,0,-1),(-1,0,0))
dim(x-136,x+136,264,y+53.4,'272.00   /   2 × 136.00')
dim(y-53.4,y+53.4,18,x-136,'106.80',True)
for a,b in SCREWS:centre(x-a,y+b,2)
dim(x-143.375,x+143.375,224,y+48.125,'286.75')
dim(y-48.125,y+48.125,257,x+143.375,'96.25',True)
dim(x+95.75,x+113.8,184,y-29.075,'18.05')
note(69,203,'WKL 挡块',['中心 X = ±104.775，前缘起伸出 19.05。','端面 Y = −29.075，平面转角 R0.55。'])
note(331,249,'内侧仰视   /   1∶1',['从下向上看，左右镜像。','周裙内口 289.45 × 114.40。','外轮廓 R1.5，键窗上沿 R0.8。','板腔 287.30 × 101.60，R2.75。'])
note(331,204,'止口与螺纹',['止口 Z = −8.90，腔顶 −5.80。','6 × M2.5 × 0.45，底孔 Ø2.05。','从止口向上钻 6.10，','有效牙深至少 4.50，勿钻穿。'])
note(331,159,'孔位',['X = −136、0、+136。','Y = ±53.40，沿打字面法向。'])
label(14,120,'后视图     1∶1    /    从接口一侧观察，孔位向左显示',3.8,ink,'B')
view(shell,174,112,1,(0,1,0),(-1,0,0))
dim(174-W/2,174-114,105,112+PORT_Z,'33.525')
dim(174-(W-13)/2,174+(W-13)/2,66,82,'282.05')
note(331,112,'后壁开口',['USB 槽 17 × 7.6，R2.6。','中心 X = 114，Z = −17.17。','横条槽高 8、深 2、R2。','横条中心 Z = −26.00。'])
view(bar,174,75,1,(0,1,0),(-1,0,0))
label(33,33,'横条   /   281.65 × 7.65 × 3.80     两端 R1.85，外沿 R1.5。预留 0.20 厚胶层，装入后外露 2.00。槽底壁厚 0.80，仅作装饰，不可提拉。',3.2,ink)
C.showPage()
page(3,'底壳与安装孔','BASE   /   MOUNTING DETAILS')
x,y=174,199
view(base,x,y)
for xx in (-92,0,92):
    label(x+xx,191,'−4',2.7,muted,'B','center');label(x+xx,220,'−8',2.7,muted,'B','center')
for a,b in SCREWS:centre(x+a,y+b)
for a in WEIGHTS:
    for b in (6,36):centre(x+a,y+b)
dim(x-144.525,x+144.525,265,y+57,'289.05')
dim(y-57,y+57,18,x-144.525,'114.00',True)
dim(x-92,x,174,y-14.5,'92.00')
dim(x,x+92,174,y-14.5,'92.00')
dim(x-132,x-52,161,y-14.5,'80.00')
dim(y+6,y+36,106,x-92,'30.00',True)
note(331,253,'内侧俯视   /   1∶1',['外角 R2.2，周向装配隙 0.20。','腔口 286.40 × 96.20，R2。','腔底 Z = −17.60，前端随底斜切。','止口 Z = −8.90。'])
note(331,214,'锁壳通孔',['6 × Ø2.80，底部沉孔 Ø5.10。','孔心与上壳一致。','前排承压面 Z = −12.90。','后排承压面 Z = −20.90。'])
note(331,174,'配重槽',['3 × 80 × 60，外角 R4。','前段下沉 4，后段下沉 8。','右后方保留子板安装台。'])
label(14,128,'底视图   /   0.75∶1     垂直桌面观察，左右镜像',3.7,ink,'B')
view(desk(base),131,70,.75,(0,0,-1),(-1,0,0))
note(257,115,'六个脚垫槽',['10.40 × 8.40，R1.70，沿桌面法向切深 0.50。','X = 0、±136，槽心在壳底的打字面投影 Y = ±52.20。','建议脚垫 10 × 8 × 1.60，露出金属裙底 1.00。','脚贴覆盖沉孔，先锁壳，最后再粘。'])
note(257,74,'USB-C 子板台',['C3 中心 (114, 47.70)，底面 Z = −20.40。','台面开腔 19.20 × 17.60，4 × M2 × 0.4，底孔 Ø1.60 深 4。','X = 107、121，Y = 41.45、53.95，孔距 14 × 12.5。','子板 USB 朝后，JST 朝前。预留插头截面 14 × 6。','退格卫星轴底部按 Ø4.5 × 2 校核，与 C3 最小间隙 0.659。'])
C.showPage()

page(4,'MX 定位板','SWITCH PLATE   /   WKL  7u')
x,y=174,201
view(plate,x,y)
for a,b,w in KEYS:centre(x+a,y+b,1.5)
for a,b in SLOTS:centre(x+a,y+b,1.2)
dim(x-143.25,x+143.25,263,y+50.4,'286.50')
dim(y-50.4,y+50.4,18,x-143.25,'100.80',True)
dim(x-66.675,x+66.675,140,y-37.7,'133.35')
note(331,248,'板面俯视   /   1∶1',['板厚 1.50，外角 R2.40。','59 × MX，14 × 14，R0.30。','8 × 卫星轴槽，7 × 17.2，R0.50。','适配 PCB 安装式卫星轴。'])
note(331,208,'键位',['键距 19.05，后排 Y = +38.10。','空格 7u，两侧各留 1u 挡块。','普通 Caps、整退格、分右 Shift。','右 Shift 为 1.75u，右侧为 1u。'])
note(331,168,'开料文件',['按 plate.dxf 的 68 个闭环切割。','补偿量由加工方按工艺设置。'])
label(14,123,'卫星轴槽中心     /     以键阵中心为原点',3.7,ink,'B')
rows=[['位置','左槽 X','右槽 X','Y','杆心跨距'],['退格','111.887','135.763','37.70','23.876'],['回车','109.50575','133.38175','−0.40','23.876'],['左 Shift','−133.38175','−109.50575','−19.45','23.876'],['空格','−66.675','66.675','−37.70','133.350']]
for j,row in enumerate(rows):
    y=110-11*j
    for xx,t in zip([16,45,81,117,144],row):label(xx,y,t,3.25,blue if j==0 else ink,'B' if j==0 else 'R')
    line(14,y-3,172,y-3,light,.15)
note(14,50,'实际大小打印校验',['下方两条刻线之间应为 100.00。关闭打印机的适合页面选项。'])
line(15,30,115,30);line(15,27,15,33);line(115,27,115,33)
label(65,32,'100.00',3.1,blue,'B','center')
note(191,123,'板腔与压条',['定位板上表面 Z = −6.60，底面 −8.10。','PCB 上表面 Z = −11.60，板间净距 3.50。','支承区自 Y = ±48.10 起，延至板边。','前后胶条中心 Y = ±49.30，宽 1.80。','上下各一层，厚 1.00，压后每层 0.80。'])
note(191,70,'胶条裁切表',['前沿 278 × 1.8，两条。','后沿 242 × 1.8 和 14 × 1.8，各两条。','后沿 X = 103 至 125 留空，避让子板。'])
note(311,123,'孔位校核',['基准为仓库的 waffling60-DB 焊接板。','59 个轴心与 Gerber 最大偏差 0.00625。','16 个卫星轴孔最大偏差 0.012311。','75 个孔位探针均未穿入 PCB 板材。'])
note(311,75,'试装重点',['先试 1u 轴孔、退格和 7u 空格。','检查卫星轴外壳、卡扣及焊点高度。','键帽下沿按 18.40 宽的 1u 包络核对，','定制异形键帽仍需实测行程。'])
C.showPage()

page(5,'阶梯配重与装配','WEIGHTS   /   ASSEMBLY')
label(14,266,'配重俯视图     1∶1    /    三件均按装机方向，右上角为接口侧',3.8,ink,'B')
for i,a in enumerate(WEIGHTS):
    x=90+120*i
    view(pieces[f'05_WEIGHT_{i+1}'],x-a,200)
    for yy in (206,236):centre(x,yy)
    label(x,174,['左件   /   4 处浅槽','中件','右件   /   子板让位'][i],3.1,muted,'B','center')
dim(50.2,129.8,255,245.3,'79.60')
dim(185.7,245.3,38,50.2,'59.60',True)
dim(206,236,230,210,'30.00',True)
dim(170.2,249.8,255,245.3,'79.60')
label(14,154,'中件纵剖面    2∶1     /     X = 0，左前右后',3.8,ink,'B')
f=cq.Face.makePlane(200,200,(0,0,0),(1,0,0))
for face in f.intersect(pieces['05_WEIGHT_2']).Faces():
    p=C.beginPath()
    for wire in face.Wires():
        for i,v in enumerate(wire.sample(.006)[0]):
            (p.lineTo if i else p.moveTo)(64+v.y*2,169+v.z*2)
        p.close()
    C.setStrokeColor(HexColor(ink));C.setFillColor(HexColor('#EDC5A1'))
    C.setLineWidth(.22);C.drawPath(p,stroke=1,fill=1,fillMode=0)
dim(117.8,133.4,168,154.6,'7.80',True)
label(36,116,'前段厚 3.80',3,blue,'B')
note(14,97,'配重孔位与安装',['中心 X = −92、0、+92，Y = +15.50。','各件两个通孔 Ø2.80，孔心 Y = 6、36。','沉头口 Ø5.60 × 90°，选 Ø5.00 沉头，沉入 0.30。','底壳 6 × M2.5 × 0.45，底孔 Ø2.05 深 3.40。','前段用 M2.5 × 6，后段用 M2.5 × 10，各 3 颗。','沉入后旋入 2.50，核实有效牙深及螺钉实际长度。','左件浅槽深 1.20，右件给子板及走线留空。'])
note(198,155,'建议五金与装配顺序',['01   先检查攻牙深度、去毛刺，清理盲孔。','02   贴 0.20 胶层装入后横条，安装三块配重。','03   用 4 颗低头 M2 × 4 固定 C3，头径不超过 3.6，高不超过 1.5。','04   贴上下缓冲条，试装轴、卫星轴、焊接板，连接 JST。','05   子板接线由右后引至左后。先确认接头朝向和线材弯曲空间。','06   从底部锁壳，前排 M2.5 × 8、后排 M2.5 × 16，各 3 颗。','07   确认 USB 能插到底、所有键回弹正常，再贴六片脚垫。'])
note(198,88,'制造边界',['上、下壳按铝件攻牙设计。定位板建议先用 1.50 厚板材试切。','所有攻牙孔均按底孔建模，孔深为圆柱段。加工前核对钻尖余量、有效牙长和刀具可达性。','STL 供外形和装配打样。打印版需另定螺母或螺套，不沿用金属件的攻牙尺寸。','视频没有给出全套加工公差。0.20 的装配间隙是本版设计值，需计入表面处理层厚。'])
line(198,47,407,47,amber,.35)
label(198,37,'试装状态     数字模型已校核。未验证线束、弹性件压缩力、键帽动态行程或实体加工公差。',3.1,amber,'B')
C.showPage()
C.save()
