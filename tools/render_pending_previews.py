# -*- coding: utf-8 -*-
"""按 manifest 为待补原版卡片渲染鲸鱼皮肤预览。
每一张卡片都按原版预览页的 clip 顺序与逐 clip 帧数拼接全部 clip（loop 按原版预览规则播放两遍），
使鲸鱼侧与原版页展示的动作范围和节奏一致，避免只显示代表 clip 导致方向/衔接动作看起来漏做。
"""
import os, io, json, math, copy
from collections import Counter
from pathlib import Path
from PIL import Image
from kanimtool.parser import Parser
from kanimtool.builder import BuildRegistry, AnimationBuilder

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
GIF_DIR = os.path.join(ROOT, "work", "gemini_gifs")
MANIFEST = os.path.join(GIF_DIR, "manifest.json")
PACK_MAP_PATH = os.path.join(GIF_DIR, "pack_map.json")
OUT = os.path.join(ROOT, "work", "preview_current", "ours", "pending")
os.makedirs(OUT, exist_ok=True)
MOD = os.path.join(ROOT, "mod", "WhaleMascotDupe", "anim", "assets")
ORIG_REC = os.path.join(ROOT, "work", "preview_orig", "records.json")
SRC_DIR = os.path.join(ROOT, "work", "anims_src")
CARD_MAP = os.path.join(GIF_DIR, "card_map.json")
SKIP_ORIG = {"anim_bury_dupe_anim", "anim_climb_slow_anim"}


def resample_seq(seq, length):
    if length <= 0 or not seq:
        return []
    if len(seq) == length:
        return list(seq)
    if length == 1:
        return [seq[0]]
    if len(seq) == 1:
        return [seq[0]] * length
    return [seq[int(round(k * (len(seq) - 1) / (length - 1)))] for k in range(length)]


