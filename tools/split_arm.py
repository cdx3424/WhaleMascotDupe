# -*- coding: utf-8 -*-
"""把 704x832 画布上的整条手臂素材按“袖口白色荷叶边 + 手（浅色区域）”切成两段：
  upper = 深蓝泡泡袖（肩→袖口），fore = 袖口荷叶边 + 手（前臂段）。
原理：手臂图里袖子是深蓝色（亮度低），袖口/手是白色/肤色（亮度高）→ 取亮区连通域并膨胀得到 fore 掩码。
输出 work/art/part_armL_upper.png / part_armL_fore.png / part_armR_upper.png / part_armR_fore.png
并打印两段交界（腕部）中心画布坐标，写入 work/art/arm_pivots.json 供 whale_rig 使用。
"""
import os, json
import numpy as np
from PIL import Image, ImageFilter

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
ART = os.path.join(ROOT, "work", "art")

JOBS = [
    dict(tag="L", src="part_arm_test.png", seed=(150, 555), lum_th=125, dil=4),
    dict(tag="R", src="part_arm_right.png", seed=(530, 550), lum_th=125, dil=4),
]


def label_comp(mask):
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32); cur = 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]:
            continue
        cur += 1; stack = [(y0, x0)]; lab[y0, x0] = cur
        while stack:
            y, x = stack.pop()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur; stack.append((yy, xx))
    return lab


def main():
    pivots = {}
    for j in JOBS:
        im = Image.open(os.path.join(ART, j["src"])).convert("RGBA")
        arr = np.array(im).astype(np.float32)
        rgb, a = arr[..., :3], arr[..., 3]
        lum = rgb.max(axis=2)  # 深蓝袖子 max 通道也低(~80)；白荷叶边/肤色 >150
        light = (lum > j["lum_th"]) & (a > 60)
        lab = label_comp(light)
        sx, sy = j["seed"]
        # 找离种子最近的亮像素所属连通域
        ys, xs = np.nonzero(light)
        k = int(np.argmin((xs - sx) ** 2 + (ys - sy) ** 2))
        lb = lab[ys[k], xs[k]]
        comp = lab == lb
        print(j["tag"], "seed nearest light px", (int(xs[k]), int(ys[k])), "comp area", int(comp.sum()))
        km = Image.fromarray((comp * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * j["dil"] + 1))
        dil = np.array(km) > 0
        fore_mask = dil & (a > 0)
        upper_mask = (~dil) & (a > 0)
        fore = arr.copy(); fore[..., 3] = np.where(fore_mask, a, 0)
        upper = arr.copy(); upper[..., 3] = np.where(upper_mask, a, 0)
        Image.fromarray(fore.astype(np.uint8), "RGBA").save(os.path.join(ART, f"part_arm{j['tag']}_fore.png"))
        Image.fromarray(upper.astype(np.uint8), "RGBA").save(os.path.join(ART, f"part_arm{j['tag']}_upper.png"))
        # 交界点：fore 掩码里距离 upper 最近的像素集合的质心（膨胀前的 comp 边界附近）
        fys, fxs = np.nonzero(fore_mask); uys, uxs = np.nonzero(upper_mask)
        # 用 comp 的外缘(与 upper 相邻的那一侧)：取 comp 上离所有 upper 像素最近的点
        # 简化：用距离变换近似——取 comp 中离 upper 掩码最近的像素（边界线）质心
        bnd = comp.copy()
        # comp 侵蚀一圈得到内部，边界 = comp - 内部
        inner = np.array(Image.fromarray((comp * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))) > 0
        edge = comp & ~inner
        eys, exs = np.nonzero(edge)
        px, py = float(exs.mean()), float(eys.mean())
        pivots[j["tag"]] = [round(px, 1), round(py, 1)]
        print(j["tag"], "fore bbox", (int(fxs.min()), int(fys.min()), int(fxs.max()) + 1, int(fys.max()) + 1),
              "upper bbox", (int(uxs.min()), int(uys.min()), int(uxs.max()) + 1, int(uys.max()) + 1),
              "wrist pivot≈", pivots[j["tag"]])
    json.dump(pivots, open(os.path.join(ART, "arm_pivots.json"), "w"))
    # 预览拼图
    tiles = []
    for tag in ("L", "R"):
        for kind in ("upper", "fore"):
            tiles.append(Image.open(os.path.join(ART, f"part_arm{tag}_{kind}.png")).convert("RGBA"))
    box = (60, 430, 590, 610)
    cw, ch = box[2] - box[0], box[3] - box[1]
    sh = Image.new("RGB", (2 * cw, 2 * ch), (225, 230, 235))
    for i, t in enumerate(tiles):
        cr = t.crop(box); bg = Image.new("RGBA", cr.size, (225, 230, 235, 255)); bg.alpha_composite(cr)
        sh.paste(bg.convert("RGB"), ((i % 2) * cw, (i // 2) * ch))
    sh.save(os.path.join(ART, "_chk_bury", "arm_split.jpg"), quality=88)
    print("saved arm_split.jpg")


if __name__ == "__main__":
    main()