# -*- coding: utf-8 -*-
"""按“序列长度”重新给出复制人各符号的帧数契约（build 条目数 vs 序列长度 vs anim 最大引用）。"""
import os, json
from kanimtool.parser import Parser

REF = r"D:\aiwork\queyang\AiMascotDupes\reference"
contract = json.load(open(r"D:\aiwork\queyang\AiMascotDupes\work\symbol_contract.json", encoding="utf-8"))["symbols"]
by_hash = {v["hash"]: v for v in contract.values()}
p = Parser()
for fn in ["body_comp_default_build", "body_swap_build", "head_swap_build", "hair_swap_build", "hat_swap_build", "head_master_swap_build"]:
    b = p.parse_build(open(os.path.join(REF, fn + ".bytes"), "rb").read())
    print(f"\n== {b.name} ==")
    for s in b.symbols:
        nm = b.strings.get(s.hash, "?")
        c = by_hash.get(s.hash, {})
        need = c.get("needed_frames", 0)
        if need <= 0:
            continue
        seq = len(s.sequence)
        durations = sorted({f.duration for f in s.frames})
        print(f"   {nm:20s} 条目={len(s.frames):<3d} 序列长={seq:<3d} anim最大引用={need:<3d} durations={durations}")
    if b.name == "hair_swap":
        s = b.symbols[0]
        print("   [示例] hair_001 各条目:", [(f.seq_idx, f.duration) for f in s.frames])
    if b.name == "body_comp_default":
        for want in ("torso", "snapto_hair", "belt", "hand_paint"):
            s = b.get_symbol(want)
            print(f"   [示例] {want}: entries={len(s.frames)} seq_len={len(s.sequence)}")
            print("        ", [(f.seq_idx, f.duration) for f in s.frames][:40])