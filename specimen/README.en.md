# specimen · 标本图鉴

> 中文: [README.md](./README.md)

**Engraves an object the way an old natural-history book would, in code.**

One object on a sheet of paper. Light and shade come from line alone: thick in the dark, thin in the light, none at all where it is brightest. The lines follow the way the thing itself grew. A sea snail gets its growth lines, a persimmon is ringed over the shoulder, a crystal changes direction on every face. Colour is a single thin wash. At night the paper turns dark and pale lines fall only where the light does.

<img src="docs/demo/six.webp" width="420" alt="A jar opens in the specimen cabinet and its plate is engraved line by line">

A cabinet of specimens; one jar is picked, its plate is drawn on the spot, and then the next. The lines you see are the thousands in the drawing itself, and the six drawings are in `examples/cabinet/`; the cabinet was made separately and is not part of this repository.

## The style

Plates like the ones in an old natural-history book.

The ground is always the same: a fine outline, slightly heavier on the shaded side; hatching that only crosses in the darkest places; a small shadow of level lines underneath. The material decides the cut. Wood follows its grain, cloth is warp and weft, fur is short tufts, stone is stippled, metal sets its brightest patch right against its darkest band, and glass is barely cut at all: its edges and reflections do the work. One piece or a whole cabinet, it should read as the same hand.

![Ten examples](assets/examples.png)

The lines are not traced from a picture. A curved object is first modelled from a few simple volumes, which are measured and never rendered. It is then sliced layer by layer as the viewer sees it, and the cuts become the lines. That is why they wrap around a swelling and turn over an edge.

## What it can draw

There is no prompt-to-image model here. Whoever draws (usually an agent that can write code) looks up what the thing really is like, then writes some JavaScript that models it and decides how the lines run. Every piece is written from scratch and takes a few rounds.

- **Comes easily**: fruit, vessels, minerals, shells, leaves, boxes, jars and bottles; single things with an outline you can describe; sets of icons or card illustrations.
- **Depends on the pose**: cats, rabbits, birds. Seen from behind or curled up they look good; faces are the hardest part.
- **Takes work**: hands, heavily folded clothing.
- **Not a fit**: portraits, large scenes, photographic realism.
- **Ready-made parts**: egg, block, ring, bent tube, turned jars and cups, flat-faced crystals, two kinds of leaf vein, fur, woven cloth; skins for fruit, glaze, metal and matte surfaces.

## Quick start

```bash
git clone https://github.com/marikagura/akira-atelier && cd akira-atelier/specimen
node scripts/draw.mjs examples/pebble.mjs
```

This writes a day and a night version (SVG and PNG) and a side-by-side preview to `out/`. You need Node (tested on 25) and nothing else. The PNGs borrow an installed Chrome, Chromium or Edge; without one you still get the SVGs.

To draw something new, start from `examples/pebble.mjs`. It is a little over twenty lines.

## Use it with your AI

Give this folder to your AI, have it read `SKILL.md` first, then say what to draw. Any that can read files and run commands will do. The skill and its references are in Chinese.

To keep it for good, put it in your tool's skills directory. Many tools read `~/.agents/skills/`:

```bash
mkdir -p ~/.agents/skills && cp -r . ~/.agents/skills/specimen
```

A casual line is enough: "draw a cat", "a bubble tea, make it pretty", "draw me summer". When no object is named, it picks one for you and says what else it could have been.

## The strokes

One pebble, one stroke added at a time. The last row shows veins, single strokes and cloth. [references/strokes.md](references/strokes.md) shows how each is written.

![Stroke chart](assets/strokes.png)

1 contour · 2 parallel hatching · 3 lines that follow the form · 4 cross-hatching · 5 stipple · 6 wash · 7 highlight · 8 cast shadow · 9 all together · 10 the same form in rough stone · 11 in metal · 12 facets · 13 radiating veins · 14 side veins · 15 single strokes · 16 cloth

## Layout

| | |
|---|---|
| `SKILL.md` | The steps, starting values, and a table for fixing what looks wrong |
| `references/` | The sixteen strokes, and how to engrave sixteen materials |
| `examples/` | Pebble, persimmon, sea snail, amethyst, ginkgo leaves, rabbit, brass hand bell, matchbox, teacup, candy jar; in `cabinet/`, the six from the film: a painted figurine, a round fan, a wax tablet, a pomander, a sprig of silk plum, an advent calendar |
| `lib/` | Strokes, volumes, flat-faced solids, layers, SVG output |
| `scripts/` | `draw.mjs` renders pieces, `chart.mjs` rebuilds the two images above |

## Credits

- Formulas for the basic volumes, blending and carving: Inigo Quilez, [iquilezles.org](https://iquilezles.org/articles/), code snippets under MIT
- The seeded random generator mulberry32: Tommy Ettinger, CC0

## License

Code [MIT](LICENSE); images and films [CC BY-NC 4.0](../LICENSE-ART). Free for your own use.
