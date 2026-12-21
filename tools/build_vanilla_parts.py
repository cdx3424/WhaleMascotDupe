# -*- coding: utf-8 -*-
"""按原版流程打包贴图：body_comp_default 的同名符号(同名=同哈希) -> 我方 build 后加载即覆盖原版符号。

数据来源：
  1) work/art/whale_src/<sym>_sheet.png —— 用户在绿幕画布上逐格画好的贴图（可选，缺省格子用原版贴图占位）
  2) reference/body_comp_default_* —— 原版 bounds/uv（用来取占位贴图和每格尺寸/枢轴）
格布局来自 work/art/whale_src/manifest.json（make_draw_templates.py 生成）。

输出: work/kanim/whale_vanilla/whale_vanilla_build.bytes + whale_vanilla_0.png + build_report.json
用法: python tools/build_vanilla_parts.py [--blank sym1,sym2] [--fill-nearest sym1,sym2]
"""
import os, sys, json, struct, argparse, math
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import whale_vanilla_spec as V
from kanimtool.parser import Parser

ATLAS = 4096


def sdbm_lower(s: str) -> int:
    MASK = 0xFFFF_FFFF
    h = 0
    for ch in s.lower():
        h = (ord(ch) + (h << 6) + (h << 16) - h) & MASK
    return (h ^ 0x8000_0000) - 0x8000_0000