def main():
    man = json.load(open(MANIFEST, encoding="utf-8"))
    pack_map = json.load(open(PACK_MAP_PATH, encoding="utf-8"))
    clip2kind = {}
    for kind, cfg in man.items():
        applies = cfg.get("applies_to") or [cfg["vanilla"].replace("_kanim", "_anim")]
        for recname in applies:
            for c in (cfg.get("clips") or []):
                clip2kind.setdefault(recname, {})[c] = kind

    recs = json.load(open(ORIG_REC, encoding="utf-8"))
    pages = []
    usage = Counter()
    for r in recs:
        if not r.get("ok") or not r.get("files") or r["name"] in SKIP_ORIG:
            continue
        for f in r["files"]:
            pages.append((r, f))
            for c in f["clips"]:
                k = clip2kind.get(r["name"], {}).get(c)
                if k:
                    usage[(k, c)] += 1

    p = Parser()
    orig_len_cache = {}

    def orig_clip_len(src_anim, clip):
        if src_anim not in orig_len_cache:
            path = os.path.join(SRC_DIR, src_anim)
            if os.path.exists(path):
                g = p.parse_anim(open(path, "rb").read())
                orig_len_cache[src_anim] = {a.name: len(a.frames) for a in g.animations}
            else:
                orig_len_cache[src_anim] = {}
        return orig_len_cache[src_anim].get(clip)

    regs = {}
    gcache = {}
    frame_cache = {}

    def kind_pack(kind):
        pk = man[kind].get("preview_pack") or pack_map.get(kind, "skin_whale_" + kind)
        # merge 之后 extra1/3/4 已并入 skin_whale_base，预览也要从合并包读取。
        if not os.path.isdir(os.path.join(MOD, pk)) and pk != "skin_whale_base" \
                and os.path.isdir(os.path.join(MOD, "skin_whale_base")):
            return "skin_whale_base"
        return pk

    def ensure_pack(pack):
        if pack not in regs:
            asset_dir = os.path.join(MOD, pack)
            if not os.path.isdir(asset_dir):
                return False
            regs[pack] = BuildRegistry.from_files([
                (Path(asset_dir, "%s_build.bytes" % pack),
                 Path(asset_dir, "%s_0.png" % pack))
            ], parser=p)
            gcache[pack] = p.parse_anim(open(os.path.join(asset_dir, "%s_anim.bytes" % pack), "rb").read())
        return True

    def render_clip(kind, clip):
        pack = kind_pack(kind)
        if not ensure_pack(pack):
            return None
        cfgk = man.get(kind) or {}
        actual = clip
        if cfgk.get("clip_prefix") and clip in (cfgk.get("prefix_clips") or []):
            actual = cfgk["clip_prefix"] + clip
        key = (pack, actual)
        if key in frame_cache:
            return frame_cache[key]
        ans = [a for a in gcache[pack].animations if a.name == actual]
        if not ans:
            return None
        frames = ans[0].frames
        # 预览图集里没有原版道具符号（如地质调谐仪的烧杯/液滴）时只渲染鲸鱼人物本体，游戏内由原版 build 提供这些符号
        frames = [copy.deepcopy(fr) for fr in frames]
        for fr in frames:
            keep = []
            for e in fr.elements:
                try:
                    sym, _ = regs[pack].resolve_symbol(e.symbol)
                except LookupError:
                    continue
                if sym is not None:
                    keep.append(e)
            fr.elements = keep
        builder = AnimationBuilder(regs[pack], frames, scale=1.0, margins=0,
                                   resampling=Image.Resampling.BICUBIC, measure_methods=("frame",))
        imgs = [builder.draw_frame(i) for i in range(len(frames))]
        pivot = tuple(builder._compositor.canvas_info.pivot)
        result = (imgs, pivot)
        if usage[(kind, clip)] > 1:
            frame_cache[key] = result
        return result

    card_map = {}
    for r, f in pages:
        src = f["file"]
        clips = f["clips"]
        parts = []
        kinds_seen = []
        missing = []
        for c in clips:
            kind = clip2kind.get(r["name"], {}).get(c)
            if not kind:
                missing.append(c)
                break
            special = None
            if kind == "arcade" and "playertwo" in r["name"]:
                special = {"working_pre": "r_working_pre", "working_loop_two_p": "r_working_loop_two_p",
                           "working_pst": "r_working_pst"}.get(c)
            rendered = render_clip(kind, special or c)
            if not rendered:
                missing.append(c)
                break
            raw_imgs, pivot = rendered
            length = orig_clip_len(man[kind].get("src_anim", ""), c) or len(raw_imgs)
            seq = resample_seq(raw_imgs, length)
            if c.endswith("_loop"):
                seq = seq * 2
            parts.append((seq, pivot))
            if kind not in kinds_seen:
                kinds_seen.append(kind)
        if missing:
            print("SKIP missing", src, missing)
            continue
        # 各 clip 的画布大小不同，但 canvas_info.pivot 就是原版脚下原点；
        # 先用世界坐标求并集，再统一贴到同一张透明画布上，保证多 clip 拼接不跳位。
        left = top = float("inf")
        right = bottom = float("-inf")
        for seq, pivot in parts:
            px, py = pivot
            for im in seq:
                w, h = im.size
                left = min(left, -px)
                top = min(top, -py)
                right = max(right, w - px)
                bottom = max(bottom, h - py)
        cw = int(math.ceil(right - left))
        ch = int(math.ceil(bottom - top))
        all_imgs = []
        for seq, pivot in parts:
            px, py = pivot
            ox = int(round(-left - px))
            oy = int(round(-top - py))
            for im in seq:
                canvas_im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                canvas_im.paste(im, (ox, oy), im)
                all_imgs.append(canvas_im)
        target = int(f.get("frames") or len(all_imgs))
        if len(all_imgs) != target:
            all_imgs = resample_seq(all_imgs, target)
        save = all_imgs if len(all_imgs) > 1 else [all_imgs[0], all_imgs[0]]
        buf = io.BytesIO()
        save[0].save(buf, format="webp", save_all=True, append_images=save[1:],
                     duration=100, loop=0, quality=82, method=4)
        blob = buf.getvalue()
        flat = src.replace("/", "__").replace(".webp", ".webp")
        open(os.path.join(OUT, flat), "wb").write(blob)
        zhs, gifs = [], []
        for k in kinds_seen:
            z = man[k].get("zh", k)
            if z not in zhs:
                zhs.append(z)
            g = man[k].get("gif")
            if g and g not in gifs:
                gifs.append(g)
        card_map[src] = {
            "kind": kinds_seen[0] if kinds_seen else "",
            "kinds": kinds_seen,
            "clip": clips[0] if clips else "",
            "page_clips": clips,
            "zh": " + ".join(zhs),
            "gifs": gifs,
            "ours": "pending/" + flat,
            "frames": len(all_imgs),
            "bytes": len(blob),
            "all_clips": clips,
        }
        print(src, "->", "+".join(kinds_seen), len(clips), "clips", len(all_imgs), "f", len(blob), "B")
    json.dump(card_map, open(CARD_MAP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("cards filled", len(card_map))


if __name__ == "__main__":
    main()