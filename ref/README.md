# 参考资料索引 · `ref/`

本目录集中存放 F1-60 722 复刻项目使用的所有第三方参考 CAD、PCB 工程与外形资料。第三方文件保留各自原始许可。

| 路径 | 内容与用途 | 来源 / 许可说明 |
| --- | --- | --- |
| [`dalco/`](dalco/) | Hand Engineering **Dalco 959 Mini** 完整 STEP、工程图 PDF、图片与说明（定位板 `14.00 R0.50` / 卫星轴槽 `6.75×14.00 R0.50` 参考） | [dalco-959-mini](https://github.com/lewisflude/dalco-959-mini)，CC BY-NC-SA 4.0（见 `dalco/LICENSE.md`） |
| [`geon/`](geon/) | Geonworks 同系列渲染/结构参考：`F1-8X_722_RENDER.stp`（外观壳）、`F2-60_RENDER.stp` & `FROG_MINI_RENDER.stp`（含 `1.50 mm` 定位板与 PCB 实体），以及尺寸截图 PNG | Geonworks 公开资料，仅供个人学习与外形/结构对比 |
| [`pro60_v5/`](pro60_v5/) | **Pro60 v5** 社区 60% 键盘外壳与 YDKB 扩孔定位板参考（`.STEP`、`.DWG`、`README.docx`） | 原始作者归档资料 |
| [`waffling60/`](waffling60/) | **waffling60-DB**（焊接子板版，`406` 实体 STEP + Gerber/钻孔 + 装配图）及热插拔变体 `waffling60-MXHS-ANSI.step` | [4pplet/waffling60](https://github.com/4pplet/waffling60)，CERN-OHL-P v2 |
| [`udb_c3.step`](udb_c3.step) | **ai03 Unified Daughterboard C3** 3D 模型（`9` 实体） | ai03 Unified Daughterboard 开源项目 |
| `img/` | 本地网页截图与参考图缓存（不入 Git） | 本地保留，见 `.gitignore` |

> **脚本路径提示**：`rev2/` 与 `jlc/` 的验证脚本直接引用 `ref/waffling60/`、`ref/udb_c3.step`、`ref/dalco/` 及 `ref/geon/`，请勿重命名这些目录或文件。
