# -*- coding: utf-8 -*-
"""Claude 2D 剪纸部件待机测试：自动切片 + 拼装 + 呼吸/眨眼/发丝摇摆 30 帧透明 GIF。"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_claude_library import save_transparent_gif

PARTS = r"D:\aiwork\queyang\素材库\claude_2d_parts"
CUT = os.path.join(ROOT, "work", "claude_2d_cut")
PREV = os.path.join(ROOT, "work", "preview_all")

W, H = 640, 360
CX, FOOT = 322, 320
SB, SH = 0.285, 0.30
N = 30


def cutim(name):
    return Image.open(os.path.join(CUT, name)).convert("RGBA")


def bboxcrop(im):
    a = np.array(im)
    al = a[..., 3]
    ys, xs = np.where(al > 16)
    return im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))


def sc(im, s):
    return im.resize((max(1, int(round(im.width * s))), max(1, int(round(im.height * s)))), Image.LANCZOS)


# 预加载部件（按统一比例缩放）
back_hair = sc(cutim("head_05.png"), SH)
mid_hair = sc(cutim("head_04.png"), SH)
dress = sc(bboxcrop(Image.open(os.path.join(PARTS, "04_连衣裙与鞋子.png")).convert("RGBA")), SB)
side_l = sc(cutim("head_02.png"), SH)
side_r = sc(ImageOps.mirror(cutim("head_03.png")), SH)
head = sc(cutim("head_00.png"), SH)
bangs = sc(cutim("head_01.png"), SH)
flower = sc(cutim("head_07.png"), SH * 1.05)
earring = sc(cutim("head_06.png"), SH)
book = bboxcrop(Image.open(os.path.join(PARTS, "01_棕色花纹书.png")).convert("RGBA"))
book = sc(book, 64.0 / book.height)
arm_l = sc(cutim("arm_07.png"), SB)
arm_r = ImageOps.mirror(arm_l)

# 底色采样（眨眼替换用：取脸部浅肤色区域的中位数）
BG = Image.new("RGBA", (W, H), (0, 0, 0, 0))
BG.alpha_composite(head, (int(CX - head.width / 2), 34))
pix = np.array(BG.crop((300, 82, 346, 108)))[..., :3].reshape(-1, 3)
light = pix[pix.min(1) > 190]
SKIN = tuple(int(v) for v in np.median(light, axis=0))

bk_x = int(CX - book.width / 2)
bk_y = 166


def xf(im, dx=0.0, dy=0.0, angle=0.0):
    """亚像素平移 + 小角度旋转，保证每一帧都不同（避免 GIF 被合并帧）。"""
    pad = 6
    big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(im, (pad, pad))
    if abs(angle) > 1e-6:
        big = big.rotate(angle, resample=Image.BICUBIC, center=(big.width / 2, big.height / 2))
    big = big.transform(big.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.BICUBIC)
    return big, pad


def put(c, im, x, y, dx=0.0, dy=0.0, angle=0.0):
    o, pad = xf(im, dx, dy, angle)
    c.alpha_composite(o, (int(round(x - pad)), int(round(y - pad))))


# 书 + 双前臂合成为一组（一起漂移/微倾）
gx0 = bk_x - arm_l.width + 19
gy0 = bk_y
gw = (bk_x + book.width - 19 + arm_r.width) - gx0
gh = max(book.height, 30 + arm_l.height, 30 + arm_r.height)
grp = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
grp.alpha_composite(book, (bk_x - gx0, 0))
grp.alpha_composite(arm_l, (bk_x - arm_l.width + 19 - gx0, 30))
grp.alpha_composite(arm_r, (bk_x + book.width - 19 - gx0, 30))

hx = int(CX - head.width / 2)
hy = 34


def compose(i):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ph = 2.0 * math.pi * i / N
    by = 1.5 * math.sin(ph) + 0.35 * math.sin(2.0 * ph - 0.4)
    lag = math.sin(ph - 0.35)
    sway = math.sin(ph - 0.55)

    # 1 后层头发
    put(c, back_hair, CX - back_hair.width / 2, 42, dx=0.8 * math.sin(ph - 0.9), dy=1.1 * lag, angle=0.6 * math.sin(ph - 0.6))
    put(c, mid_hair, CX - mid_hair.width / 2, 28, dx=-0.5 * math.sin(ph - 0.7), dy=1.1 * math.sin(ph - 0.2), angle=-0.4 * math.sin(ph))
    # 2 连衣裙（脚底固定不浮动）
    c.alpha_composite(dress, (int(CX - dress.width / 2), int(FOOT - dress.height)))
    # 3 侧发在脸后
    put(c, side_l, CX - 49, 36, dx=1.2 * sway, dy=by * 0.9, angle=0.9 * sway)
    put(c, side_r, CX + 49 - side_r.width, 36, dx=-1.2 * sway, dy=by * 0.9, angle=-0.9 * sway)
    # 4 脸 + 眨眼（局部坐标叠加后整体微动）
    face = head.copy()
    if i in (18, 19, 20):
        ov = Image.new("RGBA", face.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        closed = i == 19
        for ex in (306, 342):
            ex -= hx
            ey = 89 - hy
            if closed:
                dr.ellipse((ex - 10, ey - 8, ex + 10, ey + 9), fill=SKIN + (255,))
                dr.arc((ex - 8, ey - 4, ex + 8, ey + 5), 15, 165, fill=(56, 34, 26, 255), width=2)
            elif i == 18:
                dr.ellipse((ex - 10, ey - 9, ex + 10, ey + 2), fill=SKIN + (255,))
            else:
                dr.ellipse((ex - 10, ey + 1, ex + 10, ey + 10), fill=SKIN + (255,))
        face.alpha_composite(ov)
    put(c, face, hx, hy, dy=by, angle=0.3 * math.sin(ph))
    # 5 刘海、花饰、耳坠
    put(c, bangs, CX - bangs.width / 2, 22, dy=by, angle=0.3 * math.sin(ph))
    put(c, flower, CX + 18, 42, dx=0.5 * sway, dy=by, angle=0.8 * math.sin(ph - 0.3))
    put(c, earring, CX + 38, 108, dx=1.6 * math.sin(ph - 0.8), dy=by, angle=2.2 * math.sin(ph - 0.9))
    # 6 书 + 前臂
    ay = 1.2 * math.sin(ph - 0.15)
    put(c, grp, gx0, gy0, dy=ay, angle=0.35 * math.sin(ph - 0.15))
    return c


def main():
    os.makedirs(PREV, exist_ok=True)
    frames = [compose(i) for i in range(N)]
    out = os.path.join(PREV, "claude2d_idle_test.gif")
    save_transparent_gif(frames, out, duration=100)
    print("wrote", out, os.path.getsize(out))

    # 关键帧预览
    idxs = [0, 8, 12, 19, 24]
    tw, th = 320, 180
    sheet = Image.new("RGB", (tw * len(idxs), th), (38, 40, 46))
    for j, idx in enumerate(idxs):
        bg = Image.new("RGBA", (tw, th), (48, 50, 58, 255))
        bg.alpha_composite(frames[idx].resize((tw, th), Image.LANCZOS))
        sheet.paste(bg.convert("RGB"), (j * tw, 0))
    prev = os.path.join(PREV, "claude2d_idle_preview.jpg")
    sheet.save(prev, quality=93)
    print("preview", prev, "skin", SKIN)


if __name__ == "__main__":
    main()