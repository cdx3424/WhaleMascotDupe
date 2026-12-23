# -*- coding: utf-8 -*-
"""把下载的 Claude 橙发少女拥抱 GIF 转成游戏用 640x360 透明素材（并保存一份镜像素材）。"""
import os
import sys

import numpy as np
from PIL import Image, ImageOps

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_claude_library import save_transparent_gif

SRC = r"C:\Users\17563\Downloads\橙发少女温柔拥抱动画.gif"
OUT_DIR = os.path.join(ROOT, "gif_library", "claude", "07_情绪表达")
OUT = os.path.join(OUT_DIR, "抱小动物.gif")
OUT_MIRROR = os.path.join(OUT_DIR, "抱小动物_镜像.gif")
PREVIEW = os.path.join(ROOT, "work", "preview_all", "claude_hug_preview.jpg")

TW, TH = 640, 360
CENTER_X = 322
FOOT_Y = 320
TARGET_H = 281.0


def main():
    src = Image.open(SRC)
    raw = []
    max_h = 1
    for i in range(src.n_frames):
        src.seek(i)
        fr = src.convert("RGBA")
        a = np.array(fr)
        ys, xs = np.where(a[..., 3] > 8)
        max_h = max(max_h, int(ys.max() - ys.min() + 1))
        raw.append(fr)
    scale = TARGET_H / float(max_h)
    frames = []
    for i, fr in enumerate(raw):
        w = max(1, int(round(fr.width * scale)))
        h = max(1, int(round(fr.height * scale)))
        small = fr.resize((w, h), Image.Resampling.LANCZOS)
        sa = np.array(small)
        ys, xs = np.where(sa[..., 3] > 8)
        cx = (xs.min() + xs.max()) / 2.0
        bottom = ys.max()
        canvas = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
        px = int(round(CENTER_X - cx))
        py = int(round(FOOT_Y - bottom))
        canvas.alpha_composite(small, (px, py))
        frames.append(canvas)
        print("frame", i, "bbox", (int(xs.min() + px), int(ys.min() + py), int(xs.max() + px), int(ys.max() + py)))
    os.makedirs(OUT_DIR, exist_ok=True)
    save_transparent_gif(frames, OUT, duration=180)
    print("wrote", OUT, "scale", round(scale, 4), "frames", len(frames))

    # 镜像素材（仅供素材库/预览；游戏内由 Facing.FlipX 实时镜像）
    mirror = [ImageOps.mirror(f) for f in frames]
    save_transparent_gif(mirror, OUT_MIRROR, duration=180)
    print("wrote", OUT_MIRROR)

    # 预览：上排朝右，下排朝左
    cols = len(frames)
    cw, ch = 220, 200
    sheet = Image.new("RGB", (cols * cw, 2 * ch), (38, 40, 46))
    for row, seq in enumerate((frames, mirror)):
        for i, fr in enumerate(seq):
            bg = Image.new("RGBA", (TW, TH), (38, 40, 46, 255))
            bg.alpha_composite(fr)
            bg = bg.convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
            sheet.paste(bg, (i * cw, row * ch))
    sheet.save(PREVIEW, quality=92)
    print("preview", PREVIEW)


if __name__ == "__main__":
    main()