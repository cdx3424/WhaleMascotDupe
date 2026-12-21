import sys; sys.path.insert(0,'tools'); from kanimtool.parser import Parser
import numpy as np, math
g=Parser().parse_anim(open('work/anims_src/anim_bury_dupe_anim.bytes','rb').read()); an=g.animations[0]
def legs(ix): return [e.transform for e in an.frames[ix].elements if g.strings.get(e.symbol)=='leg']
for ix in (13,14,15,16,17,20,30,50,56,57,58,59,60):
    ls=legs(ix); print(ix, [[round(v,2) for v in t] for t in ls])
