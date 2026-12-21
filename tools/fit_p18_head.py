# -*- coding: utf-8 -*-
"""把 AI 头底候选(18.png 改写) 去白底、加粗描边、缩放到原版 headshape 槽0 的 324x320 贴图格，
对齐原版内容范围(bbox x14..309, y14..305, 枢轴在(179,281))，并写入 snapto_headshape_sheet.png 槽0。
产出预览：head_candidate_view.png (左=原版槽0, 右=候选)"""
import os, sys, json
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.join(r"D:\aiwork\queyang\AiMascotDupes\tools"))
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
SRC = os.path.join(ROOT, "work", "art", "whale_src")
AI = os.path.join(SRC, "_p18_head_ai.png")
OUT = os.path.join(SRC, "head_p18_slot0.png")

m = json.load(open(os.path.join(SRC, "manifest.json"), encoding="utf-8"))
g = m["symbols"]["snapto_headshape"]["grid"]
sl0 = m["symbols"]["snapto_headshape"]["slots"][0]
rect = sl0["rect"]  # [14,146,324,320] in cell
CW, CH = g["cell_w"], g["cell_h"]
PX, PY = g["pivot"]
# 目标：内容 bbox 宽296 高~292，x 14..309, 底边 y=305（都在 cell 坐标；cell 0 原点=(0,0)）

im = Image.open(AI).convert("RGB")
a = np.array(im).astype(np.float32)
mn = a.min(axis=2)
# 白底 -> alpha（255 白=0；246 以下=255；中间平滑）
al = np.clip((246.0 - mn) / 10.0, 0, 1) * 255.0
# 仅保留内部：把与边缘相连的透明区域之外的白色当不透明? 直接全局即可，脸内最亮 minc ~225
rgba = np.dstack([a, al]).astype(np.uint8)
im2 = Image.fromarray(rgba, "RGBA")
ys, xs = np.where(al > 60)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
content = im2.crop((x0, y0, x1 + 1, y1 + 1))
cw, ch = content.size
TW, TH = 296, 292
sc = min(TW / cw, TH / ch)
nw, nh = int(round(cw * sc)), int(round(ch * sc))
content = content.resize((nw, nh), Image.Resampling.LANCZOS)

canvas = Image.new("RGBA", (324, 320), (0, 0, 0, 0))
ox, oy = 14 + (TW - nw) // 2, 305 - nh
# 加粗深色描边：把 alpha 膨胀几 px 填深棕描边色，再叠原内容
al2 = content.split()[3].point(lambda v: 255 if v > 90 else 0).filter(ImageFilter.MaxFilter(11))
outline = Image.new("RGBA", content.size, (46, 34, 40, 255))
outline.putalpha(al2)
canvas.alpha_composite(outline, (ox, oy))
canvas.alpha_composite(content, (ox, oy))
canvas.save(OUT)

# 预览：原版槽0 vs 候选
import whale_vanilla_spec as V
gb, atlas, syms = V.load_vanilla()
van = V.vanilla_crop(atlas, syms["snapto_headshape"].frames[0], 324, 320)
bg = Image.new("RGBA", (324 * 2 + 30, 320 + 44), (24, 27, 33, 255))
for i, (imx, lab) in enumerate([(van, "原版 headshape 槽0"), (canvas, "候选：18.png 改写（去发带/去五官/略侧头）")]):
    tile = Image.new("RGBA", (324, 320), (40, 44, 52, 255)); tile.alpha_composite(imx)
    bg.alpha_composite(tile, (10 + i * (324 + 10), 40))
from PIL import ImageDraw, ImageFont
d = ImageDraw.Draw(bg); f = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 17)
d.text((10, 8), "原版 headshape 槽0（手绘方头）", font=f, fill=(220, 226, 238))
d.text((10 + 334, 8), "候选（AI 从 18.png 改写：去蕾丝发带/去眼嘴眉/略侧头/加粗描边）", font=f, fill=(220, 226, 238))
bg.convert("RGB").save(os.path.join(SRC, "head_p18_cmp.jpg"), quality=92)

# 写入 sheet 槽0（绿幕底）
sheet = Image.open(os.path.join(SRC, "snapto_headshape_sheet.png")).convert("RGBA")
cell = Image.new("RGBA", (324, 320), (0, 255, 0, 255))
cell.alpha_composite(canvas)
sheet.alpha_composite(cell, (rect[0], rect[1]))
sheet.save(os.path.join(SRC, "snapto_headshape_sheet.png"))
print("ok", OUT, "placed at", rect)