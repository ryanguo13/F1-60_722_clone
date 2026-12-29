"""Synchronize the one-click JLC upload directory (`production/`) from verified P1.2 outputs.

Run from repo root without -O so all assertions stay active:
    work/cad/Scripts/python.exe jlc/sync_production.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import zipfile

if not __debug__:
    raise RuntimeError("Run without -O so SHA-256 and layout assertions remain active.")

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
OUT = HERE / "out"
DFM_JSON = HERE / "qa" / "dfm" / "results.json"
PROD = REPO / "production"

GITATTRIBUTES_TEXT = """*.step -text
*.dxf -text
*.stl -text
*.f3d -text
*.pdf -text
*.zip -text
*.png -text
*.txt text eol=lf
*.md text eol=lf
"""

# (dest_relpath_under_production, source_path, dfm_key_under_jlc_out_or_None)
FILE_MAP: list[tuple[str, Path, str | None]] = [
    # 01_trial_first — 3D Printing (MJF PA12, STL ONLY, 1 each)
    ("01_trial_first/01_JLC_3DP_MJF_PA12/TEST_TOP_2xM3_MJF_PA12.stl", OUT / "04_trial/TEST_TOP.stl", "04_trial/TEST_TOP.stl"),
    ("01_trial_first/01_JLC_3DP_MJF_PA12/TEST_BOTTOM_MJF_PA12.stl", OUT / "04_trial/TEST_BOTTOM.stl", "04_trial/TEST_BOTTOM.stl"),
    ("01_trial_first/01_JLC_3DP_MJF_PA12/TEST_HANDLE_MJF_PA12.stl", OUT / "04_trial/TEST_HANDLE.stl", "04_trial/TEST_HANDLE.stl"),
    # 01_trial_first — Insert Drawing (for JLC operator)
    ("01_trial_first/02_JLC_3DP_insert_drawing/TEST_TOP_inserts_A4.pdf", OUT / "03_drawings/TEST_TOP_inserts_A4.pdf", None),
    # 01_trial_first — Laser Plate Cutting (1.50 mm, 1:1 DXF, 1 each)
    ("01_trial_first/03_JLC_plate_1p50_DXF/TEST_backspace_1p50.dxf", OUT / "04_trial/TEST_backspace.dxf", "04_trial/TEST_backspace.dxf"),
    ("01_trial_first/03_JLC_plate_1p50_DXF/TEST_space_7u_1p50.dxf", OUT / "04_trial/TEST_space_7u.dxf", "04_trial/TEST_space_7u.dxf"),
    ("01_trial_first/03_JLC_plate_1p50_DXF/TEST_MX_ABC_1p50.dxf", HERE / "qa/path/TEST_MX_ABC.dxf", None),
    # 02_full_P1.2 — 3D Printing (MJF PA12, STEP ONLY, 1 each)
    ("02_full_P1.2/01_JLC_3DP_MJF_PA12/P1_TOP_6xM3_MJF_PA12.step", OUT / "01_print/P1_TOP_6xM3.step", "01_print/P1_TOP_6xM3.step"),
    ("02_full_P1.2/01_JLC_3DP_MJF_PA12/P1_BOTTOM_MJF_PA12.step", OUT / "01_print/P1_BOTTOM.step", "01_print/P1_BOTTOM.step"),
    ("02_full_P1.2/01_JLC_3DP_MJF_PA12/P1_TRIM_MJF_PA12.step", OUT / "01_print/P1_TRIM.step", "01_print/P1_TRIM.step"),
    # 02_full_P1.2 — Insert Drawing (for JLC operator)
    ("02_full_P1.2/02_JLC_3DP_insert_drawing/P1_TOP_inserts.pdf", OUT / "03_drawings/P1_TOP_inserts.pdf", None),
    ("02_full_P1.2/02_JLC_3DP_insert_drawing/P1_TOP_inserts.png", OUT / "03_drawings/P1_TOP_inserts.png", None),
    # 02_full_P1.2 — Laser Plate Cutting (1.50 mm, 1:1 DXF, 1 piece)
    ("02_full_P1.2/03_JLC_plate_1p50_DXF/P1_MX_WKL_1p50.dxf", OUT / "02_plate/P1_MX_WKL_1p50.dxf", "02_plate/P1_MX_WKL_1p50.dxf"),
    # 02_full_P1.2 — Reference Only (DO NOT ORDER)
    ("02_full_P1.2/04_reference_DO_NOT_ORDER/P1_assembly_A3.pdf", OUT / "03_drawings/P1_assembly_A3.pdf", None),
]

ZIP_SPECS: list[tuple[str, str, str]] = [
    ("01_trial_first/upload_zips/JLC_3DP_trial_MJF_PA12.zip", "01_trial_first/01_JLC_3DP_MJF_PA12", ".stl"),
    ("01_trial_first/upload_zips/JLC_plate_trial_1p50_DXF.zip", "01_trial_first/03_JLC_plate_1p50_DXF", ".dxf"),
    ("02_full_P1.2/upload_zips/JLC_3DP_full_P1.2_MJF_PA12.zip", "02_full_P1.2/01_JLC_3DP_MJF_PA12", ".step"),
    ("02_full_P1.2/upload_zips/JLC_plate_full_P1.2_1p50_DXF.zip", "02_full_P1.2/03_JLC_plate_1p50_DXF", ".dxf"),
]

README_TEXT = """# 嘉立创一键下单包 · F1-60 722 MX WKL（P1.2）

