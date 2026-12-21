# -*- coding: utf-8 -*-
"""批量：对 reference/anims 下的若干 anim 套用我们的新槽位规则 → 渲染代表 clip → 出抽帧拼图。
用法: python batch_preview.py [关键字 ...]  (不给关键字=全部已提取的 anim)
"""
import os, sys, subprocess, glob
from PIL import Image, ImageDraw
sys.path.insert(0, r"D:\aiwork\queyang\AiMascotDupes\tools")
from kanimtool.parser import Parser

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
PY = sys.executable
OUT_K = os.path.join(ROOT, "work", "kanim", "whale_parts", "patched")
OUT_W = os.path.join(ROOT, "work", "clips3")
os.makedirs(OUT_K, exist_ok=True); os.makedirs(OUT_W, exist_ok=True)
LOG = os.path.join(ROOT, "work", "art", "_chk_batch_log.txt")
logf = open(LOG, "w", encoding="utf-8")

def log(*a):
    s = " ".join(str(x) for x in a); print(s); logf.write(s + "\n"); logf.flush()

ADDS = ["--add", "head_901=snapto_headshape@after:neck", "--add", "hairback_901=snapto_headshape@after:snapto_pivot",
        "--add-arm", "arm_901=L@before:skirt", "--add-arm", "armr_901=R@before:skirt"]

def pick_clip(an):
    # 优先 loop，其次 pst/pre 之后的帧最多的
    loops = [a for a in an if a.name.endswith("_loop") and len(a.frames) >= 8]
    if loops:
        return loops[0]
    cands = sorted(an, key=lambda a: -len(a.frames))
    return cands[0]

keys = sys.argv[1:]
files = sorted(glob.glob(os.path.join(ROOT, "reference", "anims", "*.bytes")))
if keys:
    files = [f for f in files if any(k in os.path.basename(f) for k in keys)]

results = []
for f in files:
    base = os.path.basename(f).replace(".bytes", "")
    patched = os.path.join(OUT_K, base + ".bytes")
    r = subprocess.run([PY, os.path.join(ROOT, "tools", "patch_anim.py"), "--in", f, "--out", patched] + ADDS,
                       capture_output=True, text=True)
    skips = [l for l in (r.stdout + r.stderr).splitlines() if "skip" in l]
    log(f"== {base}: rc={r.returncode} skips={len(skips)} {skips[:2]}")
    if r.returncode != 0:
        log(r.stderr[-500:]); continue
    g = Parser().parse_anim(open(patched, "rb").read())
    anims = [a for a in g.animations if len(a.frames) > 0]
    if not anims:
        log("  no clips"); continue
    an = pick_clip(anims)
    out_webp = os.path.join(OUT_W, base + ".webp")
    cmd = [PY, os.path.join(ROOT, "tools", "render_parts_preview.py"), "clips3_" + base, patched, an.name]
    rr = subprocess.run(cmd, capture_output=True, text=True)
    ok = "webp frames" in rr.stdout
    log(f"  clip={an.name} frames={len(an.frames)} render_ok={ok} " + ("" if ok else rr.stderr[-300:]))
    if ok:
        results.append((base, an.name, os.path.join(ROOT, "work", "clips3_" + base + ".webp")))

# ---- 拼抽帧图（每行一个 anim，6 帧）----
logf.close()
bg = (110, 120, 125, 255); TH = 300
for gi in range(0, len(results), 4):
    grp = results[gi:gi + 4]
    rows = []
    for base, clip, webp in grp:
        im = Image.open(webp); n = im.n_frames
        idx = [round(k * (n - 1) / 5) for k in range(6)]; tiles = []
        for i in idx:
            im.seek(i); fr = im.convert("RGBA"); c = Image.new("RGBA", fr.size, bg); c.alpha_composite(fr)
            sc = TH / fr.size[1]; t = c.convert("RGB").resize((round(fr.size[0] * sc), TH), Image.LANCZOS)
            ImageDraw.Draw(t).text((4, 4), f"{base} f{i}", fill=(255, 255, 0)); tiles.append(t)
        rows.append(tiles)
    W = sum(t.size[0] for t in rows[0]); sh = Image.new("RGB", (W, TH * len(rows)), (20, 20, 20)); y = 0
    for tiles in rows:
        x = 0
        for t in tiles: sh.paste(t, (x, y)); x += t.size[0]
        y += TH
    out = os.path.join(ROOT, "work", "art", f"_chk_batch_{gi // 4 + 1:02d}.png"); sh.save(out)
    print("sheet", out, sh.size)