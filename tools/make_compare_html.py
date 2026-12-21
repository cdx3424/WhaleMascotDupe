# -*- coding: utf-8 -*-
"""生成"原版素材 vs 我们的素材"对比清单网页 work/art/whale_src/compare.html
每个符号左右并排：左=原版底稿 xxx_guide.png，右=我们的画布 xxx_sheet.png（画完覆盖后刷新页面即可看到变化）。
进度取自 work/kanim/whale_vanilla/build_report.json（run build_vanilla_parts.py 后更新）。
"""
import os, sys, json, html, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import whale_vanilla_spec as V

REPORT = os.path.join(V.ROOT, "work", "kanim", "whale_vanilla", "build_report.json")


def main():
    man = json.load(open(V.MANIFEST, encoding="utf-8"))
    S = man["symbols"]
    rep = {}
    if os.path.exists(REPORT):
        try:
            rep = json.load(open(REPORT, encoding="utf-8"))
        except Exception:
            rep = {}

    tot_slots = sum(len(S[s["name"]]["slots"]) for s in V.SYMBOLS if s["name"] in S)
    tot_drawn = sum(min(rep.get(s["name"], {}).get("drawn", 0), len(S[s["name"]]["slots"]))
                    for s in V.SYMBOLS if s["name"] in S)

    B = []
    B.append("<!doctype html><html lang='zh'><head><meta charset='utf-8'>")
    B.append("<meta name='viewport' content='width=device-width,initial-scale=1'>")
    B.append("<title>鲸鱼娘素材对比清单 · 原版 vs 新作</title>")
    B.append("""<style>
:root{color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:#14171c;color:#dfe5ee;font:14px/1.6 'Microsoft YaHei',system-ui,sans-serif}
header{position:sticky;top:0;z-index:9;background:#1b1f27ee;backdrop-filter:blur(6px);border-bottom:1px solid #2a3140;padding:10px 18px}
header h1{margin:0 0 4px;font-size:17px}
.bar{height:8px;background:#2a3140;border-radius:4px;overflow:hidden;max-width:520px;display:inline-block;vertical-align:middle;width:300px}
.bar>i{display:block;height:100%;background:linear-gradient(90deg,#3e8cff,#47d18a)}
.sub{color:#93a0b4;font-size:12px}
nav{margin-top:6px;display:flex;flex-wrap:wrap;gap:6px}
nav a{color:#b8c7dd;text-decoration:none;font-size:12px;padding:1px 7px;border:1px solid #2e3747;border-radius:10px;background:#1a1f28}
nav a.done{border-color:#2f7d55;color:#8ee0b0}
nav a.part{border-color:#8a6d2a;color:#f0cf7a}
nav a.blank{border-color:#444;color:#8b93a1}
section{padding:6px 18px 30px;max-width:1500px;margin:0 auto}
h2{margin:26px 0 8px;font-size:16px;color:#9fc3ff;border-left:4px solid #3e8cff;padding-left:8px}
.card{background:#1a1e26;border:1px solid #262d3a;border-radius:10px;margin:14px 0;padding:10px 12px 12px}
.card h3{margin:0 0 2px;font-size:15px}
.card .meta{color:#93a0b4;font-size:12px;margin-bottom:6px}
.card .hint{margin:0 0 8px;color:#c6d0de;font-size:13px}
.pair{display:flex;gap:10px;align-items:flex-start;flex-wrap:wrap}
.pane{flex:1 1 420px;min-width:300px;background:#0f1217;border:1px solid #222936;border-radius:8px;padding:6px}
.pane .lab{font-size:12px;color:#9fb2c8;padding:1px 4px 5px;display:flex;justify-content:space-between;gap:8px}
.pane .lab b{color:#dfe5ee}
.pane img{display:block;width:100%;height:auto;border-radius:4px;background:#000}
.pane.left img{background:#262b33}
.pane.right img{background:#00ff00}
.tag{font-size:11px;padding:0 6px;border-radius:8px;white-space:nowrap}
.t-ok{background:#1f4d38;color:#9ff0c4}.t-part{background:#54431d;color:#ffd98a}.t-none{background:#3a2222;color:#ff9f9f}.t-blank{background:#2c3038;color:#aab}
.dim{color:#8b94a3;font-size:11px;margin-top:4px}
details{margin-top:6px}summary{cursor:pointer;color:#93a0b4;font-size:12px}
table{border-collapse:collapse;font-size:12px;margin-top:6px}td,th{border:1px solid #2a3140;padding:2px 8px;text-align:left}th{background:#1f2530}
</style></head><body>""")
    pct = (100.0 * tot_drawn / tot_slots) if tot_slots else 0
    B.append(f"<header><h1>鲸鱼娘素材对比清单 · 原版 vs 新作</h1>")
    B.append(f"<span class='bar'><i style='width:{pct:.1f}%'></i></span> <b>已画 {tot_drawn}/{tot_slots} 格（{pct:.0f}%）</b> "
             f"<span class='sub'>· 左＝原版底稿（红叉=枢轴，青框=贴图范围，格号/像素在格子左上） · 右＝我们的绿幕画布（画完覆盖 xxx_sheet.png，刷新生效）"
             f" · 更新 {time.strftime('%H:%M:%S')}</span>")
    B.append("<nav>")
    for sd in V.SYMBOLS:
        nm = sd["name"]
        if nm not in S:
            continue
        ms = S[nm]; n = len(ms["slots"]); d = rep.get(nm, {}).get("drawn", 0)
        blank = rep.get(nm, {}).get("blank", False)
        cls = "done" if (d >= n and not blank) else ("blank" if blank else ("part" if d > 0 else ""))
        B.append(f"<a class='{cls}' href='#{nm}'>{nm} <span style='opacity:.7'>{d}/{n}</span></a>")
    B.append("</nav></header><section>")
    # 原版完整复制人参考（看位置/层级）
    refs = [("vanilla_ref_skin_idle_annotated.png", "★原版·仅皮肤层 idle f0（已去装饰与衣服：裙/腰带/项链/护目镜/帽子/发带/背包/特效/袖子/袖口/裤腿外层/鞋；编号 1=最上层）"),
            ("vanilla_ref_skin_bury_f20_annotated.png", "★原版·仅皮肤层 bury_dupe f20 跪姿")]
    refs = [(f, c) for f, c in refs if os.path.exists(os.path.join(V.WHALE_SRC, f))]
    if refs:
        B.append("<h2>原版完整复制人参考（看部件位置 / 图层顺序）</h2><div class='pair'>")
        for f, c in refs:
            B.append(f"<div class='pane' style='flex:1 1 640px'><div class='lab'><b>{c}</b><span>{f}</span></div>"
                     f"<img src='{f}' alt='{f}'></div>")
        B.append("</div>")
        if os.path.exists(os.path.join(V.WHALE_SRC, "vanilla_ref_clean.png")):
            B.append("<div class='sub' style='margin:4px 0 14px'>无标注原版整图：<code>vanilla_ref_clean.png</code></div>")

    cur = None
    titles = {1: "第一批 · 身体", 2: "第二批 · 头 / 脸 / 表情 / 背后件", 3: "第三批 · 可选"}
    for sd in V.SYMBOLS:
        nm = sd["name"]
        if nm not in S:
            continue
        ms = S[nm]; n = len(ms["slots"])
        d = rep.get(nm, {}).get("drawn", 0); blank = rep.get(nm, {}).get("blank", False)
        if sd["phase"] != cur:
            cur = sd["phase"]
            B.append(f"<h2>{titles[cur]}</h2>")
        if blank:
            tag = "<span class='tag t-blank'>留空(透明)</span>"
        elif d >= n:
            tag = "<span class='tag t-ok'>已画完</span>"
        elif d > 0:
            tag = f"<span class='tag t-part'>部分 {d}/{n}</span>"
        else:
            tag = "<span class='tag t-none'>待画 0/%d</span>" % n
        mw = max(s["rect"][2] for s in ms["slots"]); mh = max(s["rect"][3] for s in ms["slots"])
        opt = "（可留空）" if sd.get("optional") else ""
        B.append(f"<div class='card' id='{nm}'>")
        B.append(f"<h3><code>{nm}</code> · {html.escape(sd['cn'])}{opt}　{tag}</h3>")
        B.append(f"<div class='meta'>{n} 格 · 单格最大 {mw}×{mh}px · 画布 <code>{nm}_sheet.png</code>"
                 + (f" · 已画槽位 {rep.get(nm, {}).get('drawn_slots')}" if d else "") + "</div>")
        B.append(f"<p class='hint'>{html.escape(sd['hint'])}</p>")
        B.append("<div class='pair'>")
        B.append(f"<div class='pane left'><div class='lab'><b>原版底稿</b><span>{nm}_guide.png</span></div>"
                 f"<img loading='lazy' src='{nm}_guide.png' alt='{nm} guide'></div>")
        B.append(f"<div class='pane right'><div class='lab'><b>我们的素材画布</b><span>{nm}_sheet.png</span></div>"
                 f"<img loading='lazy' src='{nm}_sheet.png' alt='{nm} sheet'></div>")
        B.append("</div>")
        # 槽位明细表
        B.append("<details><summary>槽位明细（格号 → 像素 → 枢轴在格内偏移）</summary><table><tr><th>格号</th><th>像素 W×H</th><th>枢轴(px, 相对格子左上)</th></tr>")
        g = ms["grid"]
        for s in ms["slots"]:
            rx, ry, W, H = s["rect"]
            px = g["pivot"][0] - rx; py = g["pivot"][1] - ry
            B.append(f"<tr><td>#{s['slot']}</td><td>{W}×{H}</td><td>({px:.0f}, {py:.0f})</td></tr>")
        B.append("</table></details>")
        B.append("</div>")
    B.append("</section></body></html>")
    out = os.path.join(V.WHALE_SRC, "compare.html")
    open(out, "w", encoding="utf-8").write("\n".join(B))
    print("written", out, f"{len(B)} chunks, progress {tot_drawn}/{tot_slots}")


if __name__ == "__main__":
    main()