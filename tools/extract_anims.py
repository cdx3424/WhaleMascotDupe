# -*- coding: utf-8 -*-
"""从 sharedassets0.assets 提取指定名字的复制人 anim TextAsset 到 reference/anims/。"""
import os, sys, json
import UnityPy

GD = r"D:\Program Files (x86)\Steam\steamapps\common\OxygenNotIncluded\OxygenNotIncluded_Data"
OUT = r"D:\aiwork\queyang\AiMascotDupes\reference\anims"
os.makedirs(OUT, exist_ok=True)
names = sys.argv[1:]
if not names:
    names = ["anim_loco_walk_anim", "anim_construction_default_anim", "anim_sleep_bed_anim",
             "anim_eat_table_anim", "anim_eat_table_l_anim", "anim_react_wave_anim", "anim_climb_slow_anim",
             "anim_loco_swim_anim", "anim_loco_tube_anim", "anim_loco_firepole_anim",
             "anim_idle_bladder_anim", "anim_idle_happy_anim", "anim_mop_dirtywater_anim",
             "anim_interacts_toiletflush_anim", "anim_interacts_outhouse_anim", "anim_interacts_washbasin_anim",
             "anim_interacts_watercooler_anim", "anim_emotes_default_anim", "anim_react_laugh_anim",
             "anim_react_thumbsup_anim", "anim_react_morning_stretch_anim", "anim_interacts_locker_anim",
             "anim_rest_bed_anim", "anim_loco_walk_cold_anim", "anim_loco_walk_suffocate_anim", "anim_loco_wounded_anim"]
want = set(names)
env = UnityPy.load(os.path.join(GD, "sharedassets0.assets"))
got = {}
for obj in env.objects:
    try:
        if obj.type.name != "TextAsset":
            continue
        d = obj.read()
        nm = getattr(d, "m_Name", "") or ""
        if nm in want:
            raw = d.m_Script
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "surrogateescape")   # 必须 surrogateescape，否则非 UTF-8 字节会被丢
            open(os.path.join(OUT, nm + ".bytes"), "wb").write(bytes(raw))
            got[nm] = len(raw)
    except Exception:
        continue
for n in names:
    print(("OK  " if n in got else "MISS"), n, got.get(n, ""))