# -*- coding: utf-8 -*-
"""测量当前图集包各动作的基准高度，并与原版同 clip 的脚底/底部包围盒对比，生成 floor_fix.json。
floor_fix 按 kind 存追加到动画平移 by 上的修正（正值=屏幕向下）。
"""
import os, sys, json, copy
from pathlib import Path
import numpy as np
from PIL import Image
from kanimtool.parser import Parser
from kanimtool.builder import BuildRegistry, AnimationBuilder

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
REF = os.path.join(ROOT, "reference")
SRC = os.path.join(ROOT, "work", "anims_src")
GIF_DIR = os.path.join(ROOT, "work", "gemini_gifs")
MANIFEST = os.path.join(GIF_DIR, "manifest.json")
FIX_PATH = os.path.join(GIF_DIR, "floor_fix.json")
PACK_MAP = os.path.join(GIF_DIR, "pack_map.json")
KANIM = os.path.join(ROOT, "work", "kanim")

p = Parser()
body = p.parse_build(open(os.path.join(REF, "body_comp_default_build.bytes"), "rb").read())
body_names = set(body.strings.values())
orig_reg = BuildRegistry.from_files([(Path(REF, "body_comp_default_build.bytes"), Path(REF, "body_comp_default_0.png"))], parser=p)

orig_g_cache = {}
def orig_group(fn):
    if fn not in orig_g_cache:
        orig_g_cache[fn] = p.parse_anim(open(os.path.join(SRC, fn), "rb").read())
    return orig_g_cache[fn]

def filtered_frames(reg, frames):
    out = []
    for fr in frames:
        nf = copy.deepcopy(fr)
        keep = []
        for e in nf.elements:
            try:
                s, _ = reg.resolve_symbol(e.symbol)
            except LookupError:
                continue
            if s is not None:
                keep.append(e)
        nf.elements = keep
        out.append(nf)
    return out

meas_cache = {}
def measure(reg, pack, g, clip, cache_key=None, filter_missing=False):
    if cache_key and cache_key in meas_cache:
        return meas_cache[cache_key]
    an = next((a for a in g.animations if a.name == clip), None)
    if an is None:
        return None
    frames = an.frames
    if filter_missing:
        frames = filtered_frames(reg, frames)
    frames = [f for f in frames if f.elements]
    if not frames:
        return None
    b = AnimationBuilder(reg, frames, scale=1.0, margins=0, resampling=Image.Resampling.NEAREST, measure_methods=("frame",))
    px, py = b._compositor.canvas_info.pivot
    y0s, y1s = [], []
    for i in range(len(frames)):
        im = b.draw_frame(i)
        a = np.array(im)[..., 3] > 8
        ys, xs = np.where(a)
        if len(xs):
            y0s.append(ys.min() - py); y1s.append(ys.max() - py)
    if not y0s:
        return None
    res = (float(min(y0s)), float(max(y1s)))
    if cache_key:
        meas_cache[cache_key] = res
    return res

def orig_measure(fn, clip):
    g = orig_group(fn)
    an = next((a for a in g.animations if a.name == clip), None)
    if an is None:
        return None
    frames = []
    for f in an.frames:
        nf = copy.deepcopy(f)
        nf.elements = [e for e in nf.elements if g.strings.get(e.symbol) in body_names]
        frames.append(nf)
    frames = [f for f in frames if f.elements]
    if not frames:
        return None
    return measure(orig_reg, "orig", type("G", (), {"animations": [type("A", (), {"name": clip, "frames": frames})()]})(), clip, (fn, clip), False)

packs = {}
def pack_objs(pack):
    if pack not in packs:
        ad = os.path.join(KANIM, pack)
        reg = BuildRegistry.from_files([(Path(ad, pack + "_build.bytes"), Path(ad, pack + "_0.png"))], parser=p)
        g = p.parse_anim(open(os.path.join(ad, pack + "_anim.bytes"), "rb").read())
        packs[pack] = (reg, g)
    return packs[pack]

fix = {}
if os.path.exists(FIX_PATH):
    fix = json.load(open(FIX_PATH, encoding="utf-8"))
man = json.load(open(MANIFEST, encoding="utf-8"))
pack_map = json.load(open(PACK_MAP, encoding="utf-8"))

rows = []
def handle(key, pack, actual_clip, orig_fn, orig_clip, label=""):
    reg, g = pack_objs(pack)
    cur = measure(reg, pack, g, actual_clip, (pack, actual_clip), True)
    if cur is None:
        print("SKIP no ours clip", key, actual_clip); return
    tgt = orig_measure(orig_fn, orig_clip)
    if tgt is None:
        og = orig_group(orig_fn)
        alt = og.animations[0].name if og.animations else None
        print("WARN orig clip missing", key, orig_fn, orig_clip, "fallback", alt)
        if alt is None: return
        tgt = orig_measure(orig_fn, alt)
    delta = tgt[1] - cur[1]
    old = float(fix.get(key, 0.0))
    new = round(old + delta, 2)
    rows.append((key, label or actual_clip, round(cur[0], 1), round(cur[1], 1), round(tgt[0], 1), round(tgt[1], 1), round(delta, 2), old, new))
    if abs(new) < 0.05:
        fix.pop(key, None)
    else:
        fix[key] = new

# 基础包
for key, actual, orig_fn, orig_clip in [
    ("bury", "whale_bury_pre", "anim_bury_dupe_anim.bytes", "working_pre"),
    ("climb", "ladder_ladder_0_1_loop", "anim_climb_slow_anim.bytes", "ladder_ladder_0_1_loop"),
    ("idle", "idle_default", "anim_idles_default_anim.bytes", "idle_default"),
    ("walk", "floor_floor_1_0_loop", "anim_loco_new_anim.bytes", "floor_floor_1_0_loop"),
    ("pole", "floor_pole_0_0", "anim_loco_firepole_anim.bytes", "floor_pole_0_0"),
]:
    if not os.path.exists(os.path.join(KANIM, "skin_whale_base", "skin_whale_base_anim.bytes")):
        break
    handle(key, "skin_whale_base", actual, orig_fn, orig_clip)

# manifest 中实际构建/复用的 kind
for key, cfg in man.items():
    if cfg.get("virtual_clips"):
        continue
    if not cfg.get("build", True) and not cfg.get("reuse_symbol_kind"):
        continue
    clips = cfg.get("clips") or []
    if not clips:
        continue
    pref = cfg.get("clip_prefix") or ""
    pset = set(cfg.get("prefix_clips") or [])
    reuse = bool(cfg.get("reuse_symbol_kind"))
    def actual_of(c):
        return c if reuse else ((pref + c) if (pref and c in pset) else c)
    # 选代表性 clip：优先 idle_loop / 含 idle 的 loop / working_loop / 第一个 loop / 首个
    pick = None
    for c in clips:
        if "idle_loop" in c: pick = c; break
    if pick is None:
        for c in clips:
            if c == "working_loop": pick = c; break
    if pick is None:
        for c in clips:
            if "loop" in c: pick = c; break
    if pick is None:
        pick = clips[0]
    pack = pack_map.get(key)
    if not pack:
        continue
    handle(key, pack, actual_of(pick), cfg["src_anim"], pick, pick)

rows.sort()
print("key | clip | ours(top,bot) -> target(top,bot) | delta | old -> new")
for r in rows:
    print("%-20s %-24s (%7.1f,%7.1f) -> (%7.1f,%7.1f)  d=%+6.2f  %6.2f -> %6.2f" % r)
json.dump(fix, open(FIX_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", FIX_PATH, "keys", len(fix))