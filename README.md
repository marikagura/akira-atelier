# akira-atelier

> English: [README.en.md](./README.en.md)

用代码画画的 skill，一套一种画法。给你的 AI 读一遍，它就会画。

本仓的例子都是 Claude 画的，没有用生图模型，也没垫图。

## [故事版头](./tale-headpiece/)

![故事书翻到一页，版头一笔一笔画出来](tale-headpiece/docs/demo/storybook.webp)

旧图册插图那样的小油画。厚油彩，一笔看得见一笔；新艺术的长弯线，洛可可的粉和金。故事在哪儿，就用哪儿的老手艺。

![六张版头](tale-headpiece/docs/samples/six.jpg)

<a id="specimen"></a>

## [标本图鉴](./specimen/)

<img src="specimen/docs/demo/six.webp" width="420" alt="一柜标本，点开一瓶，当场画出来">

旧博物图版的画法。先勾轮廓，铺一层淡彩，再一刀一刀顺着形刻线。

![十件例子](specimen/assets/examples.png)

## 怎么用

把这句话给你的 AI，能读文件、能跑命令的都行：

```
读 https://github.com/marikagura/akira-atelier 里的 specimen，照它的画法给我画一把旧钥匙
```

要画故事版头，把 `specimen` 换成 `tale-headpiece`。贴几行日记，或者只给一个题目，都行。

想让它一直会，把文件夹放进它的 skills 目录，很多工具认 `~/.agents/skills/`：

```bash
git clone https://github.com/marikagura/akira-atelier
mkdir -p ~/.agents/skills
cp -r akira-atelier/tale-headpiece akira-atelier/specimen ~/.agents/skills/
```

Claude Code 也可以一行装：`/plugin install specimen --marketplace marikagura/akira-atelier`

代码 [MIT](LICENSE)，图和片子 [CC BY-NC 4.0](LICENSE-ART)。
