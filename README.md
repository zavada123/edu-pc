<h1 align="center">edu-pc</h1>

<p align="center">
  <b>«Збери комп'ютер»: a 3D PC-building trainer for computer science lessons in grades 3–9.</b><br>
  Put the parts in the right places step by step, answer a short question before key steps and get an explanation for every mistake.
</p>

<p align="center">
  <a href="https://github.com/zavada123/edu-pc/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/zavada123/edu-pc/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="https://zavada123.github.io/edu-pc/"><img alt="Live demo" src="https://img.shields.io/badge/demo-live-2ea44f?logo=githubpages&logoColor=white"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-strict-3178c6?logo=typescript&logoColor=white">
  <img alt="React 19" src="https://img.shields.io/badge/React-19-61dafb?logo=react&logoColor=black">
  <img alt="three.js" src="https://img.shields.io/badge/three.js-0.187-000000?logo=threedotjs&logoColor=white">
</p>

<p align="center">
  <a href="https://zavada123.github.io/edu-pc/"><b>Live demo</b></a> ·
  <a href="https://eduprostir.com/pc"><b>On EduProstir</b></a> ·
  <a href="#installation">Installation</a> ·
  <a href="#usage">Usage</a> ·
  <a href="#api">API</a>
</p>

<p align="center">
  <a href="https://zavada123.github.io/edu-pc/"><img src="docs/screenshot.png" alt="edu-pc: the open case with the motherboard, graphics card, disk and power supply, the list of steps on the left and the parts tray below" width="800"></a>
</p>

## Why

Few schools can give every student a real computer to take apart, and a wrong move can break a part. In `edu-pc` students look at the parts of a computer, put them in the right places step by step, answer a short question before key steps and get an explanation for every mistake: a CPU turned the wrong way, RAM in the wrong slots, the cooler cable on the wrong header.

