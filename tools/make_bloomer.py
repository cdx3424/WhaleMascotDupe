# -*- coding: utf-8 -*-
"""去掉裙子后，给躯干素材补一块白色南瓜短裤（衔接躯干下摆与两条腿的袜口）。
输出: work/art/part_torso_bloomer.png (704x832 RGBA)
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
ART = os.path.join(ROOT, "work", "art")
OUT = os.path.join(ART, "part_torso_bloomer.png")

W, H = 704, 832
# 南瓜裤形状：上缘被上衣/围裙下摆盖住(y~630)，下缘两个圆鼓鼓的裤腿口，盖住腿袜口上沿
# 左腿袜口 x235..275@y715, 右腿(镜像落位) x355..433@y723
m = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(m)
d.ellipse((250, 628, 430, 706), fill=255)      # 胯部主体
d.ellipse((246, 660, 350, 724), fill=255)      # 左裤腿鼓包
d.ellipse((330, 660, 434, 728), fill=255)      # 右裤腿鼓包


def dilate(mask, r):
    return mask.filter(ImageFilter.MaxFilter(2 * r + 1))


def erode(mask, r):
    return mask.filter(ImageFilter.MinFilter(2 * r + 1))


a = np.array(m) > 127
outline = (np.array(dilate(m, 3)) > 127) & (~a)
inner_line = (np.array(erode(m, 6)) > 127) & a   # 内部留白线边缘
arr = np.zeros((H, W, 4), np.uint8)
arr[a] = (244, 240, 240, 255)             # 奶白
arr[outline] = (86, 98, 146, 255)         # 藏蓝描边（比裙摆稍浅）
# 裤腿口褶边：底部两条弧线（压暗一点点的蓝灰线）
img = Image.fromarray(arr, "RGBA")
d2 = ImageDraw.Draw(img)
d2.arc((262, 680, 348, 722), 20, 160, fill=(176, 180, 200, 255), width=3)
d2.arc((338, 682, 424, 726), 20, 160, fill=(176, 180, 200, 255), width=3)
# 中缝
d2.line((340, 668, 340, 704), fill=(176, 180, 200, 255), width=3)

# 叠到底图 12.png 之上（文字说明：先画裤子，再把原躯干盖回去，围裙下摆不被盖掉）
base = Image.open(os.path.join(r"C:\Users\17563\Pictures", "12.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
res = Image.alpha_composite(img, base)
res.save(OUT)
print("saved", OUT)
# 检查图：淡色底合成看效果
chk = Image.new("RGBA", (W, H), (235, 235, 240, 255))
chk = Image.alpha_composite(chk, res)
chk.crop((180, 560, 520, 760)).resize((680, 400)).convert("RGB").save(os.path.join(ART, "_chk_bury", "bloomer_chk.jpg"), quality=90)