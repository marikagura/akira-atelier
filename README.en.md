# akira-atelier

> 中文: [README.md](./README.md)

Skills for painting in code, one way of painting each. Let your AI read one, and it can paint that way.

All the samples here were painted by Claude, with no image model and no picture underneath.

## [Impasto](./impasto/)

![A storybook turns to a page and its headpiece is painted stroke by stroke](impasto/docs/demo/storybook.webp)

Made for the headpieces of a storybook. Small oil paintings, like the plates in an old picture book, with the paint laid on thick and every stroke showing; a long Art Nouveau line, Rococo pink and gold. Wherever the story takes place, it borrows the old craft of that place.

![Six headpieces](impasto/docs/samples/six.jpg)

<a id="specimen"></a>

## [Specimen plates](./specimen/)

<img src="specimen/docs/demo/six.webp" width="420" alt="A cabinet of specimens; one jar is picked and drawn on the spot">

The way of old natural-history plates. An outline first, a thin wash of colour, then line after engraved line that follows the form.

![Ten examples](specimen/assets/examples.png)

## How to use

Give this line to your AI. Any that can read files and run commands will do:

```
Read the specimen folder in https://github.com/marikagura/akira-atelier and draw me an old key in that style
```

For thick oil paint, change `specimen` to `impasto`. A few lines from a diary, or just a subject, is enough.

To keep them for good, put the folders in your tool's skills directory. Many tools read `~/.agents/skills/`:

```bash
git clone https://github.com/marikagura/akira-atelier
mkdir -p ~/.agents/skills
cp -r akira-atelier/impasto akira-atelier/specimen ~/.agents/skills/
```

In Claude Code there is also a one-liner: `/plugin install specimen --marketplace marikagura/akira-atelier`

Code [MIT](LICENSE), images and films [CC BY-NC 4.0](LICENSE-ART).
