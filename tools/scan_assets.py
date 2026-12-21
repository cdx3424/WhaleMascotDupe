# -*- coding: utf-8 -*-
"""扫描游戏资源文件，定位复制人相关的 TextAsset（kanim / kanim build 等）。"""
import sys, os, re
import UnityPy

GAME_DATA = r"D:\Program Files (x86)\Steam\steamapps\common\OxygenNotIncluded\OxygenNotIncluded_Data"
TARGETS = [r"StreamingAssets\expansion1_bundle", r"StreamingAssets\hires_base_bundle",
           r"StreamingAssets\dlc2_bundle", r"StreamingAssets\dlc3_bundle",
           r"StreamingAssets\dlc4_bundle", r"StreamingAssets\dlc5_bundle",
           r"StreamingAssets\cosmetic1_bundle",
           r"resources.assets", r"sharedassets0.assets", r"sharedassets1.assets", r"sharedassets2.assets"]

pat = re.compile(r"hair|dupe|swap|body_comp|head_swap", re.I)

for rel in TARGETS:
    p = os.path.join(GAME_DATA, rel)
    if not os.path.exists(p):
        print("MISSING", rel); continue
    try:
        env = UnityPy.load(p)
    except Exception as e:
        print("LOAD FAIL", rel, e); continue
    hits = []
    total = 0
    for obj in env.objects:
        total += 1
        try:
            if obj.type.name not in ("TextAsset",):
                continue
            d = obj.read()
            name = getattr(d, "m_Name", "") or getattr(d, "name", "")
            if pat.search(name):
                raw = d.m_Script if hasattr(d, "m_Script") else b""
                size = len(raw) if isinstance(raw, (bytes, bytearray)) else 0
                hits.append((name, size))
        except Exception:
            continue
    print(f"== {rel}: objects={total}, hits={len(hits)}")
    for n, s in sorted(hits)[:80]:
        print(f"   {n}  ({s} bytes)")