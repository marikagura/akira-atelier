# impasto · 厚油彩

> English: [README.en.md](README.en.md)

**给故事画版头的一套画法，用代码画。**

一张版头两三样东西，其中一样正对另一样做点什么：两只喜鹊隔着一处空，脸对着脸；天蛾的舌头刚好够到花蜜；一碗热汤的气绕过去，在王座上坐成一朵云。没有背景，东西直接落在书页上，纸露出大半，跟题目和正文放在一起看。

[![故事书翻到一页，版头一笔一笔画出来](docs/demo/storybook.webp)](https://github.com/marikagura/akira-atelier/raw/main/impasto/docs/demo/storybook.mp4)

点图看整支（一分钟，无声）：书翻过五篇，每一篇的版头都在页上一笔一笔画出来。画面里落下的笔就是引擎交给油画笔的那几千笔；翻页和镜头是另做的，不在这个仓里。

## 风格

旧图册插图那样的小件油画，直接画在书页上。

底子是同一套：厚油彩，一笔看得见一笔，旧花鸟图谱和首饰图册的摆法，新艺术的长弯线，洛可可的粉和金。东西跟着故事走，故事在哪儿，就用哪儿的老手艺：撒马尔罕是帖木儿时代的星形釉砖，忽必烈汗是伊朗的水晶墨水瓶，鹊桥是中国花鸟画里的喜鹊和梅枝。每张还藏一处故事没有说破的事，鹊桥那张是绕着空处转的金星：两边都看得见它，谁也不用回头。

![六份示例](docs/samples/six.jpg)

每一笔都由程序算出：先搭形体、打光，再拆成几千到一万多笔，由一支油画笔依次落下。

## 能画什么

给一篇故事、几行日记，或者只有一个题目，都行，画什么由它自己挑。这里没有生图模型：画的人（通常是一个会写代码的 agent）先读懂文字，定下谁正在对谁做什么，查清东西真的长什么样，再写一段 Python 搭出形体。每张都是现写的，外形要改几轮。头一次拿到的，画的是什么认得出，细处会粗一些；说出哪里不对，让它接着改。

![《晚点》：蜗牛趴在怀表的分针上](docs/samples/title-only.jpg)

这一张，给的只有一句「画个版头，题目叫《晚点》」。画的是一个头一回见到这套东西的 agent，靠这个仓，加上网查了车票和蜗牛的样子，画了五稿：蜗牛趴在怀表的分针上，把它往回坠，表就慢了；链子那头拴着一张二十点整的车票，票号 0011，是慢掉的分钟数。

- **顺手**：花、鸟、虫、器物、首饰，外形清楚、有细处可看的。
- **费劲**：人和脸，画得最少，也最容易不像。块头大的东西单独一坨会闷，得拉长，或者旁边撒些轻的。
- **不合适**：有背景的整幅场景，照片那样的写实。
- **现成的部件**：长叶、缎带、蝴蝶结、钥匙、珠子、贝壳、莨苕叶、玫瑰、一只鹧鸪、孔雀毛。别的要自己搭。

## 快速开始

```bash
git clone https://github.com/marikagura/akira-atelier && cd akira-atelier/impasto
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd pen && npm install && cd ..

python3 -I examples/magpie_bridge.py out/magpie_bridge 1     # K=1 试看，几秒到十几秒
open out/magpie_bridge.jpg                                   # 透明底的画叠在纸色背景上
```

还需要一份 Chrome 或 Chromium（无头渲染用）。找不到的话用 `CHROME_BIN=/path/to/chrome` 指一个。

`K` 是渲染倍率：`1` 几秒钟出一张看构图，`1.6` 是二十来秒的成稿。`examples/` 里的脚本都能直接跑；想自己写，从 `first_leaf.py` 起手：三十来行，一片叶子一颗露水。

## 它怎么画

1. **摆几何。** `oleum/forma.py` 的 `Forma` 把一块块曲面铺进画布，按统一的光源打光上色——这是「体积」和「材质」的来源，不是笔触本身。
2. **化成笔触。** `oleum/ictus.py` 的 `pinge()` 把铺好的曲面切成几千条有位置、宽度、颜色、浓淡的笔触描述（一份 JSON）。
3. **真的画上去。** `pen/paint.mjs` 把这份 JSON 交给 `pen/brushes.js` 里一支手写的 canvas 油画笔（挤出的油彩、干笔的毛边、后期的浮雕光），在单开的无头 Chrome 里渲染成 PNG。
4. **收尾。** 化开笔丝的 Kuwahara 滤波（C 实现，`oleum/kuw.c`，没有编译器就退到纯 Python），叠一层底色，出透明底图和铺在纸色背景上的预览。

## 目录结构

```
oleum/            画的「引擎」：几何、材质、动物/器物部件、渲染调用（Python）
pen/              油画笔渲染器：canvas 笔刷 + 无头 Chrome 调度（Node）
examples/         十份完整、可独立运行的示例；`first_leaf.py` 是起手的最短一份，`size_demo_rose.py` 演示换尺寸
docs/samples/     示例的成稿，和三种画布尺寸的对照图
docs/demo/        首页那支演示
fonts/            可选：自己放 .ttf 字体（见下）
```

`oleum/` 里的模块名是拉丁词（`forma` 形、`ictus` 笔触、`penna` 笔/羽、`massa` 团块……），SKILL.md 里有对照说明。

## 尺寸与配置

所有可调的数字都在 `oleum/config.py` 一处：

| 变量 | 意思 |
|---|---|
| `CANVAS_W`, `CANVAS_H` | 画布像素尺寸，宽高比决定版头的外形 |
| `DISPLAY_HEIGHT` | 这张画最终会被放进页面里显示多高 |
| `BRUSH_SCALE`（自动算出） | 笔触粗细/长短的缩放系数：显示得越小，笔画得越粗，缩小看才还是「一笔一笔」而不是糊成一片 |
| `PAPER_DAY`, `PAPER_NIGHT` | 纸色（白天/夜里） |
| `DRAW_FRAME` | 放进页面模板时要不要画一圈细边框+四角小菱形 |
| `COUNT_FROM` | 页眉要不要数「第几夜」（NOX …）：写一个起算的日子就数，默认不写 |

`docs/samples/` 里是同一份引擎在三种画布下的真实渲染（用 `examples/size_demo_rose.py`，一朵居中的玫瑰，构图本身就是只改 `config.py` 几个数字、代码一行不用动）：

| 预设 | `CANVAS_W × CANVAS_H` | `DISPLAY_HEIGHT` | 文件 |
|---|---|---|---|
| 横幅（默认，原作者的用法：书页版头） | 2640 × 930 | 136 | `docs/samples/size-banner.jpg` |
| 16:9（比如网页横幅、视频片头） | 1600 × 900 | 260 | `docs/samples/size-16x9.jpg` |
| 正方（比如社交媒体头图） | 1400 × 1400 | 340 | `docs/samples/size-square.jpg` |

注意：`BRUSH_SCALE` 只作用于曲面上生成的笔触；用 `Manus` 另外落的细笔（羽毛、细线、字）按写在程序里的宽度画，不随它缩放。

`config.py` 调的是画布分辨率和笔触缩放，不是构图本身——`examples/` 里那些跨度很宽的横幅构图（两头鲸隔海对唱、一条信封到卫星的长卷）是按横幅的宽高比手工摆的，换一个差异很大的宽高比（比如横幅改正方）通常需要重新摆放东西，就像 `size_demo_rose.py` 那样为目标画框专门写一版构图，而不是指望同一份构图在任何形状下都好看。

## 跟文字放在一起看

`oleum/cum_textu.py` 把一张画放进「标题 + 首字 + 正文」的页面模板里，白天、夜里各出一版：

```bash
python3 -I oleum/cum_textu.py out/magpie_bridge.png examples/sample-text.txt out/magpie_bridge-page.jpg
```

正文格式见 `examples/sample-text.txt`。

### 字体

默认退到系统自带的衬线字体，版式不受影响。想要样张里那种花体效果，把对应的 `.ttf` 放进仓库根目录新建的 `fonts/` 文件夹（这个目录被 `.gitignore` 忽略，仓库本身不带字体文件，避免字体授权问题）：

| 文件名 | 用在哪里 |
|---|---|
| `CormorantGaramondLatin-Medium.ttf` | 日期行、小标题（拉丁大写字母） |
| `SiyinSong-GB.ttf` / `FlyFlowerSong-GB.ttf` / `KeBenSong-Ext.ttf` | 中文正文、首字（有一个能找到就行） |
| `MonsieurLaDoulaise-Regular.ttf` | 标题下的花体拉丁副题 |

## 示例

都在 `examples/`，讲的都是公开的事实或传说，可以直接跑、直接当模板改：

- `magpie_bridge.py` —— 鹊桥：喜鹊搭桥，织女牛郎隔河相会
- `night_bloom.py` —— 达尔文见过的长距兰花，和舌头一样长的天蛾
- `samarkand_blue.py` —— 中亚瓷砖上的钴蓝釉彩，和一枝穿火而过的卷草
- `song_across_pacific.py` —— 座头鲸的歌隔着太平洋传递
- `shrimp_to_sun.py` —— 鼓虾的气泡能有太阳表面那么热
- `voyager_golden_record.py` —— 旅行者号金唱片，和录在上面的人类生理信号
- `kubla_khan.py` —— 忽必烈汗：孔雀毛的笔插在水晶墨水瓶里，第三圈墨没合上
- `cloud_on_the_throne.py` —— 有云：一碗烫汤的热气，在王座上坐成一朵云
- `panettone.py` —— 帕内托内：出炉以后头朝下吊一整夜的圣诞面包
- `running_late.py` —— 晚点：蜗牛趴在怀表的分针上，就是上面那张

## 给 agent 用

`SKILL.md` 是写给能调用技能文件的 agent 看的：讲判断标准（什么样的构图算「对」）、动笔前的功课、给人看的节奏。独立跑脚本不需要读它。

## 依赖

- Python 3.10+：`numpy`、`scipy`、`Pillow`、`matplotlib`（见 `requirements.txt`）
- Node 18+：`sharp`（见 `pen/package.json`）
- 一份 Chrome / Chromium（无头渲染；`CHROME_BIN` 环境变量可指定路径）
- C 编译器（可选）：`oleum/kuw.c` 加速一步滤波，没有编译器自动退到纯 Python

## 许可证

代码 [MIT](LICENSE)，图和片子 [CC BY-NC 4.0](LICENSE-ART)。自用随意。
