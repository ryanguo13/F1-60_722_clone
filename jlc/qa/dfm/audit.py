"""Independent P1 archive DFM screen. Does not regenerate or repair production files.
Run from the project root with work/cad/Scripts/python.exe jlc/qa/dfm/audit.py.
"""
import hashlib
import itertools
import json
import math
from pathlib import Path

import cadquery as cq
import ezdxf
from ezdxf import edgesmith, edgeminer
import numpy as np
from scipy.ndimage import distance_transform_edt
import trimesh
import vtk
from vtk.util.numpy_support import vtk_to_numpy

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "out"
PRINT, PLATE, TRIAL = (OUT / n for n in ("01_print", "02_plate", "04_trial"))
O, X = (0, 0, 0), (1, 0, 0)
if not __debug__:
    raise RuntimeError("Do not disable assertions (-O)")


def rnd(v):
    return np.round(v, 5).tolist()


def read_step(path, count):
    solids = cq.importers.importStep(str(path)).solids().vals()
    assert len(solids) == count, path
    for s in solids:
        assert s.isValid() and s.Volume() > 0 and len(s.Shells()) == 1, path
    return solids


def flat(s, index, trial=False):
    """Convert desk-space assembly to the STL file's shipping frame."""
    if index != 1:
        s = s.rotate(O, X, {0: 171, 2: -9, 3: 81}[index])
    return s.translate((-95 if trial else 0, 0, -s.BoundingBox().zmin))


def compare_step(a, b):
    assert abs(a.Volume() - b.Volume()) < .001
    assert (a.Center() - b.Center()).Length < .001
    assert np.max(np.abs(bounds(a) - bounds(b))) < .001


def bounds(s):
    b = s.BoundingBox()
    return np.array([[b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]])


def plate_profile(path, expected_count):
    doc = ezdxf.readfile(path)
    assert doc.units == 4 and not doc.audit().has_errors
    edges = list(edgesmith.edges_from_entities_2d(doc.modelspace()))
    assert len(edges) == len(doc.modelspace())
    chains = edgeminer.find_all_simple_chains(edgeminer.Deposit(edges))
    assert len(chains) == expected_count and all(edgeminer.is_loop(c) for c in chains)
    assert sum(map(len, chains)) == len(edges)
    faces = cq.importers.importDXF(str(path)).vals()
    assert len(faces) == 1 and faces[0].isValid()
    face = faces[0]
    holes = face.innerWires()
    assert len(holes) + 1 == expected_count
    # Evaluate nearest neighbour cuts. Bounding boxes only reject pairs that
    # provably cannot improve the current shortest geometric distance.
    minimum = float("inf")
    boxes = [bounds(w) for w in holes]
    for i, j in itertools.combinations(range(len(holes)), 2):
        a, b = boxes[i], boxes[j]
        if max(np.max(a[0] - b[1]), np.max(b[0] - a[1])) < minimum:
            minimum = min(minimum, holes[i].distance(holes[j]))
    border = min(w.distance(face.outerWire()) for w in holes)
    assert border > 0 and minimum > 0
    return cq.Solid.extrudeLinear(face.outerWire(), holes, (0, 0, 1.5)), {
        "closed_loops": expected_count, "entities": len(edges),
        "shortest_hole_to_outline_mm": rnd(border), "shortest_between_holes_mm": rnd(minimum),
        "net_area_mm2": rnd(face.Area())}


