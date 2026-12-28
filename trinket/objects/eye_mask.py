"""蒸汽眼罩：酒红缎子的软垫，一圈金属细绳滚边，两头是缎带，面上缀一弯金属的月牙。

取自一段梦：一只还温着的眼罩搁在很冷的地方。
动作：缎垫上冒几缕热气。
"""
import math

from mathutils import Vector

from stage import N, along, bz, mat, obj, plain, plate, silk, strip, tube

DEFAULTS = {"turn": -9, "size": .44, "flat": .8}


def action(night):
    # 热气是后期画的丝（steam.py），不用 Blender 渲。每一缕：从成图的哪个像素冒出来 (x, y)，
    # 多高，晚几秒，多浓，相位
    return {"seconds": 2.4, "steam": {"box": (330, -330, 1010, 480), "wisps": [
        (548, 418, 560, .10, .85, 1.3), (628, 404, 690, 0., 1., 4.4),
        (664, 400, 430, .42, .55, .2), (772, 384, 620, .22, .9, 2.7)]}}


def build(own, night):
    day = not night
    metal = plain("metal", (.955, .935, .905) if day else (1., .735, .385), rough=.13, metal=1)
    ribbon = silk("silk", (.150, .010, .028) if day else (.235, .022, .046))

    # 轮廓：右半边一条贝塞尔链，镜像出左半边
    half = bz([(0, -.34), (.10, -.34), (.16, -.62), (.52, -.72), (1.02, -.86), (1.70, -.56), (1.78, -.02),
               (1.84, .46), (1.42, .66), (.92, .68), (.56, .69), (.26, .60), (0, .60)], 26)
    outline = half + [(-x, z) for x, z in half[::-1]][1:-1]
    n = len(outline)

    def center_x(x):
        return max(-1.05, min(1.05, x)) * .55

    # 缎面：细噪声凹凸拉成横纹
    satin_m, nt, out = mat("msatin")
    bsdf = N(nt, "ShaderNodeBsdfPrincipled",
             **{"Base Color": (.215, .016, .042, 1) if day else (.27, .024, .058, 1), "Roughness": .34,
                "Anisotropic": .5, "Sheen Weight": .35, "Specular IOR Level": .5})
    noise_n = N(nt, "ShaderNodeTexNoise", Scale=1.0, Detail=3)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (3.2, 1, 1.4)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Object"], mapping.inputs[0])
    nt.links.new(mapping.outputs[0], noise_n.inputs["Vector"])
    bump = N(nt, "ShaderNodeBump", Strength=.35, Distance=.10)
    nt.links.new(noise_n.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])

    # 鼓起来的垫子：从轮廓往中间一圈圈收，边缘带一点细褶
    rings = 40
    verts = []
    for j in range(rings + 1):
        q = j / rings
        for i, (x, z) in enumerate(outline):
            cx, cz = center_x(x), .02
            px, pz = cx + (x - cx) * q, cz + (z - cz) * q
            height = .30 * max(0., 1 - q ** 2.6) ** .62
            pucker = .018 * math.sin(i * .62) * q ** 5 * (1 - q ** 14)
            verts.append((px, -height - pucker, pz))
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(rings) for i in range(n)]
    own(obj(verts, faces, satin_m, "pad"))
    own(plate(outline[::-1], [], .0, .05, satin_m, "back_", .02))

    # 滚边：一道圆绳，再缠两股细绞丝
    edge = [Vector((x, -.02, z)) for x, z in outline]
    own(tube(edge + [edge[0]], .034, metal, 12, "piping"))
    for strand in (0, 1):
        own(tube([p + Vector((.030 * math.cos(i * .9 + strand * math.pi) * .6, -.030,
                              .030 * math.sin(i * .9 + strand * math.pi) * .6))
                  for i, p in enumerate(along(edge, .028, True))], .014, metal, 6, "twist"))

    # 两条缎带，一左一右走向不一样
    for side in (-1, 1):
        path = bz([(1.76, .06), (2.10, .16), (2.42, .52), (2.30, .86), (2.16, 1.22), (1.66, 1.16), (1.62, .94)]
                  if side > 0 else
                  [(1.76, .06), (2.16, .02), (2.50, -.22), (2.52, -.62), (2.54, -1.02), (2.10, -1.22), (1.86, -1.06)],
                  26)
        last = len(path) - 1

        def ribbon_point(u, v, side=side, path=path, last=last):
            i = min(last - 1, int(u * last))
            t = u * last - i
            x = path[i][0] + (path[i + 1][0] - path[i][0]) * t
            z = path[i][1] + (path[i + 1][1] - path[i][1]) * t
            dx, dz = path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1]
            length = math.hypot(dx, dz) or 1
            width = .22 * (v - .5)
            twist = .9 * math.sin(u * 5.2)
            return (side * (x - dz / length * width * math.cos(twist)),
                    -.06 - .10 * math.sin(math.pi * u) - width * math.sin(twist),
                    z + dx / length * width * math.cos(twist))

        own(strip(ribbon_point, 90, 10, ribbon, "strap", 2.2))

    # 月牙
    moon = ([(.17 * math.cos(t), .17 * math.sin(t)) for t in (math.radians(60 + 240 * i / 40) for i in range(41))]
            + [(.055 + .135 * math.cos(t), .015 + .135 * math.sin(t))
               for t in (math.radians(285 - 210 * i / 30) for i in range(31))])
    own(plate([(x + .02, z + .04) for x, z in moon], [], -.335, .035, metal, "moon", .010))
    return {}
