# 嘉立创一键下单包 · F1-60 722 MX WKL（P1.2）

本目录由 `jlc/sync_production.py` 从已通过校验的 `jlc/out/` 与 `jlc/qa/path/TEST_MX_ABC.dxf` **按字节同步生成**，所有文件均与 `jlc/qa/dfm/results.json` 及 [SHA256SUMS.txt](SHA256SUMS.txt) 锁定一致。

- **当前版本**：P1.2（机械装配 `assembly.step` SHA-256 前八位：`f124b4b9`；上盖开窗 `287.25 mm`；7u 空格柱距 `114.30 mm`；定位板 `1.50 mm`）。
- **下单原则**：**先下 `01_trial_first/`（右端小样 + 三片试切板）**，确认实际轴扣、卫星轴、USB 插头、C3 孔位与热熔螺母合格后，再下 `02_full_P1.2/` 整机首件。

---

## 一、首单局部试装：`01_trial_first/`（推荐先下）

| 嘉立创入口 | 直接上传目录 / 压缩包 | 包含文件（每件 ×1） | 工艺要求 |
| --- | --- | --- | --- |
| 3D 打印（`jlc-3dp.cn`） | [`01_JLC_3DP_MJF_PA12/`](01_trial_first/01_JLC_3DP_MJF_PA12/) 或 [`JLC_3DP_trial_MJF_PA12.zip`](01_trial_first/upload_zips/JLC_3DP_trial_MJF_PA12.zip) | `TEST_TOP_2xM3_MJF_PA12.stl`、`TEST_BOTTOM_MJF_PA12.stl`、`TEST_HANDLE_MJF_PA12.stl`（**仅 STL，无图纸/装配体**） | **MJF PA12**，原色或染黑，清粉交付；配合面、孔壁、USB 槽、粘接面不喷漆 |
| 附给跟单客服 | [`TEST_TOP_inserts_A4.pdf`](01_trial_first/02_JLC_3DP_insert_drawing/TEST_TOP_inserts_A4.pdf) | 右端上盖 **2 颗** 热熔铜螺母位置图 | 切勿误用整件 6 孔图 |
| 激光切板 / CNC 试切 | [`03_JLC_plate_1p50_DXF/`](01_trial_first/03_JLC_plate_1p50_DXF/) 或 [`JLC_plate_trial_1p50_DXF.zip`](01_trial_first/upload_zips/JLC_plate_trial_1p50_DXF.zip) | `TEST_backspace_1p50.dxf`、`TEST_space_7u_1p50.dxf`、`TEST_MX_ABC_1p50.dxf` | 1∶1 毫米，**成品厚 `1.50 mm`**，割缝补偿一次，与整板同材质同表面处理 |

### 可直接复制给嘉立创 3D 打印跟单的备注（首单小样）

> TEST_TOP_2xM3_MJF_PA12.stl ×1，单位 mm，MJF PA12，代装热熔铜螺母嘉立创型号 4（M3×4×3）共 **2 颗**。按随附 TEST_TOP_inserts_A4.pdf 从孔口面 Z=8.90 朝 −Z 压入齐平（盲孔 Ø3.60 深 5.00，两孔坐标 X=36.50、Y=±55.45，中心距 110.90，距左侧平直裁切面 36.50），不钻通、不溢胶、无裂纹。TEST_BOTTOM_MJF_PA12.stl 上四个 Ø1.60 深 4.50 为子板预孔，**请勿植入铜螺母或擅自扩孔**，清粉后交付即可。所有孔壁、USB 槽、配合面与横条粘接面不喷漆。

---

## 二、整机首件：`02_full_P1.2/`（局部试装通过后再下）

| 嘉立创入口 | 直接上传目录 / 压缩包 | 包含文件（每件 ×1） | 工艺要求 |
| --- | --- | --- | --- |
| 3D 打印（`jlc-3dp.cn`） | [`01_JLC_3DP_MJF_PA12/`](02_full_P1.2/01_JLC_3DP_MJF_PA12/) 或 [`JLC_3DP_full_P1.2_MJF_PA12.zip`](02_full_P1.2/upload_zips/JLC_3DP_full_P1.2_MJF_PA12.zip) | `P1_TOP_6xM3_MJF_PA12.step`、`P1_BOTTOM_MJF_PA12.step`、`P1_TRIM_MJF_PA12.step`（**仅 STEP，避免与 STL 重复投单**） | **MJF PA12**，原色或染黑，清粉交付；请厂商评估长横条（约 37∶1）防翘曲与底壳厚区（可容 Ø14.25 球）散热 |
| 附给跟单客服 | [`P1_TOP_inserts.pdf`](02_full_P1.2/02_JLC_3DP_insert_drawing/P1_TOP_inserts.pdf) / [`.png`](02_full_P1.2/02_JLC_3DP_insert_drawing/P1_TOP_inserts.png) | 整件上盖 **6 颗** 热熔铜螺母位置图 | 下单前确认该批 PA12 支持代装型号 4（M3×4×3） |
| 激光切板 | [`P1_MX_WKL_1p50.dxf`](02_full_P1.2/03_JLC_plate_1p50_DXF/P1_MX_WKL_1p50.dxf) 或 [`JLC_plate_full_P1.2_1p50_DXF.zip`](02_full_P1.2/upload_zips/JLC_plate_full_P1.2_1p50_DXF.zip) | `P1_MX_WKL_1p50.dxf`（1 片，68 闭环） | 1∶1 毫米，**成品厚 `1.50 mm`**，割缝补偿一次，去毛刺 |
| **切勿下单** | [`04_reference_DO_NOT_ORDER/`](02_full_P1.2/04_reference_DO_NOT_ORDER/) | `P1_assembly_A3.pdf`（三页装配图，仅供查阅） | 不要上传到报价页 |

