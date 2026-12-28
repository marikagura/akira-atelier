"""一张版头放进它自己那一页：题目、首字、正文都是传进来的，照同一套版式排，白天夜里各一页。

    python3 -I cum_textu.py 图.png 正文.txt 出.jpg
    python3 -I cum_textu.py 图.png 正文.txt 出.jpg --n 7 --title "题目——副题" --told 2026-01-02      # 正文里没带篇号题目的

标题底下有花体拉丁副题的，加 --latin "Draco et Gorgo"。
正文.txt 格式见 examples/sample-text.txt：头一行「篇号 · 题目 · 日期」，一行 ----- 以后是正文。篇号（VII、7、七都行）和日期可以不写，不写页面上就不出；只有题目、或者只有正文，也行。
顺手量一量：东西占框里几成，最厚的一团占框高几成。

字体：想要跟样张一样的衬线/花体字，把对应的 .ttf 放进仓库根目录的 fonts/ 文件夹（见 README「字体」一节）；
不放的话，自动退到系统自带的衬线字体，版式不受影响。
纸色、要不要画边框见 config.py 的 PAPER_DAY / PAPER_NIGHT / DRAW_FRAME。
"""
import argparse
import html
import os
import re
import subprocess
import sys
import tempfile
from datetime import date
from urllib.parse import quote

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from config import COUNT_FROM, DRAW_FRAME  # noqa: E402

FONTS_DIR = os.path.join(REPO, "fonts")          # 放自己的 .ttf 的地方（gitignored，仓库不带字体文件）
_CHROME_CANDIDATES = [os.environ.get("CHROME_BIN"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/snap/bin/chromium", "/usr/bin/microsoft-edge", "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"]
CHROME = next((p for p in _CHROME_CANDIDATES if p and os.path.exists(p)), None)
DIES = dict(paper="linear-gradient(#FCF5EC,#F8EBE0 52%,#F3E1D6)", bloom="236,177,193,.46", bloom0="236,177,193,0", grain="58,48,34,.028", hair="201,177,132,.38", gilt="#A8811F", head="#8E7F6F", sub="#33291F", body="#3F362A", mat="251,247,238,.55", ink=[("#A34B62", "#7E3247"), ("#B8922E", "#8A6A18"), ("#C48099", "#A15E77"), ("#77644A", "#574734")])
NOX = dict(paper="linear-gradient(#231B12,#1A1309)", bloom="150,116,190,.26", bloom0="150,116,190,0", grain="235,222,196,.03", hair="214,196,160,.18", gilt="#E7A2BC", head="#9A8EA6", sub="#EFE7DA", body="#D8D0C4", mat="226,214,190,.94", ink=[("#D4758C", "#A34B62"), ("#E7BF5D", "#B8922E"), ("#F4ABC6", "#C48099"), ("#A38F73", "#77644A")])
MENSES = "IANVARII FEBRVARII MARTII APRILIS MAII IVNII IVLII AVGVSTI SEPTEMBRIS OCTOBRIS NOVEMBRIS DECEMBRIS".split(); RM = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))
fu = lambda p: "file://" + quote(os.path.abspath(p))


def romana(n):
    o = ""
    for v, s in RM:
        while n >= v: o += s; n -= v
    return o


def arabica(s):
    v = dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000); q = [v[c] for c in s]; return sum(-a if a < b else a for a, b in zip(q, q[1:] + [0]))


def lege(p, a):
    """正文那一份里读出篇号、题目、哪天讲的、正文。命令行给了的算命令行的。"""
    t = open(p, encoding="utf-8").read().strip(); hd, sep, body = t.partition("\n-----"); n, title, told = None, "", None
    if not sep: hd, _, body = t.partition("\n")
    body = body.lstrip("-"); q = [v.strip() for v in hd.split(" · ")]
    if sep or (len(q) > 1 and len(hd) < 80) or (not body.strip() and len(hd) < 40):          # 头一行是篇头：篇号、题目、日期，篇号和日期可以不写
        if len(q) > 1 and re.fullmatch(r"[IVXLCDM]+", q[0]): n = arabica(q.pop(0))
        elif len(q) > 1 and q[0].isdigit(): n = int(q.pop(0))
        elif len(q) > 1 and re.fullmatch("[一二三四五六七八九十]{1,3}", q[0]): v = q.pop(0); a_, x, b_ = v.partition("十"); d_ = "一二三四五六七八九"; n = (d_.find(a_) + 1 if a_ else 1) * 10 + d_.find(b_) + 1 if x else d_.find(v) + 1
        told = next((v for v in q if re.fullmatch(r"\d{4}-\d\d-\d\d", v)), told); title = next((v for v in q if not re.fullmatch(r"\d{4}-\d\d-\d\d", v)), "")
    else: body = t
    return a.n or n, a.title or title, a.told or told, [v.strip() for v in re.split(r"\n+", body) if v.strip()][:14]


