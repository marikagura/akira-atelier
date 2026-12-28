#!/usr/bin/env python3
"""渲一样小物件：给一个内置例子的名字，或者任意位置的物件文件，渲白天或夜里的一张透明 PNG。

    python3 render.py lighthouse -o out/lighthouse-day.png
    python3 render.py lighthouse --night -o out/lighthouse-night.png
    python3 render.py goblet --night --preview -o /tmp/look.png            # 小图快看构图
    python3 render.py ~/my-things/bell.py --paper -o bell.png              # 自己写的物件文件，放哪儿都行
    python3 render.py oil_lamp --night --layer split -o out/oil_lamp-night  # 东西和影子各一张
        → out/oil_lamp-night-obj.png（1338×720）、out/oil_lamp-night-shadow.png（669×360）
    python3 render.py lighthouse --act -o out/lighthouse    # 点一下它做一回的动作，白天夜里都出
        → out/lighthouse-{day,night}.json 和几张 webp、out/lighthouse-act.webp、out/play.html

本机需要：
  - Blender（5.x 上测过）。先看 PATH，再看平常的安装位置；装在别处就用 --blender 指一下。
  - 跑 render.py 的这个 Python 装了 numpy 和 Pillow（光晕、影子两步后期要用）；做动作还要 scipy。

默认用 CPU；有能用的显卡就加 --device GPU，快很多。
"""
import argparse
import glob as files
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glow  # noqa: E402

OBJECTS_DIR = os.path.join(HERE, "objects")


def list_objects():
    return sorted(f[:-3] for f in os.listdir(OBJECTS_DIR) if f.endswith(".py") and not f.startswith("_"))


def resolve_object(what):
    """内置例子的名字，或者任意 .py 文件的路径；回它的绝对路径，没有这个文件回 None。"""
    path = what if what.endswith(".py") else os.path.join(OBJECTS_DIR, what + ".py")
    path = os.path.abspath(os.path.expanduser(path))
    return path if os.path.isfile(path) else None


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
    found = [p for place in places for p in files.glob(os.path.expanduser(place))]
    return max(found, key=lambda p: [int(n) for n in re.findall(r"\d+", p)], default=None)


def blender_run(what, night, layer, out_path, width, height, samples, device, blender, extra_set):
    """起一个 Blender 跑 scene.py，回它打出来的字。"""
    blender = blender or find_blender()
    if not blender:
        raise SystemExit("没找到 Blender。装一个（https://www.blender.org/ ，免费），装在别处的用 --blender 指一下。")
    args = [
        blender, "-b", "--factory-startup", "--python-exit-code", "1",
        "--python-expr", f"import sys; sys.path.insert(0, {HERE!r})",
        "--python", os.path.join(HERE, "scene.py"), "--",
        os.path.abspath(out_path), str(width), str(height), str(samples), device,
        f"what={what}", f"night={1 if night else 0}", f"layer={layer}",
        *extra_set,
    ]
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-25:])
        raise RuntimeError(f"blender 没渲出来（exit {proc.returncode}）：\n{tail}")
    return proc.stdout


def read_halo(log):
    """scene.py 打出来的那一行 HALO：回 (光晕, 摆法)，不会亮的东西回 (None, None)。"""
    for line in log.splitlines():
        if line.startswith("HALO "):
            v = [float(x) for x in line.split()[1:]]
            return ((v[0], v[1]), v[2], (v[3], v[4], v[5]), v[6]), tuple(v[7:12])
    return None, None


