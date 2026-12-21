# -*- coding: utf-8 -*-
"""放大某画布区域并叠坐标网格，便于量 bbox / 切图。用法: python zoom_grid.py out.jpg img1.png x0 y0 x1 y1 [step] [scale]"""
import sys, os
from PIL import Image, ImageDraw
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
out, img = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(int, sys.argv[3:7])
step = int(sys.argv[7]) if len(sys.argv) > 7 else 20
sc = float(sys.argv[8]) if len(sys.argv) > 8 else 2.0
im = Image.open(os.path.join(ROOT, "work", "art", img) if not os.path.isabs(img) else img).convert("RGBA")
cr = im.crop((x0, y0, x1, y1))
bg = Image.new("RGBA", cr.size, (210, 215, 220, 255)); bg.alpha_composite(cr)
bg = bg.resize((int(cr.size[0] * sc), int(cr.size[1] * sc)), Image.LANCZOS).convert("RGB")
d = ImageDraw.Draw(bg)
for gx in range((x0 // step + 1) * step, x1, step):
    X = int((gx - x0) * sc); d.line([(X, 0), (X, bg.size[1])], fill=(255, 0, 0) if gx % (step * 5) == 0 else (255, 160, 160), width=1)
    d.text((X + 2, 2), str(gx), fill=(200, 0, 0))
for gy in range((y0 // step + 1) * step, y1, step):
    Y = int((gy - y0) * sc); d.line([(0, Y), (bg.size[0], Y)], fill=(0, 0, 255) if gy % (step * 5) == 0 else (150, 150, 255), width=1)
    d.text((2, Y + 2), str(gy), fill=(0, 0, 200))
op = os.path.join(ROOT, "work", "art", out) if not os.path.isabs(out) else out
bg.save(op, quality=88); print("saved", op, bg.size)