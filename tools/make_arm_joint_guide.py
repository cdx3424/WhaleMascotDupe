# -*- coding: utf-8 -*-
"""在 arm_upper / arm_lower 底稿上标出肘关节位置与"重叠带"，说明上下臂为何不会裂开。
输出：work/art/whale_src/arm_upper_guide_elbow.png、arm_lower_guide_elbow.png"""
import os, json
from PIL import Image, ImageDraw, ImageFont
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
SRC = os.path.join(ROOT, "work", "art", "whale_src")
m = json.load(open(os.path.join(SRC, "manifest.json"), encoding="utf-8"))
FONT = r"C:\Windows\Fonts\msyh.ttc"
# 全部动画帧统计：肘点(前臂枢轴)在上臂/袖子贴图内的归一化位置中位数 (u,v)
UV = {0: (0.52, 0.75), 1: (0.53, 0.76), 2: (0.46, 0.78), 3: (0.36, 0.84),
      4: (0.37, 0.84), 5: (0.34, 0.84), 6: (0.34, 0.85), 7: (0.30, 0.88)}
TOP = 40

def band(d, x0, y0, x1, y1, color):
    d.rectangle([x0, y0, x1, y1], fill=color)

def make(sym, tag):
    info = m["symbols"][sym]
    g = info["grid"]
    im = Image.open(os.path.join(SRC, f"{sym}_guide.png")).convert("RGBA")
    out = Image.new("RGBA", (im.width, im.height + TOP), (22, 25, 31, 255))
    out.alpha_composite(im, (0, TOP))
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = ImageFont.truetype(FONT, 19)
    for sl in info["slots"]:
        k = sl["k"]
        col = sl["slot"] % g["cols"]
        ox = col * g["cell_w"]
        px, py = g["pivot"]
        cx, cy, bw, bh = sl["bounds"]
        rx0, ry0, rx1, ry1 = cx - bw / 2.0, cy - bh / 2.0, cx + bw / 2.0, cy + bh / 2.0
        if sym == "arm_upper":
            u, v = UV.get(k, (0.5, 0.77))
            ex = ox + px + 2 * (rx0 + u * (rx1 - rx0))
            ey = TOP + py + 2 * (ry0 + v * (ry1 - ry0))
            x0 = ox + px + 2 * rx0; x1 = ox + px + 2 * rx1
            y1 = TOP + py + 2 * ry1
            R = 2 * bw * 0.40
            band(d, x0, ey, x1, y1, (255, 150, 40, 80))       # 肘线以下整段=重叠带
            d.line([(x0 - 6, ey), (x1 + 6, ey)], fill=(255, 150, 40, 230), width=2)
            d.ellipse([ex - R, ey - R, ex + R, ey + R], outline=(255, 200, 60, 255), width=3)
            d.ellipse([ex - 5, ey - 5, ex + 5, ey + 5], fill=(255, 220, 90, 255))
            d.text((x0 + 2, min(ey + 4, y1 - 46)), "肘", font=f, fill=(255, 220, 120, 255))
            if k == 0:
                d.text((4, TOP - 36), "↑ 橙色带=越过肘线的部分，前臂会盖住它（照原版画满到青框）",
                       font=f, fill=(255, 190, 110, 255))
        else:  # arm_lower
            ex = ox + px; ey = TOP + py
            x0 = ox + px + 2 * rx0; x1 = ox + px + 2 * rx1
            y0 = TOP + py + 2 * ry0
            R = 2 * bw * 0.40
            band(d, x0, y0, x1, ey, (70, 230, 120, 90))        # 肘点以上的圆头=盖住上臂的部分
            d.ellipse([ex - R, ey - R, ex + R, ey + R], outline=(90, 255, 150, 255), width=3)
            d.ellipse([ex - 5, ey - 5, ex + 5, ey + 5], fill=(160, 255, 190, 255))
            d.text((x0 + 2, min(ey + 6, TOP + py + 4)), "肘(枢轴)", font=f, fill=(150, 255, 190, 255))
            d.text((2, TOP - 34), "↑ 绿色=肘点以上，画圆头盖住上臂",
                   font=ImageFont.truetype(FONT, 15), fill=(110, 240, 160, 255))
    out = Image.alpha_composite(out, ov).convert("RGB")
    p = os.path.join(SRC, f"{sym}_guide_{tag}.png")
    out.save(p, optimize=True)
    print("saved", p, out.size)

make("arm_upper", "elbow")
make("arm_lower", "elbow")