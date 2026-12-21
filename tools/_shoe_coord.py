from PIL import Image, ImageDraw
import numpy as np
def load(src,ix):
    im=Image.open(src); im.seek(ix); return im.convert('RGBA')
def comps(mask,minpx=80):
    H,W=mask.shape; seen=np.zeros_like(mask,bool); out=[]
    ys,xs=np.nonzero(mask)
    for y,x in zip(ys,xs):
        if seen[y,x]: continue
        st=[(y,x)]; seen[y,x]=1; pts=[]
        while st:
            cy,cx=st.pop(); pts.append((cy,cx))
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    ny,nx=cy+dy,cx+dx
                    if 0<=ny<H and 0<=nx<W and not seen[ny,nx] and mask[ny,nx]:
                        seen[ny,nx]=1; st.append((ny,nx))
        if len(pts)>=minpx:
            a=np.array(pts); out.append((len(pts),int(a[:,1].min()),int(a[:,0].min()),int(a[:,1].max()+1),int(a[:,0].max()+1)))
    return sorted(out,reverse=True)
def analyze(src,ix,label):
    f=load(src,ix); a=np.array(f); r,g,b,al=a[...,0].astype(int),a[...,1].astype(int),a[...,2].astype(int),a[...,3]
    # 深蓝鞋：偏蓝、暗、且不透明白
    m=(al>128)&(b>r+15)&(b<150)&(r<80)&(g<90)
    m[:650]=False
    cs=comps(m,60)
    print('==',label,'f',ix,'size',f.size)
    for c in cs[:8]:
        n,x0,y0,x1,y1=c; print(f'  px={n:5d} bbox=({x0},{y0})-({x1},{y1}) w={x1-x0} h={y1-y0} center=({(x0+x1)/2:.0f},{(y0+y1)/2:.0f})')
    return f,cs
ours,co=analyze('work/preview_all/bury/bury_dupe.webp',30,'ours')
van,cv=analyze('work/preview_vanilla/bury/bury_dupe.webp',30,'vanilla')
def annot(f,cs,title,crop=(100,560,735,954)):
    im=f.convert('RGBA'); bg=Image.new('RGBA',im.size,(60,60,60,255)); bg.alpha_composite(im); rgb=bg.convert('RGB'); d=ImageDraw.Draw(rgb)
    for x in range(0,736,50):
        d.line((x,0,x,954),fill=(0,160,90),width=1); d.text((x+2,2),str(x),fill=(255,255,0))
    for y in range(0,955,50):
        d.line((0,y,735,y),fill=(0,160,90),width=1); d.text((2,y+2),str(y),fill=(255,255,0))
    for n,x0,y0,x1,y1 in cs[:4]:
        d.rectangle((x0,y0,x1,y1),outline=(255,60,60),width=2)
        d.text((x0,max(2,y0-14)),f'({x0},{y0})-({x1},{y1})',fill=(255,80,80))
    c=rgb.crop(crop).resize((int((crop[2]-crop[0])*1.5),int((crop[3]-crop[1])*1.5)))
    d2=ImageDraw.Draw(c); d2.text((6,6),title,fill=(255,255,0)); return c
A=annot(ours,co,'OURS f30'); B=annot(van,cv,'VANILLA f30')
S=Image.new('RGB',(A.width+B.width+10,A.height),(30,30,30)); S.paste(A,(0,0)); S.paste(B,(A.width+10,0)); S.save('work/art/whale_src/_shoe_coord_cmp.jpg',quality=90)
