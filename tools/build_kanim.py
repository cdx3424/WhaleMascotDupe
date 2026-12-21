# -*- coding: utf-8 -*-
"""生成一个最简单的自定义 kanim（单符号、N 帧）：
   <name>_build.bytes / <name>_anim.bytes(空) / <name>.png

用法示例:
  python build_kanim.py --sprite work/art/whale_head_a.png --name whale_hair --symbol hair_901 \
      --display-width 250 --cx -15 --cy 10 --atlas 512 --frames 3 --outdir mod/AiMascotDupes/anim/assets/whale_hair
"""
import argparse, os, struct
from PIL import Image

MASK = 0xFFFF_FFFF

def sdbm_lower(s: str) -> int:
    h = 0
    for ch in s.lower():
        h = (ord(ch) + (h << 6) + (h << 16) - h) & MASK
    return (h ^ 0x8000_0000) - 0x8000_0000

def kstr(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<i", len(b)) + b

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sprite", required=True, help="透明底 PNG 素材")
    ap.add_argument("--name", required=True, help="kanim 名（也是输出文件名前缀）")
    ap.add_argument("--symbol", required=True, help="符号名，如 hair_901")
    ap.add_argument("--display-width", type=float, default=250.0, help="游戏内显示宽度（bounds 的宽）")
    ap.add_argument("--cx", type=float, default=-15.0, help="bounds 中心 x（相对挂点；右为正）")
    ap.add_argument("--cy", type=float, default=10.0, help="bounds 中心 y（相对挂点；上为正）")
    ap.add_argument("--atlas", type=int, default=512, help="图集边长（2 的幂）")
    ap.add_argument("--frames", type=int, default=3, help="序列帧数（复制人发型槽固定 3，超出的引用会沿用最后一帧）")
    ap.add_argument("--trim", action="store_true", default=True)
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args()

    os.makedirs(a.outdir, exist_ok=True)
    im = Image.open(a.sprite).convert("RGBA")
    bbox = im.getchannel("A").getbbox()          # 去掉透明边框
    im = im.crop(bbox)
    tw, th = im.size

    # 贴图分辨率 = 显示尺寸的一半（原版 hair_swap 就是 2 倍放大显示：uv 矩形 80px → bounds 宽 159）
    aw = max(1, int(round(a.display_width / 2.0)))
    ah = max(1, int(round(aw * th / tw)))
    disp_h = a.display_width * th / tw
    im = im.resize((aw, ah), Image.LANCZOS)

    W = a.atlas
    if aw > W or ah > W:
        raise SystemExit(f"sprite {aw}x{ah} 超出图集 {W}")
    atlas = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ox, oy = (W - aw) // 2, (W - ah) // 2
    atlas.paste(im, (ox, oy))
    atlas.save(os.path.join(a.outdir, a.name + ".png"))

    pad = 1  # 留 1px 透明边，避免相邻采样串色
    u1, v1, u2, v2 = (ox - pad) / W, (oy - pad) / W, (ox + aw + pad) / W, (oy + ah + pad) / W
    # 注意：uvbox 比贴图矩形略大 1px 的话会把空白也采进去，这里只用精确矩形
    u1, v1, u2, v2 = ox / W, oy / W, (ox + aw) / W, (oy + ah) / W
    bounds = (float(a.cx), float(a.cy), round(a.display_width, 1), round(disp_h, 1))

    h = sdbm_lower(a.symbol)
    total = a.frames
    out = bytearray()
    out += b"BILD" + struct.pack("<iii", 10, 1, total) + kstr(a.name)
    out += struct.pack("<iiiii", h, h, 0, 0, a.frames)
    for seq in range(a.frames):
        out += struct.pack("<iii", seq, 1, 0)          # seq_idx, duration, build_image_idx
        out += struct.pack("<4f", *bounds)
        out += struct.pack("<4f", u1, v1, u2, v2)
    out += struct.pack("<i", 1) + struct.pack("<i", h) + kstr(a.symbol)   # hash -> name 表
    with open(os.path.join(a.outdir, a.name + "_build.bytes"), "wb") as f:
        f.write(out)
    with open(os.path.join(a.outdir, a.name + "_anim.bytes"), "wb") as f:
        f.write(struct.pack("<4si5i", b"ANIM", 5, 0, 0, 0, 0, 0))

    print(f"[ok] {a.name}: symbol={a.symbol} hash={h} atlas={W}x{W} sprite={aw}x{ah}@{ox},{oy} "
          f"display={bounds} uvbox=({u1:.4f},{v1:.4f},{u2:.4f},{v2:.4f}) build={len(out)}B")

if __name__ == "__main__":
    main()