# Model forge

Builds realistic models of computer parts **in code** (Blender Python), compares them with photos of the
real part and exports them for the trainer (`public/models/*.glb`). The idea comes from agentic
splat-to-model workflows: one agent builds, another agent with fresh eyes reviews the result against
the reference, and the loop repeats until they agree. No code is taken from those projects.

Why in code: the model is ours (no external licence, no credit line), its sizes are the real ones, the
slots in `src/scene/layout.ts` stay where they are, and we can rebuild it at any time.

## Коротко українською

Повний посібник: [GUIDE.uk.md](GUIDE.uk.md).


1. Сфотографуйте справжню деталь прямо згори (і, якщо треба, спереду) на однотонному тлі:
   див. `parts/<деталь>/refs/README.md`. Покладіть фото в `parts/<деталь>/refs/`.
2. Попросіть Claude: «/model-forge cpu». Агент-будівельник пише `parts/cpu/build.py`, агент-рецензент
   порівнює рендер з фото і дає список розбіжностей, і так до 5 кругів.
3. Подивіться `out/cpu/renders/iso.png` (нова модель), `out/cpu/before/iso.png` (теперішня) і
   `out/cpu/compare/top_side.png` (фото | рендер | контури).
4. Якщо подобається: `forge.py export cpu --install` кладе модель у тренажер.

## Setup

Python 3.13 with Blender as a module (no Blender program and no GPU needed; renders use Cycles on the CPU):

```bash
python3.13 -m venv /tmp/forge-venv
/tmp/forge-venv/bin/pip install -r tools/model-forge/requirements.txt
```

`export` and `before` also need Node.js (`npx` runs `@gltf-transform/cli`).
With a Blender 5.3+ program instead: `blender -b -P tools/model-forge/forge.py -- <command> <kind>`.

## Commands

Run from the repository root with the venv's Python (`/tmp/forge-venv/bin/python`):

| Command | What it does | Time |
|---|---|---|
| `forge.py build <kind>` | runs `parts/<kind>/build.py`, checks the size against `spec.json`, saves `out/<kind>/<kind>.blend` | seconds |
| `forge.py cycle <kind>` | build, render 7 views, compare with the photos, write `out/<kind>/report.md` | about 1 min |
| `forge.py before <kind>` | renders the model the trainer uses now into `out/<kind>/before/` | about 1 min |
| `forge.py export <kind>` | writes `out/<kind>/normal/<file>` (512 px textures) and `out/<kind>/hd/<file>` (2048 px), meshopt + WebP | seconds |
| `forge.py export <kind> --install` | the same, then copies both into `public/models/` and `public/models/hd/` | seconds |

`out/` is not committed.

## A part

```
parts/<kind>/
├── spec.json   what the part is, its real size (cm), tolerance, the views to compare with photos
├── build.py    build(kit, textures): the model, with the helpers in kit.py
└── refs/       reference photos (see refs/README.md in parts/_template)
```

Start a new part with `cp -r tools/model-forge/parts/_template tools/model-forge/parts/<kind>`.
`<kind>` is the part kind in `src/core/parts.ts`; `file` in `spec.json` is its name in `src/scene/gltf.ts`.

Axes and units in `build.py`: 1 unit = 1 cm, X to the right, Y to the back (the front faces -Y), Z up.
`kit.finish()` puts the origin at the bottom centre. The trainer then places the model on the footprint of
the code-built model of the same part (`standIn` in `src/scene/models.ts`), so only the size and the
turn must be right. The board and the case are placed by their file (`PLACED_BY_FILE`): their origin must
be the code-built board's or case's.

## Views and photo comparison

Renders: `top`, `bottom`, `front`, `back`, `left`, `right` (orthographic) and `iso` (3/4 view, for a look).
Each view listed in `spec.json` with a photo is compared by `edges.py`:

- the photo is cut to the part by its plain background (or by `crop`), the render by its alpha;
- **precision**: model edges that have a photo edge within 2 px (low: the model has lines the part has not);
- **recall**: photo edges that have a model edge within 2 px (low: the model misses lines);
- **silhouette IoU**: how well the outlines cover each other;
- **aspect**: width / height of the part in the photo and in the render (a proportion error shows here first).

`compare/<view>_side.png` is photo | render | overlay. In the overlay, magenta is only in the photo,
cyan is only in the model, yellow agrees. Text and fine print always show as cyan or magenta: ignore them.
`edges.py` also runs alone: `python edges.py photo.jpg render.png out/prefix`.

## The agent loop

`.claude/skills/model-forge/SKILL.md` runs it: `model-builder` (`.claude/agents/model-builder.md`) writes
`build.py`, a new `model-reviewer` (`.claude/agents/model-reviewer.md`) each round compares the result with
the photos and the model in use now and returns a ranked list of differences. At most 5 rounds; nothing is
installed until a person agrees.

## Status

`parts/cpu/` is a first draft made to test the forge: a CPU with a printed label, the gold triangle,
notches and capacitors. It has no reference photo yet, so it is not reviewed and not installed.
