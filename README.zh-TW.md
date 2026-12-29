# F1-60 722 · MX WKL（P1.2）

[简体中文](README.md) | **繁體中文** | [English](README.en.md)

依 **60% WKL ANSI** 配列製作的 Geonworks F1-60 722 風格鍵盤外殼，目前推薦版本為嘉立創列印試裝版 **P1.2**。所有可直接下單的檔案已整理於 [`production/`](production/)，數位驗證已全數通過，**請先製作局部小樣試裝**後再投整機首件。

[一鍵下單包](production/) · [下單備註與細節](production/README.md) · [首輪試製單](jlc/TRIAL.md) · [全裝配驗證](jlc/qa/assembly/README.md) · [參考資料索引](ref/README.md)

![F1-60 722 P1.2 裝配渲染預覽](jlc/out/preview.png)

## 規格速覽

| 項目 | 參數 |
| --- | --- |
| 目前版本 | **P1.2**（機械裝配 `assembly.step` SHA-256 前八碼：`f124b4b9`） |
| 配列與衛星軸 | `60% WKL ANSI`（59 鍵），PCB 安裝式衛星軸，`7u` 柱距 **`114.30 mm`**、`2u` 柱距 **`23.876 mm`** |
| 外形尺寸 | 寬 `295.05 mm` × 深 `125.60 mm`，打字傾角 **`9°`**，前高 `17 mm`（不含腳貼），上蓋開窗 `287.25 mm` |
| 主板 / 子板 | `waffling60-DB`（焊接版，406 實體校核） + `ai03 Unified Daughterboard C3` |
| 加工工藝 | 嘉立創 **`MJF PA12`** 3D 列印外殼 + **`1.50 mm`** 雷射切割定位板（MX 孔 `14.00×14.00 R0.30`，衛星軸槽 `7.00×17.20 R0.50`） |
| 目前狀態 | 數位驗證全通過 · **待實體首件試裝** |

> **切勿混用舊版**：歷史 `R2.1` / `P1.1` 使用了 `133.35 mm` 空白鍵孔位，與本版 `114.30 mm` 7u 鍵帽不相容。

---

## P1.2 四步實作指南

### 第 1 步：先下局部小樣（[`production/01_trial_first/`](production/01_trial_first/)）

先以低成本右端小樣 + 三片試切板確認公差，**不要**一開始就列印整機。

1. **嘉立創 3D 列印（`MJF PA12`，各 1 件）**：上傳 [`JLC_3DP_trial_MJF_PA12.zip`](production/01_trial_first/upload_zips/JLC_3DP_trial_MJF_PA12.zip)（僅含 3 個 `.stl`），並附 [`TEST_TOP_inserts_A4.pdf`](production/01_trial_first/02_JLC_3DP_insert_drawing/TEST_TOP_inserts_A4.pdf) 給跟單客服——僅在上蓋 **2 處** Ø3.60×5 盲孔代裝嘉立創型號 4（`M3×4×3`）熱熔銅螺母；底殼 4 個 Ø1.60 子板預孔**請勿**植螺母。
2. **嘉立創雷射切板（`1.50 mm`，1∶1 公釐，各 1 片）**：上傳 [`JLC_plate_trial_1p50_DXF.zip`](production/01_trial_first/upload_zips/JLC_plate_trial_1p50_DXF.zip)（退格、7u 空白鍵，以及 **A `R0.30` 雷射 / B `R0.50` Dalco CNC / C `R0.50+狗骨` CNC** 三孔對比試片）。
3. **可直接複製的跟單備註**：見 [`production/README.md`](production/README.md)。

### 第 2 步：實體試裝核驗（[`jlc/TRIAL.md`](jlc/TRIAL.md)）

逐項確認以下 5 點，任一項卡滯或干涉即暫停並排查：

