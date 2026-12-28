"""Offline studio views. Run with the CAD venv after exporting out/assembly.step.

Blender is called in background mode. Only STEP-derived meshes and the key
layout are used. The sculpted caps, legends and switch proxies are for display.
"""

from pathlib import Path
import argparse
import math
import pickle
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
CACHE = ROOT.parent / "work" / "studio"
DEG = math.pi / 180
SCALE = 0.01


def tessellate(path):
    import cadquery as cq
    from plate import KEYS

    meshes = []
    for idx, solid in enumerate(cq.importers.importStep(str(path)).solids().vals()):
        box = solid.rotate((0, 0, 0), (1, 0, 0), -9).BoundingBox()
        w, h, t = box.xlen, box.ylen, box.zlen
        if w > 280 and h > 90:
            kind = "plate" if t < 3 else ("shell" if box.zmax > -2 else "base")
        elif w > 200 and h < 12 and t > 4:
            kind = "trim"
        elif max(w, h) < 16 and min(w, h) > 4:
            kind = "feet"
        elif min(w, h) > 20 and t > 3:
            kind = "weight"
        else:
            kind = "upper" if box.zmax > -7.0 else "lower"
        print(idx, kind, tuple(round(i, 3) for i in (w, h, t, box.zmax)), flush=True)
        verts, faces = solid.tessellate(0.008, 0.1)
        meshes.append((kind, [v.toTuple() for v in verts], faces))
    with (CACHE / "data.bin").open("wb") as stream:
        pickle.dump((meshes, KEYS), stream, protocol=4)


