"""把一样东西的动作渲出来、拆开、打包。render.py --act 走这里。

白天夜里各出一套（<前缀>-day-*、<前缀>-night-*）：
    -plate.webp    底子：没有动的那几样
    -move.webp     一张大图，每一格只存动了的那几小块
    -steam.webp    热气（有的才有）
    -shadow.webp   落在纸上的影子；东西在挪的另有一串 -shade.webp
    .json          每一格的小块摆在哪、每一步（六十分之一秒）放第几格、纸压暗几成、光柱转到哪
再加一段铺在纸上的循环预览 <前缀>-act.webp（白天、夜里并排），和能直接打开的 play.html。

拼法：纸 → 影子 → 底子 → 这一步的那一格小块 → 光柱。头一步和末一步拼出来就是静着的那张。
"""
import json
import math
import os
import tempfile

import numpy as np
from PIL import Image

try:
    from scipy import ndimage as nd
except ImportError:
    raise SystemExit("做动作还要装 scipy：pip install scipy")

import glow
import steam
from render import blender_run, read_halo, render_one

HERE = os.path.dirname(os.path.abspath(__file__))
BOX_SIZE = (446, 240)        # 量动的范围用的小图


def load(path, size=None):
    """读成预乘过的 float32（0~1）。"""
    image = Image.open(path).convert("RGBA")
    if size:
        image = image.resize(size, Image.LANCZOS)
    a = np.array(image, np.float32) / 255
    a[..., :3] *= a[..., 3:]
    return a


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def over(below, above):
    return above + below * (1 - above[..., 3:])


# ── 只渲动了的那一块 ──
def moving_box(frames, threshold):
    """几格摞在一起看哪儿的像素变过。回 Blender 的 border（左、下、右、上，0~1，原点在左下）。"""
    a = nd.gaussian_filter(np.stack(frames) * 255, (0, .8, .8, 0))
    changed = (a.max(0) - a.min(0)).max(-1) > threshold
    labels, count = nd.label(nd.binary_dilation(changed, iterations=2))
    sizes = nd.sum(changed, labels, range(1, count + 1))
    ys, xs = np.where(np.isin(labels, [i + 1 for i, v in enumerate(sizes) if v > 14]))
    if not len(xs):
        raise SystemExit("这几格几乎看不出变化。让动作再明显一点：夜里本来亮着的，先暗下去再亮上来。")
    h, w = changed.shape
    x0, x1 = max(0, xs.min() - 7), min(w, xs.max() + 8)
    y0, y1 = max(0, ys.min() - 7), min(h, ys.max() + 8)
    return x0 / w, 1 - y1 / h, x1 / w, 1 - y0 / h


def region(box, w, h):
    """border 在 w×h 的图上是哪一片。"""
    return (slice(int((1 - box[3]) * h), math.ceil((1 - box[1]) * h)),
            slice(int(box[0] * w), math.ceil(box[2] * w)))


# ── 一格一格拼成整张 ──
def onto_still(still, rest, frame, glowing):
    """这一格 = 静着的那张 + (这一格的渲 - 静着那一格的渲)。没动的地方一点不变；真动了的地方直接用
    这一格的渲，不然东西挪开以后原位留一圈很淡的边。"""
    d = frame - rest
    strong = nd.maximum_filter(np.abs(d).max(-1), 5)
    w = nd.gaussian_filter(smooth(strong, .020, .050), 1.2)[..., None]
    full = np.clip(still + w * d, 0, 1)
    if not glowing:
        k = nd.gaussian_filter(smooth(strong, .05, .14), 1.)[..., None]
        full = full * (1 - k) + frame * k
    full[..., :3] = np.minimum(full[..., :3], full[..., 3:])
    return full


def under(frame, color, amount):
    """在东西底下垫一层光（amount：每个像素垫多浓）。跟 glow.object_layer 加光晕是同一个叠法。"""
    k = (1 - frame[..., 3:]) * amount[..., None]
    out = frame.copy()
    out[..., :3] += np.array(color, np.float32) / 255 * k
    out[..., 3:] += k
    return out


