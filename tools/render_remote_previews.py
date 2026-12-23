# -*- coding: utf-8 -*-
import os, io, json
from pathlib import Path
from PIL import Image
from kanimtool.parser import Parser
from kanimtool.builder import BuildRegistry, AnimationBuilder

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
MOD = os.path.join(ROOT, "mod", "WhaleMascotDupe", "anim", "assets")
MANIFEST = os.path.join(ROOT, "work", "gemini_gifs", "manifest.json")
PACK_MAP = os.path.join(ROOT, "work", "gemini_gifs", "pack_map.json")
OUT = os.path.join(ROOT, "work", "preview_current", "ours", "remote")
os.makedirs(OUT, exist_ok=True)

def main():
    man = json.load(open(MANIFEST, encoding="utf-8"))
    pack_map = json.load(open(PACK_MAP, encoding="utf-8"))
    p = Parser(); regs={}; gcache={}
    def load_pack(pack):
        if pack not in regs:
            d=os.path.join(MOD,pack)
            regs[pack]=BuildRegistry.from_files([(Path(d,f"{pack}_build.bytes"),Path(d,f"{pack}_0.png"))],parser=p)
            gcache[pack]=p.parse_anim(open(os.path.join(d,f"{pack}_anim.bytes"),"rb").read())
    kinds=[k for k in man if k.startswith("remote_")]
    frames_by={}
    for kind in kinds:
        cfg=man[kind]; pack=pack_map.get(kind,"skin_whale_extra6")
        load_pack(pack)
        clip=next(c for c in cfg["clips"] if c.endswith("_loop"))
        an=next(a for a in gcache[pack].animations if a.name==clip)
        builder=AnimationBuilder(regs[pack],an.frames,scale=1.0,margins=0,resampling=Image.Resampling.BICUBIC,measure_methods=("frame",))
        images=[builder.draw_frame(i) for i in range(len(an.frames))]
        frames_by[kind]=images
        buf=io.BytesIO(); images[0].save(buf,format="webp",save_all=True,append_images=images[1:],duration=100,loop=0,quality=82,method=4)
        open(os.path.join(OUT,kind+".webp"),"wb").write(buf.getvalue())
        print(kind,pack,clip,len(images),"frames",images[0].size)
    # contact sheet 10 rows x 3 cols on dark bg
    keys=[f"remote_{a}_{d}" for a in ("pickup","store") for d in ("fwd","diag_up","up","diag_dn","dn")]
    cw,ch=320,360
    sheet=Image.new("RGB",(cw*3,ch*10),(48,52,58))
    for r,k in enumerate(keys):
        imgs=frames_by[k]
        for c,fi in enumerate([0,12,17]):
            fr=imgs[fi].convert("RGBA")
            fr.thumbnail((cw,ch),Image.LANCZOS)
            bg=Image.new("RGBA",(cw,ch),(48,52,58,255))
            bg.alpha_composite(fr,((cw-fr.width)//2,(ch-fr.height)//2))
            sheet.paste(bg.convert("RGB"),(c*cw,r*ch))
    sheet.save(r"C:\Users\17563\AppData\Local\Temp\pk_sheets\remote_rendered_contact.jpg",quality=90)
    print("contact saved")
if __name__=="__main__": main()
