# -*- coding: utf-8 -*-
"""把 Pictures 下的素材(11=头, 17=前臂+手, 18=躯干) + pics_gen 里生成的(上臂, 腿×4) 贴进原版模板 sheet。
白底/透明底都处理成 alpha；均按目标槽位 rect 等比 contain 居中；透明底写入。"""
import os, json
import numpy as np
from PIL import Image

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
SRC = os.path.join(ROOT, "work", "art", "whale_src")
GEN = os.path.join(ROOT, "work", "art", "pics_gen")
PIC = r"C:\Users\17563\Pictures"
m = json.load(open(os.path.join(SRC, "manifest.json"), encoding="utf-8"))
CLEAR = (0, 255, 0, 0)


def load_rgba(path, crop=None, y_from=None):
    im = Image.open(path).convert("RGBA")
    if crop:
        im = im.crop(crop)
    a = np.array(im).astype(np.float32)
    mn = a[..., :3].min(axis=2)
    al = a[..., 3] / 255.0
    # 如果是白底（边缘不透明），把近白抠透明
    if al[0, 0] > 0.5 or al[-1, -1] > 0.5 or np.percentile(al, 50) > 0.99:
        al = al * np.clip((246.0 - mn) / 8.0, 0, 1)
    a[..., 3] = al * 255.0
    if y_from is not None:
        a[:y_from, :, 3] = 0
    im2 = Image.fromarray(a.astype(np.uint8), "RGBA")
    bb = im2.getbbox()
    return im2.crop(bb)


def fit_into(content, w, h):
    cw, ch = content.size
    sc = min(w / cw, h / ch)
    return content.resize((max(1, int(round(cw * sc))), max(1, int(round(ch * sc)))), Image.Resampling.LANCZOS)


def put_img(sym, mapping, shrink_x=1.0, shrink_y=1.0, anchor="center"):
    """mapping: {slot: RGBA图像}；shrink_x/shrink_y<1 可单独压窄/压短；anchor='bottom' 贴底（肘端对齐前臂枢轴）"""
    info = m["symbols"][sym]; g = info["grid"]
    sheet = Image.new("RGBA", (g["sheet_w"], g["sheet_h"]), CLEAR)
    for sl in info["slots"]:
        if sl["slot"] not in mapping:
            continue
        col, row = sl["slot"] % g["cols"], sl["slot"] // g["cols"]
        rx, ry, rw, rh = sl["rect"]
        f = fit_into(mapping[sl["slot"]], rw, rh)
        if shrink_x != 1.0 or shrink_y != 1.0:
            f = f.resize((max(1, int(round(f.width * shrink_x))), max(1, int(round(f.height * shrink_y)))), Image.Resampling.LANCZOS)
        dy = (rh - f.height) if anchor == "bottom" else (rh - f.height) // 2
        sheet.alpha_composite(f, (col * g["cell_w"] + rx + (rw - f.width) // 2, row * g["cell_h"] + ry + dy))
    sheet.save(os.path.join(SRC, f"{sym}_sheet.png"))
    print(f"{sym}: slots {sorted(mapping)}")


# 1) 头 ← 11.png（整张：发型+脸+五官）
head = load_rgba(os.path.join(PIC, "11.png"))
n_hs = len(m["symbols"]["snapto_headshape"]["slots"])
put_img("snapto_headshape", {sl["slot"]: head for sl in m["symbols"]["snapto_headshape"]["slots"]})

# 2) 躯干 ← 18.png 的胸部以下(头以外)：裁 y >= 262
torso = load_rgba(os.path.join(PIC, "18.png"), y_from=262)
put_img("torso", {sl["slot"]: torso for sl in m["symbols"]["torso"]["slots"]})

# 3) 上臂 ← arm_upper_gen.png（8 格通用）；满槽（=原版 41×92 单位），不再做压窄/缩短的调整
arm_up = load_rgba(os.path.join(GEN, "arm_upper_gen.png"))
put_img("arm_upper", {sl["slot"]: arm_up for sl in m["symbols"]["arm_upper"]["slots"]})

# 4) 腿 ← 4 张生成（#2 水平镜像：原版槽2膝盖朝右）
legs = {0: load_rgba(os.path.join(GEN, "leg0_straight.png")),
        1: load_rgba(os.path.join(GEN, "leg1_step.png")),
        2: load_rgba(os.path.join(GEN, "leg2_fold.png")).transpose(Image.Transpose.FLIP_LEFT_RIGHT),
        3: load_rgba(os.path.join(GEN, "leg3_together.png"))}
put_img("leg_skin", legs)

# 5) 前臂(+手) ← 17.png 右半边那只手臂，裁出后顺时针转正成"肘在上、手在下"
arm17 = Image.open(os.path.join(PIC, "17.png")).convert("RGBA")
arm_r = arm17.crop((400, 440, 575, 590))
a = np.array(arm_r).astype(np.float32); mn = a[..., :3].min(axis=2)
al = a[..., 3] / 255.0
if np.percentile(al, 50) > 0.99:
    al = al * np.clip((246.0 - mn) / 8.0, 0, 1)
a[..., 3] = al * 255.0
arm_r = Image.fromarray(a.astype(np.uint8), "RGBA"); arm_r = arm_r.crop(arm_r.getbbox())
arm_v = arm_r.rotate(-50.0, resample=Image.Resampling.BICUBIC, expand=True)
arm_v = arm_v.crop(arm_v.getbbox())
arm_v.save(os.path.join(GEN, "_arm_lower_rotated.png"))
put_img("arm_lower", {sl["slot"]: arm_v for sl in m["symbols"]["arm_lower"]["slots"]})