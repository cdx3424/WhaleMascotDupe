import os, statistics
from kanimtool.parser import Parser
g=Parser().parse_anim(open(r"D:\aiwork\queyang\AiMascotDupes\work\anims_src\anim_loco_new_anim.bytes","rb").read())
for clip in ["floor_floor_2_0","floor_floor_2_1","climb_down_2_-1","fall_hard_pst"]:
    a=[x for x in g.animations if x.name==clip][0]
    print("===",clip,len(a.frames))
    for i in [0,1,len(a.frames)//4,len(a.frames)//2,3*len(a.frames)//4,len(a.frames)-1]:
        fr=a.frames[i]
        d={}
        for e in fr.elements:
            nm=g.strings.get(e.symbol)
            if nm in ("pelvis","belt","torso","snapto_pivot","snapto_chest"):
                d.setdefault(nm,[]).append((round(e.transform[2],2),round(e.transform[5],2)))
        print(i,"bboxcx,cy",round(fr.bbox[0],2),round(fr.bbox[1],2),d)
