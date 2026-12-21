# -*- coding: utf-8 -*-
"""生成"原版完整复制人"的位置/层级参考图：
  work/art/whale_src/vanilla_ref_clean.png              —— idle_default f0 原版完整复制人(无标注, 透明底)
  work/art/whale_src/vanilla_ref_annotated.png          —— idle_default f0 + 全部 36 个元素的编号标注(1=最上层)
  work/art/whale_src/vanilla_ref_bury_f20_annotated.png —— bury_dupe(working_pre) f20 跪姿 + 编号标注
颜色：蓝=身体部件  橙=头/表情/发饰  灰=特效/调试
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import whale_vanilla_spec as V
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from kanimtool.parser import Parser
from kanimtool.builder import BuildRegistry, AnimationBuilder

ROOT = V.ROOT
OUT = V.WHALE_SRC
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
BODY = {"torso", "belt", "pelvis", "skirt", "leg", "leg_skin", "foot", "arm_sleeve", "arm_upper",
        "arm_lower", "arm_lower_sleeve", "cuff", "hand_paint", "neck", "necklace"}
CN = {s["name"]: s["cn"] for s in V.SYMBOLS}
CN.update({"snapto_headfx": "头顶特效(病/花粉)", "snapto_cheek": "脸颊", "snapto_rgthand": "右手道具",
           "snapto_pivot": "枢轴调试点", "neck_005": "脖子", "snapto_hair_always": "前发常驻"})
# 核心部位之外视为装饰/配件，做"核心版"参考图时整层隐藏（不画也不标注）
DECOR = {"skirt", "belt", "necklace", "snapto_goggles", "snapto_hat", "snapto_hat_hair", "snapto_neck",
         "snapto_chest", "snapto_headfx", "snapto_cheek", "snapto_rgthand", "snapto_pivot", "snapto_hair_always"}
# 核心部位（16 符号）中再分"皮肤层"与"衣服层"：衣服层=袖子/袖口/裤腿外层/鞋
CLOTHES = {"arm_sleeve", "arm_lower_sleeve", "cuff", "leg", "foot"}
SKIN_HIDE = DECOR | CLOTHES
COL_BODY = (74, 150, 255); COL_HEAD = (255, 165, 70); COL_FX = (160, 166, 178)


def font(sz):
    return ImageFont.truetype(FONT_PATH, sz)


def render_frame(reg, parser, anim_path, clip, fi, scale=4.0, hide=None):
    import copy
    g = parser.parse_anim(open(anim_path, "rb").read())
    an = [a for a in g.animations if a.name == clip][0]
    fr = an.frames[fi]
    if hide:
        fr2 = copy.copy(fr)
        fr2.elements = [e for e in fr.elements if g.strings.get(e.symbol) not in hide]
        fr = fr2
    # 与原版动画同规则：列表中未知/空符号在渲染时被跳过
    builder = AnimationBuilder(reg, [fr], scale=scale, margins=0, measure_methods=("frame",))
    img = builder.draw_frame(0)
    bx, by, bw, bh = fr.bbox
    return img, g, fr, (bx, by, bw, bh), scale


def elem_boxes(g, fr, bbox, scale):
    """返回 [(i, name, frame_idx, rect_px)]：rect=(x0,y0,x1,y1) 画布像素"""
    bx, by, bw, bh = bbox
    x0_root, y0_root = bx - bw / 2.0, by - bh / 2.0
    out = []
    for i, e in enumerate(fr.elements):
        nm = g.strings.get(e.symbol)
        if nm is None:
            continue
        a, b, tx, c, d, ty = e.transform
        # bounds of that element's symbol frame (from vanilla build) needed; caller patches via closure
        out.append((i, nm, e.frame, (a, b, tx, c, d, ty)))
    return out


def bbox_from_vanilla(syms, nm, fidx, mat, bbox, scale):
    bx, by, bw, bh = bbox
    x0_root, y0_root = bx - bw / 2.0, by - bh / 2.0
    sym = syms.get(nm)
    if sym is None:
        return None
    fr = sym.get_sequential_frame(fidx)
    cx, cy, w, h = fr.bounds
    a, b, tx, c, d, ty = mat
    pts = []
    for lx in (cx - w / 2, cx + w / 2):
        for ly in (cy - h / 2, cy + h / 2):
            rx = a * lx + b * ly + tx
            ry = c * lx + d * ly + ty
            pts.append(((rx - x0_root) * scale, (ry - y0_root) * scale))
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def annotate(img, g, fr, bbox, scale, syms, title, out_path):
    W0, H0 = img.size
    LEG_W = 920
    HEAD = 52
    M = 16
    Wt, Ht = M + W0 + 16 + LEG_W + M, HEAD + H0 + M
    canvas = Image.new("RGBA", (Wt, Ht), (22, 25, 31, 255))
    canvas.alpha_composite(img, (M, HEAD))
    d = ImageDraw.Draw(canvas)
    # 图片外框
    d.rectangle([M - 1, HEAD - 1, M + W0, HEAD + H0], outline=(52, 60, 74), width=1)
    f_title = font(17); f_small = font(12); f_badge = font(13); f_leg = font(13)
    d.text((M, 8), title, font=f_title, fill=(232, 238, 248))
    d.text((M, 31), f"编号 1 = 最上层(最后画) → {len(fr.elements)} = 最底层；蓝=身体部件  橙=头/表情/发饰  灰=特效/调试   （各部件贴图尺寸/枢轴见底稿 guide）",
           font=f_small, fill=(150, 162, 182))

    items = []
    for i, e in enumerate(fr.elements):
        nm = g.strings.get(e.symbol)
        if nm is None or nm not in syms:
            continue
        a, b, tx, c, d_, ty = e.transform
        r = bbox_from_vanilla(syms, nm, e.frame, (a, b, tx, c, d_, ty), bbox, scale)
        if r is None:
            continue
        items.append(dict(i=i, nm=nm, f=e.frame, rect=r))

    cx0, cy0 = M + W0 / 2.0, HEAD + H0 / 2.0
    R = 12
    placed = []

    def col_of(nm):
        return COL_BODY if nm in BODY else (COL_FX if nm in ("snapto_pivot", "snapto_headfx", "snapto_cheek", "snapto_rgthand") else COL_HEAD)

    for it in items:
        x0, y0, x1, y1 = [M + it["rect"][0], HEAD + it["rect"][1], M + it["rect"][2], HEAD + it["rect"][3]]
        ax, ay = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        it["anchor"] = (ax, ay)
        vx, vy = ax - cx0, ay - cy0
        L = math.hypot(vx, vy)
        if L < 30:
            vx, vy = 0.0, -1.0
        else:
            vx, vy = vx / L, vy / L
        # 候选：沿外向方向 + 若干角度偏移 + 距离递增
        best = None
        for k in range(0, 16):
            dist0 = max(x1 - x0, y1 - y0, 18) / 2.0 + 16 + k * 12
            for dth in (0, 20, -20, 40, -40, 60, -60, 85, -85, 110, -110, 140, -140, 180):
                th = math.radians(dth)
                ux = vx * math.cos(th) - vy * math.sin(th)
                uy = vx * math.sin(th) + vy * math.cos(th)
                px, py = ax + ux * dist0, ay + uy * dist0
                if not (M + R + 2 <= px <= M + W0 - R - 2 and HEAD + R + 2 <= py <= HEAD + H0 - R - 2):
                    continue
                if all(math.hypot(px - q[0], py - q[1]) >= 2 * R + 4 for q in placed):
                    best = (px, py); break
            if best:
                break
        if best is None:
            best = (min(max(ax, M + R + 2), M + W0 - R - 2), min(max(ay - 30, HEAD + R + 2), HEAD + H0 - R - 2))
        placed.append(best)
        it["badge"] = best
        # 连线
        bx_, by_ = best
        ux, uy = bx_ - ax, by_ - ay
        L2 = math.hypot(ux, uy) or 1.0
        d.line([(bx_ - ux / L2 * R, by_ - uy / L2 * R), (ax, ay)], fill=col_of(it["nm"]) + (200,), width=2)
        d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(255, 255, 255, 230))
    # 画徽章（后画避免被线压）
    for it in items:
        bx_, by_ = it["badge"]; c = col_of(it["nm"])
        d.ellipse([bx_ - R, by_ - R, bx_ + R, by_ + R], fill=c + (255,), outline=(15, 18, 24, 255), width=2)
        txt = str(it["i"] + 1)
        tw = d.textlength(txt, font=f_badge)
        d.text((bx_ - tw / 2, by_ - 9), txt, font=f_badge, fill=(12, 14, 18))

    # ---- 右侧图例 ----
    lx = M + W0 + 16
    f_lh = font(24); f_lb = font(15); f_lg = font(24)
    d.text((lx, HEAD - 6), f"图层顺序（{len(items)} 个元素，1=最上层）", font=f_lh, fill=(232, 238, 248))
    cols = 2 if len(items) > 20 else 1
    per = math.ceil(len(items) / cols)
    rowh = min(46, int((H0 - 48) / max(per, 1)))
    RL = 12
    for k, it in enumerate(items):
        cx_ = lx + (k // per) * (LEG_W // cols)
        cy_ = HEAD + 34 + (k % per) * rowh
        c = col_of(it["nm"])
        d.ellipse([cx_, cy_, cx_ + 2 * RL, cy_ + 2 * RL], fill=c + (255,))
        txt = str(it["i"] + 1); tw = d.textlength(txt, font=f_lb)
        d.text((cx_ + RL - tw / 2, cy_ + 2), txt, font=f_lb, fill=(12, 14, 18))
        label = f"{it['nm']} {CN.get(it['nm'], '')}"
        d.text((cx_ + 2 * RL + 8, cy_ - 3), label, font=f_lg, fill=(214, 222, 234))
    canvas.convert("RGB").save(out_path, optimize=True)
    print("saved", out_path, canvas.size)


def main():
    p = Parser()
    reg = BuildRegistry.from_files([(Path(ROOT) / "reference" / "body_comp_default_build.bytes",
                                     Path(ROOT) / "reference" / "body_comp_default_0.png")], parser=p)
    _gb, _atlas, syms = V.load_vanilla(p)

    # 只出"皮肤层"参考图：去掉装饰/配件层 + 衣服层（袖子/袖口/裤腿外层/鞋）
    # 用原帧 bbox 保持取景一致
    for tag, anim_path, clip, fi, title in [
        ("idle", os.path.join(ROOT, "reference", "anim_idles_default_anim.bytes"), "idle_default", 0,
         "原版复制人·皮肤层 idle_default f0（已去装饰与衣服：裙/腰带/项链/护目镜/帽子/发带/背包/特效/袖子/袖口/裤腿外层/鞋）"),
        ("bury_f20", os.path.join(ROOT, "work", "anims_src", "anim_bury_dupe_anim.bytes"), "working_pre", 20,
         "原版复制人·皮肤层 bury_dupe f20 跪姿（已去装饰与衣服层）"),
    ]:
        img3, g3, fr3, bbox3, sc3 = render_frame(reg, p, anim_path, clip, fi, scale=4.0, hide=SKIN_HIDE)
        annotate(img3, g3, fr3, bbox3, sc3, syms, title,
                 os.path.join(OUT, f"vanilla_ref_skin_{tag}_annotated.png"))
        if tag == "idle":
            img3.save(os.path.join(OUT, "vanilla_ref_skin_clean.png"))
            print("saved skin clean", img3.size)


if __name__ == "__main__":
    main()
