# -*- coding: utf-8 -*-
"""从 sharedassets0.assets 提取复制人外观参考资源到 reference/。"""
import os, re, sys
import UnityPy
from PIL import Image
import io

SRC = r"D:\Program Files (x86)\Steam\steamapps\common\OxygenNotIncluded\OxygenNotIncluded_Data\sharedassets0.assets"
OUT = r"D:\aiwork\queyang\AiMascotDupes\reference"
os.makedirs(OUT, exist_ok=True)

want_text = sys.argv[1:] if len(sys.argv) > 1 else [
    "hair_swap_build", "hair_swap_anim", "hat_swap_build", "hat_swap_anim",
    "head_master_swap_anim", "head_master_swap_build", "head_swap_build", "head_swap_anim",
    "body_swap_anim", "body_swap_build", "body_comp_default_anim", "body_comp_default_build",
    "anim_idles_default_anim", "anim_idles_default_build",
]
want_tex_pat = re.compile(r"^(hair_swap|hat_swap|head_master_swap|head_swap|body_swap|body_comp_default|anim_idles_default)", re.I)

env = UnityPy.load(SRC)
got_t, got_x = [], []
for obj in env.objects:
    tn = obj.type.name
    if tn == "TextAsset":
        try:
            d = obj.read()
            n = str(getattr(d, "m_Name", "") or "")
        except Exception:
            continue
        if n in want_text:
            raw = bytes(obj.get_raw_data())
            # TextAsset raw = name + script bytes; use helper to get script
            try:
                script = d.m_Script
                if isinstance(script, str):
                    script = script.encode("utf-8", "surrogateescape")
            except Exception:
                script = None
            if not script:
                script = raw
            with open(os.path.join(OUT, n + ".bytes"), "wb") as f:
                f.write(script)
            got_t.append((n, len(script)))
    elif tn == "Texture2D":
        try:
            d = obj.read()
            n = str(getattr(d, "m_Name", "") or "")
        except Exception:
            continue
        if want_tex_pat.search(n):
            try:
                img = d.image
                buf = io.BytesIO(); img.save(buf, "PNG")
                with open(os.path.join(OUT, n + ".png"), "wb") as f:
                    f.write(buf.getvalue())
                got_x.append((n, img.size))
            except Exception as e:
                got_x.append((n, "ERR " + str(e)[:40]))

print("TextAssets:", got_t)
print("Textures:", got_x)