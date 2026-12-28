---
name: jewelcase
description: 给一张专辑、一个歌单、一部片子做一只 CD 盒：封面、脊、背面的曲目，印好以后合进透明的塑料盒里。一个网页写设计，一条命令出图，还出一个能点开、能翻到背面、能收回去的网页。用户说「给这张专辑画个 CD 盒」「把我的歌单做成一张唱片」「给我一个 CD 封面和背面」时用它。CD jewel case, album cover and tray card mockup, playlist as a CD.
---

# CD 盒

一只盒子是三块纸：封面、脊、背面。纸由你画，写在一个 `design.html` 里，单位直接用毫米；塑料盒、合页、反光和影子是现成的，跑一条命令合上去。
要 Node 22 以上和一个 Chrome、Chromium 或 Edge，没有别的依赖。

动手前先看 `assets/examples.jpg`。例子教的是做法，画面每次都该不一样。

## 接一句随口的话

照下面定下来就做，不用反问一串。

- **给了自己的图**（拍的、画的）：就用那张。图够好就整张铺满，一个字不加。
- **给了别人的图**（专辑封面、照片、画）：看最底下「图是谁的」。
- **只说了专辑、曲子**：画它自己的一样东西，不画歌手的脸，也不去仿原来的封面。交的时候说一句画的是什么。
- **一个歌单**：先从歌名里找共同的一样东西（一种天气、一个钟点、一条路），拿它当封面；给这张盘起个名字；背面照原来的次序排，太长就挑十二首以内，说一声挑了哪些。没有歌手，脊上另一头就放一个短词：几首、哪一年、给谁的。
- **一部片子、一段日子**：当成原声唱片来做，背面的曲目换成几个画面、几段时间。
- **交什么**：先给 `sheet.png`，再说一声单件的图和 `open.html` 在哪。

## 先想两件事

1. **这张盘自己的一样东西。** 听着像什么光、什么水、什么房间，画那一样。《雨中花园》画下雨的池面，《夜曲》画夜里的海和一条月光。说得出为什么是它再动手。
2. **翻过去要有一下。** 正面和背面是同一样东西的两面，不要把封面调暗了再铺一遍：正面看远处的海，背面低头看脚边的水；正面是一朵花，背面是它的种子。

## 三块纸，加一小条

| `<section class>` | 是什么 | 毫米 | 最小的字 |
|---|---|---|---|
| `cover` | 封面 | 120 × 120 | 2.4 |
| `spine` | 脊，收着时看见的，横着读，盒顶在左 | 115 × 10 | 盘名 5，别的 2.5 |
| `back` | 背面 | 139.2 × 118.2 | 2.3 |
| `tray` | 正面最左边、合页底下透出来的那一条 | 14.8 × 114.2 | 不放字 |

`tray` 不写，就自动用脊的平均颜色，多半够用。要写，就竖着取一截没有字、也没有主角的画面，颜色跟脊接得上：真的盒子里它们是同一张纸。
脊只有 10 毫米高，手机上更小：盘名加歌手，两样就够。

## 写 design.html

在自己的地方开一个目录，名字就用这张盘（出图的文件夹会叫这个名字）。从 `examples/` 里挑一套来改：挑最不像这次的。挑最像的，出来就跟它一个样。骨架：

```html
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Nocturnes</title>
<style>
  section { background: #0e1626; color: #eef0f2; font-family: Optima, Candara, sans-serif; }
  .cover .name { left: 12mm; top: 40mm; font-size: 11mm; }
</style>
<body>
<section class="cover">
  <img class="fill" src="cover.jpg" alt="">
  <h1 class="name">Nocturnes</h1>
</section>
<section class="spine">…</section>
<section class="tray"><img class="fill" src="tray.jpg" alt=""></section>
<section class="back">…</section>
</body>
</html>
```

- 尺寸和基本样式由 `lib/page.css` 垫好。`section` 里的东西一律绝对定位，用 `left`、`top`、`width`，单位 `mm`；曲目用一个表格或者一个绝对定位的块，里头照常排。
- 现成的类：`fill` 铺满一面；`down` 字从上往下排；`nowrap` 不折行；`<i class="grain"></i>` 盖一层很淡的纸纹。
- 图放在同一个目录里，相对路径。印的时候每毫米 12 个点，封面图要 1440 像素见方。
- 想现场画，就放一块 canvas（svg 也行），像素按每毫米 12 个点开，样子还是用毫米；画完再放行：

  ```html
  <canvas class="fill" id="c" width="1440" height="1440"></canvas>
  <script>window.ready = (async () => { await document.fonts.ready; const g = c.getContext("2d"); g.scale(12, 12); /* 从这里起一个单位就是一毫米 */ })();</script>
  ```

## 出图

