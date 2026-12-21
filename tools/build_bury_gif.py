# -*- coding: utf-8 -*-
r"""把完整 GIF 做成单独的 kanim build + anim（不再拆件绑骨架）。
用法: python build_bury_gif.py [--action bury|climb]
  bury  <- C:\Users\17563\Pictures\1.gif  只含 working_pre 一个 clip
  climb <- C:\Users\17563\Pictures\2.gif  保留原 anim_climb_slow_anim 的全部 clip（up/dn 的 pre/loop/pst）
自动识别“浅色棋盘格/白灰渐变”假透明底，从画面边缘泛洪抠成真透明；深色背景原样保留。
输出: work/kanim/<out>/{<name>_build.bytes, <name>_0.png, anim_*.bytes}
"""
import os, struct, argparse, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kanimtool.parser import Parser

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
PIC = r"C:\Users\17563\Pictures"
ATLAS = 4096
TW, TH = 640, 360
BW, BH = 1280.0, 720.0   # 与游戏一致：1 贴图像素 => 2 个 KAnim 单位（640x360 贴图对应 1280x720）
SCALE = 0.595            # 全体贴图缩到原来的 59.5%（原 0.70 的 85%）
FLOOR_Y = 16.0           # 地板线位置（向上为正的局部坐标，按当前游戏里“地板在眉毛处”反推）
SRC_DIR = os.path.join(ROOT, "work", "anims_src")
FLOOR_FIX_PATH = os.path.join(ROOT, "work", "gemini_gifs", "floor_fix.json")


