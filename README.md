# F1-60 722 · MX WKL

**嘉立创打印试装版 P1.2**　[一键下单包 production/](production/) · [打印拆件](jlc/out/01_print/) · [专用定位板](jlc/out/02_plate/) · [局部试件](jlc/out/04_trial/) · [Fusion](jlc/out/F1-60_JLC_P1.f3d)

**请停用旧版 7u 定位板和空格试片。** R2.1 和 P1.1 使用了主板上另一组 133.35 mm 孔，与本次核验的 114.30 mm 柱距 7u 键帽不兼容。P1.2 已修正打印版。金属版原文件保留，不能直接换用打印版定位板。请先试切，勿混用两版图纸与五金。

[打印版监控与验收表](jlc/README.md) · [59 键校核 STEP 压缩包](jlc/qa/keycaps/P1_2_with_caps.zip) · [三页装配图](jlc/out/03_drawings/P1_assembly_A3.pdf) · [试制单](jlc/TRIAL.md)

**只建议先做小样。** 两款 `5.00 mm` 权威 MX 轴体与 3 套独立 PCB 安装式卫星轴（2u / 7u）已通过 P1.2 当前整板零刚体干涉核验，见[全装配验证](jlc/qa/assembly/README.md)与[模型选型及 Dalco 对比](jlc/qa/assembly/MODEL_AUDIT.md)；仍需以实际轴体、卫星轴和板材试切确认公差与手感。当前上盖开窗 287.25，试制前请核对文件版本。

![打印版，按校核用的 59 颗实际 STEP 键帽渲染](jlc/out/preview.png)

## 金属版 R2.1 历史归档

[工程图 PDF](rev2/out/F1-60_R2_A3.pdf) · [Fusion 归档](rev2/out/F1-60_MX_WKL_R2.f3d) · [机械装配 STEP](rev2/out/assembly.step) · [爆炸图](rev2/out/exploded.png)

按 [GEONWORKS 的 EC 设计直播](https://www.youtube.com/watch?v=9K9gfXPvzw8&t=3879s) 与后续原型还原外形，内胆采用 MX、7u WKL 和 waffling60-DB。图中键帽和轴体用于展示。**尚未实体试装**，建议先看 [备料、试切与复建说明](rev2/README.md) 和 [1∶1 小样](rev2/out/coupons/)。

![银色外壳、青绿键帽与后壁和底面的三视角预览](rev2/out/preview.png)

壳宽 295.05 mm，斜面深 120 mm，倾角 9°，前缘理论金属高度 17 mm。[尺寸来源](rev2/video_notes.md) 区分了原视频标注、按比例估计及本版选值。机械装配含 19 个组件。需要查看电路板位置时，另下载 [含两块板的校核模型](rev2/out/fit_reference.zip)。

本版通过数字校核，包括 75 个 PCB 孔位、68 条 DXF 闭环、7 个全尺寸封闭 STL，以及包含螺钉、焊脚、键帽和线束样规的 1,377 次布尔求交。退格卫星轴下方按 Ø4.5 × 2.0 mm 校核，与 C3 组件最小静态间隙为 0.659 mm。实际公差、行程和线材仍需试装。

## 版本与来源

新版文件集中在 [rev2](rev2/)。仓库根目录的 src、out 和 docs 是旧版资料，不能与 R2.1 零件混装。个人复刻与 GEONWORKS 无关联。PCB 几何来自仓库已有 [4pplet/waffling60](https://github.com/4pplet/waffling60) 与 [UDB C3](ref/udb_c3.step)，第三方文件保留各自许可。

<details>
<summary>展开历史版本说明，仅供参考</summary>

## 旧版 F1-60 722 Clone

以 [Geonworks F1-8X 722](https://geon.works/products/launcher60-keyboard-case) /
[Launcher 60](https://geon.works/products/launcher60-keyboard-case) 的外形为目标，
配列改成 **60% WKL ANSI** 的 3D 打印键盘外壳复刻。

对照视频：[F1-60 722 HHKB FINAL PROTOTYPE](https://www.youtube.com/watch?v=NqCcKtChTF0)
（视频是 HHKB；本仓库画 WKL）。

- **外壳**：底壳 + 上盖，7.22° 楔形，R3 圆角。不做 Geon 铭牌
- **定位板**：WKL ANSI，1.5 mm，左右桨式托台（前后留空）
- **PCB**：waffling60-DB / 任意 GH60 + ai03 Unified Daughterboard C
- **螺钉**：4 × M3 热熔螺母（嘉立创 `M3*4*3`），前唇 2 + 后沿 2，不进侧壁
- **横条**：后沿摩擦条，无 logo

尺寸推导、分型、热熔取舍都在 [docs/DESIGN.md](docs/DESIGN.md)。
打印与装配在 [docs/PRODUCTION.md](docs/PRODUCTION.md)。

当前外形 **299.20 × 129.20 mm**（宽对齐 F2-60；深比 F2-60 的 117 加长，
好把 14×14 热熔垫完全让开定位板）。侧壁 3 mm，前后壁 16 mm。

## 目录

| 路径 | 说明 |
| --- | --- |
| `src/f1_60_722.py` | 布局与参数 |
| `src/build_top.py` / `build_bottom.py` / `build_plate.py` / `build_bar.py` | Fusion 建模脚本 |
| `src/fusion_lib.py` | XY / YZ 草图、楔形切 |
| `tools/cloud.py` | 把脚本送进本机 Fusion MCP |
| `production/` | 嘉立创一键下单包（`01_trial_first/` 首单小样、`02_full_P1.2/` 整机首件、上传 zip、SHA256 校验） |
| `ref/` | 第三方参考资料索引（详见 [ref/README.md](ref/README.md)）：`dalco/`、`geon/`、`pro60_v5/`、`waffling60/`、`udb_c3.step` |
| `out/` | 导出的 STEP / STL |

## 许可与出处

- 脚本与本仓库原创内容：CC BY-NC-SA 4.0
- `ref/dalco/` 来自 Hand Engineering 959 Mini，**CC BY-NC-SA 4.0**
- `ref/waffling60/` 来自 [4pplet/waffling60](https://github.com/4pplet/waffling60)
- 本复刻与 Geonworks 无关，仅供个人自用。

</details>
