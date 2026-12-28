# P1.2 · 59 键 Cherry 高度实模校核

[带键帽的装配 STEP 压缩包](P1_2_with_caps.zip) 含 18 个机械件及 59 个独立键帽，按桌面姿态放置。已将压缩包解压回读，核对 77 个实体有效性、机械件体积及重心、59 个主轴和 8 个卫星轴插座位置。这个校核装配不含轴体、卫星轴本体、钢丝和 PCB，不能作为整件打印文件。

**旧定位板的 7u 孔位不适用。** 对照 [CHERRY MX Series 第 10-4 页，PDF 第 3 页](https://media.digikey.com/PDF/Data%20Sheets/Cherry%20PDFs/MX%20Series.pdf#page=3) 的 Leveling Mechanism Kits 表，7u 柱距为 4.5 in，即 114.30 mm。所用 7u 凸面模型的两侧插座也在 X = ±57.15。旧 P1.1 和 R2.1 采用 ±66.675，每边偏 9.525。主板存在多组备选孔，检查主板孔位无法独立发现此问题。P1.2 只改打印版配套图档，勿与旧板混装。退格、回车、左 Shift 的柱距均为 23.876，符合表中 0.94 in。

## 模型与基准

- 来自 [Santiago Castelo 的 Cherry MX Keycaps](https://github.com/endeavoursc/cherry-mx-keycaps/tree/3b94e3c7f8ed465917c1975ae0802d8965d5066b)，[原始 STEP](https://github.com/endeavoursc/cherry-mx-keycaps/blob/3b94e3c7f8ed465917c1975ae0802d8965d5066b/Cherry%20Keycaps%20Full.stp)，[MIT 许可](LICENSE-Castelo.txt)。在 67 个源实体里选用 12 种，逐排为 R1、R2、R3、R4、R4，空格用 Convex_7u。保留曲面、内肋、插座及原尺寸。以 Ø5.5 柱脚环面中心定位，并验证十字孔入口与环面同心偏差小于 0.002。该模型由社区作者发布，未取得 CHERRY、GMK 或实际供货商对键帽模具的认证。
- 以键阵中心为 XY 原点，正 Y 向数字行，Z 沿轴向。定位板顶 Z = −6.60，PCB 顶 Z = −11.60。按上引 CHERRY 图中圆柱型裙边至 PCB 的 0.430 in 估算静止裙边 Z = −0.678。按 [CHERRY MX2A Red 官方规格](https://www.cherry.de/en-us/product/mx2a-red) 的 4 mm 总行程，触底 Z = −4.678。实物插深、轴座高度及型号变化时须重测该基准。
- 归档源文件 SHA-256 为 `614f1b1a8cda2d83b25c15b84aa3a8953b134e6a50b341c4e1f727d8c57a2b1c`。源模型的文件名及 STEP 内部标记不作为厂商背书。

## 数字装配结果

单位为 mm，体积为 mm³。表中读数四舍五入。

| 检验 | 结果 | 可追溯记录 |
| --- | --- | --- |
| 4 个带卫星轴的大键 | P1.2 八个柱脚轴线均与设计坐标重合，旧版空格两侧失配 | [stems.csv](stems.csv) |
| 每键与完整上盖，包括 WKL 挡块 | 静止、压下 2、压下 4 共 177 次实体曲面距离。最小依次为 0.979、0.974、0.974，位于退格 | [travel.csv](travel.csv) |
| 全行程连续覆盖 | 对上盖的保守间隙下界 0.907，控制键为退格。裙边至定位板顶面最小 1.922 | [travel.csv](travel.csv) |
| 全部 1,711 对键帽 | 任意两个键各自在 0–4 内独立运动，键间保守下界 0.943 | [pairs.csv](pairs.csv) |
| 12 对代表性相邻键 | 从已交付 STEP 回读曲面，在同高、仅 A 触底、仅 B 触底三态复测，36 组最小 0.950，含 7u、Shift、回车、退格及两处挡块的邻键 | [contact.csv](contact.csv) |
| 额外装配误差情景 | 各键独立发生半径 ≤0.20 的 XY 偏移及绕自身 Z 轴 ≤0.20° 的偏转，对框和键间下界分别为 0.542、0.259 | [travel.csv](travel.csv)、[pairs.csv](pairs.csv) |
| 故障注入 | Ø5.5 通行样规置于两侧空格柱轴线，旧版每侧与定位板重合 35.637，新版均为 0。空格触底强制绕 Z 转到 ±1° 时，与前框各重合约 0.135，0° 和 +0.20° 时为 0 | [controls.csv](controls.csv) |

静态和离散行程测量以 OCCT 计算实体边界间最近距离。对上盖逐面按外包框距离排序，只排除不可能更近的面。对已经证明 XY 分离的相邻键直接测闭合外壳曲面，避开对薄壁实体内外判定的依赖。

连续行程用第二种方法交叉检查。对每个真实 STEP 提取全实体极值，向下扩展 4，算该包络到上盖实体的距离。键与键取两者 XY 投影外包矩形的距离，对任意相对行程均成立。包络大于等于实物轮廓，因此正的距离下界可排除刚性平移中的相撞。误差情景再对每个键扣除 `0.20 + 2r sin(0.20°/2)`，r 取插座中心到 XY 外包矩形最远角点的半径。键间需同时扣除两个键的偏移。上述偏移是人为设定的敏感性测试，并非打印厂工差承诺。±1° 是故意引入的错位，用于验证能检出撞框。

另见[四角缩差组合试验和开源轴体检查](../path/README.md)，按修订后 287.25 窗宽复测。

**首件仍需试装。** 先用实际 7u 键帽量两侧插座中心距，并检查翘曲。安装卫星轴、钢丝及轴体后，空格在中点和两端分别按到底，观察前框蹭痕、卡滞和回弹。重复检查两侧 Ctrl、Alt、Shift、退格、回车及 WKL 挡块邻键。用实测的帽裙最低位置及前框偏差替换假设。未覆盖打印翘曲、内胆整体偏移叠加、偏压倾斜、十字紧配、轴盖与帽内肋、卫星轴外壳或钢丝的运动，不能据此放行生产。

## 复跑

在仓库根目录使用 Python 3.12、CadQuery 2.8 和 OCCT 7.9。首轮下载到 `work/keys/library.stp` 并核对哈希。离线复跑可预先提供同一文件。保留 Python 断言，任一失败均需排查。

```powershell
work/cad/Scripts/python.exe -B jlc/qa/keycaps/fit.py
work/cad/Scripts/python.exe -B jlc/qa/keycaps/travel.py
work/cad/Scripts/python.exe -B jlc/qa/keycaps/reopen.py
work/cad/Scripts/python.exe -B jlc/qa/keycaps/controls.py
```
