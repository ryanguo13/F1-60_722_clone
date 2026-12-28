"""Render the P1.2 assembly with the fitted Castelo STEP caps (see qa/keycaps).

Use the CAD Python environment to run jlc/render.py after generating assembly.step.
The seam shading and PA12 grain are render effects. The CAD is unchanged.
"""

import argparse
import importlib.util
import math
import pickle
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
CACHE = ROOT.parent / "work" / "studio_p1a"
R2 = ROOT.parent / "rev2"
sys.path.insert(0, str(R2))
spec = importlib.util.spec_from_file_location("studio_r2", R2 / "render.py")
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
common.CACHE = CACHE
tessellate = common.tessellate
material, mesh, spawn = common.material, common.mesh, common.spawn
DEG, SCALE = common.DEG, common.SCALE


def pa12(name, color):
    """A fine, matte powder finish fixed in model coordinates."""
    mat = material(name, color, 0, 0.63)
    tree = mat.node_tree
    p = tree.nodes.get("Principled BSDF")
    tex = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    tree.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 4.4
    noise.inputs["Detail"].default_value = 1.1
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.23
    bump.inputs["Distance"].default_value = 0.00028
    tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    tone = tree.nodes.new("ShaderNodeValToRGB")
    base = p.inputs["Base Color"].default_value[:3]
    for idx, fac in enumerate((0.59, 1.41)):
        tone.color_ramp.elements[idx].color = (*[c * fac for c in base], 1)
    tree.links.new(noise.outputs["Fac"], tone.inputs["Fac"])
    if name.startswith("Graphite"):
        # Contact shadow on the two edges touching at deck z = -8.9 mm.
        dot = tree.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = (0, -math.sin(9 * DEG), math.cos(9 * DEG))
        tree.links.new(tex.outputs["Object"], dot.inputs[0])
        dist = tree.nodes.new("ShaderNodeMath")
        dist.operation = "ADD"
        dist.inputs[1].default_value = 8.9
        tree.links.new(dot.outputs["Value"], dist.inputs[0])
        mag = tree.nodes.new("ShaderNodeMath")
        mag.operation = "ABSOLUTE"
        tree.links.new(dist.outputs[0], mag.inputs[0])
        shade = tree.nodes.new("ShaderNodeMapRange")
        shade.name = "Contact"
        shade.inputs["From Max"].default_value = 0.21
        shade.inputs["To Min"].default_value = 0.14
        tree.links.new(mag.outputs[0], shade.inputs[0])
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        tree.links.new(tone.outputs["Color"], mix.inputs[1])
        tree.links.new(shade.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], p.inputs["Base Color"])
    else:
        tree.links.new(tone.outputs["Color"], p.inputs["Base Color"])
    return mat


def run():
    from PIL import Image

    p = argparse.ArgumentParser()
    p.add_argument("--step", type=Path, default=OUT / "assembly.step")
    p.add_argument("--width", type=int, default=2640)
    p.add_argument("--samples", type=int, default=20)
    p.add_argument("--preview", type=Path, default=OUT / "preview.png")
    p.add_argument(
        "--blender",
        default=shutil.which("blender")
        or r"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe",
    )
    args = p.parse_args()
    CACHE.mkdir(exist_ok=True, parents=True)
    tessellate(args.step)
    sys.path.insert(0,str(ROOT/'qa'/'keycaps'))
    from fit import read_caps, profile, NAMES, d
    shapes,_=read_caps()
    caps=[]
    for name,(x,y,w) in zip(NAMES,d.KEYS):
        s=d.desk(shapes[profile(y,w)].translate((x,y,0)))
        vertices,faces=s.tessellate(.018,.14)
        kind=2 if name in ('Esc','Enter') else int(w not in (1,7))
        caps.append((kind,[v.toTuple() for v in vertices],faces))
    with (CACHE/'caps.bin').open('wb') as stream:
        pickle.dump(caps,stream,protocol=4)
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
        "shell": pa12("Graphite rim", "444950"),
        "base": pa12("Graphite base", "393E43"),
        "trim": pa12("Carbon black", "101217"),
        "plate": material("Plate", "64717D", 0.39, 0.38),
        "upper": material("Top cushion", "A93330", 0, 0.49),
        "lower": material("Base cushion", "A93330", 0, 0.49),
        "rubber": material("Elastomer", "25282F", 0, 0.54),
        "feet": material("Feet", "17191C", 0, 0.55),
    }
    capmats = [material("PBT "+c,c,0,.51) for c in ('93C9BF','195D61','E49E5A')]
    ground = material("Paper", "94A1A6", 0, 0.65)
    dark = material("Stone", "B2AFAC", 0, 0.64)
    root = spawn("Assembly", None)
    root.scale = (SCALE,) * 3
    with (CACHE / "data.bin").open("rb") as stream:
        shapes, keys = pickle.load(stream)
    pieces = []
    for kind, pts, tris in shapes:
        ob = mesh(kind, pts, tris, mats[kind], root, True, True)
        pieces.append(ob)
    with (CACHE/'caps.bin').open('rb') as stream:
        for kind,pts,tris in pickle.load(stream):
            mesh("Cap",pts,tris,capmats[kind],root,True,True)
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
    shot("hero", width, int(width * 0.52), (1.32, -4.6, 3.53), 1.115)
    shot("rear", half, int(width * 0.258), (1.9, 4.8, 1.92), 1.11)
    shot("base", half, int(width * 0.258), (-0.8, -4.3, 6.1), 1.12)

    for name in ("base", "shell"):
        mats[name].node_tree.nodes["Contact"].inputs["To Min"].default_value = 1.0
    # Explode only the actual STEP solids, along the deck normal.
    for ob in scene.objects:
        if ob.name.startswith(("Cap", "Keycap", "Legend", "Switch proxy", "Homing bar")):
            ob.hide_render = True
    for ob in pieces:
        kind = ob.name.split(".")[0]
        dz = {
            "feet": -25,
            "base": 0,
            "lower": 97,
            "plate": 107,
            "upper": 116,
            "shell": 213,
            "trim": 235,
        }[kind]
        dy = 80 if kind == "trim" else 0
        ob.location = (
            0,
            dy * math.cos(9 * DEG) - dz * math.sin(9 * DEG),
            dz * math.cos(9 * DEG) + dy * math.sin(9 * DEG) - 110,
        )
    area((0.2, -3.5, -1.15), (0, 0.1, -1.5), 64, 3, 0.7, (0.9, 0.94, 1))
    shot("exploded", int(width * 0.8), int(width * 0.9), (-1.2, -4.8, 2.5), 1.13)


if __name__ == "__main__":
    if "--" in sys.argv:
        import bpy, bmesh
        from mathutils import Vector

        common.bpy, common.bmesh = bpy, bmesh
        studio(*map(int, sys.argv[sys.argv.index("--") + 1 :]))
    else:
        run()
