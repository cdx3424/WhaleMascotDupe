# -*- coding: utf-8 -*-
"""把 manifest 里的 Gemini GIF 合并打包成最少数量的额外版 KAnim（每包 1 张 4096x4096 图集）。
避免每个动作单独占一个 atlas，超过 KAnim 批次 13 个 atlas 上限导致游戏闪红框。
输出:
  work/kanim/skin_whale_extraN/{skin_whale_extraN_0.png,_build.bytes,_anim.bytes}
  work/gemini_gifs/pack_map.json  (kind -> extraN)
  work/gemini_gifs/build_report.json
"""
import os, sys, json, struct, argparse, math
import numpy as np
from PIL import Image, ImageOps
from kanimtool.parser import Parser

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_bury_gif import cut_fake_bg, sdbm_lower, kstr, TW, TH, BW, BH, SCALE, FLOOR_Y, load_floor_fix

GIF_DIR = os.path.join(ROOT, "work", "gemini_gifs")
MANIFEST = os.path.join(GIF_DIR, "manifest.json")
FLOOR_FIX = load_floor_fix()
KANIM_DIR = os.path.join(ROOT, "work", "kanim")
SRC_DIR = os.path.join(ROOT, "work", "anims_src")
PACK_MAP = os.path.join(GIF_DIR, "pack_map.json")
REPORT = os.path.join(GIF_DIR, "build_report.json")
MAX_TEX = 4096
SKIN_PREFIX = "skin_whale_"
SYMBOL_PREFIX = "wa_"
USE_FLOOR_FIX = True
_ORIG_CACHE = {}
_ROT_CACHE = {}
_OVERLAY_CACHE = {}
_ANCHOR_CACHE = {}
# 原版激光/连线特效通过 KBatchedAnimTracker 追踪角色动画里的手部挂点；
# 替换动画每帧只写了一个整张 GIF 的符号，会丢掉该挂点，导致 DigEffect 等连线被隐藏。
ANCHOR_PACK_SYMBOLS = {
    "skin_whale_extra1": ("snapTo_rgtHand",),
    # extra4/extra5 里的收获、远程建造动作也要挂点，否则 BuildEffect 激光束会因找不到
    # snapTo_rgtHand 被 KBatchedAnimTracker 隐藏。
    "skin_whale_extra4": ("snapTo_rgtHand",),
    "skin_whale_extra5": ("snapTo_rgtHand",),
    # extra6 的远程拾取/供应动画同样需要手部挂点，供原版 OreAbsorbId 吸取/投放连线追踪。
    "skin_whale_extra6": ("snapTo_rgtHand",),
}


def load_orig_overlay(src_anim, clip, symbols):
    """读取原版 clip 每一帧的 bbox，以及指定非人物道具符号的原始元素（保留原版位置/动效）。"""
    key = (src_anim, clip, tuple(symbols))
    if key in _OVERLAY_CACHE:
        return _OVERLAY_CACHE[key]
    path = os.path.join(SRC_DIR, src_anim)
    want = set(symbols)
    frames = []
    g = Parser().parse_anim(open(path, "rb").read())
    an = next((a for a in g.animations if a.name == clip), None)
    if an is not None:
        for fr in an.frames:
            props = []
            for e in fr.elements:
                nm = g.strings.get(e.symbol)
                if nm in want:
                    props.append(e)
            frames.append((tuple(fr.bbox), props))
    _OVERLAY_CACHE[key] = frames
    return frames


def load_orig_rot(src_anim):
    """读取原版 anim 每个 clip 逐帧躯干旋转矩阵（去缩放后的纯旋转），用于静态背面图随管道方向旋转。"""
    if src_anim in _ROT_CACHE:
        return _ROT_CACHE[src_anim]
    path = os.path.join(SRC_DIR, src_anim)
    out = {}
    if os.path.exists(path):
        g = Parser().parse_anim(open(path, "rb").read())
        for a in g.animations:
            rots = []
            for fr in a.frames:
                mat = (1.0, 0.0, 0.0, 1.0)
                for e in fr.elements:
                    if g.strings.get(e.symbol) == "torso":
                        # parser 输出为行主序 (m00, m01, tx, m10, m11, ty)
                        m00, m01, _, m10, m11, _ = [float(x) for x in e.transform]
                        n1 = math.hypot(m00, m10) or 1.0   # 第 1 列（去 x 缩放）
                        n2 = math.hypot(m01, m11) or 1.0   # 第 2 列（去 y 缩放）
                        mat = (m00 / n1, m01 / n2, m10 / n1, m11 / n2)
                        break
                rots.append(mat)
            if rots:
                out[a.name] = rots
    _ROT_CACHE[src_anim] = out
    return out


