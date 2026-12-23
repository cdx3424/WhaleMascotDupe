# -*- coding: utf-8 -*-
"""把 Easy-Peasy 生成的 512x512「抱小动物」透明 GIF 转成游戏用的 640x360 DeepSeek 素材。"""
import os
import shutil
import sys

import numpy as np
from PIL import Image

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_claude_library import save_transparent_gif

SRC = r"D:\aiwork\queyang\鲸鱼女仆_easy-peasy动画.gif"
OUT_LIB = os.path.join(ROOT, "gif_library", "deepseek", "07_情绪表达", "抱小动物.gif")
OUT_MAN = os.path.join(ROOT, "work", "gemini_gifs", "抱小动物.gif")
PREVIEW = os.path.join(ROOT, "work", "preview_all", "deepseek_hug_8frames.jpg")

TW, TH = 640, 360
CENTER_X = 322
FOOT_Y = 320
SCALE = 0.64


def main():
    src = Image.open(SRC)
    frames = []
    for i in range(src.n_frames):
        src.seek(i)
        fr = src.convert("RGBA")
        a = np.array(fr)
        ys, xs = np.where(a[..., 3] > 8)
        w = max(1, int(round(fr.width * SCALE)))
        h = max(1, int(round(fr.height * SCALE)))
        small = fr.resize((w, h), Image.Resampling.LANCZOS)
        sa = np.array(small)
        sys_, sxs = np.where(sa[..., 3] > 8)
        cx = (sxs.min() + sxs.max()) / 2.0
        bottom = sys_.max()
        canvas = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
        px = int(round(CENTER_X - cx))
        py = int(round(FOOT_Y - bottom))
        canvas.alpha_composite(small, (px, py))
        frames.append(canvas)
        print("frame", i, "src_bbox", (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())),
              "dst_bbox", (int(sxs.min() + px), int(sys_.min() + py), int(sxs.max() + px), int(sys_.max() + py)))
    save_transparent_gif(frames, OUT_LIB, duration=200)
    os.makedirs(os.path.dirname(OUT_MAN), exist_ok=True)
    shutil.copy2(OUT_LIB, OUT_MAN)
    print("wrote", OUT_LIB)
    print("wrote", OUT_MAN)

    # 预览：8 帧关键帧，加深色底
    cols = 4
    sheet = Image.new("RGB", (cols * 320, 2 * 210), (38, 40, 46))
    for i, fr in enumerate(frames):
        bg = Image.new("RGBA", fr.size, (38, 40, 46, 255))
        bg.alpha_composite(fr)
        bg = bg.convert("RGB").resize((320, 180), Image.Resampling.LANCZOS)
        sheet.paste(bg, ((i % cols) * 320, (i // cols) * 210))
    sheet.save(PREVIEW, quality=92)
    print("preview", PREVIEW)


if __name__ == "__main__":
    main()