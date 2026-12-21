from PIL import Image
import numpy as np
k=1.55
for nm in ('aug_armL_canvas','aug_armR_canvas'):
    im=Image.open(f'work/art/{nm}.png').convert('RGBA'); a=np.array(im); al=a[...,3]>40; ys,xs=np.nonzero(al)
    pts=np.stack([xs,ys],1).astype(float); c=pts.mean(0); _,_,vt=np.linalg.svd(pts-c,full_matrices=False); u=vt[0]; v=vt[1]
    T=(np.outer(u,u)+np.outer(v,v)/k); t=c-T@c
    out=im.transform(im.size,Image.Transform.AFFINE,(T[0,0],T[0,1],t[0],T[1,0],T[1,1],t[1]),resample=Image.Resampling.BICUBIC,fillcolor=(0,0,0,0))
    oa=np.array(out); oa[oa[...,3]<12]=0; out=Image.fromarray(oa)
    out.save(f'work/art/{nm}_thick.png')
    al2=np.array(out)[...,3]>40; ys2,xs2=np.nonzero(al2); p2=np.stack([xs2,ys2],1).astype(float); pr=(p2-c)@vt.T
    print(nm,'old thick 30 len70 -> new bbox',out.getchannel('A').getbbox(),'len',round(pr[:,0].max()-pr[:,0].min(),1),'thick',round(pr[:,1].max()-pr[:,1].min(),1))
