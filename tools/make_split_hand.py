# -*- coding: utf-8 -*-
"""把 17.png 拆出的前臂素材再拆成：袖子(含袖口荷叶边) 与 手掌。
输出画布素材(704x832, 与 17.png 同坐标):
  work/art/p17_sleeveL_canvas.png / p17_sleeveR_canvas.png
  work/art/p17_handL_canvas.png   / p17_handR_canvas.png
手掌区域按画布坐标多边形截取（沿袖口白荷叶边内缘切），保证整只手掌完整、无透明洞。
"""
from PIL import Image, ImageDraw
import numpy as np

ART = r"D:\aiwork\queyang\AiMascotDupes\work\art"

POLY = {
    "L": [(82, 582), (118, 584), (129, 580), (134, 583), (135, 590), (141, 596), (145, 606), (151, 617), (124, 620), (100, 610), (84, 598)],
    "R": [(558, 554), (586, 559), (590, 574), (587, 584), (577, 596), (560, 604), (534, 605), (533, 599), (546, 589), (553, 575), (555, 563)],
}


def split_one(side, src_name, out_sleeve, out_hand):
    im = Image.open(f"{ART}/{src_name}").convert("RGBA")
    a = np.array(im)
    poly = Image.new("L", im.size, 0)
    ImageDraw.Draw(poly).polygon(POLY[side], fill=255)
    pm = np.array(poly) > 0
    alpha = a[..., 3] > 20
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    white = (np.minimum(np.minimum(r, g), b) > 190) & (np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) < 18)
    mask = pm & alpha
    cand = mask & (~white)
    # 手掌内部被肤色包围的白色高光填回来；贴着多边形边界/开口的白色袖口荷叶边留在袖子上
    H, W = cand.shape
    from collections import deque
    outside = np.zeros_like(cand); dq = deque()
    for x in range(W):
        for y in (0, H - 1):
            if not cand[y, x] and not outside[y, x]: outside[y, x] = True; dq.append((y, x))
    for y in range(H):
        for x in (0, W - 1):
            if not cand[y, x] and not outside[y, x]: outside[y, x] = True; dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for ny, nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if 0 <= ny < H and 0 <= nx < W and not cand[ny, nx] and not outside[ny, nx]:
                outside[ny, nx] = True; dq.append((ny, nx))
    hand = cand | (mask & ~outside)
    # 把多边形外紧邻的残留肤色/描边并回手掌，避免袖口处出现一小条皮肤
    def dil(m, n):
        o = m.copy()
        for _ in range(n):
            g2 = o.copy()
            g2[1:, :] |= o[:-1, :]; g2[:-1, :] |= o[1:, :]; g2[:, 1:] |= o[:, :-1]; g2[:, :-1] |= o[:, 1:]
            g2[1:, 1:] |= o[:-1, :-1]; g2[:-1, :-1] |= o[1:, 1:]; g2[1:, :-1] |= o[:-1, 1:]; g2[:-1, 1:] |= o[1:, :-1]
            o = g2
        return o
    near = dil(hand, 10) & alpha
    skinish = alpha & (r - b > 12) & (r > 150) & (g > 90)
    hand = hand | (near & skinish)
    sleeve = alpha & (~hand)
    ho = a.copy(); ho[~hand, 3] = 0
    so = a.copy(); so[~sleeve, 3] = 0
    Image.fromarray(ho).save(out_hand)
    Image.fromarray(so).save(out_sleeve)
    print(src_name, "hand px", int(hand.sum()), "bbox", Image.fromarray(ho).getchannel("A").getbbox(),
          "| sleeve px", int(sleeve.sum()), "bbox", Image.fromarray(so).getchannel("A").getbbox())


split_one("L", "aug_foreL_canvas.png", f"{ART}/p17_sleeveL_canvas.png", f"{ART}/p17_handL_canvas.png")
split_one("R", "aug_foreR_canvas.png", f"{ART}/p17_sleeveR_canvas.png", f"{ART}/p17_handR_canvas.png")