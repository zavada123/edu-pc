"""Build script of one part. `forge.py` calls build(kit, textures) on an empty scene.

- Units: cm. Axes: X to the right, Y to the back (the front faces -Y), Z up.
- Put generated pictures (labels, printed patterns) into `textures` with kit.image().
- Do not move the part to the origin: kit.finish() does it after build().
"""

from pathlib import Path


def build(kit, textures: Path) -> None:
    body = kit.material("body", "#2b2f33", metal=0.2, rough=0.6)
    kit.box((10.0, 5.0, 2.0), body, bevel=0.1)
