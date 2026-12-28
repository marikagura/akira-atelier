"""一匹绸子转起来，停成一个 S。

    python3 paint.py              # 在这个夹子里重画 silk.jpg，四五分钟
    python3 paint.py --out /tmp

silk.c 算布：一件蛇舞的袍子，十六万个点，领口钉在身上，两条边钉在两根棍子上，棍子抡起来，布跟着风走。
xray.c 从头顶上看下去，把布一小片一小片摊进像素里，叠得越厚越深。这里再照厚薄上色，像灯箱上的薄绸子。
要一个 C 编译器，和 numpy、Pillow。布是一步一步推出来的，换一种机器，褶子会有一点不一样。
"""
import argparse
import os
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))

# 这一匹：转多快、多重、多硬、袖口多宽
CLOTH = dict(nr=132, nt=1200, T=3.7, t0=2.7, fps=24, sub=60, R=1.42, Rs=.24, wand=.86, a0=0, a1=.1, h=.009, r0=.026,
             gather=.05, hr=0, br=.05, w=5.5, yaw=4.8, rho=.035, e0=.24, e1=.26, full=1.35, cbend=10, seed=21)
FRAME = 14
W, H, SCALE = 2200, 2760, 880            # 画布，和一米布几个像素

# 从领口到下摆五档颜色：右手那一幅、左手那一幅、前后两幅
RIGHT = ["#B5304A", "#E58A74", "#F2CE97", "#B4D9B2", "#6DBBA2"]
LEFT = ["#B5304A", "#E0594F", "#F0866A", "#F6B08A", "#FAD7B4"]
MIDDLE = ["#B5304A", "#E27A6C", "#F2B796", "#E9D9B4", "#CFE3C6"]
DEEPEST = np.array([2.15, 3.0, 2.85])    # 叠得再厚，也只深到这里


def to_light(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def to_screen(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055)


def dye(colours, strength=.5):
    """一层绸子吃掉多少红、绿、蓝。"""
    return [-np.log(np.clip(to_light([int(c[i:i + 2], 16) for i in (1, 3, 5)]), .004, 1)) * strength for c in colours]


def build(name, folder):
    cc = os.environ.get("CC") or next((c for c in ("cc", "clang", "gcc") if shutil.which(c)), None)
    if not cc:
        raise SystemExit("要一个 C 编译器：macOS 跑 xcode-select --install，Linux 装 gcc。")
    exe = os.path.join(folder, name)
    subprocess.run([cc, "-O3", "-ffast-math", "-o", exe, os.path.join(HERE, name + ".c"), "-lm"], check=True)
    return exe


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=HERE, help="出到哪个夹子")
    p.add_argument("--cloth", help="算好的布存在哪；已经有这个文件就直接用，改颜色的时候不用再算")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        cloth = a.cloth or os.path.join(tmp, "silk.bin")
        if not (a.cloth and os.path.exists(a.cloth)):
            print("算布，三四分钟……", flush=True)
            subprocess.run([build("silk", tmp), cloth] + [f"{k}={v}" for k, v in CLOTH.items()], check=True)
        sheet = os.path.join(tmp, "sheet.f32")
        subprocess.run([build("xray", tmp), cloth, str(FRAME), sheet, str(W), str(H), str(SCALE), "0", "0", "44", "22", "1", "0", "-", "0", ".11"], check=True)
        layers = np.fromfile(sheet, np.float32).reshape(H, W, 19)

    inks = dye(RIGHT) + dye(LEFT) + dye(MIDDLE)
    depth = sum(layers[..., i:i + 1] * inks[i] for i in range(15))
    depth = depth + layers[..., 18:19] * .35 * (inks[4] + inks[9] + inks[14]) / 3          # 下摆那一道边，折了两层
    light = np.exp(-DEEPEST * (1 - np.exp(-depth / DEEPEST)))
    im = Image.fromarray((to_screen(light) * 255 + .5).astype("uint8")).crop((251, 250, 2094, 2581))
    im.resize((1290, 1632), Image.LANCZOS).save(os.path.join(a.out, "silk.jpg"), quality=90, optimize=True)
    print("silk.jpg")
