# -*- coding: utf-8 -*-
"""生成《背面跳_抓梯.gif》：梯子/消防杆之间跳跃用的背面→背面跳跃动画。

复用《抓杆过渡_站到背爬.gif》第 12~23 帧的完全背面抓梯姿态，
逐帧做“蓄力下压 → 蹬起上升 → 最高点收腿 → 下落 → 落地缓冲 → 回抓稳”的垂直弹跳效果，
输出 18 帧 640x360 纯白底 GIF，由 build_extra_packs.py 的 ladder_back_jump kind 打包。
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from build_extra_packs import cut_fake_bg  # noqa: E402

BASE = os.path.join(ROOT, "work", "gemini_gifs")
SRC = os.path.join(BASE, "抓杆过渡_站到背爬.gif")
OUT = os.path.join(BASE, "背面跳_抓梯.gif")
CHECK = os.path.join(BASE, "_chk_back_jump.jpg")


def build():
    im = Image.open(SRC)
    raw = {}
    for i in range(im.n_frames):
        im.seek(i)
        rgb, alpha = cut_fake_bg(np.array(im.convert("RGB")))
        raw[i] = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")

    # 18 帧：蓄力下压 -> 蹬起上升 -> 最高点收腿 -> 下落 -> 落地缓冲 -> 回抓稳
    idx = [12, 13, 14, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 12, 13, 14, 15]
    dy = [0, 0, 0, 1, 0, -8, -19, -30, -36, -40, -39, -31, -20, -10, -4, 2, 0, 0]
    sy = [1.0, 1.0, 0.99, 0.93, 0.95, 1.02, 1.04, 1.03, 1.0, 0.95, 0.94, 0.97, 1.0, 1.02, 1.03, 0.92, 0.97, 1.0]
    sx = [1.0, 1.0, 1.0, 1.03, 1.02, 0.98, 0.97, 0.98, 1.0, 1.03, 1.03, 1.01, 1.0, 1.0, 0.98, 1.03, 1.01, 1.0]

    W, H = 640, 360
    frames = []
    for k in range(len(idx)):
        f = raw[idx[k]]
        arr = np.array(f)
        ys, xs = np.where(arr[..., 3] > 8)
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        crop = f.crop((x0, y0, x1, y1))
        cw, ch = crop.size
        nw = max(1, int(round(cw * sx[k])))
        nh = max(1, int(round(ch * sy[k])))
        crop2 = crop.resize((nw, nh), Image.LANCZOS)
        cx = (x0 + x1) / 2.0
        foot_y = y1 + dy[k]
        canvas = Image.new("RGBA", (W, H), (255, 255, 255, 255))
        canvas.alpha_composite(crop2, (int(round(cx - nw / 2.0)), int(round(foot_y - nh))))
        frames.append(canvas.convert("RGB"))

    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=100, loop=0, optimize=False)

    sel = [0, 3, 5, 7, 9, 10, 12, 14, 15, 17]
    W2, H2 = 320, 180
    sheet = Image.new("RGB", (W2 * 5, H2 * 2), (190, 190, 190))
    for k, i in enumerate(sel):
        fr = Image.open(OUT)
        fr.seek(i)
        t = fr.convert("RGB").resize((W2, H2), Image.LANCZOS)
        ImageDraw.Draw(t).text((6, 6), str(i), fill=(255, 0, 0))
        sheet.paste(t, ((k % 5) * W2, (k // 5) * H2))
    sheet.save(CHECK, quality=92)
    print("saved", OUT, len(frames), "frames", Image.open(OUT).size)


if __name__ == "__main__":
    build()