def load_orig(src_anim):
    """读取原版 anim，提取每个 clip 逐帧 snapto_pivot 根位移（脚下原点轨迹）。"""
    if src_anim in _ORIG_CACHE:
        return _ORIG_CACHE[src_anim]
    path = os.path.join(SRC_DIR, src_anim)
    out = {}
    if os.path.exists(path):
        g = Parser().parse_anim(open(path, "rb").read())
        for a in g.animations:
            pts = []
            for fr in a.frames:
                p = (0.0, 0.0)
                for e in fr.elements:
                    if g.strings.get(e.symbol) == "snapto_pivot":
                        p = (float(e.transform[2]), float(e.transform[5]))
                        break
                pts.append(p)
            if pts:
                x0, y0 = pts[0]
                pts = [(x - x0, y - y0) for x, y in pts]
            out[a.name] = pts
    _ORIG_CACHE[src_anim] = out
    return out


def load_orig_anchors(src_anim, clip, symbols):
    """读取原版 clip 每帧的挂点元素，用于在替换动画里保留激光连线的手部锚点。"""
    key = (src_anim, clip, tuple(symbols))
    if key in _ANCHOR_CACHE:
        return _ANCHOR_CACHE[key]
    path = os.path.join(SRC_DIR, src_anim)
    want = {sdbm_lower(s) for s in symbols}
    frames = None
    if os.path.exists(path):
        g = Parser().parse_anim(open(path, "rb").read())
        an = next((a for a in g.animations if a.name == clip), None)
        if an is not None:
            frames = []
            for fr in an.frames:
                props = []
                for e in fr.elements:
                    if e.symbol in want:
                        props.append((e.symbol, tuple(e.mult_alpha), tuple(e.transform)))
                frames.append(props)
            if not any(frames):
                frames = None
    _ANCHOR_CACHE[key] = frames
    return frames


def resample_seq(seq, L):
    if L <= 0 or not seq:
        return []
    if len(seq) == L:
        return list(seq)
    if L == 1:
        return [seq[0]]
    if len(seq) == 1:
        return [seq[0]] * L
    return [seq[int(round(k * (len(seq) - 1) / (L - 1)))] for k in range(L)]


