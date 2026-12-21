# -*- coding: utf-8 -*-
"""汇总各 build 的 symbol 名称/标志/帧数，辅助理解复制人骨架中的挂点关系。"""
from kanimtool.parser import Parser, _sdbm_lower
import os

REF = r"D:\aiwork\queyang\AiMascotDupes\reference"
p = Parser()
for fn in ["hair_swap_build", "hat_swap_build", "head_swap_build", "head_master_swap_build", "body_swap_build", "body_comp_default_build"]:
    data = open(os.path.join(REF, fn + ".bytes"), "rb").read()
    b = p.parse_build(data)
    print(f"== {fn}: build_name={b.name!r} symbols={len(b.symbols)} strings={len(b.strings)}")
    names = []
    for s in b.symbols:
        nm = b.strings.get(s.hash, "?")
        names.append(f"{nm}(f={len(s.frames)},flag={s.flags},path={s.path_id})")
    print("   " + ", ".join(names[:40]))
    if len(names) > 40:
        print("   ...  " + ", ".join(names[40:80]))
print("check hash hair_001 =", _sdbm_lower("hair_001"), "; snapto_hair =", _sdbm_lower("snapto_hair"))