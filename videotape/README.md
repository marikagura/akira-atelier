# videotape · 录像带

> English: [README.en.md](./README.en.md)

**给一部片做一卷录像带：排五块纸，合进透明的壳里。**

纸套正面和脊、带子上的两张标签、盒里的索引卡，一套设计写在一个网页里，单位直接用毫米。壳、带卷、光和影子是渲好的，跑一条命令合上去，四五秒出一套。看到哪，两个带盘就多大。

<img src="docs/demo/tape.webp" width="420" alt="聊天里说一句，点开那卷带子：一匹绸子转起来，停成一张画；壳在 Blender 里搭好，画印上去；收起来就是一卷">

动图演的是它怎么来的：壳在 Blender 里搭好、渲好，随仓带着。你用的时候不用装 Blender，出来的是下面这样的图。

![两套例子](assets/examples.jpg)

这两套里的画都是 Claude 用代码画的：上面那匹绸子是布料模拟算出来的，烟花也是一点一点算的，没有用生图模型，也没垫图。画它们的程序就在例子里，叫 `paint.py`。

## 给 AI 用

把这句话给你的 AI，能读文件、能跑命令的都行：

```
读 https://github.com/marikagura/akira-atelier 里的 videotape，给《月球旅行记》做一卷录像带
```

自己录的也行，手写标签那种：

```
读 https://github.com/marikagura/akira-atelier 里的 videotape，我周末带狗去海边录的，画盘带子
```

想让它一直会，把这个文件夹放进它的 skills 目录，很多工具认 `~/.agents/skills/`。Claude Code 也可以一行装：`/plugin install videotape --marketplace marikagura/akira-atelier`

## 想印自己的图

自己拍的照片、自己画的画，一起交给你的 AI：

```
读 https://github.com/marikagura/akira-atelier 里的 videotape，我周末带狗去海边录的，画盘带子，照片用 ~/Desktop/dog.jpg
```

想管得细一点，再说三样，哪样都可以不说：留照片的哪一块；壳用什么颜色；脊上写什么。竖的图最合适，短边一千像素以上。

## 自己动手

要 Node 22 以上，和一个 Chrome、Chromium 或 Edge，没有别的依赖（在 Node 25、macOS 上测过）。

```bash
git clone https://github.com/marikagura/akira-atelier && cd akira-atelier/videotape
node scripts/make.mjs examples/danse-serpentine/design.html
```

`out/danse-serpentine/` 里会有：

| | |
|---|---|
| `sheet.png` | 全套摆在一起 |
| `small.png` | 缩到手机聊天里那么大，浅底深底各一份 |
| `sleeve` `sleeve-spine` `tape` `tape-spine` `card` | 单件，透明底；带子另有 `-dark`，放在深色底上用 |
| `open.html` | 点一下从脊滚开，再点一下收回去，样式可以搬进自己的网页 |

新做一套，复制 `examples/` 里的一个夹子来改：五个 `<section>`，尺寸已经定好，里面用毫米摆。`--on 壁纸.jpg` 换掉摆放的底，`--ppm 12` 出更大的单件。

## 壳色

现成八种，`data-shell` 里写名字；也可以写任意一个 `#rrggbb`，像最下面那排。`data-seen` 是看到哪，0 到 1。

![壳色](assets/shells.jpg)

## 目录

| | |
|---|---|
| `SKILL.md` | 接一句话怎么定、图怎么放、排法、字、看图时对着改的表 |
| `examples/` | 两套设计：一样东西画到底的，自己录的 |
| `scripts/` | `make.mjs` 出一套，`cut.mjs` 量颜色、裁图、抠字，`shells.mjs` 出壳色表 |
| `lib/` | 纸的尺寸、合成、开浏览器 |
| `plates/` | 渲好的壳和光，九张图，两兆；`make/` 是搭它们、渲它们的 Blender 脚本，平常用不着 |

## 许可

代码 [MIT](LICENSE)，图和片子 [CC BY-NC 4.0](../LICENSE-ART)。你用它做出来的东西归你。自用随意。
