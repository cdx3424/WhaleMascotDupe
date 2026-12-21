from PIL import Image, ImageDraw
import os
for nm,out in [("进入运载管道.gif","_tube_all30.jpg"),("翻越.gif","_jump_all30.jpg"),("下落落地.gif","_fall_all30.jpg")]:
    p=os.path.join(r"D:\aiwork\queyang\AiMascotDupes\work\gemini_gifs",nm)
    im=Image.open(p); frames=[]
    try:
        while True:
            frames.append(im.convert("RGBA").copy()); im.seek(im.tell()+1)
    except EOFError: pass
    cols=6; rows=5; tw=260; th=180
    sheet=Image.new("RGB",(cols*tw,rows*th),(50,50,60)); d=ImageDraw.Draw(sheet)
    for i,f in enumerate(frames[:30]):
        # crop central area then scale? keep full scaled 260x146
        ff=f.resize((int(640*tw/320), int(360*tw/320)), Image.LANCZOS)
        # crop height to th
        ff=ff.crop((0,max(0,(ff.height-th)//2),tw,min(ff.height,max(0,(ff.height-th)//2)+th)))
        bg=Image.new("RGBA",(tw,th),(55,55,65,255)); bg.alpha_composite(ff,(0,0))
        x=(i%cols)*tw; y=(i//cols)*th
        sheet.paste(bg.convert("RGB"),(x,y))
        d.text((x+4,y+2),str(i),fill=(255,255,0))
    sheet.save(os.path.join(r"D:\aiwork\queyang\AiMascotDupes\work\gemini_gifs",out),quality=88)