# ── 拆成底子和小块 ──
def split(still, frames, glowing):
    """底子：没动的地方就是静图；不透的取各格的中间值；半透明的取各格里最小的（盖上去只能添，不能减）。
    每一格再算出最少要盖多少。回 (底子, 一格一格盖上去的图)。"""
    stack = np.stack(frames + [still])
    same = np.abs(stack - still).max((0, -1)) < (.002 if glowing else .022)
    semi = stack[..., 3].min(0) < .985
    plate = np.median(stack[::max(1, len(stack) // 24)], axis=0)
    plate = np.where(semi[..., None], stack.min(0), plate)
    plate = np.where(same[..., None], still, plate)
    patches = []
    for frame in frames:
        pa = plate[..., 3]
        a = np.where(frame[..., 3] > pa, (frame[..., 3] - pa) / np.maximum(1 - pa, 1e-4), 0.)
        d = frame - plate * (1 - a[..., None])
        for _ in range(3):          # 盖上去的颜色得在 0 到 a 之间：不够就再多盖一点
            lo = np.max(np.where(d[..., :3] < -.010, -d[..., :3] / np.maximum(plate[..., :3], 1e-3), 0), -1) * ~semi
            hi = np.max(np.where(d[..., :3] > a[..., None] + .010,
                                 (d[..., :3] - a[..., None]) / np.maximum(1 - plate[..., :3], 1e-3), 0), -1)
            a = np.clip(a + np.maximum(lo, hi) * (1 - a), 0, 1)
            d = frame - plate * (1 - a[..., None])
        a = np.where((np.abs(frame - plate).max(-1) < (.0015 if glowing else .006)) | same, 0, a)
        patches.append(np.dstack([np.clip(d[..., :3], 0, a[..., None]), a]).astype(np.float32))
    return plate.astype(np.float32), patches


def tight(a, lo=.006, cut=True, pad=2):
    """一格里动的几块分开裁；斜的、细长的再切成几段，不把空的也存进去。回 [(x0, y0, x1, y1)]。
    半透明的不切（cut=False）：接缝上叠两回，就是一道细线。"""
    m = a[..., 3] > lo
    h, w = m.shape
    if not m.any():
        return [(0, 0, 2, 2)]
    labels, _ = nd.label(nd.binary_dilation(m, iterations=4))

    def area(b):
        return (b[2] - b[0]) * (b[3] - b[1])

    def union(p, q):
        return [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])]

    def shrink(b):
        q = m[b[1]:b[3], b[0]:b[2]]
        ys, xs = np.flatnonzero(q.any(1)), np.flatnonzero(q.any(0))
        return None if not len(ys) else [b[0] + int(xs[0]), b[1] + int(ys[0]), b[0] + int(xs[-1]) + 1, b[1] + int(ys[-1]) + 1]

    boxes = [b for b in (shrink([s[1].start, s[0].start, s[1].stop, s[0].stop]) for s in nd.find_objects(labels)) if b]
    while len(boxes) > 1:                      # 小碎块并起来
        extra, i, j = min((area(union(boxes[i], boxes[j])) - area(boxes[i]) - area(boxes[j]), i, j)
                          for i in range(len(boxes)) for j in range(i))
        if extra > (900 if cut else 6000) and len(boxes) <= (8 if cut else 2):
            break
        boxes[j] = union(boxes[i], boxes[j])
        boxes.pop(i)
    while cut and len(boxes) < 12:             # 从哪儿切一刀省得最多就切哪儿
        best = (1800, None)
        for i, b in enumerate(boxes):
            for axis in (0, 1):
                length = b[2 + axis] - b[axis]
                if length < 48:
                    continue
                for f in (.5, .33, .67):
                    at = b[axis] + int(length * f)
                    p, q = list(b), list(b)
                    p[2 + axis], q[axis] = at, at
                    p, q = shrink(p), shrink(q)
                    saved = area(b) - (area(p) if p else 0) - (area(q) if q else 0)
                    if saved > best[0]:
                        best = (saved, (i, [v for v in (p, q) if v]))
        if best[1] is None:
            break
        i, pieces = best[1]
        boxes[i:i + 1] = pieces
    return [(max(0, b[0] - pad) // 2 * 2, max(0, b[1] - pad) // 2 * 2, min(w, b[2] + pad), min(h, b[3] + pad))
            for b in boxes]


def pack(sizes, wide):
    """一排一排码。回 (每块的左上角, 总高)。"""
    pos = [None] * len(sizes)
    x = y = row = 0
    for i in sorted(range(len(sizes)), key=lambda i: -sizes[i][1]):
        w, h = sizes[i]
        if x + w > wide:
            x, y, row = 0, y + row + 2, 0
        pos[i] = (x, y)
        x += w + 2
        row = max(row, h)
    return pos, y + row


def atlas(frames, origin, scale, lo, cut, wide=None):
    """每一格裁成几小块，码进一张大图。回 (大图, 每一格的 [[x, y, w, h, u, v], ...])：
    大图 (u, v) 起的那一块画到卡片的 (x, y)，占 w×h。origin 是 frames 左上角在卡片上的位置，
    scale 是大图的一个像素合卡片上几个像素。"""
    boxes = [(i, b) for i, f in enumerate(frames) for b in tight(f, lo=lo, cut=cut)]
    sizes = [(b[2] - b[0], b[3] - b[1]) for _, b in boxes]
    wide = wide or min(4096, max(max(w for w, _ in sizes), int(math.sqrt(sum(w * h for w, h in sizes)) * 1.15)))
    pos, tall = pack(sizes, wide)
    sheet = np.zeros((tall, wide, 4), np.float32)
    taken = [np.zeros(f.shape[:2], bool) for f in frames]
    cells = [[] for _ in frames]
    for (i, (x0, y0, x1, y1)), (u, v) in zip(boxes, pos):
        piece = frames[i][y0:y1, x0:x1].copy()
        piece[taken[i][y0:y1, x0:x1]] = 0          # 几块叠着的地方只画一回
        taken[i][y0:y1, x0:x1] = True
        sheet[v:v + piece.shape[0], u:u + piece.shape[1]] = piece
        cells[i].append([round(origin[0] + x0 * scale), round(origin[1] + y0 * scale),
                         round((x1 - x0) * scale), round((y1 - y0) * scale), u, v])
    return sheet, cells


def to_image(p):
    """预乘的浮点图转回 8 位 RGBA。透明的地方颜色往外延一圈，压缩、缩放时边上不发黑。"""
    c, a = p[..., :3], p[..., 3]
    o = np.where(a[..., None] > .003, c / np.maximum(a[..., None], 1e-3), 0).astype(np.float32)
    w = (a > .003).astype(np.float32)
    o *= w[..., None]
    for r in (3, 9, 33):
        blurred = nd.uniform_filter(w, r)
        sums = [nd.uniform_filter(o[..., i], r) for i in range(3)]
        m = (w < .5) & (blurred > 1e-4)
        for i in range(3):
            o[..., i][m] = sums[i][m] / blurred[m]
        w = np.where(m, 1, w).astype(np.float32)
    return Image.fromarray(np.dstack([np.round(np.clip(o, 0, 1) * 255), np.round(np.clip(a, 0, 1) * 255)]).astype(np.uint8))


def save(p, path, quality, alpha_quality):
    to_image(p).save(path, "WEBP", quality=quality, alpha_quality=alpha_quality, method=4)


def shadow_grid(still, paths, rest_index):
    """影子那一串：没动的地方还是静着的那张，动了的地方用那一格渲的。缩到三分之二，八张一排。"""
    h, w = still.shape
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.clip(np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]) / (30 * w / 669), 0, 1)
    frames = [np.clip((load(p)[..., 3] - .022) / .978, 0, 1) * edge * .72 for p in paths]
    rest = frames[rest_index]
    size = (w * 2 // 3, h * 2 // 3)

    def one(a):
        k = nd.gaussian_filter(smooth(nd.maximum_filter(nd.gaussian_filter(np.abs(a - rest), 1.), 9), .006, .022), 3.)
        return still * (1 - k) + a * k

    cells = [np.asarray(Image.fromarray((one(a) * 255).astype(np.float32)).resize(size, Image.LANCZOS)) for a in frames]
    cols = min(8, len(cells))
    sheet = np.zeros((size[1] * math.ceil(len(cells) / cols), size[0] * cols), np.uint8)
    for i, a in enumerate(cells):
        y, x = i // cols * size[1], i % cols * size[0]
        sheet[y:y + size[1], x:x + size[0]] = np.clip(np.round(a), 0, 255)
    return Image.fromarray(np.dstack([np.zeros(sheet.shape + (3,), np.uint8), sheet])), cols, size


# ── 一套（白天或夜里） ──
def one_mode(what, night, folder, name, size, samples, tmp, run):
    width, height = size
    device, blender, extra = run
    path = lambda f: os.path.join(tmp, f)
    out_path = lambda f: os.path.join(folder, f)

    def frames_of(layer, qs, frame_size, spp, box=None):
        d = tempfile.mkdtemp(dir=tmp)
        args = ["act=frames", "qs=" + ",".join(f"{q:.5f}" for q in qs)]
        if box:
            args.append("box=" + ",".join(f"{v:.4f}" for v in box))
        blender_run(what, night, layer, os.path.join(d, "f.png"), *frame_size, spp, device, blender, extra + args)
        return [os.path.join(d, f"f-{i:02d}.png") for i in range(len(qs))]

    # 静着的两层：跟平时出静图走同一条路
    log = render_one(what, night, "obj", path("still.png"), width, height, samples["still"], device, blender,
                     extra + ["act=spec"], keep_raw=path("raw.png"))
    line = next((l for l in log.splitlines() if l.startswith("ACT ")), None)
    if not line:
        raise SystemExit(f"{os.path.basename(what)} 还没写动作：物件文件里要有 action(night)，见 SKILL.md。")
    data = json.loads(line[4:])
    render_one(what, night, "shadow", path("shadow.png"), width // 2, height // 2, samples["shadow"], device, blender, extra)
    still = load(path("still.png"))

    mode = "night" if night else "day"
    out = {"name": name, "card": [width, height], "paper": list(glow.PAPER[mode]), "fps": 60, "ticks": data["ticks"],
           "plate": f"{name}-plate.webp", "shadow": f"{name}-shadow.webp", "layers": []}
    night_halo = read_halo(log)[0] if night else None
    day_halo = None if night else data.get("halo")
    glowing = bool(night_halo or day_halo or data.get("translucent"))
    steps = data.get("steps") or []
    values = [q for q in steps if q is not None]
    plate, full = still, []

    if values:
        rest = data.get("rest", values[0])
        wanted = values if rest == "still" or rest in values else values + [rest]
        sub = wanted[::max(1, len(values) // 9)] + [values[-1]]
        if rest != "still" and rest not in sub:
            sub.append(rest)
        small = [load(p) for p in frames_of("obj", sub, BOX_SIZE, 8)]
        if rest == "still":
            small.append(load(path("raw.png"), BOX_SIZE))
        box = moving_box(small, 8 if glowing else 15)
        s = region(box, width, height)
        print(f"  {name}：动的那一块 {s[1].stop - s[1].start}×{s[0].stop - s[0].start}，渲 {len(wanted)} 格", flush=True)

        rendered = dict(zip(wanted, (load(p)[s] for p in frames_of("obj", wanted, size, samples["frames"], box))))
        if rest == "still":
            blender_run(what, night, "obj", path("rest.png"), width, height, samples["frames"], device, blender,
                        extra + ["box=" + ",".join(f"{v:.4f}" for v in box)])
            rest_image = load(path("rest.png"))[s]
        else:
            rest_image = rendered[rest]

        raw = load(path("raw.png"))            # 静着的那张，还没加光晕

        def halo_of(halo, level, spread):
            return halo[3] * level * glow.halo_field(width, height, halo, data["pose"], spread)

        def night_glow(bare, level):
            return under(bare, night_halo[2], halo_of(night_halo, level, 1 + .22 * max(0., level - 1)))

        for q, level in zip(steps, data["level"]):
            if q is None:
                full.append(still)
                continue
            if night_halo:
                # 夜里静图带着光晕：先在没加光晕的那张上换好这一格，再按这一格的亮度重铺光晕
                bare = raw.copy()
                bare[s] = onto_still(raw[s], rest_image, rendered[q], glowing)
                f = np.clip(still + (night_glow(bare, level) - night_glow(raw, 1.)), 0, 1)
                f[..., :3] = np.minimum(f[..., :3], f[..., 3:])
            else:
                f = still.copy()
                f[s] = onto_still(still[s], rest_image, rendered[q], glowing)
                if day_halo and level > .02:    # 白天亮灯：光照着的一圈垫一层浅色，纸压暗了它才看得出来
                    f = under(f, day_halo[2], halo_of(day_halo, level, data.get("spread", 1.05)))
            full.append(f)

        area = (slice(0, height), slice(0, width)) if glowing else s      # 光晕铺得开，按整张拆
        p, patches = split(still[area], [f[area] for f in full], glowing)
        plate = still.copy()
        plate[area] = p
        sheet, cells = atlas(patches, (area[1].start, area[0].start), 1,
                             lo=.0035 if glowing else .006, cut=not glowing)
        save(sheet, out_path(f"{name}-move.webp"), 78, 100 if glowing else 92)
        out["layers"].append({"image": f"{name}-move.webp", "scale": 1, "soft": bool(data.get("soft")),
                              "run": [min(len(steps) - 1, max(0, r)) for r in data["run"]], "frames": cells})

    save(plate, out_path(f"{name}-plate.webp"), 86, 100 if glowing else 92)
    shadow = load(path("shadow.png"))
    save(shadow, out_path(f"{name}-shadow.webp"), 80, 92)

    if data.get("shadow_steps"):
        qs = data["shadow_steps"]
        paths = frames_of("shadow", qs, (width // 2, height // 2), samples["shade"])
        rest = data.get("rest", values[0] if values else 0)
        rest_index = 0 if rest == "still" else min(range(len(qs)), key=lambda i: abs(qs[i] - rest))
        sheet, cols, cell = shadow_grid(shadow[..., 3], paths, rest_index)
        sheet.save(out_path(f"{name}-shade.webp"), "WEBP", quality=40, alpha_quality=88, method=4)
        every = (len(qs) - 1) / max(1, len(steps) - 1)
        out["shade"] = {"image": f"{name}-shade.webp", "cols": cols, "size": list(cell),
                        "run": data.get("shadow_run") or [round(r * every, 3) for r in data["run"]]}

    if data.get("steam"):
        frames, (x0, y0), z = steam.frames(data["steam"], night, data["ticks"] / 60)
        k = width / 1338
        sheet, cells = atlas(frames, (x0 * k, y0 * k), k / z, lo=.004, cut=False, wide=1500)
        save(sheet, out_path(f"{name}-steam.webp"), 70, 90)
        out["layers"].append({"image": f"{name}-steam.webp", "scale": k / z, "soft": True,
                              "run": [round((len(frames) - 1) * i / data["ticks"], 3) for i in range(data["ticks"] + 1)],
                              "frames": cells})

    if data.get("beam"):
        at = glow.project(*data["beam"]["at"], data["pose"], width, height)
        out["beam"] = {"at": [round(v, 1) for v in at], "turn": data["beam"]["turn"], "power": data["beam"]["power"]}
    if data.get("dim"):
        out["dim"] = data["dim"]
    if not (out["layers"] or out.get("beam")):
        raise SystemExit("这个动作什么都不动：steps、steam、beam 至少给一样。")

    with open(out_path(f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    if values:
        report(out, folder, still, full)
    return out


def report(data, folder, still, full):
    """按存出来的图拼回去，跟压缩以前比差多少（0~255，每个像素取差得最多的那个通道）。"""
    layer = data["layers"][0]
    plate = load(os.path.join(folder, data["plate"]))
    sheet = load(os.path.join(folder, layer["image"]))

    def rebuilt(i):
        buf = np.zeros_like(plate)
        for x, y, w, h, u, v in layer["frames"][i]:
            buf[y:y + h, x:x + w] += sheet[v:v + h, u:u + w]
        return over(plate, buf)

    mean, worst = [], []
    for i, want in enumerate(full):
        d = np.abs(rebuilt(i) - want).max(-1)
        mean.append(d.mean())
        worst.append(np.percentile(d[want[..., 3] > .02], 99.5))
    first = round(layer["run"][0])
    print(f"  {data['name']}：{len(full)} 格，拼回去平均差 {max(mean) * 255:.2f}，最差处 {max(worst) * 255:.1f}；"
          f"头一步在第 {first} 格，跟静图{'是同一张' if np.array_equal(full[first], still) else '不是同一张'}", flush=True)


# ── 铺在纸上的预览 ──
def preview(data, folder):
    """按 json 一步一步拼出来（每秒三十张），缩到一半。跟 play.html 是同一套拼法。"""
    width, height = data["card"]
    head = max([0] + [-p[1] for l in data["layers"] for f in l["frames"] for p in f])      # 热气会冒出卡片上沿
    head += head % 2
    plate = load(os.path.join(folder, data["plate"]))
    shadow = load(os.path.join(folder, data["shadow"]), (width, height))[..., 3]
    sheets = []
    for l in data["layers"]:
        image = Image.open(os.path.join(folder, l["image"]))
        big = (round(image.width * l["scale"]), round(image.height * l["scale"]))
        sheets.append(load(os.path.join(folder, l["image"]), big if l["scale"] != 1 else None))
    shade = data.get("shade") and load(os.path.join(folder, data["shade"]["image"]))[..., 3]
    paper = np.array(data["paper"], np.float32) / 255
    yy, xx = np.mgrid[0:height + head, 0:width].astype(np.float32)

    for t in range(0, data["ticks"] + 1, 2):
        dim = data["dim"][t] if data.get("dim") else 0
        image = np.empty((height + head, width, 3), np.float32)
        image[:] = paper * (1 - dim)
        card = image[head:]
        a = shadow
        if data.get("shade"):
            s = data["shade"]
            i, (sw, sh) = round(s["run"][t]), s["size"]
            cell = shade[i // s["cols"] * sh:][:sh, i % s["cols"] * sw:][:, :sw]
            a = np.asarray(Image.fromarray(cell).resize((width, height), Image.BILINEAR))
        card *= 1 - a[..., None]
        card[:] = plate[..., :3] + card * (1 - plate[..., 3:])

        for l, sheet in zip(data["layers"], sheets):
            r = l["run"][t]
            i = int(r) if l["soft"] else round(r)
            f = r - i if l["soft"] else 0
            buf = np.zeros((height + head, width, 4), np.float32)
            for j, weight in ((i, 1 - f), (i + 1, f)):       # 两格按份量相加，当中不会透一下
                if weight <= 0:
                    continue
                for x, y, w, h, u, v in l["frames"][j]:
                    u, v = round(u * l["scale"]), round(v * l["scale"])
                    target = buf[max(0, y + head):y + head + h, max(0, x):x + w]
                    piece = sheet[v:v + h, u:u + w][:target.shape[0], :target.shape[1]]
                    target[:piece.shape[0], :piece.shape[1]] += weight * piece
            buf = np.clip(buf, 0, 1)
            image = buf[..., :3] + image * (1 - buf[..., 3:])

        beam = data.get("beam")
        if beam and beam["power"][t] > 0:
            k = width / 1338
            dx, dy = xx - beam["at"][0], yy - head - beam["at"][1]
            far = np.hypot(dx, dy)
            off = (np.arctan2(dy, dx) - beam["turn"][t] + math.pi) % (2 * math.pi) - math.pi
            light = (.60 * np.exp(-(off / .040) ** 2) + .40 * np.exp(-(off / .100) ** 2)) \
                * smooth(far, 8 * k, 46 * k) * np.exp(-far / (900 * k)) * beam["power"][t]
            night = sum(data["paper"]) < 380
            color = np.array((255, 214, 176) if night else (255, 248, 236), np.float32) / 255
            light = (light * (.75 if night else .9))[..., None]
            image = image * (1 - light) + color * light

        frame = Image.fromarray((np.clip(image, 0, 1) * 255).astype(np.uint8))
        yield frame.resize((width // 2, (height + head) // 2), Image.LANCZOS)


def write_preview(datas, folder, path):
    """白天、夜里并排，静着停一会儿再做一遍，循环。"""
    reels = [list(preview(d, folder)) for d in datas]
    count = max(len(r) for r in reels)
    frames = []
    for i in range(count):
        parts = [r[min(i, len(r) - 1)] for r in reels]
        sheet = Image.new("RGB", (sum(p.width for p in parts), max(p.height for p in parts)))
        x = 0
        for p in parts:
            sheet.paste(p, (x, 0))
            x += p.width
        frames.append(sheet)
    # 每一帧都当关键帧：只存变了的那一块的话，有损压缩会在平纸上留下一道道边
    frames[0].save(path, "WEBP", save_all=True, append_images=frames[1:], duration=[900] + [33] * (count - 1),
                   loop=0, quality=88, method=4, kmin=0, kmax=1)


def write_player(folder):
    """把文件夹里所有动作的 json 填进 player.html，存成 play.html：双击打开就能点。"""
    datas = []
    for f in sorted(os.listdir(folder)):
        if f.endswith(".json"):
            with open(os.path.join(folder, f), encoding="utf-8") as fh:
                d = json.load(fh)
            if isinstance(d, dict) and "plate" in d and "ticks" in d:
                datas.append(d)
    with open(os.path.join(HERE, "player.html"), encoding="utf-8") as f:
        page = f.read()
    with open(os.path.join(folder, "play.html"), "w", encoding="utf-8") as f:
        f.write(page.replace("/*ACTS*/[]", json.dumps(datas, separators=(",", ":"), ensure_ascii=False)))


def make(what, prefix, nights, size, samples, run):
    """nights：要出哪几套（False 白天，True 夜里）。prefix：输出路径去掉后缀。"""
    folder, base = os.path.split(prefix)
    datas = []
    for night in nights:
        with tempfile.TemporaryDirectory() as tmp:
            datas.append(one_mode(what, night, folder, f"{base}-{'night' if night else 'day'}", size, samples, tmp, run))
    write_preview(datas, folder, f"{prefix}-act.webp")
    write_player(folder)
    print(f"写好了 {prefix}-act.webp，点一下放一遍的网页在 {os.path.join(folder, 'play.html')}")
