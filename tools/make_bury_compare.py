# -*- coding: utf-8 -*-
"""生成 bury_dupe 精修版 原版/自制 关键帧并排对照图。"""
import os
from PIL import Image, ImageDraw
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
ours = os.path.join(ROOT, "work", "preview_all", "bury", "bury_dupe.webp")
orig = os.path.join(ROOT, "work", "preview_orig", "bury", "bury_dupe.webp")
want = [0, 8, 14, 20, 26, 36, 44, 52, 58, 70, 80, 91]
tw, th = 220, 285
sh = Image.new("RGB", (len(want) * tw, 2 * th + 44), (38, 42, 47))
d = ImageDraw.Draw(sh)
for r, (tag, path, lab) in enumerate([("orig", orig, "ORIG"), ("ours", ours, "OURS")]):
    im = Image.open(path)
    for k, i in enumerate(want):
        im.seek(min(i, im.n_frames - 1))
        f = im.convert("RGBA"); bg = Image.new("RGB", f.size, (38, 42, 47)); bg.paste(f, (0, 0), f)
        bg = bg.resize((tw, th), Image.LANCZOS)
        x = k * tw; y = 22 + r * (th + 22)
        sh.paste(bg, (x, y))
        d.text((x + 4, 4 if r == 0 else 22 + th + 4), f"{lab} f{i}", fill=(255, 230, 90) if r == 0 else (120, 220, 255))
sh.save(os.path.join(ROOT, "work", "art", "_chk_bury", "final_compare.jpg"), quality=88)
print("saved final_compare.jpg", sh.size)