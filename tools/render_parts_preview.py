# -*- coding: utf-8 -*-
"""用原版 body_comp_default 骨架 + 自制分部件 kanim 渲染 idle 预览（kmake）。

用法: python render_parts_preview.py [输出前缀] [anim文件] [clip名] [--frames N]
默认渲染 reference/anim_idles_default_anim.bytes 的 idle_default。
"""
import os, subprocess, sys
from PIL import Image
from kanimtool.parser import Parser

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
REF = os.path.join(ROOT, "reference")
WORK = os.path.join(ROOT, "work")
KANIM = os.path.join(WORK, "kanim")
KM = os.path.join(ROOT, "tools", "kmake.py")

# 槽位 -> 自制符号（其余骨架符号全部置空）
MAP = {
    # 原版绘制顺序（anim 元素列表从前到后=从上到下）：… arm_sleeve → belt → skirt → leg …
    # 躯干图(含围裙)要压在裙摆之上，所以挂到 belt 槽（与 torso 矩阵几乎相同，但层级高于 skirt）
    "belt": "torso_901",
    # 裙子暂时去掉（skirt 槽置空不画），先保证身体衔接
    "leg": "leg_901",
    # 左右臂已改成独立新槽位 arm_901 / armr_901（patch_anim.py --add-arm 自定义矩阵），
    # 原版手臂链（arm_sleeve/arm_upper/arm_lower/...）全部置空，不再借用 arm_lower 槽。
    # 头部同理：新槽位 head_901（after:neck）、背景发 hairback_901（after:snapto_pivot）。
}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    prefix = args[0] if len(args) > 0 else "preview_whale_parts"
    anim = args[1] if len(args) > 1 else os.path.join(KANIM, "whale_parts", "anim_idles_whale.bytes")
    clip = args[2] if len(args) > 2 else "idle_default"

    p = Parser()
    body = p.parse_build(open(os.path.join(REF, "body_comp_default_build.bytes"), "rb").read())
    names = sorted(set(body.strings.values()))
    cmd = [sys.executable, KM,
           "--build", os.path.join(REF, "body_comp_default_build.bytes"),
           "--texture", os.path.join(REF, "body_comp_default_0.png"),
           "--build", os.path.join(KANIM, "whale_parts", "whale_parts_build.bytes"),
           "--texture", os.path.join(KANIM, "whale_parts", "whale_parts_0.png")]
    # 自制 build 里符号与骨架符号不同名，需要显式映射；骨架默认符号全部隐藏
    for nm in names:
        if nm in MAP:
            cmd += ["--map", f"{nm}={MAP[nm]}"]
        else:
            cmd += ["--map", f"{nm}="]
    # 自制 build 在 registry 里把同名符号覆盖，这里显式声明映射目标存在即可
    out_webp = os.path.join(WORK, prefix + ".webp")
    cmd += ["--scale", "2", "--resampling", "bicubic", "--format", "webp", anim, clip, out_webp]
    print("run kmake ...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout[-2000:]); print(r.stderr[-2000:])
    if r.returncode != 0:
        raise SystemExit(f"kmake failed rc={r.returncode}")
    im = Image.open(out_webp)
    n = getattr(im, "n_frames", 1)
    print("webp frames:", n, "size", im.size)
    # 导出第 0 帧与拼图
    frames = []
    want = [0, 8, 16, 24, 32] if n > 32 else list(range(0, n, max(1, n // 5)))[:5]
    for i in range(n):
        im.seek(i); frames.append(im.convert("RGBA").copy())
    f0 = Image.new("RGBA", frames[0].size, (110, 120, 125, 255)); f0.alpha_composite(frames[0])
    f0.convert("RGB").save(os.path.join(WORK, prefix + "_f0.png"))
    sel = [frames[i] for i in want if i < n]
    w, h = sel[0].size
    sheet = Image.new("RGBA", (w * len(sel), h), (110, 120, 125, 255))
    for k, f in enumerate(sel):
        sheet.alpha_composite(f, (k * w, 0))
    sheet.convert("RGB").resize((w * len(sel) // 2, h // 2), Image.LANCZOS).save(os.path.join(WORK, prefix + "_sheet.png"))
    print("saved", prefix + "_f0.png", "+ sheet frames", want[:len(sel)])


if __name__ == "__main__":
    main()