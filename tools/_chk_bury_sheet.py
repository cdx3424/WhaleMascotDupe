# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw
import os
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
OUT = os.path.join(ROOT, "work", "art", "_chk_bury")
os.makedirs(OUT, exist_ok=True)
for p, tag in [(r"work\preview_all\bury\bury_dupe.webp", "ours"), (r"work\preview_orig\bury\bury_dupe.webp", "orig")]:
    fp = os.path.join(ROOT, p)
    im = Image.open(fp)
    n = im.n_frames
    print(p, im.size, n, im.info.get("duration"))
    pick = [0, 8, 14, 20, 28, 34, 40, 48, 56, 64, 72, 80, 86, min(91, n - 1)]
    pick = [i for i in pick if i < n]
    cols = 7
    cw, ch = im.size
    rows = (len(pick) + cols - 1) // cols
    sh = Image.new("RGB", (cols * cw, rows * ch), (40, 44, 48))
    d = ImageDraw.Draw(sh)
    for k, i in enumerate(pick):
        im.seek(i)
        f = im.convert("RGBA")
        bg = Image.new("RGB", f.size, (40, 44, 48))
        bg.paste(f, (0, 0), f)
        x, y = (k % cols) * cw, (k // cols) * ch
        sh.paste(bg, (x, y))
        d.text((x + 4, y + 4), f"f{i}", fill=(255, 255, 0))
    sh.save(os.path.join(OUT, f"{tag}_sheet.png"))
    im.seek(0)