# jewelcase · CD 盒

> English: [README.en.md](./README.en.md)

**给一张专辑、一个歌单做一只 CD 盒：封面、脊、背面，合进透明的塑料盒里。**

三块纸写在一个网页里，单位直接用毫米。盒子、合页、反光和亮边是现成的，跑一条命令合上去，四秒出一只。

<img src="docs/demo/case.webp" width="420" alt="聊天里说一句，点开那只盒子：一池水下起雨，停成封面；盒子在 Blender 里搭好，封面印上去；收起来，再立起来">

动图演的是它怎么来的：盒子在 Blender 里搭好、渲好，随仓带着。你用的时候不用装 Blender，出来的是下面这样的图。

![两只例子](assets/examples.jpg)

这两只里的画都是 Claude 用代码画的：雨中的池面、夜里的海，都是按水面怎么照见天空逐点算出来的，没有用生图模型，也没垫图。画它们的程序就在例子里，叫 `paint.py`。

## 给 AI 用

把这句话给你的 AI，能读文件、能跑命令的都行：

```
读 https://github.com/marikagura/akira-atelier 里的 jewelcase，给我这个歌单画个 CD 盒：Moon River、Autumn Leaves、La Mer、Misty
```

想印自己拍的照片、自己画的画，一起给它：

```
读 https://github.com/marikagura/akira-atelier 里的 jewelcase，给我这个歌单做一个 CD 盒，封面用我拍的 ~/Desktop/sea.jpg，背面写这五首：……
```

图要方的，一千四百像素见方最好；竖的也行，说一声留哪一块。

想让它一直会，把这个文件夹放进它的 skills 目录，很多工具认 `~/.agents/skills/`。Claude Code 也可以一行装：`/plugin install jewelcase --marketplace marikagura/akira-atelier`

## 自己动手

要 Node 22 以上，和一个 Chrome、Chromium 或 Edge，没有别的依赖（在 Node 25、macOS 上测过）。

```bash
git clone https://github.com/marikagura/akira-atelier && cd akira-atelier/jewelcase
node scripts/make.mjs examples/nocturnes/design.html
```

`out/nocturnes/` 里会有：

| | |
|---|---|
| `sheet.png` | 正面、背面、脊摆在一起 |
| `small.png` | 缩到手机聊天里那么大，浅底深底各一份 |
| `front` `back` `spine` `side` | 单件，透明底；带 `-dark` 的放在深色底上用 |
| `open.html` | 点一下从脊立起来，再点翻到背面，再点收回去，样式可以搬进自己的网页 |

新做一只，复制 `examples/` 里的一个夹子来改：`cover`、`spine`、`back` 三个 `<section>`，尺寸已经定好，里面用毫米摆。`--on 壁纸.jpg` 换掉摆放的底，`--ppm 12` 出更大的单件。

## 目录

| | |
|---|---|
| `SKILL.md` | 接一句话怎么定、封面和背面的排法、字、看图时对着改的表 |
| `examples/` | 两只：盘名写在水里的，正面背面两个角度看同一片海的 |
| `scripts/` | `make.mjs` 出一只，`cut.mjs` 量颜色、裁图、抠字 |
| `lib/` | 纸的尺寸、合成、开浏览器 |
| `plates/` | 盒子的光，一张图；`make/` 是搭它、渲它的 Blender 脚本，平常用不着 |

## 许可

代码 [MIT](LICENSE)，图和片子 [CC BY-NC 4.0](../LICENSE-ART)。你用它做出来的东西归你。自用随意。
