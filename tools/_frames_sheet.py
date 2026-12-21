# -*- coding: utf-8 -*-
"""从 webp 抽帧拼成小尺寸对照表（用于检查某次预览渲染）。用法: python _frames_sheet.py <webp> <out.jpg> [cols]"""
import sys, os
from PIL import Image, ImageDraw
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
src, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
im = Image.open(src if os.path.isabs(src) else os.path.join(ROOT, src))
n = im.n_frames
pick = [int(round(i * (n - 1) / 11.0)) for i in range(12)]
pick = sorted(set(pick))
cw, ch = im.size
tile_w = 250
tile_h = int(ch * tile_w / cw)
rows = (len(pick) + cols - 1) // cols
sh = Image.new("RGB", (cols * tile_w, rows * tile_h), (40, 44, 48))
d = ImageDraw.Draw(sh)
for k, i in enumerate(pick):
    im.seek(i)
    f = im.convert("RGBA")
    bg = Image.new("RGB", f.size, (40, 44, 48)); bg.paste(f, (0, 0), f)
    bg = bg.resize((tile_w, tile_h), Image.LANCZOS)
    x, y = (k % cols) * tile_w, (k // cols) * tile_h
    sh.paste(bg, (x, y)); d.text((x + 4, y + 3), f"f{i}", fill=(255, 255, 0))
op = out if os.path.isabs(out) else os.path.join(ROOT, out)
sh.save(op, quality=86); print("saved", op, sh.size, "n_frames", n)