# Three directions for dineshd.cv

Status: exploration only. Din has not chosen a design (2026-12-28).

Prototypes only. Each has an opening, one motion idea and some of the approved
resume text. Open `index.html` to switch between them.

| Page | Idea |
| --- | --- |
| As of | His name in raised plaster. A date slider moves the sun from 2018 to today. |
| Solution curves | A direction field. Tap anywhere and the curve ends at the contact button. |
| Marble run | A 3D sorter with real physics. Marbles that fail a gate never reach the end. |

## Build

`src/` holds the sources. The pages in this folder are built from them:

    python3 design/directions/build.py

After a change to `src/marble-run.js`, bundle it first with esbuild and three@0.170.0
installed anywhere on `NODE_PATH`:

    esbuild src/marble-run.js --bundle --minify --format=iife --outfile=src/marble-run.bundle.js

Font, KaTeX and three.js licences are in `fonts/`.
