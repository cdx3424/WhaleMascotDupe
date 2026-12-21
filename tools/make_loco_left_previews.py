# -*- coding: utf-8 -*-
"""生成 loco 向左方向（游戏运行时同一 clip + FlipX）的整页镜像对比图。
只做水平镜像，不改变帧数；用于画廊里核对往左翻越/攀爬方向与根位移。"""
import os
from PIL import Image, ImageSequence

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
OURS = os.path.join(ROOT, "work", "preview_current", "ours", "pending")
ORIG = os.path.join(ROOT, "work", "preview_orig", "loco")


def mirror_webp(src, dst):
    im = Image.open(src)
    frames = []
    for f in ImageSequence.Iterator(im):
        rgba = f.convert("RGBA").transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        frames.append(rgba)
    durations = []
    im.seek(0)
    for i in range(im.n_frames):
        im.seek(i)
        durations.append(im.info.get("duration", 100))
    frames[0].save(dst, format="webp", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, quality=82, method=4)


if __name__ == "__main__":
    for pi in (3, 4, 5, 6, 7):
        mirror_webp(os.path.join(OURS, "loco__loco_new__p%d.webp" % pi),
                    os.path.join(OURS, "loco__loco_new__p%d_left.webp" % pi))
        mirror_webp(os.path.join(ORIG, "loco_new__p%d.webp" % pi),
                    os.path.join(ORIG, "loco_new__p%d_left.webp" % pi))
        print("mirrored p%d" % pi)