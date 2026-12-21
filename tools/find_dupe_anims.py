# -*- coding: utf-8 -*-
"""在游戏 StreamingAssets 里找复制人全部动画的 TextAsset（anim_* / body_comp_* / ...），列出名字和大小。"""
import os, re, sys, json
import UnityPy

GAME_DATA = r"D:\Program Files (x86)\Steam\steamapps\common\OxygenNotIncluded\OxygenNotIncluded_Data"
SA = os.path.join(GAME_DATA, "StreamingAssets")
pat = re.compile(r"anim_|body_comp|dupe|swap|_build$", re.I)

out = []
files = [f for f in sorted(os.listdir(SA)) if os.path.isfile(os.path.join(SA, f)) and not f.lower().endswith((".png", ".txt", ".json", ".dll", ".exe", ".cfg", ".bmp", ".wav", ".ogg", ".ttf"))]
print("files:", len(files), file=sys.stderr)
for f in files:
    p = os.path.join(SA, f)
    try:
        env = UnityPy.load(p)
    except Exception as e:
        print("LOADFAIL", f, e, file=sys.stderr); continue
    hits = []
    for obj in env.objects:
        try:
            if obj.type.name != "TextAsset":
                continue
            d = obj.read()
            name = getattr(d, "m_Name", "") or getattr(d, "name", "")
            if pat.search(name):
                raw = d.m_Script if hasattr(d, "m_Script") else b""
                if isinstance(raw, str):
                    raw = raw.encode("utf-8", "ignore")
                hits.append((name, len(raw) if raw is not None else 0))
        except Exception:
            continue
    print(f"== {f}: {len(hits)} hits", file=sys.stderr)
    for n, s in hits:
        out.append((f, n, s))
json.dump(out, open(r"D:\aiwork\queyang\AiMascotDupes\work\anim_scan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("total", len(out))
for f, n, s in out:
    if re.search(r"anim_|body_comp", n, re.I) and not re.search(r"critter|plant|build|fx|ui", n, re.I):
        print(f"{f}\t{n}\t{s}")