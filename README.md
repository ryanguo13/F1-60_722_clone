# F1-60 722 · MX WKL（P1.2）

**简体中文** | [繁體中文](README.zh-TW.md) | [English](README.en.md)

按 **60% WKL ANSI** 复刻的 Geonworks F1-60 722 风格键盘外壳，当前推荐版本为嘉立创打印试装版 **P1.2**。所有直接下单文件已打包在 [`production/`](production/)，数字验证已全部通过，**请先做局部小样试装**再投整机首件。

[一键下单包](production/) · [下单备注与细节](production/README.md) · [首轮试制单](jlc/TRIAL.md) · [全装配验证](jlc/qa/assembly/README.md) · [参考资料索引](ref/README.md)

![F1-60 722 P1.2 装配渲染预览](jlc/out/preview.png)

## 规格速览

| 项目 | 参数 |
| --- | --- |
| 当前版本 | **P1.2**（机械装配 `assembly.step` SHA-256 前八位：`f124b4b9`） |
| 配列与卫星轴 | `60% WKL ANSI`（59 键），PCB 安装式卫星轴，`7u` 柱距 **`114.30 mm`**、`2u` 柱距 **`23.876 mm`** |
| 外形尺寸 | 宽 `295.05 mm` × 深 `125.60 mm`，打字倾角 **`9°`**，前高 `17 mm`（不含脚垫），上盖开窗 `287.25 mm` |
| 主板 / 子板 | `waffling60-DB`（焊接版，406 实体校核） + `ai03 Unified Daughterboard C3` |
| 加工工艺 | 嘉立创 **`MJF PA12`** 3D 打印外壳 + **`1.50 mm`** 激光切割定位板（MX 孔 `14.00×14.00 R0.30`，卫星轴槽 `7.00×17.20 R0.50`） |
| 当前状态 | 数字验证全通过 · **待实物首件试装** |

> **切勿混用旧版**：历史 `R2.1` / `P1.1` 使用了 `133.35 mm` 空格孔位，与本版 `114.30 mm` 7u 键帽不兼容。

---

## P1.2 四步实操指南

### 第 1 步：先下局部小样（[`production/01_trial_first/`](production/01_trial_first/)）

先用低成本右端小样 + 三片试切板验证公差，**不要**一上来打印整机。

1. **嘉立创 3D 打印（`MJF PA12`，各 1 件）**：上传 [`JLC_3DP_trial_MJF_PA12.zip`](production/01_trial_first/upload_zips/JLC_3DP_trial_MJF_PA12.zip)（仅含 3 个 `.stl`），并附 [`TEST_TOP_inserts_A4.pdf`](production/01_trial_first/02_JLC_3DP_insert_drawing/TEST_TOP_inserts_A4.pdf) 给跟单客服——只在上盖 **2 处** Ø3.60×5 盲孔代装嘉立创型号 4（`M3×4×3`）铜螺母；底壳 4 个 Ø1.60 子板预孔**不要**装螺母。
2. **嘉立创激光切板（`1.50 mm`，1∶1 毫米，各 1 片）**：上传 [`JLC_plate_trial_1p50_DXF.zip`](production/01_trial_first/upload_zips/JLC_plate_trial_1p50_DXF.zip)（退格、7u 空格、以及 **A `R0.30` 激光 / B `R0.50` Dalco CNC / C `R0.50+狗骨` CNC** 三孔对比试片）。
3. **可直接复制的跟单备注**：见 [`production/README.md`](production/README.md)。

### 第 2 步：实物试装核验（[`jlc/TRIAL.md`](jlc/TRIAL.md)）

逐项确认以下 5 点，任一项卡滞或干涉即暂停并排查：

1. **热熔螺母**：2 颗 `M3×4×3` 齐平、无裂纹、不松转、不堵牙。
2. **锁壳螺钉**：前 `M3×8`、后 `M3×16` 平底低头（头径 ≈Ø6，高 ≤2.4）均可手动起牙，不顶孔底或脚垫。
3. **C3 子板与 USB**：4 孔对位 `14×12.50 mm`，预孔验证攻牙后用 `M2×4` 与 **≤Ø4 mm 细杆**安装；外模 ≤`14×5.5 mm R2.2` 的 USB 线正反都能插到底。
4. **A/B/C 三孔试片**：目标轴在目标板材和表面处理下轴肩平贴、卡扣回弹、无松晃（走激光优先用 A，走 CNC 对比 B 与 C）。
5. **大键与卫星轴**：实测 `7u` 柱距 `114.30 mm`、槽宽 `7.00 mm` 顺滑不卡；退格键下方卫星轴紧固件含垫片建议 **≤Ø4.5×1.80 mm**（按压两端不碰 C3/JST）。

### 第 3 步：下整机首件（[`production/02_full_P1.2/`](production/02_full_P1.2/)）

局部小样全部通过后再投整套：

1. **嘉立创 3D 打印（`MJF PA12`，各 1 件）**：上传 [`JLC_3DP_full_P1.2_MJF_PA12.zip`](production/02_full_P1.2/upload_zips/JLC_3DP_full_P1.2_MJF_PA12.zip)（仅含 3 个 `.step`，**勿再传 STL 避免重复下单**），并附 [`P1_TOP_inserts.pdf`](production/02_full_P1.2/02_JLC_3DP_insert_drawing/P1_TOP_inserts.pdf) 代装 **6 颗** `M3×4×3` 铜螺母。
2. **嘉立创激光切板（`1.50 mm`，1∶1，1 片）**：上传 [`JLC_plate_full_P1.2_1p50_DXF.zip`](production/02_full_P1.2/upload_zips/JLC_plate_full_P1.2_1p50_DXF.zip)（`P1_MX_WKL_1p50.dxf`）。
3. **切勿下单**：不要上传 `04_reference_DO_NOT_ORDER/` 或任何 `assembly.step` / `F3D`。

