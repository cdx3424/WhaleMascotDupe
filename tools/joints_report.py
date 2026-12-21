# -*- coding: utf-8 -*-
"""用原版骨架量关节/衔接点坐标（根空间 + 映射回 704x832 画布坐标），并对比我们部件素材上的实际衔接点。"""
import os, sys, math
import numpy as np
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from kanimtool.parser import Parser

S, CX0, GY, GR = 0.46, 345.0, 810.0, 11.0


def r2c(r):
    return (CX0 + r[0] / S, GY + (r[1] - GR) / S)


def c2r(c):
    return (S * (c[0] - CX0), S * (c[1] - GY) + GR)


def load(name, clip=None):
    g = Parser().parse_anim(open(os.path.join(ROOT, "work", "anims_src", name), "rb").read())
    an = None
    for a in g.animations:
        if clip is None or a.name == clip:
            an = a; break
    return g, an


def elems(fr, g, sym):
    out = []
    for e in fr.elements:
        if g.strings.get(e.symbol) == sym:
            out.append(e)
    return out


def report(anim, clip, fi, g, an):
    fr = an.frames[fi]
    print(f"\n=== {anim} [{clip}] f{fi} ===")
    wanted = ["snapto_headshape", "neck", "torso", "belt", "pelvis", "skirt", "arm_sleeve", "arm_upper",
              "arm_lower", "cuff", "hand_paint", "leg", "foot", "leg_skin"]
    for nm in wanted:
        es = elems(fr, g, nm)
        for k, e in enumerate(es):
            a, b, tx, c, d, ty = e.transform
            det = a * d - b * c
            ang = math.degrees(math.atan2(c, a)) + (0 if det > 0 else 180)
            cx, cy = r2c((tx, ty))
            print(f"  {nm:16s} #{k} fr{e.frame:<3d} T=({tx:7.2f},{ty:7.2f}) ang={ang:6.1f} s={math.hypot(a, c):.2f} det{'+' if det > 0 else '-'}  canvas=({cx:6.1f},{cy:6.1f})")


def main():
    g, an = load("anim_idles_default_anim.bytes", "idle_default")
    report("anim_idles_default_anim", "idle_default", 0, g, an)
    g2, an2 = load("anim_bury_dupe_anim.bytes", "working_pre")
    for fi in (0, 20):
        report("anim_bury_dupe_anim", "working_pre", fi, g2, an2)


if __name__ == "__main__":
    main()