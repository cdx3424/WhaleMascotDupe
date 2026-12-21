# -*- coding: utf-8 -*-
"""为“跳跃（左右 / 上下）”单独生成逐 clip 对比预览：
- 右侧/向上/向下等基础朝向（原版 x>=0，面向右）
- 向左方向：围绕脚下原点水平镜像同一 clip（游戏运行时 FlipX 的做法）
覆盖：平地跳跃 loco_jump（extra3）、梯子/斜向跳跃 ladder_jump（extra4）、管道斜向跳跃 tube_jump（extra4）。
输出:
  work/preview_current/ours/jump/<clip>.webp / <clip>_left.webp
  work/preview_orig/jump/<clip>.webp / <clip>_left.webp
"""
import os, io, json, sys
from pathlib import Path
from PIL import Image
from kanimtool.parser import Parser
from kanimtool.builder import BuildRegistry, AnimationBuilder

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_extra_packs import load_orig as load_root_offsets
REF = os.path.join(ROOT, "reference")
SRC = os.path.join(ROOT, "work", "anims_src")
OUT_M = os.path.join(ROOT, "work", "preview_current", "ours", "jump")
OUT_O = os.path.join(ROOT, "work", "preview_orig", "jump")
MANIFEST = os.path.join(ROOT, "work", "gemini_gifs", "manifest.json")
PACK_MAP = os.path.join(ROOT, "work", "gemini_gifs", "pack_map.json")
os.makedirs(OUT_M, exist_ok=True)
os.makedirs(OUT_O, exist_ok=True)

JUMP_ZH = {
    "floor_floor_2_0": "向右跳过一格",
    "floor_floor_2_-1": "向右跃下翻越",
    "climb_down_2_-1": "向右向下攀两格（翻墙）",
    "floor_floor_2_1": "向右翻上两格（翻墙）",
    "floor_floor_1_-2": "向右下跳两格",
    "floor_floor_1_-1": "向右下一格",
    "floor_floor_1_2": "向右上跳两格",
    "floor_floor_1_1": "向右上一格",
    "floor_floor_0_1": "原地跳上一格",
    "floor_floor_0_-1": "原地跳下一格",
}
LADDER_ZH = {
    "floor_ladder_0_0": "地面→梯子（原地抓梯）",
    "ladder_floor_0_0": "梯子→地面（原地松手）",
    "floor_ladder_0_1": "地面→梯子（上）",
    "floor_ladder_0_-1": "地面→梯子（下）",
    "ladder_floor_0_1": "梯子→地面（上）",
    "ladder_floor_0_-1": "梯子→地面（下）",
    "floor_ladder_1_0": "地面→梯子（横移 1 格）",
    "floor_ladder_1_-1": "地面→梯子（斜下）",
    "ladder_floor_1_1": "梯子→地面（斜上）",
    "ladder_floor_1_0": "梯子→地面 1",
    "floor_ladder_1_1": "地面→梯子（斜上）",
    "ladder_floor_1_-1": "梯子→地面（斜下）",
    "ladder_ladder_1_0": "梯子→梯子 1",
    "ladder_ladder_2_0": "梯子→梯子 2",
    "ladder_floor_2_1": "梯子→高地面 1",
    "ladder_floor_2_0": "梯子→高地面 2",
    "ladder_floor_2_-1": "梯子→低地面 1",
    "floor_ladder_2_1": "高地面→梯子 1",
    "floor_ladder_2_0": "高地面→梯子 2",
    "floor_ladder_2_-1": "低地面→梯子",
    "pole_pole_1_0": "消防杆→消防杆 1",
    "pole_pole_2_0": "消防杆→消防杆 2",
    "pole_ladder_1_0": "消防杆→梯子 1",
    "pole_ladder_2_0": "消防杆→梯子 2",
    "ladder_pole_1_0": "梯子→消防杆 1",
    "ladder_pole_2_0": "梯子→消防杆 2",
    "pole_ladder_0_1": "消防杆→梯子（上）",
    "pole_ladder_0_-1": "消防杆→梯子（下）",
    "ladder_pole_0_1": "梯子→消防杆（上）",
    "ladder_pole_0_-1": "梯子→消防杆（下）",
}
TUBE_ZH = {
    "tube_tube_1_1_y": "管道斜上 1（Y）",
    "tube_tube_1_1_x": "管道斜上 1（X）",
    "tube_tube_1_-1_y": "管道斜下 1（Y）",
    "tube_tube_1_-1_x": "管道斜下 1（X）",
    "tube_tube_-1_1_y": "管道斜上 2（Y，镜像）",
    "tube_tube_-1_-1_y": "管道斜下 2（Y，镜像）",
}


def draw_clip(reg, anim):
    b = AnimationBuilder(reg, anim.frames, scale=1.0, margins=0,
                         resampling=Image.Resampling.BICUBIC, measure_methods=("frame",))
    imgs = [b.draw_frame(i) for i in range(len(anim.frames))]
    pivot = tuple(b._compositor.canvas_info.pivot)
    return imgs, pivot


