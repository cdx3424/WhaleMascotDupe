from kanimtool.parser import Parser
p=r"D:\aiwork\queyang\AiMascotDupes\work\kanim\skin_whale_extra3\skin_whale_extra3_anim.bytes"
g=Parser().parse_anim(open(p,"rb").read())
print("clips",len(g.animations))
for nm in ["floor_floor_2_0","floor_floor_2_1","climb_down_2_-1","fall_pre","fall_loop","fall_pst","fall_hard_pst","floor_ladder_0_1","ladder_ladder_2_0","working_pre","working_loop","working_pst","wax"]:
    a=[x for x in g.animations if x.name==nm][0]
    e0=a.frames[0].elements[0]; e1=a.frames[-1].elements[0]
    print(nm,"f",len(a.frames),"rate",a.frame_rate,"bbox0",tuple(round(v,1) for v in a.frames[0].bbox),"bboxN",tuple(round(v,1) for v in a.frames[-1].bbox),"tx0",round(e0.transform[2],1),"txN",round(e1.transform[2],1))
print("missing clips from loco_new:")
o=Parser().parse_anim(open(r"D:\aiwork\queyang\AiMascotDupes\work\anims_src\anim_loco_new_anim.bytes","rb").read())
ours={a.name for a in g.animations}
missing=[a.name for a in o.animations if a.name not in ours]
print(missing)
