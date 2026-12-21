# -*- coding: utf-8 -*-
"""原版上臂/前臂衔接统计（改进配对：前臂原点在上臂贴图局部矩形内的距离最小者）。"""
import os, sys, math, glob
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from kanimtool.parser import Parser
p = Parser()
gb = p.parse_build(open(os.path.join(ROOT, "reference", "body_comp_default_build.bytes"), "rb").read())
fb = {gb.strings.get(s.hash): s for s in gb.symbols}

def rect_of(nm, fr):
    s = fb[nm]; f = s.frames[min(fr, len(s.frames) - 1)]
    bx, by, bw, bh = f.bounds
    return (bx - bw / 2.0, by - bh / 2.0, bx + bw / 2.0, by + bh / 2.0)

def xf(T, x, y):
    a, b, tx, c, d, ty = T
    return (a * x + b * y + tx, c * x + d * y + ty)

def inv(T, X, Y):
    a, b, tx, c, d, ty = T
    det = a * d - b * c
    X -= tx; Y -= ty
    return ((d * X - b * Y) / det, (-c * X + a * Y) / det)

def clip_poly(subject, clip):
    def inside(q, a, b):
        return (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]) >= 0
    def inter(q, r, a, b):
        x1, y1 = q; x2, y2 = r; x3, y3 = a; x4, y4 = b
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-12: return r
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    out = subject; n = len(clip)
    for i in range(n):
        a, b = clip[i], clip[(i + 1) % n]
        inp, out = out, []
        if not inp: break
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b): out.append(inter(s, e, a, b))
                out.append(e)
            elif inside(s, a, b):
                out.append(inter(s, e, a, b))
            s = e
    return out

def area(poly):
    if len(poly) < 3: return 0.0
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2.0

def ccw(P):
    a = sum(P[i][0] * P[(i + 1) % 4][1] - P[(i + 1) % 4][0] * P[i][1] for i in range(4))
    return P if a > 0 else P[::-1]

UP = ("arm_upper", "arm_sleeve")
ovs = []; outs = []; adiffs = []; us = []; vs = []
out_examples = []
nframes = 0; npaired = 0; nnear = 0
for fn in sorted(glob.glob(os.path.join(ROOT, "work", "anims_src", "*.bytes"))):
    try:
        g = p.parse_anim(open(fn, "rb").read())
    except Exception:
        continue
    for an in g.animations:
        for fr in an.frames:
            nframes += 1
            los = [(g.strings.get(e.symbol), e) for e in fr.elements if g.strings.get(e.symbol) == "arm_lower"]
            ups = [(g.strings.get(e.symbol), e) for e in fr.elements if g.strings.get(e.symbol) in UP]
            if not los or not ups: continue
            for lnm, le in los:
                best = None
                for unm, ue in ups:
                    r = rect_of(unm, ue.frame)
                    ux, uy = inv(ue.transform, le.transform[2], le.transform[5])
                    nc = min(max(ux, r[0]), r[2]); ncy = min(max(uy, r[1]), r[3])
                    dist = math.hypot(ux - nc, uy - ncy)
                    if best is None or dist < best[0]:
                        best = (dist, unm, ue, ux, uy, r)
                dist, unm, ue, ux, uy, r = best
                npaired += 1
                outs.append(dist)
                if dist <= 3.0:
                    nnear += 1
                    us.append((ux - r[0]) / (r[2] - r[0])); vs.append((uy - r[1]) / (r[3] - r[1]))
                    lr = rect_of(lnm, le.frame)
                    up_poly = [xf(ue.transform, x, y) for x, y in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))]
                    lo_poly = [xf(le.transform, x, y) for x, y in ((lr[0], lr[1]), (lr[2], lr[1]), (lr[2], lr[3]), (lr[0], lr[3]))]
                    ov = area(clip_poly(ccw(lo_poly), ccw(up_poly)))
                    ovs.append(ov / area(lo_poly))
                    au = math.degrees(math.atan2(ue.transform[3], ue.transform[0]))
                    al = math.degrees(math.atan2(le.transform[3], le.transform[0]))
                    adiffs.append((al - au + 180) % 360 - 180)
                elif len(out_examples) < 12:
                    out_examples.append((os.path.basename(fn), str(an.name), round(dist, 1)))

def pct(L, q):
    L = sorted(L); return L[min(len(L) - 1, int(q * len(L)))]

print(f"帧总数={nframes}  arm_lower 出现次数={npaired}  其中肘点在上臂贴图内(±3单位)={nnear}  比例={nnear / max(npaired,1):.3f}")
print(f"肘点落在上臂贴图外距离: p50={pct(outs,0.5):.2f} p90={pct(outs,0.9):.2f} p99={pct(outs,0.99):.2f} max={max(outs):.2f} (单位, 1单位=2模板px)")
print("越界示例:", out_examples)
print(f"前臂贴图矩形在上臂贴图矩形内的重叠面积占比: min={min(ovs):.2f} p05={pct(ovs,0.05):.2f} p25={pct(ovs,0.25):.2f} med={pct(ovs,0.5):.2f} p75={pct(ovs,0.75):.2f} max={max(ovs):.2f}")
print(f"重叠占比=0 的帧数: {sum(1 for x in ovs if x < 0.01)} / {len(ovs)}；<0.1 的帧数: {sum(1 for x in ovs if x < 0.1)}")
print(f"肘点在上臂局部归一化 u: p05={pct(us,0.05):.2f} med={pct(us,0.5):.2f} p95={pct(us,0.95):.2f}   v: p05={pct(vs,0.05):.2f} med={pct(vs,0.5):.2f} p95={pct(vs,0.95):.2f} (0=靠肩端, 1=肘端)")
print(f"前臂相对上臂的角度差: min={min(adiffs):.0f} p05={pct(adiffs,0.05):.0f} med={pct(adiffs,0.5):.0f} p95={pct(adiffs,0.95):.0f} max={max(adiffs):.0f}")