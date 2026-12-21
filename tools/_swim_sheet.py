# -*- coding: utf-8 -*-
import os, sys, io
sys.path.insert(0, r"D:\aiwork\queyang\AiMascotDupes\tools")
import render_all as R
from kanimtool.parser import Parser
from kanimtool.builder import AnimationBuilder
from PIL import Image, ImageDraw

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
OUT = os.path.join(ROOT, "work", "gemini_gifs", "_swim_orig.jpg")
R._init_worker("orig")
reg = R._reg
known = set(k for k in R._known if "snapto" not in k)
p = Parser()
g = p.parse_anim(open(os.path.join(ROOT, "work", "anims_src", "anim_loco_swim_anim.bytes"), "rb").read())
name_of = g.strings

clips = ["treading_loop", "shallow_swim_1_0_loop", "swim_swim_1_0_loop", "swim_swim_0_1_loop", "swim_swim_0_-1_loop",
         "horizontal_trans_shallow_swim_1_0", "treading_trans_shallow_swim_1_0", "horizontal_trans_swim_1_-1",
         "floor_swim_1_-1", "floor_swim_0_1", "swim_floor_1_1", "swim_floor_1_2", "swim_floor_1_0", "swim_floor_0_1",
         "floor_swim_1_0", "floor_shallow_swim_1_0", "ladder_swim_0_0", "swim_ladder_0_0", "pole_swim_0_0", "swim_pole_0_0", "tube_swim_0_-1"]
by = {a.name: a for a in g.animations}
cells = []
for cn in clips:
    an = by[cn]
    src = an.frames
    idxs = [0, len(src)//3, 2*len(src)//3, len(src)-1]
    frames = []
    for k in idxs:
        import copy
        f = copy.deepcopy(src[k])
        keep = []
        for e in f.elements:
            nm = name_of.get(e.symbol)
            if nm is not None and nm in known:
                keep.append(e)
        f.elements = keep
        frames.append(f)
    frames = [f for f in frames if f.elements]
    bb = R._union_with_fixed(frames)
    for fr in frames:
        fr.bbox = list(bb)
    b = AnimationBuilder(reg, frames, scale=0.55, margins=0, measure_methods=("frame",))
    ims = [b.draw_frame(i) for i in range(len(frames))]
    row = Image.new("RGB", (sum(im.width for im in ims) + 4*(len(ims)-1), max(im.height for im in ims)), (40, 44, 52))
    x = 0
    for im in ims:
        row.paste(im, (x, 0), im)
        x += im.width + 4
    cells.append((cn, row))
    print(cn, len(src), row.size)

W = max(r.width for _, r in cells) + 200
H = sum(r.height + 4 for _, r in cells)
sheet = Image.new("RGB", (W, H), (24, 26, 32))
d = ImageDraw.Draw(sheet)
y = 0
for cn, r in cells:
    d.text((6, y + r.height//2 - 6), cn, fill=(255, 255, 180))
    sheet.paste(r, (190, y))
    y += r.height + 4
sheet.save(OUT, quality=88)
print("saved", OUT, sheet.size)
