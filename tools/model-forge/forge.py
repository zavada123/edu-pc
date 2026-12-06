"""Model forge: build a part model in code, compare it with photos of the real part, export it for the trainer.

Run with Blender as a Python module (`pip install -r requirements.txt`):

    python tools/model-forge/forge.py cycle cpu

or with a Blender 5.3+ program:

    blender -b -P tools/model-forge/forge.py -- cycle cpu

Commands (KIND is a folder in parts/, the same name as the part kind in src/core/parts.ts):
    build KIND             build the model, check its size, save out/KIND/KIND.blend
    cycle KIND             build, render every view, compare with the photos, write out/KIND/report.md
    before KIND            render the model the trainer uses now (public/models/hd/FILE) into out/KIND/before/
    export KIND            build and write out/KIND/normal/FILE and out/KIND/hd/FILE (needs npx)
    export KIND --install  the same, then copy both files into public/models/ and public/models/hd/
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402

import edges  # noqa: E402
import kit  # noqa: E402
import studio  # noqa: E402

REPO = HERE.parent.parent
MODELS = REPO / "public" / "models"
GLTF_TRANSFORM = ["npx", "-y", "@gltf-transform/cli@4"]
NORMAL_TEXTURE_PX = 512
HD_TEXTURE_PX = 2048


def _args() -> list[str]:
    return sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]


def _spec(kind: str) -> dict:
    path = HERE / "parts" / kind / "spec.json"
    if not path.exists():
        sys.exit(f"no {path.relative_to(REPO)}: copy parts/_template/ to parts/{kind}/ first")
    return json.loads(path.read_text(encoding="utf-8"))


def _out(kind: str) -> Path:
    out = HERE / "out" / kind
    out.mkdir(parents=True, exist_ok=True)
    return out


def build(kind: str) -> dict:
    """Runs parts/KIND/build.py and returns the size check."""
    spec = _spec(kind)
    kit.reset()
    module_path = HERE / "parts" / kind / "build.py"
    loaded = importlib.util.spec_from_file_location(f"part_{kind}", module_path)
    if loaded is None or loaded.loader is None:
        sys.exit(f"cannot load {module_path}")
    module = importlib.util.module_from_spec(loaded)
    loaded.loader.exec_module(module)
    out = _out(kind)
    module.build(kit, out / "textures")
    kit.finish(kind)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{kind}.blend"))
    lo, hi = kit.bounds()
    size = [round(v, 3) for v in (hi - lo)]
    want = spec["size_cm"]
    tol = spec["tolerance_cm"]
    off = [round(s - w, 3) for s, w in zip(size, want)]
    check = {"size_cm": size, "want_cm": want, "off_cm": off, "ok": all(abs(o) <= tol for o in off)}
    print(f"size {size} cm, want {want} cm ±{tol}: {'ok' if check['ok'] else 'OFF'}")
    return check


def _report(kind: str, spec: dict, size: dict, scores: dict[str, edges.Score]) -> Path:
    out = _out(kind)
    history = out / "history.jsonl"
    run = sum(1 for _ in history.open(encoding="utf-8")) + 1 if history.exists() else 1
    entry = {"run": run, "time": time.strftime("%Y-%m-%d %H:%M"), "size": size, "views": {k: asdict(v) for k, v in scores.items()}}
    with history.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    lines = [
        f"# {kind}: run {run}",
        "",
        f"Size: {size['size_cm']} cm, wanted {size['want_cm']} cm ±{spec['tolerance_cm']}, off by {size['off_cm']}: "
        + ("**ok**" if size["ok"] else "**OFF**"),
        "",
        "| view | precision | recall | F1 | silhouette IoU | photo aspect | model aspect | side by side |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for view, s in scores.items():
        lines.append(
            f"| {view} | {s.precision} | {s.recall} | {s.f1} | {s.silhouette_iou} | {s.photo_aspect} | {s.model_aspect} | compare/{view}_side.png |"
        )
    lines += ["", "Renders: " + ", ".join(f"renders/{v}.png" for v in studio.ALL_VIEWS), ""]
    if run > 1:
        lines += ["Earlier runs (F1 by view):", ""]
        for line in history.read_text(encoding="utf-8").splitlines()[-6:-1]:
            e = json.loads(line)
            lines.append(f"- run {e['run']}: " + ", ".join(f"{k} {v['f1']}" for k, v in e["views"].items()))
    path = out / "report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def cycle(kind: str) -> None:
    spec = _spec(kind)
    size = build(kind)
    out = _out(kind)
    studio.render(out / "renders", list(studio.ALL_VIEWS))
    scores: dict[str, edges.Score] = {}
    for ref in spec["views"]:
        photo = HERE / "parts" / kind / ref["photo"]
        if not photo.exists():
            print(f"no photo {photo.relative_to(REPO)}: view {ref['view']} is not compared")
            continue
        crop = tuple(ref["crop"]) if ref.get("crop") else None
        scores[ref["view"]] = edges.compare(photo, out / "renders" / f"{ref['view']}.png", out / "compare" / ref["view"], crop)
        print(f"{ref['view']}: {asdict(scores[ref['view']])}")
    print(f"report: {_report(kind, spec, size, scores).relative_to(REPO)}")


def before(kind: str) -> None:
    """Renders the model in use now, decoded from meshopt, from the same views."""
    spec = _spec(kind)
    out = _out(kind) / "before"
    out.mkdir(parents=True, exist_ok=True)
    decoded = out / "decoded.glb"
    subprocess.run(
        [*GLTF_TRANSFORM, "optimize", str(MODELS / "hd" / spec["file"]), str(decoded), "--compress", "false", "--texture-compress", "false",
         "--simplify", "false", "--flatten", "false", "--join", "false", "--instance", "false", "--palette", "false", "--weld", "false"],
        check=True,
    )
    kit.reset()
    bpy.ops.import_scene.gltf(filepath=str(decoded))
    # the file is in three.js axes; the importer turns them back into Blender's
    studio.render(out, list(studio.ALL_VIEWS))
    print(f"renders: {out.relative_to(REPO)}")


def export(kind: str, install: bool) -> None:
    spec = _spec(kind)
    build(kind)
    out = _out(kind)
    raw = out / "raw.glb"
    bpy.ops.export_scene.gltf(filepath=str(raw), export_format="GLB", export_apply=True, export_yup=True)
    for folder, px in (("normal", NORMAL_TEXTURE_PX), ("hd", HD_TEXTURE_PX)):
        target = out / folder / spec["file"]
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [*GLTF_TRANSFORM, "optimize", str(raw), str(target), "--compress", "meshopt", "--texture-compress", "webp",
             "--texture-size", str(px), "--simplify", "false"],
            check=True,
        )
        print(f"{folder}: {target.relative_to(REPO)} ({target.stat().st_size // 1024} KB)")
    if install:
        shutil.copy(out / "normal" / spec["file"], MODELS / spec["file"])
        shutil.copy(out / "hd" / spec["file"], MODELS / "hd" / spec["file"])
        print(f"installed into {MODELS.relative_to(REPO)}/ and hd/: update models/CREDITS.md")


def main() -> None:
    args = _args()
    if len(args) < 2:
        sys.exit(__doc__)
    command, kind = args[0], args[1]
    if command == "build":
        build(kind)
    elif command == "cycle":
        cycle(kind)
    elif command == "before":
        before(kind)
    elif command == "export":
        export(kind, "--install" in args)
    else:
        sys.exit(__doc__)


main()