def metire(im):
    """占框里几成、最厚的一团占框高几成。"""
    a = np.asarray(im.getchannel("A")); m = a > 110; h, w = m.shape; k = min(386 / w, 135 / h); d = ndi.distance_transform_edt(np.pad(m, 1)).max(); return m.sum() * k * k / (386 * 135), 2 * d * k / 135


def pagina(src, orn, n, title, told, P, c, la=None):
    ink, deep = c["ink"][(2 - (n or 1)) % 4]; y, m, d = map(int, told.split("-")) if told else (0, 0, 0); nox = f"NOX {romana(max(0, (date(y, m, d) - date(*COUNT_FROM)).days))}" if COUNT_FROM and told else ""; dies = f"DIE {romana(d)} {MENSES[m - 1]}" if told else ""; hd, _, sub = title.partition("——"); ts = 22 if len(hd) <= 8 else 19 if len(hd) <= 14 else 17; e = html.escape; k = f"--ink:{ink};--deep:{deep};--gilt:{c['gilt']};--head:{c['head']};--sub:{c['sub']};--body:{c['body']}"
    ps = "" if not P else f"<p><span class=k>{e(P[0][0])}</span>{e(P[0][1:])}</p>" + "".join(f"<p>{e(q)}</p>" for q in P[1:]); g = "".join(f'<i style="{v}:{o}px;{s}:-4px">◆</i>' for v, o in (("top", -5), ("bottom", -4)) for s in ("left", "right")) if DRAW_FRAME else ""
    frame = f'<div class=h style="border-color:rgba({c["hair"]})"></div>' if DRAW_FRAME else ""
    return f'''<div class=p style="{k};background:radial-gradient(ellipse 320px 230px at 50% 185px,rgba({c['bloom']}),rgba({c['bloom0']}) 74%),{c['paper']}"><div class=g style="background:repeating-linear-gradient(to top,rgba({c['grain']}) 0 1px,transparent 1px 4px)"></div>{frame}<div class=d>{dies}{f' · <span>{nox}</span>' if nox else ''}</div>
<div class=f style="background:rgba({c['mat']})">{g}<div class=n></div><img src="{fu(src)}" style="object-fit:{'contain' if orn else 'cover'}"></div>
<div class=c><u>{f'FABVLA · {romana(n)}' if n else ''}</u><b style="font-size:{ts}px;line-height:{round(ts * 1.5)}px">{e(hd)}</b>{f"<em>{e(la)}</em>" if la else ""}{f"<s>{e(sub)}</s>" if sub else ""}<div class=r><q></q><a>◆</a><q></q></div><div class=t>{ps}</div></div><div class=o>{nox}</div></div>'''


def _face(fam, fname):
    p = os.path.join(FONTS_DIR, fname); return f"@font-face{{font-family:{fam};src:url({fu(p)})}}" if os.path.exists(p) else ""


