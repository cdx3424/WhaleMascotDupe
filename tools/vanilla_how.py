# -*- coding: utf-8 -*-
"""拆解原版 dupe 是怎么“拼身体”的：按绘制顺序列出 idle f0 / bury f0 / bury f20 的全部元素，
附每符号当前序列帧贴图的 bounds(cx,cy,w,h) 与矩阵(T画布,角度,缩放)，看原版靠什么避免接缝。"""
import os, sys, math
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from kanimtool.parser import Parser

S, CX0, GY, GR = 0.46, 345.0, 810.0, 11.0
def r2c(r): return (CX0 + r[0] / S, GY + (r[1] - GR) / S)

p = Parser()
gb = p.parse_build(open(os.path.join(ROOT, "reference", "body_comp_default_build.bytes"), "rb").read())
fb = {}
for s in gb.symbols:
    nm = gb.strings.get(s.hash)
    fb[nm] = s
for nm in ("torso", "belt", "skirt", "leg", "leg_skin", "foot", "arm_sleeve", "arm_upper",
           "arm_lower", "cuff", "hand_paint", "snapto_headshape", "neck", "pelvis", "leg_skin"):
    s = fb.get(nm)
    if s is None:
        print("MISS", nm); continue
    bd = s.frames[0].bounds
    print(f"SYM {nm:16s} frames={len(s.frames):3d}  f0 bounds(cx,cy,w,h)=({bd[0]:.1f},{bd[1]:.1f},{bd[2]:.1f},{bd[3]:.1f})")
print()


def dump(anim_file, clip, fi):
    g = p.parse_anim(open(os.path.join(ROOT, "work", "anims_src", anim_file), "rb").read())
    an = [a for a in g.animations if a.name == clip][0]
    fr = an.frames[fi]
    print(f"==== {anim_file} [{clip}] f{fi}  elements={len(fr.elements)} (列表前面=画在上层) ====")
    for i, e in enumerate(fr.elements):
        nm = g.strings.get(e.symbol, str(e.symbol))
        a, b, tx, c, d, ty = e.transform
        det = a * d - b * c
        ang = math.degrees(math.atan2(c, a)) + (0 if det > 0 else 180)
        cx, cy = r2c((tx, ty))
        s = math.hypot(a, c)
        bd = ""
        if nm in fb and e.frame < len(fb[nm].frames):
            bx, by, bw, bh = fb[nm].frames[e.frame].bounds
            bd = f"tex(cx,cy)=({bx:6.1f},{by:6.1f}) {bw:5.1f}x{bh:4.1f}"
        print(f" {i:2d} {nm:15s} fr{e.frame:<3d} a={e.mult_alpha[0]:.2f} T=({tx:7.2f},{ty:7.2f}) ang={ang:6.1f} s={s:.2f} {'det+' if det > 0 else 'det-'} | {bd}")
    print()


dump("anim_idles_default_anim.bytes", "idle_default", 0)
dump("anim_bury_dupe_anim.bytes", "working_pre", 0)
dump("anim_bury_dupe_anim.bytes", "working_pre", 20)