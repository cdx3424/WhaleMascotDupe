# -*- coding: utf-8 -*-
"""根据 work/preview_all/records.json + work/preview_orig/records.json 生成对比版 INDEX.md 和 gallery.html。
每个动作的每一段：左边=自制版，右边=原版（同一画布、同一帧顺序直接对比）。
"""
import os, json, html, collections

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
OUT = os.path.join(ROOT, "work", "preview_all")
OUT_ORIG = os.path.join(ROOT, "work", "preview_orig")
recs = json.load(open(os.path.join(OUT, "records.json"), encoding="utf-8"))
orig = {}
op = os.path.join(OUT_ORIG, "records.json")
if os.path.exists(op):
    orig = {r["name"]: r for r in json.load(open(op, encoding="utf-8"))}

known = []
paired = []
for r in sorted(recs, key=lambda x: x["name"]):
    if r.get("ok") and (r.get("files") or []):
        known.append(r)
        o = orig.get(r["name"])
        if o and o.get("ok") and len(o.get("files", [])):
            paired.append(r)
bad = [r for r in recs if not r.get("ok")]

by_cat = collections.defaultdict(list)      # 画廊只放“自制+原版都出齐”的动作
for r in paired:
    by_cat[r["cat"]].append(r)
for v in by_cat.values():
    v.sort(key=lambda r: r["name"])
by_cat_all = collections.defaultdict(list)  # 索引列全部自制已完成动作
for r in known:
    by_cat_all[r["cat"]].append(r)

def orig_file(orig_name, rel):
    """原版对应的分段文件：优先同名，其次是否存在"""
    o = orig.get(orig_name)
    if not o or not o.get("ok"):
        return None
    files = {f["file"]: f for f in o["files"]}
    if rel in files:
        return files[rel]
    # 帧数分段可能不同：退而求其次按序号
    idx = rel.split("__p")[-1] if "__p" in rel else "1"
    for f in o["files"]:
        if f["file"].endswith(("__p" + idx + ".webp") if "__p" in rel else ".webp") and f["file"] == rel:
            return f
    gi = int(idx) - 1
    return o["files"][gi] if gi < len(o["files"]) else None

# ---------- INDEX.md ----------
lines = ["# 小鲸鱼换皮 · 全动作动图预览索引（自制 vs 原版）", "",
         f"自制版已完成 {len(known)} 个动作（{sum(len(r['files']) for r in known)} 个 webp），其中已配好原版对比 {len(paired)} 个；"
         f"原版已渲染 {sum(1 for r in orig.values() if r.get('ok'))} 个动作；渲染失败 {len(bad)} 个。", ""]
if bad:
    lines.append("## 未出图 / 失败")
    for r in bad:
        lines.append(f"- {r['name']}: {r.get('err')}")
    lines.append("")
for cat in sorted(by_cat_all):
    lines.append(f"## {cat}（{len(by_cat_all[cat])}）")
    for r in by_cat_all[cat]:
        fs = "; ".join(f"`{f['file']}` {f['frames']}帧[{' + '.join(f['clips'])}]" for f in r["files"])
        tag = "" if r in paired else "（原版待出）"
        lines.append(f"- **{r['name'][5:-5]}**{tag} — {fs}")
    lines.append("")
open(os.path.join(OUT, "INDEX.md"), "w", encoding="utf-8").write("\n".join(lines))

# ---------- gallery.html ----------
cats = sorted(by_cat)
nfiles = 0
cards = []
for c in cats:
    cards.append(f'<h2 id="{html.escape(c)}" data-cat="{html.escape(c)}">{html.escape(c)} <span class="cnt">（{len(by_cat[c])} 个动作）</span></h2><div class="grid">')
    for r in by_cat[c]:
        name = r["name"]
        for f in r["files"]:
            nfiles += 1
            o = orig_file(name, f["file"])
            title = html.escape(name[5:-5]) + ("" if "__p" not in f["file"] else " · " + f["file"].split("__p")[-1][:-5])
            oimg = (f'<img loading="lazy" class="o" src="../preview_orig/{html.escape(o["file"])}" alt="">'
                    if o else '<div class="noimg">原版未出图</div>')
            cards.append(
                f'<div class="card" data-cat="{html.escape(c)}">'
                f'<div class="pair"><div class="pane"><img loading="lazy" class="m" src="{html.escape(f["file"])}" alt=""><span class="tag mtag">自制</span></div>'
                f'<div class="pane">{oimg}<span class="tag otag">原版</span></div></div>'
                f'<div class="t">{title}</div><div class="s">{f["frames"]}帧 · {html.escape(" + ".join(f["clips"]))}</div></div>')
    cards.append("</div>")

