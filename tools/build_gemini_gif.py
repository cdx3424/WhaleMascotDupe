# -*- coding: utf-8 -*-
"""把 Gemini 生成的整帧 GIF（中文文件名）批量做成独立 kanim 皮肤资源。
manifest: work/gemini_gifs/manifest.json
输出: work/kanim/skin_whale_<kind>/{skin_whale_<kind>_0.png, _build.bytes, _anim.bytes}
"""
import os, sys, json, struct, math, argparse
import numpy as np
from PIL import Image

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_bury_gif import cut_fake_bg, sdbm_lower, kstr, TW, TH, BW, BH, SCALE, FLOOR_Y

GIF_DIR = os.path.join(ROOT, "work", "gemini_gifs")
MANIFEST = os.path.join(GIF_DIR, "manifest.json")
KANIM_DIR = os.path.join(ROOT, "work", "kanim")


def ranges_for_clips(clips, n):
    """按 clip 后缀切帧：有 loop/default 时 pre=前6帧，pst=后6帧，loop/default=全帧。"""
    has_loop = any((not c.endswith("_pre") and not c.endswith("_pst")) for c in clips)
    out = []
    for c in clips:
        if c.endswith("_pre"):
            idx = list(range(min(6, n))) if has_loop else list(range(n // 2))
        elif c.endswith("_pst"):
            idx = list(range(max(0, n - 6), n)) if has_loop else list(range(n // 2, n))
        else:
            idx = list(range(n))
        out.append((c, idx))
    return out


def build_one(kind, cfg, crop=True):
    gif_path = os.path.join(GIF_DIR, cfg["gif"])
    if not os.path.exists(gif_path):
        raise FileNotFoundError(gif_path)
    im = Image.open(gif_path)
    frames = []
    for i in range(im.n_frames):
        im.seek(i)
        f = im.convert("RGB")
        if f.size != (TW, TH):
            f = f.resize((TW, TH), Image.LANCZOS)
        rgb, alpha = cut_fake_bg(np.array(f))
        frames.append(Image.fromarray(np.dstack([rgb, alpha]), "RGBA"))
    n = len(frames)
    # 脚底对齐到 FLOOR_Y（与已有皮肤一致）
    bottoms = []
    for f in frames:
        ys = np.where(np.array(f)[..., 3] > 8)[0]
        if len(ys):
            bottoms.append(int(ys.max()))
    foot_py = max(bottoms) if bottoms else 341
    up = FLOOR_Y + (foot_py - 180.0) * 2.0 * SCALE
    ty = -up

    name = "skin_whale_" + kind
    outdir = os.path.join(KANIM_DIR, name)
    os.makedirs(outdir, exist_ok=True)
    sym = cfg.get("sym", "wa_" + kind + "_901")
    h_sym = sdbm_lower(sym)

    if crop:
        # 取所有帧 alpha 并集包围盒（带 8px 边距）
        mask = np.zeros((TH, TW), bool)
        for f in frames:
            mask |= np.array(f)[..., 3] > 8
        ys, xs = np.where(mask)
        x0 = max(0, int(xs.min()) - 8); x1 = min(TW, int(xs.max()) + 9)
        y0 = max(0, int(ys.min()) - 8); y1 = min(TH, int(ys.max()) + 9)
        cw, ch = x1 - x0, y1 - y0
        cols = 6
        rows = (n + cols - 1) // cols
        W, Ht = cw * cols, ch * rows
        atlas = Image.new("RGBA", (W, Ht), (0, 0, 0, 0))
        uv = []
        for i, f in enumerate(frames):
            tile = f.crop((x0, y0, x1, y1))
            px = (i % cols) * cw
            py = (i // cols) * ch
            atlas.paste(tile, (px, py))
            uv.append((px / W, py / Ht, (px + cw) / W, (py + ch) / Ht))
        # 该裁片在原 640x360 帧中的中心相对原画面中心偏移（像素，y 向下为正）
        dcx = (x0 + cw / 2.0) - TW / 2.0
        dcy = (y0 + ch / 2.0) - TH / 2.0
        w_s = cw * 2.0 * SCALE
        h_s = ch * 2.0 * SCALE
        # build symbol frame bounds = (center x, center y, width, height) relative pivot
        # y 轴：KAnim 向上为正，图像向下为正，故取负
        bcx = dcx * 2.0 * SCALE
        bcy = -dcy * 2.0 * SCALE
    else:
        cw, ch = TW, TH
        cols = 6
        rows = (n + cols - 1) // cols
        W = Ht = 4096
        atlas = Image.new("RGBA", (W, Ht), (0, 0, 0, 0))
        uv = []
        for i, f in enumerate(frames):
            px = (i % cols) * TW
            py = (i // cols) * TH
            atlas.paste(f, (px, py))
            uv.append((px / W, py / Ht, (px + TW) / W, (py + TH) / Ht))
        w_s, h_s = BW * SCALE, BH * SCALE
        bcx = 0.0
        bcy = 0.0
        x0 = y0 = 0

    atlas.save(os.path.join(outdir, name + "_0.png"))
    out = bytearray()
    out += b"BILD" + struct.pack("<iii", 10, 1, n) + kstr(name)
    out += struct.pack("<iiiii", h_sym, h_sym, 0, 0, n)
    for i in range(n):
        out += struct.pack("<iii", i, 1, 0)
        out += struct.pack("<4f", bcx, bcy, w_s, h_s)
        out += struct.pack("<4f", *uv[i])
    out += struct.pack("<i", 1)
    out += struct.pack("<i", h_sym) + kstr(sym)
    open(os.path.join(outdir, name + "_build.bytes"), "wb").write(out)

    clips = cfg["clips"]
    clip_names = ranges_for_clips(clips, n)
    # 若所有 clip 都没切分（或只有一个 clip），保持原帧；
    # 保证任何被引用 clip 都在本文件中
    bbox = [0.0, ty, w_s, h_s]
    aout = bytearray()
    aout += b"ANIM" + struct.pack("<iiii", 5, 3650, 92, len(clip_names))
    for cname, idxs in clip_names:
        aout += kstr(cname) + struct.pack("<if", 0, 10.0) + struct.pack("<i", len(idxs))
        for fi in idxs:
            aout += struct.pack("<4f", *bbox)
            aout += struct.pack("<i", 1)
            aout += struct.pack("<iiii", h_sym, fi, 0, 0)
            aout += struct.pack("<4f", 1.0, 1.0, 1.0, 1.0)
            # 保持原 build_bury_gif 的变换写法：平移到脚底对齐位置
            aout += struct.pack("<6f", 1.0, 0.0, 0.0, 1.0, 0.0, ty)
            aout += struct.pack("<f", 0.0)
    aout += struct.pack("<i", 0)
    aout += struct.pack("<i", 1)
    aout += struct.pack("<i", h_sym) + kstr(sym)
    open(os.path.join(outdir, name + "_anim.bytes"), "wb").write(aout)
    info = {
        "kind": kind, "zh": cfg.get("zh", kind), "gif": cfg["gif"],
        "src_anim": cfg["src_anim"], "vanilla": cfg["vanilla"],
        "clips": [c for c, _ in clip_names],
        "frames": n, "cell": [cw, ch], "atlas": [W, Ht], "foot_py": foot_py,
    }
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", default=None, help="只构建一个 kind")
    ap.add_argument("--no-crop", action="store_true")
    args = ap.parse_args()
    man = json.load(open(MANIFEST, encoding="utf-8"))
    kinds = [args.kind] if args.kind else list(man.keys())
    infos = []
    for k in kinds:
        info = build_one(k, man[k], crop=not args.no_crop)
        infos.append(info)
        print("built", k, info["zh"], info["frames"], "frames", info["cell"], "->", info["atlas"], "clips", len(info["clips"]))
    if not args.kind:
        json.dump(infos, open(os.path.join(GIF_DIR, "build_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()