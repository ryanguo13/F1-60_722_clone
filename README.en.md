# F1-60 722 · MX WKL (P1.2)

[简体中文](README.md) | [繁體中文](README.zh-TW.md) | **English**

A **60% WKL ANSI** custom keyboard case inspired by the Geonworks F1-60 722. The current recommended release is the JLCPCB 3D-printed prototype **P1.2**. Ready-to-upload production files live in [`production/`](production/). Digital B-rep verification has passed; **order the small local trial pack first** before committing to a full-size first article.

[One-Click Production Pack](production/) · [Order Notes & Details](production/README.md) · [Trial Checklist](jlc/TRIAL.md) · [Full-Assembly QA](jlc/qa/assembly/README.md) · [References Index](ref/README.md)

![F1-60 722 P1.2 assembled render preview](jlc/out/preview.png)

## At a Glance

| Item | Spec |
| --- | --- |
| Current Release | **P1.2** (`assembly.step` SHA-256 prefix: `f124b4b9`) |
| Layout & Stabilizers | `60% WKL ANSI` (59 keys), PCB-mount stabilizers, **`114.30 mm`** 7u pitch / **`23.876 mm`** 2u pitch |
| Dimensions | `295.05 × 125.60 mm`, **`9°`** typing angle, `17 mm` front height (excl. feet), `287.25 mm` window width |
| PCB / Daughterboard | `waffling60-DB` (solder PCB, 406-solid STEP check) + `ai03 Unified Daughterboard C3` |
| Manufacturing | JLC **`MJF PA12`** printed case + **`1.50 mm`** laser-cut plate (`14.00×14.00 R0.30` MX cutouts, `7.00×17.20 R0.50` stab slots) |
| Status | Full digital verification passed · **Physical trial pending** |

> **Do not mix old revisions:** Older `R2.1` and `P1.1` plates used the alternate `133.35 mm` spacebar holes and are **incompatible** with the `114.30 mm` 7u keycap verified here.

---

## P1.2 4-Step Build & Order Guide

### Step 1 — Order the Small Trial Pack ([`production/01_trial_first/`](production/01_trial_first/))

Verify tolerances with the right-end sample and three small plate coupons before printing the full case.

1. **JLC 3D Printing (`MJF PA12`, qty 1 each):** Upload [`JLC_3DP_trial_MJF_PA12.zip`](production/01_trial_first/upload_zips/JLC_3DP_trial_MJF_PA12.zip) (3 STLs only) and attach [`TEST_TOP_inserts_A4.pdf`](production/01_trial_first/02_JLC_3DP_insert_drawing/TEST_TOP_inserts_A4.pdf) for the operator — install **2× JLC Type-4 (`M3×4×3`)** heat-set inserts in the top piece only. Leave the 4× Ø1.60 C3 pilot holes on the bottom empty (no inserts).
2. **JLC Plate Cutting (`1.50 mm`, 1:1 mm, qty 1 each):** Upload [`JLC_plate_trial_1p50_DXF.zip`](production/01_trial_first/upload_zips/JLC_plate_trial_1p50_DXF.zip) (Backspace, 7u Spacebar, and the **A `R0.30` laser / B `R0.50` Dalco CNC / C `R0.50+dogbone` CNC** switch-hole coupon).
3. **Copy-pasteable order remarks:** See [`production/README.md`](production/README.md).

### Step 2 — Physical Fit Check ([`jlc/TRIAL.md`](jlc/TRIAL.md))

Confirm all 5 checks before ordering full parts. Stop and investigate if anything binds:

1. **Heat-set inserts:** Both `M3×4×3` inserts sit flush, crack-free, tight, and clean inside the threads.
2. **Case screws:** Front `M3×8` and rear `M3×16` flat low-head screws (≈Ø6 head, ≤2.4 mm tall) start cleanly by hand without bottoming out or hitting feet.
3. **UDB C3 & USB:** All 4 holes align on `14×12.50 mm`; validate tapping with `M2×4` using a **≤Ø4 mm shaft driver**. Test a USB cable with overmold ≤`14×5.5 mm R2.2` in both orientations.
4. **A/B/C switch coupon:** Real switches sit flush on the target plate material and finish with crisp clip engagement and zero wobble (prefer **A** for laser cutting; compare **B** vs **C** for CNC).
5. **Stabilizers:** Confirm `7u` pitch `114.30 mm`, smooth `7.00 mm` slot clearance, and Backspace low-profile underside hardware ≤**`Ø4.5×1.80 mm`** clearing C3/JST when pressing both ends.

### Step 3 — Order the Full P1.2 First Article ([`production/02_full_P1.2/`](production/02_full_P1.2/))

Proceed only after the local trial passes:

1. **JLC 3D Printing (`MJF PA12`, qty 1 each):** Upload [`JLC_3DP_full_P1.2_MJF_PA12.zip`](production/02_full_P1.2/upload_zips/JLC_3DP_full_P1.2_MJF_PA12.zip) (3 STEPs only — **do not upload STLs too** to avoid duplicate orders) and attach [`P1_TOP_inserts.pdf`](production/02_full_P1.2/02_JLC_3DP_insert_drawing/P1_TOP_inserts.pdf) for **6× `M3×4×3`** inserts.
2. **JLC Plate Cutting (`1.50 mm` laser, 1:1 mm, qty 1):** Upload [`JLC_plate_full_P1.2_1p50_DXF.zip`](production/02_full_P1.2/upload_zips/JLC_plate_full_P1.2_1p50_DXF.zip) (`P1_MX_WKL_1p50.dxf`).
3. **Never order:** Do not upload anything in `04_reference_DO_NOT_ORDER/` or any `assembly.step` / `F3D`.

