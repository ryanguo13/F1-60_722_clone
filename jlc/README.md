# F1-60 722 · 嘉立创 P1.2 验证看板

**建议仅进入局部试制。** 先用[首轮试制单与验收记录](TRIAL.md)做右端上盖、底壳、饰条小样，再切退格、7u 空格和三孔轴体检具。确认实物轴扣、卫星轴、插头、热熔件与压条，再做一套全长首件。无厂商审单、实物试装或耐久数据。

[嘉立创一键下单包](../production/) · [59 键 STEP 压缩包](qa/keycaps/P1_2_with_caps.zip) · [装配 A3 三页](out/03_drawings/P1_assembly_A3.pdf) · [机械装配 STEP](out/assembly.step) · [Fusion 归档](out/F1-60_JLC_P1.f3d) · [结构爆炸图](out/exploded.png)

![实际键帽 STEP 的装配渲染，表面颜色为示意](out/preview.png)

## 版本识别

本页对应开窗 **287.25**、空格柱距 **114.30**、定位板六处让位宽 **18.60**、C3 腔角 **R0.8** 的打印版。单位 mm。机械装配文件 SHA-256 前八位为 **f124b4b9**。仓库中较早的中间稿和旧配列不可混用。金属 R2.1 原件保留，旧 133.35 空格跨距与本次选用的键帽不兼容。

外宽 295.05，打字面深 125.60，倾角 9°，前缘理论高 17，不含脚垫。基于 waffling60-DB 焊接主板、UDB C3、59 键 MX WKL、PCB 安装式卫星轴。保留上盖无通孔、底面六处隐藏螺钉和后饰条。打印版以开放减重井和筋条替代金属配重。

## 验证状态

| 检查与证据 | 实测或计算结果 | 下一步 |
| --- | --- | --- |
| [键帽](qa/keycaps/README.md) | 12 种社区 STEP 实体覆盖 59 键，回读 67 个插座。0、2、4 行程共 177 组对框测距，最小 0.974。连续行程保守下界 0.907，1,711 对帽间下界 0.943 | 实测实际套件的柱距、插深、翘曲及钢丝回弹。键帽几何未经原厂认证 |
| [四角与 7u](qa/keycaps/corner.csv) | 窗口左右各让 0.25。指定缩差、偏心和转角叠加工况从四角相撞改善至最少余 0.215 | 把内胆居中。强制 7u 触底扭转 ±1° 仍会擦前框，实测两端偏按 |
| [轴孔、PCB、装入路径](qa/path/README.md) | 311 处探针和 295 个轴脚实体未穿入裸板材料。两个电路板分别可沿法向落入。原社区基线轴肩低 0.27 且为锐角 R0，是旧干涉原因；两款 `5.00 mm` 权威轴体（`koktoh`、`kiswitch`）在当前 `14.00 R0.30` 上刚体转角干涉均为 **`0.000000 mm³`** | 用升级版[三孔工艺试片](qa/path/TEST_MX_ABC.dxf)对比 A（`R0.30` 激光）/ B（Dalco `R0.50` CNC）/ C（`R0.50`+狗骨 CNC）并确认实物手感 |
| [全装配数字验证](qa/assembly/README.md) | 18 结构件 + 406 主板 + 9 C3 + 线束 + 59 键帽 + 59 权威轴 + 4 套 PCB-mount 卫星轴（`3×2u + 1×7u`，含 0/2/4 mm 行程）共 9 项核验与 4 项故障注入全通过，本地导出 `1011` 实体全装配 STEP；见[模型选型与 Dalco 对比](qa/assembly/MODEL_AUDIT.md) | 实测 `7.00 mm` 卫星轴槽侧隙、退格下方 screw-in 螺钉高度（`koktoh` 突出 `2.067 mm`，对 C3 名义余 `0.665 mm`、对底壳余 `0.615 mm`） |
| [机械装配和公差](qa/fit/README.md) | 基础检查 27 组、735 次求交无重叠。M3 缩差与短槽叠加后仅余 0.095。退格紧固件高 1.80 时至 C3 余 0.859 | Ø4 细杆装 C3。M2 孔距偏 0.30 可失配，先验四孔。试低包胶 USB 线和实际线束 |
| [生产审查](qa/dfm/README.md) | 18 份源文件校验，9 个封闭 STL。3 处后壁名义值 2.05、2.13、2.15。底壳厚区可容 Ø14.25 球 | 壳件按 MJF PA12 核价，确认清粉、嵌件和翘曲。定位板厚 1.50，用 DXF 切板 |
| [实物首件记录](TRIAL.md) | 尚无实测值 | 任一键卡滞、轴肩不贴、孔错位、夹线或需强行合壳时，暂停加工并复查 |

