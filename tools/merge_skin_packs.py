# -*- coding: utf-8 -*-
"""把同一皮肤的多个 kanim 包合并成 1 个 KAnimFile（1 张大图集），减少 Human 批次占用的 atlas 数。
- 不改变任何 clip 的帧时间/变换/偏移，只重排贴图并重写 build 的 uvbox。
- 支持 8192 宽图集（Texture2D.LoadImage 运行时加载，无 4096 限制）。
- whale: base + extra1 + extra3 + extra4 -> skin_whale_base (8192x8192)
- claude: base + extra3 + extra4 -> skin_claude_base (8192x4096)
"""
import os, sys, json, struct, shutil, argparse
import numpy as np
from PIL import Image
from kanimtool.parser import Parser

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
KANIM = os.path.join(ROOT, "work", "kanim")
CL_WORK = os.path.join(ROOT, "work", "claude_skin")
MOD_DIRS = [
    os.path.join(ROOT, "mod", "WhaleMascotDupe"),
    r"C:\Users\17563\Documents\Klei\OxygenNotIncluded\mods\Dev\WhaleMascotDupe",
]

SKINS = {
    "whale": {
        "sources": ["skin_whale_base", "skin_whale_extra1", "skin_whale_extra3", "skin_whale_extra4"],
        "out": "skin_whale_base",
        "size": (8192, 8192),
        "extras": ["skin_whale_extra1", "skin_whale_extra3", "skin_whale_extra4"],
    },
    "claude": {
        "sources": ["skin_claude_base", "skin_claude_extra1", "skin_claude_extra3", "skin_claude_extra4", "skin_claude_extra5", "skin_claude_extra6", "skin_claude_extra7"],
        "out": "skin_claude_base",
        "size": (8192, 8192),
        "extras": ["skin_claude_extra1", "skin_claude_extra3", "skin_claude_extra4", "skin_claude_extra5", "skin_claude_extra6", "skin_claude_extra7"],
    },
}


def kstr(s):
    b = s.encode("utf-8")
    return struct.pack("<i", len(b)) + b


def read_anim_raw(path):
    """读取 anim.bytes，保留每个 clip 的原始字节，避免任何 transform 往返误差。"""
    data = open(path, "rb").read()
    if data[:4] != b"ANIM":
        raise ValueError("bad anim magic: " + path)
    ver, u1, u2, n = struct.unpack_from("<iiii", data, 4)
    off = 20
    clips = []
    names = []
    for _ in range(n):
        st = off
        ln = struct.unpack_from("<i", data, off)[0]; off += 4
        nm = data[off:off + ln].decode("utf-8"); off += ln
        off += 12  # root hash + fps + frame count
        nf = struct.unpack_from("<i", data, off - 4)[0]
        for _ in range(nf):
            off += 16  # bbox
            ne = struct.unpack_from("<i", data, off)[0]; off += 4
            off += ne * 60
        clips.append((nm, data[st:off]))
        names.append(nm)
    u7 = struct.unpack_from("<i", data, off)[0]; off += 4
    nh = struct.unpack_from("<i", data, off)[0]; off += 4
    strings = {}
    for _ in range(nh):
        h = struct.unpack_from("<i", data, off)[0]; off += 4
        ln = struct.unpack_from("<i", data, off)[0]; off += 4
        v = data[off:off + ln].decode("utf-8"); off += ln
        strings[h] = v
    if off != len(data):
        raise ValueError(f"anim trailing bytes {off}/{len(data)} in {path}")
    return clips, names, strings


def try_shelf(sizes, W, H, s):
    """按高度降序做 shelf packing；返回 (y_used, places[(x,y,w,h)]) 或 None。"""
    dims = [(max(1, int(round(w * s))), max(1, int(round(h * s))), i) for i, (w, h) in enumerate(sizes)]
    dims.sort(key=lambda t: (-t[1], -t[0], t[2]))
    places = [None] * len(sizes)
    x = 0; y = 0; row_h = 0
    for tw, th, i in dims:
        if tw > W or th > H:
            return None
        if x + tw > W:
            y += row_h
            x = 0; row_h = 0
        if y + th > H:
            return None
        places[i] = (x, y, tw, th)
        x += tw
        row_h = max(row_h, th)
    return y + row_h, places