def render_one(what, night, layer, out_path, width, height, samples, device, blender, extra_set, keep_raw=None):
    """渲一层并做完后期。keep_raw：加光晕以前的那一张另存一份。回 Blender 打出来的字。"""
    log = blender_run(what, night, layer, out_path, width, height, samples, device, blender, extra_set)
    if layer == "shadow":
        glow.shadow_layer(out_path)
        return log
    if keep_raw:
        shutil.copy(out_path, keep_raw)
    glow.object_layer(out_path, *read_halo(log))
    return log


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", help=f"内置例子的名字（{', '.join(list_objects())}），或者一个物件文件的路径（.py）")
    p.add_argument("--night", action="store_true", help="夜里那一套灯和配色（缺省白天）")
    p.add_argument("--layer", default="both", choices=["both", "obj", "shadow", "split"],
                   help="both=两层分别渲好再叠成一张（缺省）；obj=只要东西；shadow=只要投影；split=两层各出一张")
    p.add_argument("--paper", action="store_true", help="铺上纸色看效果（split 时另出一张 -paper.png）")
    p.add_argument("--act", action="store_true",
                   help="渲它的动作（物件文件里要有 action()）。白天夜里都出，加 --night 只出夜里；-o 当前缀用")
    p.add_argument("-o", "--out", required=True, help="输出路径（.png）；--layer split、--act 时当前缀用")
    p.add_argument("--preview", action="store_true", help="小图低采样，先看构图")
    p.add_argument("--width", type=int, help="东西那一层的宽（缺省 1338；影子层是它的一半）")
    p.add_argument("--height", type=int, help="东西那一层的高（缺省 720）")
    p.add_argument("--samples", type=int, help="采样数（缺省东西 80、影子 64）")
    p.add_argument("--device", default="CPU", choices=["CPU", "GPU"])
    p.add_argument("--blender", help="blender 可执行文件的路径，不给就自己找")
    p.add_argument("--set", action="append", default=[], metavar="名字=值",
                   help="透传给 scene.py，比如 --set turn=20 --set size=.6，覆盖物件自己的摆法")
    args = p.parse_args()
    what = resolve_object(args.what)
    if not what:
        p.error(f"没有这样东西：{args.what}。内置的有 {', '.join(list_objects())}；自己的物件给 .py 文件路径。")

    width, height = args.width or (669 if args.preview else 1338), args.height or (360 if args.preview else 720)

    def size_for(layer):
        if layer == "shadow":
            return width // 2, height // 2, args.samples or (24 if args.preview else 64)
        return width, height, args.samples or (24 if args.preview else 80)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    if args.act:
        import act
        prefix = os.path.abspath(args.out)
        for suffix in (".png", ".webp", ".json"):
            prefix = prefix[:-len(suffix)] if prefix.lower().endswith(suffix) else prefix
        samples = {name: args.samples or (24 if args.preview else full)
                   for name, full in (("still", 80), ("shadow", 64), ("frames", 64), ("shade", 48))}
        act.make(what, prefix, [True] if args.night else [False, True], (width, height), samples,
                 (args.device, args.blender, args.set))
        return

    def render(layer, out_path):
        render_one(what, args.night, layer, out_path, *size_for(layer), args.device, args.blender, args.set)

    if args.layer == "both":
        with tempfile.TemporaryDirectory() as tmp:
            obj, shadow = os.path.join(tmp, "obj.png"), os.path.join(tmp, "shadow.png")
            render("obj", obj)
            render("shadow", shadow)
            paper = glow.PAPER["night" if args.night else "day"] if args.paper else None
            glow.composite(obj, shadow, args.out, paper)
        print(f"写好了 {args.out}")
    elif args.layer == "split":
        base = args.out[:-4] if args.out.lower().endswith(".png") else args.out
        for layer in ("obj", "shadow"):
            render(layer, f"{base}-{layer}.png")
            print(f"写好了 {base}-{layer}.png")
        if args.paper:
            paper = glow.PAPER["night" if args.night else "day"]
            glow.composite(f"{base}-obj.png", f"{base}-shadow.png", f"{base}-paper.png", paper)
            print(f"写好了 {base}-paper.png")
    else:
        render(args.layer, args.out)
        print(f"写好了 {args.out}")


if __name__ == "__main__":
    main()
