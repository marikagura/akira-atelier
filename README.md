# akira-atelier

> English: [README.en.md](./README.en.md)

用代码画画的 skill，一套一种画法。给你的 AI 读一遍，它就会画。

本仓的例子都是 Claude 画的，没有用生图模型，也没垫图。自用随意。

[厚油彩](#impasto) · [标本图鉴](#specimen) · [画小物件](#trinket) · [录像带](#videotape) · [CD 盒](#jewelcase)

<a id="impasto"></a>

## [厚油彩](./impasto/)

![故事书翻到一页，版头一笔一笔画出来](impasto/docs/demo/storybook.webp)

故事书的版头就是用它画的。旧图册插图那样的小油画，颜料堆得厚，一笔看得见一笔；新艺术的长弯线，洛可可的粉和金。故事在哪儿，就用哪儿的老手艺。

![六张版头](impasto/docs/samples/six.jpg)

<a id="specimen"></a>

## [标本图鉴](./specimen/)

<img src="specimen/docs/demo/six.webp" width="420" alt="一柜标本，点开一瓶，当场画出来">

旧博物图版的画法。先勾轮廓，铺一层淡彩，再一刀一刀顺着形刻线。

![十件例子](specimen/assets/examples.png)

<a id="trinket"></a>

## [画小物件](./trinket/)

![灯从杯子背后走过去，绿的变红，红的变绿](trinket/examples/act/goblet-act.webp)

给一段文字，或者只给一样东西的名字，做成躺在纸上的小摆件。金属、珐琅、玻璃，有厚度，有影子，点一下还会动。

![灯塔、杯子、口红、一小管镭、油灯，白天和夜里](trinket/examples/overview.png)

<a id="videotape"></a>

## [录像带](./videotape/)

<img src="videotape/docs/demo/tape.webp" width="420" alt="聊天里说一句，点开那卷带子：一匹绸子转起来，停成一张画；壳在 Blender 里搭好，画印上去；收起来就是一卷">

给一部片做一卷录像带。纸套、脊、标签都照这部片自己排，合进透明的壳里；看到哪，两个带盘就多大。自己录的也行，标签用手写的字。

![两卷例子](videotape/assets/examples.jpg)

<a id="jewelcase"></a>

## [CD 盒](./jewelcase/)

<img src="jewelcase/docs/demo/case.webp" width="420" alt="聊天里说一句，点开那只盒子：一池水下起雨，停成封面；盒子在 Blender 里搭好，封面印上去；收起来，再立起来">

给一张专辑、一个歌单做一只 CD 盒。点一下从脊上立起来，再点翻到背面看曲目。

![两只例子](jewelcase/assets/examples.jpg)

## 怎么用

把这句话给你的 AI，能读文件、能跑命令的都行：

```
读 https://github.com/marikagura/akira-atelier 里的 specimen，照它的画法给我画一把旧钥匙
```

要画厚油彩的，把 `specimen` 换成 `impasto`。贴几行日记，或者只给一个题目，都行。

做小物件换成 `trinket`，说一样东西，或者贴一段文字。要先装 [Blender](https://www.blender.org/)，免费的。

做录像带换成 `videotape`，说片名；做 CD 盒换成 `jewelcase`，贴歌单；想印自己拍的照片，一起给它。这两套不用装 Blender，壳和盒子都已经做好放在仓里了。

想让它一直会，把文件夹放进它的 skills 目录，很多工具认 `~/.agents/skills/`：

```bash
git clone https://github.com/marikagura/akira-atelier
mkdir -p ~/.agents/skills
cp -r akira-atelier/{impasto,specimen,trinket,videotape,jewelcase} ~/.agents/skills/
```

Claude Code 也可以一行装：`/plugin install specimen --marketplace marikagura/akira-atelier`

代码 [MIT](LICENSE)，图和片子 [CC BY-NC 4.0](LICENSE-ART)。
