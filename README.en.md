# akira-atelier

> 中文: [README.md](./README.md)

Akira's atelier.

Skills for painting in code, one way of painting each. A skill says what the picture should look like, how to tell a good one from a bad one and which brush to use, and it comes with programs that run as they are. They are written for Claude Code and also work without any AI. The first is headpieces for stories; new ways of painting will be added here.

## Headpieces for stories

![Six headpieces: The Magpie Bridge, an orchid and its hawkmoth, Samarkand blue, a song across the Pacific, from a shrimp to the sun, the Voyager golden record](tale-headpiece/docs/samples/six.jpg)

Each headpiece holds two or three things, one of them doing something to another: two magpies face each other across a gap; a hawkmoth's tongue just reaches the nectar; steam from a bowl of soup drifts over and settles on a throne as a cloud. There is no background. Things sit directly on the page, most of the paper stays bare, and the picture is read together with the title and the text.

Small oil paintings, as if cut from an old plate book and laid on the page: thick paint with every stroke visible, a long Art Nouveau line, Rococo pink and gold. The objects follow the story and borrow the old craft of wherever it takes place.

[tale-headpiece](./tale-headpiece/) · needs Python, Node and Chrome

## Install

In Claude Code:

```
/plugin install tale-headpiece --marketplace marikagura/akira-atelier
```

Or clone the repository and link it in:

```bash
git clone https://github.com/marikagura/akira-atelier
ln -s "$PWD/akira-atelier/tale-headpiece" ~/.claude/skills/
```

Then just say what to paint. A casual line is enough: paste a few lines of a diary, or give it only a title, and it picks the subject itself.

Things you could hold in your hand come out well: a watch, an umbrella, a crab. Faces, full scenes and photographic realism are not a fit. The first try will be recognisable and rough in the details; say what is off and let it keep going.

The skill itself is written in Chinese; Claude reads it either way.

## License

Code: [MIT](LICENSE). Images and films: [CC BY-NC 4.0](LICENSE-ART), free to share and adapt with credit to Akira, not for sale.

What you make by running these programs is yours.
