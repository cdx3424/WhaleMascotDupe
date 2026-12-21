# -*- coding: utf-8 -*-
"""为已合并的皮肤包添加打招呼 react 别名 clip（复用已有 happy1 挥手动画，不新增图集/符号）。
从 happy1 的帧序列生成：站立 → 举手挥手 → 按反向帧收回手臂站立，20fps，非循环播完自然回到待机。
用法: python add_greeting_clips.py [--deploy] [--rebuild]
"""
import os, sys, struct, shutil, argparse

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
KANIM = os.path.join(ROOT, "work", "kanim")
MOD_DIRS = [
    os.path.join(ROOT, "mod", "WhaleMascotDupe"),
    r"C:\Users\17563\Documents\Klei\OxygenNotIncluded\mods\Dev\WhaleMascotDupe",
]

# 新 clip 名 -> 复用的已有 clip
ALIASES = {
    "skin_whale_base": {
        "src": "happy1",
        "new": ["whale_wave_react", "whale_wave_shy_react", "whale_wave_swim_react", "whale_fingerguns_react"],
    },
}
# 30 帧挥手 + 反向收手回站立；20fps 下总长 43/20=2.15s，与原版 63 帧 30fps(2.1s) 接近
GREETING_ORDER = list(range(30)) + [25, 21, 17, 13, 10, 8, 6, 5, 4, 3, 2, 1, 0]
GREETING_FPS = 20.0


def kstr(s):
    b = s.encode("utf-8")
    return struct.pack("<i", len(b)) + b


def read_anim(path):
    d = open(path, "rb").read()
    assert d[:4] == b"ANIM"
    ver, a, b, n = struct.unpack_from("<iiii", d, 4)
    off = 20
    clips = []
    for _ in range(n):
        st = off
        ln = struct.unpack_from("<i", d, off)[0]; off += 4
        nm = d[off:off + ln].decode("utf-8"); off += ln
        off += 12
        nf = struct.unpack_from("<i", d, off - 4)[0]
        for _ in range(nf):
            off += 16
            ne = struct.unpack_from("<i", d, off)[0]; off += 4
            off += ne * 60
        clips.append((nm, d[st:off]))
    trailer = d[off:]
    assert len(clips) == n
    return (ver, a, b), clips, trailer


def parse_clip(raw):
    ln = struct.unpack_from("<i", raw, 0)[0]; off = 4 + ln
    root_hash, fps = struct.unpack_from("<if", raw, off); off += 8
    nf = struct.unpack_from("<i", raw, off)[0]; off += 4
    frames = []
    for _ in range(nf):
        st = off
        off += 16
        ne = struct.unpack_from("<i", raw, off)[0]; off += 4
        off += ne * 60
        frames.append(raw[st:off])
    assert off == len(raw), (off, len(raw))
    return root_hash, fps, frames


def build_clip(new_name, root_hash, fps, frames, order):
    out = bytearray()
    out += kstr(new_name)
    out += struct.pack("<if", root_hash, fps)
    out += struct.pack("<i", len(order))
    for i in order:
        out += frames[i]
    return bytes(out)


def add_aliases(pack, deploy=False, rebuild=False):
    cfg = ALIASES[pack]
    apath = os.path.join(KANIM, pack, pack + "_anim.bytes")
    hdr, clips, trailer = read_anim(apath)
    names = {n for n, _ in clips}
    todo = [n for n in cfg["new"] if rebuild or n not in names]
    if not todo:
        print(pack, "already has greeting clips")
    else:
        src_raw = next(raw for n, raw in clips if n == cfg["src"])
        root_hash, src_fps, frames = parse_clip(src_raw)
        assert len(frames) == 30, len(frames)
        new_raws = {n: build_clip(n, root_hash, GREETING_FPS, frames, GREETING_ORDER) for n in todo}
        # 重建/追加
        kept = [(n, raw) for n, raw in clips if n not in new_raws]
        for n in todo:
            kept.append((n, new_raws[n]))
            print("  +", n, "from", cfg["src"], "frames", len(GREETING_ORDER), "fps", GREETING_FPS)
        clips = kept
        out = bytearray()
        out += b"ANIM" + struct.pack("<iiii", hdr[0], hdr[1], hdr[2], len(clips))
        for _, raw in clips:
            out += raw
        out += trailer
        open(apath, "wb").write(out)
        print("  wrote", apath, len(clips), "clips")
    if deploy:
        for md in MOD_DIRS:
            for sub in ("anim", os.path.join("anim", "assets")):
                dst = os.path.join(md, sub, pack, pack + "_anim.bytes")
                if os.path.isdir(os.path.dirname(dst)):
                    shutil.copy2(apath, dst)
                    print("  synced", dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deploy", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    args = ap.parse_args()
    for pack in ALIASES:
        add_aliases(pack, deploy=args.deploy, rebuild=args.rebuild)


if __name__ == "__main__":
    main()