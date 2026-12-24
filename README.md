# akira-atelier

> English: [README.en.md](./README.en.md)

Akira 的画室。

用代码画画的 skill，一套一种画法。要画成什么样、好坏怎么看、用什么笔，都写在里面，连着能直接跑的程序。给 Claude Code 用，也可以不带 AI 自己跑。头一套是故事版头，往后有新的画法，也放在这里。

## 故事版头

![六张版头：鹊桥、兰花和天蛾、撒马尔罕的蓝、一首歌过太平洋、从一只虾到太阳、旅行者号金唱片](tale-headpiece/docs/samples/six.jpg)

一张版头两三样东西，其中一样正对另一样做点什么：两只喜鹊隔着一处空，脸对着脸；天蛾的舌头刚好够到花蜜；一碗热汤的气绕过去，在王座上坐成一朵云。没有背景，东西直接落在书页上，纸露出大半，跟题目和正文放在一起看。

像从旧图册上剪下来的小件油画，贴在书页上。厚油彩，一笔看得见一笔，新艺术的长弯线，洛可可的粉和金。东西跟着故事走，故事在哪儿，就用哪儿的老手艺。

[tale-headpiece](./tale-headpiece/) · 要 Python、Node 和 Chrome

## 装

在 Claude Code 里：

```
/plugin install tale-headpiece --marketplace marikagura/akira-atelier
```

或者把仓库拉下来，连过去：

```bash
git clone https://github.com/marikagura/akira-atelier
ln -s "$PWD/akira-atelier/tale-headpiece" ~/.claude/skills/
```

然后直接说要画什么。随口一句就行：贴几行日记，或者只给一个题目，画什么它自己挑。

拿得在手上的东西画得好，一只表、一把伞、一只蟹。人脸、整幅的场景、照片那样的，不合适。头一次出来认得出，细处粗，说哪里不对，让它接着改。

## 许可

代码 [MIT](LICENSE)。图和片子 [CC BY-NC 4.0](LICENSE-ART)：可以转、可以改，要署名 Akira，不能拿去卖。

用这些程序自己画出来的，归画的人。
