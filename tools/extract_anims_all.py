# -*- coding: utf-8 -*-
"""把游戏里全部复制人动作 anim（TextAsset）无损导出到 work/anims_src/ 并写 manifest。
来源：sharedassets0.assets（本体全部）+ StreamingAssets 里 DLC 包中额外的 dupe 动作。"""
import os, re, sys, json
import UnityPy

GD = r"D:\Program Files (x86)\Steam\steamapps\common\OxygenNotIncluded\OxygenNotIncluded_Data"
OUT = r"D:\aiwork\queyang\AiMascotDupes\work\anims_src"
os.makedirs(OUT, exist_ok=True)
EXCL = re.compile(r"bionic|rover|kettle|_bot_|starfield_menu", re.I)

manifest = {}   # name -> source

def grab(container, src_tag, only_new=True):
    env = UnityPy.load(container)
    n = 0
    for obj in env.objects:
        try:
            if obj.type.name != "TextAsset":
                continue
            d = obj.read()
            nm = getattr(d, "m_Name", "") or ""
            if not nm.endswith("_anim") or not nm.startswith("anim_"):
                continue
            if EXCL.search(nm):
                continue
            if only_new and nm in manifest:
                continue
            raw = d.m_Script
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "surrogateescape")
            raw = bytes(raw)
            if raw[:4] != b"ANIM":
                continue
            open(os.path.join(OUT, nm + ".bytes"), "wb").write(raw)
            manifest[nm] = src_tag
            n += 1
        except Exception:
            continue
    print(f"{src_tag}: +{n} (total {len(manifest)})", flush=True)

grab(os.path.join(GD, "sharedassets0.assets"), "base")
SA = os.path.join(GD, "StreamingAssets")
for b in ("expansion1_bundle", "dlc2_bundle", "dlc3_bundle", "dlc4_bundle", "dlc5_bundle", "cosmetic1_bundle"):
    p = os.path.join(SA, b)
    if os.path.exists(p):
        grab(p, b)
json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("done", len(manifest))