from PIL import Image
import os
for nm in ["进入运载管道.gif"]:
    p=os.path.join(r"D:\aiwork\queyang\AiMascotDupes\work\gemini_gifs",nm)
    im=Image.open(p); frames=[]; durs=[]
    try:
        while True:
            frames.append(im.convert("RGBA").copy()); durs.append(im.info.get("duration",100)); im.seek(im.tell()+1)
    except EOFError: pass
    print(nm,len(frames),frames[0].size,durs[:3],os.path.getsize(p))
    idxs=[int(i*(len(frames)-1)/11) for i in range(12)]
    cols=4; rows=3; fw,fh=frames[0].size
    sheet=Image.new("RGB",(fw*cols,fh*rows),(55,55,65))
    for k,i in enumerate(idxs):
        bg=Image.new("RGBA",(fw,fh),(55,55,65,255)); bg.alpha_composite(frames[i])
        sheet.paste(bg.convert("RGB"),((k%cols)*fw,(k//cols)*fh))
    sheet.save(os.path.join(r"D:\aiwork\queyang\AiMascotDupes\work\gemini_gifs","_tube_sheet.jpg"),quality=88)