def load_floor_fix():
    """按动作 kind 存的世界坐标 y 修正（加到动画平移 by 上，正值=向下），用于把脚底/基准对齐原版。"""
    try:
        with open(FLOOR_FIX_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
FALLBACK_TO_IDLE = False   # 其它动作暂还原为原版（不再兜底映射到待机）
RESERVED = {
    "working_pre",
    "floor_floor_1_0_pre", "floor_floor_1_0_loop", "floor_floor_1_0_pst",
    "ladder_ladder_0_1_pre", "ladder_ladder_0_1_loop", "ladder_ladder_0_1_pst",
    "ladder_ladder_0_-1_pre", "ladder_ladder_0_-1_loop", "ladder_ladder_0_-1_pst",
    "idle_default", "idle_pst", "idle_emote",
}

CFG = {
    "bury": dict(gif="1.gif", sym="burygif_901", out="bury_gif", name="bury_gif",
                 src_anim="anim_bury_dupe_anim.bytes",
                 clip_mode="single", clip_name="working_pre"),
    "climb": dict(gif="2.gif", sym="climbgif_901", out="climb_gif", name="climb_gif",
                  src_anim="anim_climb_slow_anim.bytes",
                  clips=[("ladder_ladder_0_1_pre", 1, False),
                         ("ladder_ladder_0_1_loop", 30, False),
                         ("ladder_ladder_0_1_pst", 1, False),
                         ("ladder_ladder_0_-1_pre", 1, True),
                         ("ladder_ladder_0_-1_loop", 30, True),
                         ("ladder_ladder_0_-1_pst", 1, True)]),
    "idle": dict(gif="3.gif", sym="idlegif_901", out="idle_gif", name="idle_gif",
                 src_anim="anim_idles_default_anim.bytes",
                 clips=[("idle_default", 30, False),
                        ("idle_pst", 1, False),
                        ("idle_emote", 30, False)]),
    "walk": dict(gif="4.gif", sym="walkgif_901", out="walk_gif", name="walk_gif",
                 src_anim="anim_loco_new_anim.bytes",
                 clips=[("floor_floor_1_0_pre", 1, False),
                        ("floor_floor_1_0_loop", 30, False),
                        ("floor_floor_1_0_pst", 1, False)]),
    # 5.gif 含三段：0-11 跳上滑竿、12-21 上爬、22-29 下滑；分别映射到滑竿相关 clip
    "pole": dict(gif="5.gif", sym="polegif_901", out="pole_gif", name="pole_gif",
                 src_anim="anim_loco_firepole_anim.bytes",
                 clip_mode="pole"),
}

FLOOR_POLE_CLIPS = [
    "floor_pole_0_0", "floor_pole_0_1", "floor_pole_0_-1",
    "floor_pole_1_0", "floor_pole_1_1", "floor_pole_1_-1",
    "floor_pole_2_0", "floor_pole_2_1", "floor_pole_2_-1",
]


def sdbm_lower(s: str) -> int:
    MASK = 0xFFFF_FFFF
    h = 0
    for ch in s.lower():
        h = (ord(ch) + (h << 6) + (h << 16) - h) & MASK
    return (h ^ 0x8000_0000) - 0x8000_0000


def kstr(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<i", len(b)) + b


def cut_fake_bg(rgb):
    """浅色棋盘格/白灰渐变假透明底：从画面边缘泛洪抠成真透明；深色背景原样保留。"""
    a = rgb.astype(int)
    mn = a.min(2); mx = a.max(2)
    cand = ((mn >= 200) & ((mx - mn) <= 35)).astype(np.uint8) * 255
    border = np.concatenate([cand[0], cand[-1], cand[:, 0], cand[:, -1]])
    if (border == 255).mean() < 0.5:
        return rgb, np.full(rgb.shape[:2], 255, np.uint8)
    # 先对候选浅色区做腐蚀(2px)，切断棋盘格通往白色花边/围裙的细窄缝隙，
    # 再从边缘泛洪，最后在候选区内膨胀回 2px，避免白色衣物被误判为背景。
    m = Image.fromarray(cand, "L").filter(ImageFilter.MinFilter(5))
    H, W = cand.shape
    for x in range(0, W, 4):
        for y in (0, H - 1):
            if m.getpixel((x, y)) == 255:
                ImageDraw.floodfill(m, (x, y), 128)
    for y in range(0, H, 4):
        for x in (0, W - 1):
            if m.getpixel((x, y)) == 255:
                ImageDraw.floodfill(m, (x, y), 128)
    bg = np.array(m) == 128
    bg = (np.array(Image.fromarray((bg * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(5))) > 0) & (cand > 0)
    out = rgb.copy()
    out[bg] = 0
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    # 清掉角色主体范围外的零星背景残点（画布 640x360，角色始终居中）
    alpha[:, :100] = 0; alpha[:, 540:] = 0; alpha[:8, :] = 0; alpha[352:, :] = 0
    return out, alpha


def build_frames(gif_path):
    im = Image.open(gif_path)
    frames = []
    cut = 0
    for i in range(im.n_frames):
        im.seek(i)
        f = im.convert("RGBA")
        if f.size != (TW, TH):
            f = f.resize((TW, TH), Image.LANCZOS)
        rgb, alpha = cut_fake_bg(np.array(f)[..., :3])
        if (alpha == 0).any():
            cut += 1
            f = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
        frames.append(f)
    if cut:
        print(f"[gif] 假透明底 -> 真透明: {cut}/{len(frames)} 帧")
    return frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--action", choices=sorted(CFG), default="bury")
    a = ap.parse_args()
    c = CFG[a.action]
    outdir = os.path.join(ROOT, "work", "kanim", c["out"])
    os.makedirs(outdir, exist_ok=True)
    frames = build_frames(os.path.join(PIC, c["gif"]))
    if a.action == "walk":
        # 游戏里向右(FlipX=false)播原向；源 GIF 朝向相反，整帧水平镜像
        frames = [f.transpose(Image.FLIP_LEFT_RIGHT) for f in frames]
    n = len(frames)
    SW, SH = BW * SCALE, BH * SCALE
    # 自动找所有帧里最低的脚底像素，把脚底对齐到 FLOOR_Y（同一地板线）
    bottoms = []
    for f in frames:
        al = np.array(f)[..., 3]
        ys = np.where(al > 8)[0]
        if len(ys): bottoms.append(int(ys.max()))
    foot_py = max(bottoms) if bottoms else 341
    # 梯子/滑竿待机：从 5.gif 的“跳上滑竿”段抽第 6 帧，对齐主待机的脚底与水平中心
    main_n = n
    if a.action == "idle":
        im5 = Image.open(os.path.join(PIC, "5.gif"))
        im5.seek(6)
        rgb5, al5 = cut_fake_bg(np.array(im5.convert("RGB")))
        f5 = Image.fromarray(np.dstack([rgb5, al5]), "RGBA")
        ys5, xs5 = np.where(al5 > 8)
        ma = np.zeros((TH, TW), bool)
        for f in frames:
            ma |= np.array(f)[..., 3] > 8
        _, xm = np.where(ma)
        dx = int(round((xm.min() + xm.max()) / 2.0 - (xs5.min() + xs5.max()) / 2.0))
        dy = foot_py - int(ys5.max())
        f5s = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
        f5s.paste(f5, (dx, dy))
        frames.append(f5s)
        n = len(frames)
        print(f"[idle] extra ladder/pole idle frame: 5.gif#6 dx={dx} dy={dy}")
    # up 为正表示整体上移；KAnim 的 y 轴向下，所以 transform 里要写负值
    up = FLOOR_Y + (foot_py - 180.0) * 2.0 * SCALE
    ty = -up
    print(f"[floor] {a.action}: foot_py={foot_py} up={up:.1f} ty={ty:.1f}")

    # 货架打包：640x360，6 列 x 5 行 = 3840x1800（4096 图集内）
    cols = 6
    rows = (n + cols - 1) // cols
    W = H = ATLAS
    assert cols * TW <= W and rows * TH <= H
    atlas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    uv = []
    for i, f in enumerate(frames):
        x = (i % cols) * TW
        y = (i // cols) * TH
        atlas.paste(f, (x, y))
        uv.append((x / W, y / W, (x + TW) / W, (y + TH) / H))
    atlas.save(os.path.join(outdir, c["name"] + "_0.png"))

    h_sym = sdbm_lower(c["sym"])
    out = bytearray()
    out += b"BILD" + struct.pack("<iii", 10, 1, n) + kstr(c["name"])
    out += struct.pack("<iiiii", h_sym, h_sym, 0, 0, n)
    for i in range(n):
        out += struct.pack("<iii", i, 1, 0)
        out += struct.pack("<4f", 0.0, 0.0, SW, SH)
        out += struct.pack("<4f", *uv[i])
    out += struct.pack("<i", 1)
    out += struct.pack("<i", h_sym) + kstr(c["sym"])
    open(os.path.join(outdir, c["name"] + "_build.bytes"), "wb").write(out)

    # ---- 写 anim ----
    src = open(os.path.join(ROOT, "work", "anims_src", c["src_anim"]), "rb").read()
    g = Parser().parse_anim(src)
    if a.action == "idle":
        clip_names = [
            ("idle_default", list(range(main_n))),
            ("idle_pst", [main_n - 1]),
            ("idle_emote", list(range(main_n))),
            ("ladder_idle", [main_n]), ("ladder_idle_pst", [main_n]),
            ("pole_idle", [main_n]), ("pole_idle_pst", [main_n]),
        ]
    elif c.get("clip_mode") == "single":
        clip_names = [(c["clip_name"], list(range(n)))]
    elif c.get("clip_mode") == "pole":
        jump = list(range(0, 12))
        up = list(range(12, 22))
        down = list(range(22, 30))
        clip_names = []
        for an in g.animations:
            nm = an.name
            if nm == "pole_pole_0_1_pre": idx = up[:1]
            elif nm == "pole_pole_0_1_loop": idx = up
            elif nm == "pole_pole_0_1_pst": idx = up[-1:]
            elif nm == "pole_pole_0_-1_pre": idx = down[:1]
            elif nm == "pole_pole_0_-1_loop": idx = down
            elif nm == "pole_pole_0_-1_pst": idx = down[-1:]
            elif nm.startswith("pole_floor_"): idx = jump[::-1]
            else: idx = jump
            clip_names.append(("whale_pole_" + nm, idx))
    else:
        target = c["clips"]
        clip_names = []
        for cname, m, rev in target:
            cnt = min(m, n)
            if cname.endswith("_pre"):
                idx = list(range(cnt))
            elif cname.endswith("_pst"):
                idx = list(range(n - cnt, n))
            else:
                idx = list(range(n))
            if rev:
                idx = idx[::-1]
            clip_names.append((cname, idx))

    # idle：除原本的待机 clip 外，把所有其它 dupe 动画 clip 名都映射到同一份 3.gif 待机帧（兜底）
    if a.action == "idle" and FALLBACK_TO_IDLE:
        seen = set(x[0] for x in clip_names)
        fallback = []
        for fn in sorted(os.listdir(SRC_DIR)):
            if not fn.endswith("_anim.bytes"): continue
            try:
                g2 = Parser().parse_anim(open(os.path.join(SRC_DIR, fn), "rb").read())
            except Exception:
                continue
            for an in g2.animations:
                nm = an.name
                if not nm or nm in seen or nm in RESERVED: continue
                fallback.append((nm, list(range(n))))
                seen.add(nm)
        clip_names += fallback
        print(f"[fallback] idle 额外映射其它动作 clip 数: {len(fallback)}")

    bbox = [0.0, ty, SW, SH]   # 帧包围盒格式: (中心x, 中心y, 宽, 高)
    aout = bytearray()
    aout += b"ANIM" + struct.pack("<iiii", 5, 3650, 92, len(clip_names))
    for cname, idxs in clip_names:
        # 10fps：对应 GIF 每帧 100ms
        aout += kstr(cname) + struct.pack("<if", 0, 10.0) + struct.pack("<i", len(idxs))
        for fi in idxs:
            aout += struct.pack("<4f", *bbox)
            aout += struct.pack("<i", 1)                      # ne
            aout += struct.pack("<iiii", h_sym, fi, 0, 0)     # sym, 序列帧号
            aout += struct.pack("<4f", 1.0, 1.0, 1.0, 1.0)     # alpha
            aout += struct.pack("<6f", 1.0, 0.0, 0.0, 1.0, 0.0, ty)  # mat: m00,m10,m02,m01,m11,m12
            aout += struct.pack("<f", 0.0)                     # u6
    aout += struct.pack("<i", 0)                           # u7
    aout += struct.pack("<i", 1)
    aout += struct.pack("<i", h_sym) + kstr(c["sym"])
    open(os.path.join(outdir, c["src_anim"]), "wb").write(aout)
    print(f"[ok] {a.action}: gif_frames={n} build={len(out)}B anim={len(aout)}B nclips={len(clip_names)} first={[(x,len(y)) for x,y in clip_names[:6]]} -> {outdir}")


if __name__ == "__main__":
    main()