def run():
    from PIL import Image

    p = argparse.ArgumentParser()
    p.add_argument("--step", type=Path, default=OUT / "assembly.step")
    p.add_argument("--width", type=int, default=3000)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--preview", type=Path, default=OUT / "preview.png")
    p.add_argument(
        "--blender",
        default=shutil.which("blender")
        or r"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe",
    )
    args = p.parse_args()
    CACHE.mkdir(exist_ok=True, parents=True)
    tessellate(args.step)
    subprocess.run(
        [
            args.blender,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            str(args.width),
            str(args.samples),
        ],
        check=True,
    )
    # Arrange the three camera outputs at native resolution.
    hero, rear, base = [
        Image.open(CACHE / (v + ".png")).convert("RGB") for v in ("hero", "rear", "base")
    ]
    gap = max(2, args.width // 300)
    canvas = Image.new("RGB", (hero.width, hero.height + gap + base.height), "white")
    canvas.paste(hero, (0, 0))
    canvas.paste(rear, (0, hero.height + gap))
    canvas.paste(base, (hero.width - base.width, hero.height + gap))
    canvas.save(args.preview)
    shutil.copyfile(CACHE / "exploded.png", args.preview.with_name("exploded.png"))


def material(name, hex_color, metal=0, rough=0.45):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    color = tuple((int(hex_color[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def spawn(name, data, parent=None):
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def mesh(name, verts, faces, mat, parent, smooth=True, weld=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    if weld:
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0003)
        bm.normal_update()
        for e in bm.edges:
            e.smooth = e.calc_face_angle(math.pi) < 0.46
        bm.to_mesh(data)
        bm.free()
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    data.materials.append(mat)
    return spawn(name, data, parent)


def perimeter(w, h, r):
    pts = []
    for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(9):
            a = (j + i / 8) * math.pi / 2
            pts.append((sx * (w * 0.5 - r) + r * math.cos(a), sy * (h * 0.5 - r) + r * math.sin(a)))
        x0, y0 = pts[-1]
        for i in range(1, 16):
            pts.append(
                (
                    x0 * (1 - 2 * i / 16) if j % 2 == 0 else x0,
                    y0 * (1 - 2 * i / 16) if j % 2 else y0,
                )
            )
    return pts


def capdata(wu, row, mat):
    w = wu * 19.05 - 1.02
    h = 18.03
    tw = w - 5.0
    th = h - 3.5
    space = wu > 6
    ztop = [7.5, 6.2, 5.45, 5.7, 5.9][row]
    tilt = [0.105, 0.04, -0.03, -0.102, -0.12][row]

    def face(x, y):
        return ztop + tilt * y + (-0.46 * (y / 7) ** 2 if space else 0.54 * (x / (tw * 0.5)) ** 2)

    rings = []
    for ww, hh, r, z, k in [
        (w - 0.4, h - 0.4, 0.95, -2.05, 0),
        (w, h, 1.15, -1.82, 0),
        (w - 0.14, h - 0.14, 1.18, -1.34, 0),
        (tw + 0.98, th + 0.98, 1.7, -0.9, 1),
        (tw + 0.6, th + 0.66, 1.74, -0.33, 1),
        (tw + 0.38, th + 0.44, 1.74, -0.12, 1),
        (tw, th, 1.68, 0, 1),
    ]:
        rings.append([(x, y, z + k * face(x, y)) for x, y in perimeter(ww, hh, r)])
    for scale in (0.98, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1):
        rings.append(
            [(x, y, face(x, y)) for x, y in perimeter(tw * scale, th * scale, 1.68 * scale)]
        )
    n = len(rings[0])
    faces = [tuple(range(n - 1, -1, -1))]
    for k in range(len(rings) - 1):
        for j in range(n):
            a = k * n + j
            b = k * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    data = mesh("Keycap", sum(rings, []), faces, mat, None)
    return data, face, tw


def keyset(root, keys, caps, ink, switch):
    frame = spawn("Typing plane", None, root)
    frame.rotation_euler.x = 9 * DEG
    labels = [
        [
            "Esc",
            "!  1",
            "@  2",
            "#  3",
            "$  4",
            "%  5",
            "^  6",
            "&  7",
            "*  8",
            "(  9",
            ")  0",
            "_  -",
            "+  =",
            "Backspace",
        ],
        ["Tab", *"QWERTYUIOP", "{  [", "}  ]", "|  " + chr(92)],
        ["Caps Lock", *"ASDFGHJKL", ":  ;", '"  ' + chr(39), "Enter"],
        ["Shift", *"ZXCVBNM", "<  ,", ">  .", "?  /", "Shift", "Fn"],
        ["Ctrl", "Alt", "", "Alt", "Ctrl"],
    ]
    font_path = Path("C:/Windows/Fonts/arialbd.ttf")
    font = (
        bpy.data.fonts.load(str(font_path))
        if font_path.is_file()
        else bpy.data.fonts.get("Bfont Regular")
    )
    cache = {}
    switchverts = [(x, y, z) for z in (-6.6, -1.8) for x, y in ((-7, -7), (7, -7), (7, 7), (-7, 7))]
    switchfaces = [
        (3, 2, 1, 0),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    labels = [v for row in labels for v in row]
    for (x, y, wu), text in zip(keys, labels, strict=True):
        row = round(2 - y / 19.05)
        k = (row, wu)
        if k not in cache:
            cap, face, tw = capdata(wu, row, caps)
            cache[k] = (cap.data, face, tw)
            cap.parent = frame
        else:
            data, face, tw = cache[k]
            cap = spawn("Cap", data, frame)
        cap.location = (x, y, 0)
        sw = mesh("Switch proxy", switchverts, switchfaces, switch, frame, False)
        sw.location = (x, y, 0)
        if text in ("F", "J"):
            # Raised homing bars follow the dish and row tilt.
            rings = []
            for w, h, r, z in (
                (3.85, 0.94, 0.45, -0.08),
                (3.7, 0.8, 0.39, 0.18),
                (3.4, 0.5, 0.245, 0.3),
            ):
                rings.append([(u, t - 4.65, face(u, t - 4.65) + z) for u, t in perimeter(w, h, r)])
            n = len(rings[0])
            faces = [
                (k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j)
                for k in range(2)
                for j in range(n)
            ]
            faces.append(tuple(range(n * 2, n * 3)))
            mesh("Homing bar", sum(rings, []), faces, caps, cap)
        if not text:
            continue
        curve = bpy.data.curves.new("Legend", "FONT")
        if font:
            curve.font = font
        curve.size = 5.14 if len(text) == 1 else (4.15 if len(text) <= 4 else 3.8)
        curve.body = text.replace("  ", chr(10))
        curve.space_line = 1.25
        curve.align_y = "TOP_BASELINE"
        ob = spawn("Legend", curve)
        deps = bpy.context.evaluated_depsgraph_get()
        data = bpy.data.meshes.new_from_object(ob.evaluated_get(deps))
        bpy.data.objects.remove(ob, do_unlink=True)
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        for _ in range(2):
            long = [e for e in bm.edges if e.calc_length() > 1.7]
            if long:
                bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
        bm.to_mesh(data)
        bm.free()
        for v in data.vertices:
            u = v.co.x - tw / 2 + 1.25
            t = v.co.y + (2.48 if "  " in text else 1.93)
            v.co = (u, t, face(u, t) + 0.026)
        data.materials.append(ink)
        spawn("Legend", data, cap)


def studio(width, samples):
    scene = bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    try:
        pref = bpy.context.preferences.addons["cycles"].preferences
        pref.compute_device_type = "OPTIX"
        devices = pref.get_devices_for_type("OPTIX")
        if any(d.type == "OPTIX" for d in devices):
            for d in devices:
                d.use = d.type == "OPTIX"
            scene.cycles.device = "GPU"
    except Exception as exc:
        print("Using CPU", exc)
    if not scene.world.node_tree:
        scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.67, 0.76, 0.92, 1)
    bg.inputs["Strength"].default_value = 0.39
    mats = {
        "shell": material("Pearl silver", "E2E1DD", 0.58, 0.32),
        "base": material("Satin silver", "C2C4C6", 0.64, 0.34),
        "trim": material("Dark bronze", "716861", 0.69, 0.26),
        "plate": material("Gunmetal", "444C56", 0.62, 0.35),
        "upper": material("Top cushion", "A93330", 0, 0.49),
        "lower": material("Base cushion", "A93330", 0, 0.49),
        "rubber": material("Elastomer", "25282F", 0, 0.54),
        "weight": material("Copper", "B36A43", 0.79, 0.38),
        "feet": material("Feet", "33383D", 0, 0.57),
    }
    keys_mat = material("Turquoise", "29C2C4", 0, 0.43)
    ink = material("Doubleshot white", "FCFBFA", 0, 0.46)
    ground = material("Paper", "90969A", 0, 0.65)
    dark = material("Graphite", "262F38", 0, 0.64)
    root = spawn("Assembly", None)
    root.scale = (SCALE,) * 3
    with (CACHE / "data.bin").open("rb") as stream:
        shapes, keys = pickle.load(stream)
    pieces = []
    for kind, pts, tris in shapes:
        ob = mesh(kind, pts, tris, mats[kind], root, True, True)
        pieces.append(ob)
    keyset(root, keys, keys_mat, ink, mats["rubber"])
    floor = mesh(
        "Floor",
        [(-50, -50, 0), (50, -50, 0), (50, 50, 0), (-50, 50, 0)],
        [(0, 1, 2, 3)],
        ground,
        None,
        False,
    )

    def area(pos, target, power, w, h, color):
        lamp = bpy.data.lights.new("Softbox", "AREA")
        lamp.shape = "RECTANGLE"
        lamp.size = w
        lamp.size_y = h
        lamp.energy = power
        lamp.color = color
        a = spawn("Softbox", lamp)
        a.location = pos
        a.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        return a

    area((-2.8, -1.8, 4), (0.3, 0.4, 0), 286, 2.35, 2.3, (1, 0.95, 0.89))
    area((1, 3, 3.4), (0, -0.1, 0.1), 244, 4, 0.78, (0.9, 0.94, 1))
    area((3, -1, 2), (0, 0, 0), 81, 1.1, 2.5, (0.89, 0.96, 1))
    data = bpy.data.cameras.new("Camera")
    cam = spawn("Camera", data)
    data.type = "ORTHO"
    scene.camera = cam

    def shot(name, pixels, height, angle, zoom):
        scene.render.resolution_x = pixels
        scene.render.resolution_y = height
        root.rotation_euler.y = math.pi if name == "base" else 0
        bpy.context.view_layer.update()
        floor.data.materials[0] = dark if name in ("hero", "exploded") else ground
        direction = Vector(angle).normalized()
        rot = direction.to_track_quat("Z", "Y")
        cam.rotation_euler = rot.to_euler()
        pts = [ob.matrix_world @ v.co for ob in pieces for v in ob.data.vertices]
        pts.extend(
            ob.matrix_world @ Vector(p)
            for ob in scene.objects
            if name != "exploded" and ob.name.startswith(("Cap", "Keycap"))
            for p in ob.bound_box
        )
        floor.location.z = min(p.z for p in pts) - 0.0002
        xy = [rot.inverted() @ p for p in pts]
        x0, x1 = min(v.x for v in xy), max(v.x for v in xy)
        y0, y1 = min(v.y for v in xy), max(v.y for v in xy)
        data.ortho_scale = (
            max(x1 - x0, (y1 - y0) * pixels / height) * zoom * max(1, height / pixels)
        )
        cam.location = rot @ Vector(((x1 + x0) / 2, (y1 + y0) / 2, 7))
        scene.render.filepath = str(CACHE / (name + ".png"))
        bpy.ops.render.render(write_still=True)

    half = (width - max(2, width // 300)) // 2
    shot("hero", width, int(width * 0.52), (1.2, -4.6, 3.9), 1.115)
    shot("rear", half, int(width * 0.258), (1.9, 4.8, 1.92), 1.11)
    shot("base", half, int(width * 0.258), (-0.8, -4.3, 6.1), 1.12)

    # Explode only the actual STEP solids, along the deck normal.
    for ob in scene.objects:
        if ob.name.startswith(("Cap", "Keycap", "Legend", "Switch proxy", "Homing bar")):
            ob.hide_render = True
    for ob in pieces:
        kind = ob.name.split(".")[0]
        dz = {
            "feet": -25,
            "base": 0,
            "weight": 82,
            "lower": 156,
            "plate": 166,
            "upper": 175,
            "shell": 287,
            "trim": 287,
        }[kind]
        dy = 80 if kind == "trim" else 0
        ob.location = (
            0,
            dy * math.cos(9 * DEG) - dz * math.sin(9 * DEG),
            dz * math.cos(9 * DEG) + dy * math.sin(9 * DEG) - 150,
        )
    area((0.2, -3.5, -1.15), (0, 0.1, -1.5), 42, 3, 0.7, (0.9, 0.94, 1))
    shot("exploded", int(width * 0.8), int(width * 0.986), (-1.2, -4.8, 2.62), 1.13)


if __name__ == "__main__":
    if "--" in sys.argv:
        import bpy, bmesh
        from mathutils import Vector

        studio(*map(int, sys.argv[sys.argv.index("--") + 1 :]))
    else:
        run()
