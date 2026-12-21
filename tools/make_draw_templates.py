# -*- coding: utf-8 -*-
"""生成"按原版流程"的绘图模板：
  work/art/whale_src/<sym>_guide.png  —— 底稿：每格放原版该槽位的放大贴图 + 红叉(枢轴0,0) + 青框(贴图范围) + 格号/像素尺寸
  work/art/whale_src/<sym>_sheet.png  —— 空白画布：同布局，格子内透明；用户直接在这张图上逐格画，保存覆盖即可
  work/art/whale_src/manifest.json    —— 格布局 + 每格的原版 bounds(枢轴/尺寸)，build_vanilla_parts.py 按它切片

约束：每格贴图必须画满格子对应的 (W,H) px 范围（贴图 bounds 固定=原版 bounds），多出来的透明没关系，
      画超格会被裁掉。枢轴(红叉)在格子里的位置 = 原版贴图 pivot 的位置。
用法: python tools/make_draw_templates.py [--only sym1,sym2]
"""
import os, sys, json, math, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
VED = os.path.dirname(HERE)
import whale_vanilla_spec as V

from PIL import Image, ImageDraw, ImageFont

FONT_PATHS = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\arial.ttf"]


def _font(size=15):
    for p in FONT_PATHS:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _dashed_rect(d, box, color, dash=6, gap=4, width=1):
    x0, y0, x1, y1 = box
    for (sx, sy, ex, ey) in [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]:
        L = math.hypot(ex - sx, ey - sy)
        if L <= 0:
            continue
        ux, uy = (ex - sx) / L, (ey - sy) / L
        t = 0.0
        while t < L:
            t2 = min(L, t + dash)
            d.line([(sx + ux * t, sy + uy * t), (sx + ux * t2, sy + uy * t2)], fill=color, width=width)
            t += dash + gap


def _cross(d, x, y, color=(255, 60, 60), r=8, w=2):
    d.line([(x - r, y), (x + r, y)], fill=color, width=w)
    d.line([(x, y - r), (x, y + r)], fill=color, width=w)
    d.ellipse([x - 3, y - 3, x + 3, y + 3], outline=color, width=w)