head = """<!doctype html><html lang="zh"><head><meta charset="utf-8"><title>小鲸鱼换皮 · 动作对比预览</title>
<style>
body{margin:0;background:#1e2226;color:#dde3e8;font:14px/1.5 system-ui,"Microsoft YaHei",sans-serif}
header{position:sticky;top:0;z-index:9;background:#16191c;padding:8px 16px;border-bottom:1px solid #333;display:flex;gap:10px;flex-wrap:wrap;align-items:center}
header b{color:#7fd6ff}
nav a{color:#9fd0ff;text-decoration:none;margin-right:8px;font-size:13px}
nav a:hover{text-decoration:underline}
nav{padding:4px 16px;background:#16191c;position:sticky;top:42px;z-index:8;border-bottom:1px solid #2a2e33;max-height:76px;overflow:auto}
label.v{font-size:13px;cursor:pointer;user-select:none}
h2{margin:24px 16px 8px;color:#8fd0ff;border-left:4px solid #3a8fd0;padding-left:8px}
h2 .cnt{font-size:13px;color:#8a97a1}
.grid{display:flex;flex-wrap:wrap;gap:10px;padding:0 16px}
.card{background:#282d33;border-radius:8px;padding:6px;width:436px}
.pair{display:flex;gap:4px}
.pane{position:relative;flex:1;min-width:0}
.pane img{width:100%;height:300px;object-fit:contain;background:#6e787d;border-radius:4px;display:block}
.noimg{height:300px;border-radius:4px;background:#3a4046;display:flex;align-items:center;justify-content:center;color:#889;font-size:12px}
.tag{position:absolute;left:4px;top:4px;font-size:11px;padding:0 5px;border-radius:3px;color:#fff}
.mtag{background:#1c6fb0}.otag{background:#7a5a1a}
.t{font-size:12px;margin-top:4px;word-break:break-all}
.s{font-size:11px;color:#93a2ad}
body.only-m .pane.o{display:none} body.only-o .pane.m{display:none}
</style></head><body>
<header><b>小鲸鱼换皮 · 动作对比预览</b><span id="stat"></span>
<label class="v"><input type="radio" name="v" value="both" checked>并排</label>
<label class="v"><input type="radio" name="v" value="only-m">只看自制</label>
<label class="v"><input type="radio" name="v" value="only-o">只看原版</label>
<span style="font-size:12px;color:#8a97a1">左=自制（蓝标） 右=原版（黄标），同画布同帧序，各段 pre→loop×2→pst</span></header>
<nav>""" + "".join(f'<a href="#{html.escape(c)}">{html.escape(c)}({len(by_cat[c])})</a>' for c in cats) + "</nav>"
stat_text = f"已配好对比 {len(paired)}/{len(known)} 个动作 / {nfiles} 段动图"
script = f"""<script>
document.getElementById("stat").textContent="{stat_text}";
document.querySelectorAll('input[name=v]').forEach(r=>r.addEventListener('change',e=>{{document.body.classList.toggle('only-m',e.target.value==='only-m');document.body.classList.toggle('only-o',e.target.value==='only-o');}}));
</script></body></html>"""
open(os.path.join(OUT, "gallery.html"), "w", encoding="utf-8").write(head + "\n".join(cards) + script)
with_o = sum(1 for c in cats for r in by_cat[c] for f in [] )
print("gallery+index:", len(known), "anims", nfiles, "part-cards; cats", len(cats), "; bad", len(bad))