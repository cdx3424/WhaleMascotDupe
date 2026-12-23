# -*- coding: utf-8 -*-
"""从当前已部署的鲸鱼皮肤包渲染远程建造多方向与收获的循环预览。"""
import os, io, json
from pathlib import Path
from PIL import Image
from kanimtool.parser import Parser
from kanimtool.builder import BuildRegistry, AnimationBuilder

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
MOD = os.path.join(ROOT, "mod", "WhaleMascotDupe", "anim", "assets")
MANIFEST = os.path.join(ROOT, "work", "gemini_gifs", "manifest.json")
PACK_MAP = os.path.join(ROOT, "work", "gemini_gifs", "pack_map.json")
OUT = os.path.join(ROOT, "work", "preview_current", "ours", "build")
os.makedirs(OUT, exist_ok=True)

KINDS = ["build_fwd", "build_up", "build_dn", "harvest"]


def main():
    man = json.load(open(MANIFEST, encoding="utf-8"))
    pack_map = json.load(open(PACK_MAP, encoding="utf-8"))
    p = Parser()
    regs = {}
    gcache = {}

    def load_pack(pack):
        if pack not in regs:
            d = os.path.join(MOD, pack)
            regs[pack] = BuildRegistry.from_files([
                (Path(d, "%s_build.bytes" % pack), Path(d, "%s_0.png" % pack))
            ], parser=p)
            gcache[pack] = p.parse_anim(open(os.path.join(d, "%s_anim.bytes" % pack), "rb").read())

    for kind in KINDS:
        cfg = man[kind]
        pack = cfg.get("preview_pack") or pack_map.get(kind, "skin_whale_" + kind)
        if not os.path.isdir(os.path.join(MOD, pack)) and os.path.isdir(os.path.join(MOD, "skin_whale_base")):
            pack = "skin_whale_base"
        load_pack(pack)
        clip = next(c for c in cfg["clips"] if c.endswith("_loop"))
        an = next(a for a in gcache[pack].animations if a.name == clip)
        frames = an.frames
        builder = AnimationBuilder(regs[pack], frames, scale=1.0, margins=0,
                                   resampling=Image.Resampling.BICUBIC, measure_methods=("frame",))
        images = [builder.draw_frame(i) for i in range(len(frames))]
        save = images if len(images) > 1 else [images[0], images[0]]
        buf = io.BytesIO()
        save[0].save(buf, format="webp", save_all=True, append_images=save[1:],
                     duration=100, loop=0, quality=82, method=4)
        blob = buf.getvalue()
        out_path = os.path.join(OUT, kind + ".webp")
        open(out_path, "wb").write(blob)
        print(kind, pack, clip, len(images), "frames", len(blob), "bytes", images[0].size)


if __name__ == "__main__":
    main()