# -*- coding: utf-8 -*-
"""Render exact vanilla clips matching current skin actions -> work/preview_current/vanilla/*.webp"""
import os, sys, io
sys.path.insert(0, r"D:\aiwork\queyang\AiMascotDupes\tools")
import render_all as R
from kanimtool.parser import Parser
from kanimtool.builder import AnimationBuilder

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
OUT = os.path.join(ROOT, "work", "preview_current", "vanilla")
os.makedirs(OUT, exist_ok=True)
R._init_worker("orig")
reg = R._reg
known = R._known
p = Parser()

SPECS = [
    # out_file, anim_name, clip
    ("idle_ladder.webp", "anim_idles_default_anim", "ladder_idle"),
    ("idle_pole.webp", "anim_idles_default_anim", "pole_idle"),
    ("walk.webp", "anim_loco_new_anim", "floor_floor_1_0_loop"),
    ("pole_jump.webp", "anim_loco_firepole_anim", "floor_pole_0_0"),
    ("pole_up.webp", "anim_loco_firepole_anim", "pole_pole_0_1_loop"),
    ("pole_down.webp", "anim_loco_firepole_anim", "pole_pole_0_-1_loop"),
]

for fn, name, clip in SPECS:
    g = p.parse_anim(open(os.path.join(ROOT, "work", "anims_src", name + ".bytes"), "rb").read())
    an = [a for a in g.animations if a.name == clip][0]
    name_of = g.strings
    frames = []
    for f in an.frames:
        keep = []
        for e in f.elements:
            nm = name_of.get(e.symbol)
            if nm is not None and nm in known:
                keep.append(e)
        f.elements = keep
        if keep:
            frames.append(f)
    bb = R._union_with_fixed(frames)
    for fr in frames:
        fr.bbox = list(bb)
    builder = AnimationBuilder(reg, frames, scale=2.0, margins=0,
                               resampling=__import__("PIL.Image", fromlist=["Image"]).Resampling.BICUBIC,
                               measure_methods=("frame",))
    images = [builder.draw_frame(i) for i in range(len(frames))]
    buf = io.BytesIO()
    images[0].save(buf, format="webp", save_all=True, append_images=images[1:],
                   duration=33, loop=0, quality=85, method=4)
    blob = buf.getvalue()
    open(os.path.join(OUT, fn), "wb").write(blob)
    print(fn, len(frames), "frames", len(blob), "bytes", images[0].size)