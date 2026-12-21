# -*- coding: utf-8 -*-
"""从整头表情图里按“与无五官底图的差异区域”提取 眼/嘴 贴片（只保留表情笔触本身，透明底），
避免矩形裁切带入头发/皮肤错位。输出 work/art/expr/part_*.png（704x832 画布）。
"""
import os
import numpy as np
from PIL import Image, ImageFilter

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
D = os.path.join(ROOT, "work", "art", "expr")
EYES_REGION = (198, 276, 528, 394)
MOUTH_REGION = (240, 318, 450, 416)


def align_shift(out_alpha, base_alpha, rng=8):
    ma = out_alpha > 128
    mb = base_alpha > 128
    best = (-1, 0, 0)
    for dy in range(-rng, rng + 1):
        for dx in range(-rng, rng + 1):
            sh = np.roll(np.roll(ma, dy, 0), dx, 1)
            iou = float((sh & mb).sum()) / max(1, (sh | mb).sum())
            if iou > best[0]:
                best = (iou, dx, dy)
    return best[1], best[2], best[0]


def label_components(mask):
    """简单 4 邻域连通域标记（纯 numpy + BFS，图很小够用）。返回 [(label, area)] 及 label map。"""
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    cur = 0
    sizes = {}
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]:
            continue
        cur += 1
        stack = [(y0, x0)]
        lab[y0, x0] = cur
        n = 0
        while stack:
            y, x = stack.pop()
            n += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur
                    stack.append((yy, xx))
        sizes[cur] = n
    return lab, sizes


def diff_patch(src_img, base_arr, region, out_name, seeds=None, thresh=38, dilate=3, min_area=60):
    """src_img: PNG(RGBA) 整头图；提取与 base 的差异区域作为贴片。seeds: [(x,y,r)] 只保留碰到种子圈的连通域。"""
    a = np.array(src_img.convert("RGBA"))
    ba = base_arr
    base_alpha = ba[..., 3]
    dx, dy, iou = align_shift(a[..., 3], base_alpha)
    al = np.roll(np.roll(a, dy, 0), dx, 1)
    diff = (np.abs(al[..., :3].astype(int) - ba[..., :3].astype(int)).max(axis=2) > thresh)
    diff &= (al[..., 3] > 60) & (base_alpha > 60)
    x0, y0, x1, y1 = region
    reg = np.zeros_like(diff)
    reg[y0:y1, x0:x1] = True
    diff &= reg
    lab, sizes = label_components(diff)
    keep = np.zeros_like(diff)
    kept = []
    for lb, area in sizes.items():
        if area < min_area:
            continue
        comp = lab == lb
        if seeds:
            ok = False
            ys, xs = np.nonzero(comp)
            for sx, sy, sr in seeds:
                if ((xs - sx) ** 2 + (ys - sy) ** 2).any() and (((xs - sx) ** 2 + (ys - sy) ** 2) <= sr * sr).any():
                    ok = True; break
            if not ok:
                continue
        keep |= comp
        ys, xs = np.nonzero(comp)
        kept.append((area, int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    # 膨胀
    km = Image.fromarray((keep * 255).astype(np.uint8))
    km = km.filter(ImageFilter.MaxFilter(2 * dilate + 1))
    km = km.filter(ImageFilter.GaussianBlur(1.2))
    mask = (np.array(km).astype(np.float32) / 255.0) * reg
    out = np.zeros((832, 704, 4), np.uint8)
    out[..., :3] = al[..., :3]
    out[..., 3] = np.clip(al[..., 3].astype(np.float32) * mask, 0, 255).astype(np.uint8)
    out[~reg] = 0
    Image.fromarray(out, "RGBA").save(os.path.join(D, out_name))
    print(f"{out_name}: shift=({dx},{dy}) iou={iou:.3f} comps={kept}")
    return Image.fromarray(out, "RGBA")


def main():
    base = Image.open(os.path.join(D, "gen_head_base.png")).convert("RGBA")
    ba = np.array(base)
    orig = Image.open(os.path.join(ROOT, "work", "art", "part_head_front.png")).convert("RGBA")
    # 眼睛
    diff_patch(orig, ba, EYES_REGION, "part_eyes_open.png", seeds=[(258, 335, 60), (465, 330, 60)], thresh=42, dilate=3)
    g = Image.open(os.path.join(D, "gen_eyes_shut.png")).convert("RGBA")
    diff_patch(g, ba, EYES_REGION, "part_eyes_shut.png", seeds=[(270, 345, 70), (455, 340, 70)], thresh=38, dilate=3)
    # 嘴
    for f, nm, seeds in [("gen_mouth_flat.png", "part_mouth_flat.png", [(350, 378, 60)]),
                         ("gen_mouth_grit.png", "part_mouth_grit.png", [(330, 375, 90)]),
                         ("gen_mouth_smile.png", "part_mouth_smile.png", [(322, 372, 60)]),
                         ("gen_mouth_cough.png", "part_mouth_cough.png", [(355, 370, 90)])]:
        diff_patch(Image.open(os.path.join(D, f)).convert("RGBA"), ba, MOUTH_REGION, nm, seeds=seeds, thresh=34, dilate=3)
    diff_patch(orig, ba, MOUTH_REGION, "part_mouth_open_smile.png", seeds=[(385, 385, 60)], thresh=42, dilate=3)
    # 预览
    combos = [("part_eyes_open.png", "part_mouth_open_smile.png", "默认"),
              ("part_eyes_open.png", "part_mouth_smile.png", "睁眼+微笑"),
              ("part_eyes_open.png", "part_mouth_flat.png", "睁眼+抿嘴"),
              ("part_eyes_open.png", "part_mouth_grit.png", "睁眼+咬牙"),
              ("part_eyes_shut.png", "part_mouth_cough.png", "闭眼><+咳嗽"),
              ("part_eyes_shut.png", "part_mouth_grit.png", "闭眼><+咬牙"),
              ("part_eyes_shut.png", "part_mouth_smile.png", "闭眼><+微笑"),
              ("part_eyes_open.png", "part_mouth_cough.png", "睁眼+咳嗽")]
    crop = (110, 250, 590, 430)
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    sheet = Image.new("RGB", (4 * cw, 2 * ch), (230, 235, 238))
    for i, (e, m, _) in enumerate(combos):
        comp = base.copy()
        comp.alpha_composite(Image.open(os.path.join(D, e)))
        comp.alpha_composite(Image.open(os.path.join(D, m)))
        cr = comp.crop(crop); bg = Image.new("RGBA", cr.size, (230, 235, 238, 255)); bg.alpha_composite(cr)
        sheet.paste(bg.convert("RGB"), ((i % 4) * cw, (i // 4) * ch))
    sheet.save(os.path.join(D, "_chk_combos.jpg"), quality=88)
    print("saved combos")


if __name__ == "__main__":
    main()