import sys; sys.path.insert(0,'tools')
from kanimtool.parser import Parser
p=Parser(); d=open('work/anims_src/anim_bury_dupe_anim.bytes','rb').read(); g=p.parse_anim(d); an=g.animations[0]
for ix in (0,20,30):
    print('raw bury f',ix)
    for e in an.frames[ix].elements:
        nm=g.strings.get(e.symbol)
        if nm=='leg': print('  leg',e.frame_index if hasattr(e,'frame_index') else '?','transform',[round(x,2) for x in e.transform])
# patched
sys.path.insert(0,'tools'); from whale_rig import apply_rig
pd,st=apply_rig(d,turned=True); g2=Parser().parse_anim(pd); an2=g2.animations[0]
for ix in (0,20,30):
    print('patched f',ix)
    for e in an2.frames[ix].elements:
        nm=g2.strings.get(e.symbol)
        if nm in ('leg_901','legR_901','torso','pelvis'): print('  ',nm,'fr',getattr(e,'frame_index',getattr(e,'frame',None)),'tf',[round(x,2) for x in e.transform])
