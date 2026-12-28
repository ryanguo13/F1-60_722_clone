# F1-60 722 · MX WKL · R2.1

本版以 GEONWORKS 的 [EC 设计直播](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3879s)、[终版原型](https://www.youtube.com/watch?v=NqCcKtChTF0&t=2971s) 和 [MX 装配](https://www.youtube.com/watch?v=4IiaOWA9xV4&t=1970s) 为参考。保留薄侧框、整圈包底、后横条、三块阶梯配重及六脚垫的外观，内部改用 waffling60-DB 焊接板、ai03 UDB C3、MX 轴和 7u WKL。没有复刻品牌标识。

**当前阶段为试装校核。** 前高 17 mm 来自画面标注。295.05 × 120 mm 是本版选定的壳宽和斜面深度，9° 与两个同系列参考模型一致。视频测量有误差，原型之间也有差别。原版 EC 的 Ø3 圆条改为上下夹持的平缓冲条。上、下壳及配重按金属件加工，STL 可先试打尺寸。此套文件不能保证与原厂零件互换。

[尺寸依据和时间戳](video_notes.md) · [PCB 与键位校核](plate_notes.md) · [五页 A3 工程图](out/F1-60_R2_A3.pdf) · [结构爆炸图](out/exploded.png)

## 文件选择

| 用途 | 文件及注意事项 |
| --- | --- |
| Fusion 打开 | [独立组件 F3D](out/F1-60_MX_WKL_R2.f3d)，窗口名称为 R2.1 MX clearance。19 个组件均为导入实体。请在 Python 源码调整参数，Fusion 中没有原生建模时间线。 |
| 机械装配 | [assembly.step](out/assembly.step) 含上下壳、板、横条、3 块配重、6 脚垫、6 段压条。姿态按桌面摆放。 |
| 电路板核对 | 解压 [fit_reference.zip](out/fit_reference.zip)，其中 STEP 另含 PCB 的 406 个实体和 C3 的 9 个实体。可将 [线束空间样规](out/cable_gauge.step) 同原点叠加。两份都只供校核。 |
| CNC 拆件 | [上壳](out/top.step)、[底壳](out/bottom.step)、[后饰条](out/handle.step)、[左](out/weight_1.step)、[中](out/weight_2.step)、[右](out/weight_3.step) 配重。皆在打字面坐标系中，直接沿用原点。 |
| 定位板 | [1∶1 DXF](out/plate.dxf) 和 [STEP](out/plate.step)，中心为键阵中心，板面 Z = 0。与其余拆件叠图时板面下移 6.60。 |
| 试打 | [小样](out/coupons/) 和 [全尺寸 STL](out/stl/)，单位 mm，单件底面归零。打印材料缩水和螺孔补偿由实际工艺决定。 |

原型与本版的 USB 位于使用者右后方。为避让退格左卫星轴，C3 板底最终定为 Z = −20.40，后壁开口中心 Z = −17.17。系列文件名保留 R2，**请以本目录最新提交为准**。早期 R2 与 C3 verified 窗口中的 USB 高度已被本版取代。

## 建议先打三个局部样

1. [退格与 1u 小样](out/coupons/mx_backspace.dxf) 取自数字行右端。按拟用板材切 1.50 厚，检查轴扣回弹、退格卫星轴宽度及螺钉加垫片的总高度。推荐高度小于 2.00、直径不超过 4.50。
2. [7u 空格小样](out/coupons/space_7u.dxf) 与主板定位。检查 133.35 跨距、钢丝方向、键帽回弹。局部板仅用于试插，勿用作承力件。
3. [右后角组件](out/coupons/usb_corner.step) 或同目录的 usb_top、usb_bottom、usb_handle 三个 STL。拿实际子板、低头螺钉及常用 USB 线试插。样件故意沿平面截短，保留右后锁孔。可用夹具临时定位，打印件勿直接按金属牙孔锁紧。

## 装配备料

| 项目 | 数量 | 规格及限制 |
| --- | ---: | --- |
| 定位板、焊接 PCB、C3 | 各 1 | 以仓库 DB 板为准，不默认通配 GH60、热插拔或 EC 板 |
| MX 轴和键帽 | 各 59 | 普通 Caps，整退格，1.75u 右 Shift 加 1u，WKL 7u 底排 |
| PCB 卫星轴 | 4 组 | 2u 规格 3 组和 7u 规格 1 组，按板孔方向安装 |
| 锁壳螺钉 | 前后各 3 | M2.5 × 8 和 M2.5 × 16，头径 ≤4.5、头高 ≤2.5，旋入上壳 4 |
| 配重螺钉 | 前后各 3 | 90° 沉头 M2.5 × 6 和 M2.5 × 10，头径 5，长度含头，旋入约 2.5 |
| 子板螺钉 | 4 | M2 × 4，头径 ≤3.6、头高 ≤1.5 |
| 缓冲条 | 6 | 宽 1.80，厚 1.00，长 278、242、14 各 2 条，压缩目标 0.80 |
| 脚垫 | 6 | 10 × 8 × 1.60，圆角 R1.5，最后贴以覆盖底部螺钉 |
| 后横条 | 1 | 0.20 厚胶层，槽底仅 0.80 厚，只作装饰，不可提拉 |
| 线束 | 1 | 按两块板的实际插头及线序选配，先断电查线序。参考路径约 214 mm，备约 230 mm 后试排余量。 |

先去毛刺、攻牙，试装配重和子板，再试装内胆与连接线。对齐止口，沿打字面法向合壳。确认无夹线、插头能完全插入、各键可正常回弹后再粘脚垫。详细孔深与装配顺序见工程图第 2 至 5 页。

## 试制前仍需核对

- 由加工方确认铝件刀具、圆角、盲孔底余量、有效牙深和表面处理。后排攻牙时，孔中心距上壳内壁约 3.8，需注意刀柄避空。外壳约 295 mm 宽，打印时另计裙边与机器禁区。
- 上壳与底壳的名义单边间隙为 0.20。胶条只表示压缩后形状。未模拟弹性力、动态变形、满行程键帽或跌落。退格螺钉与 JST 是重点试装位置。
- 线束样规采用 4.5 × 0.9 截面、中心半径 6 的右后转弯，主段 Y = 29.94、Z = −16.65。主板插头端避开已有插座触点，未模拟插接啮合、余线和动态弯折。量好实物再确定长度与固定方式。
- 旧版使用的 M3 热熔方案和 7.22° 壳体都不适用。若打印作长期使用，需另设计螺套和局部加厚。金属底孔仅供攻牙，未建螺旋牙形。

## 从源码复建

在仓库根目录使用 PowerShell。参考文件来自仓库 ref 目录。绘图需 Windows 微软雅黑，渲染需本机 Blender。

```powershell
uv venv work/cad --python 3.12
uv pip install --python work/cad/Scripts/python.exe -r rev2/requirements.txt
$cad = "work/cad/Scripts/python.exe"
& $cad rev2/references.py
& $cad rev2/plate.py
& $cad rev2/export_plate.py
& $cad rev2/case.py
& $cad rev2/route.py
& $cad rev2/check.py
& $cad rev2/fit_assembly.py
& $cad rev2/coupons.py
& $cad rev2/meshes.py
& $cad rev2/drawings.py
& $cad rev2/render.py
```

有本地 Fusion MCP 时可另运行 `python -B rev2/fusion_import.py`。该入口每次新建设计并导出本地 F3D，不关闭已有文档。输出会更新同名文件，修改前请另存自有版本。尺寸集中在 case.py 与 plate.py，修改后应同时复核绘图标注、样件裁剪边界和所有检查脚本。