def kstr(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<i", len(b)) + b


def key_green(crop_rgba: Image.Image):
    """绿幕抠底：返回 (RGBA numpy uint8, 覆盖率)。也兼容真透明 PNG。"""
    arr = np.array(crop_rgba.convert("RGBA")).astype(np.float32)
    rgb = arr[..., :3]
    a = arr[..., 3] / 255.0
    key = np.array(V.SHEET_BG, dtype=np.float32)
    dist = np.sqrt(((rgb - key) ** 2).sum(-1))
    # 距绿幕 <18 全透明；18..66 渐变（抗锯齿边缘）；>66 保留
    ak = np.clip((dist - 18.0) / 48.0, 0.0, 1.0)
    na = a * ak
    out = arr.copy()
    out[..., 3] = np.clip(na * 255.0, 0, 255)
    # 半透明边缘去绿溢色：把 G 压回 R/B 的均值附近
    edge = (na > 0.02) & (na < 0.98)
    if edge.any():
        rg = out[..., 0]; gg = out[..., 1]; bg = out[..., 2]
        out[..., 1] = np.where(edge, np.minimum(gg, (rg + bg) * 0.5 + 12), gg)
    out[out[..., 3] < 4] = 0
    cov = float((out[..., 3] > 8).mean())
    return out.astype(np.uint8), cov


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=os.path.join(V.ROOT, "work", "kanim", "whale_vanilla"))
    ap.add_argument("--name", default="whale_vanilla")
    ap.add_argument("--blank", default="", help="这些符号整符号留空(透明)：逗号分隔，如 skirt,necklace")
    ap.add_argument("--fill-nearest", default="", help="这些符号缺的格子用已画好的最近槽位缩放替代(默认用原版占位)")
    ap.add_argument("--blank-extra", default="", help="原版独有的符号(不在25个模板里，如 snapto_headfx/goo1)也强行留空覆盖：逗号分隔（仅预览用）")
    ap.add_argument("--bounds-scale", default="", help="放大某些符号的显示尺寸：如 torso=1.6 (w,h 同乘，中心不动)")
    ap.add_argument("--atlas", type=int, default=ATLAS)
    a = ap.parse_args()
    bscale = {}
    for kv in [x for x in a.bounds_scale.split(",") if x]:
        k, v = kv.split("="); bscale[k.strip()] = float(v)
    blank = set(x for x in a.blank.split(",") if x)
    blank_extra = [x for x in a.blank_extra.split(",") if x]
    fill_near = set(x for x in a.fill_nearest.split(",") if x)

    man = json.load(open(V.MANIFEST, encoding="utf-8"))
    p = Parser()
    gb, atlas, syms = V.load_vanilla(p)
    os.makedirs(a.outdir, exist_ok=True)

    # ---- 逐符号逐槽位取图 ----
    # entries: list of dict(sym, slot, img(np uint8 HxWx4), bounds, src)
    entries = []
    report = {}
    for sd in V.SYMBOLS:
        nm = sd["name"]
        if nm not in man["symbols"] or nm not in syms:
            continue
        ms = man["symbols"][nm]
        g = ms["grid"]; cw, ch, cols = g["cell_w"], g["cell_h"], g["cols"]
        seq = syms[nm].sequence
        sheet = None
        sp = os.path.join(V.WHALE_SRC, nm + "_sheet.png")
        if nm not in blank and os.path.exists(sp):
            try:
                sheet = Image.open(sp).convert("RGBA")
            except Exception as e:
                print(f"[warn] {nm}_sheet.png 打不开: {e}")
                sheet = None
        # 先切出所有用户画的格子
        drawn = {}
        if sheet is not None:
            for s in ms["slots"]:
                k = s["k"]; rx, ry, W, H = s["rect"]
                ox = (k % cols) * cw; oy = (k // cols) * ch
                if ox + rx < 0 or oy + ry < 0 or ox + rx + W > sheet.size[0] or oy + ry + H > sheet.size[1]:
                    continue
                crop = sheet.crop((ox + rx, oy + ry, ox + rx + W, oy + ry + H))
                arr, cov = key_green(crop)
                if cov >= 0.01:
                    drawn[s["slot"]] = arr
        rep = dict(total=len(ms["slots"]), drawn=len(drawn), placeholder=0, blank=(nm in blank),
                   drawn_slots=sorted(drawn.keys()))
        for s in ms["slots"]:
            slot = s["slot"]; rx, ry, W, H = s["rect"]
            bx, by, bw, bh = s["bounds"]
            if nm in bscale:
                f = bscale[nm]; bw *= f; bh *= f
            if nm in blank:
                img = np.zeros((H, W, 4), np.uint8); src = "blank"
            elif slot in drawn:
                img = drawn[slot]; src = "user"
            elif nm in fill_near and drawn:
                near = min(drawn.keys(), key=lambda x: abs(x - slot))
                img = np.array(Image.fromarray(drawn[near], "RGBA").resize((W, H), Image.Resampling.LANCZOS))
                src = f"nearest({near})"
            else:
                img = np.array(V.vanilla_crop(atlas, seq[slot], W, H)); src = "vanilla"
                rep["placeholder"] += 1
            entries.append(dict(sym=nm, slot=slot, img=img, bounds=(bx, by, bw, bh), src=src))
        report[nm] = rep

    # ---- 原版独有符号的"留空覆盖"（比如生病的红斑 snapto_headfx、花粉/火焰特效、goo 等，仅预览用）----
    extra_ok = []
    for nm in blank_extra:
        if nm not in syms:
            print("[warn] blank-extra 找不到原版符号:", nm); continue
        seq = syms[nm].sequence
        rep = dict(total=0, drawn=0, placeholder=0, blank=True, drawn_slots=[])
        for slot, fr in enumerate(seq):
            if fr is None:
                continue
            bx, by, bw, bh = fr.bounds
            entries.append(dict(sym=nm, slot=slot, img=np.zeros((4, 4, 4), np.uint8), bounds=(bx, by, bw, bh), src="blank_extra"))
            rep["total"] += 1
        report[nm] = rep
        extra_ok.append(nm)

    # ---- 货架式打包进图集 ----
    W_A = a.atlas
    atlas_out = Image.new("RGBA", (W_A, W_A), (0, 0, 0, 0))
    order = sorted(range(len(entries)), key=lambda i: -entries[i]["img"].shape[0])
    x = y = shelf_h = 0
    placed = [None] * len(entries)
    for i in order:
        im = entries[i]["img"]; h, w = im.shape[0], im.shape[1]
        if x + w > W_A:
            x = 0; y += shelf_h + 2; shelf_h = 0
        if y + h > W_A:
            raise SystemExit(f"图集 {W_A} 不够大: y={y} h={h} (可 --atlas 8192)")
        atlas_out.paste(Image.fromarray(im, "RGBA"), (x, y))
        placed[i] = (x, y, w, h)
        x += w + 2; shelf_h = max(shelf_h, h)
    atlas_out.save(os.path.join(a.outdir, a.name + "_0.png"), optimize=True)

    # ---- 写 build（符号名/哈希 = 原版符号名）----
    by_sym = {}
    for i, e in enumerate(entries):
        by_sym.setdefault(e["sym"], []).append(i)
    sym_order = [sd["name"] for sd in V.SYMBOLS if sd["name"] in by_sym] + [nm for nm in extra_ok if nm in by_sym]
    out = bytearray()
    out += b"BILD" + struct.pack("<iii", 10, len(sym_order), 0) + kstr(a.name)
    strings = []
    for nm in sym_order:
        idxs = sorted(by_sym[nm], key=lambda i: entries[i]["slot"])
        h_sym = sdbm_lower(nm)
        out += struct.pack("<iiiii", h_sym, h_sym, 0, 0, len(idxs))
        for i in idxs:
            e = entries[i]
            cx_u, cy_u, w_u, h_u = e["bounds"]
            ax, ay, aw, ah = placed[i]
            uv = (ax / W_A, ay / W_A, (ax + aw) / W_A, (ay + ah) / W_A)
            out += struct.pack("<iii", e["slot"], 1, 0)
            out += struct.pack("<4f", cx_u, cy_u, w_u, h_u)
            out += struct.pack("<4f", *uv)
        strings.append((h_sym, nm))
    out += struct.pack("<i", len(strings))
    for h_sym, nm in strings:
        out += struct.pack("<i", h_sym) + kstr(nm)
    open(os.path.join(a.outdir, a.name + "_build.bytes"), "wb").write(out)
    # 空 ANIM（本 build 不带动作，只覆盖贴图符号）
    open(os.path.join(a.outdir, a.name + "_anim.bytes"), "wb").write(struct.pack("<4si5i", b"ANIM", 5, 0, 0, 0, 0, 0))
    json.dump(report, open(os.path.join(a.outdir, "build_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"[ok] {a.name}: symbols={len(sym_order)} frames={len(entries)} atlas={W_A} build={len(out)}B -> {a.outdir}")
    for nm in sym_order:
        r = report[nm]
        tag = "BLANK" if r["blank"] else ("OK" if r["drawn"] >= r["total"] else f"缺{r['placeholder']}")
        print(f"  {nm:18s} drawn {r['drawn']:2d}/{r['total']:2d}  {tag}")
    full = [nm for nm in sym_order if report[nm]["drawn"] >= report[nm]["total"] and not report[nm]["blank"]]
    todo = [nm for nm in sym_order if report[nm]["placeholder"] > 0]
    print("全部画完的符号:", ",".join(full) or "-")
    print("仍需画的符号:", ",".join(todo) or "-")


if __name__ == "__main__":
    main()