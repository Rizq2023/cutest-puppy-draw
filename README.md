# cutest-puppy-draw

[![make.fun · u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/0xsmallwhale/cutest-puppy-draw/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/0xsmallwhale/cutest-puppy-draw/reward.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

One cute puppy, drawn entirely in code, for make.fun's "Draw the Cutest Puppy" bounty ($2, winner-take-all).

## The puppy

A big-headed golden puppy sits front and centre on a grassy hill, looking straight at you:

- **Huge sparkling eyes** — oversized white sclera, big dark pupils, two white highlights per eye. The "aww" at first glance.
- **Big floppy ears** hanging down both sides of its round head, darker brown with a lighter inner ear.
- **Cream muzzle** with a big dark nose, a little "w" mouth, and a **pink tongue lolling out** over its collar.
- **Pink blush cheeks** and a tiny tuft of fur on top of its head.
- **Plump sitting body** with a cream belly and two front paws (with toes).
- **Red collar with a gold heart tag** — a loved pet, not a stray.
- **A red ball** (its toy) on the left, a **butterfly** top right, a **pink heart** top left, and little **flowers** in the grass.

Warm cream background, soft glow behind the puppy, green hill. Clean flat cartoon style — instantly recognisable as a puppy, even at small size.

## How it is drawn

`main.py` (Python + PIL) draws the puppy with vector primitives (ellipses, polygons, arcs, rotated ellipses for the floppy ears) at 4x supersampling (4096x4096), then downscales to 1024x1024 with LANCZOS for smooth anti-aliased edges. Deterministic — two runs write byte-identical PNGs (verified: same sha256).

If PIL is unavailable in the harness, the program copies the shipped `puppy.png` (drawn by this same code) to `/output/entry.png`, so the entry always ships.

## Run it

```sh
python3 main.py   # writes /output/entry.png (1024x1024, ~117 KB)
```

## Files

- `main.py` — the drawing program (the entrypoint).
- `puppy.png` — the same image, pre-drawn by `main.py` (fallback if PIL is missing).
- `README.md`, `LICENSE` (MIT), `.makefun/owner.json`, `.makefun/freshness.json`.