### 文件分流

| 用途 | 选用文件 |
| --- | --- |
| 局部打印 | [右端三件与板条](out/04_trial/) 中只打印 TEST_TOP、TEST_BOTTOM、TEST_HANDLE 三份 STL。附[两孔位置图](out/03_drawings/TEST_TOP_inserts_A4.pdf)。TEST_backspace 与 TEST_space_7u 选 DXF，另取上表三孔对比片 |
| 全长首件 | [三件打印拆件](out/01_print/) 优先每件一个 STEP，附[整件六孔位置图](out/03_drawings/P1_TOP_inserts.pdf)。备选 STL 不重复投单。另取[定位板 DXF](out/02_plate/P1_MX_WKL_1p50.dxf) |
| 校核 | 机械 STEP 与 F3D 各 18 个实体。键帽 STEP 另有 59 个实体，附 MIT 许可。未内置主板、轴体或钢丝。以上装配体均不整件下单 |

### 备料和装配

1. 清粉和去毛刺后检查孔位与窗口。上盖热熔 6 颗 M3×4×3，右端试件只用 2 颗。底壳 C3 孔为 Ø1.60 深 4.50 的盲预孔，验证制牙后装 4 颗 M2×4，头径 ≤3.6、高 ≤1.5。先确认子板位置和 USB 正反插，再排 JST 线。外包胶优先试宽 14、高 5.5、R2.2 以内的样规轮廓，实测插深。
2. PCB 装卫星轴，退格下方紧固件含垫片 ≤Ø4.5 × 1.8。检查空格两柱 ±57.15。试扣目标轴，定位板顶到 PCB 顶名义 5.00。先干装和检查电气功能，确认相对位置再焊接。
3. 上下各四条缓冲垫，宽 1.50，合计 111 长六条、92 长两条。模型每层压后厚 0.80。根据实测硬止口与板厚选配自由厚度，参见公差报告。确认线束不夹，内胆居中后合壳。
4. 前 M3×8 和后 M3×16 各三颗，平底低头约 Ø6、高 ≤2.4。全部先手起牙，再分次交叉轻锁。验证 59 键回弹、空格两端、退格下挠及整机平放。最后粘后条和 6 个脚垫。横条胶层 0.20，脚垫 12×10×1.55 含胶。
5. 对全长件记录上下壳平面度、孔阵跨度、横条弓曲和压条压痕。真实材料、螺钉扭矩、抗拔、蠕变和电气可靠性未完成测试。

## 复跑

在仓库根目录使用 Python 3.12，CadQuery 2.8、OCCT 7.9、ezdxf、trimesh、NumPy、SciPy、VTK。键帽和轴体参考文件首次从固定版本下载并核对 SHA-256。不要关掉 Python 断言。

~~~powershell
work/cad/Scripts/python.exe jlc/check.py
work/cad/Scripts/python.exe jlc/qa/keycaps/fit.py
work/cad/Scripts/python.exe jlc/qa/keycaps/travel.py
work/cad/Scripts/python.exe jlc/qa/keycaps/reopen.py
work/cad/Scripts/python.exe jlc/qa/keycaps/controls.py
work/cad/Scripts/python.exe jlc/qa/path/verify.py
work/cad/Scripts/python.exe jlc/qa/path/corners.py
work/cad/Scripts/python.exe jlc/qa/fit/audit.py
work/cad/Scripts/python.exe jlc/qa/dfm/audit.py
work/cad/Scripts/python.exe -u jlc/qa/assembly/verify.py
~~~

脚本中有预期失败对照，成功退出表示复现了报告中的现象。若改动参数，先依次运行 design.py、housing.py、test_parts.py 更新零件，再复跑。sheets.py、insert_drawing.py、trial_drawing.py 使用 Windows 微软雅黑、ReportLab 和 Poppler。Fusion 归档通过本机运行中的 Fusion MCP 与 fusion_import.py 另行更新。render.py 从机械件及键帽 STEP 取网格，使用 Blender 离线渲染。渲染颜色和材质为示意。

## 本轮交接

P1.2 最终机械装配散列以 f124b4b9 开头。上盖、底壳、横条、定位板、Fusion 归档、图纸、试件与带帽装配已同步。三路复核及本地补测结果均见上表。首轮实物尚未下单。后续先执行 TRIAL.md，重点记录目标轴的 A/B/C 孔试装、7u 两端回弹、C3 四孔对位和 USB 插入。首件反馈前暂不更改整板轴孔。仓库根目录执行 work/cad/Scripts/python.exe jlc/package_review.py 可校验记录并在 work 生成 TRIAL 和 REVIEW 两个压缩包。归档包供查看，复跑脚本请使用完整仓库。
