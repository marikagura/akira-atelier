# akira-atelier

> 中文: [README.md](./README.md)

Skills for painting in code, one way of painting each. Let your AI read one, and it can paint that way.

All the samples here were painted by Claude, with no image model and no picture underneath. Free for your own use.

[Impasto](#impasto) · [Specimen plates](#specimen) · [Trinkets](#trinket) · [Video tapes](#videotape) · [CD cases](#jewelcase)

<a id="impasto"></a>

## [Impasto](./impasto/)

![A storybook turns to a page and its headpiece is painted stroke by stroke](impasto/docs/demo/storybook.webp)

Made for the headpieces of a storybook. Small oil paintings, like the plates in an old picture book, with the paint laid on thick and every stroke showing; a long Art Nouveau line, Rococo pink and gold. Wherever the story takes place, it borrows the old craft of that place.

![Six headpieces](impasto/docs/samples/six.jpg)

<a id="specimen"></a>

## [Specimen plates](./specimen/)

<img src="specimen/docs/demo/six.webp" width="420" alt="A cabinet of specimens; one jar is picked and drawn on the spot">

The way of old natural-history plates. An outline first, a thin wash of colour, then line after engraved line that follows the form.

![Ten examples](specimen/assets/examples.png)

<a id="trinket"></a>

## [Trinkets](./trinket/)

![A light passes behind the goblet: green turns red, red turns green](trinket/examples/act/goblet-act.webp)

Give it a piece of text, or just the name of a thing, and it makes a small object lying on paper. Metal, enamel and glass, with thickness and a shadow, and it moves when you click it.

![A lighthouse, a goblet, a lipstick, a small tube of radium and an oil lamp, by day and by night](trinket/examples/overview.png)

<a id="videotape"></a>

## [Video tapes](./videotape/)

<img src="videotape/docs/demo/tape.webp" width="420" alt="One line in a chat; the tape opens to show a length of silk that spins and settles into the picture, the shell modelled in Blender and the print laid on it; then it closes, finished">

A video tape for a film. The sleeve, the spine and the labels are laid out for that film alone, then assembled into a clear shell; how far it has been watched sets the size of the two reels. Home recordings work too, with handwritten labels.

![Two tapes](videotape/assets/examples.jpg)

<a id="jewelcase"></a>

## [CD cases](./jewelcase/)

<img src="jewelcase/docs/demo/case.webp" width="420" alt="One line in a chat; the case opens to show rain on a pond that settles into the cover, the case modelled in Blender and the cover laid in; then it closes and stands up">

A CD case for an album or a playlist. Click once and it stands up from its spine; click again and it turns over to the track list.

![Two cases](jewelcase/assets/examples.jpg)

## How to use

Give this line to your AI. Any that can read files and run commands will do:

```
Read the specimen folder in https://github.com/marikagura/akira-atelier and draw me an old key in that style
```

For thick oil paint, change `specimen` to `impasto`. A few lines from a diary, or just a subject, is enough.

For a small object, change it to `trinket` and name a thing, or paste some text. It needs [Blender](https://www.blender.org/), which is free.

For a tape, change it to `videotape` and name the film; for a CD case, `jewelcase` and paste the playlist. To print a photo you took, give it along. Neither needs Blender: the shell and the case are ready-made and come with the repository.

To keep them for good, put the folders in your tool's skills directory. Many tools read `~/.agents/skills/`:

```bash
git clone https://github.com/marikagura/akira-atelier
mkdir -p ~/.agents/skills
cp -r akira-atelier/{impasto,specimen,trinket,videotape,jewelcase} ~/.agents/skills/
```

In Claude Code there is also a one-liner: `/plugin install specimen --marketplace marikagura/akira-atelier`

Code [MIT](LICENSE), images and films [CC BY-NC 4.0](LICENSE-ART).
