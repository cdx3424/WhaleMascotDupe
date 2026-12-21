import os
from kanimtool.parser import Parser
root=r"D:\aiwork\queyang\AiMascotDupes\work\anims_src"
p=Parser()
g=p.parse_anim(open(os.path.join(root,"anim_loco_new_anim.bytes"),"rb").read())
for clip in ["floor_floor_1_0_loop","fall_pre","fall_loop","fall_pst","fall_hard_pst","floor_floor_2_0","floor_floor_2_-1","climb_down_2_-1","floor_floor_2_1","floor_floor_1_-2","floor_floor_1_-1","floor_floor_1_2","floor_floor_1_1","floor_floor_0_1","floor_floor_0_-1","floor_ladder_0_0","ladder_floor_0_0","ladder_ladder_0_1_pre","ladder_ladder_0_1_loop"]:
    a=[x for x in g.animations if x.name==clip][0]
    print("===",clip,len(a.frames))
    for i in [0,len(a.frames)//2,len(a.frames)-1]:
        fr=a.frames[i]
        els=[(g.strings.get(e.symbol), tuple(round(v,3) for v in e.transform)) for e in fr.elements]
        print(i,"bbox",tuple(round(v,2) for v in fr.bbox),"nel",len(els),"els[:4]",els[:4])
