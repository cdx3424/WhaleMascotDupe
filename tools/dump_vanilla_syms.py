# -*- coding: utf-8 -*-
"""把原版 body_comp_default 里指定符号的各序列帧从图集裁出来，存 work/art/vanilla_syms/ 并拼预览表。"""
import os, sys
from PIL import Image, ImageDraw
from kanimtool.parser import Parser

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
OUT = os.path.join(ROOT, "work", "art", "vanilla_syms")
os.makedirs(OUT, exist_ok=True)
p = Parser()
gb = p.parse_build(open(os.path.join(ROOT, "reference", "body_comp_default_build.bytes"), "rb").read())
atlas = Image.open(os.path.join(ROOT, "reference", "body_comp_default_0.png")).convert("RGBA")
W, H = atlas.size
SYMS = sys.argv[1:] or ["snapto_mouth", "snapto_eyes", "snapto_headshape", "leg", "foot", "leg_skin",
                        "arm_sleeve", "arm_lower", "cuff", "hand_paint", "arm_upper", "snapto_cheek", "snapto_headfx"]
for nm in SYMS:
    ss = [x for x in gb.symbols if gb.strings.get(x.hash) == nm]
    if not ss:
        print("MISSING", nm); continue
    s = ss[0]
    imgs = []
    for i, f in enumerate(s.frames):
        box = f.compute_box(W, H) if False else None
        u0, v0, u1, v1 = f.uvbox
        x0, y0, x1, y1 = int(round(u0 * W)), int(round(v0 * H)), int(round(u1 * W)), int(round(v1 * H))
        if x1 <= x0: x1 = x0 + 1
        if y1 <= y0: y1 = y0 + 1
        cr = atlas.crop((x0, y0, x1, y1))
        cr.save(os.path.join(OUT, f"{nm}_{i}.png"))
        imgs.append((i, cr, f.bounds, f.duration))
    # 预览表：每格 96x96 透明棋盘
    cols = min(10, len(imgs)); rows = (len(imgs) + cols - 1) // cols
    cell = 110
    sheet = Image.new("RGB", (cols * cell, rows * cell), (60, 66, 72))
    d = ImageDraw.Draw(sheet)
    for k, (i, cr, bd, dur) in enumerate(imgs):
        r, c = divmod(k, cols)
        t = cr.copy(); t.thumbnail((96, 96), Image.LANCZOS)
        sheet.paste(t, (c * cell + (cell - t.size[0]) // 2, r * cell + 14 + (96 - t.size[1]) // 2), t)
        d.text((c * cell + 2, r * cell + 1), f"#{i} {cr.size[0]}x{cr.size[1]}", fill=(255, 255, 0))
    sheet.save(os.path.join(OUT, f"_sheet_{nm}.png"))
    print(nm, "frames", len(imgs), "sizes", sorted(set((c.size[0], c.size[1]) for _, c, _, _ in imgs))[:6], "pivot(bounds ctr,u):", [(i, round(bd[0], 1), round(bd[1], 1)) for i, _, bd, _ in imgs[:4]])