1. **熱熔螺母**：2 顆 `M3×4×3` 齊平、無裂紋、不鬆轉、不堵牙。
2. **鎖殼螺絲**：前 `M3×8`、後 `M3×16` 平底低頭（頭徑 ≈Ø6，高 ≤2.4）皆可手動起牙，不頂孔底或腳貼。
3. **C3 子板與 USB**：4 孔對位 `14×12.50 mm`，預孔驗證攻牙後以 `M2×4` 與 **≤Ø4 mm 細桿**安裝；外模 ≤`14×5.5 mm R2.2` 的 USB 線正反皆能插到底。
4. **A/B/C 三孔試片**：目標軸體在目標板材與表面處理下軸肩平貼、卡扣回彈、無鬆晃（雷射優先用 A，CNC 比較 B 與 C）。
5. **大鍵與衛星軸**：實測 `7u` 柱距 `114.30 mm`、槽寬 `7.00 mm` 順暢不卡；退格鍵下方衛星軸緊固件含墊片建議 **≤Ø4.5×1.80 mm**（按壓兩端不碰 C3/JST）。

### 第 3 步：下整機首件（[`production/02_full_P1.2/`](production/02_full_P1.2/)）

局部小樣全部通過後再投整套：

1. **嘉立創 3D 列印（`MJF PA12`，各 1 件）**：上傳 [`JLC_3DP_full_P1.2_MJF_PA12.zip`](production/02_full_P1.2/upload_zips/JLC_3DP_full_P1.2_MJF_PA12.zip)（僅含 3 個 `.step`，**勿再傳 STL 避免重複下單**），並附 [`P1_TOP_inserts.pdf`](production/02_full_P1.2/02_JLC_3DP_insert_drawing/P1_TOP_inserts.pdf) 代裝 **6 顆** `M3×4×3` 銅螺母。
2. **嘉立創雷射切板（`1.50 mm`，1∶1，1 片）**：上傳 [`JLC_plate_full_P1.2_1p50_DXF.zip`](production/02_full_P1.2/upload_zips/JLC_plate_full_P1.2_1p50_DXF.zip)（`P1_MX_WKL_1p50.dxf`）。
3. **切勿下單**：不要上傳 `04_reference_DO_NOT_ORDER/` 或任何 `assembly.step` / `F3D`。

### 第 4 步：備料與組裝順序

| 物料 | 數量 / 規格 |
| --- | --- |
| PCB 與子板 | `waffling60-DB` 焊接版 ×1 + `ai03 UDB C3` ×1 + JST 連接線 ×1 |
| 銅螺母 | 嘉立創型號 4：`M3×4×3` ×6（小樣 ×2；**勿換** `M3×4×5`） |
| 鎖殼螺絲 | 前 `M3×8` ×3、後 `M3×16` ×3（平底低頭 ≈Ø6，高 ≤2.4） |
| 子板螺絲 | `M2×4` ×4（頭徑 ≤Ø3.6，高 ≤1.5） |
| 緩衝壓條 | 寬 `1.50 mm`，`111 mm` ×6 + `92 mm` ×2（壓後目標 `0.80 mm`） |
| 腳貼與背膠 | 腳貼 `12×10×1.55 mm` 含膠 ×6；後橫條背膠目標厚 `0.20 mm` |

**組裝順序**：
1. 清粉去毛邊，檢查熱熔螺母齊平、窗口乾淨、C3 孔位與 USB 插拔。
2. 裝入 UDB C3 並接好 JST 線，理好餘線位置。
3. PCB 安裝衛星軸（確認退格低頭緊固件與 `7u` ±57.15 mm）→ 試扣軸體確認貼板 → 乾裝確認觸發後再焊接。
4. 貼妥 8 條緩衝壓條、確認內膽置中且不夾線 → 所有螺絲先手起牙再交叉輕鎖 → 逐鍵測試 59 鍵回彈 → 最後黏貼後橫條與 6 顆腳貼。

---

## 數位驗證彙整

