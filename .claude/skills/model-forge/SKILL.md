---
name: model-forge
description: Build or remake a realistic 3D model of one computer part for the trainer with a builder agent and a reviewer agent, compared with photos of the real part. Use when asked to make, remake or improve a part model (cpu, ram, gpu and the rest).
---

# Model forge loop

Read `tools/model-forge/GUIDE.uk.md` first: the method, photo rules, model rules and the install checklist.

Input: a part kind (a folder name in `tools/model-forge/parts/`, the same as in `src/core/parts.ts`).

1. Setup (once per machine): see `tools/model-forge/README.md`. Check that the forge runs:
   `python tools/model-forge/forge.py build _template` must print a size line.
2. If `parts/<kind>/` does not exist, copy `parts/_template/` to it and fill `spec.json` with the
   real part's sizes. Without photos in `refs/`, stop and ask the person for them (see `refs/README.md`).
3. Run `forge.py before <kind>` once, so the reviewer can compare with the model in use now.
4. Loop, at most 5 rounds:
   - Start the `model-builder` agent for `<kind>` (in the first round with no list; later with the
     reviewer's last list, word for word).
   - Start a new `model-reviewer` agent for `<kind>` (a new one each round, so it has fresh eyes).
   - Stop when the verdict is `ready`, or when F1 and IoU did not grow for two rounds.
5. Show the person `out/<kind>/renders/iso.png`, the `before/iso.png` and the last `*_side.png`,
   and the reviewer's last list. Export and install only after the person agrees:
   `forge.py export <kind> --install`, then add the model to `public/models/CREDITS.md` (our own
   model, no external author) and open the trainer (`npm run dev`) to check it in the scene.