本目录由 `jlc/sync_production.py` 从已通过校验的 `jlc/out/` 与 `jlc/qa/path/TEST_MX_ABC.dxf` **按字节同步生成**，所有文件均与 `jlc/qa/dfm/results.json` 及 [SHA256SUMS.txt](SHA256SUMS.txt) 锁定一致。

- **当前版本**：P1.2（机械装配 `assembly.step` SHA-256 前八位：`{asm_sha8}`；上盖开窗 `287.25 mm`；7u 空格柱距 `114.30 mm`；定位板 `1.50 mm`）。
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
"""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_zip(zip_path: Path, src_dir: Path, expected_ext: str) -> list[Path]:
    files = sorted(p for p in src_dir.iterdir() if p.is_file())
    assert files, f"Empty upload directory: {src_dir}"
    assert all(p.suffix.lower() == expected_ext for p in files), (
        f"Unexpected file type in {src_dir}: {[p.name for p in files]}"
    )
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in files:
            info = zipfile.ZipInfo(filename=p.name, date_time=(2026, 12, 29, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, p.read_bytes())
    with zipfile.ZipFile(zip_path, "r") as zf:
        assert zf.testzip() is None, f"Corrupt zip: {zip_path}"
        assert sorted(zf.namelist()) == sorted(p.name for p in files)
        for p in files:
            assert zf.read(p.name) == p.read_bytes(), f"Zip mismatch: {p.name}"
    return files


def main() -> None:
    dfm = json.loads(DFM_JSON.read_text(encoding="utf-8"))
    dfm_shas: dict[str, str] = dfm["sha256"]
    asm_sha = sha256(OUT / "assembly.step")
    assert asm_sha == dfm_shas["assembly.step"], "assembly.step mismatch vs DFM manifest"

    if PROD.exists():
        shutil.rmtree(PROD)
    PROD.mkdir(parents=True)

    # 1. Copy & verify all production assets byte-for-byte
    for dest_rel, src, dfm_key in FILE_MAP:
        assert src.is_file(), f"Missing source file: {src}"
        src_sha = sha256(src)
        if dfm_key is not None:
            assert dfm_key in dfm_shas, f"Missing DFM key: {dfm_key}"
            assert src_sha == dfm_shas[dfm_key], f"SHA mismatch vs DFM manifest for {dfm_key}"
        dest = PROD / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        assert sha256(dest) == src_sha, f"Copy verification failed for {dest_rel}"

    # 2. Enforce strict single-format upload folders (no STEP+STL duplicates, no PDFs/assemblies)
    for folder_rel, ext in [
        ("01_trial_first/01_JLC_3DP_MJF_PA12", ".stl"),
        ("01_trial_first/03_JLC_plate_1p50_DXF", ".dxf"),
        ("02_full_P1.2/01_JLC_3DP_MJF_PA12", ".step"),
        ("02_full_P1.2/03_JLC_plate_1p50_DXF", ".dxf"),
    ]:
        items = sorted((PROD / folder_rel).iterdir())
        assert items and all(p.is_file() and p.suffix.lower() == ext for p in items), (
            f"Folder {folder_rel} violated single-format rule ({ext}): {[p.name for p in items]}"
        )

    # 3. Build & verify one-click upload zips
    for zip_rel, src_dir_rel, ext in ZIP_SPECS:
        files = build_zip(PROD / zip_rel, PROD / src_dir_rel, ext)
        print(f"ZIP  {zip_rel} ({len(files)} file(s), {(PROD / zip_rel).stat().st_size} bytes)")

    # 4. Write .gitattributes and README.md
    (PROD / ".gitattributes").write_bytes(GITATTRIBUTES_TEXT.encode("utf-8"))
    readme_bytes = README_TEXT.format(asm_sha8=asm_sha[:8]).encode("utf-8")
    (PROD / "README.md").write_bytes(readme_bytes)

    # 5. Write SHA256SUMS.txt covering every file in production/ except itself
    checksum_lines: list[str] = []
    for p in sorted(PROD.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            rel = p.relative_to(PROD).as_posix()
            checksum_lines.append(f"{sha256(p)}  {rel}")
    (PROD / "SHA256SUMS.txt").write_bytes(("\n".join(checksum_lines) + "\n").encode("utf-8"))
    print(f"OK   production/ synced: {len(checksum_lines)} hashed files, assembly={asm_sha[:8]}")


if __name__ == "__main__":
    main()
