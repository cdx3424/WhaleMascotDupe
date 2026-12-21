# -*- coding: utf-8 -*-
"""把整头素材拆成两层：
   part_head_front.png —— 脸 + 刘海 + 头顶头发 + 头饰/鲸鱼耳（下颌线以上），画在衣服之上
   part_hair_back.png  —— 下颌线以下的整圈头发（从最左到最右全宽），画在最后面、所有东西之下

分界：沿下巴/脸颊轮廓底部取一条线，往左右两侧水平延伸到底（画布 x 68..617）。
皮肤像素永远进 front 层。
"""
import os
import numpy as np
from PIL import Image

A = r"D:\aiwork\queyang\AiMascotDupes\work\art"
SRC = os.path.join(A, "part_head_try1.png")


def is_skin(rgb):
    # 皮肤是粉暖色：红>185 且 红明显大于蓝（排除白色蕾丝/头饰：白的三通道相近）
    r, g, b = rgb[..., 0].astype(int), rgb[..., 1].astype(int), rgb[..., 2].astype(int)
    return (r > 185) & (r - b >= 18) & (g > 140)


def main():
    im = Image.open(SRC).convert("RGBA")
    W, H = im.size
    arr = np.array(im)
    a = arr[..., 3] > 16
    skin = is_skin(arr) & a
    skin[:300, :] = False            # 只认脸部下半区（避免头饰/耳朵里的暖色被当成皮肤）
    # 只保留最大连通块（脸），去掉零散噪点
    from PIL import ImageFilter
    lab = np.array(Image.fromarray((skin * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))) > 127

    # 1) 每列皮肤最低点 = 下巴/脸颊轮廓线
    ys = np.arange(H)[:, None]
    skin_max = np.where(skin, ys, -1).max(axis=0).astype(float)
    cols = np.nonzero(skin_max >= 0)[0]
    xL, xR = cols.min(), cols.max()
    cut = np.full(W, -1.0)
    cut[xL:xR + 1] = skin_max[xL:xR + 1]
    # 轮廓线内部小缺口用相邻列插值
    for x in range(xL + 1, xR):
        if cut[x] < 0:
            cut[x] = 0.5 * (cut[x - 1] + cut[x + 1]) if cut[x - 1] >= 0 else np.nan
    cut[xL:xR + 1] = np.interp(np.arange(xL, xR + 1), cols, skin_max[cols])
    # 2) 左右两侧：用脸颊外缘高度水平延伸到底
    cut[:xL] = cut[xL]
    cut[xR + 1:] = cut[xR]

    back_mask = a & (~skin) & (ys > cut[None, :])
    front_mask = a & (~back_mask)

    front = arr.copy(); front[~front_mask] = 0
    back = arr.copy(); back[~back_mask] = 0
    Image.fromarray(front, "RGBA").save(os.path.join(A, "part_head_front.png"))
    Image.fromarray(back, "RGBA").save(os.path.join(A, "part_hair_back.png"))

    # 检查图
    bgc = (110, 120, 125, 255)
    def onbg(ar):
        b = Image.new("RGBA", (W, H), bgc); b.alpha_composite(Image.fromarray(ar, "RGBA")); return b.convert("RGB")
    dbg = onbg(arr).convert("RGBA")
    ov = np.array(dbg)
    ov[back_mask, :3] = (ov[back_mask, :3] * 0.45 + np.array([255, 40, 40]) * 0.55).astype(np.uint8)
    dbg = Image.fromarray(ov, "RGBA")
    crop = (60, 330, 630, 515)
    w, h = crop[2] - crop[0], crop[3] - crop[1]
    sheet = Image.new("RGB", (w * 3 + 20, h), (30, 30, 30))
    sheet.paste(onbg(front).crop(crop), (0, 0))
    sheet.paste(onbg(back).crop(crop), (w + 10, 0))
    sheet.paste(dbg.convert("RGB").crop(crop), (w * 2 + 20, 0))
    sheet = sheet.resize((int(sheet.size[0] * 1.9), int(sheet.size[1] * 1.9)), Image.LANCZOS)
    sheet.save(os.path.join(A, "_chk_hair_split.png"))
    print("face x range", xL, xR, "cut at edges: L", cut[xL], "R", cut[xR])
    fb = np.nonzero(front_mask.any(0))[0][[0, -1]], np.nonzero(front_mask.any(1))[0][[0, -1]]
    bb = np.nonzero(back_mask.any(0))[0][[0, -1]], np.nonzero(back_mask.any(1))[0][[0, -1]]
    print("front bbox x", fb[0], "y", fb[1]); print("back  bbox x", bb[0], "y", bb[1], "px", int(back_mask.sum()))


if __name__ == "__main__":
    main()