| 驗證項 | 結果摘要 | 詳細報告 |
| --- | --- | --- |
| 全裝配 9 項 + 故障注入 | 18 結構件 + 406 實體主板 + 9 實體 C3 + JST + 59 鍵帽 + 59 軸（`koktoh` / `kiswitch`，**0 剛體干涉**）+ 4 組 PCB-mount 衛星軸（`3×2u+1×7u`，0 硬干涉），4 項負對照全依預期觸發 | [README](jlc/qa/assembly/README.md) · [模型選型](jlc/qa/assembly/MODEL_AUDIT.md) |
| 59 顆實模鍵帽行程 | 0 / 2 / 4 mm 行程最小對框間隙 `0.974 mm`，連續包絡保守下界 `0.907 mm` | [keycaps/README.md](jlc/qa/keycaps/README.md) |
| 軸孔、裝入路徑與四角 | 311 孔位 + 295 軸腳零穿板；兩板法向可落入；287.25 窗寬四角偏心全通過 | [path/README.md](jlc/qa/path/README.md) |
| 裝配公差與 DFM | 735 次求交 **0 碰撞**；後壁最薄 `2.05 mm`；底殼厚區 Ø14.25 球 | [fit/README.md](jlc/qa/fit/README.md) · [dfm/README.md](jlc/qa/dfm/README.md) |

---

## 倉庫目錄導覽

| 目錄 | 說明 |
| --- | --- |
| [`production/`](production/) | 嘉立創一鍵下單包（`01_trial_first/`、`02_full_P1.2/`、上傳 zip、SHA-256 校驗） |
| [`jlc/`](jlc/) | P1.2 生成腳本、輸出件、工程圖與全部數位 QA（總覽見 [`jlc/README.md`](jlc/README.md)） |
| [`rev2/`](rev2/) | 金屬版 R2.1 歷史歸檔（**不可**與 P1.2 定位板混裝） |
| [`ref/`](ref/) | 第三方參考資料：`dalco/`、`geon/`、`pro60_v5/`、`waffling60/`、`udb_c3.step`（索引見 [`ref/README.md`](ref/README.md)） |
| `tools/` | Fusion 360 MCP 輔助工具 |
| `src/` / `out/` / `docs/` | 早期 v1 歷史草稿，僅供參考 |

## 重跑校驗指令

於倉庫根目錄執行（請勿加 `-O`）：

~~~powershell
work/cad/Scripts/python.exe jlc/sync_production.py   # 同步並校驗 production/
work/cad/Scripts/python.exe jlc/check.py             # 735 次 B-rep 干涉檢查
work/cad/Scripts/python.exe jlc/package_review.py    # 全部紀錄與 SHA-256 門禁
work/cad/Scripts/python.exe -u jlc/qa/assembly/verify.py  # 完整 9 項全裝配重算（約 21 分鐘）
~~~

<details>
<summary>歷史歸檔與授權說明</summary>

- **金屬版 R2.1**：[README](rev2/README.md) · [A3 工程圖](rev2/out/F1-60_R2_A3.pdf) · [Fusion](rev2/out/F1-60_MX_WKL_R2.f3d) · [機械裝配](rev2/out/assembly.step)。使用舊 `133.35 mm` 空白鍵孔位，勿與 P1.2 混裝。
- **早期 v1 草稿**：[docs/DESIGN.md](docs/DESIGN.md) · [docs/PRODUCTION.md](docs/PRODUCTION.md)。
- **授權與聲明**：本倉庫原創腳本與文件採 `CC BY-NC-SA 4.0`；個人復刻與 GEONWORKS 無關。第三方參考資料保留各自授權（`ref/dalco/` `CC BY-NC-SA 4.0`、`ref/waffling60/` `CERN-OHL-P v2`、`koktoh/keyswitch_model` `CC BY-NC-SA 4.0` 僅限非商業本地校核、`kiswitch` `MIT / CC-BY-SA-4.0`、Castelo 鍵帽 `MIT`）。

</details>
