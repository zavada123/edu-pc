"""Renders the part in the scene from fixed views, on a transparent background.

Views (the part's front faces -Y):
- `top`: straight down, orthographic; the back of the part is at the top of the image.
- `bottom`: straight up, orthographic; the front is at the top of the image.
- `front`, `back`, `left`, `right`: straight at that side, orthographic; up is up.
- `iso`: a 3/4 view from the front-left and above, with perspective. For a look only, not for edge comparison.

Orthographic views are what a reference photo is compared with, so take reference photos straight on.
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Euler, Vector

from kit import bounds

ORTHO_VIEWS: dict[str, tuple[float, float, float]] = {
    # camera rotation (degrees) for each view
    "top": (0, 0, 0),
    "bottom": (180, 0, 0),
    "front": (90, 0, 0),
    "back": (90, 0, 180),
    "left": (90, 0, -90),
    "right": (90, 0, 90),
}
ALL_VIEWS = (*ORTHO_VIEWS, "iso")

RESOLUTION = 1024
SAMPLES = 48
MARGIN = 1.08


def _lights(size: float, centre: Vector) -> None:
    """A soft studio: a big key light, a fill light and a rim light, plus a grey world."""
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    bpy.context.scene.world = world
    rigs = [
        ("key", (-1.2, -1.5, 2.2), 900.0),
        ("fill", (1.6, -0.8, 1.2), 350.0),
        ("rim", (0.4, 1.8, 1.6), 450.0),
    ]
    for name, offset, power in rigs:
        data = bpy.data.lights.new(name, "AREA")
        data.size = size * 1.5
        data.energy = power * (size / 10) ** 2
        light = bpy.data.objects.new(name, data)
        light.location = centre + Vector(offset) * size
        direction = centre - light.location
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(light)


def _camera() -> bpy.types.Object:
    data = bpy.data.cameras.new("camera")
    cam = bpy.data.objects.new("camera", data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def _setup_render() -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"


def _aim(cam: bpy.types.Object, view: str, lo: Vector, hi: Vector) -> None:
    size = hi - lo
    centre = (lo + hi) / 2
    reach = max(size) * 3 + 10
    scene = bpy.context.scene
    if view == "iso":
        cam.data.type = "PERSP"
        cam.data.lens = 50
        direction = Vector((-1.0, -1.3, 1.0)).normalized()
        cam.location = centre + direction * (max(size) * 2.6)
        cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x = scene.render.resolution_y = RESOLUTION
        return
    cam.data.type = "ORTHO"
    rot = Euler([math.radians(a) for a in ORTHO_VIEWS[view]])
    cam.rotation_euler = rot
    back = rot.to_matrix() @ Vector((0, 0, 1))
    cam.location = centre + back * reach
    cam.data.clip_end = reach * 2
    # the image's width and height in world units for this view
    right = rot.to_matrix() @ Vector((1, 0, 0))
    up = rot.to_matrix() @ Vector((0, 1, 0))
    width = abs(right.x) * size.x + abs(right.y) * size.y + abs(right.z) * size.z
    height = abs(up.x) * size.x + abs(up.y) * size.y + abs(up.z) * size.z
    width, height = max(width, 0.01), max(height, 0.01)
    cam.data.ortho_scale = max(width, height) * MARGIN
    if width >= height:
        scene.render.resolution_x = RESOLUTION
        scene.render.resolution_y = max(16, round(RESOLUTION * height / width))
    else:
        scene.render.resolution_y = RESOLUTION
        scene.render.resolution_x = max(16, round(RESOLUTION * width / height))


def render(out_dir: Path, views: list[str]) -> list[Path]:
    """Renders each view to `out_dir/<view>.png` and returns the files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    lo, hi = bounds()
    _setup_render()
    _lights(max(hi - lo), (lo + hi) / 2)
    cam = _camera()
    files: list[Path] = []
    for view in views:
        _aim(cam, view, lo, hi)
        path = out_dir / f"{view}.png"
        bpy.context.scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        files.append(path)
    return files
