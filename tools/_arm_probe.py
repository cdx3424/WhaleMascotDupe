# -*- coding: utf-8 -*-
import sys, math, numpy as np
sys.path.insert(0, 'tools')
import whale_rig as w

rd = w._Rd(open(r'work/anims_src/anim_bury_dupe_anim.bytes', 'rb').read())
rd.p = 4; rd.i(); rd.i(); rd.i(); na = rd.i(); an = []
for _ in range(na):
    nm = rd.s(); rd.i(); rd.f(); nf = rd.i(); fr = []
    for _ in range(nf):
        rd.f(); rd.f(); rd.f(); rd.f(); ne = rd.i(); es = []
        for _ in range(ne):
            sy = rd.i(); rd.i(); rd.i(); rd.i(); [rd.f() for _ in range(4)]
            m = [rd.f() for _ in range(6)]; rd.f(); es.append((sy, m))
        fr.append(es)
    an.append((nm, fr))
rd.i(); ns = rd.i(); st = {}
for _ in range(ns):
    h = rd.i(); st[h] = rd.s()
fr = an[0][1]

def pick(els, nm, side=None):
    l = [m for sy, m in els if st.get(sy) == nm]
    if side:
        l = sorted(l, key=lambda m: m[4])
        return l[0 if side == 'L' else 1] if len(l) > 1 else None
    return l[0] if l else None

t0 = w._m3(pick(fr[0], 'torso'))
print('t0', t0)
for ix in (0, 20, 30, 60, 70):
    els = fr[ix]
    t = w._m3(pick(els, 'torso'))
    print('ix', ix, 't', t.tolist(), 'det', np.linalg.det(t[:2, :2]))
    B = t @ np.linalg.inv(t0)
    print(' B', np.round(B, 2).tolist())