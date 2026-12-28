# jewelcase

> 中文: [README.md](./README.md)

**A CD case for an album or a playlist: cover, spine and back, assembled into clear plastic.**

The three pieces of paper are one web page, laid out in millimetres. The case, its hinge, the reflections and the bright edges are ready-made; one command puts them together in about four seconds.

<img src="docs/demo/case.webp" width="420" alt="One line in a chat; the case opens to show rain on a pond that settles into the cover, the case modelled in Blender and the cover laid in; then it closes and stands up">

The animation shows where it comes from: the case was modelled and rendered in Blender and ships with the repository. You do not need Blender; what you get looks like the pictures below.

![Two examples](assets/examples.jpg)

The pictures in these two were made in code by Claude: a pond in the rain and a sea at night, each computed point by point from the way water reflects the sky. No image generator and no traced picture was used. The program that paints each one is in its folder, `paint.py`.

## With your AI

Give this line to your AI. Any that can read files and run commands will do:

```
Read the jewelcase folder in https://github.com/marikagura/akira-atelier and make a CD for this playlist: Moon River, Autumn Leaves, La Mer, Misty
```

To print a photo you took or a picture you made, give it along:

```
Read the jewelcase folder in https://github.com/marikagura/akira-atelier and make a CD case for this playlist, using my photo at ~/Desktop/sea.jpg for the cover, with these five tracks on the back: …
```

A square picture works best, 1400 pixels or more. An upright one is fine too; say which part to keep.

To keep it for good, put this folder in your tool's skills directory; many tools read `~/.agents/skills/`. In Claude Code there is also a one-liner: `/plugin install jewelcase --marketplace marikagura/akira-atelier`

## By hand

It needs Node 22 or later and a Chrome, Chromium or Edge, nothing else (tested with Node 25 on macOS).

```bash
git clone https://github.com/marikagura/akira-atelier && cd akira-atelier/jewelcase
node scripts/make.mjs examples/nocturnes/design.html
```

`out/nocturnes/` will hold:

| | |
|---|---|
| `sheet.png` | front, back and spine laid out together |
| `small.png` | the size it has in a phone chat, on a light and a dark ground |
| `front` `back` `spine` `side` | single pieces with transparency; the `-dark` ones are for dark grounds |
| `open.html` | click to stand it up from its spine, click to turn it over, click to close; the styles can be moved into your own page |

For a new case, copy a folder from `examples/` and edit it: three `<section>`s, `cover`, `spine` and `back`, with fixed sizes and everything inside placed in millimetres. `--on wallpaper.jpg` changes the ground, `--ppm 12` makes larger pieces.

## Folder

| | |
|---|---|
| `SKILL.md` | how to take a one-line request, lay out the cover and the back, choose type, and what to fix when looking at the result (in Chinese) |
| `examples/` | two cases: a title written in the water, and one sea seen from two angles |
| `scripts/` | `make.mjs` makes a case, `cut.mjs` samples colours, crops and lifts lettering |
| `lib/` | paper sizes, compositing, driving the browser |
| `plates/` | the light on the case, one image; `make/` holds the Blender scripts that build and render it, not needed for everyday use |

## License

Code [MIT](LICENSE), images and films [CC BY-NC 4.0](../LICENSE-ART). What you make with it is yours. Free for your own use.
