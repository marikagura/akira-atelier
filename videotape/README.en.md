# videotape

> 中文: [README.md](./README.md)

**A video tape for a film: five pieces of paper, assembled into a clear shell.**

The front and spine of the sleeve, the two labels on the cassette and the index card are one design, written as one web page in millimetres. The shell, the reels, the light and the shadows are already rendered; one command puts them together in four or five seconds. How far the film has been watched sets the size of the two reels.

<img src="docs/demo/tape.webp" width="420" alt="One line in a chat; the tape opens to show a length of silk that spins and settles into the picture, the shell modelled in Blender and the print laid on it; then it closes, finished">

The animation shows where it comes from: the shell was modelled and rendered in Blender and ships with the repository. You do not need Blender; what you get looks like the pictures below.

![Two examples](assets/examples.jpg)

The pictures in these two were made in code by Claude: the length of silk comes from a cloth simulation, and the fireworks were computed point by point. No image generator and no traced picture was used. The program that paints each one is in its folder, `paint.py`.

## With your AI

Give this line to your AI. Any that can read files and run commands will do:

```
Read the videotape folder in https://github.com/marikagura/akira-atelier and make a tape for A Trip to the Moon
```

Home recordings work too, with handwritten labels:

```
Read the videotape folder in https://github.com/marikagura/akira-atelier. I filmed my dog at the beach this weekend, make me a tape for it
```

To keep it for good, put this folder in your tool's skills directory; many tools read `~/.agents/skills/`. In Claude Code there is also a one-liner: `/plugin install videotape --marketplace marikagura/akira-atelier`

## Printing your own picture

A photo you took or a picture you made can go on the paper. Give it along:

```
Read the videotape folder in https://github.com/marikagura/akira-atelier. I filmed my dog at the beach this weekend, make me a tape for it, using my photo at ~/Desktop/dog.jpg
```

For more say in the result, add any of these three: which part of the photo to keep; the colour of the shell; what goes on the spine. An upright picture works best, at least 1000 pixels on the short side.

## By hand

It needs Node 22 or later and a Chrome, Chromium or Edge, nothing else (tested with Node 25 on macOS).

```bash
git clone https://github.com/marikagura/akira-atelier && cd akira-atelier/videotape
node scripts/make.mjs examples/danse-serpentine/design.html
```

`out/danse-serpentine/` will hold:

| | |
|---|---|
| `sheet.png` | the whole set laid out together |
| `small.png` | the size it has in a phone chat, on a light and a dark ground |
| `sleeve` `sleeve-spine` `tape` `tape-spine` `card` | single pieces with transparency; the tape also comes as `-dark`, for dark grounds |
| `open.html` | click to roll it open, click again to close; the styles can be moved into your own page |

For a new set, copy a folder from `examples/` and edit it: five `<section>`s with fixed sizes, everything inside placed in millimetres. `--on wallpaper.jpg` changes the ground, `--ppm 12` makes larger pieces.

## Shells

Eight ready colours, by name in `data-shell`, or any `#rrggbb`, like the bottom row. `data-seen` is how far it has been watched, from 0 to 1.

![Shell colours](assets/shells.jpg)

## Folder

| | |
|---|---|
| `SKILL.md` | how to take a one-line request, place a picture, choose a layout and type, and what to fix when looking at the result (in Chinese) |
| `examples/` | two designs: one object carried through all five pieces, and a home recording |
| `scripts/` | `make.mjs` makes a set, `cut.mjs` samples colours, crops and lifts lettering, `shells.mjs` draws the colour chart |
| `lib/` | paper sizes, compositing, driving the browser |
| `plates/` | the rendered shells and light, nine images, two megabytes; `make/` holds the Blender scripts that build and render them, not needed for everyday use |

## License

Code [MIT](LICENSE), images and films [CC BY-NC 4.0](../LICENSE-ART). What you make with it is yours. Free for your own use.
