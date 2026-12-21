# -*- coding: utf-8 -*-
"""列出 sharedassets0.assets 中所有 TextAsset 名称，找复制人动画集。"""
import os, re
import UnityPy

p = r"D:\Program Files (x86)\Steam\steamapps\common\OxygenNotIncluded\OxygenNotIncluded_Data\sharedassets0.assets"
env = UnityPy.load(p)
names = []
for obj in env.objects:
    if obj.type.name != "TextAsset":
        continue
    try:
        d = obj.read()
        n = str(getattr(d, "m_Name", "") or "")
        raw = obj.get_raw_data()
        names.append((n, len(raw)))
    except Exception as e:
        names.append(("<ERR " + str(e)[:30] + ">", 0))

print("total TextAssets:", len(names))
anim = sorted(n for n, _ in names if n.startswith("anim_"))
print("anim_* count:", len(anim))
print(", ".join(a[5:].replace("_anim", "").replace("_build", "") for a in anim[:200]))
print("--- names containing hair/hat/swap/head/body ---")
for n, s in sorted(names):
    if re.search(r"hair|hat_swap|swap|head|body", n, re.I):
        print("  ", n, s)