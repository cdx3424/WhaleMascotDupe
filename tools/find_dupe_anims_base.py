# -*- coding: utf-8 -*-
"""扫描 resources.assets / sharedassets*.assets 里的 TextAsset，找复制人动画文件（anim_*_anim / *_build）。"""
import os, re, sys, json
import UnityPy

GD = r"D:\Program Files (x86)\Steam\steamapps\common\OxygenNotIncluded\OxygenNotIncluded_Data"
out = []
for f in ("resources.assets", "sharedassets0.assets", "sharedassets1.assets", "sharedassets2.assets"):
    p = os.path.join(GD, f)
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
            raw = d.m_Script if hasattr(d, "m_Script") else b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            hits.append((name, len(raw) if raw is not None else 0))
        except Exception:
            continue
    print(f"== {f}: {len(hits)} TextAssets", file=sys.stderr)
    for n, s in hits:
        out.append((f, n, s))
    del env
json.dump(out, open(r"D:\aiwork\queyang\AiMascotDupes\work\anim_scan_base.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("total", len(out))
for f, n, s in out:
    if re.search(r"anim_(loco|idle|sleep|work|talk|eat|react|emote|trait|interacts_(toilet|mop|sweep|wash|eat|bed|mess|deodorize|rationbox|vending|watercooler|medical|duct|suit|research|manualgenerator|Outhouse|BasicFabricator|craft|bottle|carry|deliver|drop|pickup))", n, re.I) or re.search(r"body_comp|dupe", n, re.I):
        print(f"{f}\t{n}\t{s}")