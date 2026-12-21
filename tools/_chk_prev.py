from PIL import Image
import numpy as np, os
base=r"D:\aiwork\queyang\AiMascotDupes\work\preview_current\ours\pending"
for nm in ["loco/loco_new__p3.webp","loco/loco_new__p4.webp","loco/loco_new__p5.webp","loco/loco_new__p8.webp","interacts/interacts_tube_launcher__p2.webp","loco/loco_new__p2.webp"]:
    p=os.path.join(base,nm.replace("/","__"))
    im=Image.open(p); fr=[]
    try:
        while True:
            fr.append(im.convert("RGBA").copy()); im.seek(im.tell()+1)
    except EOFError: pass
    print("==",nm,"frames",len(fr),"size",fr[0].size)
    for i in [0,len(fr)//2,len(fr)-1]:
        a=np.array(fr[i])[...,3]>8; ys,xs=np.where(a)
        if len(xs): print(i,"bbox",xs.min(),ys.min(),xs.max(),ys.max(),"center",round((xs.min()+xs.max())/2,1),round((ys.min()+ys.max())/2,1))
        else: print(i,"empty")
    # sheet 3 frames
    cols=3; fw,fh=fr[0].size; sheet=Image.new("RGB",(fw*cols,fh),(50,50,60))
    for k,i in enumerate([0,len(fr)//2,len(fr)-1]):
        bg=Image.new("RGBA",(fw,fh),(50,50,60,255)); bg.alpha_composite(fr[i]); sheet.paste(bg.convert("RGB"),(k*fw,0))
    sheet.save(os.path.join(r"D:\aiwork\queyang\AiMascotDupes\work\gemini_gifs","_chk_"+os.path.basename(nm).replace(".webp",".jpg")),quality=88)
