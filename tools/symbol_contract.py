# -*- coding: utf-8 -*-
"""统计全部 anim_* 动画实际引用的 symbol 及最大帧号，得出“全身换皮”真正要画的帧数契约。"""
import re, os, sys, json, time
from collections import defaultdict
import UnityPy
from kanimtool.parser import Parser

SRC = r"D:\Program Files (x86)\Steam\steamapps\common\OxygenNotIncluded\OxygenNotIncluded_Data\sharedassets0.assets"
OUT = r"D:\aiwork\queyang\AiMascotDupes\work\symbol_contract.json"

t0 = time.time()
env = UnityPy.load(SRC)
raw_anims, raw_builds = [], []
for obj in env.objects:
    if obj.type.name != "TextAsset":
        continue
    try:
        d = obj.read()
        n = str(getattr(d, "m_Name", "") or "")
    except Exception:
        continue
    if not n.startswith("anim_"):
        continue
    try:
        s = d.m_Script
        if isinstance(s, str):
            s = s.encode("utf-8", "surrogateescape")
    except Exception:
        s = None
    if not s:
        continue
    if n.endswith("_anim"):
        raw_anims.append((n, bytes(s)))
    elif n.endswith("_build"):
        raw_builds.append((n, bytes(s)))
print(f"TextAssets: anims={len(raw_anims)} builds={len(raw_builds)}  ({time.time()-t0:.1f}s)", flush=True)

p = Parser()
names = {}                      # hash -> name
use_max = defaultdict(int)      # hash -> max frame idx used
use_anims = defaultdict(set)    # hash -> set of anim kanim names
anim_clip_count = 0
anim_errs = 0
for n, s in raw_anims:
    try:
        g = p.parse_anim(s)
    except Exception as e:
        anim_errs += 1
        continue
    names.update(g.strings)
    anim_clip_count += len(g.animations)
    seen = set()
    for a in g.animations:
        for f in a.frames:
            for e in f.elements:
                if e.frame > use_max[e.symbol]:
                    use_max[e.symbol] = e.frame
                seen.add(e.symbol)
    for h in seen:
        use_anims[h].add(n)
print(f"parsed anims: clips={anim_clip_count} errors={anim_errs} symbols_used={len(use_max)}  ({time.time()-t0:.1f}s)", flush=True)

# builds
build_syms = defaultdict(dict)   # build_name -> hash -> (name, nframes)
for n, s in raw_builds:
    try:
        b = p.parse_build(s)
    except Exception as e:
        continue
    names.update(b.strings)
    bn = b.name or n
    for sym in b.symbols:
        build_syms[bn][sym.hash] = (b.strings.get(sym.hash, names.get(sym.hash, "?")), len(sym.frames))

# 也并入 reference 里已提取的非 anim build
REF = r"D:\aiwork\queyang\AiMascotDupes\reference"
for fn in ["body_comp_default_build", "body_swap_build", "head_swap_build", "hair_swap_build", "hat_swap_build", "head_master_swap_build"]:
    b = p.parse_build(open(os.path.join(REF, fn + ".bytes"), "rb").read())
    names.update(b.strings)
    for sym in b.symbols:
        build_syms[b.name][sym.hash] = (b.strings.get(sym.hash, "?"), len(sym.frames))

print("builds parsed:", len(build_syms))
# save
out = {"symbols": {}}
for h in sorted(use_max, key=lambda x: names.get(x, "")):
    nm = names.get(h, "?")
    defined = [(bn, build_syms[bn][h][1]) for bn in build_syms if h in build_syms[bn]]
    out["symbols"][nm] = {"hash": h, "max_frame_used": use_max[h], "needed_frames": use_max[h] + 1,
                          "anim_count": len(use_anims[h]), "defined_in": defined}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", OUT)

# report: group by defining build for the dupe-related builds
DUP = ["body_comp_default", "body_swap", "head_swap", "hair_swap", "hat_swap", "head_master_swap"]
for bn in DUP:
    if bn not in build_syms:
        continue
    rows = []
    for h, (nm, nf) in build_syms[bn].items():
        need = use_max.get(h, -1) + 1
        rows.append((nm, nf, need, len(use_anims.get(h, ()))))
    used = [r for r in rows if r[2] > 0]
    print(f"\n== {bn}: 定义 {len(rows)} 个符号, 被 anim 引用 {len(used)} 个")
    for nm, nf, need, na in sorted(used, key=lambda r: -r[2])[:70]:
        print(f"   {nm:24s} build帧={nf:<3d} anim用到帧={need:<3d} 出现在{na}个anim")
# symbols used but defined nowhere
orphan = [(names.get(h, "?"), use_max[h] + 1) for h in use_max if not any(h in build_syms[bn] for bn in build_syms)]
print("\n未被任何已解析 build 定义的符号:", orphan[:30], "count=", len(orphan))