```bash
cd <你自己的目录>
node <skill 目录>/scripts/make.mjs nocturnes/design.html --out out
```

`<名字>` 是 `design.html` 所在那个目录的名字。`out/<名字>/` 里有：`sheet.png` 正面、背面、脊摆在一起；`small.png` 脊、正面、背面缩到聊天里那么大，浅底深底各一份；`front` `back` `spine` 单件，透明底，带 `-dark` 的放在深色底上用；几块纸印好的原样在 `prints/`；`open.html` 点一下从脊转成正面，再点翻到背面，再点收回去。
`--on 壁纸.jpg` 换掉摆放的底，`--ppm 12` 出更大的单件。

命令会报四种毛病，都要改掉：图没读到、图不够大、这台机器上没有那种字、字伸到纸外面。画在 canvas 里的字它查不到；画面压没压到字、行跟行撞没撞，也只有看图才知道。

`cut.mjs` 能量一张图的颜色、裁一块、把字抠成透明：

```bash
node <skill 目录>/scripts/cut.mjs 图.jpg                                            # 尺寸、四边、主要、最亮最暗的颜色
node <skill 目录>/scripts/cut.mjs 图.jpg --box x,y,宽,高 --width 1440 --out cover.jpg     # 裁一块方的
```

## 封面的排法

盘名放在哪，每张都可以换。

- 满版一张图，盘名落在最暗或最空的一角
- 盘名就在画里：写在水上、墙上、灯牌上，跟着那里的光和弯
- 大片留白，一样很小的东西
- 只有字，放到最大，裁出边去
- 几块平涂的颜色，图形
- 一条横带，上下全空

自己有现成的方图最省事；竖的裁方的时候，主角偏一边，空出来的那一边放字。

## 背面的排法

- 一首一行，左边曲名，右边一样短的东西：年份、调、时长、作曲的人，或者空着。拿不准的不写。
- 排在画面最安静的那一边；要压字，铺一层从那一边化开的深色，别盖一整块。
- 外文曲名底下可以跟一行很小的译名。
- 不用真的唱片公司标志、条形码、编号。

## 字

换字是换类：同一类里换个名字，看着还是一样。一张盘用两类就够：盘名一类，小字一类。

| 类 | macOS | Windows | 免费的 |
|---|---|---|---|
| 高对比衬线 | Didot、Bodoni 72 | Bodoni MT | Playfair Display |
| 老式衬线 | Cochin、Hoefler Text、Baskerville | Garamond、Baskerville Old Face | EB Garamond |
| 刻字、镂线 | Academy Engraved LET、Copperplate | Castellar、Copperplate Gothic | Cinzel |
| 几何无衬线 | Futura、Avenir Next | Century Gothic | Jost |
| 人文无衬线 | Optima、Gill Sans | Candara、Gill Sans MT | Cabin |
| 窄体 | DIN Condensed、Avenir Next Condensed | Bahnschrift Condensed | Oswald |
| 手写 | Snell Roundhand、Bradley Hand | Segoe Print、Ink Free | Caveat |
| 中文 | 宋体-简、苹方、楷体-简 | 宋体、微软雅黑、楷体 | 思源宋体、思源黑体、霞鹜文楷 |
| 中文手写 | HanziPen SC、Hannotate SC | 方正舒体、华文行楷 | 马善政、龙藏 |

每条 `font-family` 后面写两三个退路，换台机器也不会散架。

## 看图，改

先看 `sheet.png`，再看 `small.png`，至少改两轮。

| 看见的 | 改法 |
|---|---|
| 脊上的字读不出 | 加大到 6 毫米上下，换一种粗细均匀的字，底下换一截安静的画面 |
| 封面闷成一块 | 画面里要有一处最亮的；深的封面反光会自动收轻，别再自己压暗 |
| 背面跟正面一个样 | 换一个看它的角度，或者换一种画法 |
| 左边那一条颜色跳 | 把 `tray` 拿掉，让它跟着脊走 |
| 曲目挤 | 减字号之前先减内容，一行只留两样 |
| 图发虚 | 封面图要 1440 像素见方 |
| 像一张通用模板 | 回到「自己的一样东西」，把跟这张盘无关的装饰拿掉 |

## 图是谁的

自己拍的、自己画的，随便用。
别人的专辑封面、照片、画，照原样排上去，给对方自己留着；要公开的，另画一样这张盘自己的东西。
自己画的封面不要写成别人的作品。

## 往下看

- `examples/`：`jardins-sous-la-pluie` 盘名写在水里；`nocturnes` 正面背面两个角度看同一片海。两张画都是算出来的，程序是各自的 `paint.py`：水面怎么照见天，要画水从那里起手
- `lib/compose.js`：盒子、反光、亮边怎么合起来；要把它搬进自己的程序，从这里拿