The student-facing text is in Ukrainian. It was built for [EduProstir](https://eduprostir.com) (the trainer «Збери комп'ютер» on `/pc`).

> Status: stage 6 of the [roadmap](#roadmap). Grade 8 builds the motherboard on the desk and then the whole computer in the case, then follows a photo's path through it, upgrades it for video editing and sees what a power cut erases; grades 3–4 unbox a new computer, sort its devices and plug it in. All of it works on a computer and a phone. Troubleshooting exercises give a built computer with one fault to find and fix.

## Features

- A 3D bench (three.js, loaded on first use as a separate chunk): a motherboard of our own design on the desk, an open case lying on its side, or a desk with the finished system unit, boxes and sorting baskets; every part modelled in code, realistic materials, shadows.
- Take a part from the tray (or from its basket or open box on the desk), turn it with ⟲ ⟳ (or Q / E), tap the place for it. Click the socket lever or a power button to switch them. Click a part or a box to read what it does. Cables run from the power supply, or from the devices on the desk, to the plugs you connect.
- Once the computer is on, its fans spin and the monitor on the desk lights up.
- The next target glows (the «Підказки» switch turns it off), the camera glides to it, and every mistake is explained.
- Slot names: when a part is in hand, a tag names every slot it fits («A2», «Роз'єм HDMI»); the pointer over a slot outlines it and says what goes there and whether the part in hand fits. The «Назви роз'ємів» switch tags every free slot.
- «На весь екран» covers the page with the trainer (and asks the browser for full screen where it can); Esc or the button leaves it.
- On the grade 3–4 desk the system unit stands with its front to the student; for the cables the camera goes round to its back. A part in hand never goes inside it.
- Realistic models: `public/models/*.glb` are real parts (the ASUS Strix Z370-E board, CPU, RAM, M.2 SSD, cooler, graphics card, power supply, hard disk, the Fractal Design Meshify C case, monitor, keyboard, mouse, desk speakers, inkjet printer, USB flash drive), about 2.6 MB together, so they work on phones too; `public/models/hd/` has the same models with full detail and sharper textures (about 6.5 MB). The slots in `src/scene/layout.ts` are measured on that board. The package ships them in `lib/models/` (`edu-pc/lib/models` in node_modules): serve that folder on your site and pass its URL as `modelsUrl`. Only the models the open exercise needs are loaded; the scene opens once they are in, and a part whose model fails to load uses the simpler model built in code. Textures are read through `<img>`, so the page's Content-Security-Policy needs `blob:` in `img-src` only. Authors and licences (CC BY 4.0): `public/models/CREDITS.md`.
- New part models are built in code and checked against photos of the real part with `tools/model-forge` (see [its guide](tools/model-forge/GUIDE.uk.md)).
- Graphics switch: «Графіка» in the header picks «Проста» (models built in code, fewer pixels, for old computers), «Звичайна» (the realistic models) or «Висока» (`hd/`); the choice is remembered in localStorage. `quality` sets the starting level («Висока» by default). Inside the case the cables run along fixed routes with round bends and cable ties.
- Ports and cables: every socket a cable goes into is in a port map (`src/scene/ports.ts`), measured on the realistic models: the board's headers, SATA, USB and HDMI, the graphics card's power and outputs, the disk's sockets and the power supply's own panel. Each port knows its face, the way a plug goes in and the way its long side runs, in its device's own coordinates, so the scene places it wherever the device stands (on the desk, in the case, in the standing system unit) and every plug is built to its port's size. The cable routes (`src/scene/routes.ts`) are fixed steps along one axis at a time, through the case's grommets and behind its tray; the tests check that plugs seat in their ports and that no route runs at a slant, through a part or into another cable.
- `TaskCatalog` shows the exercises as cards by grade (kind, title, what to do, steps, a check mark when done); `nextScenario` from `edu-pc/core` picks the next one not done.
- Every color comes from the EduProstir palette (`src/ui/tokens.css`).

## Built-in tasks

| id | Grade | Topic |
|---|---|---|
| `grade8-club-desk` | 8 | «ПК і його складові»: what is inside, building the motherboard on the desk |
| `grade8-club-case` | 8 | «ПК і його складові»: the power supply, board, graphics card and disk into the case, cables, monitor, keyboard and mouse, power on |
| `grade8-club-lab` | 8 | «ПК і його складові»: the photo's path from a smartphone to the screen, saving to disk, upgrading for video editing (cores against frequency), what disappears at power off |
| `grade8-fault-cpu-power`, `grade8-fault-hdmi`, `grade8-fault-disk` | 8 | Troubleshooting: no CPU power (fans spin, dark screen), the monitor on the board's HDMI with a graphics card in, the disk's data cable out («Диск D: не знайдено») |
| `grade3-fault-monitor`, `grade3-fault-strip` | 3–4 | Troubleshooting: the monitor cable fell out, the power strip is switched off |
| `grade3-new-box` | 3–4 | «Нова коробка»: unbox the devices, sort them into «передає в комп'ютер», «показує результат» and «зберігає на потім», set up the desk, plug in HDMI and USB, power on the system unit and then the monitor, advise a laptop for the dacha |

## Installation

```bash
npm install github:zavada123/edu-pc#<commit>
```

Pin a commit, so that an update never changes the exercises you have already given out. The built package is committed in `lib/`. Peer dependencies: `react` and `react-dom` 19 or newer.

## Usage

```tsx
import { EduPc } from "edu-pc/react"
import { grade8Club } from "edu-pc/core"
import "edu-pc/style.css"

<EduPc scenario={grade8Club} onComplete={(report) => save(report)} />
```

## API

### `<EduPc>` props

| Prop | |
|---|---|
| `scenario` | The exercise (`Scenario` from `edu-pc/core`). |
| `hints` | Light up the next target. |
| `lightGraphics` | Fewer pixels, for old computers. |
| `quality` | The starting graphics level («Висока» by default). |
| `onNext` | Shows a «Наступне завдання» button at the end. |
| `initialState` | Resume a saved session. |
| `onAction` | Every action, for a replay log. |
| `onComplete` | The report. |
| `layout` | Your own 3D layout for a scenario. |
| `modelsUrl` | A folder with the realistic part models (see [Features](#features)). |

### `edu-pc/core`

`edu-pc/core` has no React and no 3D, so a lesson page, a server or a test can use it.

```ts
import { apply, grade8Club, hintFor, report, startState } from "edu-pc/core"

let state = startState(grade8Club)
const outcome = apply(grade8Club, state, { type: "set", control: "socketLever", value: "up" })
// outcome.result: "ok" | "mistake" | "question" | "ignored", with a message for the student
state = outcome.state

hintFor(grade8Club, state) // which parts and slots to light up
report(grade8Club, state)  // steps done, mistakes, mistakes by lesson goal (A, B, C)
```

- **Scenario** — plain data: parts, slots (with the one turn a part fits), controls (socket lever, side panel, power) and steps.
- **Steps** — `sequence` (tap markers in the order data goes: USB → RAM → processor → graphics card → monitor), `upgrade` (buy cards within a budget until a task is fast enough; `montageMinutes` is the speed model), `sort` (what is lost at power off and what is kept), `inspect` (read about the parts), `place` (one or several parts into allowed slots, e.g. two RAM modules into A2 and B2; a part placed earlier can be moved), `set` (switch a control; `otherControls` explains a likely wrong button, such as the monitor's instead of the computer's). Any step can ask a question first; an `inspect` step with no parts is a question on its own.
- **State** is never changed in place; every action returns a new state, so a session can be saved as an action log and replayed (`replay`).
- `validateScenario` lists authoring errors in Ukrainian; `solution` builds a correct run, and the tests replay it for every scenario.

## Roadmap

1. Core and the grade 8 desk scenario ✓
2. 3D scene (three.js, parts modelled in code): pick up, turn, place, highlights ✓
3. Building into the case, grade 8 ✓
4. Grade 3–4 scenario: unboxing, sorting input and output devices, plugging in ✓
5. Data path, upgrade and «power off» tasks ✓
6. Troubleshooting mode ✓
7. Lessons on EduProstir

## Development

```sh
npm ci
npm run dev       # demo page
npm test          # vitest
npm run typecheck
npm run build     # demo in dist/
npm run build:lib # lib/: core.js, react.js, the scene chunk, style.css and types
```

Demo page: `?cards` shows the task cards over the trainer, `?step=4` starts at step 4; `?s=grade8-club-case` opens the case scenario, `?s=grade8-club-lab` the data path, upgrade and power-off tasks, `?s=grade3-new-box` the grade 3–4 one, `?light` turns on light graphics.

## License

The code is [MIT](LICENSE). The realistic part models in `public/models/` (and `lib/models/` in the package) are not under the MIT licence: each one is by its own author under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), changed for the simulator. Whoever serves or reuses them must credit the authors in a reasonable way: keep [`CREDITS.md`](public/models/CREDITS.md) next to the models and link the credits from the site, for example on an «about» page. The parts modelled in code (`src/scene/`) are MIT.

Product names such as ASUS, Fractal Design, MSI, NVIDIA GeForce, Western Digital, Cooler Master, Aerocool and Epson only say which real part a model shows; they are trademarks of their owners. This project is not affiliated with them.
