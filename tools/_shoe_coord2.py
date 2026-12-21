from PIL import Image, ImageDraw
import numpy as np
def comps(mask,minpx=250):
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
    return sorted(out,key=lambda c:(c[1]+c[3]))
def shoes(f):
    a=np.array(f); r,g,b,al=a[...,0].astype(int),a[...,1].astype(int),a[...,2].astype(int),a[...,3]
    m=(al>128)&(b>r+15)&(b<150)&(r<80)&(g<90); m[:600]=False
    return [c for c in comps(m,400) if (c[4]-c[2])<120 and (c[3]-c[1])<120]
im=Image.open('work/preview_all/bury/bury_dupe.webp')
for ix in (0,6,10,13,14,16,20,30,40,50,56,58,60,64,70,80,90):
    im.seek(ix); f=im.convert('RGBA'); cs=shoes(f)
    print('f%02d'%ix, ' | '.join(f'bbox=({x0},{y0})-({x1},{y1}) c=({(x0+x1)/2:.0f},{(y0+y1)/2:.0f})' for n,x0,y0,x1,y1 in cs))
# 标注 f0/f30 全身带坐标网格
def full(f,title):
    bg=Image.new('RGBA',f.size,(60,60,60,255)); bg.alpha_composite(f); rgb=bg.convert('RGB'); d=ImageDraw.Draw(rgb)
    for x in range(0,736,50):
        d.line((x,0,x,954),fill=(0,170,90),width=1); d.text((x+2,2),str(x),fill=(255,255,0))
    for y in range(0,955,50):
        d.line((0,y,735,y),fill=(0,170,90),width=1); d.text((2,y+2),str(y),fill=(255,255,0))
    for n,x0,y0,x1,y1 in shoes(f):
        d.rectangle((x0,y0,x1,y1),outline=(255,50,50),width=2); d.text((x0,y0-14),f'鞋({x0},{y0})-({x1},{y1})',fill=(255,60,60))
    d.text((250,20),title,fill=(255,255,0)); return rgb
im.seek(0); a=full(im.convert('RGBA'),'OURS f0 站立'); im.seek(30); b=full(im.convert('RGBA'),'OURS f30 下跪')
S=Image.new('RGB',(735*2+10,954),(30,30,30)); S.paste(a,(0,0)); S.paste(b,(745,0)); S=S.resize((S.width//2,S.height//2)); S.save('work/art/whale_src/_shoe_coords_full.jpg',quality=90)