def compose(imgs, pivot, mirror=False, shifts=None):
    """按脚下原点对齐到同一画布；mirror=True 时围绕脚下原点做精确水平镜像。"""
    px, py = int(round(pivot[0])), int(round(pivot[1]))
    wmax = max(im.width for im in imgs)
    hmax = max(im.height for im in imgs)
    R = max(wmax - px, px)
    H = max(hmax, py + max(im.height - py for im in imgs))
    sh = []
    for i in range(len(imgs)):
        dx, dy = shifts[i] if (shifts and i < len(shifts)) else (0.0, 0.0)
        if mirror:
            dx = -dx
        sh.append((dx, dy))
    minx = min([0] + [d[0] for d in sh])
    maxx = max([2 * R] + [2 * R + d[0] for d in sh])
    miny = min([0] + [d[1] for d in sh])
    maxy = max([H] + [H + d[1] for d in sh])
    W = int(round(maxx - minx))
    H2 = int(round(maxy - miny))
    cx, cy = R - minx, py - miny
    out = []
    for i, im in enumerate(imgs):
        dx, dy = sh[i]
        canvas = Image.new("RGBA", (W, H2), (0, 0, 0, 0))
        if mirror:
            m = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            ox = cx - (im.width - px)
            canvas.paste(m, (int(round(ox + dx)), int(round(cy - py + dy))), m)
        else:
            canvas.paste(im, (int(round(cx - px + dx)), int(round(cy - py + dy))), im)
        out.append(canvas)
    return out


def save_webp(frames, path):
    save = frames if len(frames) > 1 else [frames[0], frames[0]]
    buf = io.BytesIO()
    save[0].save(buf, format="webp", save_all=True, append_images=save[1:],
                 duration=33, loop=0, quality=82, method=4)
    open(path, "wb").write(buf.getvalue())
    return len(buf.getvalue())


def main():
    p = Parser()
    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    pack_map = json.load(open(PACK_MAP, encoding="utf-8")) if os.path.exists(PACK_MAP) else {}

    # 原版：body_comp_default 模板；只保留 dupe 身体符号（按源动画文件缓存）
    body = p.parse_build(open(os.path.join(REF, "body_comp_default_build.bytes"), "rb").read())
    body_names = set(body.strings.values())
    reg_orig = BuildRegistry.from_files([
        (Path(REF, "body_comp_default_build.bytes"), Path(REF, "body_comp_default_0.png"))
    ], parser=p)
    orig_cache = {}

    def load_orig(src):
        if src not in orig_cache:
            g = p.parse_anim(open(os.path.join(SRC, src), "rb").read())
            by = {a.name: a for a in g.animations}
            for a in by.values():
                for f in a.frames:
                    f.elements = [e for e in f.elements if g.strings.get(e.symbol) in body_names]
            orig_cache[src] = by
        return orig_cache[src]

    # 鲸鱼：按 pack_map 找到 kind 所在包并缓存
    pack_cache = {}

    def load_pack(pack):
        if pack not in pack_cache:
            ep = os.path.join(ROOT, "work", "kanim", pack)
            reg = BuildRegistry.from_files([
                (Path(ep, pack + "_build.bytes"), Path(ep, pack + "_0.png"))
            ], parser=p)
            g = p.parse_anim(open(os.path.join(ep, pack + "_anim.bytes"), "rb").read())
            pack_cache[pack] = (reg, {a.name: a for a in g.animations})
        return pack_cache[pack]

    groups = [("loco_jump", JUMP_ZH), ("ladder_climb", LADDER_ZH), ("ladder_back_jump", LADDER_ZH), ("tube_jump", TUBE_ZH)]
    all_zh = {}
    for kind, zhmap in groups:
        cfg = manifest.get(kind, {})
        prefix = cfg.get("clip_prefix", "")
        src = cfg.get("src_anim", "anim_loco_new_anim.bytes")
        pack = pack_map.get(kind)
        if not pack:
            print("NO PACK", kind, pack)
            continue
        reg_w, w_by = load_pack(pack)
        orig_by = dict(load_orig(src))
        for ea in (cfg.get("extra_src_anims") or []):
            orig_by.update(load_orig(ea))
        for clip, zh in zhmap.items():
            all_zh[clip] = zh
            own = prefix + clip
            if clip not in orig_by or own not in w_by:
                print("MISSING", kind, clip, "orig", clip in orig_by, "ours", own in w_by)
                continue
            io_imgs, ipiv = draw_clip(reg_orig, orig_by[clip])
            wi_imgs, wpiv = draw_clip(reg_w, w_by[own])
            wshifts = None
            if cfg.get("runtime_root_drive"):
                # 贴图动画为原地播放，运行时由插件按原版逐帧 snapto_pivot 曲线把整只复制人移到目标格；预览用同样逐帧位移模拟
                offs = load_root_offsets(src)
                for ea in (cfg.get("extra_src_anims") or []):
                    offs.update(load_root_offsets(ea))
                pts = offs.get(clip) or [(0.0, 0.0)]
                m = len(wi_imgs)
                if len(pts) == m:
                    wshifts = [(float(x), float(y)) for x, y in pts]
                else:
                    fdx, fdy = pts[-1]
                    wshifts = [(fdx * (i / float(m - 1) if m > 1 else 0.0), fdy * (i / float(m - 1) if m > 1 else 0.0)) for i in range(m)]
            for tag, imgs, pivot, outdir, shifts in (("orig", io_imgs, ipiv, OUT_O, None), ("whale", wi_imgs, wpiv, OUT_M, wshifts)):
                n = compose(imgs, pivot, False, shifts)
                l = compose(imgs, pivot, True, shifts)
                nb = save_webp(n, os.path.join(outdir, clip + ".webp"))
                lb = save_webp(l, os.path.join(outdir, clip + "_left.webp"))
                print(tag, kind, clip, zh, len(imgs), "f", nb, lb)
    json.dump(all_zh, open(os.path.join(OUT_M, "jumps.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()