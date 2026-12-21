from PIL import Image, ImageOps
import numpy as np
src=Image.open(r'C:\Users\17563\Pictures\21.png').convert('RGBA'); a=np.array(src); a[a[...,3]<12]=0; src=Image.fromarray(a)
s=1.08; big=src.resize((int(round(480*s)),int(round(544*s))),Image.LANCZOS)
al=np.array(src)[...,3]>40; ys,xs=np.nonzero(al); top=ys.min(); sel=ys<top+12; ax0=float(xs[sel].mean()); ay0=float(top)
bigR=ImageOps.mirror(big); axR=big.width-ax0*s
print('21 top anchor',ax0,ay0,'scaled',ax0*s,ay0*s,axR)
for name,img,ax,anchor in (('p21_kneeL_canvas.png',big,ax0*s,(300,520)),('p21_kneeR_canvas.png',bigR,axR,(430,525))):
    can=Image.new('RGBA',(704,832),(0,0,0,0)); can.alpha_composite(img,(int(round(anchor[0]-ax)),int(round(anchor[1]-ay0*s))))
    print(name,can.getchannel('A').getbbox()); can.save('work/art/'+name)
