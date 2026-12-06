"""Intel LGA1151 processor (first draft, made to test the forge; not reviewed against a real photo yet).

Real sizes: substrate 37.5 x 37.5 mm, about 1.2 mm thick; heat spreader (IHS) about 3.2 mm high with
a wider flange near the substrate and ears to the left and right; total height about 4.4 mm.
The gold triangle is in the front-left corner.
"""

from pathlib import Path

SUBSTRATE = 3.75
SUBSTRATE_H = 0.12
FLANGE = (2.95, 3.0, 0.08)
TOP = (2.8, 2.85, 0.24)
EAR = (0.35, 1.2, 0.08)
NOTCH = (0.12, 0.18)


def _label(kit, textures: Path) -> Path:
    def draw(d) -> None:
        d.rectangle((0, 0, 511, 511), fill="#b9bcbf")
        d.text((60, 150), "intel", fill="#2a2d30", font_size=72)
        d.text((60, 250), "CORE i5-8400", fill="#2a2d30", font_size=40)
        d.text((60, 310), "SR3QT  2.80GHZ", fill="#2a2d30", font_size=32)
        d.text((60, 360), "L801B123  MALAY", fill="#2a2d30", font_size=28)

    return kit.image(textures / "cpu_label.png", (512, 512), draw)


def build(kit, textures: Path) -> None:
    pcb = kit.material("substrate", "#1f4a2a", rough=0.45)
    gold = kit.material("gold", "#d4a73a", metal=1.0, rough=0.3)
    nickel = kit.material("nickel", "#c3c6c9", metal=1.0, rough=0.28)
    smd = kit.material("smd", "#b89a70", rough=0.5)

    kit.box((SUBSTRATE, SUBSTRATE, SUBSTRATE_H), pcb, bevel=0.01, name="substrate")
    # notches on the left and right edges: dark boxes standing in for cut-outs
    for x in (-SUBSTRATE / 2 + NOTCH[0] / 2, SUBSTRATE / 2 - NOTCH[0] / 2):
        kit.box((NOTCH[0] + 0.002, NOTCH[1], SUBSTRATE_H + 0.002), kit.material("notch", "#0d0f10", rough=0.9), at=(x, 0.6, -0.001), name="notch")
    # the substrate's triangle, front-left
    kit.box((0.25, 0.25, 0.01), gold, at=(-1.65, -1.65, SUBSTRATE_H), name="triangle")
    # tiny capacitors along the back edge
    for x, y, z in kit.grid((10, 1), (0.22, 0), (0, 1.62, SUBSTRATE_H)):
        kit.box((0.1, 0.06, 0.05), smd, at=(x, y, z), name="cap")

    z = SUBSTRATE_H
    kit.box(FLANGE, nickel, at=(0, 0, z), bevel=0.02, name="ihs_flange")
    for x in (-(FLANGE[0] + EAR[0]) / 2 + 0.05, (FLANGE[0] + EAR[0]) / 2 - 0.05):
        kit.box(EAR, nickel, at=(x, 0, z), bevel=0.02, name="ihs_ear")
    kit.box(TOP, nickel, at=(0, 0, z + FLANGE[2]), bevel=0.04, segments=3, name="ihs_top")
    kit.decal(_label(kit, textures), 2.4, 2.4, (0, 0, z + FLANGE[2] + TOP[2]), rough=0.35, metal=0.6, name="label")
