#!/bin/bash
# 试看：渲一张 K=1，把整张、放进页面的样子、点名的几块放大，拼成一张来看。
#   oleum/prova.sh 程序.py [正文.txt] [x0,y0,x1,y1 …]
# 几块放大写整张画布的坐标（左,上,右,下）。出 out/看-<程序名>.jpg。用仓里的 .venv，没有就用系统的；换一个：PYTHON=… oleum/prova.sh …
set -e; U=$1; shift; TX=""; [ -f "$1" ] && { TX=$1; shift; }
O="$(cd "$(dirname "$0")" && pwd)"; V="$O/../.venv/bin/python3"; [ -x "$V" ] || V=python3; P=${PYTHON:-$V}; N=$(basename "$U" .py); mkdir -p out
nice "$P" -I "$U" "out/$N" 1 > "out/$N.log" 2>&1 || { tail -9 "out/$N.log" | cut -c1-400; exit 1; }
tail -1 "out/$N.log"; [ -n "$TX" ] && "$P" -I "$O/cum_textu.py" "out/$N.png" "$TX" "out/$N-页.jpg"
"$P" -I - "$O" "$N" "$TX" "$@" <<'PY'
import sys
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
from PIL import Image
from config import CANVAS_W, PAPER_DAY
n, tx, bx = sys.argv[2], sys.argv[3], sys.argv[4:]; a = Image.open(f"out/{n}.png").convert("RGBA"); k = a.width / CANVAS_W; bg = Image.new("RGB", a.size, PAPER_DAY); bg.paste(a, (0, 0), a); W = 1864
top = bg.resize((W, round(a.height * W / a.width)), Image.LANCZOS); P = []
if tx: t = Image.open(f"out/{n}-页.jpg").convert("RGB"); t = t.crop((0, 0, t.width // 2, min(t.height, 1000))); P.append(t.resize((932, round(t.height * 932 / t.width)), Image.LANCZOS))
for b in bx: q = bg.crop(tuple(round(float(v) * k) for v in b.split(","))); r = min(926 / q.width, 700 / q.height); P.append(q.resize((round(q.width * r), round(q.height * r)), Image.LANCZOS))
R = [P[i:i + 2] for i in range(0, len(P), 2)]; y = top.height + 8; o = Image.new("RGB", (W, y + sum(max(p.height for p in r) + 8 for r in R)), (255, 255, 255)); o.paste(top, (0, 0))
for r in R:
    x = 0
    for p in r: o.paste(p, (x, y)); x += p.width + 6
    y += max(p.height for p in r) + 8
o.save(f"out/看-{n}.jpg", quality=90); print(f"out/看-{n}.jpg", o.size)
PY