def check_inserts(top, trial=False):
    centers = []
    for f in top.Faces():
        b = f.BoundingBox()
        if f.geomType() != "CYLINDER" or abs(b.xlen - 3.6) + abs(b.ylen - 3.6) > .001:
            continue
        x, y = b.center.x, b.center.y
        assert abs(b.zmin - 3.9) + abs(b.zlen - 5.) < .001
        assert abs(f.Area() - 3.6 * math.pi * 5) < .001
        hole = cq.Solid.makeCylinder(1.8, 5, (x, y, 3.9))
        land = cq.Solid.makeBox(14.2, 14.2, 5, (x - 7.1, y - 7.1, 3.9))
        roof = cq.Solid.makeCylinder(5, 3.9, (x, y, 0))
        assert land.cut(hole).cut(top).Volume() < 1e-5
        assert roof.cut(top).Volume() < 1e-5 and hole.intersect(top).Volume() < 1e-5
        assert top.BoundingBox().zmax <= 8.90001
        centers.append(rnd([x, y]))
    xs = [36.5] if trial else [-131.5, 0, 131.5]
    assert sorted(centers) == [[x, y] for x in xs for y in (-55.45, 55.45)]
    return dict(pilot_diameter=3.6, depth=5, pilot_roof=3.9, flat_square_checked=14.2,
                wall_lower_bound_before_insert=5.3, centers_in_stl_frame=sorted(centers))


def rear_section(bottom):
    """Test the actual cut walls on the deck coordinates of the shipped STEP."""
    s = bottom.rotate(O, X, -9)
    faces = [(f, f.BoundingBox()) for f in s.Faces()]
    plane = [(f, b) for f, b in faces if f.geomType() == "PLANE"]
    cylinders = [(f, b) for f, b in faces if f.geomType() == "CYLINDER"]
    holes = [(f, b) for f, b in cylinders if abs(b.xlen-1.6)+abs(b.ylen-1.6) < .001
             and abs(b.zmax + 20.4) < .001]
    assert len(holes) == 4 and all(abs(b.zlen - 4.5) < .001 for f, b in holes)
    assert sorted([rnd([b.center.x, b.center.y]) for f, b in holes]) == [
        [x, y] for x in (107, 121) for y in (41.45, 53.95)]
    port_start, = [f for f, b in plane if b.ylen < .001 and abs(b.ymin - 56.8) < .001
                   and b.xmin < 114 < b.xmax]
    # An incomplete overlap of the port with the board pocket leaves two
    # knife edges at the ends of the recess above the PCB seat.
    assert not any(b.ylen < .001 and abs(b.ymin - 56.8) < .001 and b.zmax > -20.399
                   for f, b in plane)
    slot_end, = [f for f, b in plane if b.ylen < .001 and abs(b.ymin - 61.3) < .001 and b.xlen > 250]
    cb = [f for f, b in faces if abs(b.ymax - 59.15) < .001 and b.zlen > 10]
    assert len(cb) >= 3
    usb_low, = [f for f, b in plane if b.zlen < .001 and abs(b.zmin + 21.27) < .001]
    trim_high, = [f for f, b in plane if b.zlen < .001 and abs(b.zmin + 23.4) < .001]
    measures = dict(c3_bore_to_port=min(f.distance(port_start) for f, b in holes),
                    rear_counterbore_to_trim=min(f.distance(slot_end) for f in cb),
                    port_to_trim=usb_low.distance(trim_high))
    assert min(measures.values()) >= 2, measures
    return {key: rnd(v) for key, v in measures.items()}


def locator(poly):
    tree = vtk.vtkStaticCellLocator()
    tree.SetDataSet(poly)
    tree.BuildLocator()
    return tree