CSS = f"""{_face('LT', 'CormorantGaramondLatin-Medium.ttf')}{_face('SY', 'SiyinSong-GB.ttf')}{_face('FF', 'FlyFlowerSong-GB.ttf')}{_face('KB', 'KeBenSong-Ext.ttf')}{_face('ML', 'MonsieurLaDoulaise-Regular.ttf')}
*{{box-sizing:border-box;margin:0}}body{{background:#d9c9c0;width:974px;height:703px;display:flex;gap:14px;padding:14px}}.p{{position:relative;width:466px;height:675px;overflow:hidden;font-family:SY,FF,KB,'Noto Serif SC','Songti SC',serif}}
.g{{position:absolute;inset:0;opacity:.55}}.h{{position:absolute;inset:6px 10px;border:.7px solid}}.d{{position:absolute;top:20px;left:0;right:0;height:12px;text-align:center;font:500 8px/12px LT,serif;letter-spacing:2.72px;color:var(--head)}}.d span{{color:var(--ink)}}
.f{{position:absolute;top:42px;left:24px;right:24px;height:167px;border:1px solid color-mix(in srgb,var(--ink) 60%,transparent)}}.f i{{position:absolute;font:7px/7px serif;color:#A8811F}}.n{{position:absolute;inset:7px;border:1px solid rgba(201,177,132,.75)}}.f img{{position:absolute;left:16px;top:16px;width:386px;height:135px}}
.c{{position:absolute;top:223px;left:0;right:0;text-align:center}}.c u{{display:block;text-decoration:none;font:500 9.5px/13px LT,serif;letter-spacing:4px;color:var(--gilt)}}.c b{{display:block;font-weight:400;margin:6px 52px 0;letter-spacing:.04em;text-wrap:balance;color:var(--ink)}}.c em{{display:block;font:24px/27.6px ML,cursive;margin-top:4px;color:var(--deep)}}.c s{{display:block;text-decoration:none;font-size:12px;line-height:20px;margin:6px 52px 0;color:var(--sub);opacity:.78;text-wrap:balance}}
.r{{display:flex;align-items:center;gap:8px;width:96px;height:8px;margin:12px auto 0}}.r q{{quotes:none;flex:1;height:1px;opacity:.65;background:var(--ink)}}.r a{{font:6px/8px serif;color:var(--ink)}}
.t{{margin:14px 26px 0;text-align:justify;font-size:14px;line-height:29px;color:var(--body);overflow:hidden}}.t p{{text-indent:2em}}.t p:first-child{{text-indent:0}}.k{{float:left;font:46.2px/50px SY,serif;margin:-1px 13px 0 0;height:56px;color:var(--ink)}}.o{{position:absolute;bottom:13px;left:0;right:0;text-align:center;font:500 7.5px/10px LT,serif;letter-spacing:2.4px;color:var(--head)}}"""
JS = "<script>for(const p of document.querySelectorAll('.p')){const t=p.querySelector('.t'),h=p.getBoundingClientRect().bottom-34-t.getBoundingClientRect().top;t.style.height=Math.floor(h/29)*29+'px'}</script>"


def liber(src, text, out, a):
    if not CHROME: raise RuntimeError("找不到 Chrome/Chromium，设 CHROME_BIN 指一个，或装一份headless 可用的 Chromium")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); n, title, told, P = lege(text, a); im = Image.open(src).convert("RGBA"); orn = im.getchannel("A").getextrema()[0] < 9
    with tempfile.TemporaryDirectory() as d:
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()) if orn else im; k = min(1, 1600 / im.width); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); im.save(d + "/v.png"); open(d + "/p.html", "w", encoding="utf-8").write(f"<!doctype html><meta charset=utf-8><style>{CSS}</style>" + "".join(pagina(d + "/v.png", orn, n, title, told, P, c, a.latin) for c in (DIES, NOX)) + JS)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={d}/u", "--force-device-scale-factor=2", "--window-size=974,703", "--virtual-time-budget=5000", f"--screenshot={d}/s.png", fu(d + "/p.html")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90); Image.open(d + "/s.png").convert("RGB").save(out, quality=93)
    ls = sum(-(-(28 + 14 * sum(1 if ord(v) > 0x2e7f else .43 for v in q)) // 414) for q in P)
    if ls > 11: print("正文长，这一页放不下，后头的没排进来（只排书的头一页，看画跟字配不配）")
    if orn: q, h = metire(im); print(f"{n or ''} {title.partition('——')[0]}：占框里 {q:.2f}，最厚的一团是框高的 {h:.2f}")


if __name__ == "__main__": p = argparse.ArgumentParser(); [p.add_argument(v) for v in ("src", "text", "out")]; p.add_argument("--n", type=int); p.add_argument("--title"); p.add_argument("--told"); p.add_argument("--latin"); a = p.parse_args(); liber(a.src, a.text, a.out, a)
