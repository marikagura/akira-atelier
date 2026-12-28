---
name: videotape
description: 给一部电影、一段自己录的画面做一卷录像带：纸套正面和脊、带子上的两张标签、盒里的索引卡，印好以后合进透明的塑料壳；看到哪，两个带盘就多大。一个网页写设计，一条命令出图，还出一个能点开、能收回去的网页。用户说「给这部片画一卷录像带」「用我拍的这张做盘带子」「我自己录的，画个标签」时用它。VHS tape, video sleeve, cassette label, home video mockup, retro movie packaging.
---

# 录像带

一卷带子是五块纸加一只壳。纸由你画，写在一个 `design.html` 里，单位直接用毫米；壳、带卷、光和影子是渲好的，跑一条命令合上去。
要 Node 22 以上和一个 Chrome、Chromium 或 Edge，没有别的依赖。

动手前先看 `assets/examples.jpg`（几套成品）和 `assets/shells.jpg`（壳色）。例子教的是做法，画面每次都该不一样。

## 接一句随口的话

照下面定下来就做，不用反问一串。

- **给了自己的图**（拍的、画的）：就用那张。下面「一张图怎么放」。
- **给了别人的图**（海报、剧照、画）：看最底下「图是谁的」。
- **只说了片名**：画这部片自己的一样东西，不画演员的脸，也不去仿它的海报。最有名的那个画面就是一张脸，画它旁边的东西：《月球旅行记》画那颗炮弹。交的时候说一句画的是什么。
- **自己录的**（旅行、烟花、猫、毕业典礼）：下面「自己录的」。给了照片就用照片；没给就画一样当时的东西，交的时候说清哪些样子是编的，发照片来可以换。
- **没说壳色、没说看到哪**：壳色跟着画面走，拿不准就用浅的 `clear` `ice` `mist`；`amber` 配红、橙、黄的画面，`wine` 最浓，整套纸都深才压得住。看到哪给 0.2 到 0.4，或者 0.6 到 0.8，两边带盘一大一小，像真看过。
- **交什么**：先给 `sheet.png`，再说一声单件的图和 `open.html` 在哪。

## 先想两件事

1. **这部片自己的一样东西。** 一样物件、一个画面、一种光，说得出为什么是它。五块纸都围着它：正面放大，脊上取一截，标签上换个方向，不贴一堆不相干的图标。《蛇舞》整部片就是一匹转起来的绸子，所以只画绸子。
2. **三个词的味道。** 字、颜色、留白都从这三个词里来。要是一次做好几卷，相邻的几卷换排法、换字的类、换底色、换壳色，站成一排像一架真的带子，不像一套模板。

## 五块纸

| `<section class>` | 是什么 | 毫米 | 最小的字 |
|---|---|---|---|
| `sleeve` | 纸套正面 | 107 × 190.5 | 2.2 |
| `sleeve-spine` | 纸套的脊，竖着站 | 28 × 190.5 | 2.5 |
| `label` | 带子面上的标签，打开时看见的 | 79 × 44 | 片名 5.5，别的 2 |
| `spine-label` | 带子脊上的标签，收着时看见的，横着读 | 146 × 19 | 片名 7，别的 2.5 |
| `card` | 盒里的索引卡 | 187 × 80.5 | 2.4 |

缺哪块就不出哪块。带子常常只有手机上那么大，所以 `spine-label` 上片名要一眼读得出，`label` 上最好只有画面和片名。

## 写 design.html

在自己的地方开一个目录，名字就用这部片（出图的文件夹会叫这个名字）。从 `examples/` 里挑一套来改：挑最不像这次的。挑最像的，出来就跟它一个样。骨架：

```html
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>A Trip to the Moon</title>
<style>
  .sleeve { background: #181212; color: #f7f3ea; }
  .sleeve .art  { left: 0; top: 21mm; width: 107mm; }
  .sleeve .name { left: 9mm; bottom: 12mm; font: italic 400 14mm/1 Didot, "Bodoni MT", serif; }
</style>
<body data-shell="ice" data-seen="0.35">
<section class="sleeve">
  <img class="art" src="shell.jpg" alt="">
  <h1 class="name">A Trip to the Moon</h1>
</section>
<section class="sleeve-spine">…</section>
<section class="label">…</section>
<section class="spine-label">…</section>
<section class="card">…</section>
</body>
</html>
```