### Step 4 — BOM & Assembly Order

| Part | Qty / Spec |
| --- | --- |
| PCB & Daughterboard | `waffling60-DB` solder PCB ×1 + `ai03 UDB C3` ×1 + JST cable ×1 |
| Heat-set Inserts | JLC Type-4 `M3×4×3` ×6 (trial ×2; **do not substitute** `M3×4×5`) |
| Case Screws | Front `M3×8` ×3, Rear `M3×16` ×3 (flat low-head ≈Ø6, height ≤2.4 mm) |
| C3 Screws | `M2×4` ×4 (head ≤Ø3.6, height ≤1.5 mm) |
| Gasket Strips | `1.50 mm` wide: `111 mm` ×6 + `92 mm` ×2 (`0.80 mm` compressed target) |
| Feet & Trim Adhesive | Feet `12×10×1.55 mm` incl. adhesive ×6; rear trim adhesive `0.20 mm` target |

**Assembly sequence:**
1. De-powder and deburr; inspect inserts, window edges, C3 hole alignment, and USB fit.
2. Mount UDB C3, connect the JST cable, and route excess slack clear of the PCB.
3. Install PCB-mount stabilizers (check Backspace low-profile hardware & `7u` ±57.15 mm) → snap-test switches flush on plate → dry-fit and verify matrix before soldering.
4. Apply 8 gasket strips, center the core with zero pinched wires → hand-start all 6 case screws and tighten lightly in a cross pattern → verify all 59 keys rebound cleanly → adhere the rear trim and 6 feet last.

---

## Digital Verification Summary

| Check | Result | Report |
| --- | --- | --- |
| Full Assembly (9 checks + fault injection) | 18 case solids + 406-solid PCB + 9-solid C3 + JST + 59 caps + 59 authoritative `5.00 mm` switches (`koktoh` / `kiswitch`, **0 rigid clash**) + 4 PCB-mount stabs (`3×2u+1×7u`, 0 hard clash); all 4 negative controls triggered | [README](jlc/qa/assembly/README.md) · [Model Audit](jlc/qa/assembly/MODEL_AUDIT.md) |
| 59 Keycaps Travel | `0.974 mm` min gap across 0 / 2 / 4 mm travel; `0.907 mm` conservative sweep lower bound | [keycaps/README.md](jlc/qa/keycaps/README.md) |
| Holes, Insertion & Corners | 311 drill probes + 295 pins zero clash; vertical C3/PCB approach clear; `287.25 mm` window clears all 4 corners | [path/README.md](jlc/qa/path/README.md) |
| Tolerance & DFM | 735 B-rep checks (**0 clashes**); min rear wall `2.05 mm`; max bottom sphere Ø14.25 mm | [fit/README.md](jlc/qa/fit/README.md) · [dfm/README.md](jlc/qa/dfm/README.md) |

---

## Repository Map

| Folder | Description |
| --- | --- |
| [`production/`](production/) | One-click JLCPCB upload packs (`01_trial_first/`, `02_full_P1.2/`, zips, SHA-256 manifest) |
| [`jlc/`](jlc/) | P1.2 CAD generators, outputs, drawings, and all QA suites (overview: [`jlc/README.md`](jlc/README.md)) |
| [`rev2/`](rev2/) | Metal R2.1 historical archive (**do not** mix with P1.2 plate) |
| [`ref/`](ref/) | Third-party references: `dalco/`, `geon/`, `pro60_v5/`, `waffling60/`, `udb_c3.step` ([`ref/README.md`](ref/README.md)) |
| `tools/` | Fusion 360 MCP helper scripts |
| `src/` / `out/` / `docs/` | Legacy v1 drafts for historical reference |

## Rerun Verification Commands

Run from the repository root (never pass `-O`):

~~~powershell
work/cad/Scripts/python.exe jlc/sync_production.py   # Sync & hash-verify production/
work/cad/Scripts/python.exe jlc/check.py             # 735 B-rep interference checks
work/cad/Scripts/python.exe jlc/package_review.py    # Record & SHA-256 consistency gate
work/cad/Scripts/python.exe -u jlc/qa/assembly/verify.py  # Full 9-check assembly (~21 min)
~~~

<details>
<summary>Archives & Licensing</summary>

- **Metal R2.1 Archive:** [README](rev2/README.md) · [A3 Drawing](rev2/out/F1-60_R2_A3.pdf) · [Fusion](rev2/out/F1-60_MX_WKL_R2.f3d) · [Assembly STEP](rev2/out/assembly.step) (legacy `133.35 mm` spacebar holes — incompatible with P1.2).
- **Legacy v1 Docs:** [docs/DESIGN.md](docs/DESIGN.md) · [docs/PRODUCTION.md](docs/PRODUCTION.md).
- **Licenses:** Original scripts/docs are `CC BY-NC-SA 4.0`; personal clone unaffiliated with GEONWORKS. Third-party assets retain their original licenses (`ref/dalco/` `CC BY-NC-SA 4.0`, `ref/waffling60/` `CERN-OHL-P v2`, `koktoh/keyswitch_model` `CC BY-NC-SA 4.0` non-commercial local QA only, `kiswitch` `MIT / CC-BY-SA-4.0`, Castelo keycaps `MIT`).

</details>
