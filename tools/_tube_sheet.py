from PIL import Image, ImageDraw
import os
for name in ["p1","p2","p3"]:
    p=rf"D:\aiwork\queyang\AiMascotDupes\work\preview_orig\interacts\interacts_tube_launcher__{name}.webp"
    im=Image.open(p)
    frames=[]
    try:
        while True:
            frames.append(im.convert("RGBA").copy())
            im.seek(im.tell()+1)
    except EOFError: pass
    print(name,len(frames),frames[0].size)
    idxs=[int(i*(len(frames)-1)/5) for i in range(6)]
    sheet=Image.new("RGB",(frame_w:=frames[0].width*3, frame_h:=frames[0].height*2),(40,40,50))
    for k,i in enumerate(idxs):
        f=frames[i]
        bg=Image.new("RGBA",f.size,(60,60,70,255)); bg.alpha_composite(f)
        sheet.paste(bg.convert("RGB"),((k%3)*frames[0].width,(k//3)*frames[0].height))
    sheet.save(rf"D:\aiwork\queyang\AiMascotDupes\work\gemini_gifs\_tube_orig_{name}_sheet.jpg",quality=90)