def wall_scan(data, tree, m, solid):
    # Shoot from every triangle centre and seeded random area samples, retain
    # opposite surfaces (within ~20 degrees of antiparallel). Thin edges, curved
    # walls, undercuts and oblique intersections can be missed by this screen.
    pts = vtk_to_numpy(data.GetPoints().GetData())
    faces = vtk_to_numpy(data.GetPolys().GetConnectivityArray()).reshape((-1, 3))
    tri = pts[faces].astype(float)
    norm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    twice_area = np.linalg.norm(norm, axis=1)
    assert twice_area.min() > 0
    norm /= twice_area[:, None]
    rng = np.random.default_rng(112)
    idx = np.repeat(np.arange(len(faces)), np.floor(twice_area).astype(int))
    weights = rng.dirichlet([1., 1., 1.], len(idx))
    points = np.vstack([tri.mean(axis=1), np.einsum("ij,ijk->ik", weights, tri[idx])])
    n = np.vstack([norm, norm[idx]])
    t, sub, cell = vtk.reference(0.), vtk.reference(0), vtk.reference(0)
    x, local = [0.] * 3, [0.] * 3
    samples = []
    for i, (a, b) in enumerate(zip(points - .0003 * n, points - 5 * n)):
        if tree.IntersectWithLine(a, b, 1e-7, t, x, local, sub, cell):
            if n[i] @ norm[cell.get()] < -.94:
                samples.append((t.get() * 4.9997 + .0003, i))
    samples.sort()
    selected = []
    for d, i in samples:
        if d > 2.105 and selected:
            break
        if all(np.linalg.norm(points[i] - points[j]) > 15 for _, j in selected):
            selected.append((d, i))
    assert selected
    # Find a candidate thick core using a half-millimetre raster, then
    # independently measure from that interior point to the true STEP shell.
    pitch = .5
    orig = m.bounds[0] - pitch * .75
    dims = np.ceil(m.extents / pitch).astype(int) + 3
    image = vtk.vtkImageData()
    image.SetOrigin(orig)
    image.SetSpacing([pitch] * 3)
    image.SetDimensions(dims)
    image.AllocateScalars(vtk.VTK_UNSIGNED_CHAR, 1)
    image.GetPointData().GetScalars().Fill(1)
    stencil = vtk.vtkPolyDataToImageStencil()
    stencil.SetInputData(data)
    stencil.SetInformationInput(image)
    filled = vtk.vtkImageStencil()
    filled.SetInputData(image)
    filled.SetStencilConnection(stencil.GetOutputPort())
    filled.SetBackgroundValue(0.)
    filled.Update()
    grid = filled.GetOutput().GetPointData().GetScalars()
    inside = vtk_to_numpy(grid).reshape(tuple(dims[::-1]))
    dist = distance_transform_edt(inside)
    center = orig + pitch * np.array(np.unravel_index(np.argmax(dist), dist.shape))[::-1]
    assert solid.isInside(tuple(center))
    diameter = 2 * solid.Shells()[0].distance(cq.Vertex.makeVertex(*center))
    return {"rays": len(points), "opposed_hits_under_5_mm": len(samples),
            "min_sample_mm": rnd(selected[0][0]),
            "examples_in_stl_frame": [{"mm": rnd(d), "at": rnd(points[i]), "outward": rnd(n[i])}
                                       for d, i in selected],
            "core_center": rnd(center), "verified_inscribed_diameter_mm": rnd(diameter)}


def stl_check(path, solid, scan=False):
    m = trimesh.load_mesh(path, process=False)
    m.merge_vertices()
    assert np.isfinite(m.vertices).all() and m.is_volume and m.body_count == 1, path
    assert m.nondegenerate_faces().all() and m.unique_faces().all()
    assert len(m.split(only_watertight=False, repair=False)) == 1
    volume_error = abs(m.volume / solid.Volume() - 1.)
    center_error = np.linalg.norm(m.center_mass - solid.Center().toTuple())
    bbox_error = np.max(np.abs(m.bounds - bounds(solid)))
    assert volume_error < .001 and center_error < .02 and bbox_error < .02, path
    # Check every surface vertex and centroid on the STL against a second,
    # independent tessellation of the STEP/DXF. Samples, not a Hausdorff bound.
    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(path))
    reader.Update()
    data = reader.GetOutput()
    tree = locator(data)
    poly = solid.toVtkPolyData(.001, .06)
    ref = locator(poly)
    x, sub, cell, d2 = [0.] * 3, vtk.reference(0), vtk.reference(0), vtk.reference(0.)
    def max_error(cloud, surface):
        dmax = 0
        for p in cloud:
            surface.FindClosestPoint(p, x, cell, sub, d2)
            dmax = max(dmax, d2.get())
        return math.sqrt(dmax)
    stl_error = max_error(np.vstack((m.vertices, m.triangles_center)), ref)
    cad_error = max_error(vtk_to_numpy(poly.GetPoints().GetData()), tree)
    assert max(stl_error, cad_error) < .035, (path, stl_error, cad_error)
    a, b, c = sorted(m.extents)
    size_ok = (a >= 5 or (a >= 2 and c >= 10)) and a <= 284 and c <= 380
    report = {"triangles": len(m.faces), "extents_mm": rnd(m.extents),
              "volume_mm3": rnd(m.volume), "volume_deviation_percent": rnd(volume_error * 100),
              "centroid_error_mm": rnd(center_error), "bounds_error_mm": rnd(bbox_error),
              "stl_to_cad_sample_mm": rnd(stl_error), "cad_to_stl_sample_mm": rnd(cad_error),
              "PA12_size_table": "within" if size_ok else "outside"}
    if scan:
        report["wall"] = wall_scan(data, tree, m, solid)
    print(path.name, report["extents_mm"], report["PA12_size_table"], flush=True)
    return report


