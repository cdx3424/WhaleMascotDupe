# -*- coding: utf-8 -*-
"""把当前已部署的 skin_whale_* 资源渲染成画廊预览动图（work/preview_current/ours/*.webp）。"""
import os, io, json
from pathlib import Path
from PIL import Image
from kanimtool.parser import Parser
from kanimtool.builder import BuildRegistry, AnimationBuilder

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
OUT = os.path.join(ROOT, "work", "preview_current", "ours")
os.makedirs(OUT, exist_ok=True)
MOD = os.path.join(ROOT, "mod", "WhaleMascotDupe", "anim", "assets")

SPECS = [
    # (out_file, kind, clip, title, note)
    ("bury_dupe.webp", "bury", "working_pre", "bury · 挖掘", "1.gif · 30帧 · working_pre"),
    ("climb_up.webp", "climb", "ladder_ladder_0_1_loop", "climb · 上爬", "2.gif · 30帧 · ladder_ladder_0_1_loop"),
    ("climb_down.webp", "climb", "ladder_ladder_0_-1_loop", "climb · 下爬", "2.gif 反向 · 30帧 · ladder_ladder_0_-1_loop"),
    ("idle_default.webp", "idle", "idle_default", "idle · 地面待机", "3.gif · 30帧 · idle_default"),
    ("idle_ladder.webp", "idle", "ladder_idle", "ladder_idle · 梯子待机", "5.gif 第6帧 · 1帧"),
    ("idle_pole.webp", "idle", "pole_idle", "pole_idle · 滑竿待机", "5.gif 第6帧 · 1帧"),
    ("walk.webp", "walk", "floor_floor_1_0_loop", "walk · 走路", "4.gif · 30帧（已镜像）· floor_floor_1_0_loop"),
    ("pole_jump.webp", "pole", "floor_pole_0_0", "pole · 跳上滑竿", "5.gif 0-11帧 · floor_pole_*"),
    ("pole_up.webp", "pole", "pole_pole_0_1_loop", "pole · 上爬滑竿", "5.gif 12-21帧 · pole_pole_0_1_loop"),
    ("pole_down.webp", "pole", "pole_pole_0_-1_loop", "pole · 下滑", "5.gif 22-29帧 · pole_pole_0_-1_loop"),
]

p = Parser()
regs = {}
metas = []
for fn, kind, clip, title, note in SPECS:
    d = os.path.join(MOD, "skin_whale_" + kind)
    if kind not in regs:
        regs[kind] = BuildRegistry.from_files([
            (Path(d, "skin_whale_%s_build.bytes" % kind), Path(d, "skin_whale_%s_0.png" % kind))
        ], parser=p)
    g = p.parse_anim(open(os.path.join(d, "skin_whale_%s_anim.bytes" % kind), "rb").read())
    an = [a for a in g.animations if a.name == clip][0]
    frames = an.frames
    builder = AnimationBuilder(regs[kind], frames, scale=1.0, margins=0,
                               resampling=Image.Resampling.BICUBIC, measure_methods=("frame",))
    images = [builder.draw_frame(i) for i in range(len(frames))]
    save = images if len(images) > 1 else [images[0], images[0]]
    buf = io.BytesIO()
    save[0].save(buf, format="webp", save_all=True, append_images=save[1:],
                 duration=100, loop=0, quality=82, method=4)
    blob = buf.getvalue()
    open(os.path.join(OUT, fn), "wb").write(blob)
    metas.append(dict(file="ours/" + fn, title=title, note=note, frames=len(images), bytes=len(blob)))
    print(fn, len(images), "frames", len(blob), "bytes", images[0].size)
json.dump(metas, open(os.path.join(ROOT, "work", "preview_current", "ours.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)