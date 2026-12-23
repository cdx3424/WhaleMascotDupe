# -*- coding: utf-8 -*-
"""Seedance 绿幕 MP4 -> Claude 640x360 透明底 GIF（绿幕抠像 + 主连通域清理 + 统一身高/脚底对齐）。

用法:
  python seedance_to_claude_gif.py <src.mp4> <out.gif> [--frames 30] [--from 0] [--to 72]
      [--target-h 282] [--center-x 322] [--foot-y 320] [--duration 100] [--preview x.jpg]
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_claude_library import save_transparent_gif, TW, TH, FOOT_Y, CENTER_X, TARGET_H

FFMPEG = r"C:\Users\17563\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"


def keep_main_component(alpha, rgb):
    """只保留面积最大的前景连通域（人物主体），去掉绿幕残留的零碎噪点。"""
    from collections import deque
    m = alpha > 32
    H, W = m.shape
    visited = np.zeros_like(m, dtype=bool)
    best = None
    best_n = 0
    ys, xs = np.where(m)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if visited[sy, sx]:
            continue
        q = deque([(sy, sx)])
        visited[sy, sx] = True
        comp = [(sy, sx)]
        while q:
            y, x = q.popleft()
            if y > 0 and m[y - 1, x] and not visited[y - 1, x]:
                visited[y - 1, x] = True; q.append((y - 1, x)); comp.append((y - 1, x))
            if y + 1 < H and m[y + 1, x] and not visited[y + 1, x]:
                visited[y + 1, x] = True; q.append((y + 1, x)); comp.append((y + 1, x))
            if x > 0 and m[y, x - 1] and not visited[y, x - 1]:
                visited[y, x - 1] = True; q.append((y, x - 1)); comp.append((y, x - 1))
            if x + 1 < W and m[y, x + 1] and not visited[y, x + 1]:
                visited[y, x + 1] = True; q.append((y, x + 1)); comp.append((y, x + 1))
        if len(comp) > best_n:
            best_n = len(comp)
            best = comp
    out = np.zeros_like(alpha)
    if best:
        by, bx = zip(*best)
        out[np.array(by), np.array(bx)] = alpha[np.array(by), np.array(bx)]
    return out


def chroma_key_green(rgb, bg=(0, 255, 0), lo=28.0, hi=115.0):
    """按到背景色距离抠绿幕；边缘去绿溢色。"""
    a = rgb.astype(np.float32)
    bgv = np.array(bg, dtype=np.float32)
    d = np.sqrt(((a - bgv) ** 2).sum(2))
    alpha = np.clip((d - lo) / (hi - lo), 0.0, 1.0)
    alpha = (alpha * 255.0).astype(np.uint8)
    # 去绿溢色：绿色通道不超过红/蓝通道最大值太多
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    cap = np.maximum(r, b) + 18.0
    g2 = np.minimum(g, cap)
    out = np.stack([r, g2, b], axis=-1).clip(0, 255).astype(np.uint8)
    return out, alpha


def load_video_frames(src, fps=24):
    tmp = tempfile.mkdtemp(prefix="seedance_frames_")
    try:
        cmd = [FFMPEG, "-y", "-i", src, "-vf", f"fps={fps}", os.path.join(tmp, "f_%04d.png")]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        files = sorted(f for f in os.listdir(tmp) if f.endswith(".png"))
        frames = [Image.open(os.path.join(tmp, f)).convert("RGB") for f in files]
        return frames
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def clean_frames(src_rgb_frames):
    # 取首帧角落颜色作为绿幕基准
    corner = np.array(src_rgb_frames[0])[:8, :8].reshape(-1, 3)
    bg = tuple(int(v) for v in np.median(corner, axis=0))
    frames = []
    for im in src_rgb_frames:
        rgb, alpha = chroma_key_green(np.array(im), bg=bg)
        alpha = keep_main_component(alpha, rgb)
        # 轻微收缩边缘 1px 去掉绿边
        am = Image.fromarray(alpha, "L").filter(ImageFilter.MinFilter(3))
        alpha = np.array(am)
        frames.append(Image.fromarray(np.dstack([rgb, alpha]), "RGBA"))
    return frames, bg


def align_frames(frames, target_h, center_x, foot_y):
    """用所有帧的并集包围盒统一缩放/位移，脚底对齐 foot_y，人物整体居中。"""
    mask = np.zeros((TH, TW), bool)
    heights = []
    for fr in frames:
        a = fr.getchannel("A")
        # 每帧真实内容包围盒（先按原视频分辨率）
        arr = np.array(a)
        ys, xs = np.where(arr > 40)
        if len(ys):
            heights.append(int(ys.max() - ys.min() + 1))
        # 临时缩放用于并集统计在源分辨率下做
    # 在源分辨率统计并集 bbox
    src_w, src_h = frames[0].size
    um = np.zeros((src_h, src_w), bool)
    for fr in frames:
        um |= np.array(fr.getchannel("A")) > 40
    ys, xs = np.where(um)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    src_body_h = float(np.percentile(heights, 80)) if heights else float(y1 - y0)
    scale = target_h / max(1.0, src_body_h)
    nw = max(1, int(round((x1 - x0) * scale)))
    nh = max(1, int(round((y1 - y0) * scale)))
    fit = min(1.0, (TW - 8) / float(nw), (TH - 8) / float(nh))
    if fit < 1.0:
        nw = max(1, int(round(nw * fit)))
        nh = max(1, int(round(nh * fit)))
    dx = int(round(center_x - nw / 2.0))
    dy = int(round(foot_y - nh))
    out = []
    for fr in frames:
        crop = fr.crop((x0, y0, x1, y1)).resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
        canvas.alpha_composite(crop, (dx, dy))
        out.append(canvas)
    return out, scale, (x0, y0, x1, y1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--from", dest="start", type=int, default=0, help="起始源帧 (24fps)")
    ap.add_argument("--to", dest="end", type=int, default=-1, help="结束源帧(不含)，-1=全部")
    ap.add_argument("--target-h", type=int, default=TARGET_H)
    ap.add_argument("--center-x", type=int, default=CENTER_X)
    ap.add_argument("--foot-y", type=int, default=FOOT_Y)
    ap.add_argument("--duration", type=int, default=100)
    ap.add_argument("--preview", default="")
    a = ap.parse_args()

    all_frames = load_video_frames(a.src, fps=24)
    end = len(all_frames) if a.end < 0 else min(a.end, len(all_frames))
    seg = all_frames[a.start:end]
    if not seg:
        raise RuntimeError("empty segment")
    # 均匀抽 frames 帧
    if len(seg) >= a.frames:
        idxs = [int(round(i * (len(seg) - 1) / (a.frames - 1))) for i in range(a.frames)]
    else:
        idxs = [int(round(i * (len(seg) - 1) / (a.frames - 1))) for i in range(a.frames)]
    picked = [seg[i] for i in idxs]
    cleaned, bg = clean_frames(picked)
    aligned, scale, bbox = align_frames(cleaned, a.target_h, a.center_x, a.foot_y)
    save_transparent_gif(aligned, a.out, duration=a.duration)
    print(f"wrote {a.out}: {len(aligned)} frames, {a.duration}ms, bg={bg}, scale={scale:.3f}, src_bbox={bbox}")

    if a.preview:
        n = len(aligned)
        sel = [0, n // 4, n // 2, 3 * n // 4, n - 1]
        tw, th = 320, 180
        sheet = Image.new("RGB", (tw * len(sel), th), (38, 40, 46))
        for j, i in enumerate(sel):
            bgim = Image.new("RGBA", (tw, th), (46, 48, 56, 255))
            bgim.alpha_composite(aligned[i].resize((tw, th), Image.Resampling.LANCZOS))
            sheet.paste(bgim.convert("RGB"), (j * tw, 0))
        sheet.save(a.preview, quality=93)
        print("preview ->", a.preview)


if __name__ == "__main__":
    main()