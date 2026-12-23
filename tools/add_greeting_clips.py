# -*- coding: utf-8 -*-
"""为已合并的皮肤包添加 react 类表情别名 clip（不新增图集/符号）。
- 打招呼：Wave / Wave_Shy / FingerGuns / Wave_Swim
- 赞赏（路过点赞）：ThumbsUp / ThumbsUp_Swim
- deepseek：复用 happy1 的挥手帧序列（30 帧 + 反向收手，20fps，2.15s）
- Claude：暂未生成专属表情，复用 idle_emote / treading_loop，至少不会回退成原版皮肤
用法: python add_greeting_clips.py [--deploy] [--rebuild]
"""
import os, sys, struct, shutil, argparse

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
KANIM = os.path.join(ROOT, "work", "kanim")
MOD_DIRS = [
    os.path.join(ROOT, "mod", "WhaleMascotDupe"),
    r"C:\Users\17563\Documents\Klei\OxygenNotIncluded\mods\Dev\WhaleMascotDupe",
]

# 30 帧挥手 + 反向收手回站立；20fps 下总长 43/20=2.15s，与原版 63 帧 30fps(2.1s) 接近
GREETING_ORDER = list(range(30)) + [25, 21, 17, 13, 10, 8, 6, 5, 4, 3, 2, 1, 0]

RULES = {
    "skin_whale_base": [
        {
            "src": "happy1",
            "fps": 20.0,
            "order": GREETING_ORDER,
            "new": [
                "whale_wave_react", "whale_wave_shy_react", "whale_wave_swim_react", "whale_fingerguns_react",
                "whale_thumbsup_react", "whale_thumbsup_swim_react",
            ],
        },
    ],
    "skin_claude_base": [
        {
            "src": "idle_emote",
            "fps": 15.0,
            "order": None,
            "new": [
                "whale_wave_react", "whale_wave_shy_react", "whale_fingerguns_react", "whale_thumbsup_react",
            ],
        },
        {
            "src": "swim_swim_1_0_loop",
            "fps": None,
            "order": None,
            "new": [
                "whale_wave_swim_react", "whale_thumbsup_swim_react",
            ],
        },
    ],
}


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


def add_aliases_for_pack(pack, deploy=False, rebuild=False):
    apath = os.path.join(KANIM, pack, pack + "_anim.bytes")
    hdr, clips, trailer = read_anim(apath)
    names = {n for n, _ in clips}
    by_name = dict(clips)
    new_raws = {}
    for rule in RULES.get(pack, []):
        todo = [n for n in rule["new"] if rebuild or n not in names]
        if not todo:
            print(pack, rule["src"], "aliases already present")
            continue
        src_raw = by_name[rule["src"]]
        root_hash, src_fps, frames = parse_clip(src_raw)
        fps = rule["fps"] if rule["fps"] is not None else src_fps
        order = rule["order"] if rule["order"] is not None else list(range(len(frames)))
        for n in todo:
            new_raws[n] = build_clip(n, root_hash, fps, frames, order)
            print("  +", n, "from", rule["src"], "frames", len(order), "fps", fps)
    if new_raws:
        kept = [(n, raw) for n, raw in clips if n not in new_raws]
        order_names = [n for n, _ in clips if n not in new_raws] + [n for n in new_raws]
        by_name2 = dict(kept)
        by_name2.update(new_raws)
        clips = [(n, by_name2[n]) for n in order_names]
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


def add_aliases(pack, deploy=False, rebuild=False):
    add_aliases_for_pack(pack, deploy=deploy, rebuild=rebuild)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deploy", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--skin", choices=["all", "whale", "claude"], default="all")
    args = ap.parse_args()
    skins = list(RULES) if args.skin == "all" else (["skin_whale_base"] if args.skin == "whale" else ["skin_claude_base"])
    for pack in skins:
        add_aliases_for_pack(pack, deploy=args.deploy, rebuild=args.rebuild)


if __name__ == "__main__":
    main()