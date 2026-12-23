# -*- coding: utf-8 -*-
"""导入 Gemini 生成的 Claude 角色 GIF：去棋盘格背景 + 去残渣 + 统一身高对齐。

支持任意原始画布尺寸（如 640x360 或 360x640），最终统一输出 640x360 透明底 GIF。

用法：
  python import_gemini_claude_gif.py <src.gif> <out.gif> [--target-h 282] [--center-x 322] [--foot-y 320]
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_claude_library import save_transparent_gif, TW, TH, FOOT_Y, CENTER_X, TARGET_H


def cut_fake_bg_any(rgb):
    """通用尺寸版假透明底（浅色棋盘格/白灰）去除；不写死画布尺寸。"""
    a = rgb.astype(int)
    mn = a.min(2)
    mx = a.max(2)
    cand = ((mn >= 195) & ((mx - mn) <= 38)).astype(np.uint8) * 255
    border = np.concatenate([cand[0], cand[-1], cand[:, 0], cand[:, -1]])
    if (border == 255).mean() < 0.35:
        return rgb, np.full(rgb.shape[:2], 255, np.uint8)
    m = Image.fromarray(cand, "L").filter(ImageFilter.MinFilter(5))
    H, W = cand.shape
    for x in range(0, W, 4):
        for y in (0, H - 1):
            if m.getpixel((x, y)) == 255:
                ImageDraw.floodfill(m, (x, y), 128)
    for y in range(0, H, 4):
        for x in (0, W - 1):
            if m.getpixel((x, y)) == 255:
                ImageDraw.floodfill(m, (x, y), 128)
    bg = np.array(m) == 128
    bg = (np.array(Image.fromarray((bg * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(5))) > 0) & (cand > 0)
    out = rgb.copy()
    out[bg] = 0
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    return out, alpha


def keep_main_component(frame):
    """只保留与人物中心连通的前景，去掉棋盘格抠图残留的零碎杂点。"""
    arr = np.array(frame)
    alpha = arr[..., 3]
    H, W = alpha.shape
    m = np.where(alpha > 24, 255, 0).astype(np.uint8)
    ys, xs = np.where(alpha > 128)
    if len(xs) == 0:
        return frame
    d = (xs - W / 2.0) ** 2 + (ys - H / 2.0) ** 2
    i = int(d.argmin())
    mi = Image.fromarray(m, "L").copy()
    ImageDraw.floodfill(mi, (int(xs[i]), int(ys[i])), 128, thresh=0)
    keep = np.array(mi) == 128
    out = arr.copy()
    out[~keep, 3] = 0
    return Image.fromarray(out, "RGBA")


def load_and_clean(src, duration=None):
    im = Image.open(src)
    duration = duration or im.info.get("duration", 100)
    frames = []
    for i in range(im.n_frames):
        im.seek(i)
        rgb, alpha = cut_fake_bg_any(np.array(im.convert("RGB")))
        fr = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
        frames.append(keep_main_component(fr))
    return frames, duration


def align_frames(frames, target_h, center_x, foot_y):
    """用所有帧的并集包围盒做整体统一缩放与位移，输出 640x360，避免逐帧抖动。"""
    mask = np.zeros_like(np.array(frames[0])[..., 3], dtype=bool)
    heights = []
    for fr in frames:
        a = np.array(fr)[..., 3] > 40
        mask |= a
        ys, xs = np.where(a)
        if len(ys):
            heights.append(int(ys.max() - ys.min() + 1))
    ys, xs = np.where(mask)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    src_h = max(1, int(np.median(heights))) if heights else (y1 - y0)
    scale = target_h / float(src_h)
    crop0 = frames[0].crop((x0, y0, x1, y1))
    nw = max(1, int(round(crop0.width * scale)))
    nh = max(1, int(round(crop0.height * scale)))
    # 若缩放后超出画布，则按画布限制缩小（防止极端姿势出血）
    fit = min(1.0, (TW - 8) / float(nw), (TH - 8) / float(nh))
    if fit < 1.0:
        nw = max(1, int(round(nw * fit)))
        nh = max(1, int(round(nh * fit)))
        scale *= fit
    dx = int(round(center_x - nw / 2.0))
    dy = int(round(foot_y - nh))
    out = []
    for fr in frames:
        crop = fr.crop((x0, y0, x1, y1)).resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
        canvas.alpha_composite(crop, (dx, dy))
        out.append(canvas)
    return out, scale


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--target-h", type=int, default=TARGET_H)
    ap.add_argument("--center-x", type=int, default=CENTER_X)
    ap.add_argument("--foot-y", type=int, default=FOOT_Y)
    ap.add_argument("--duration", type=int, default=0)
    ap.add_argument("--preview", default="")
    a = ap.parse_args()
    frames, duration = load_and_clean(a.src, a.duration or None)
    aligned, scale = align_frames(frames, a.target_h, a.center_x, a.foot_y)
    save_transparent_gif(aligned, a.out, duration=duration)
    print(f"wrote {a.out}: {len(aligned)} frames, {duration}ms, scale={scale:.3f}")
    if a.preview:
        n = len(aligned)
        idxs = [0, n // 3, (2 * n) // 3, max(0, n - 1)]
        sheet = Image.new("RGB", (320 * 4, 180), (235, 235, 235))
        for j, i in enumerate(idxs):
            bg = Image.new("RGBA", (320, 180), (235, 235, 235, 255))
            bg.alpha_composite(aligned[i].resize((320, 180), Image.Resampling.LANCZOS))
            sheet.paste(bg.convert("RGB"), (j * 320, 0))
        sheet.save(a.preview, quality=92)
        print("preview ->", a.preview)


if __name__ == "__main__":
    main()