### 第 4 步：备料与装机顺序

| 物料 | 数量 / 规格 |
| --- | --- |
| PCB 与子板 | `waffling60-DB` 焊接版 ×1 + `ai03 UDB C3` ×1 + JST 连接线 ×1 |
| 铜螺母 | 嘉立创型号 4：`M3×4×3` ×6（小样 ×2；**勿换** `M3×4×5`） |
| 锁壳螺钉 | 前 `M3×8` ×3、后 `M3×16` ×3（平底低头 ≈Ø6，高 ≤2.4） |
| 子板螺钉 | `M2×4` ×4（头径 ≤Ø3.6，高 ≤1.5） |
| 缓冲压条 | 宽 `1.50 mm`，`111 mm` ×6 + `92 mm` ×2（压后目标 `0.80 mm`） |
| 脚垫与背胶 | 脚垫 `12×10×1.55 mm` 含胶 ×6；后横条背胶目标厚 `0.20 mm` |

**装机顺序**：
1. 清粉去毛刺，检查热熔螺母齐平、窗口干净、C3 孔位与 USB 插拔。
2. 装入 UDB C3 并插好 JST 线，排好余线位置。
3. PCB 安装卫星轴（确认退格低头紧固件与 `7u` ±57.15 mm）→ 试扣轴体确认贴板 → 干装检查触发后再焊接。
4. 贴好 8 条缓冲压条、确认内胆居中且不夹线 → 全部螺钉先手起牙再交叉轻锁 → 逐键测试 59 键回弹 → 最后粘后横条与 6 颗脚垫。

---

## 数字验证汇总

| 验证项 | 结果摘要 | 详细报告 |
| --- | --- | --- |
| 全装配 9 项 + 故障注入 | 18 结构件 + 406 实体主板 + 9 实体 C3 + JST + 59 键帽 + 59 轴（`koktoh` / `kiswitch`，**0 刚体干涉**）+ 4 套 PCB-mount 卫星轴（`3×2u+1×7u`，0 硬干涉），4 项负对照全按预期触发 | [README](jlc/qa/assembly/README.md) · [模型选型](jlc/qa/assembly/MODEL_AUDIT.md) |
| 59 颗实模键帽行程 | 0 / 2 / 4 mm 行程最小对框间隙 `0.974 mm`，连续包络保守下界 `0.907 mm` | [keycaps/README.md](jlc/qa/keycaps/README.md) |
| 轴孔、装入路径与四角 | 311 孔位 + 295 轴脚零穿板；两板法向可落入；287.25 窗宽四角偏心全通过 | [path/README.md](jlc/qa/path/README.md) |
| 装配公差与 DFM | 735 次求交 **0 碰撞**；后壁最薄 `2.05 mm`；底壳厚区 Ø14.25 球 | [fit/README.md](jlc/qa/fit/README.md) · [dfm/README.md](jlc/qa/dfm/README.md) |

---

## 仓库目录导览

| 目录 | 说明 |
| --- | --- |
| [`production/`](production/) | 嘉立创一键下单包（`01_trial_first/`、`02_full_P1.2/`、上传 zip、SHA-256 校验） |
| [`jlc/`](jlc/) | P1.2 生成脚本、输出件、工程图与全部数字 QA（总览见 [`jlc/README.md`](jlc/README.md)） |
| [`rev2/`](rev2/) | 金属版 R2.1 历史归档（**不可**与 P1.2 定位板混装） |
| [`ref/`](ref/) | 第三方参考资料：`dalco/`、`geon/`、`pro60_v5/`、`waffling60/`、`udb_c3.step`（索引见 [`ref/README.md`](ref/README.md)） |
| `tools/` | Fusion 360 MCP 辅助工具 |
| `src/` / `out/` / `docs/` | 早期 v1 历史草稿，仅供参考 |

## 复跑校验命令

在仓库根目录执行（请勿加 `-O`）：

~~~powershell
work/cad/Scripts/python.exe jlc/sync_production.py   # 同步并校验 production/
work/cad/Scripts/python.exe jlc/check.py             # 735 次 B-rep 干涉检查
work/cad/Scripts/python.exe jlc/package_review.py    # 全部记录与 SHA-256 门禁
work/cad/Scripts/python.exe -u jlc/qa/assembly/verify.py  # 完整 9 项全装配复算（约 21 分钟）
~~~

<details>
<summary>历史归档与许可说明</summary>

- **金属版 R2.1**：[README](rev2/README.md) · [A3 工程图](rev2/out/F1-60_R2_A3.pdf) · [Fusion](rev2/out/F1-60_MX_WKL_R2.f3d) · [机械装配](rev2/out/assembly.step)。使用旧 `133.35 mm` 空格孔位，勿与 P1.2 混装。
- **早期 v1 草稿**：[docs/DESIGN.md](docs/DESIGN.md) · [docs/PRODUCTION.md](docs/PRODUCTION.md)。
- **许可与声明**：本仓库原创脚本与文档为 `CC BY-NC-SA 4.0`；个人复刻与 GEONWORKS 无关。第三方参考资料保留各自许可（`ref/dalco/` `CC BY-NC-SA 4.0`、`ref/waffling60/` `CERN-OHL-P v2`、`koktoh/keyswitch_model` `CC BY-NC-SA 4.0` 仅限非商业本地校核、`kiswitch` `MIT / CC-BY-SA-4.0`、Castelo 键帽 `MIT`）。

</details>
