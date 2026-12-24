#!/bin/bash
# 收稿：渲一张 K=1.6，透明底的原图、看稿、细看、程序收进一个夹，再放进页面里。
#   oleum/condere.sh 程序.py 出到哪个夹 [正文.txt] [名=x0,y0,x1,y1 …]
# 那个夹原来就有的，整夹挪到旁边（<夹>-前一版-日期时刻），不覆盖。用仓里的 .venv，没有就用系统的；换一个：PYTHON=… oleum/condere.sh …
set -e; U=$1; D=${2%/}; shift 2; TX=""; [ -f "$1" ] && { TX=$1; shift; }
O="$(cd "$(dirname "$0")" && pwd)"; V="$O/../.venv/bin/python3"; [ -x "$V" ] || V=python3; P=${PYTHON:-$V}; N=$(basename "$U" .py); mkdir -p out
nice "$P" -I "$U" "out/$N-终" 1.6 > "out/$N-终.log" 2>&1 || { tail -9 "out/$N-终.log" | cut -c1-400; exit 1; }
[ -e "$D" ] && mv "$D" "$D-前一版-$(date +%m%d-%H%M%S)"
mkdir -p "$D"; "$P" -I "$O/efferre.py" "out/$N-终" "$D" "$N" "$U" "$@"
[ -n "$TX" ] && "$P" -I "$O/cum_textu.py" "out/$N-终.png" "$TX" "$D/带着字.jpg"; echo "收在 $D"
