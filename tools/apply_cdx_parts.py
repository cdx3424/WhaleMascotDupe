# -*- coding: utf-8 -*-
"""把 D:\aiwork\cdxwork\character_parts 的分件素材贴进原版流程模板 sheet（先做 5 件：头/眼/嘴/脖/胯）。
白底 JPG → 近白抠透明；按目标槽位 rect 等比 contain 居中；写入对应 *_sheet.png（绿幕底）。"""
import os, json
import numpy as np
from PIL import Image

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
SRC = os.path.join(ROOT, "work", "art", "whale_src")
PARTS = r"D:\aiwork\cdxwork\character_parts"
m = json.load(open(os.path.join(SRC, "manifest.json"), encoding="utf-8"))
GREEN = (0, 255, 0, 255)

def key_white(path, y_from=None):
    im = Image.open(path).convert("RGB")
    a = np.array(im).astype(np.float32)
    mn = a.min(axis=2)
    al = np.clip((246.0 - mn) / 8.0, 0, 1) * 255.0
    if y_from is not None:          # 丢掉区间以上的像素（如眼睛图里的眉毛，否则眼睛会被顶高、嘴跑到两眼之间）
        al[:y_from, :] = 0.0
    rgba = np.dstack([a, al]).astype(np.uint8)
    im2 = Image.fromarray(rgba, "RGBA")
    ys, xs = np.where(al > 60)
    return im2.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))

def fit_into(content, w, h):
    cw, ch = content.size
    sc = min(w / cw, h / ch)
    nw, nh = max(1, int(round(cw * sc))), max(1, int(round(ch * sc)))
    return content.resize((nw, nh), Image.Resampling.LANCZOS)

def put(sym, slots, src_file, reset=True, y_from=None):
    """注意：sheet 画布用真透明底(alpha=0)贴素材，而不是绿幕——否则半透明抗锯齿边缘会和绿幕混色，chunk 出来带绿边。"""
    info = m["symbols"][sym]; g = info["grid"]
    sheet_path = os.path.join(SRC, f"{sym}_sheet.png")
    if reset:
        sheet = Image.new("RGBA", (g["sheet_w"], g["sheet_h"]), (0, 255, 0, 0))
    else:
        sheet = Image.open(sheet_path).convert("RGBA")
    content = key_white(os.path.join(PARTS, src_file), y_from=y_from)
    for sl in info["slots"]:
        if sl["slot"] not in slots:
            continue
        col, row = sl["slot"] % g["cols"], sl["slot"] // g["cols"]
        rx, ry, rw, rh = sl["rect"]
        f = fit_into(content, rw, rh)
        sheet.alpha_composite(f, (col * g["cell_w"] + rx + (rw - f.width) // 2, row * g["cell_h"] + ry + (rh - f.height) // 2))
    sheet.save(sheet_path)
    print(f"{src_file} -> {sym} slots {sorted(slots)}")

put("snapto_headshape", {0, 1, 2, 3}, "02_head.jpg")
# 眼/嘴/胯：素材只有一种表情，但原版每格 rect 宽高比不同 —— 全槽位都按"等比 contain 居中"贴（不拉伸变形）
put("snapto_eyes", {sl["slot"] for sl in m["symbols"]["snapto_eyes"]["slots"]}, "03_eyes.jpg", y_from=300)
put("snapto_mouth", {sl["slot"] for sl in m["symbols"]["snapto_mouth"]["slots"]}, "04_mouth.jpg")
put("neck", {0, 1}, "05_neck.jpg")
put("pelvis", {sl["slot"] for sl in m["symbols"]["pelvis"]["slots"]}, "07_hips.jpg")
# 清掉它们旧的未画格子（上面已重置整张 sheet 为绿幕）