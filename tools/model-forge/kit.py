"""Small modelling helpers for part build scripts.

Units and axes (Blender, Z up):
- 1 Blender unit = 1 cm. The trainer reads the exported file in centimetres.
- The front of the part faces -Y. The glTF exporter turns Blender -Y into three.js +Z,
  which is the front of the code-built models in `src/scene/`.
- `finish()` puts the origin at the bottom centre of the part, as the trainer expects.

A build script (`parts/<kind>/build.py`) defines `build(kit)` and uses only these helpers
and plain `bpy` where a helper is missing.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Iterable, Sequence

import bpy
from mathutils import Vector

Vec3 = Sequence[float]

_materials: dict[str, bpy.types.Material] = {}


def reset() -> None:
    """Empties the scene, so every build starts from nothing."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _materials.clear()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.01


def hex_rgba(color: str) -> tuple[float, float, float, float]:
    """`#rrggbb` (sRGB) to linear RGBA for a Principled BSDF."""
    h = color.lstrip("#")
    srgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (lin[0], lin[1], lin[2], 1.0)


def material(
    name: str,
    color: str = "#808080",
    metal: float = 0.0,
    rough: float = 0.5,
    image: Path | None = None,
    alpha: float = 1.0,
) -> bpy.types.Material:
    """A PBR material. The same name returns the same material.

    `image` is a PNG for the base colour (a label, a printed pattern). With an image, `color` is ignored.
    """
    if name in _materials:
        return _materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba(color)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.surface_render_method = "BLENDED"
    if image is not None:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(image), check_existing=True)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha < 1.0 or tex.image.channels == 4:
            mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    _materials[name] = mat
    return mat


def _place(obj: bpy.types.Object, mat: bpy.types.Material, name: str) -> bpy.types.Object:
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def _bevel(obj: bpy.types.Object, width: float, segments: int) -> None:
    if width <= 0:
        return
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.harden_normals = True
    obj.data.shade_smooth()


def box(
    size: Vec3,
    mat: bpy.types.Material,
    at: Vec3 = (0, 0, 0),
    bevel: float = 0.0,
    segments: int = 2,
    name: str = "box",
    rotate: Vec3 = (0, 0, 0),
) -> bpy.types.Object:
    """A box of `size` (x, y, z) cm. `at` is the centre of its bottom face. `rotate` is in degrees."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0], at[1], at[2] + size[2] / 2))
    obj = bpy.context.active_object
    obj.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(scale=True)
    obj.rotation_euler = [math.radians(a) for a in rotate]
    _bevel(obj, bevel, segments)
    return _place(obj, mat, name)


def cylinder(
    radius: float,
    height: float,
    mat: bpy.types.Material,
    at: Vec3 = (0, 0, 0),
    axis: str = "Z",
    segments: int = 32,
    bevel: float = 0.0,
    name: str = "cylinder",
) -> bpy.types.Object:
    """A cylinder. `at` is the centre of its base; `axis` ("X", "Y" or "Z") is the way it grows from there."""
    direction = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}[axis]
    centre = Vector(at) + direction * (height / 2)
    rotation = {"X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0), "Z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=segments, radius=radius, depth=height, location=centre, rotation=rotation)
    obj = bpy.context.active_object
    _bevel(obj, bevel, 2)
    if bevel <= 0:
        obj.data.shade_smooth_by_angle(angle=math.radians(40))
    return _place(obj, mat, name)


def decal(
    image: Path,
    width: float,
    depth: float,
    at: Vec3,
    rough: float = 0.5,
    metal: float = 0.0,
    name: str = "decal",
) -> bpy.types.Object:
    """A flat picture lying face up, centred at `at`. The top edge of the picture points to +Y (the back)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(at[0], at[1], at[2] + 0.002))
    obj = bpy.context.active_object
    obj.scale = (width, depth, 1)
    bpy.ops.object.transform_apply(scale=True)
    mat = material(f"decal:{image.name}", image=image, rough=rough, metal=metal)
    return _place(obj, mat, name)


def image(path: Path, size: tuple[int, int], draw: Callable[["object"], None], background: str = "#00000000") -> Path:
    """Draws a picture with Pillow and saves it as PNG. `draw` gets a `PIL.ImageDraw.ImageDraw`."""
    from PIL import Image, ImageDraw

    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", size, background)
    draw(ImageDraw.Draw(img))
    img.save(path)
    return path


def grid(count: tuple[int, int], step: tuple[float, float], origin: Vec3) -> Iterable[tuple[float, float, float]]:
    """Points of a grid of `count` (x, y) with `step` cm between them, centred on `origin`."""
    nx, ny = count
    sx, sy = step
    for i in range(nx):
        for j in range(ny):
            yield (origin[0] + (i - (nx - 1) / 2) * sx, origin[1] + (j - (ny - 1) / 2) * sy, origin[2])


def bounds() -> tuple[Vector, Vector]:
    """The world bounding box of every mesh in the scene, with modifiers applied."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    lo = Vector((math.inf,) * 3)
    hi = Vector((-math.inf,) * 3)
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        ev = obj.evaluated_get(depsgraph)
        for corner in ev.bound_box:
            w = ev.matrix_world @ Vector(corner)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def finish(name: str) -> bpy.types.Object:
    """Parents every object to one root named `name` and moves the part so its bottom centre is the origin."""
    lo, hi = bounds()
    shift = Vector(((lo.x + hi.x) / -2, (lo.y + hi.y) / -2, -lo.z))
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for obj in list(bpy.context.scene.objects):
        if obj is root or obj.parent is not None:
            continue
        obj.location += shift
        obj.parent = root
    return root