def audit():
    inputs = sorted(p for p in OUT.rglob("*") if p.suffix.lower() in (".stl", ".step", ".dxf"))
    hashes = {str(p.relative_to(OUT).as_posix()): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    result = {"unit": "mm", "sha256": hashes, "stl": {}, "dxf": {}, "inserts": {}}
    assembly = read_step(OUT / "assembly.step", 18)
    result["rear_walls_step"] = rear_section(assembly[1])
    trial = read_step(TRIAL / "right_end.step", 3)
    mask = cq.Solid.makeBox(57, 190, 120, (95, -95, -75))
    for j, (k, name, short) in enumerate([(0, "P1_TOP_6xM3", "TOP"), (1, "P1_BOTTOM", "BOTTOM"),
                                          (3, "P1_TRIM", "HANDLE")]):
        solid, = read_step(PRINT / (name + ".step"), 1)
        compare_step(solid, flat(assembly[k], k))
        compare_step(trial[j], assembly[k].intersect(mask))
        coupon = flat(trial[j], k, trial=True)
        if k == 0:
            result["inserts"]["full"] = check_inserts(solid)
            result["inserts"]["trial"] = check_inserts(coupon, trial=True)
        for path, item in [(PRINT / (name + ".stl"), solid), (TRIAL / ("TEST_" + short + ".stl"), coupon)]:
            result["stl"][path.name] = stl_check(path, item, scan=path.parent == PRINT)
    plate, = read_step(PLATE / "P1_MX_WKL_1p50.step", 1)
    plate = plate.translate((0, 0, 1.5))
    compare_step(plate, flat(assembly[2], 2))
    for path, stl, n in [(PLATE / "P1_MX_WKL_1p50.dxf", "OPTION_full_plate.stl", 68),
                         (TRIAL / "TEST_backspace.dxf", "TEST_backspace.stl", 5),
                         (TRIAL / "TEST_space_7u.dxf", "TEST_space_7u.stl", 4)]:
        model, measures = plate_profile(path, n)
        target = plate
        if n == 5:
            target = plate.intersect(cq.Solid.makeBox(57.15, 22.9, 4, (85.925, 27.5, -1)))
        if n == 4:
            target = plate.intersect(cq.Solid.makeBox(142.875, 22.9, 4, (-71.4375, -50.4, -1)))
        # The right backspace stabilizer retains the original 1.25 mm web
        # opposite the insert relief. Check the new crop edge separately.
        assert measures["shortest_hole_to_outline_mm"] >= 1.25
        if n != 68:
            holes = max(model.Faces(), key=lambda f: f.Area()).innerWires()
            gap = min((w.BoundingBox().ymin - 27.5 if n == 5 else -27.5 - w.BoundingBox().ymax)
                      for w in holes)
            assert gap >= 1.59
            measures["hole_to_new_crop_mm"] = rnd(gap)
        compare_step(model, target)
        assert model.cut(target).Volume() < .001 and target.cut(model).Volume() < .001
        result["dxf"][path.name] = measures
        result["stl"][stl] = stl_check(TRIAL / stl, model)
    assert all(hashlib.sha256(p.read_bytes()).hexdigest() == hashes[p.relative_to(OUT).as_posix()] for p in inputs)
    return result


if __name__ == "__main__":
    report = audit()
    (HERE / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Archive integrity checks completed. Read README.md for production risks.")
