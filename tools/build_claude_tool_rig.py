# -*- coding: utf-8 -*-
"""用 Claude 配色工具图标给现有 Claude 侧身动作加上手持工具，补齐工具版方向 GIF。
Gemini 已有的向前/向上挖掘直接采用；其余方向用现有侧身动作做骨架 + 工具摆动。
输出到 gif_library/claude/05_工作与建造/。
"""
import os, sys, shutil, math
import numpy as np
from PIL import Image, ImageOps

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_claude_library import save_transparent_gif, TW, TH

LIB = os.path.join(ROOT, "gif_library", "claude", "05_工作与建造")
BAK = os.path.join(ROOT, "work", "claude_empty_hand_backup")
TOOLS = os.path.join(ROOT, "work", "claude_skin", "tools_src")
GEM = os.path.join(ROOT, "work", "claude_skin", "gemini_tools")
os.makedirs(BAK, exist_ok=True)
os.makedirs(GEM, exist_ok=True)


def load_gif(path):
    im = Image.open(path)
    frames = []
    for i in range(im.n_frames):
        im.seek(i)
        f = im.convert("RGBA")
        if f.size != (TW, TH):
            f = f.resize((TW, TH), Image.LANCZOS)
        frames.append(f)
    return frames, im.info.get("duration", 100)


def backup_once(name):
    p = os.path.join(LIB, name)
    b = os.path.join(BAK, name)
    if os.path.exists(p) and not os.path.exists(b):
        shutil.copy2(p, b)


def rotate_body(frame, deg, foot_y=316):
    """绕脚底中心轻微倾斜人物（正=逆时针后仰，负=顺时针前倾）。"""
    if abs(deg) < 1e-6:
        return frame
    a = np.array(frame)
    ys, xs = np.where(a[..., 3] > 40)
    if not len(xs):
        return frame
    cx = (xs.min() + xs.max()) / 2.0
    fy = ys.max()
    return frame.rotate(deg, resample=Image.BICUBIC, center=(cx, fy))


def put_tool(frame, sprite, tool_h, angle, hand_dx=0.18, hand_dy=0.62, pivot=(0.28, 0.8)):
    """把工具按握把 pivot 放到人物前手位置，并绕握把旋转。"""
    a = np.array(frame)
    ys, xs = np.where(a[..., 3] > 40)
    cx = (xs.min() + xs.max()) / 2.0
    w = xs.max() - xs.min()
    top = ys.min()
    h = ys.max() - ys.min() + 1
    hx = cx + hand_dx * w
    hy = top + hand_dy * h
    s = tool_h / float(sprite.height)
    sw = max(1, int(round(sprite.width * s)))
    sh = max(1, int(round(sprite.height * s)))
    t = sprite.resize((sw, sh), Image.LANCZOS)
    px, py = pivot[0] * sw, pivot[1] * sh
    # 先把握把 pivot 放到正方形画布中心，再绕画布中心旋转，最后把中心对到手上
    side = max(sw, sh) * 2 + 8
    c = side // 2
    pad = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    pad.alpha_composite(t, (int(round(c - px)), int(round(c - py))))
    r = pad.rotate(angle, resample=Image.BICUBIC, expand=True, center=(c, c))
    pcx, pcy = r.width / 2.0, r.height / 2.0
    out = frame.copy()
    out.alpha_composite(r, (int(round(hx - pcx)), int(round(hy - pcy))))
    return out


def smooth(t):
    return 0.5 - 0.5 * math.cos(math.pi * t)


def swing_cycle(n, lo, hi, wind=0.22, strike=0.42, hold=0.58):
    """返回每帧工具角度：lo->hi 蓄力，急落 strike，停留，再回收。"""
    out = []
    for i in range(n):
        t = i / float(n)
        if t < wind:
            v = lo + (hi - lo) * smooth(t / wind)
        elif t < strike:
            v = hi + (lo - hi) * smooth((t - wind) / (strike - wind))
        elif t < hold:
            v = lo
        else:
            v = lo + (hi - lo) * smooth((t - hold) / (1.0 - hold)) * 0.55
        out.append(v)
    return out


def build_gif(out_name, body_frames, sprite, tool_h, angle_fn, body_tilt=0.0,
              hand_dx=0.18, hand_dy=0.62, pivot=(0.28, 0.8), x_shift_fn=None, y_shift_fn=None):
    frames = []
    n = len(body_frames)
    for i, fr in enumerate(body_frames):
        b = rotate_body(fr, body_tilt)
        out = put_tool(b, sprite, tool_h, angle_fn(i, n), hand_dx, hand_dy, pivot)
        if x_shift_fn or y_shift_fn:
            dx = x_shift_fn(i, n) if x_shift_fn else 0.0
            dy = y_shift_fn(i, n) if y_shift_fn else 0.0
            g = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
            g.alpha_composite(out, (int(round(dx)), int(round(dy))))
            out = g
        frames.append(out)
    dst = os.path.join(LIB, out_name)
    save_transparent_gif(frames, dst, duration=100)
    print("wrote", out_name, len(frames), "frames")
    return frames