- 尺寸和基本样式由 `lib/page.css` 垫好。`section` 里的东西一律绝对定位，用 `left`、`top`、`width`，单位 `mm`。
- 现成的类：`fill` 铺满一面；`down` 字从上往下排，西文躺倒、中文直立；`nowrap` 不折行；`<i class="grain"></i>` 盖一层很淡的纸纹。
- 图放在同一个目录里，相对路径。印的时候每毫米 12 个点，所以铺满正面的图要 1290 像素宽。
- 想现场画，就放一块 canvas（svg 也行），像素按每毫米 12 个点开，样子还是用毫米；画完再放行：

  ```html
  <canvas class="fill" id="c" width="1284" height="2286"></canvas>
  <script>window.ready = (async () => { await document.fonts.ready; const g = c.getContext("2d"); g.scale(12, 12); /* 从这里起一个单位就是一毫米 */ })();</script>
  ```

  几块纸要用同一幅，就画一次，别的几块用 `drawImage` 各取一截；取的那一截跟放的地方要一样的宽高比，不然会压扁。
- `data-shell`：`clear` `ice` `mist` `rose` `amber` `sea` `amethyst` `wine`，或者随便一个 `#rrggbb`。
- `data-seen`：0 是还没看，带子全在左边；1 是看完了，全在右边。

## 出图

```bash
cd <你自己的目录>
node <skill 目录>/scripts/make.mjs moon/design.html --out out
```

`<名字>` 是 `design.html` 所在那个目录的名字。`out/<名字>/` 里有：`sheet.png` 全套摆在一起；`small.png` 是带子收着、打开缩到聊天里那么大，浅底深底各一份；`tape` `tape-spine` `sleeve` `sleeve-spine` `card` 单件，透明底；五块纸印好的原样在 `prints/`；`open.html` 点一下从脊滚开，再点一下收回去。
`--on 壁纸.jpg` 换掉摆放的底，`--ppm 12` 出更大的单件。

命令会报四种毛病，都要改掉：图没读到、图不够大、这台机器上没有那种字、字伸到纸外面。画在 canvas 里的字它查不到；画面压没压到字、行跟行撞没撞，也只有看图才知道。

## 一张图怎么放

纸套是 107 × 190.5，比平常的照片瘦长，整张多半放不满。先量，再挑一种：

```bash
node <skill 目录>/scripts/cut.mjs 图.jpg                                         # 尺寸、四边、主要、最亮最暗的颜色
node <skill 目录>/scripts/cut.mjs 图.jpg --box x,y,宽,高 --width 1290 --out art.jpg     # 裁一块
node <skill 目录>/scripts/cut.mjs 字.jpg --box x,y,宽,高 --lift dark --out title.png     # 自己手写的字拍下来，抠成透明；深底浅字用 light
```

| 图的样子 | 放法 |
|---|---|
| 上沿、下沿是一整片颜色 | 整张按宽放，上下拿它自己的颜色接出去，接缝用遮罩化开几毫米，写法在表下面 |
| 主角站在中间，左右可以裁 | 铺满，左右裁掉，片名压在最空的那一头 |
| 横的 | 横着放一条，四边化进纸色，片名另起一行，别硬裁成竖的 |
| 画面很满 | 按宽放在上头，下面留一截纸写片名，纸色用 `cut.mjs` 报的「最亮」 |

接色的写法，两个颜色都用 `cut.mjs` 量：

```css
.sleeve      { background: linear-gradient(#1c1615 60%, #243879 60%); }   /* 上半接图的上沿，下半接下沿 */
.sleeve .art { left: 0; top: 21mm; width: 107mm; -webkit-mask: linear-gradient(transparent, #000 5mm); }
```

- 片名重新排，或者用对方自己手写的那几个字：抠下来，正面、脊、两张标签都用这一个。抠出来带着纸纹，加 `--cut 0.5`。
- 脊和标签不要把整张图缩小塞进去，各取一截最好认的：一个头、一双手、一样东西。
- 放大到原大看一遍四边：有没有露出扫描的白边、半截不相干的东西。

## 正面的排法

片名放在哪，每卷都可以换，别总顶在最上面。

