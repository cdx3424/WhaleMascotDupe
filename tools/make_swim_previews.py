# -*- coding: utf-8 -*-
"""渲染游泳类动画的鲸鱼 vs 原版预览卡片，供 gallery.html 对比。"""
import os, sys, io, json, copy
from pathlib import Path
from PIL import Image
sys.path.insert(0, r"D:\aiwork\queyang\AiMascotDupes\tools")
import render_all as R
from kanimtool.parser import Parser
from kanimtool.builder import BuildRegistry, AnimationBuilder

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
MOD = os.path.join(ROOT, "mod", "WhaleMascotDupe", "anim", "assets")
SRC = os.path.join(ROOT, "work", "anims_src", "anim_loco_swim_anim.bytes")
OUT_O = os.path.join(ROOT, "work", "preview_current", "ours", "swim")
OUT_V = os.path.join(ROOT, "work", "preview_orig", "swim")
os.makedirs(OUT_O, exist_ok=True)
os.makedirs(OUT_V, exist_ok=True)

CLIPS = [
    ("treading_loop", "踩水待机（踩水.gif）"),
    ("shallow_treading_loop", "浅水踩水（踩水.gif）"),
    ("shallow_swim_1_0_loop", "浅水游动（游泳.gif）"),
    ("swim_swim_1_0_loop", "水平游泳（游泳.gif）"),
    ("swim_swim_1_1_loop", "向右上浮游（游泳逆时针45°）"),
    ("swim_swim_1_-1_loop", "向右下潜游（游泳顺时针45°）"),
    ("swim_swim_0_1_loop", "向上浮游（游泳逆时针90°）"),
    ("swim_swim_0_-1_loop", "向下潜游（游泳顺时针90°）"),
    ("horizontal_trans_swim_1_1", "水平→右上斜游（逐帧旋转 0→-45°）"),
    ("horizontal_trans_swim_1_-1", "水平→右下斜游（逐帧旋转 0→+45°）"),
    ("horizontal_trans_swim_0_1", "水平→向上游（逐帧旋转 0→-90°）"),
    ("horizontal_trans_swim_0_-1", "水平→向下游（逐帧旋转 0→+90°）"),
    ("up_trans_swim_1_0", "向上→水平游（逐帧旋转 -90→0°）"),
    ("down_trans_swim_1_0", "向下→水平游（逐帧旋转 +90→0°）"),
    ("up_diagonal_trans_swim_1_0", "右上斜→水平游（逐帧旋转 -45→0°）"),
    ("down_diagonal_trans_swim_1_0", "右下斜→水平游（逐帧旋转 +45→0°）"),
    ("treading_trans_swim_1_0", "踩水→水平游衔接（游泳.gif）"),
    ("floor_swim_1_-1", "地面→跃入水中（翻越.gif）"),
    ("floor_swim_1_-2", "高地面→跃入水中（翻越.gif）"),
    ("floor_swim_1_0", "地面→入水（翻越.gif）"),
    ("floor_swim_0_1", "水中→上浮（翻越.gif）"),
    ("swim_floor_1_1", "水中→翻上地面（翻越.gif）"),
    ("swim_floor_1_2", "水中→翻上高地面（翻越.gif）"),
    ("swim_floor_1_0", "水中→爬出地面（翻越.gif）"),
    ("ladder_swim_0_0", "梯子→入水（爬梯.gif）"),
    ("swim_ladder_0_0", "水中→上梯（爬梯.gif）"),
    ("pole_swim_0_0", "消防杆→入水（爬梯.gif）"),
    ("swim_pole_0_0", "水中→上消防杆（爬梯.gif）"),
    ("tube_swim_0_-1", "运载管道→落水（翻越.gif）"),
]

p = Parser()

def save_webp(imgs, path):
    if len(imgs) == 1:
        imgs = imgs * 2
    imgs[0].save(path, format="webp", save_all=True, append_images=imgs[1:],
                 duration=40, loop=0, quality=82, method=4)
    return os.path.getsize(path)

# ---------- 鲸鱼：读取已部署的两个包 ----------
packs = {}
for pack in ("skin_whale_extra3", "skin_whale_extra4"):
    ad = os.path.join(MOD, pack)
    reg = BuildRegistry.from_files([
        (Path(ad, pack + "_build.bytes"), Path(ad, pack + "_0.png"))
    ], parser=p)
    an = p.parse_anim(open(os.path.join(ad, pack + "_anim.bytes"), "rb").read())
    packs[pack] = (reg, an, {a.name: a for a in an.animations})

def render_ours(clip):
    for pack, (reg, an, amap) in packs.items():
        if clip not in amap:
            continue
        frames = [copy.deepcopy(fr) for fr in amap[clip].frames]
        for fr in frames:
            keep = []
            for e in fr.elements:
                try:
                    sym, _ = reg.resolve_symbol(e.symbol)
                except LookupError:
                    continue
                if sym is not None:
                    keep.append(e)
            fr.elements = keep
        frames = [fr for fr in frames if fr.elements]
        if not frames:
            return None
        builder = AnimationBuilder(reg, frames, scale=1.0, margins=0,
                                   resampling=Image.Resampling.BICUBIC, measure_methods=("frame",))
        return [builder.draw_frame(i) for i in range(len(frames))]
    return None

# ---------- 原版 ----------
R._init_worker("orig")
oreg, known = R._reg, set(k for k in R._known if "snapto" not in k)
ganim = p.parse_anim(open(SRC, "rb").read())
onames = ganim.strings
omap = {a.name: a for a in ganim.animations}

def render_orig(clip):
    src = omap[clip].frames
    frames = []
    for k in range(len(src)):
        fr = copy.deepcopy(src[k])
        keep = []
        for e in fr.elements:
            nm = onames.get(e.symbol)
            if nm is not None and nm in known:
                keep.append(e)
        fr.elements = keep
        if fr.elements:
            frames.append(fr)
    # 用固定脚底坐标成图，保留逐帧根位移
    builder = AnimationBuilder(oreg, frames, scale=1.0, margins=0,
                               resampling=Image.Resampling.BICUBIC, measure_methods=("frame",))
    return [builder.draw_frame(i) for i in range(len(frames))]

out = []
for clip, zh in CLIPS:
    o = render_ours(clip)
    v = render_orig(clip)
    if not o or not v:
        print("SKIP", clip, bool(o), bool(v)); continue
    bo = save_webp(o, os.path.join(OUT_O, clip + ".webp"))
    bv = save_webp(v, os.path.join(OUT_V, clip + ".webp"))
    out.append({"clip": clip, "zh": zh, "ours": o[0].size, "orig": v[0].size, "frames": len(o)})
    print(clip, len(o), o[0].size, v[0].size, bo, bv)
json.dump(out, open(os.path.join(ROOT, "work", "gemini_gifs", "swim_previews.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)