def merge_skin(skin, copy_to_mods=False, keep_sources_backup=True):
    cfg = SKINS[skin]
    W, H = cfg["size"]
    out_name = cfg["out"]
    outdir = os.path.join(KANIM, out_name)
    print(f"\n=== merge {skin}: {cfg['sources']} -> {out_name} atlas {W}x{H}")

    # ---- 1. 读取所有源包到内存 ----
    all_symbols = []       # (hash, path_id, flags, frames(list of dict with bounds, uvbox))
    names = {}             # hash -> name
    sym_seen = set()
    tiles = []             # dict: sym_idx, frame_idx, crop image
    for pk in cfg["sources"]:
        d = os.path.join(KANIM, pk)
        bpath = os.path.join(d, pk + "_build.bytes")
        apath = os.path.join(d, pk + "_anim.bytes")
        ppath = os.path.join(d, pk + "_0.png")
        p = Parser()
        b = p.parse_build(open(bpath, "rb").read())
        atlas = Image.open(ppath).convert("RGBA")
        AW, AH = atlas.size
        for sym in b.symbols:
            if sym.hash in sym_seen:
                # 多个包都需要同一个挂点符号（如 snapTo_rgtHand）时复用已并入的符号，
                # 动画 clip 元素按 hash 引用符号，不需要重复的图集帧。
                if p.strings[sym.hash] != names[sym.hash]:
                    raise ValueError(f"duplicate symbol hash {sym.hash} in {pk}")
                continue
            sym_seen.add(sym.hash)
            nm = p.strings[sym.hash]
            names[sym.hash] = nm
            si = len(all_symbols)
            new_frames = []
            for fr in sym.frames:
                u1, v1, u2, v2 = fr.uvbox
                left = int(round(u1 * AW)); top = int(round(v1 * AH))
                right = int(round(u2 * AW)); bottom = int(round(v2 * AH))
                left = max(0, min(AW, left)); right = max(left + 1, min(AW, right))
                top = max(0, min(AH, top)); bottom = max(top + 1, min(AH, bottom))
                crop = atlas.crop((left, top, right, bottom))
                tiles.append({"si": si, "fi": len(new_frames), "img": crop})
                new_frames.append({"seq_idx": fr.seq_idx, "duration": fr.duration,
                                   "build_image_idx": 0, "bounds": fr.bounds, "uvbox": None})
            all_symbols.append({"hash": sym.hash, "path_id": sym.path_id,
                                "flags": sym.flags, "frames": new_frames})
        print(f"  read {pk}: {len(b.symbols)} syms, atlas {AW}x{AH}")

    sizes = [(t["img"].size[0], t["img"].size[1]) for t in tiles]
    area = sum(w * h for w, h in sizes)
    print(f"  total symbols={len(all_symbols)} tiles={len(tiles)} src_area={area/1e6:.1f}Mpx target={W*H/1e6:.1f}Mpx")

    # ---- 2. 选最大可放下比例 ----
    lo, hi = 0.05, 2.0
    best = None
    # 先估计，再用二分逼近
    est = min(1.0, ((W * H * 0.80) / max(1, area)) ** 0.5)
    if try_shelf(sizes, W, H, est):
        lo = est
    else:
        hi = min(hi, est)
    for _ in range(12):
        mid = (lo + hi) / 2
        r = try_shelf(sizes, W, H, mid)
        if r is not None:
            best = (mid, r)
            lo = mid
        else:
            hi = mid
        if hi - lo < 0.002:
            break
    if best is None:
        r = try_shelf(sizes, W, H, 0.05)
        if r is None:
            raise RuntimeError("cannot fit even at 0.05")
        best = (0.05, r)
    s, (used_h, places) = best
    print(f"  pack scale={s:.4f} used_h={used_h} efficiency={area*s*s/(W*H)*100:.1f}%")

    # ---- 3. 写新图集 + build + anim ----
    atlas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for t, (px, py, tw, th) in zip(tiles, places):
        img = t["img"]
        if img.size != (tw, th):
            img = img.resize((tw, th), Image.LANCZOS)
        atlas.paste(img, (px, py))
        fr = all_symbols[t["si"]]["frames"][t["fi"]]
        fr["uvbox"] = (px / W, py / H, (px + tw) / W, (py + th) / H)

    # 合并 anim（保留原始 clip 字节）
    all_clips = []
    clip_names = set()
    anim_strings = {}
    for pk in cfg["sources"]:
        apath = os.path.join(KANIM, pk, pk + "_anim.bytes")
        clips, cnames, strs = read_anim_raw(apath)
        dup = [n for n in cnames if n in clip_names]
        if dup:
            raise ValueError(f"duplicate clip names across packs: {dup[:5]}")
        clip_names.update(cnames)
        all_clips.extend(clips)
        anim_strings.update(strs)
    # 补齐动画符号表（所有 build 符号名都要有）
    for h, nm in names.items():
        anim_strings[h] = nm

    # 先写临时目录，再替换，避免覆盖正在读取的源（已全部读入内存）
    tmpdir = outdir + "_new"
    if os.path.isdir(tmpdir):
        shutil.rmtree(tmpdir)
    os.makedirs(tmpdir)
    atlas.save(os.path.join(tmpdir, out_name + "_0.png"))

    bout = bytearray()
    bout += b"BILD" + struct.pack("<iii", 10, len(all_symbols), 1) + kstr(out_name)
    for sym in all_symbols:
        frs = sym["frames"]
        bout += struct.pack("<iiiii", sym["hash"], sym["path_id"], 0, sym["flags"], len(frs))
        for fr in frs:
            bout += struct.pack("<iii", fr["seq_idx"], fr["duration"], fr["build_image_idx"])
            bout += struct.pack("<4f", *fr["bounds"])
            bout += struct.pack("<4f", *fr["uvbox"])
    bout += struct.pack("<i", len(all_symbols))
    for sym in all_symbols:
        bout += struct.pack("<i", sym["hash"]) + kstr(names[sym["hash"]])
    open(os.path.join(tmpdir, out_name + "_build.bytes"), "wb").write(bout)

    aout = bytearray()
    aout += b"ANIM" + struct.pack("<iiii", 5, 3650, 92, len(all_clips))
    for nm, raw in all_clips:
        aout += raw
    aout += struct.pack("<i", 0)  # u7
    aout += struct.pack("<i", len(anim_strings))
    for h, nm in anim_strings.items():
        aout += struct.pack("<i", h) + kstr(nm)
    open(os.path.join(tmpdir, out_name + "_anim.bytes"), "wb").write(aout)

    # 校验新包可解析且 clip/符号数正确
    p2 = Parser()
    b2 = p2.parse_build(open(os.path.join(tmpdir, out_name + "_build.bytes"), "rb").read())
    a2 = p2.parse_anim(open(os.path.join(tmpdir, out_name + "_anim.bytes"), "rb").read())
    assert len(b2.symbols) == len(all_symbols)
    assert len(a2.animations) == len(all_clips)
    assert {x.name for x in a2.animations} == clip_names

    if keep_sources_backup:
        backup = os.path.join(ROOT, "work", f"kanim_backup_single_{skin}")
        if not os.path.isdir(backup):
            os.makedirs(backup)
            for pk in cfg["sources"]:
                shutil.copytree(os.path.join(KANIM, pk), os.path.join(backup, pk))
            print("  backup ->", backup)

    # 用新包替换 out 目录（out 本身也是 source 之一）
    if os.path.isdir(outdir):
        shutil.rmtree(outdir)
    os.rename(tmpdir, outdir)
    # 删除源里的旧 extra 目录（work/kanim），游戏只读 mod 目录，稍后同步时清 mod
    for pk in cfg["extras"]:
        d = os.path.join(KANIM, pk)
        if os.path.isdir(d):
            shutil.rmtree(d)

    rep = {"skin": skin, "out": out_name, "atlas": [W, H], "tex_scale": s,
           "used_h": used_h, "symbols": len(all_symbols), "clips": len(all_clips),
           "sources": cfg["sources"]}
    os.makedirs(CL_WORK, exist_ok=True)
    json.dump(rep, open(os.path.join(CL_WORK if skin == "claude" else os.path.join(ROOT, "work", "gemini_gifs"),
                                     f"merge_report_{skin}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("  wrote", outdir)

    if copy_to_mods:
        deploy_merged(skin)
    return rep


def deploy_merged(skin):
    cfg = SKINS[skin]
    out_name = cfg["out"]
    src = os.path.join(KANIM, out_name)
    for md in MOD_DIRS:
        if not os.path.isdir(md):
            print("  skip missing mod dir", md)
            continue
        for sub in ("anim", os.path.join("anim", "assets")):
            dst_root = os.path.join(md, sub)
            if not os.path.isdir(dst_root):
                continue
            # 写入新单包
            dst = os.path.join(dst_root, out_name)
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
            # 删除旧 extra 包（避免残留被加载）
            for pk in cfg["extras"]:
                d = os.path.join(dst_root, pk)
                if os.path.isdir(d):
                    shutil.rmtree(d)
                    print("  removed old", d)
        print("  deployed", out_name, "->", md)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skin", choices=["whale", "claude", "all"], default="all")
    ap.add_argument("--deploy", action="store_true")
    args = ap.parse_args()
    skins = ["whale", "claude"] if args.skin == "all" else [args.skin]
    for sk in skins:
        merge_skin(sk, copy_to_mods=args.deploy)


if __name__ == "__main__":
    main()