def main():
    sprites = {n: Image.open(os.path.join(TOOLS, n + ".png")).convert("RGBA")
               for n in ("pickaxe", "scythe", "builder", "terminal")}
    # 建造器让喷嘴朝右（角色面向右），避免朝向身体
    sprites["builder"] = ImageOps.mirror(sprites["builder"])

    # 1) Gemini 生成的挖掘向上/向前，直接采用（清理后的透明 GIF）
    gf = os.path.join(GEM, "dig_fwd_clean.gif")
    gu = os.path.join(GEM, "dig_up_clean.gif")
    if not os.path.exists(gu):
        raise FileNotFoundError(gu)
    backup_once("挖掘_向前.gif")
    shutil.copy2(gf if os.path.exists(gf) else os.path.join(LIB, "挖掘_向前.gif"), os.path.join(LIB, "挖掘_向前.gif"))
    shutil.copy2(gu, os.path.join(LIB, "挖掘_向上.gif"))
    shutil.copy2(gu, os.path.join(LIB, "挖掘_斜向上.gif"))
    print("copied gemini dig_fwd / dig_up / dig_diag_up")

    # 2) 向下挖掘：优先采用 Gemini 生成的清理版；没有时才用旧版空手骨架叠小镐子
    gd = os.path.join(GEM, "dig_dn_clean.gif")
    if os.path.exists(gd):
        shutil.copy2(gd, os.path.join(LIB, "挖掘_向下.gif"))
        print("copied gemini dig_dn")
    else:
        dig_body, _ = load_gif(os.path.join(BAK, "挖掘_向前.gif"))
        ang_dn = swing_cycle(len(dig_body), -102.0, 38.0, wind=0.25, strike=0.45, hold=0.60)
        build_gif("挖掘_向下.gif", dig_body, sprites["pickaxe"], 132.0,
                  lambda i, n: ang_dn[i], body_tilt=-7.0, hand_dx=0.19, hand_dy=0.63,
                  pivot=(0.28, 0.80))

    # 3) 收获：身体骨架沿用收获动画，小镰刀在身前横扫
    har_body, _ = load_gif(os.path.join(BAK, "收获.gif"))
    ang_har = [-72.0 + 52.0 * math.sin(2.0 * math.pi * i / len(har_body)) for i in range(len(har_body))]
    build_gif("收获.gif", har_body, sprites["scythe"], 118.0,
              lambda i, n: ang_har[i], body_tilt=0.0, hand_dx=0.21, hand_dy=0.60,
              pivot=(0.31, 0.80))

    # 4) 建造：沿用建造侧身动作，方盒建造器随方向转向，轻微蓄力摆动
    bld_body, _ = load_gif(os.path.join(BAK, "建造_向前.gif"))
    bld_n = len(bld_body)
    bld_wob = lambda base: (lambda i, n: base + 6.0 * math.sin(2.0 * math.pi * i / n))
    build_gif("建造_向前.gif", bld_body, sprites["builder"], 92.0,
              bld_wob(-28.0), body_tilt=0.0, hand_dx=0.20, hand_dy=0.59,
              pivot=(0.50, 0.55))
    build_gif("建造_向上.gif", bld_body, sprites["builder"], 92.0,
              bld_wob(38.0), body_tilt=4.0, hand_dx=0.20, hand_dy=0.57,
              pivot=(0.50, 0.55))
    build_gif("建造_向下.gif", bld_body, sprites["builder"], 92.0,
              bld_wob(-72.0), body_tilt=-6.0, hand_dx=0.20, hand_dy=0.62,
              pivot=(0.50, 0.55))

    # 5) 远程拾取 / 远程供应：沿用侧身待机骨架（旧挖掘的轻微晃动），手持远程终端
    rem_body, _ = load_gif(os.path.join(BAK, "挖掘_向前.gif"))
    rn = len(rem_body)
    def remote(name_prefix, zh):
        dirs = [
            ("向前", -48.0, 0.0, 0.0),
            ("向上", 32.0, 2.0, 0.0),
            ("向下", -80.0, -4.0, 0.0),
        ]
        saved = {}
        for d, base, tilt, _ in dirs:
            push = 6.0 * max(0.0, math.sin(2.0 * math.pi * 0.25))  # 小动作，仅末端前送
            ang = (lambda b: (lambda i, n: b + 4.0 * math.sin(2.0 * math.pi * i / n) + (8.0 * max(0.0, math.sin(2.0 * math.pi * i / n - 0.6)) if name_prefix == "供应" else 0.0)))(base)
            # 只给终端加一点方向性前送，不改变人物比例与脚底
            xs = (lambda i, n: (4.0 * max(0.0, math.sin(2.0 * math.pi * i / n - 0.4)) if name_prefix == "供应" else 2.0 * math.sin(2.0 * math.pi * i / n))) if d == "向前" else None
            fs = build_gif(f"{name_prefix}_{d}.gif", rem_body, sprites["terminal"], 108.0,
                           ang, body_tilt=tilt, hand_dx=0.23, hand_dy=0.58,
                           pivot=(0.50, 0.55), x_shift_fn=xs)
            saved[d] = fs
        # 斜上复用正上，斜下复用正下
        for src_d, dst_d in (("向上", "斜上"), ("向下", "斜下")):
            dst = os.path.join(LIB, f"{name_prefix}_{dst_d}.gif")
            shutil.copy2(os.path.join(LIB, f"{name_prefix}_{src_d}.gif"), dst)
            print("copied", os.path.basename(dst))
    remote("拾取", "拾取")
    remote("供应", "供应")
    print("done")


if __name__ == "__main__":
    main()