def clips_with_motion(cfg, n, orig):
    clips = cfg["clips"]
    custom = cfg.get("clip_ranges") or {}
    seqs = cfg.get("clip_sequences") or {}
    has_loop = any((not c.endswith("_pre") and not c.endswith("_pst")) for c in clips)
    out = []
    offsets = {}
    for c in clips:
        if c in seqs:
            idx = list(seqs[c])
        elif c in custom:
            a, b = custom[c]
            idx = list(range(max(0, int(a)), min(n, int(b))))
        elif c.endswith("_pre"):
            idx = list(range(min(6, n))) if has_loop else list(range(n // 2))
        elif c.endswith("_pst"):
            idx = list(range(max(0, n - 6), n)) if has_loop else list(range(n // 2, n))
        else:
            idx = list(range(n))
        if cfg.get("match_orig_frames") and c in orig and orig[c]:
            idx = resample_seq(idx, len(orig[c]))
        if cfg.get("root_motion") and c in orig:
            piv = orig[c]
            offsets[c] = piv if len(piv) == len(idx) else resample_seq(piv, len(idx))
        out.append((c, idx))
    return out, offsets


def ranges_for_clips(clips, n, cfg=None):
    custom = (cfg or {}).get("clip_ranges") or {}
    has_loop = any((not c.endswith("_pre") and not c.endswith("_pst")) for c in clips)
    out = []
    for c in clips:
        if c in custom:
            a, b = custom[c]
            idx = list(range(max(0, int(a)), min(n, int(b))))
        elif c.endswith("_pre"):
            idx = list(range(min(6, n))) if has_loop else list(range(n // 2))
        elif c.endswith("_pst"):
            idx = list(range(max(0, n - 6), n)) if has_loop else list(range(n // 2, n))
        else:
            idx = list(range(n))
        out.append((c, idx))
    return out


def apply_clip_prefix(cfg, clips, offsets):
    """给指定 clip 名加皮肤专属前缀，避免 working_* 常驻 override 抢占其他交互动画。"""
    pref = cfg.get("clip_prefix")
    pset = set(cfg.get("prefix_clips") or [])
    if not pref or not pset:
        return clips, offsets
    out = []
    off2 = {}
    for c, idx in clips:
        nc = pref + c if c in pset else c
        out.append((nc, idx))
        if c in offsets:
            off2[nc] = offsets[c]
    return out, off2


def prepare_kind(kind, cfg):
    """读取 GIF、抠底、计算裁剪盒与脚底对齐，返回该动作的帧瓦片与几何信息。"""
    gif_path = os.path.join(GIF_DIR, cfg["gif"])
    if not os.path.exists(gif_path):
        raise FileNotFoundError(gif_path)
    im = Image.open(gif_path)
    frames = []
    for i in range(im.n_frames):
        im.seek(i)
        f = im.convert("RGBA")
        if f.size != (TW, TH):
            f = f.resize((TW, TH), Image.LANCZOS)
        arr = np.array(f)
        # 部分新素材是真正的透明底 GIF（alpha=0 占大部分像素）；旧素材是烘焙了棋盘格的假透明。
        # 旧素材必须走 cut_fake_bg 从 RGB 里抠；真透明 GIF 直接沿用 alpha，否则会把透明索引的
        # 黑色 RGB 当成实心背景保留下来，游戏里出现整块黑框。
        if (arr[..., 3] < 128).mean() > 0.30:
            frames.append(Image.fromarray(arr, "RGBA"))
        else:
            rgb, alpha = cut_fake_bg(arr[..., :3].copy())
            frames.append(Image.fromarray(np.dstack([rgb, alpha]), "RGBA"))
    # 可选：把 GIF 人物本体左右镜像，使基础朝向与原版 clip 一致（向左由游戏运行时 FlipX 再镜像一次）
    if cfg.get("mirror_frames"):
        frames = [ImageOps.mirror(f) for f in frames]
    # 可选：逐帧把最低点钉到同一地板线，避免 AI 生成的坐/站过渡帧悬空
    if cfg.get("pin_floor"):
        bs = []
        for f in frames:
            ys = np.where(np.array(f)[..., 3] > 8)[0]
            bs.append(int(ys.max()) if len(ys) else 180)
        target = max(bs)
        pinned = []
        for f, b in zip(frames, bs):
            dy = target - b
            if dy == 0:
                pinned.append(f)
            else:
                g = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
                g.paste(f, (0, dy))
                pinned.append(g)
        frames = pinned
    n = len(frames)
    bottoms = []
    for f in frames:
        ys = np.where(np.array(f)[..., 3] > 8)[0]
        if len(ys):
            bottoms.append(int(ys.max()))
    foot_py = int(cfg["foot_py"]) if "foot_py" in cfg else (max(bottoms) if bottoms else 341)
    up = FLOOR_Y + (foot_py - 180.0) * 2.0 * SCALE
    ty = -up

    mask = np.zeros((TH, TW), bool)
    for f in frames:
        mask |= np.array(f)[..., 3] > 8
    ys, xs = np.where(mask)
    x0 = max(0, int(xs.min()) - 8); x1 = min(TW, int(xs.max()) + 9)
    y0 = max(0, int(ys.min()) - 8); y1 = min(TH, int(ys.max()) + 9)
    cw, ch = x1 - x0, y1 - y0
    tiles = [f.crop((x0, y0, x1, y1)) for f in frames]
    dcx = (x0 + cw / 2.0) - TW / 2.0
    dcy = (y0 + ch / 2.0) - TH / 2.0
    w_s = cw * 2.0 * SCALE
    h_s = ch * 2.0 * SCALE
    bcx = dcx * 2.0 * SCALE
    bcy = -dcy * 2.0 * SCALE
    # 可选：在 KAnim 几何层整体缩放人物（不增加贴图占用，也不会被 360 帧顶裁掉镐子）。
    # 以脚底 foot_py 为锚点缩放，缩放后脚底位置保持与缩放前一致，再由 y_fix 统一对地。
    size_scale = float(cfg.get("size_scale", 1.0))
    if abs(size_scale - 1.0) > 1e-6:
        py = (2 * y1 - 360) * SCALE
        rfoot = (foot_py - y0) * 2.0 * SCALE - py
        ty += (1.0 - size_scale) * rfoot
        w_s *= size_scale
        h_s *= size_scale
        bcx *= size_scale
        bcy *= size_scale
    orig = {}
    if cfg.get("root_motion") or cfg.get("match_orig_frames"):
        orig = load_orig(cfg["src_anim"])
        for ea in (cfg.get("extra_src_anims") or []):
            orig.update(load_orig(ea))
    clip_names, offsets = clips_with_motion(cfg, n, orig)
    clip_names, offsets = apply_clip_prefix(cfg, clip_names, offsets)
    x_off = float(cfg.get("x_shift_px", 0.0)) * 2.0 * SCALE
    return {
        "kind": kind, "zh": cfg.get("zh", kind), "gif": cfg["gif"],
        "cfg": cfg, "frames": n, "cell": [cw, ch], "tiles": tiles,
        "foot_py": foot_py, "ty": ty, "w_s": w_s, "h_s": h_s, "x_off": x_off,
        "bcx": bcx, "bcy": bcy, "clips": clip_names, "offsets": offsets,
        "k": size_scale,
        "sym": SYMBOL_PREFIX + kind + "_901",
        "h_sym": sdbm_lower(SYMBOL_PREFIX + kind + "_901"),
        "y_fix": float(cfg["y_fix"]) if "y_fix" in cfg else (float(FLOOR_FIX.get(kind, 0.0)) if USE_FLOOR_FIX else 0.0),
    }


def prepare_reuse(kind, cfg, base):
    """复用同包已有 kind 的图集符号，只追加新 clip（例如管道内移动直接用背面静态帧）。"""
    orig = load_orig(cfg["src_anim"])
    orig_rot = load_orig_rot(cfg["src_anim"])
    frame = int(cfg.get("static_frame", 0))
    clips = []
    offsets = {}
    rotations = {}
    for c in cfg["clips"]:
        pts = orig.get(c) or [(0.0, 0.0)]
        nc = c
        pref = cfg.get("clip_prefix")
        if pref and c in set(cfg.get("prefix_clips") or []):
            nc = pref + c
        clips.append((nc, [frame] * len(pts)))
        if cfg.get("root_motion"):
            offsets[nc] = list(pts)
        if cfg.get("orig_rotation") and c in orig_rot:
            rotations[nc] = resample_seq(orig_rot[c], len(pts))
    item = dict(base)
    item.update({
        "kind": kind, "zh": cfg.get("zh", kind), "gif": cfg["gif"], "cfg": cfg,
        "frames": 1, "clips": clips, "offsets": offsets, "rotations": rotations, "virtual": True,
        "reuse_from": base["kind"], "static_frame": frame,
        "y_fix": float(cfg["y_fix"]) if "y_fix" in cfg else (float(FLOOR_FIX.get(kind, 0.0)) if USE_FLOOR_FIX else 0.0),
    })
    return item


def try_layout(items, ts):
    """按给定纹理缩放系数尝试单张 4096x4096 装箱，返回总高度或 None。"""
    order = sorted(items, key=lambda it: (-int(round(it["cell"][1] * ts)), -int(round(it["cell"][0] * ts)), it["kind"]))
    y = 0
    lay = []
    for it in order:
        cw, ch = it["cell"]
        tw = max(1, int(round(cw * ts)))
        th = max(1, int(round(ch * ts)))
        cols = max(1, MAX_TEX // tw)
        rows = (it["frames"] + cols - 1) // cols
        need_h = rows * th
        if y + need_h > MAX_TEX:
            return None
        lay.append((it, 0, y, cols, tw, th))
        y += need_h
    return y, lay


def choose_layout(items):
    """自动选最高的纹理缩放，把全部额外动作塞进单张 4096x4096 图集。"""
    # 1% 步进找最高可容纳缩放，避免 0.5 -> 0.45 -> 0.4 这种粗颗粒降清晰度
    for pct in range(100, 29, -1):
        ts = pct / 100.0
        r = try_layout(items, ts)
        if r is not None:
            return ts, r[0], r[1]
    return None


def prepare_virtual(kind, cfg, items_by_kind, pack_of_kind):
    """不新增纹理/符号，把已有 kind 的帧重组成若干虚拟 clip（表情/状态/复用动作）。"""
    vc = cfg.get("virtual_clips") or {}
    pref = cfg.get("clip_prefix")
    pset = set(cfg.get("prefix_clips") or [])
    clips = []
    for cname, spec in vc.items():
        src_kind = spec["src"]
        src = items_by_kind.get(src_kind)
        if src is None:
            raise KeyError("virtual src kind not found: %s -> %s" % (kind, src_kind))
        if pack_of_kind.get(src_kind) != cfg.get("pack", "extra1"):
            raise ValueError("virtual src in different pack: %s(%s) -> %s(%s)" %
                             (kind, cfg.get("pack", "extra1"), src_kind, pack_of_kind.get(src_kind)))
        nf = src["frames"]
        if "frames" in spec:
            idx = [int(x) for x in spec["frames"]]
        elif "range" in spec:
            a, b = spec["range"]
            idx = list(range(max(0, int(a)), min(nf, int(b))))
        else:
            idx = list(range(nf))
        if not idx:
            idx = [0]
        if spec.get("reverse"):
            idx = idx[::-1]
        if spec.get("count"):
            idx = resample_seq(idx, int(spec["count"]))
        out_name = pref + cname if (pref and cname in pset) else cname
        opts = {k: v for k, v in spec.items() if k not in ("src", "range", "frames", "reverse", "count")}
        if spec.get("orig_clip"):
            ov_anim = spec.get("orig_anim") or cfg.get("src_anim")
            ov = load_orig_overlay(ov_anim, spec["orig_clip"], spec.get("orig_props") or [])
            if ov:
                # 身体贴图重采样/循环到原版帧数，道具元素逐帧按原版同步
                idx = resample_seq(idx, len(ov))
                opts["overlay_frames"] = [p for _, p in ov]
                opts["overlay_bbox"] = [b for b, _ in ov]
        clips.append((out_name, idx, src, opts))
    return {
        "kind": kind, "zh": cfg.get("zh", kind), "gif": cfg.get("gif", ""), "cfg": cfg,
        "frames": 0, "cell": [0, 0], "tiles": [], "foot_py": 0, "ty": 0.0,
        "w_s": 0.0, "h_s": 0.0, "x_off": 0.0, "bcx": 0.0, "bcy": 0.0,
        "clips": clips, "offsets": {}, "rotations": {}, "virtual": True,
        "reuse_from": "virtual", "static_frame": 0,
        "sym": SYMBOL_PREFIX + "virtual_" + kind, "h_sym": 0,
    }


def pack(items):
    """按高度从大到小，以整动作行为单位放进 4096 高的箱子。"""
    order = sorted(items, key=lambda it: (-it["cell"][1], -it["cell"][0], it["kind"]))
    bins = []
    cur = None
    for it in order:
        cw, ch = it["cell"]
        cols = max(1, MAX_TEX // cw)
        need_rows = (it["frames"] + cols - 1) // cols
        need_h = need_rows * ch
        if cur is None or cur["y"] + need_h > MAX_TEX:
            cur = {"kinds": [], "y": 0}
            bins.append(cur)
        it["place"] = (0, cur["y"], cols, cw, ch)
        cur["kinds"].append(it)
        cur["y"] += need_h
    return bins


def emit_pack(name, b, pack_map, tex_scale=1.0):
    outdir = os.path.join(KANIM_DIR, name)
    os.makedirs(outdir, exist_ok=True)
    atlas = Image.new("RGBA", (MAX_TEX, MAX_TEX), (0, 0, 0, 0))
    uvs = {}
    for it in b["kinds"]:
        px0, py0, cols, tw, th = it["place"]
        it["uv"] = []
        for i, tile in enumerate(it["tiles"]):
            px = px0 + (i % cols) * tw
            py = py0 + (i // cols) * th
            if tile.size != (tw, th):
                tile = tile.resize((tw, th), Image.LANCZOS)
            atlas.paste(tile, (px, py))
            it["uv"].append((px / MAX_TEX, py / MAX_TEX, (px + tw) / MAX_TEX, (py + th) / MAX_TEX))
        pack_map[it["kind"]] = name
    for it in b.get("extra", []):
        pack_map[it["kind"]] = name
    anchor_syms = ANCHOR_PACK_SYMBOLS.get(name, ())
    if anchor_syms:
        # 1x1 透明像素，给挂点符号一个合法帧；符号本身由游戏设为不可见，只用于定位
        atlas.putpixel((MAX_TEX - 1, MAX_TEX - 1), (0, 0, 0, 0))
    atlas.save(os.path.join(outdir, name + "_0.png"))

    # build.bytes：多 symbol，共用一个 4096x4096 图集
    out = bytearray()
    out += b"BILD" + struct.pack("<iii", 10, len(b["kinds"]) + len(anchor_syms), 1) + kstr(name)
    for it in b["kinds"]:
        out += struct.pack("<iiiii", it["h_sym"], it["h_sym"], 0, 0, it["frames"])
        for i in range(it["frames"]):
            out += struct.pack("<iii", i, 1, 0)
            out += struct.pack("<4f", it["bcx"], it["bcy"], it["w_s"], it["h_s"])
            out += struct.pack("<4f", *it["uv"][i])
    for sym in anchor_syms:
        h_sym = sdbm_lower(sym)
        out += struct.pack("<iiiii", h_sym, h_sym, 0, 0, 1)
        out += struct.pack("<iii", 0, 1, 0)
        out += struct.pack("<4f", 0.0, 0.0, 1.0, 1.0)
        out += struct.pack("<4f", (MAX_TEX - 1) / MAX_TEX, (MAX_TEX - 1) / MAX_TEX, 1.0, 1.0)
    out += struct.pack("<i", len(b["kinds"]) + len(anchor_syms))
    for it in b["kinds"]:
        out += struct.pack("<i", it["h_sym"]) + kstr(it["sym"])
    for sym in anchor_syms:
        out += struct.pack("<i", sdbm_lower(sym)) + kstr(sym)
    open(os.path.join(outdir, name + "_build.bytes"), "wb").write(out)

    # anim.bytes：本包内所有动作的全部 clip（extra 为复用已有符号的虚拟 clip 集，不新增 symbol）
    all_clips = []
    for it in b["kinds"] + b.get("extra", []):
        flips = set(it["cfg"].get("flip_clips") or [])
        for entry in it["clips"]:
            if len(entry) == 4:
                cname, idxs, src_it, opts = entry
            elif len(entry) == 3:
                cname, idxs, src_it = entry
                opts = {}
            else:
                cname, idxs = entry
                src_it = it
                opts = {}
            all_clips.append((cname, it, src_it, idxs, cname in flips, opts))
    aout = bytearray()
    aout += b"ANIM" + struct.pack("<iiii", 5, 3650, 92, len(all_clips))
    for cname, outer_it, it, idxs, flip_x, opts in all_clips:
        rate = float(opts.get("fps", outer_it["cfg"].get("fps", it["cfg"].get("fps", 10.0))))
        anchor_res = None
        if anchor_syms:
            pref = outer_it["cfg"].get("clip_prefix")
            orig_clip = opts.get("orig_clip")
            if not orig_clip:
                fam = outer_it["cfg"].get("anchor_family")
                if fam:
                    # 自定义命名的 clip（如 whale_build_fwd_loop）按后缀映射回原版
                    # dig_* clip 取手部挂点位置。
                    suffix = cname.rsplit("_", 1)[-1]
                    orig_clip = fam + ("_" + suffix if suffix in ("pre", "loop", "pst") else "")
                else:
                    orig_clip = cname[len(pref):] if (pref and cname.startswith(pref)) else cname
            src_anim = outer_it["cfg"].get("src_anim") or it["cfg"].get("src_anim")
            anchor_frames = load_orig_anchors(src_anim, orig_clip, anchor_syms)
            if anchor_frames:
                anchor_res = resample_seq(anchor_frames, len(idxs))
        aout += kstr(cname) + struct.pack("<if", 0, rate) + struct.pack("<i", len(idxs))
        offs = it.get("offsets", {}).get(cname)
        rots = it.get("rotations", {}).get(cname)
        ov_frames = opts.get("overlay_frames")
        ov_bbox = opts.get("overlay_bbox")
        for j, fi in enumerate(idxs):
            dx, dy = offs[j] if (offs and j < len(offs)) else (0.0, 0.0)
            dx += float(opts.get("x_off", outer_it.get("x_off", 0.0) if outer_it is it else 0.0))
            cyfix = float((outer_it["cfg"].get("clip_y_fix") or {}).get(cname, 0.0))
            by = it["ty"] + dy + it.get("y_fix", 0.0) + cyfix
            # 逐帧世界坐标修正（用于把 AI 过渡动画对齐到原版身体中心轨迹）
            fo_map = outer_it["cfg"].get("clip_frame_offsets") or {}
            fo = fo_map.get(cname)
            if fo is None:
                pref = outer_it["cfg"].get("clip_prefix")
                if pref and cname.startswith(pref):
                    fo = fo_map.get(cname[len(pref):])
            if fo:
                fo_j = fo[min(j, len(fo) - 1)]
                dx += float(fo_j[0])
                by += float(fo_j[1])
            bbox = [dx, by, it["w_s"], it["h_s"]]
            extras = ov_frames[j] if (ov_frames and j < len(ov_frames)) else []
            if extras and ov_bbox and j < len(ov_bbox):
                ox, oy, ow, oh = ov_bbox[j]
                x0 = min(dx - it["w_s"] / 2.0, ox - ow / 2.0)
                x1 = max(dx + it["w_s"] / 2.0, ox + ow / 2.0)
                y0 = min(by - it["h_s"] / 2.0, oy - oh / 2.0)
                y1 = max(by + it["h_s"] / 2.0, oy + oh / 2.0)
                bbox = [(x0 + x1) / 2.0, (y0 + y1) / 2.0, x1 - x0, y1 - y0]
            rsq = opts.get("rot_seq")
            if rsq and j < len(rsq):
                crot = rsq[j]
            else:
                crot = opts.get("rot")
            if rots and len(rots) > j:
                r00, r01, r10, r11 = rots[j]
            elif crot is not None:
                th = math.radians(float(crot))
                c, s = math.cos(th), math.sin(th)
                r00, r01, r10, r11 = c, -s, s, c
            else:
                r00, r01, r10, r11 = (1.0, 0.0, 0.0, 1.0)
            sx = -1.0 if (flip_x or opts.get("mirror")) else 1.0
            el_tx, el_ty = dx, by
            if crot is not None and not (rots and len(rots) > j):
                # 虚拟 clip 自有旋转：绕未旋转时的贴图中心 (dx+bcx, by+bcy) 旋转，
                # 写回元素平移时补偿符号自身中心 (bcx,bcy) 被矩阵旋转产生的偏移。
                bcx = float(it.get("bcx", 0.0)); bcy = float(it.get("bcy", 0.0))
                cx = dx + bcx; cy = by + bcy
                el_tx = cx - (r00 * bcx + r01 * bcy)
                el_ty = cy - (r10 * bcx + r11 * bcy)
                rw = abs(r00) * it["w_s"] + abs(r01) * it["h_s"]
                rh = abs(r10) * it["w_s"] + abs(r11) * it["h_s"]
                bbox = [cx, cy, rw, rh]
            aout += struct.pack("<4f", *bbox)
            anchor_elems = anchor_res[j] if (anchor_res and j < len(anchor_res)) else []
            # 挂点符号必须写在主体符号之前：KAnim 元素列表是从前往后（先写的画在最上层）。
            # 原版 body 动画里 snapto_rgthand 排在 torso/arm 之前，所以挖掘枪/收获枪等
            # 通过 SnapOn 覆盖到该挂点的手持工具才能显示在人物前面；写在最后会被人物整图盖住。
            aout += struct.pack("<i", 1 + len(extras) + len(anchor_elems))
            for asym, amult, at in anchor_elems:
                # 挂点符号只有 1 个 symbol frame，frame 固定写 0；变换沿用原版对应帧的手部位置
                # 身体做了 size_scale 时，手部挂点相对角色原点同步缩放，保证激光起点仍跟着手。
                ak = float(outer_it.get("k", 1.0))
                aout += struct.pack("<iiii", asym, 0, 0, 0)
                aout += struct.pack("<4f", *amult)
                aout += struct.pack("<6f", at[0], at[3], at[1], at[4], at[2] * ak, at[5] * ak)
                aout += struct.pack("<f", 0.0)
            aout += struct.pack("<iiii", it["h_sym"], fi, 0, 0)
            aout += struct.pack("<4f", 1.0, 1.0, 1.0, 1.0)
            # rots 存的是行主序 (m00, m01, m10, m11)；写盘是列主序 m00, m10, m01, m11
            aout += struct.pack("<6f", sx * r00, r10, sx * r01, r11, el_tx, el_ty)
            aout += struct.pack("<f", 0.0)
            for oe in extras:
                t = oe.transform
                aout += struct.pack("<iiii", oe.symbol, oe.frame, 0, 0)
                aout += struct.pack("<4f", *oe.mult_alpha)
                # parser 里 transform=(m00,m01,m02,m10,m11,m12)，写盘列主序为 m00,m10,m01,m11,m02,m12
                aout += struct.pack("<6f", t[0], t[3], t[1], t[4], t[2], t[5])
                aout += struct.pack("<f", 0.0)
    aout += struct.pack("<i", 0)
    aout += struct.pack("<i", len(b["kinds"]))
    for it in b["kinds"]:
        aout += struct.pack("<i", it["h_sym"]) + kstr(it["sym"])
    open(os.path.join(outdir, name + "_anim.bytes"), "wb").write(aout)

    return {
        "pack": name, "atlas": [MAX_TEX, MAX_TEX], "used_h": b["y"], "tex_scale": tex_scale,
        "kinds": [{
            "kind": it["kind"], "zh": it["zh"], "gif": it["gif"],
            "src_anim": it["cfg"]["src_anim"], "vanilla": it["cfg"]["vanilla"],
            "clips": [e[0] for e in it["clips"]], "frames": it["frames"],
            "cell": it["cell"], "foot_py": it["foot_py"],
            **({"reuse_from": it["reuse_from"], "static_frame": it["static_frame"]} if it.get("virtual") else {}),
        } for it in b["kinds"] + b.get("extra", [])],
    }


def main():
    global GIF_DIR, MANIFEST, PACK_MAP, REPORT, SKIN_PREFIX, SYMBOL_PREFIX
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None, help="调试：只打包指定 kind（仍会读取其余 kind 以正确装箱，但只输出一个包）")
    ap.add_argument("--manifest", default=None, help="自定义 manifest.json 路径（默认 work/gemini_gifs/manifest.json）")
    ap.add_argument("--gif-dir", default=None, help="manifest 中 gif 相对路径的根目录（默认 work/gemini_gifs）")
    ap.add_argument("--skin-prefix", default="skin_whale_", help="输出包名前缀，默认 skin_whale_")
    ap.add_argument("--symbol-prefix", default="wa_", help="build 符号名前缀，默认 wa_")
    ap.add_argument("--no-floor-fix", action="store_true", help="不套用鲸鱼专用的 FLOOR_FIX 逐动作脚底偏移（其它皮肤素材已统一基线时使用）")
    args = ap.parse_args()
    global USE_FLOOR_FIX
    if args.no_floor_fix:
        USE_FLOOR_FIX = False
    if args.manifest:
        MANIFEST = os.path.abspath(args.manifest)
    if args.gif_dir:
        GIF_DIR = os.path.abspath(args.gif_dir)
    SKIN_PREFIX = args.skin_prefix
    SYMBOL_PREFIX = args.symbol_prefix
    # 默认 deepseek 的 manifest 与 gif 都在 work/gemini_gifs；其它皮肤把报告放在 manifest 同目录
    out_dir = os.path.dirname(MANIFEST) if args.manifest else GIF_DIR
    PACK_MAP = os.path.join(out_dir, "pack_map.json")
    REPORT = os.path.join(out_dir, "build_report.json")
    man = json.load(open(MANIFEST, encoding="utf-8"))
    items = []
    by_kind = {}
    pack_of_kind = {k: c.get("pack", "extra1") for k, c in man.items()}
    for k, cfg in man.items():
        if cfg.get("virtual_clips"):
            continue
        if not cfg.get("build", True) or cfg.get("reuse_symbol_kind"):
            continue
        it = prepare_kind(k, cfg)
        items.append(it); by_kind[k] = it
    for k, cfg in man.items():
        rk = cfg.get("reuse_symbol_kind")
        if rk:
            if rk not in by_kind:
                raise KeyError("reuse_symbol_kind not found: %s -> %s" % (k, rk))
            items.append(prepare_reuse(k, cfg, by_kind[rk]))
    for k, cfg in man.items():
        if cfg.get("virtual_clips"):
            items.append(prepare_virtual(k, cfg, by_kind, pack_of_kind))
    if args.only:
        items = [it for it in items if it["kind"] == args.only]

    # 清掉该皮肤旧的 extra 包与旧的单动作皮肤目录（避免残留 atlas 被加载）
    single_dirs = set(SKIN_PREFIX + k for k in man)
    for d in os.listdir(KANIM_DIR):
        if d.startswith(SKIN_PREFIX + "extra") or d in single_dirs:
            p = os.path.join(KANIM_DIR, d)
            if os.path.isdir(p):
                for f in os.listdir(p):
                    os.remove(os.path.join(p, f))
                os.rmdir(p)

    # 按 manifest 的 "pack" 分组（缺省 extra1）；同包 clip 名不可重复
    groups = []
    seen_packs = {}
    for it in items:
        tag = it["cfg"].get("pack", "extra1")
        if tag not in seen_packs:
            seen_packs[tag] = []
            groups.append((tag, seen_packs[tag]))
        seen_packs[tag].append(it)

    pack_map = {}
    infos = []
    for tag, gitems in groups:
        name = tag if tag.startswith("skin_") else SKIN_PREFIX + tag
        real = [it for it in gitems if not it.get("virtual")]
        extra = [it for it in gitems if it.get("virtual")]
        picked = choose_layout(real) if real else None
        tex_scale = 1.0
        if picked is not None:
            tex_scale, used_h, lay = picked
            b = {"kinds": [], "extra": extra, "y": used_h}
            for it, px0, py0, cols, tw, th in lay:
                it["place"] = (px0, py0, cols, tw, th)
                b["kinds"].append(it)
            bins = [b]
        else:
            bins = pack(real) if real else [{"kinds": [], "y": 0}]
            bins[0]["extra"] = extra
        for b in bins:
            info = emit_pack(name, b, pack_map, tex_scale)
            infos.append(info)
            print("packed", info["pack"], "tex_scale", tex_scale, "used_h", info["used_h"], "kinds", [k["kind"] for k in info["kinds"]])
    if not args.only:
        json.dump(pack_map, open(PACK_MAP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(infos, open(REPORT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("packs:", len(infos), "map:", pack_map)


if __name__ == "__main__":
    main()