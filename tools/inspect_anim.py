# -*- coding: utf-8 -*-
"""查看一个 anim 文件里有哪些 clip、每帧元素里是否含我们需要的模板/锚点。
用法: python inspect_anim.py <anim.bytes> [更多文件...]"""
import sys, os, math
sys.path.insert(0, r"D:\aiwork\queyang\AiMascotDupes\tools")
from kanimtool.parser import Parser

NEED = ["torso", "arm_sleeve", "skirt", "neck", "snapto_pivot", "snapto_headshape", "belt", "leg", "pelvis"]
for path in sys.argv[1:]:
    p = Parser()
    g = p.parse_anim(open(path, "rb").read())
    print("=====", os.path.basename(path), "anims:", len(g.animations))
    for an in g.animations:
        f0 = an.frames[0]
        names0 = [g.strings.get(e.symbol) for e in f0.elements]
        miss = {n: sum(1 for fr in an.frames if n not in [g.strings.get(e.symbol) for e in fr.elements]) for n in NEED}
        miss = {k: v for k, v in miss.items() if v}
        seqfr = sorted(set(e.frame for fr in an.frames for e in fr.elements))
        print(f"  {an.name:28s} frames={len(an.frames):3d} rate={an.frame_rate:5.1f} nelem={len(names0):2d} "
              f"seqfr_range=({seqfr[0]},{seqfr[-1]}) 缺失={miss}")