- 满版的图，片名压在最暗或最空的一头
- 大片留白，一样东西，片名很小
- 图占上面六成，下面一截纸
- 一道窗：一种底色，正中开一个框，里头一帧
- 只有字：片名放到最大，裁出边去
- 两三块平涂的颜色，图形，不用照片
- 一条横带，其余全空

## 字

换字是换类：同一类里换个名字，看着还是一样。

| 类 | macOS | Windows | 免费的 |
|---|---|---|---|
| 高对比衬线 | Didot、Bodoni 72 | Bodoni MT | Playfair Display |
| 老式衬线 | Cochin、Hoefler Text、Baskerville | Garamond、Baskerville Old Face | EB Garamond |
| 几何无衬线 | Futura、Avenir Next | Century Gothic | Jost |
| 人文无衬线 | Optima、Gill Sans | Candara、Gill Sans MT | Cabin |
| 窄体 | DIN Condensed、Avenir Next Condensed | Bahnschrift Condensed | Oswald |
| 手写 | Bradley Hand、Snell Roundhand | Segoe Print、Ink Free | Caveat |
| 打字机、等宽 | American Typewriter、Menlo | Courier New、Consolas | Courier Prime |
| 中文 | 宋体-简、苹方、楷体-简 | 宋体、微软雅黑、楷体 | 思源宋体、思源黑体、霞鹜文楷 |
| 中文手写 | HanziPen SC、Hannotate SC | 方正舒体、华文行楷 | 马善政、龙藏 |

每条 `font-family` 后面写两三个退路，换台机器也不会散架。一卷用两类就够：片名一类，小字一类。

## 脊

- 跟着片子的语言走：外语片写外文片名，中文片写中文。
- 必须有的只有片名。年份、导演、编号都可以不放。
- 每卷自己排：头上一块颜色、只有片名居中、一样东西站在脚下、片名从头排到尾，都行。
- 西文顺时针躺倒，从上往下读；中文直立。

## 索引卡

电影的：片名、导演、年份、主演，再加一两句这部片讲什么。编号、片长、日子，拿不准的不写。
自己录的：一行一段，见下面。
说明的那几句跟着对方说的语言走，人名、片名照原文。

## 自己录的

- 纸套、标签像买空白带时附的那种：印得很少，几道颜色、几行格子、一个分钟数（60、120 都行）。不用真的牌子。
- 片名、日子、里头有什么，全用手写的字，歪一两度，几行大小不要一样齐。
- 几道颜色从画面里取。画面只放一张，正面大，标签上小。
- 索引卡一行写一段：第几段、是什么、几分钟。话写得像随手记的。不知道里头有什么，就写几样一定会有的，分钟数空着。
- `examples/fireworks` 是一种样子。照这几条来，排法自己另起，不用都是上图下字、三道颜色。

## 看图，改

先看 `sheet.png`，再看 `small.png`，至少改两轮。

| 看见的 | 改法 |
|---|---|
| 缩小以后片名读不出 | 加大，或者换一种粗细均匀的字；小字全拿掉 |
| 五块纸像五个人做的 | 收成同一套字、同三四个颜色、同一样东西 |
| 图接色的地方有一道印 | 用 `cut.mjs` 重新量那一边的颜色，遮罩放宽到 5 毫米 |
| 图发虚 | 原图不够大，换一截放得小的地方 |
| 标签上挤 | 只留画面和片名 |
| 壳比画面还抢眼 | 换浅一点的壳：`clear`、`mist`、`ice` |
| 深色的标签闷成一块 | 画面里留一处最亮的，片名放在它对面 |
| 像一张通用模板 | 回到「自己的一样东西」，把跟这部片无关的装饰拿掉 |

## 图是谁的

自己拍的、自己画的，随便用。
别人的海报、剧照、画，照原样排上去，给对方自己留着；要公开的，另画一样这部片自己的东西。
自己画的图不要写成别人的作品，也不要在上面放真的公司标志。

## 往下看

- `examples/`：`danse-serpentine` 一样东西画到底；`fireworks` 自己录的。两张画都是算出来的，程序是各自的 `paint.py`：布怎么转、火星怎么撒，要画这一类东西从那里起手
- `lib/compose.js`：带卷、标签、光怎么合起来；要把它搬进自己的程序，从这里拿
