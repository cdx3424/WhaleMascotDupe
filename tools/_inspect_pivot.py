import os
from kanimtool.parser import Parser
for fn in ["anim_loco_new_anim.bytes","anim_interacts_tube_launcher_anim.bytes","anim_loco_tube_anim.bytes"]:
    g=Parser().parse_anim(open(os.path.join(r"D:\aiwork\queyang\AiMascotDupes\work\anims_src",fn),"rb").read())
    print("#####",fn,len(g.animations))
    for a in g.animations:
        pts=[]
        for fr in a.frames:
            p=None
            for e in fr.elements:
                if g.strings.get(e.symbol)=="snapto_pivot":
                    p=(round(e.transform[2],2),round(e.transform[5],2)); break
            pts.append(p)
        if pts and pts[0] is not None:
            xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
            print(f"{a.name:28s} f={len(a.frames):3d} piv0={pts[0]} end={pts[-1]} min=({min(xs)},{min(ys)}) max=({max(xs)},{max(ys)})")
        else:
            print(f"{a.name:28s} f={len(a.frames):3d} NO_PIVOT bbox0={tuple(round(v,1) for v in a.frames[0].bbox)} end={tuple(round(v,1) for v in a.frames[-1].bbox)}")
