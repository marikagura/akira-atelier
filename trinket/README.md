# 画小物件

用 Blender 把一样小东西做成「躺在纸上」的插图。白天夜里各一套，东西和影子分成两层透明 PNG，会发光的东西夜里真的亮着。还可以给它配一个点一下的动作。附一份 `SKILL.md`，让模型读一段文字、挑一样东西、替你把它画出来。

*Render a small object with Blender so that it looks like it is lying on paper: one set for day and one for night, the object and its shadow as separate transparent PNGs, with a soft halo for anything that glows. An object can also carry a short click action (a sweep of light, a change of colour, a few wisps of steam), packed into a sprite sheet with a small HTML player. A `SKILL.md` is included so that a coding agent can read a piece of text, pick one object from it, and build it for you. Everything is modelled and lit, with no image model and no picture underneath. Free for your own use. The docs are in Chinese.*

![灯塔、杯子、口红、一小管镭、油灯，白天和夜里](examples/overview.png)

图都是搭出模型、打上灯算出来的，没有用生图模型，也没垫图。

## 快速开始

需要 [Blender](https://www.blender.org/)（在 5.2 上测过），以及装了 `numpy`、`Pillow` 的 Python 3。Blender 照平常装好就找得到，装在别处的，用 `--blender 路径` 指一下。

```bash
python3 render.py lighthouse --paper -o out/lighthouse.png
python3 render.py lighthouse --night --layer split -o out/lighthouse-night
```

第一条出一张铺好纸色的图。第二条出两层，`-obj.png` 和 `-shadow.png`，留给前端自己叠。内置六样：`lighthouse`、`goblet`、`lipstick`、`vial`、`oil_lamp`、`eye_mask`。有显卡加 `--device GPU`。

## 画一样新的

写一个物件文件，放在哪儿都行，`render.py` 直接吃路径。一个能跑的最小例子，存成 `bead.py`：

```python
"""一颗酒红的珠子，搁在车出来的小座上。"""
from stage import ball, lacq, plain, turn

DEFAULTS = {"size": .44, "look": 14, "turn": -8}


def build(own, night):
    metal = plain("metal", (1., .735, .385) if night else (.955, .935, .905), rough=.13, metal=1)
    wine = lacq("wine", (.21, .014, .036) if night else (.165, .010, .028))
    own(turn([(0, -1.2), (.85, -1.2), (.85, -1.2), (.90, -1.08), (.55, -.92), (.22, -.62), (.20, -.30),
              (.36, -.12), (.42, -.02), (0, -.02)], metal, "stand"))
    own(ball(.62, (0, 0, .55), wine))
    return {}
```

```bash
python3 render.py bead.py --paper -o bead.png
```

怎么挑、怎么搭、料子和灯、踩过的坑，见 [`SKILL.md`](SKILL.md)。

## 点一下，它做一回自己会做的事

杯子被一盏灯从背后照过去，换一回颜色；口红旋下去，停一下，再旋上来；一小管镭在暗下来的屋里亮起来。灯塔扫一道光、油灯点着晃两下又灭、眼罩冒热气，也都带了。在原处做，一到两秒半，做完跟没动过一样。下面三张左边白天、右边夜里。

![灯从杯子背后走过去，白天绿的红一下，夜里红的绿一下](examples/act/goblet-act.webp)

![口红旋下去，停一下，再旋上来](examples/act/lipstick-act.webp)

![一小管镭：白天屋里暗下来它亮，夜里先暗下去再亮上来](examples/act/vial-act.webp)

```bash
python3 render.py lighthouse --act -o out/lighthouse
```

出来的是底子、放着各格小块的大图、影子、一份写着节拍的 json、一段循环预览，还有一个 `play.html`，双击打开、点一下就放。内置六样的成品在 [`examples/act/`](examples/act/)，打开那里的 `play.html` 就能点。做动作要多装 `scipy`。怎么挑动作、怎么写，见 `SKILL.md` 的「给它配一下动作」。

## 给 AI 用

把这个文件夹给你的 AI，让它先读 `SKILL.md`，再说「给这段话配一件小东西」，或者只报一样东西的名字，「画只怀表」。能读文件、能跑命令的都行，机器上要有 Blender。

想让它一直会，放进它的 skills 目录，很多工具认 `~/.agents/skills/`：

```bash
mkdir -p ~/.agents/skills && cp -r . ~/.agents/skills/trinket
```

## 目录

```
├── SKILL.md      怎么挑、怎么搭、料子和灯、压扁、浮雕、发光、动作、踩过的坑
├── render.py     命令行入口
├── scene.py      压扁贴纸、两套灯、反光板、分层、机位
├── stage.py      料子、形状、灯、相机
├── relief.py     杯身浮雕的高低图
├── glow.py       后期：光晕、影子、叠层
├── motion.py     动作里用的：缓动、调灯、挪部件
├── act.py        动作：只渲动了的那一块，拆开、打包、出预览
├── steam.py      热气
├── player.html   点一下放一遍的网页
├── objects/      六个内置例子
└── examples/     它们的两层成图和总览；act/ 是动作的成品
```

## 许可证

代码 [MIT](LICENSE)，图 [CC BY-NC 4.0](../LICENSE-ART)。自用随意。
