# -*- coding: utf-8 -*-
"""列出复制人相关的全部贴图(Texture2D)与服装类 kanim 资源。"""
import re, os
import UnityPy

GAME = r"D:\Program Files (x86)\Steam\steamapps\common\OxygenNotIncluded\OxygenNotIncluded_Data"

def scan(rel, tex_pat, ta_pat=None):
    env = UnityPy.load(os.path.join(GAME, rel))
    texs, tas = [], []
    for obj in env.objects:
        t = obj.type.name
        if t == "Texture2D":
            try:
                d = obj.read(); n = str(getattr(d, "m_Name", "") or "")
                if tex_pat.search(n):
                    texs.append((n, getattr(d, "m_Width", 0), getattr(d, "m_Height", 0)))
            except Exception:
                pass
        elif ta_pat and t == "TextAsset":
            try:
                d = obj.read(); n = str(getattr(d, "m_Name", "") or "")
                if ta_pat.search(n):
                    tas.append(n)
            except Exception:
                pass
    return texs, sorted(set(tas))

TEX = re.compile(r"^(hair_swap|hat_swap|head_master_swap|head_swap|body_swap|body_comp_default|bodysuit_|body_|suit_|outfit|clothing|dupe|minion)", re.I)
texs, tas = scan("sharedassets0.assets", TEX, re.compile(r"^(body_|bodysuit_|hair_swap|hat_swap|head_swap|head_master_swap)"))
print(f"sharedassets0: dupes textures={len(texs)}")
for n, w, h in sorted(texs):
    print(f"   {n}  {w}x{h}")
print("sharedassets0 clothing/head builds:")
print("   " + ", ".join(tas))

for rel in ["StreamingAssets\\expansion1_bundle", "StreamingAssets\\dlc2_bundle", "StreamingAssets\\dlc3_bundle",
            "StreamingAssets\\dlc4_bundle", "StreamingAssets\\dlc5_bundle", "StreamingAssets\\cosmetic1_bundle",
            "StreamingAssets\\hires_base_bundle"]:
    p = os.path.join(GAME, rel)
    if not os.path.exists(p): continue
    texs, tas = scan(rel, re.compile(r"cloth|outfit|cosmetic|dupe|hair|hat|suit|skin|blueprint", re.I), re.compile(r"cloth|outfit|dupe|hair", re.I))
    print(f"\n{rel}: textures={len(texs)}")
    for n, w, h in sorted(texs)[:40]:
        print(f"   {n}  {w}x{h}")
    if len(texs) > 40: print(f"   ... 共 {len(texs)} 张")
    print("   TA:", ", ".join(tas[:20]), ("..." if len(tas) > 20 else ""))