### 可直接复制给嘉立创 3D 打印跟单的备注（整机首件）

> P1_TOP_6xM3_MJF_PA12.step ×1，单位 mm，MJF PA12，代装热熔铜螺母嘉立创型号 4（M3×4×3）共 **6 颗**。按随附 P1_TOP_inserts.pdf 压入 6 处 Ø3.60 深 5.00 盲孔并保持端面齐平（孔位 X = −131.5 / 0 / +131.5，Y = ±55.45，不钻通）。P1_BOTTOM_MJF_PA12.step 上四个 Ø1.60 深 4.50 为子板预孔，**请勿植入铜螺母或擅自扩孔**。P1_TRIM_MJF_PA12.step 长宽比约 37∶1，请做好摆放防翘曲与清粉保护。所有孔壁、USB 槽、压条座与横条粘接面不喷漆。

---

## 三、切板工艺说明（激光 vs CNC）

- 当前整板 `P1_MX_WKL_1p50.dxf` 轴孔为 **`14.00 × 14.00 mm、R0.30 mm`**（符合 CHERRY MX 手册上限，两款 `5.00 mm` 权威轴模零刚体干涉），**优先推荐激光切割**。
- 若改用 **CNC 铣削**（`R0.30` 需 `≤Ø0.60 mm` 微铣刀，成本高且易断），请先在首单 `TEST_MX_ABC_1p50.dxf` 上实测三孔（缺口朝左，从左到右）：
  - **A**：`14.00 × 14.00 R0.30`（当前整板 / 激光）
  - **B**：`14.00 × 14.00 R0.50`（Dalco 959 Mini / Ø1.0 mm CNC）
  - **C**：`14.00 × 14.00 R0.50` + `R0.50` 角部狗骨让位（Ø1.0 mm CNC 锐角清角）
- 卫星轴槽为 **`7.00 × 17.20 mm、R0.50 mm`**，试切件最小窄边 `1.25 mm`、窄桥 `1.438 mm`；请同时确认实物卫星轴壳体（如 `koktoh` 宽 `7.00 mm`）无过盈卡滞。

---

## 四、配套五金与辅料清单（整机 1 套）

| 物料 | 规格与数量 | 关键备注 |
| --- | --- | --- |
| 热熔铜螺母 | 嘉立创型号 4：`M3 × 4 × 3` ×**6**（右端试件 ×2） | **不要**换成 `M3×4×5`（孔深仅 5.00 mm） |
| 前排锁壳螺钉 | `M3 × 8` 平底低头（头径 ≈Ø6，高 ≤2.4）×**3** | 手起牙，交叉轻锁 |
| 后排锁壳螺钉 | `M3 × 16` 平底低头（头径 ≈Ø6，高 ≤2.4）×**3** | 手起牙，交叉轻锁 |
| 子板固定螺钉 | `M2 × 4`（头径 ≤Ø3.6，高 ≤1.5）×**4** | 须先在试件 Ø1.60 预孔验证制牙，用 **≤Ø4 mm 细杆** |
| 退格卫星轴紧固件 | 推荐含垫片总高 **≤1.80 mm**、直径 **≤Ø4.50 mm** | `koktoh` screw-in 实模突出 `2.067 mm` 对 C3 仅余 `0.665 mm` |
| 缓冲压条 | 宽 `1.50 mm`，`111 mm` 长 ×6、`92 mm` 长 ×2（模型压后 `0.80 mm`） | 实测止口间距 H 和板厚 T 后按 15%–25% 压缩率选自由厚 |
| 脚垫 | `12 × 10 × 1.55 mm`（含胶）×**6** | 锁壳完成后最后粘贴 |
| 后横条背胶 | 目标厚 `0.20 mm` | 先干装居中确认圆角与翘曲，再粘接 |
| USB 线材 | 优先试外模宽 `≤14`、高 `≤5.5`、`R2.2` 以内 | 需正反完全插入并复查 JST 线束不夹 |

---

## 五、同步与校验

在仓库根目录执行（请勿加 `-O`）：

~~~powershell
work/cad/Scripts/python.exe jlc/sync_production.py
~~~

详细数字验证报告见 [jlc/README.md](../jlc/README.md)、[jlc/TRIAL.md](../jlc/TRIAL.md) 与 [jlc/qa/assembly/README.md](../jlc/qa/assembly/README.md)。
