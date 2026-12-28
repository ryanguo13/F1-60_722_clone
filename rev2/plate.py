"""MX WKL plate and checks against the supplied waffling60-DB files, all in mm.

The XY origin is the centre of the 15u by 5u switch grid. +Y faces the number
row and Z=0 is the plate's upper face. Run this module to audit without export.
"""
from pathlib import Path
import math
import re
from zipfile import ZipFile

import cadquery as cq


REF = Path(__file__).resolve().parents[1] / "ref" / "waffling60"
U = 19.05
W, H, T, R = 286.5, 100.8, 1.5, 2.4
MX, MX_R = 14.0, 0.3
SLOT_W, SLOT_H, SLOT_R, SLOT_SHIFT = 7.0, 17.2, 0.5, 0.4
PCB_TOP = -5.0
# Origin in the supplied Excellon and STEP before rotation, from the 1u grid.
PCB_X, PCB_Y = -142.5, 47.315
ROWS = (
    [1] * 13 + [2],
    [1.5] + [1] * 12 + [1.5],
    [1.75] + [1] * 11 + [2.25],
    [2.25] + [1] * 10 + [1.75, 1],
    [1.5, -1, 1.5, 7, 1.5, -1, 1.5],  # negative widths are blockers
)


def _layout():
    for i, row in enumerate(ROWS):
        left = -7.5
        for width in row:
            if width > 0:
                yield (left + width / 2) * U, (2 - i) * U, width
            left += abs(width)
        assert left == 7.5


KEYS = list(_layout())
# The sign points from the key axis towards the larger stabilizer drill.
_STAB_SPECS = [
    (cx + side * (66.675 if w == 7 else 11.938), cy, 1 if w == 7 else -1)
    for cx, cy, w in KEYS if w >= 2 for side in (-1, 1)
]
STABS = [(x, y) for x, y, _ in _STAB_SPECS]
SLOTS = [(x, y + sign * SLOT_SHIFT) for x, y, sign in _STAB_SPECS]


def _rectangle(width, height, radius):
    wire = cq.Workplane("XY").rect(width, height).val()
    return wire.fillet2D(radius, wire.Vertices())


def make_plate() -> cq.Shape:
    """One closed solid, including 59 switch cutouts and 8 PCB-stab clearances."""
    outside = _rectangle(W, H, R)
    mx = _rectangle(MX, MX, MX_R)
    stab = _rectangle(SLOT_W, SLOT_H, SLOT_R)
    holes = [mx.translate((x, y, 0)) for x, y, _ in KEYS]
    holes.extend(stab.translate((x, y, 0)) for x, y in SLOTS)
    return cq.Solid.extrudeLinear(outside, holes, (0, 0, -T))


def pcb_reference() -> cq.Shape:
    """Import the full component assembly. Flip about Y to expose the switch face."""
    assembly = cq.importers.importStep(str(REF / "waffling60-DB.step")).val()
    bare = max(assembly.Solids(), key=lambda solid: solid.Volume())
    # In the original file, the components are on top and FR-4 occupies Z<0.
    z0 = bare.BoundingBox().zmin
    return assembly.rotate((0, 0, 0), (0, 1, 0), 180).translate(
        (PCB_X, -PCB_Y, z0 + PCB_TOP)
    )


def _drills():
    """Parse the supplied metric 4:3 Excellon file, including modal X/Y values."""
    with ZipFile(REF / "waffling60-DB-gbr.zip") as archive:
        raw = archive.read("Waffling60-DB-RoundHoles.TXT").decode("ascii")
    header, data = raw.split("%", 1)
    assert "FILE_FORMAT=4:3" in header and "METRIC,LZ" in header
    diameters = {int(n): float(d) for n, d in re.findall(r"T(\d+)F\d+S\d+C([.\d]+)", header)}
    xy = {}
    for line in data.splitlines():
        if line.startswith("T"):
            dia = diameters[int(line[1:])]
        elif line.startswith(("X", "Y")):
            for axis, sign, digits in re.findall(r"([XY])(-?)(\d+)", line):
                xy[axis] = int(sign + digits.ljust(7, "0")) / 1000
            yield dia, PCB_X - xy["X"], xy["Y"] - PCB_Y


def audit():
    plate = make_plate()
    assert len(KEYS) == 59 and len(STABS) == 8
    mx_limit = max(abs(y) + MX / 2 for _, y, _ in KEYS)
    stab_limit = max(abs(y) + SLOT_H / 2 for _, y in SLOTS)
    print(f"Cutout Y limits +/-{mx_limit:.3f} MX, +/-{stab_limit:.3f} stabilizers")
    assert max(mx_limit, stab_limit) <= 48.1
    assert plate.isValid() and len(plate.Solids()) == 1
    assert len(max(plate.Faces(), key=lambda f: f.Area()).innerWires()) == 67

    def area(w, h, r):
        return w * h - (4 - math.pi) * r**2

    expected = (area(W, H, R) - len(KEYS) * area(MX, MX, MX_R)
                - len(SLOTS) * area(SLOT_W, SLOT_H, SLOT_R)) * T
    assert abs(plate.Volume() - expected) < 0.0001
    print(f"Plate volume {plate.Volume():.4f} mm^3, 67 independent through cuts")
    points = list(_drills())
    gauges = []
    used = set()
    groups = {
        "MX": [(4.0, x, y) for x, y, _ in KEYS],
        "Stab": [(dia, x, y + sign * offset)
                 for x, y, sign in _STAB_SPECS
                 for dia, offset in [(4.0, 8.255), (3.048, -6.985)]],
    }
    for group, targets in groups.items():
        errors = []
        for dia, x, y in targets:
            err, i = min((math.hypot(x - px, y - py), j)
                         for j, (d, px, py) in enumerate(points) if dia == d)
            assert i not in used and err < 0.02, (group, x, y, err)
            used.add(i)
            errors.append(err)
            # Leave 0.025 mm radial allowance for drill rounding / STEP translation.
            gauges.append(cq.Solid.makeCylinder(dia / 2 - 0.025, 2.0,
                                                (x, y, PCB_TOP - 1.8)))
        print(f"{group} drill centres {len(errors)}, max error {max(errors):.6f} mm")
    pcb = pcb_reference()
    bare = max(pcb.Solids(), key=lambda s: s.Volume())
    assert abs(bare.BoundingBox().zmax - PCB_TOP) < 0.0001
    overlap = bare.intersect(cq.Compound.makeCompound(gauges)).Volume()
    assert overlap < 1e-6, f"PCB drill gauge clash {overlap:.8f} mm^3"
    print(f"PCB gauge interference {overlap:.8f} mm^3 over {len(gauges)} probes")
    print(f"PCB assembly Z range {pcb.BoundingBox().zmin:.6f} .. "
          f"{pcb.BoundingBox().zmax:.6f} mm")


if __name__ == "__main__":
    audit()
