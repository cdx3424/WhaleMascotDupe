# -*- coding: utf-8 -*-
"""从 target_full_ref.png（完整拼好参考图）取「头」和「躯干」两层，贴进原版模板 sheet 并渲染验证。
白底用边界泛洪抠透明（只去与画布边缘连通的白色，保留内部白蕾丝）。"""
import os, json
import numpy as np
from PIL import Image
from collections import deque

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
SRC = os.path.join(ROOT, "work", "art", "whale_src")
m = json.load(open(os.path.join(SRC, "manifest.json"), encoding="utf-8"))
CLEAR = (0, 255, 0, 0)

full = Image.open(os.path.join(SRC, "target_full_ref.png")).convert("RGBA")   # 该图本身已是透明底 PNG
W, H = full.size

HEAD_BOX = (0, 20, W, 432)      # 头：发带/头/耳鳍/刘海/脸（脖子以上）
TORSO_BOX = (215, 385, 440, 560)  # 躯干：领结+胸罩+肚子（到肚脐下沿）

def fit_into(content, w, h):
    cw, ch = content.size
    sc = min(w / cw, h / ch)
    nw, nh = max(1, int(round(cw * sc))), max(1, int(round(ch * sc)))
    return content.resize((nw, nh), Image.Resampling.LANCZOS)

def put(sym, content_box):
    info = m["symbols"][sym]; g = info["grid"]
    content = full.crop(content_box)
    bb = content.getbbox()
    if bb: content = content.crop(bb)
    sheet = Image.new("RGBA", (g["sheet_w"], g["sheet_h"]), CLEAR)
    for sl in info["slots"]:
        col, row = sl["slot"] % g["cols"], sl["slot"] // g["cols"]
        rx, ry, rw, rh = sl["rect"]
        f = fit_into(content, rw, rh)
        sheet.alpha_composite(f, (col * g["cell_w"] + rx + (rw - f.width) // 2, row * g["cell_h"] + ry + (rh - f.height) // 2))
    sheet.save(os.path.join(SRC, f"{sym}_sheet.png"))
    print(f"{sym}: {content.size} -> {len(info['slots'])} slots")

put("snapto_headshape", HEAD_BOX)
put("torso", TORSO_BOX)