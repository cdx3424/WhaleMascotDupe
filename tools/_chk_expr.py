# -*- coding: utf-8 -*-
"""检查表情贴片：裁剪区 bbox、叠到无五官底图上的效果。"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
D = os.path.join(ROOT, "work", "art", "expr")
files = ["gen_eyes_shut.png", "gen_mouth_smile.png", "gen_mouth_cough.png", "gen_mouth_grit.png", "gen_mouth_flat.png"]
base = Image.open(os.path.join(D, "gen_head_base.png")).convert("RGBA")
# 清理全画布背景杂散：只看 alpha>25 的连通 & bbox
def bbox25(im):
    a = np.array(im.convert("RGBA"))[..., 3]
    ys, xs = np.nonzero(a > 25)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else None
crop = (120, 240, 580, 430)
cols = len(files) + 1
cw, ch = crop[2] - crop[0], crop[3] - crop[1]
sheet = Image.new("RGB", (cols * cw, ch * 2 + 40), (235, 238, 240))
d = ImageDraw.Draw(sheet)
# 第一行：贴片本身（白底） 第二行：叠到 base 上
for i, f in enumerate(files):
    im = Image.open(os.path.join(D, f)).convert("RGBA")
    bb = bbox25(im)
    print(f, "bbox(a>25)=", bb, "alpha>25 px=", int((np.array(im)[..., 3] > 25).sum()))
    # 行1
    cr = im.crop(crop); bg = Image.new("RGBA", cr.size, (235, 238, 240, 255)); bg.alpha_composite(cr)
    sheet.paste(bg.convert("RGB"), (i * cw, 20)); d.text((i * cw + 4, 4), f, fill=(0, 0, 0))
    # 行2
    comp = base.copy(); comp.alpha_composite(im)
    cr2 = comp.crop(crop); bg2 = Image.new("RGBA", cr2.size, (235, 238, 240, 255)); bg2.alpha_composite(cr2)
    sheet.paste(bg2.convert("RGB"), (i * cw, ch + 40)); d.text((i * cw + 4, ch + 24), f + " on base", fill=(0, 0, 0))
# 最后一列：原图 head_front
orig = Image.open(os.path.join(ROOT, "work", "art", "part_head_front.png")).convert("RGBA").crop(crop)
bgo = Image.new("RGBA", orig.size, (235, 238, 240, 255)); bgo.alpha_composite(orig)
sheet.paste(bgo.convert("RGB"), (len(files) * cw, 20)); d.text((len(files) * cw + 4, 4), "orig head_front", fill=(0, 0, 0))
cr3 = Image.open(os.path.join(D, "gen_head_base.png")).convert("RGBA").crop(crop)
bg3 = Image.new("RGBA", cr3.size, (235, 238, 240, 255)); bg3.alpha_composite(cr3)
sheet.paste(bg3.convert("RGB"), (len(files) * cw, ch + 40)); d.text((len(files) * cw + 4, ch + 24), "gen_head_base", fill=(0, 0, 0))
sheet.save(os.path.join(D, "_chk_expr.jpg"), quality=88)
print("saved", sheet.size)