# -*- coding: utf-8 -*-
import os, sys, math, glob
from collections import defaultdict
ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from kanimtool.parser import Parser
p = Parser()
gb = p.parse_build(open(os.path.join(ROOT, "reference", "body_comp_default_build.bytes"), "rb").read())
fb = {gb.strings.get(s.hash): s for s in gb.symbols}
def rect_of(nm, fr):
    s = fb[nm]; f = s.frames[min(fr, len(s.frames)-1)]
    bx, by, bw, bh = f.bounds
    return (bx-bw/2.0, by-bh/2.0, bx+bw/2.0, by+bh/2.0)
def inv(T, X, Y):
    a,b,tx,c,d,ty = T
    det = a*d-b*c; X -= tx; Y -= ty
    return ((d*X-b*Y)/det, (-c*X+a*Y)/det)
UP = ("arm_upper","arm_sleeve")
d = defaultdict(list)
for fn in sorted(glob.glob(os.path.join(ROOT, "work", "anims_src", "*.bytes"))):
    try: g = p.parse_anim(open(fn,"rb").read())
    except Exception: continue
    for an in g.animations:
        for fr in an.frames:
            los = [e for e in fr.elements if g.strings.get(e.symbol)=="arm_lower"]
            ups = [e for e in fr.elements if g.strings.get(e.symbol) in UP]
            if not ups: continue
            for le in los:
                best=None
                for ue in ups:
                    r = rect_of(g.strings.get(ue.symbol), ue.frame)
                    ux,uy = inv(ue.transform, le.transform[2], le.transform[5])
                    nc=min(max(ux,r[0]),r[2]); ncy=min(max(uy,r[1]),r[3])
                    dist=math.hypot(ux-nc,uy-ncy)
                    if best is None or dist<best[0]: best=(dist,ue,ux,uy,r)
                dist,ue,ux,uy,r = best
                if dist<=3.0 and g.strings.get(ue.symbol)=="arm_upper":
                    d[ue.frame].append((ux,uy))
for k in sorted(d):
    L=d[k]; us=sorted(x[0] for x in L); vs=sorted(x[1] for x in L)
    print(f"arm_upper fr{k}: n={len(L):6d} elbow local x med={us[len(us)//2]:6.1f} [{us[0]:6.1f},{us[-1]:6.1f}]  y med={vs[len(vs)//2]:6.1f} [{vs[0]:6.1f},{vs[-1]:6.1f}]  rect={rect_of('arm_upper',k)}")
for k in range(len(fb["arm_lower"].frames)):
    print("arm_lower", k, tuple(round(v,1) for v in rect_of("arm_lower",k)))