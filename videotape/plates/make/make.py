#!/usr/bin/env python3
"""重渲一遍 plates/ 里的壳和纸。平常用不着：渲好的已经在上一层了。

    python3 make.py sea                  # 一种壳 → ../sea.webp。还有 clear ice mist rose amber amethyst wine
    python3 make.py paper                # 纸套和索引卡的光 → ../paper.webp
    python3 make.py sea wine --out /tmp  # 出到别处

要 Blender（在 5.2 上测过），和 numpy、Pillow。一种壳要渲十回，有显卡的机器五分钟上下，没有的就慢得多。
不同的机器算出来，几根螺丝柱里的折光会有一点不一样，别处都一样。
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

import pack

HERE = os.path.dirname(os.path.abspath(__file__))
SHELLS = ("clear", "ice", "mist", "rose", "amber", "sea", "amethyst", "wine")


def find_blender():
    """先看 PATH，再看各个系统平常装的位置；装了几版就挑最新的。都没有回 None。"""
    hit = shutil.which("blender")
    if hit:
        return hit
    if sys.platform == "darwin":
        places = ["/Applications/Blender*.app/Contents/MacOS/Blender", "~/Applications/Blender*.app/Contents/MacOS/Blender"]
    elif os.name == "nt":
        places = [os.path.join(os.environ.get(k) or r"C:\Program Files", "Blender Foundation", "Blender*", "blender.exe")
                  for k in ("ProgramFiles", "ProgramW6432")]
    else:
        places = ["/snap/bin/blender", "/opt/blender*/blender", "~/blender*/blender"]
    found = [p for place in places for p in glob.glob(os.path.expanduser(place))]
    return max(found, key=lambda p: [int(n) for n in re.findall(r"\d+", p)], default=None)


def render(blender, how, what, shell, progress, out):
    print(f"  {what} {how} {progress}", flush=True)
    for _ in range(2):                   # 显卡偶尔会被别的程序撞断，断了重来一次
        r = subprocess.run([blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "scene.py"), "--",
                            how, what, shell, str(progress), out], capture_output=True, text=True)
        if not r.returncode:
            return
    raise SystemExit("Blender 没渲出来：\n" + "\n".join((r.stdout + r.stderr).splitlines()[-20:]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", nargs="+", choices=[*SHELLS, "paper"], metavar="名字")
    p.add_argument("--out", default=os.path.dirname(HERE), help="出到哪个夹子（缺省就是 plates/）")
    p.add_argument("--blender", help="Blender 在哪，不给就自己找")
    a = p.parse_args()
    blender = a.blender or find_blender()
    if not blender:
        raise SystemExit("没找到 Blender。装一个（https://www.blender.org/ ，免费），装在别处的用 --blender 指一下。")
    os.makedirs(a.out, exist_ok=True)

    for name in a.what:
        print(name, flush=True)
        path = os.path.join(a.out, name + ".webp")
        with tempfile.TemporaryDirectory() as tmp:
            at = lambda n: os.path.join(tmp, n)
            if name == "paper":
                for part in ("sleeve", "sleeve-spine", "card"):
                    render(blender, "parts", part, "clear", 0, at(part))
                pack.paper(tmp, path)
            else:
                render(blender, "parts", "tape", name, 0, at("start"))              # 带子全在左边
                render(blender, "parts", "tape", name, 10, at("end"))               # 带子全在右边
                render(blender, "parts", "tape-spine", name, 5, at("spine"))
                render(blender, "layers", "tape", name, 10 if name == "ice" else 5, at("clear.npz"))
                render(blender, "layers", "tape-spine", name, 5, at("clear-spine.npz"))
                pack.shell(tmp, path)
        print("→", path, flush=True)
