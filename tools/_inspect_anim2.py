import os
from kanimtool.parser import Parser
root=r"D:\aiwork\queyang\AiMascotDupes\work\anims_src"
p=Parser()
for fn, clips in [("anim_interacts_tube_launcher_anim.bytes",["working_pre","working_loop","working_pst","wax"]),("anim_loco_new_anim.bytes",["floor_floor_1_0_pre","floor_floor_1_0_loop","floor_floor_1_0_pst"])]:
    g=p.parse_anim(open(os.path.join(root,fn),"rb").read())
    for clip in clips:
        a=[x for x in g.animations if x.name==clip][0]
        print("===",fn,clip,len(a.frames))
        for i in [0,len(a.frames)//2,len(a.frames)-1]:
            fr=a.frames[i]
            els=[(g.strings.get(e.symbol), tuple(round(v,2) for v in e.transform)) for e in fr.elements]
            print(i,"bbox",tuple(round(v,2) for v in fr.bbox),"nel",len(els),"sample",els[:3])