def build_manifest(parser, atlas, syms, used):
    """算好所有符号的格布局，返回 manifest dict（不落盘）"""
    man = {"k": V.K, "bg": list(V.SHEET_BG), "symbols": {}}
    for sd in V.SYMBOLS:
        nm = sd["name"]
        if nm not in syms:
            print("[skip] vanilla 没有符号", nm)
            continue
        seq = syms[nm].sequence
        slots = used.get(nm, [])
        if not slots:
            print("[skip] 没被 anim 引用", nm)
            continue
        items = []
        for i in slots:
            fr = seq[i]
            cx, cy, w, h = fr.bounds
            W = int(round(w / V.K)); H = int(round(h / V.K))
            pvx = (w / 2.0 - cx) / V.K     # 枢轴在格子贴图内的 x 像素（可负/可超界）
            pvy = (h / 2.0 - cy) / V.K
            items.append(dict(slot=i, cx=cx, cy=cy, w=w, h=h, W=W, H=H, pvx=pvx, pvy=pvy))
        m = 14; label_h = 22
        left = min(0.0, min(-it["pvx"] for it in items))
        right = max(max(-it["pvx"] + it["W"] for it in items), 0.0)
        top = min(0.0, min(-it["pvy"] for it in items))
        bottom = max(max(-it["pvy"] + it["H"] for it in items), 0.0)
        cw = int(math.ceil(right - left + 2 * m))
        ch = int(math.ceil(bottom - top + 2 * m)) + label_h
        pxp = -left + m
        pyp = label_h - top + m
        n = len(items)
        cols = max(1, min(n, 1600 // max(1, cw)))
        rows = int(math.ceil(n / cols))
        slots_out = []
        for k, it in enumerate(items):
            rx = int(round(pxp - it["pvx"])); ry = int(round(pyp - it["pvy"]))
            slots_out.append(dict(slot=it["slot"], k=k, rect=[rx, ry, it["W"], it["H"]],
                                  bounds=[it["cx"], it["cy"], it["w"], it["h"]],
                                  pivot=[round(pxp, 1), round(pyp, 1)]))
        man["symbols"][nm] = dict(cn=sd["cn"], phase=sd["phase"], optional=bool(sd.get("optional")),
                                  hint=sd["hint"],
                                  grid=dict(cols=cols, rows=rows, cell_w=cw, cell_h=ch,
                                            sheet_w=cols * cw, sheet_h=rows * ch,
                                            pivot=[round(pxp, 1), round(pyp, 1)]),
                                  slots=slots_out)
    return man


def render_symbol(sd, ms, seq, atlas, outdir):
    nm = sd["name"]
    g = ms["grid"]
    cw, ch, cols = g["cell_w"], g["cell_h"], g["cols"]
    Wt, Ht = g["sheet_w"], g["sheet_h"]
    font = _font(15)
    # ---------- guide ----------
    guide = Image.new("RGBA", (Wt, Ht), V.GUIDE_BG + (255,))
    dg = ImageDraw.Draw(guide)
    # ---------- blank sheet ----------
    sheet = Image.new("RGBA", (Wt, Ht), V.SHEET_BG + (255,))
    ds = ImageDraw.Draw(sheet)
    for s in ms["slots"]:
        k = s["k"]; rx, ry, W, H = s["rect"]
        ox = (k % cols) * cw; oy = (k // cols) * ch
        # 格子的分隔线（guide）
        dg.rectangle([ox + 2, oy + 2, ox + cw - 3, oy + ch - 3], outline=(70, 76, 88), width=1)
        # 原版贴图放大贴到 guide
        fr = seq[s["slot"]]
        spr = V.vanilla_crop(atlas, fr, W, H)
        guide.alpha_composite(spr, (ox + rx, oy + ry))
        # 贴图范围青框 + 枢轴红叉
        _dashed_rect(dg, [ox + rx, oy + ry, ox + rx + W - 1, oy + ry + H - 1], (0, 220, 255))
        _cross(dg, ox + g["pivot"][0], oy + g["pivot"][1])
        dg.text((ox + 6, oy + 3), f"#{s['slot']}  {W}x{H}px", font=font, fill=(255, 235, 120))
        # blank sheet：整张绿幕底色；只画外侧分隔线（不进格子贴图区），用户在格子区域上直接画
        ds.rectangle([ox + 2, oy + 2, ox + cw - 3, oy + ch - 3], outline=(0, 150, 0), width=1)
        ds.text((ox + 6, oy + 3), f"#{s['slot']}  {W}x{H}px", font=font, fill=(0, 0, 0))
    gp = os.path.join(outdir, nm + "_guide.png")
    sp = os.path.join(outdir, nm + "_sheet.png")
    guide.convert("RGB").save(gp, optimize=True)
    sheet.save(sp, optimize=True)
    return gp, sp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    os.makedirs(V.WHALE_SRC, exist_ok=True)
    from kanimtool.parser import Parser
    p = Parser()
    gb, atlas, syms = V.load_vanilla(p)
    used = V.scan_used_slots(p)
    man = build_manifest(p, atlas, syms, used)

    # 合入旧 manifest：保留已有格布局（用户已画的 sheet 不会被重排版打乱）
    old = None
    if os.path.exists(V.MANIFEST):
        try:
            old = json.load(open(V.MANIFEST, encoding="utf-8"))
        except Exception:
            old = None
    merged = {"k": V.K, "bg": list(V.SHEET_BG), "symbols": {}}
    if old and old.get("symbols"):
        merged["symbols"].update(old["symbols"])
    for nm, ms in man["symbols"].items():
        if old and nm in old.get("symbols", {}):
            o = old["symbols"][nm]
            # 布局不同就保留旧的（避免已画的 sheet 错位），只更新说明字段
            if o.get("grid") == ms["grid"] and [s["rect"] for s in o["slots"]] == [s["rect"] for s in ms["slots"]]:
                o.update(cn=ms["cn"], phase=ms["phase"], optional=ms["optional"], hint=ms["hint"])
                merged["symbols"][nm] = o
            else:
                print(f"[keep-old-layout] {nm} 已有旧 manifest(布局变了)，保留旧布局；要重排请删 manifest.json")
                merged["symbols"][nm] = o
        else:
            merged["symbols"][nm] = ms

    json.dump(merged, open(V.MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    only = set(a.only.split(",")) if a.only else None
    print(f"{'symbol':18s} {'中文':10s} ph 格数  格px         sheet总尺寸     guide/sheet")
    tot = 0
    for sd in V.SYMBOLS:
        nm = sd["name"]
        if nm not in merged["symbols"]:
            continue
        ms = merged["symbols"][nm]
        g = ms["grid"]
        if only and nm not in only:
            continue
        gp, sp = render_symbol(sd, ms, syms[nm].sequence, atlas, V.WHALE_SRC)
        tot += g["sheet_w"] * g["sheet_h"]
        print(f"{nm:18s} {sd['cn']:10s} {sd['phase']}  {len(ms['slots']):2d}  {g['cell_w']:3d}x{g['cell_h']:<3d}  {g['sheet_w']:4d}x{g['sheet_h']:<4d}  {os.path.basename(gp)}")
    print(f"manifest -> {V.MANIFEST}  total sheet px = {tot/1e6:.1f}M")


if __name__ == "__main__":
    main()