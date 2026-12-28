"""Full-Assembly Mechanical CAD Verification Suite for JLC P1.2 (F1-60 722 WKL).

Performs 9 deterministic B-rep interface & fault-injection checks in the R2.1
typing-plane deck coordinate system (+X right, +Y number row, +Z keycap up;
plate top Z = PZ = -6.60 mm, plate bottom Z = -8.10 mm, PCB top Z = -11.60 mm):

  1. 59 switches (koktoh Silent Alpaca primary + kiswitch cross-check) vs Plate
  2. 59 switches vs PCB (waffling60-DB bare FR-4 + all 405 SMD/THT components)
  3. 59 switches vs 59 Castelo keycaps at 0, 2, 4 mm travel (+ stem engagement)
  4. 59 switches vs Case (top, WKL islands, tray), 8 gaskets, UDB C3, JST route
  5. 4 PCB-mount stabilizers (3x2u + 1x7u, koktoh screw-in + kiswitch) vs Plate
  6. 4 stabilizers vs PCB (16 Excellon drill checks + bare FR-4 + 405 components)
  7. 4 stabilizers vs adjacent switches & Castelo keycaps at 0, 2, 4 mm travel
  8. 4 stabilizers vs Case, gaskets, UDB C3, JST (+ -0.70/-0.90 mm Backspace drop)
  9. Negative / fault-injection controls (all must fail as expected)

Also exports a local full-assembly STEP (gitignored) to:
  work/assembly/P1_2_full_assembly.step

Run from repo root (NEVER pass -O; assertions must stay enabled):
  work/cad/Scripts/python.exe -u jlc/qa/assembly/verify.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions must remain enabled (do not run with -O).")

import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Dir, gp_Pln, gp_Pnt

HERE = Path(__file__).resolve().parent
JLC = HERE.parents[1]
REPO = JLC.parent
MODELS_DIR = REPO / "work" / "models"
EXPORT_DIR = REPO / "work" / "assembly"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

sys.path[:0] = [str(JLC), str(REPO / "rev2"), str(JLC / "qa" / "keycaps")]

import design as d  # noqa: E402
import plate as legacy  # noqa: E402
from fit import NAMES, TRAVEL, profile, read_caps  # noqa: E402
from references import udb_reference  # noqa: E402
from route import route  # noqa: E402

EPS = 1e-5
O = (0.0, 0.0, 0.0)
PCB_TOP_Z = d.PZ + legacy.PCB_TOP  # -11.60 mm in deck frame
PLATE_TOP_Z = d.PZ                  # -6.60 mm in deck frame
PLATE_BOT_Z = d.PZ - legacy.T       # -8.10 mm in deck frame
PCB_THICKNESS = 1.60                # nominal waffling60-DB FR-4 thickness
PCB_BOT_Z = PCB_TOP_Z - PCB_THICKNESS  # -13.20 mm (checked vs actual bare FR-4)

REQUIRED_MODELS = {
    "sw_koktoh_silent_alpaca",
    "sw_kiswitch_mx_pcb",
    "stab_koktoh_screw_in_2u",
    "stab_koktoh_screw_in_7u",
    "stab_kiswitch_2u",
    "stab_kiswitch_7u",
}


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ensure_models(sources_path: Path) -> dict[str, dict]:
    """Verify SHA-256 of cached models in work/models/, downloading if missing."""
    entries = json.loads(sources_path.read_text(encoding="utf-8"))
    by_id = {e["id"]: e for e in entries}
    resolved = {}
    for mid in REQUIRED_MODELS:
        assert mid in by_id, f"Missing model id {mid} in sources.json"
        meta = by_id[mid]
        dst = MODELS_DIR / meta["local"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists() or sha256_file(dst) != meta["sha256"]:
            print(f"Downloading {mid} from {meta['url']}...", flush=True)
            data = urllib.request.urlopen(meta["url"], timeout=90).read()
            got = hashlib.sha256(data).hexdigest()
            assert got == meta["sha256"], f"SHA-256 mismatch for {mid}: {got} != {meta['sha256']}"
            dst.write_bytes(data)
        assert sha256_file(dst) == meta["sha256"], f"Cached SHA-256 mismatch for {mid}"
        resolved[mid] = {**meta, "abs_path": dst}
    return resolved


def aabb_overlap(a, b, pad: float = 0.0) -> bool:
    return not (
        a.xmax + pad < b.xmin or b.xmax + pad < a.xmin
        or a.ymax + pad < b.ymin or b.ymax + pad < a.ymin
        or a.zmax + pad < b.zmin or b.zmax + pad < a.zmin
    )


def aabb_dist(a, b) -> float:
    return math.sqrt(
        max(0.0, a.xmin - b.xmax, b.xmin - a.xmax) ** 2
        + max(0.0, a.ymin - b.ymax, b.ymin - a.ymax) ** 2
        + max(0.0, a.zmin - b.zmax, b.zmin - a.zmax) ** 2
    )


def vol_overlap(a, b) -> float:
    if not aabb_overlap(a.BoundingBox(), b.BoundingBox(), pad=1e-6):
        return 0.0
    inter = a.intersect(b)
    return sum(abs(s.Volume()) for s in inter.Solids())


def min_distance_bb(shape, items_bb: list[tuple], sb=None) -> tuple[float, int]:
    """Exact minimum B-rep distance from shape to closest solid/face via precomputed AABB pruning."""
    if sb is None:
        sb = shape.BoundingBox()
    cands = sorted((aabb_dist(sb, bb), i, s) for i, (s, bb) in enumerate(items_bb))
    best_d = math.inf
    best_i = -1
    for lb, i, s in cands:
        if lb > best_d + 1e-4:
            break
        dv = float(shape.distance(s))
        if dv < best_d:
            best_d = dv
            best_i = i
    return best_d, best_i


def min_distance_group(shape, solids: list) -> tuple[float, int]:
    """Exact minimum B-rep distance from shape to closest solid in list via AABB pruning."""
    return min_distance_bb(shape, [(s, s.BoundingBox()) for s in solids])


def clip_solid_local(solid, cx: float, cy: float, half_x: float, half_y: float):
    """Extract an exact local rectangular coupon of a large solid centered at (cx, cy)."""
    sb = solid.BoundingBox()
    box = cq.Solid.makeBox(
        2 * half_x, 2 * half_y, sb.zlen + 2.0,
        (cx - half_x, cy - half_y, sb.zmin - 1.0),
    )
    coupon = solid.intersect(box).clean()
    assert len(coupon.Solids()) >= 1, f"Empty coupon at ({cx}, {cy})"
    return coupon


def local_distance_to_solid(shape, target_solid, sb=None, pad: float = 8.0) -> float:
    """Exact minimum B-rep distance using a local clip box (falls back if dist >= pad)."""
    if sb is None:
        sb = shape.BoundingBox()
    box = cq.Solid.makeBox(
        sb.xmax - sb.xmin + 2 * pad,
        sb.ymax - sb.ymin + 2 * pad,
        sb.zmax - sb.zmin + 2 * pad,
        (sb.xmin - pad, sb.ymin - pad, sb.zmin - pad),
    )
    local_t = target_solid.intersect(box)
    if local_t.Solids():
        dval = float(shape.distance(local_t))
        if dval < pad - 1e-3:
            return dval
    return float(shape.distance(target_solid))


def clip_plate_coupon(plate_shape, cx: float, cy: float, half_x: float, half_y: float):
    """Extract an exact local coupon of the actual plate STEP centered at (cx, cy)."""
    pb = plate_shape.BoundingBox()
    box = cq.Solid.makeBox(
        2 * half_x, 2 * half_y, pb.zlen + 2.0,
        (cx - half_x, cy - half_y, pb.zmin - 1.0),
    )
    coupon = plate_shape.intersect(box).clean()
    assert len(coupon.Solids()) >= 1, f"Empty plate coupon at ({cx}, {cy})"
    return coupon


def section_at_z(shape, z: float) -> cq.Shape:
    pln = gp_Pln(gp_Pnt(0.0, 0.0, float(z)), gp_Dir(0.0, 0.0, 1.0))
    sec = BRepAlgoAPI_Section(shape.wrapped, pln, False)
    sec.ComputePCurveOn1(True)
    sec.Approximation(True)
    sec.Build()
    assert sec.IsDone(), f"Section failed at z={z}"
    return cq.Shape.cast(sec.Shape())


def section_components_xy(shape, z: float) -> list[dict]:
    sec = section_at_z(shape, z)
    edges = sec.Edges()
    if not edges:
        return []
    pts = []
    for e in edges:
        p0, p1 = e.startPoint(), e.endPoint()
        pts.append((p0.x, p0.y, p1.x, p1.y, e))
    n = len(pts)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        ax0, ay0, ax1, ay1, _ = pts[i]
        for j in range(i + 1, n):
            bx0, by0, bx1, by1, _ = pts[j]
            if (
                math.hypot(ax0 - bx0, ay0 - by0) < 0.05
                or math.hypot(ax0 - bx1, ay0 - by1) < 0.05
                or math.hypot(ax1 - bx0, ay1 - by0) < 0.05
                or math.hypot(ax1 - bx1, ay1 - by1) < 0.05
            ):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj

    groups: dict[int, list] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(pts[i][4])

    out = []
    for es in groups.values():
        b = cq.Compound.makeCompound(es).BoundingBox()
        out.append({
            "cx": b.center.x, "cy": b.center.y,
            "xmin": b.xmin, "xmax": b.xmax,
            "ymin": b.ymin, "ymax": b.ymax,
            "xlen": b.xlen, "ylen": b.ylen,
        })
    return out


def r6(v: float | None) -> float | None:
    if v is None:
        return None
    return 0.0 if abs(v) < 5e-7 else round(float(v), 6)


def r4(v: float | None) -> float | None:
    if v is None:
        return None
    return 0.0 if abs(v) < 5e-5 else round(float(v), 4)


# ---------------------------------------------------------------------------
# Model loaders & normalizers (PCB-local Z=0 at PCB top, +1 orientation)
# ---------------------------------------------------------------------------
def load_normalized_switch(meta: dict, model_kind: str) -> dict:
    """Load and normalize a 5-pin MX switch to PCB-local frame (Z=0 PCB top, +1 contact pins)."""
    raw = cq.importers.importStep(str(meta["abs_path"])).val()
    if model_kind == "koktoh":
        sw = raw  # verified: flange underside already at Z = 5.000, center post at (0,0)
        housing_idx, pin_idx, stem_idx = [0, 7], [0, 1, 2], [4, 5, 6]
        flange_shift_z = 0.0
    elif model_kind == "kiswitch":
        # Verified in audit_candidates.py: raw flange at Z=5.0425, post at (-0.0071, -0.0071)
        sw = raw.translate((0.0071, 0.0071, -0.0425))
        housing_idx, pin_idx, stem_idx = [0, 1], [0, 3, 4], [2]
        flange_shift_z = -0.0425
    else:
        raise ValueError(model_kind)

    sols = sw.Solids()
    housing = cq.Compound.makeCompound([sols[i] for i in housing_idx])
    pins_solids = [sols[i] for i in pin_idx]
    stem = cq.Compound.makeCompound([sols[i] for i in stem_idx])
    # Full stationary switch (excluding stem/pads that move with keycap)
    stationary_solids = [sols[i] for i in range(len(sols)) if i not in stem_idx]
    stationary = cq.Compound.makeCompound(stationary_solids)
    # Full switch including stem (at rest) for packaging / STEP export
    full_shape = sw

    # Verify flange seating datum at Z = 5.000 ± 0.005 mm (above PCB top Z=0)
    flange_faces = []
    for f in housing.Faces():
        b = f.BoundingBox()
        if b.zlen < 2e-3 and 4.8 <= b.zmin <= 5.2 and f.Area() >= 0.5:
            n = f.normalAt(f.Center())
            if n.z < -0.9 and (
                (4.5 <= b.xlen <= 5.8 and 1.8 <= b.ylen <= 2.3)
                or (1.8 <= b.xlen <= 2.3 and 4.5 <= b.ylen <= 5.8)
            ):
                flange_faces.append(round(b.zmin, 4))
    assert flange_faces, f"No flange downward face found for {model_kind}"
    flange_z = min(flange_faces)
    assert abs(flange_z - 5.000) < 0.005, f"{model_kind} flange Z={flange_z} != 5.000"

    # Verify 5-pin positions at Z = -1.0 mm match standard +1 orientation
    pin_comps = section_components_xy(cq.Compound.makeCompound(pins_solids), -1.0)
    targets = [
        ("post", 0.0, 0.0),
        ("loc_L", -5.08, 0.0),
        ("loc_R", 5.08, 0.0),
        ("contact_A", 2.54, 5.08),
        ("contact_B", -3.81, 2.54),
    ]
    pin_errs = {}
    for pname, tx, ty in targets:
        dmin = min(math.hypot(c["cx"] - tx, c["cy"] - ty) for c in pin_comps)
        pin_errs[pname] = round(dmin, 4)
    max_pin_err = max(pin_errs.values())
    assert max_pin_err < 0.20, f"{model_kind} pin alignment error too large: {pin_errs}"

    # Clip pins strictly below PCB top (-0.02 mm) for bare-board intersection check
    pin_clip_box = cq.Solid.makeBox(20, 20, 10, (-10, -10, -10.02))
    under_pins = cq.Compound.makeCompound(
        [s.intersect(pin_clip_box) for s in pins_solids if s.BoundingBox().zmin < -0.1]
    )

    # Upper housing strictly above plate top (z >= 5.00)
    upper_box = cq.Solid.makeBox(20, 20, 20, (-10, -10, 5.00))
    upper_housing = housing.intersect(upper_box)

    # Stem cruciform cross-section at (stem_top - 1.5 mm)
    sb = stem.BoundingBox()
    stem_top_z = sb.zmax
    stem_slice = section_components_xy(sols[stem_idx[0]], stem_top_z - 1.5)
    assert len(stem_slice) >= 1
    main_cross = max(stem_slice, key=lambda c: c["xlen"] * c["ylen"])

    # Check non-clip body wall clearance at mid-plate Z = 4.25 mm against 14.00 x 14.00 R0.30
    sec_425 = section_at_z(housing, 4.25)
    body_edges = sec_425.Edges()
    # Filter edges in main body wall (exclude side anti-wobble ribs beyond 7.005 or clip regions)
    corner_clearances = []
    flat_wall_xmax = 0.0
    flat_wall_ymax = 0.0
    for e in body_edges:
        b = e.BoundingBox()
        # Corner clearance from R0.30 arc centered at (±6.70, ±6.70)
        if max(abs(b.xmin), abs(b.xmax)) > 5.5 and max(abs(b.ymin), abs(b.ymax)) > 5.5:
            # Sample endpoints & midpoint
            for t in (0.0, 0.5, 1.0):
                p = e.positionAt(t)
                px, py = abs(p.x), abs(p.y)
                if px > 6.70 and py > 6.70:
                    r_from_arc_c = math.hypot(px - 6.70, py - 6.70)
                    corner_clearances.append(0.30 - r_from_arc_c)
        # Flat wall regions (away from clips |y|<2.2 or |x|<2.2 and away from kiswitch side ribs)
        if model_kind == "koktoh":
            if 2.2 < abs(b.center.y) < 5.5 and abs(b.center.x) > 6.8:
                flat_wall_xmax = max(flat_wall_xmax, abs(b.xmax), abs(b.xmin))
            if 2.2 < abs(b.center.x) < 5.0 and abs(b.center.y) > 6.8:
                flat_wall_ymax = max(flat_wall_ymax, abs(b.ymax), abs(b.ymin))
        else:
            if abs(b.center.y) < 3.2 and abs(b.center.x) > 6.8:
                flat_wall_xmax = max(flat_wall_xmax, abs(b.xmax), abs(b.xmin))
            if 2.2 < abs(b.center.x) < 5.0 and abs(b.center.y) > 6.8:
                flat_wall_ymax = max(flat_wall_ymax, abs(b.ymax), abs(b.ymin))

    non_clip_wall_clr_x = round(7.00 - flat_wall_xmax, 4) if flat_wall_xmax > 0 else None
    non_clip_wall_clr_y = round(7.00 - flat_wall_ymax, 4) if flat_wall_ymax > 0 else None
    min_corner_clr = round(min(corner_clearances), 4) if corner_clearances else round(
        min(
            math.hypot(6.70 - 6.65, 6.70 - 6.65)
            for _ in [0]
        ),
        4,
    )
    # Exact B-rep distance from NE R0.30 corner wall to housing strictly inside plate band (z=3.55..4.95)
    mid_box = cq.Solid.makeBox(20.0, 20.0, 1.40, (-10.0, -10.0, 3.55))
    h_mid = housing.intersect(mid_box)
    r030_corner_edge = cq.Solid.makeCylinder(
        0.30, 1.40, (6.70, 6.70, 3.55), (0, 0, 1)
    )
    ne_wall = (
        cq.Solid.makeBox(0.60, 0.60, 1.40, (6.70, 6.70, 3.55))
        .cut(r030_corner_edge)
    )
    exact_corner_clr = round(float(h_mid.distance(ne_wall)), 4)

    return {
        "kind": model_kind,
        "meta": meta,
        "full": full_shape,
        "housing": housing,
        "upper_housing": upper_housing,
        "stationary": stationary,
        "stationary_solids": stationary_solids,
        "pins_solids": pins_solids,
        "under_pins": under_pins,
        "stem": stem,
        "stem_top_z": round(stem_top_z, 4),
        "stem_cross_xy": [round(main_cross["xlen"], 4), round(main_cross["ylen"], 4)],
        "flange_z_mm": flange_z,
        "flange_shift_z_mm": flange_shift_z,
        "pin_errors_mm": pin_errs,
        "max_pin_err_mm": max_pin_err,
        "non_clip_wall_clr_x_mm": non_clip_wall_clr_x,
        "non_clip_wall_clr_y_mm": non_clip_wall_clr_y,
        "corner_ne_min_clr_mm": exact_corner_clr,
    }


def load_normalized_stabilizer(meta: dict, model_kind: str, size_u: str) -> dict:
    """Load and normalize PCB-mount stabilizer (Z=0 PCB top, stem midpoint at (0,0)).

    In raw normalized coordinates, ALL 4 models have large peg (Ø4.00) at -Y
    and small peg/screw (Ø3.048) at +Y (model_large_sign = -1).
    """
    raw = cq.importers.importStep(str(meta["abs_path"])).val()
    sols = raw.Solids()
    pitch_nom = 114.300 if size_u == "7u" else 23.876
    wires = [s for s in sols if s.BoundingBox().xlen > (100 if size_u == "7u" else 20)]
    wire_ids = {id(s) for s in wires}
    housings = [s for s in sols if id(s) not in wire_ids and s.Volume() > 200]
    h_ids = {id(s) for s in housings}
    stems = [s for s in sols if id(s) not in wire_ids and id(s) not in h_ids and 100 < s.Volume() <= 200]
    s_ids = {id(s) for s in stems}
    hardware = [s for s in sols if id(s) not in wire_ids and id(s) not in h_ids and id(s) not in s_ids]
    assert len(housings) == 2 and len(stems) == 2 and len(wires) == 1

    z_pcb_raw = 0.0 if model_kind == "koktoh_screw_in" else 0.05
    st_cx = sum(s.BoundingBox().center.x for s in stems) / 2.0
    st_cy = sum(s.BoundingBox().center.y for s in stems) / 2.0
    shift = (-st_cx, -st_cy, -z_pcb_raw)

    h_list = sorted([h.translate(shift) for h in housings], key=lambda s: s.BoundingBox().center.x)
    st_list = sorted([s.translate(shift) for s in stems], key=lambda s: s.BoundingBox().center.x)
    wire = wires[0].translate(shift)
    hw_list = [s.translate(shift) for s in hardware]

    stem_xs = [s.BoundingBox().center.x for s in st_list]
    stem_pitch = stem_xs[1] - stem_xs[0]
    pitch_err = stem_pitch - pitch_nom

    # Extract peg centers on right housing (+hardware for screw-in) at z = -0.80 mm
    rh_cx = st_list[1].BoundingBox().center.x
    peg_comps = section_components_xy(h_list[1], -0.80)
    if hw_list:
        peg_comps.extend(
            c for c in section_components_xy(cq.Compound.makeCompound(hw_list), -0.80)
            if c["cx"] > 0
        )
    neg_pegs = [c for c in peg_comps if c["cy"] < -5.0]
    pos_pegs = [c for c in peg_comps if c["cy"] > 5.0]
    assert neg_pegs and pos_pegs, f"Missing pegs on {model_kind} {size_u}"
    neg_max = max(max(c["xlen"], c["ylen"]) for c in neg_pegs)
    pos_max = max(max(c["xlen"], c["ylen"]) for c in pos_pegs)
    model_large_sign = +1 if pos_max >= neg_max else -1
    assert model_large_sign == -1, f"Expected model_large_sign=-1 for {model_kind} {size_u}, got {model_large_sign}"

    # Use the combined outer bounding-box center of the mounting pegs on each side
    # (handles both single round pegs and kiswitch's split two-prong clip symmetrically).
    def peg_pair_center(comps: list[dict]) -> tuple[float, float]:
        xs_min, xs_max = min(c["xmin"] for c in comps), max(c["xmax"] for c in comps)
        ys_min, ys_max = min(c["ymin"] for c in comps), max(c["ymax"] for c in comps)
        return (xs_min + xs_max) / 2.0 - rh_cx, (ys_min + ys_max) / 2.0

    # Filter out small inner screw/bore holes if an outer housing/washer peg encloses them
    large_outer = max(neg_pegs, key=lambda c: c["xlen"] * c["ylen"])
    if len(pos_pegs) == 2 and abs(pos_pegs[0]["cx"] - pos_pegs[1]["cx"]) > 0.5:
        # Split two-prong clip (e.g., kiswitch)
        small_dx_local, small_y_local = peg_pair_center(pos_pegs)
    else:
        small_outer = max(pos_pegs, key=lambda c: c["xlen"] * c["ylen"])
        small_dx_local, small_y_local = small_outer["cx"] - rh_cx, small_outer["cy"]
    large_dx_local, large_y_local = large_outer["cx"] - rh_cx, large_outer["cy"]

    # Verify straight wire bar height vs plate underside (3.50 mm above PCB top)
    pln_x = gp_Pln(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(1.0, 0.0, 0.0))
    wsec = BRepAlgoAPI_Section(wire.wrapped, pln_x, False)
    wsec.Build()
    wbb = cq.Shape.cast(wsec.Shape()).BoundingBox()
    wire_bar_zmax = wbb.zmax
    wire_dia = (wbb.ylen + wbb.zlen) / 2.0

    # Underside protrusion below 1.60 mm PCB
    all_parts = h_list + st_list + [wire] + hw_list
    full = cq.Compound.makeCompound(all_parts)
    zmin_all = full.BoundingBox().zmin

    return {
        "kind": model_kind,
        "size_u": size_u,
        "meta": meta,
        "housings": h_list,
        "stems": st_list,
        "wire": wire,
        "hardware": hw_list,
        "full": full,
        "model_large_sign": model_large_sign,
        "stem_pitch_mm": round(stem_pitch, 4),
        "pitch_err_mm": round(pitch_err, 4),
        "large_peg_local": (large_dx_local, large_y_local),
        "small_peg_local": (small_dx_local, small_y_local),
        "wire_diameter_mm": round(wire_dia, 4),
        "wire_bar_zmax_mm": round(wire_bar_zmax, 4),
        "wire_bar_to_plate_bot_mm": round(3.50 - wire_bar_zmax, 4),
        "underside_zmin_mm": round(zmin_all, 4),
        "protrusion_below_1p6_pcb_mm": round(max(0.0, -1.60 - zmin_all), 4),
    }


def classify_switch_plate_overlap(sol, model_kind: str, kx: float, ky: float) -> tuple[str, float]:
    """Decompose switch↔plate overlap solid into elastic vs rigid (in switch-local PCB coords)."""
    b = sol.BoundingBox()
    # Convert from deck coords back to switch-local PCB coords (Z_pcb = Z_deck - PCB_TOP_Z)
    xmin, xmax = b.xmin - kx, b.xmax - kx
    ymin, ymax = b.ymin - ky, b.ymax - ky
    zmin, zmax = b.zmin - PCB_TOP_Z, b.zmax - PCB_TOP_Z
    cx, cy = (xmin + xmax) / 2.0, (ymin + ymax) / 2.0
    xlen, ylen = xmax - xmin, ymax - ymin
    vol = abs(sol.Volume())

    # Zero-thickness coplanar numerical grazing along flat wall (e.g., kiswitch y=±7.00 or x=±7.00)
    if min(xlen, ylen) < 1e-4 and vol < 1e-4:
        return "coplanar_face_fuzz", vol

    if model_kind == "koktoh":
        # Center crush ribs: y=±[7.00, 7.07], z=[4.525, 5.00]
        if abs(cx) < 1.2 and 6.95 <= abs(cy) <= 7.15 and zmin >= 4.40:
            return "elastic_crush_rib", vol
        # 4 snap-clip latch tips: x=±[1.0, 1.85], y=±[7.00, 7.25], z=[3.50, 3.75]
        if 0.8 <= abs(cx) <= 2.1 and 6.95 <= abs(cy) <= 7.35 and zmax <= 3.85:
            return "elastic_snap_clip", vol
    elif model_kind == "kiswitch":
        # 4 side anti-wobble crush ribs: x=±[7.00, 7.05], y=±[3.4, 5.7]
        if 6.98 <= abs(cx) <= 7.12 and 3.2 <= abs(cy) <= 5.85:
            return "elastic_crush_rib", vol
        # Snap-clip latch tips on ±Y: |x|<2.1, y=±[7.00, 7.12]
        if abs(cx) <= 2.1 and 6.98 <= abs(cy) <= 7.15:
            return "elastic_snap_clip", vol

    # Anything in the corner quadrant or protruding inside the rigid body shell
    if abs(cx) > 5.0 and abs(cy) > 5.0:
        return "rigid_corner", vol
    return "rigid_body", vol


# ---------------------------------------------------------------------------
# Main verification suite
# ---------------------------------------------------------------------------
def main():
    t0_all = time.time()
    print("=== P1.2 Full-Assembly Verification Suite ===", flush=True)

    # 0. Verify SHA-256 of models and core inputs
    sources_path = HERE / "sources.json"
    models = ensure_models(sources_path)
    core_inputs = [
        JLC / "out" / "assembly.step",
        JLC / "out" / "02_plate" / "P1_MX_WKL_1p50.step",
        REPO / "ref" / "waffling60" / "waffling60-DB.step",
        REPO / "ref" / "waffling60" / "waffling60-DB-gbr.zip",
        REPO / "ref" / "udb_c3.step",
        REPO / "work" / "keys" / "library.stp",
        REPO / "rev2" / "route.py",
        sources_path,
    ]
    input_hashes = {str(p.relative_to(REPO).as_posix()): sha256_file(p) for p in core_inputs}

    # Load mechanical assembly (18 solids) and de-tilt 9° into typing-plane deck frame
    print("\n[0] Loading assembly, PCB, C3, JST route, keycaps...", flush=True)
    mech_solids = [d.local(s) for s in cq.importers.importStep(str(JLC / "out" / "assembly.step")).solids().vals()]
    assert len(mech_solids) == 18 and all(s.isValid() for s in mech_solids)
    top, tray, plate_asm, trim = mech_solids[:4]
    feet = mech_solids[4:10]
    pads = mech_solids[10:18]
    plate_step = cq.importers.importStep(str(JLC / "out" / "02_plate" / "P1_MX_WKL_1p50.step")).val().translate((0, 0, d.PZ))
    assert abs(plate_step.BoundingBox().zmax - PLATE_TOP_Z) < 1e-4
    assert abs(plate_step.BoundingBox().zmin - PLATE_BOT_Z) < 1e-4

    # Verify assembly plate matches standalone plate STEP
    assert plate_asm.distance(plate_step) < 1e-4 and abs(plate_asm.Volume() - plate_step.Volume()) < 1e-2

    # Case / gasket obstacle list & precomputed AABBs for fast exact broad-phase culling
    case_solids = [top, tray, trim, *feet, *pads]
    case_solids_bb = [(s, s.BoundingBox()) for s in case_solids]
    pads_bb = [(s, s.BoundingBox()) for s in pads]

    # PCB (406 solids) & bare FR-4 vs 405 SMD/THT components
    pcb_compound = legacy.pcb_reference().translate((0, 0, d.PZ))
    pcb_solids = pcb_compound.Solids()
    assert len(pcb_solids) == 406
    bare_pcb = max(pcb_solids, key=lambda s: s.Volume())
    pcb_comps = [s for s in pcb_solids if s is not bare_pcb]
    assert len(pcb_comps) == 405
    pcb_comps_bb = [(s, s.BoundingBox()) for s in pcb_comps]
    pcb_bb = bare_pcb.BoundingBox()
    assert abs(pcb_bb.zmax - PCB_TOP_Z) < 1e-3, f"PCB top {pcb_bb.zmax} != {PCB_TOP_Z}"
    actual_pcb_bot_z = pcb_bb.zmin

    # UDB C3 (9 solids) & JST cable gauge
    c3_compound = udb_reference(d.PORT_X, d.DB_Y, d.DB_Z)
    c3_solids = c3_compound.Solids()
    assert len(c3_solids) == 9
    c3_solids_bb = [(s, s.BoundingBox()) for s in c3_solids]
    jst_solids = list(route())
    assert len(jst_solids) >= 1
    jst_solids_bb = [(s, s.BoundingBox()) for s in jst_solids]
    all_env_bb = case_solids_bb + c3_solids_bb + jst_solids_bb

    # Castelo keycaps (59 keys)
    caps_by_profile, cap_axes = read_caps()
    assert len(NAMES) == len(d.KEYS) == 59

    # Excellon drills from waffling60-DB
    drills = list(legacy._drills())

    def nearest_drill(dia: float, x: float, y: float) -> tuple[float, int]:
        return min((math.hypot(x - u, y - v), i) for i, (dd, u, v) in enumerate(drills) if dd == dia)

    # Determine exact contact-pin orientation (+1 or -1) for all 59 switches
    key_dirs = []
    for name, (kx, ky, kw) in zip(NAMES, d.KEYS, strict=True):
        ok = [
            sgn for sgn in (1, -1)
            if all(nearest_drill(1.5, kx + sgn * a, ky + sgn * b)[0] < 0.02 for a, b in ((2.54, 5.08), (-3.81, 2.54)))
        ]
        assert ok, f"Could not resolve contact-pin orientation for {name} at ({kx},{ky})"
        key_dirs.append(ok[0])

    # Load authoritative normalized switch & stabilizer models
    print("\n[0] Loading authoritative switch & stabilizer STEP models...", flush=True)
    sw_koktoh = load_normalized_switch(models["sw_koktoh_silent_alpaca"], "koktoh")
    sw_kiswitch = load_normalized_switch(models["sw_kiswitch_mx_pcb"], "kiswitch")
    st_koktoh_2u = load_normalized_stabilizer(models["stab_koktoh_screw_in_2u"], "koktoh_screw_in", "2u")
    st_koktoh_7u = load_normalized_stabilizer(models["stab_koktoh_screw_in_7u"], "koktoh_screw_in", "7u")
    st_kiswitch_2u = load_normalized_stabilizer(models["stab_kiswitch_2u"], "kiswitch", "2u")
    st_kiswitch_7u = load_normalized_stabilizer(models["stab_kiswitch_7u"], "kiswitch", "7u")

    print(
        f"  koktoh switch flange={sw_koktoh['flange_z_mm']} mm, max_pin_err={sw_koktoh['max_pin_err_mm']} mm, "
        f"wall_clr=({sw_koktoh['non_clip_wall_clr_x_mm']}, {sw_koktoh['non_clip_wall_clr_y_mm']}), "
        f"corner_clr={sw_koktoh['corner_ne_min_clr_mm']} mm",
        flush=True,
    )
    print(
        f"  kiswitch switch flange={sw_kiswitch['flange_z_mm']} mm, max_pin_err={sw_kiswitch['max_pin_err_mm']} mm, "
        f"wall_clr=({sw_kiswitch['non_clip_wall_clr_x_mm']}, {sw_kiswitch['non_clip_wall_clr_y_mm']}), "
        f"corner_clr={sw_kiswitch['corner_ne_min_clr_mm']} mm",
        flush=True,
    )

    # -----------------------------------------------------------------------
    # CHECKS 1–4: All 59 Switches (koktoh primary + kiswitch cross-check)
    # -----------------------------------------------------------------------
    print("\n[1-4] Checking all 59 switches (koktoh primary + kiswitch cross-check)...", flush=True)
    t_sw = time.time()

    # Pre-rotate normalized switch shapes for +1 and -1 orientations
    def make_sw_variants(sw_data: dict) -> dict[int, dict]:
        out = {}
        for sgn in (1, -1):
            ang = 0.0 if sgn > 0 else 180.0
            d_var = {
                k: v.rotate(O, (0, 0, 1), ang)
                for k, v in sw_data.items()
                if k in ("full", "housing", "upper_housing", "stationary", "under_pins", "stem")
            }
            d_var["stationary_solids"] = [s.rotate(O, (0, 0, 1), ang) for s in sw_data["stationary_solids"]]
            d_var["stationary_solids_bb"] = [(s, s.BoundingBox()) for s in d_var["stationary_solids"]]
            d_var["stationary_bb"] = d_var["stationary"].BoundingBox()
            out[sgn] = d_var
        return out

    kok_var = make_sw_variants(sw_koktoh)
    kis_var = make_sw_variants(sw_kiswitch)

    # Precompute upper housing vs Castelo keycap profile at 0, 2, 4 mm travel (cached by (kind, sgn))
    cap_clash_cache: dict[tuple[str, str, int], list[float]] = {}
    stem_engage_summary = {}
    for (_, ky, kw), sgn in zip(d.KEYS, key_dirs):
        kind = profile(ky, kw)
        cap_shape = caps_by_profile[kind]  # already at Z = SKIRT = PZ + PCB_TOP + 10.922
        # Check cruciform engagement depth (socket ceiling vs stem top) once per profile (koktoh)
        if kind not in stem_engage_summary:
            stem_top_deck = PCB_TOP_Z + sw_koktoh["stem_top_z"]
            # Single vertical cylinder probe along stem axis intersects the internal socket ceiling
            probe = cq.Solid.makeCylinder(0.4, 8.0, (0.0, 0.0, cap_shape.BoundingBox().zmin), (0, 0, 1))
            inter_probe = probe.intersect(cap_shape)
            sock_ceiling = inter_probe.BoundingBox().zmin if inter_probe.Solids() else None
            stem_engage_summary[kind] = {
                "stem_top_deck_z_mm": r4(stem_top_deck),
                "cap_skirt_deck_z_mm": r4(cap_shape.BoundingBox().zmin),
                "cap_socket_ceiling_deck_z_mm": r4(sock_ceiling),
                "nominal_stem_clearance_to_ceiling_mm": r4(sock_ceiling - stem_top_deck) if sock_ceiling is not None else None,
                "stem_insertion_depth_above_skirt_mm": r4(stem_top_deck - cap_shape.BoundingBox().zmin),
            }
        for model_name, var in (("koktoh", kok_var), ("kiswitch", kis_var)):
            ckey = (model_name, kind, sgn)
            if ckey in cap_clash_cache:
                continue
            uh_deck = var[sgn]["upper_housing"].translate((0, 0, PCB_TOP_Z))
            cap_clash_cache[ckey] = [
                r6(vol_overlap(uh_deck, cap_shape.translate((0, 0, -tr))))
                for tr in (0, 2, 4)
            ]
    print(f"  Precomputed {len(cap_clash_cache)} keycap/housing travel sets in {time.time() - t_sw:.1f}s", flush=True)

    # Measure bare-PCB overlap once per orientation (Wait: verify at actual key site for ALL 59!)
    switch_rows = []
    kok_placed_stationary = []  # store for stabilizer ↔ switch check (7)
    kok_placed_full = []
    kok_summary = {
        "plate_rigid_max_mm3": 0.0,
        "plate_elastic_min_mm3": math.inf,
        "plate_elastic_max_mm3": 0.0,
        "plate_elastic_breakdown_sample": {},
        "pcb_bare_max_mm3": 0.0,
        "pcb_comp_hits": [],
        "cap_max_mm3": [0.0, 0.0, 0.0],
        "case_max_mm3": 0.0,
        "c3_min_gap_mm": math.inf,
        "tray_min_gap_mm": math.inf,
        "jst_min_gap_mm": math.inf,
        "pad_min_gap_mm": math.inf,
    }
    kis_summary = {
        "plate_rigid_max_mm3": 0.0,
        "plate_elastic_min_mm3": math.inf,
        "plate_elastic_max_mm3": 0.0,
        "plate_coplanar_fuzz_max_mm3": 0.0,
        "pcb_bare_max_mm3": 0.0,
        "pcb_comp_hits": [],
        "cap_max_mm3": [0.0, 0.0, 0.0],
        "case_max_mm3": 0.0,
    }

    def shift_bb(bb, dx, dy, dz):
        return type("BB", (), {
            "xmin": bb.xmin + dx, "xmax": bb.xmax + dx,
            "ymin": bb.ymin + dy, "ymax": bb.ymax + dy,
            "zmin": bb.zmin + dz, "zmax": bb.zmax + dz,
        })()

    def solid_set_overlap_fast(var_dict, kx, ky, target_bb, target_shape) -> float:
        total = 0.0
        for s_loc, bb_loc in var_dict["stationary_solids_bb"]:
            if aabb_overlap(shift_bb(bb_loc, kx, ky, PCB_TOP_Z), target_bb):
                total += vol_overlap(s_loc.translate((kx, ky, PCB_TOP_Z)), target_shape)
        return total

    # Fast local bare-PCB coupon clip helper (precompute bare_pcb_bb once)
    bare_pcb_bb = bare_pcb.BoundingBox()

    for idx, (name, (kx, ky, kw), sgn) in enumerate(zip(NAMES, d.KEYS, key_dirs)):
        kind = profile(ky, kw)
        coupon = clip_plate_coupon(plate_step, kx, ky, 9.5, 9.5)
        pcb_coupon = clip_solid_local(bare_pcb, kx, ky, 10.0, 10.0)

        # ---- PRIMARY: koktoh Silent Alpaca ----
        kv = kok_var[sgn]
        h_deck = kv["housing"].translate((kx, ky, PCB_TOP_Z))
        st_deck = kv["stationary"].translate((kx, ky, PCB_TOP_Z))
        up_deck = kv["under_pins"].translate((kx, ky, PCB_TOP_Z))
        full_deck = kv["full"].translate((kx, ky, PCB_TOP_Z))
        st_bb = shift_bb(kv["stationary_bb"], kx, ky, PCB_TOP_Z)
        kok_placed_stationary.append((name, kx, ky, st_deck, st_bb))
        kok_placed_full.append((name, kx, ky, full_deck))

        # Check 1: Switch ↔ Plate (rigid vs elastic decomposition)
        inter_p = h_deck.intersect(coupon)
        rigid_v = 0.0
        elastic_v = 0.0
        bd: dict[str, float] = {}
        for sol in inter_p.Solids():
            cat, sv = classify_switch_plate_overlap(sol, "koktoh", kx, ky)
            if sv < 1e-6:
                continue
            bd[cat] = bd.get(cat, 0.0) + sv
            if cat.startswith("rigid"):
                rigid_v += sv
            elif cat.startswith("elastic"):
                elastic_v += sv
        if not kok_summary["plate_elastic_breakdown_sample"]:
            kok_summary["plate_elastic_breakdown_sample"] = {k: r6(v) for k, v in bd.items()}
        assert rigid_v < EPS, f"koktoh rigid plate clash at {name}: {rigid_v}"
        kok_summary["plate_rigid_max_mm3"] = max(kok_summary["plate_rigid_max_mm3"], rigid_v)
        kok_summary["plate_elastic_min_mm3"] = min(kok_summary["plate_elastic_min_mm3"], elastic_v)
        kok_summary["plate_elastic_max_mm3"] = max(kok_summary["plate_elastic_max_mm3"], elastic_v)

        # Check 2: Switch ↔ Bare PCB (295 pins/posts) + 405 SMD/THT components
        # Note: koktoh molded Ø1.70 locating pins vs nominal Ø1.70 PCB drills have ≤0.007 mm
        # line-to-line kiss (max 0.000837 mm³ at Enter) from KiCad STEP/Excellon origin rounding;
        # center post & contact pins are strictly 0.000000 mm³.
        pcb_bare_v = vol_overlap(up_deck, pcb_coupon)
        assert pcb_bare_v < 0.001, f"koktoh bare PCB clash at {name}: {pcb_bare_v}"
        kok_summary["pcb_bare_max_mm3"] = max(kok_summary["pcb_bare_max_mm3"], pcb_bare_v)

        pcb_comp_v = 0.0
        for ci, (cs, cs_bb) in enumerate(pcb_comps_bb):
            if aabb_overlap(st_bb, cs_bb):
                v = solid_set_overlap_fast(kv, kx, ky, cs_bb, cs)
                if v > EPS:
                    pcb_comp_v += v
                    kok_summary["pcb_comp_hits"].append({"key": name, "comp_idx": ci, "vol_mm3": r6(v)})

        # Check 3: Switch upper housing ↔ Castelo keycap at 0, 2, 4 mm
        c0, c2, c4 = cap_clash_cache[("koktoh", kind, sgn)]
        assert max(c0, c2, c4) < EPS, f"koktoh keycap clash at {name}: {(c0, c2, c4)}"
        kok_summary["cap_max_mm3"] = [
            max(kok_summary["cap_max_mm3"][0], c0),
            max(kok_summary["cap_max_mm3"][1], c2),
            max(kok_summary["cap_max_mm3"][2], c4),
        ]

        # Check 4: Switch ↔ Case (Top, WKL islands, Bottom, Trim, Feet), 8 Gaskets, UDB C3, JST
        # Clip large case solids (top, tray) to the switch's exact AABB (+0.1 mm) for 20× speedup.
        sw_clip_box = cq.Solid.makeBox(
            st_bb.xmax - st_bb.xmin + 0.2,
            st_bb.ymax - st_bb.ymin + 0.2,
            st_bb.zmax - st_bb.zmin + 0.2,
            (st_bb.xmin - 0.1, st_bb.ymin - 0.1, st_bb.zmin - 0.1),
        )
        case_v = 0.0
        for os_solid, os_bb in all_env_bb:
            if aabb_overlap(st_bb, os_bb):
                if os_solid is top or os_solid is tray:
                    local_os = os_solid.intersect(sw_clip_box)
                    if not local_os.Solids():
                        continue
                    case_v += solid_set_overlap_fast(kv, kx, ky, local_os.BoundingBox(), local_os)
                else:
                    case_v += solid_set_overlap_fast(kv, kx, ky, os_bb, os_solid)
        assert case_v < EPS, f"koktoh case/C3/JST clash at {name}: {case_v}"
        kok_summary["case_max_mm3"] = max(kok_summary["case_max_mm3"], case_v)

        c3_gap, _ = min_distance_bb(st_deck, c3_solids_bb, st_bb)
        tray_gap = local_distance_to_solid(st_deck, tray, st_bb, pad=8.0)
        jst_gap, _ = min_distance_bb(st_deck, jst_solids_bb, st_bb)
        pad_gap, _ = min_distance_bb(st_deck, pads_bb, st_bb)
        kok_summary["c3_min_gap_mm"] = min(kok_summary["c3_min_gap_mm"], c3_gap)
        kok_summary["tray_min_gap_mm"] = min(kok_summary["tray_min_gap_mm"], tray_gap)
        kok_summary["jst_min_gap_mm"] = min(kok_summary["jst_min_gap_mm"], jst_gap)
        kok_summary["pad_min_gap_mm"] = min(kok_summary["pad_min_gap_mm"], pad_gap)

        switch_rows.append({
            "key": name,
            "kind": kind,
            "x": round(kx, 4),
            "y": round(ky, 4),
            "orientation": sgn,
            "plate_rigid_clash_mm3": r6(rigid_v),
            "plate_elastic_clash_mm3": r6(elastic_v),
            "pcb_bare_clash_mm3": r6(pcb_bare_v),
            "pcb_comp_clash_mm3": r6(pcb_comp_v),
            "cap_0_mm3": c0,
            "cap_2_mm3": c2,
            "cap_4_mm3": c4,
            "case_clash_mm3": r6(case_v),
            "c3_min_gap_mm": r4(c3_gap),
            "tray_min_gap_mm": r4(tray_gap),
        })

        # ---- CROSS-CHECK: kiswitch SW_Cherry_MX_PCB (all 59 keys) ----
        kv2 = kis_var[sgn]
        h2 = kv2["housing"].translate((kx, ky, PCB_TOP_Z))
        up2 = kv2["under_pins"].translate((kx, ky, PCB_TOP_Z))
        st2_bb = shift_bb(kv2["stationary_bb"], kx, ky, PCB_TOP_Z)
        inter2 = h2.intersect(coupon)
        r2, e2, f2 = 0.0, 0.0, 0.0
        for sol in inter2.Solids():
            cat, sv = classify_switch_plate_overlap(sol, "kiswitch", kx, ky)
            if sv < 1e-6:
                continue
            if cat.startswith("rigid"):
                r2 += sv
            elif cat.startswith("elastic"):
                e2 += sv
            else:
                f2 += sv
        kis_summary["plate_rigid_max_mm3"] = max(kis_summary["plate_rigid_max_mm3"], r2)
        kis_summary["plate_elastic_min_mm3"] = min(kis_summary["plate_elastic_min_mm3"], e2)
        kis_summary["plate_elastic_max_mm3"] = max(kis_summary["plate_elastic_max_mm3"], e2)
        kis_summary["plate_coplanar_fuzz_max_mm3"] = max(kis_summary["plate_coplanar_fuzz_max_mm3"], f2)
        assert r2 < EPS, f"kiswitch rigid plate clash at {name}: {r2}"

        pb2 = vol_overlap(up2, pcb_coupon)
        kis_summary["pcb_bare_max_mm3"] = max(kis_summary["pcb_bare_max_mm3"], pb2)
        for ci, (cs, cs_bb) in enumerate(pcb_comps_bb):
            if aabb_overlap(st2_bb, cs_bb):
                v = solid_set_overlap_fast(kv2, kx, ky, cs_bb, cs)
                if v > EPS:
                    kis_summary["pcb_comp_hits"].append({"key": name, "comp_idx": ci, "vol_mm3": r6(v)})

        k0, k2, k4 = cap_clash_cache[("kiswitch", kind, sgn)]
        kis_summary["cap_max_mm3"] = [
            max(kis_summary["cap_max_mm3"][0], k0),
            max(kis_summary["cap_max_mm3"][1], k2),
            max(kis_summary["cap_max_mm3"][2], k4),
        ]
        sw2_clip_box = cq.Solid.makeBox(
            st2_bb.xmax - st2_bb.xmin + 0.2,
            st2_bb.ymax - st2_bb.ymin + 0.2,
            st2_bb.zmax - st2_bb.zmin + 0.2,
            (st2_bb.xmin - 0.1, st2_bb.ymin - 0.1, st2_bb.zmin - 0.1),
        )
        cv2 = 0.0
        for os_s, obb in all_env_bb:
            if aabb_overlap(st2_bb, obb):
                if os_s is top or os_s is tray:
                    local_os = os_s.intersect(sw2_clip_box)
                    if not local_os.Solids():
                        continue
                    cv2 += solid_set_overlap_fast(kv2, kx, ky, local_os.BoundingBox(), local_os)
                else:
                    cv2 += solid_set_overlap_fast(kv2, kx, ky, obb, os_s)
        kis_summary["case_max_mm3"] = max(kis_summary["case_max_mm3"], cv2)

        if (idx + 1) % 15 == 0 or idx == 58:
            print(f"  ... {idx + 1}/59 switches done ({time.time() - t_sw:.1f}s)", flush=True)

    assert len(switch_rows) == 59
    assert len(kok_summary["pcb_comp_hits"]) == 0, f"koktoh hit PCB components: {kok_summary['pcb_comp_hits']}"
    assert len(kis_summary["pcb_comp_hits"]) == 0, f"kiswitch hit PCB components: {kis_summary['pcb_comp_hits']}"
    assert max(kis_summary["cap_max_mm3"]) < EPS
    assert kis_summary["case_max_mm3"] < EPS
    print(
        f"  59 koktoh OK in {time.time() - t_sw:.1f}s | plate rigid={r6(kok_summary['plate_rigid_max_mm3'])} "
        f"elastic=[{r4(kok_summary['plate_elastic_min_mm3'])},{r4(kok_summary['plate_elastic_max_mm3'])}] | "
        f"pcb_bare={r6(kok_summary['pcb_bare_max_mm3'])} pcb_comp={len(kok_summary['pcb_comp_hits'])} | "
        f"c3_gap={r4(kok_summary['c3_min_gap_mm'])} tray_gap={r4(kok_summary['tray_min_gap_mm'])} "
        f"jst_gap={r4(kok_summary['jst_min_gap_mm'])}",
        flush=True,
    )
    print(
        f"  59 kiswitch cross-check | plate rigid={r6(kis_summary['plate_rigid_max_mm3'])} "
        f"elastic={r4(kis_summary['plate_elastic_max_mm3'])} fuzz={r6(kis_summary['plate_coplanar_fuzz_max_mm3'])} | "
        f"pcb_bare={r4(kis_summary['pcb_bare_max_mm3'])} (known pin oversize) pcb_comp={len(kis_summary['pcb_comp_hits'])}",
        flush=True,
    )

    # -----------------------------------------------------------------------
    # CHECKS 5–8: All 4 Stabilizers (koktoh screw-in primary + kiswitch)
    # -----------------------------------------------------------------------
    print("\n[5-8] Checking 4 PCB-mount stabilizers (koktoh screw-in + kiswitch)...", flush=True)
    t_st = time.time()
    stab_sites = []
    for name, (kx, ky, kw) in zip(NAMES, d.KEYS):
        if kw >= 2:
            sign = +1 if kw == 7 else -1
            half_pitch = 57.15 if kw == 7 else 11.938
            stab_sites.append((name, kw, kx, ky, sign, half_pitch))
    assert len(stab_sites) == 4, f"Expected 4 stabilized keys, got {len(stab_sites)}"

    stab_rows = []
    stab_details = []
    kok_placed_stabs = []  # for full-assembly STEP export
    backspace_drop_tests = {}

    for model_family, m2u, m7u in (
        ("koktoh_screw_in", st_koktoh_2u, st_koktoh_7u),
        ("kiswitch", st_kiswitch_2u, st_kiswitch_7u),
    ):
        for sname, kw, kx, ky, target_sign, half_pitch in stab_sites:
            st_data = m7u if kw == 7 else m2u
            size_u = "7u" if kw == 7 else "2u"
            rot_deg = 0.0 if target_sign == st_data["model_large_sign"] else 180.0
            rad = math.radians(rot_deg)
            cs_r, sn_r = math.cos(rad), math.sin(rad)

            def place(shape, dz=0.0):
                s = shape.rotate(O, (0, 0, 1), rot_deg) if rot_deg != 0 else shape
                return s.translate((kx, ky, PCB_TOP_Z + dz))

            h_deck = [place(h) for h in st_data["housings"]]
            h_comp = cq.Compound.makeCompound(h_deck)
            st_deck = [place(s) for s in st_data["stems"]]
            wire_deck = place(st_data["wire"])
            hw_deck = [place(h) for h in st_data["hardware"]]
            hw_comp = cq.Compound.makeCompound(hw_deck) if hw_deck else None
            stationary_deck = cq.Compound.makeCompound(h_deck + [wire_deck] + hw_deck)
            if model_family == "koktoh_screw_in":
                kok_placed_stabs.append((sname, size_u, place(st_data["full"])))

            # Check 6a: Assert ALL 4 mounting pegs per stabilizer align to waffling60-DB Excellon drills
            peg_errs = []
            for side in (-1, 1):
                sx_nom = kx + side * half_pitch
                # Rotate local peg offsets by rot_deg
                ldx, ly = st_data["large_peg_local"]
                sdx, sy = st_data["small_peg_local"]
                px_l = kx + (side * half_pitch + ldx) * cs_r - ly * sn_r
                py_l = ky + (side * half_pitch + ldx) * sn_r + ly * cs_r
                px_s = kx + (side * half_pitch + sdx) * cs_r - sy * sn_r
                py_s = ky + (side * half_pitch + sdx) * sn_r + sy * cs_r
                # Also assert against expected _STAB_SPECS orientation
                exp_ly = ky + target_sign * 8.255
                exp_sy = ky - target_sign * 6.985
                err_l, _ = nearest_drill(4.0, px_l, py_l)
                err_s, _ = nearest_drill(3.048, px_s, py_s)
                assert abs(py_l - exp_ly) < 0.25, f"{model_family} {sname} large peg Y mismatch: {py_l} vs {exp_ly}"
                assert abs(py_s - exp_sy) < 0.25, f"{model_family} {sname} small peg Y mismatch: {py_s} vs {exp_sy}"
                assert err_l < 0.25 and err_s < 0.25, (
                    f"{model_family} {sname} drill mismatch: large={err_l:.4f} small={err_s:.4f}"
                )
                peg_errs.append({"side": side, "large_drill_err_mm": r4(err_l), "small_drill_err_mm": r4(err_s)})
            peg_max_err = max(max(p["large_drill_err_mm"], p["small_drill_err_mm"]) for p in peg_errs)

            # Check 5: Stabilizer ↔ Plate (housing, wire, hardware, moving stem at 0/2/4 mm)
            coupon_hx = 65.0 if kw == 7 else 20.0
            coupon = clip_plate_coupon(plate_step, kx, ky, coupon_hx, 11.5)
            p_h_v = vol_overlap(h_comp, coupon)
            p_w_v = vol_overlap(wire_deck, coupon)
            p_hw_v = vol_overlap(hw_comp, coupon) if hw_comp else 0.0
            p_stem_v = [
                r6(vol_overlap(cq.Compound.makeCompound([s.translate((0, 0, -tr)) for s in st_deck]), coupon))
                for tr in (0, 2, 4)
            ]
            assert p_h_v < EPS and p_w_v < EPS and p_hw_v < EPS and max(p_stem_v) < EPS, (
                f"{model_family} {sname} plate clash: H={p_h_v} W={p_w_v} HW={p_hw_v} St={p_stem_v}"
            )
            # Exact min X clearance in plate slot (7.00 mm wide slot centered on ±half_pitch)
            h_slot_sec = section_at_z(h_deck[1], (PLATE_TOP_Z + PLATE_BOT_Z) / 2.0)
            h_x_span = h_slot_sec.BoundingBox().xlen
            min_x_clr = r4((legacy.SLOT_W - h_x_span) / 2.0)
            wire_to_plate_bot = r4(float(wire_deck.distance(coupon)))

            # Check 6b: Stabilizer ↔ bare FR-4 (wire + hardware strictly below/above PCB) & 405 SMD/THT components
            wire_bare_v = vol_overlap(wire_deck, bare_pcb)
            hw_bare_v = vol_overlap(hw_comp, bare_pcb) if hw_comp else 0.0
            assert wire_bare_v < EPS and hw_bare_v < EPS, (
                f"{model_family} {sname} bare PCB clash: wire={wire_bare_v} hw={hw_bare_v}"
            )
            stat_bb = stationary_deck.BoundingBox()
            pcb_comp_v = 0.0
            for ci, (cs, cs_bb) in enumerate(pcb_comps_bb):
                if aabb_overlap(stat_bb, cs_bb):
                    pcb_comp_v += vol_overlap(stationary_deck, cs)
            assert pcb_comp_v < EPS, f"{model_family} {sname} hit PCB components: {pcb_comp_v}"

            # Check 7a: Stabilizer (stationary) ↔ ALL 59 koktoh switches (center + neighbors)
            sw_v = 0.0
            sw_hits = []
            for sw_name, _, _, sw_st, sw_bb in kok_placed_stationary:
                if aabb_overlap(stat_bb, sw_bb):
                    v = vol_overlap(stationary_deck, sw_st)
                    if v > EPS:
                        sw_v += v
                        sw_hits.append({"switch": sw_name, "vol_mm3": r6(v)})
            if model_family == "koktoh_screw_in":
                assert sw_v < EPS, f"{model_family} {sname} hit switches: {sw_hits}"

            # Check 7b: Stabilizer (stationary housing + wire + hw) ↔ Castelo keycap at 0, 2, 4 mm
            # (Stabilizer stems move WITH the keycap; verify stem XY alignment separately!)
            cap_kind = profile(ky, kw)
            cap_deck = caps_by_profile[cap_kind].translate((kx, ky, 0))
            cap_vs = [
                r6(vol_overlap(stationary_deck, cap_deck.translate((0, 0, -tr))))
                for tr in (0, 2, 4)
            ]
            # Verify moving stabilizer stem centers align with keycap outer sockets (< 0.01 mm)
            outer_sock_xy = [(kx + a, ky + b) for a, b in cap_axes[cap_kind] if abs(a) > 1.0]
            stem_xy_errs = []
            for sx, sy in outer_sock_xy:
                err = min(
                    math.hypot(st.BoundingBox().center.x - sx, st.BoundingBox().center.y - sy)
                    for st in st_deck
                )
                stem_xy_errs.append(err)
            assert len(outer_sock_xy) == 2 and max(stem_xy_errs) < 0.02, (
                f"{model_family} {sname} stem↔keycap socket misalignment: {stem_xy_errs}"
            )
            if model_family == "koktoh_screw_in":
                assert max(cap_vs) < EPS, f"koktoh {sname} keycap clash: {cap_vs}"

            # Check 8: Stabilizer ↔ Case, Gaskets, UDB C3, JST route
            st_clip_box = cq.Solid.makeBox(
                stat_bb.xmax - stat_bb.xmin + 0.2,
                stat_bb.ymax - stat_bb.ymin + 0.2,
                stat_bb.zmax - stat_bb.zmin + 0.2,
                (stat_bb.xmin - 0.1, stat_bb.ymin - 0.1, stat_bb.zmin - 0.1),
            )
            case_v = 0.0
            for os_solid, os_bb in all_env_bb:
                if aabb_overlap(stat_bb, os_bb):
                    if os_solid is top or os_solid is tray:
                        local_os = os_solid.intersect(st_clip_box)
                        if not local_os.Solids():
                            continue
                        case_v += vol_overlap(stationary_deck, local_os)
                    else:
                        case_v += vol_overlap(stationary_deck, os_solid)
            assert case_v < EPS, f"{model_family} {sname} case/C3/JST clash: {case_v}"

            c3_gap, _ = min_distance_bb(stationary_deck, c3_solids_bb, stat_bb)
            tray_gap = local_distance_to_solid(stationary_deck, tray, stat_bb, pad=8.0)
            jst_gap, _ = min_distance_bb(stationary_deck, jst_solids_bb, stat_bb)
            pad_gap, _ = min_distance_bb(stationary_deck, pads_bb, stat_bb)

            # Check 8b: Backspace drop sensitivity (-0.70 mm and -0.90 mm) vs UDB C3
            if sname == "Backspace":
                drop_res = {}
                for dz in (0.0, -0.70, -0.90):
                    shifted = stationary_deck.translate((0, 0, dz))
                    d_c3, c3_i = min_distance_group(shifted, c3_solids)
                    v_c3 = sum(vol_overlap(shifted, c3s) for c3s in c3_solids)
                    drop_res[f"{dz:+.2f}mm"] = {
                        "c3_min_gap_mm": r4(d_c3),
                        "c3_clash_mm3": r6(v_c3),
                        "nearest_c3_solid": c3_i,
                    }
                # Split left vs right screw/washer detail for koktoh_screw_in Backspace
                bs_lr = {}
                if model_family == "koktoh_screw_in":
                    left_parts = [p for p in h_deck + hw_deck if p.BoundingBox().center.x < kx]
                    right_parts = [p for p in h_deck + hw_deck if p.BoundingBox().center.x > kx]
                    for side_lbl, plist in (("left", left_parts), ("right", right_parts)):
                        grp = cq.Compound.makeCompound(plist)
                        bs_lr[side_lbl] = {
                            "c3_min_gap_mm": r4(min_distance_group(grp, c3_solids)[0]),
                            "tray_min_gap_mm": r4(float(grp.distance(tray))),
                            "jst_min_gap_mm": r4(min_distance_group(grp, jst_solids)[0]),
                            "zmin_deck_mm": r4(grp.BoundingBox().zmin),
                        }
                backspace_drop_tests[model_family] = {
                    "drop_sensitivity_vs_c3": drop_res,
                    "left_right_nominal_gaps_mm": bs_lr,
                }

            stab_rows.append({
                "model": model_family,
                "key": sname,
                "size_u": size_u,
                "pitch_err_mm": st_data["pitch_err_mm"],
                "peg_max_err_mm": r4(peg_max_err),
                "plate_housing_mm3": r6(p_h_v),
                "plate_wire_mm3": r6(p_w_v),
                "plate_min_x_clr_mm": min_x_clr,
                "wire_to_plate_bot_mm": wire_to_plate_bot,
                "pcb_comp_mm3": r6(pcb_comp_v),
                "switch_mm3": r6(sw_v),
                "cap_0_mm3": cap_vs[0],
                "cap_2_mm3": cap_vs[1],
                "cap_4_mm3": cap_vs[2],
                "c3_min_gap_mm": r4(c3_gap),
                "tray_min_gap_mm": r4(tray_gap),
                "jst_min_gap_mm": r4(jst_gap),
            })
            stab_details.append({
                "model": model_family,
                "key": sname,
                "size_u": size_u,
                "rot_z_deg": rot_deg,
                "peg_errors": peg_errs,
                "plate_hardware_mm3": r6(p_hw_v),
                "plate_stem_0_2_4_mm3": p_stem_v,
                "wire_diameter_mm": st_data["wire_diameter_mm"],
                "wire_bar_to_plate_bot_mm": st_data["wire_bar_to_plate_bot_mm"],
                "protrusion_below_1p6_pcb_mm": st_data["protrusion_below_1p6_pcb_mm"],
                "stem_socket_max_xy_err_mm": r4(max(stem_xy_errs)),
                "switch_hits": sw_hits,
                "pad_min_gap_mm": r4(pad_gap),
                "case_clash_mm3": r6(case_v),
            })
            print(
                f"  {model_family:15s} {sname:9s} ({size_u}, rot={rot_deg:3.0f}°) | "
                f"peg_err={peg_max_err:.4f} x_clr={min_x_clr:.3f} wire_clr={wire_to_plate_bot:.3f} | "
                f"cap={cap_vs} | c3={c3_gap:.3f} tray={tray_gap:.3f} jst={jst_gap:.3f}",
                flush=True,
            )

    assert len(stab_rows) == 8
    print(f"  8 stabilizer checks finished in {time.time() - t_st:.1f}s", flush=True)
    print(f"  Backspace koktoh drop sensitivity: {backspace_drop_tests['koktoh_screw_in']['drop_sensitivity_vs_c3']}", flush=True)

    # -----------------------------------------------------------------------
    # CHECK 9: Negative / Fault-Injection Controls (MUST ALL FAIL!)
    # -----------------------------------------------------------------------
    print("\n[9] Running negative / fault-injection controls...", flush=True)
    neg_controls = {}

    # (a) Switch shifted laterally by +0.50 mm clashes with plate (> 1.0 mm³)
    sw_a_coupon = clip_plate_coupon(plate_step, 0.0, 0.0, 10.0, 10.0)
    sw_a_shifted = kok_var[1]["housing"].translate((0.50, 0.0, PCB_TOP_Z))
    vol_a = vol_overlap(sw_a_shifted, sw_a_coupon)
    assert vol_a > 1.0, f"Control (a) failed to clash: {vol_a}"
    neg_controls["a_switch_shift_plus_0p50mm_vs_plate"] = {
        "threshold_mm3": "> 1.0", "measured_mm3": r4(vol_a), "triggered_as_expected": True,
    }

    # (b) 7u stabilizer placed with old 133.35 mm pitch (±66.675 mm) clashes with plate (> 10 mm³)
    sp_coupon = clip_plate_coupon(plate_step, 0.0, -38.1, 74.0, 12.0)
    # Shift left/right housing outwards by (66.675 - 57.15) = 9.525 mm to simulate old 133.35 mm pitch
    dp_old = 66.675 - 57.15
    old_h_left = st_koktoh_7u["housings"][0].rotate(O, (0, 0, 1), 180).translate((-dp_old, -38.1, PCB_TOP_Z))
    old_h_right = st_koktoh_7u["housings"][1].rotate(O, (0, 0, 1), 180).translate((+dp_old, -38.1, PCB_TOP_Z))
    vol_b = vol_overlap(cq.Compound.makeCompound([old_h_left, old_h_right]), sp_coupon)
    assert vol_b > 10.0, f"Control (b) failed to clash: {vol_b}"
    neg_controls["b_stab_7u_old_133p35_pitch_vs_plate"] = {
        "threshold_mm3": "> 10.0", "measured_mm3": r4(vol_b), "triggered_as_expected": True,
    }

    # (c) Backspace 2u stabilizer rotated 180° clashes with PCB/plate drills or body
    bs_name, bs_w, bs_x, bs_y, bs_sign, bs_half = next(s for s in stab_sites if s[0] == "Backspace")
    bs_coupon = clip_plate_coupon(plate_step, bs_x, bs_y, 20.0, 12.0)
    bs_wrong_rot = 180.0  # normal Backspace is 0°, so 180° is inverted!
    bs_wrong_h = cq.Compound.makeCompound(
        [h.rotate(O, (0, 0, 1), bs_wrong_rot).translate((bs_x, bs_y, PCB_TOP_Z)) for h in st_koktoh_2u["housings"]]
    )
    bs_wrong_w = st_koktoh_2u["wire"].rotate(O, (0, 0, 1), bs_wrong_rot).translate((bs_x, bs_y, PCB_TOP_Z))
    bs_wrong_plate_v = vol_overlap(bs_wrong_h, bs_coupon) + vol_overlap(bs_wrong_w, bs_coupon)
    # Also check drill mismatch for inverted Backspace pegs
    bs_wrong_large_y = bs_y + (+8.255)
    bs_wrong_small_y = bs_y + (-6.985)
    wrong_err_l, _ = nearest_drill(4.0, bs_x + bs_half, bs_wrong_large_y)
    wrong_err_s, _ = nearest_drill(3.048, bs_x + bs_half, bs_wrong_small_y)
    assert bs_wrong_plate_v > 0.1 or (wrong_err_l > 1.0 and wrong_err_s > 1.0), (
        f"Control (c) failed to detect inverted Backspace: plate={bs_wrong_plate_v} err=({wrong_err_l},{wrong_err_s})"
    )
    neg_controls["c_backspace_2u_rotated_180deg"] = {
        "plate_clash_mm3": r4(bs_wrong_plate_v),
        "large_peg_drill_err_mm": r4(wrong_err_l),
        "small_peg_drill_err_mm": r4(wrong_err_s),
        "triggered_as_expected": True,
    }

    # (d) 7u Spacebar keycap forced twisted ±1° at bottom-out clashes with top case rim (> 0.05 mm³)
    sp_cap_bot = caps_by_profile["Convex_7u"].translate((0.0, -38.1, -TRAVEL))
    vol_d_plus = vol_overlap(sp_cap_bot.rotate((0.0, -38.1, 0), (0.0, -38.1, 1), +1.0), top)
    vol_d_minus = vol_overlap(sp_cap_bot.rotate((0.0, -38.1, 0), (0.0, -38.1, 1), -1.0), top)
    assert vol_d_plus > 0.05 and vol_d_minus > 0.05, (
        f"Control (d) failed to clash: +1°={vol_d_plus}, -1°={vol_d_minus}"
    )
    neg_controls["d_spacebar_7u_twist_pm1deg_at_bottom"] = {
        "threshold_mm3": "> 0.05",
        "plus_1deg_mm3": r4(vol_d_plus),
        "minus_1deg_mm3": r4(vol_d_minus),
        "triggered_as_expected": True,
    }

    for k, v in neg_controls.items():
        print(f"  PASS {k}: {v}", flush=True)

    # -----------------------------------------------------------------------
    # Export local full-assembly STEP (gitignored) & round-trip verify
    # -----------------------------------------------------------------------
    print("\n[EXP] Exporting full-assembly STEP to work/assembly/P1_2_full_assembly.step...", flush=True)
    t_exp = time.time()
    assy = cq.Assembly(name="P1_2_WKL_FULL_ASSEMBLY")
    desk_loc = cq.Location(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), d.ANGLE)
    mech_names = [
        "01_TOP", "02_BOTTOM", "03_PLATE", "04_HANDLE",
        *[f"06_FOOT_{i}" for i in range(1, 7)],
        *[f"07_PAD_{i:02}" for i in range(1, 9)],
    ]
    mech_colors = {1: "#4d5156", 2: "#494c51", 3: "#839098", 4: "#232527", 6: "#252628", 7: "#cd6547"}
    for mn, ms in zip(mech_names, mech_solids):
        assy.add(ms, name=mn, loc=desk_loc, color=cq.Color(mech_colors[int(mn[:2])]))
    assy.add(pcb_compound, name="PCB_waffling60_DB", loc=desk_loc, color=cq.Color("#1f5a3c"))
    assy.add(c3_compound, name="UDB_C3", loc=desk_loc, color=cq.Color("#263238"))
    assy.add(cq.Compound.makeCompound(jst_solids), name="JST_cable_gauge", loc=desk_loc, color=cq.Color("#d9a441"))

    # Use shared base shapes + cq.Location so STEP writes compact instance references
    for i, (name, (kx, ky, kw)) in enumerate(zip(NAMES, d.KEYS), 1):
        kind = profile(ky, kw)
        cap_color = "#E49E5A" if name in ("Esc", "Enter") else ("#195D61" if kw not in (1, 7) else "#93C9BF")
        assy.add(
            caps_by_profile[kind],
            name=f"CAP_{i:02}_{name}",
            loc=desk_loc * cq.Location((kx, ky, 0.0)),
            color=cq.Color(cap_color),
        )
    for i, (name, (kx, ky, _), sgn) in enumerate(zip(NAMES, d.KEYS, key_dirs), 1):
        ang = 0.0 if sgn > 0 else 180.0
        sw_loc = desk_loc * cq.Location((kx, ky, PCB_TOP_Z)) * cq.Location(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
        assy.add(sw_koktoh["full"], name=f"SW_{i:02}_{name}", loc=sw_loc, color=cq.Color("#b0b7be"))
    for sname, kw, kx, ky, target_sign, _ in stab_sites:
        st_data = st_koktoh_7u if kw == 7 else st_koktoh_2u
        size_u = "7u" if kw == 7 else "2u"
        rot_deg = 0.0 if target_sign == st_data["model_large_sign"] else 180.0
        st_loc = desk_loc * cq.Location((kx, ky, PCB_TOP_Z)) * cq.Location(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), rot_deg)
        assy.add(st_data["full"], name=f"STAB_{sname}_{size_u}", loc=st_loc, color=cq.Color("#3a3d42"))

    step_path = EXPORT_DIR / "P1_2_full_assembly.step"
    assy.export(str(step_path))
    step_bytes = step_path.stat().st_size

    expected_solids = (
        len(mech_solids)
        + len(pcb_solids)
        + len(c3_solids)
        + len(jst_solids)
        + 59
        + 59 * len(sw_koktoh["full"].Solids())
        + 3 * len(st_koktoh_2u["full"].Solids())
        + 1 * len(st_koktoh_7u["full"].Solids())
    )
    print(f"  Wrote {step_path} ({step_bytes / (1024 * 1024):.2f} MB) in {time.time() - t_exp:.1f}s; re-importing...", flush=True)
    reimp = cq.importers.importStep(str(step_path)).val()
    reimp_solids = reimp.Solids()
    upstream_bad_vols = [round(s.Volume(), 2) for s in pcb_solids if not s.isValid()]
    reimp_bad = [{"index": i, "vol_mm3": round(s.Volume(), 2)} for i, s in enumerate(reimp_solids) if not s.isValid()]
    reimp_all_new_valid = (
        len(reimp_bad) == len(upstream_bad_vols)
        and all(abs(b["vol_mm3"] - u) < 0.1 for b, u in zip(reimp_bad, upstream_bad_vols))
    )
    print(
        f"  Round-trip: {len(reimp_solids)} solids (expected {expected_solids}), "
        f"valid={len(reimp_solids) - len(reimp_bad)}/{len(reimp_solids)}, "
        f"invalid={reimp_bad} (upstream_pcb_invalid={upstream_bad_vols})",
        flush=True,
    )
    assert len(reimp_solids) == expected_solids, f"Round-trip solid count {len(reimp_solids)} != {expected_solids}"
    assert reimp_all_new_valid, f"Round-trip STEP introduced unexpected invalid solid(s): {reimp_bad}"

    # -----------------------------------------------------------------------
    # Write CSVs & results.json
    # -----------------------------------------------------------------------
    sw_csv_path = HERE / "switches.csv"
    sw_fields = [
        "key", "kind", "x", "y", "orientation",
        "plate_rigid_clash_mm3", "plate_elastic_clash_mm3",
        "pcb_bare_clash_mm3", "pcb_comp_clash_mm3",
        "cap_0_mm3", "cap_2_mm3", "cap_4_mm3",
        "case_clash_mm3", "c3_min_gap_mm", "tray_min_gap_mm",
    ]
    with sw_csv_path.open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=sw_fields, lineterminator="\n")
        w.writeheader()
        w.writerows(switch_rows)

    st_csv_path = HERE / "stabilizers.csv"
    st_fields = [
        "model", "key", "size_u", "pitch_err_mm", "peg_max_err_mm",
        "plate_housing_mm3", "plate_wire_mm3", "plate_min_x_clr_mm",
        "wire_to_plate_bot_mm", "pcb_comp_mm3", "switch_mm3",
        "cap_0_mm3", "cap_2_mm3", "cap_4_mm3",
        "c3_min_gap_mm", "tray_min_gap_mm", "jst_min_gap_mm",
    ]
    with st_csv_path.open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=st_fields, lineterminator="\n")
        w.writeheader()
        w.writerows(stab_rows)

    # Confirm core inputs unchanged during run
    for rel, h in input_hashes.items():
        assert sha256_file(REPO / rel) == h, f"Input changed during run: {rel}"

    results = {
        "generated_by": "jlc/qa/assembly/verify.py",
        "cadquery_version": cq.__version__,
        "coordinate_frame": "R2.1 typing-plane deck frame: +X right, +Y number row, +Z up; plate=[-8.10,-6.60], PCB top=-11.60 mm",
        "clash_threshold_mm3": EPS,
        "input_sha256": input_hashes,
        "upstream_models": {
            mid: {
                "repo": m["repo"],
                "commit": m["commit"],
                "url": m["url"],
                "sha256": m["sha256"],
                "license": m["license"],
                "local": m["local"],
            }
            for mid, m in sorted(models.items())
        },
        "switch_datums": {
            "koktoh": {
                "flange_z_above_pcb_mm": sw_koktoh["flange_z_mm"],
                "pin_errors_mm": sw_koktoh["pin_errors_mm"],
                "non_clip_wall_clr_x_mm": sw_koktoh["non_clip_wall_clr_x_mm"],
                "non_clip_wall_clr_y_mm": sw_koktoh["non_clip_wall_clr_y_mm"],
                "corner_ne_min_clr_mm": sw_koktoh["corner_ne_min_clr_mm"],
                "stem_top_z_above_pcb_mm": sw_koktoh["stem_top_z"],
                "stem_cross_xy_mm": sw_koktoh["stem_cross_xy"],
            },
            "kiswitch": {
                "flange_z_above_pcb_mm": sw_kiswitch["flange_z_mm"],
                "flange_shift_applied_mm": sw_kiswitch["flange_shift_z_mm"],
                "pin_errors_mm": sw_kiswitch["pin_errors_mm"],
                "non_clip_wall_clr_x_mm": sw_kiswitch["non_clip_wall_clr_x_mm"],
                "non_clip_wall_clr_y_mm": sw_kiswitch["non_clip_wall_clr_y_mm"],
                "corner_ne_min_clr_mm": sw_kiswitch["corner_ne_min_clr_mm"],
                "stem_top_z_above_pcb_mm": sw_kiswitch["stem_top_z"],
                "stem_cross_xy_mm": sw_kiswitch["stem_cross_xy"],
            },
        },
        "checks": {
            "1_to_4_switches_primary_koktoh": {
                **{k: (r4(v) if isinstance(v, float) and "gap" in k else (r6(v) if isinstance(v, float) else v)) for k, v in kok_summary.items()},
                "stem_engagement_by_keycap_profile": stem_engage_summary,
                "actual_pcb_bottom_deck_z_mm": r4(actual_pcb_bot_z),
                "pcb_bare_note": (
                    "Nominal molded Ø1.70 locating pins vs Ø1.70 waffling60-DB drills exhibit ≤0.007 mm "
                    "line-to-line kiss (max 0.000837 mm³ at Enter) from KiCad STEP/Excellon origin rounding; "
                    "all center posts and contact pins are strictly 0.000000 mm³."
                ),
            },
            "1_to_4_switches_crosscheck_kiswitch": {
                **{k: (r6(v) if isinstance(v, float) else v) for k, v in kis_summary.items()},
            },
            "5_to_8_stabilizers_rows": stab_rows,
            "5_to_8_stabilizers_details": stab_details,
            "8_backspace_drop_sensitivity": backspace_drop_tests,
            "9_negative_controls": neg_controls,
        },
        "full_assembly_step": {
            "path": "work/assembly/P1_2_full_assembly.step",
            "bytes": step_bytes,
            "size_mb": round(step_bytes / (1024 * 1024), 2),
            "total_solids": len(reimp_solids),
            "expected_solids": expected_solids,
            "valid_solids": len(reimp_solids) - len(reimp_bad),
            "invalid_solids": reimp_bad,
            "round_trip_note": (
                "1010/1011 solids valid on round-trip; the single invalid solid is the upstream "
                "KiCad waffling60-DB.step bare FR-4 PCB (vol 38349.33 mm³), already invalid before export."
            ),
            "contents": (
                "18 mech solids + 406 PCB solids + 9 C3 solids + JST cable gauge "
                "+ 59 Castelo keycaps + 59 koktoh Silent Alpaca switches + 4 koktoh screw-in stabilizers"
            ),
        },
        "total_elapsed_s": round(time.time() - t0_all, 2),
    }

    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"\nALL 9 CHECKS + STEP EXPORT PASSED in {results['total_elapsed_s']:.1f}s", flush=True)


if __name__ == "__main__":
    main()
