# impasto · 厚油彩

> 中文: [README.md](README.md)

**A way of painting headpieces for stories, in code.**

Each headpiece holds two or three things, one of them doing something to another: two magpies face each other across a gap; a hawkmoth's tongue just reaches the nectar; steam from a bowl of soup drifts over and settles on a throne as a cloud. There is no background. Things sit directly on the page, most of the paper stays bare, and the picture is read together with the title and the text.

[![A storybook turns to a page and its headpiece is painted stroke by stroke](docs/demo/storybook.webp)](https://github.com/marikagura/akira-atelier/raw/main/impasto/docs/demo/storybook.mp4)

Click for the full film (one minute, silent): the book turns through five stories, and each headpiece is painted on its page stroke by stroke. The strokes you see are the thousands the engine hands to the oil brush; the page turns and camera were made separately and are not part of this repository.

## The style

Small oil paintings, like the plates in an old picture book, painted straight onto the page.

The ground is always the same: thick oil paint with every stroke visible, the arrangement of old natural-history plates and jewellery catalogues, a long Art Nouveau line, Rococo pink and gold. The objects follow the story and borrow the old craft of wherever it takes place: Timurid star tiles for Samarkand, an Iranian rock-crystal inkwell for Kubla Khan, the magpies and plum branches of Chinese bird-and-flower painting for *The Magpie Bridge*. Each picture also hides one thing its story leaves unsaid. In that last one it is the gold star circling an empty point: both sides can see it, and neither has to look back.

![The six examples](docs/samples/six.jpg)

Every stroke is computed. Forms are built and lit, then broken into several thousand strokes, sometimes more than ten thousand, that an oil brush lays down in order.

## What it can paint

Give it a story, a few lines of a diary, or just a title, and it chooses what to paint. There is no image model here. Whoever paints (usually an agent that can write code) reads the text, settles on who is doing what to whom, checks what the things really look like, and writes a Python program that builds the forms. Every piece is written from scratch and its silhouette takes a few rounds. A first result is recognisable but rough in the details; say what looks wrong and let it keep revising.

![Running Late: a snail on the minute hand of a pocket watch](docs/samples/title-only.jpg)

This one came from a single line: "Paint a headpiece, the title is *Running Late*" (given in Chinese). The painter was an agent seeing this repository for the first time; it looked up tickets and snails on the web and took five rounds. A snail sits on the minute hand and drags it back, so the watch runs slow; on the other end of the chain is a ticket for 20.00, and its number, 0011, is the minutes lost.

- **Comes easily**: flowers, birds, insects, vessels, jewellery; things with a clear outline and detail worth looking at.
- **Takes work**: people and faces, which it has painted least and which go wrong most easily. A bulky thing on its own looks heavy; stretch it out, or scatter something light around it.
- **Not a fit**: full scenes with a background, photographic realism.
- **Ready-made parts**: long leaves, ribbons, bows, keys, beads, shells, acanthus, a rose, a partridge, peacock feathers. Anything else has to be built.

## Quick start

```bash
git clone https://github.com/marikagura/akira-atelier && cd akira-atelier/impasto
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd pen && npm install && cd ..

python3 -I examples/magpie_bridge.py out/magpie_bridge 1     # K=1 preview, seconds to a dozen seconds
open out/magpie_bridge.jpg                                   # transparent art composited on paper-colored ground
```

You'll also need a Chrome or Chromium install (for headless rendering). If it isn't found automatically, point `CHROME_BIN=/path/to/chrome` at one.

`K` is the render multiplier: `1` gives you a composition check in seconds, `1.6` is a twenty-ish-second final pass. The scripts in `examples/` all run as-is. To write your own, start from `first_leaf.py`: some thirty lines, one leaf and one drop of dew.

## How it paints

1. **Build the geometry.** `oleum/forma.py`'s `Forma` lays surface patches into the canvas and shades them under one consistent light source — this is where volume and material come from, not the brushwork itself.
2. **Turn it into strokes.** `oleum/ictus.py`'s `pinge()` slices the shaded surfaces into thousands of stroke descriptions (position, width, color, load) — a plain JSON structure.
3. **Actually paint it.** `pen/paint.mjs` hands that JSON to a hand-written canvas oil brush in `pen/brushes.js` (paint squeezed from a tube, dry-brush edges, a relief/specular pass at the end), rendered to PNG inside a disposable headless Chrome instance.
4. **Finish.** A Kuwahara filter (C implementation in `oleum/kuw.c`, falls back to pure Python without a compiler) softens the individual bristle marks into coherent color fields; a base layer and paper-colored preview are composited on top.

## Layout

```
oleum/            the painting engine: geometry, materials, animal/object parts, render calls (Python)
pen/              the oil-paint renderer: canvas brushes + headless-Chrome scheduling (Node)
examples/         ten complete, independently runnable examples, plus `first_leaf.py` (the shortest one, to start from) and `size_demo_rose.py` (changing the canvas size)
docs/samples/     finished examples, and comparisons across three canvas sizes
docs/demo/        the film at the top of this page
fonts/            optional: drop in your own .ttf files (see below)
```

Module names under `oleum/` are Latin (`forma` = form/shape, `ictus` = brushstroke, `penna` = feather/pen, `massa` = mass…); `SKILL.md` has a glossary.

## Size and configuration

Every tunable number lives in one place, `oleum/config.py`:

| Variable | Meaning |
|---|---|
| `CANVAS_W`, `CANVAS_H` | Canvas size in pixels; the aspect ratio shapes the headpiece |
| `DISPLAY_HEIGHT` | How tall this image will actually be shown once placed on a page |
| `BRUSH_SCALE` (derived) | Scales stroke width/length: shown smaller → strokes get thicker, so it still reads as brushwork at thumbnail size instead of blurring into thin lines |
| `PAPER_DAY`, `PAPER_NIGHT` | Paper color (day / night) |
| `DRAW_FRAME` | Whether the page template draws a hairline border and four corner diamonds |
| `COUNT_FROM` | Start date for the "NOX …" night count in the page header; off by default |

`docs/samples/` shows the same engine rendered at three canvas presets (using `examples/size_demo_rose.py`, a single centered rose; the composition itself needs no code changes, only the numbers in `config.py`):

| Preset | `CANVAS_W × CANVAS_H` | `DISPLAY_HEIGHT` | File |
|---|---|---|---|
| Banner (default; the original use case — a book headpiece) | 2640 × 930 | 136 | `docs/samples/size-banner.jpg` |
| 16:9 (e.g. a web banner or video title card) | 1600 × 900 | 260 | `docs/samples/size-16x9.jpg` |
| Square (e.g. a social media header) | 1400 × 1400 | 340 | `docs/samples/size-square.jpg` |

Note: `BRUSH_SCALE` only applies to strokes generated from surfaces. Fine strokes placed by hand through `Manus` (feathers, thin lines, lettering) keep the width written in the script.

`config.py` tunes canvas resolution and stroke scale, not the composition itself. The wide, sprawling banner compositions in `examples/` (two whales singing across an ocean, an envelope unfolding into a satellite) were hand-placed for that aspect ratio; switching to a very different one (banner → square) generally calls for a fresh composition sized to the new frame, the way `size_demo_rose.py` was written specifically for that purpose — rather than expecting one composition to look right at any shape.

## Placing it with text

`oleum/cum_textu.py` drops a painted headpiece into a "title + drop cap + body text" page template, producing a day and a night version side by side:

```bash
python3 -I oleum/cum_textu.py out/magpie_bridge.png examples/sample-text.txt out/magpie_bridge-page.jpg
```

See `examples/sample-text.txt` for the body-text format.

### Fonts

Falls back to the system's default serif font with no layout changes. To get the same decorative look as the sample images, drop the corresponding `.ttf` files into a `fonts/` folder at the repo root (gitignored; no font files ship with the repo, to avoid font-licensing questions):

| File | Used for |
|---|---|
| `CormorantGaramondLatin-Medium.ttf` | the date line and small headings (Latin capitals) |
| `SiyinSong-GB.ttf` / `FlyFlowerSong-GB.ttf` / `KeBenSong-Ext.ttf` | CJK body text and drop cap (any one found is used) |
| `MonsieurLaDoulaise-Regular.ttf` | the cursive Latin subtitle under the title |

## The examples

All in `examples/`, each about a public fact or legend, runnable and editable as a template:

- `magpie_bridge.py` — magpies forming a bridge so two lovers can cross a river of stars
- `night_bloom.py` — Darwin's long-spurred orchid, and the hawkmoth with a tongue to match
- `samarkand_blue.py` — cobalt glaze on Central Asian tilework, and a vine that comes out blue after passing through fire
- `song_across_pacific.py` — a humpback whale's song carried across the Pacific
- `shrimp_to_sun.py` — a pistol shrimp's snapping claw, whose collapsing bubble briefly reaches sun-surface temperatures
- `voyager_golden_record.py` — the Voyager Golden Record, carrying a recording of human vital signs
- `kubla_khan.py` — *Kubla Khan*: a peacock quill in a rock-crystal inkwell, and a third ring of ink that never closes
- `cloud_on_the_throne.py` — the steam from a bowl of hot soup settles on a throne as a cloud
- `panettone.py` — Christmas bread, hung upside down overnight as it comes out of the oven
- `running_late.py` — the snail on the minute hand, shown above

## For agents

`SKILL.md` is written for an agent that can load skill files: it covers the judgment calls (what makes a composition "right"), the homework before painting, and the pacing of showing work to a person. Running the scripts directly doesn't require reading it.

## Dependencies

- Python 3.10+: `numpy`, `scipy`, `Pillow`, `matplotlib` (see `requirements.txt`)
- Node 18+: `sharp` (see `pen/package.json`)
- A Chrome / Chromium install (headless rendering; `CHROME_BIN` env var to point at one)
- A C compiler (optional): speeds up one filtering pass in `oleum/kuw.c`; falls back to pure Python without it

## License

Code [MIT](LICENSE), images and films [CC BY-NC 4.0](LICENSE-ART). Free for your own use.
