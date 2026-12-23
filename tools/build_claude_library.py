# -*- coding: utf-8 -*-
"""构建新版 Claude（高冷形象）素材库的初始素材。

来源：
- 新待机形象：D:/aiwork/queyang/素材库/claude-crosspet-thinking-2.webp-573.webp
- 接雨滴动作精灵表：D:/aiwork/queyang/素材库/接雨滴.webp（8x15 网格，640x360 帧）
输出：
- gif_library/claude/01_基础移动/待机.gif
- gif_library/claude/08_特殊动作/接雨滴.gif
- gif_library/claude/README.md
"""
import os
import numpy as np
from PIL import Image

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
SRC_IDLE = r"D:\aiwork\queyang\素材库\claude-crosspet-thinking-2.webp-573.webp"
SRC_RAIN = r"D:\aiwork\queyang\素材库\接雨滴.webp"
OUT = os.path.join(ROOT, "gif_library", "claude")

TW, TH = 640, 360
FOOT_Y = 320
CENTER_X = 322
TARGET_H = 282


def save_transparent_gif(frames, path, duration=100):
    """把 RGBA 帧保存为 640x360 透明底 GIF（全局调色板，避免逐帧闪烁）。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pal_src = frames[0].convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    palette = pal_src.getpalette()[: 255 * 3]
    palette += [0] * (768 - len(palette))
    out = []
    for fr in frames:
        q = fr.convert("RGB").quantize(palette=pal_src, dither=Image.Dither.NONE)
        arr = np.array(q)
        arr[np.array(fr)[..., 3] < 128] = 255
        p = Image.fromarray(arr.astype("uint8"), "P")
        p.putpalette(palette)
        p.info["transparency"] = 255
        out.append(p)
    out[0].save(
        path,
        save_all=True,
        append_images=out[1:],
        duration=duration,
        loop=0,
        transparency=255,
        disposal=2,
        optimize=False,
    )


def build_idle():
    im = Image.open(SRC_IDLE).convert("RGBA")
    a = np.array(im)
    ys, xs = np.where(a[..., 3] > 20)
    im = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    w = int(round(im.width * TARGET_H / im.height))
    base = im.resize((w, TARGET_H), Image.Resampling.LANCZOS)

    frames = []
    for t in range(30):
        s = np.sin(2 * np.pi * t / 30)
        sx = 1.0 - 0.0025 * s
        sy = 1.0 + 0.006 * s
        fw = max(1, int(round(w * sx)))
        fh = max(1, int(round(TARGET_H * sy)))
        fr = base.resize((fw, fh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
        x = int(round(CENTER_X - fw / 2))
        y = int(round(FOOT_Y - fh - 0.8 * s))
        canvas.alpha_composite(fr, (x, y))
        frames.append(canvas)

    out = os.path.join(OUT, "01_基础移动", "待机.gif")
    save_transparent_gif(frames, out, duration=100)
    print("idle ->", out, len(frames), "frames", (TW, TH))
    return out


def build_rain():
    sheet = Image.open(SRC_RAIN).convert("RGBA")
    cols, rows = 8, 15
    fw, fh = sheet.width // cols, sheet.height // rows
    frames = []
    for r in range(rows):
        for c in range(cols):
            fr = sheet.crop((c * fw, r * fh, (c + 1) * fw, (r + 1) * fh))
            if fh != TH:
                canvas = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
                canvas.alpha_composite(fr, (0, (TH - fh) // 2))
                fr = canvas
            frames.append(fr)
    out = os.path.join(OUT, "08_特殊动作", "接雨滴.gif")
    save_transparent_gif(frames, out, duration=50)
    print("rain ->", out, len(frames), "frames", (TW, TH))
    return out


def write_readme():
    text = """# Claude 动作素材库（新版高冷形象）

已清空旧版笑脸 Claude 素材，按新形象重新建立。

- 角色设定：橙发、神情高冷、少表情；**手里的书是角色本体的一部分**，待机和多数动作都要保留书本。
- `01_基础移动/待机.gif`：以新形象参考图制作，原地轻微呼吸，透明底 640x360，30 帧。
- `08_特殊动作/接雨滴.gif`：由 `素材库/接雨滴.webp` 精灵表拆帧合成，120 帧透明底 640x360。

## 接雨滴可复用片段

| 帧段 | 动作 | 可复用方向 |
|---|---|---|
| 0–13 | 站立抱书微呼吸 | 待机、动作起止定格 |
| 14–37 | 抬手并把书移到身侧 | 拾取/使用前的抬手过渡 |
| 38–68 | 托掌伸手接雨 | 接取物品、收获、远程供应的伸手姿态 |
| 69–96 | 保持接雨并回收手势 | 循环/接取过程 |
| 97–119 | 收手回到抱书 | 动作收尾 |

## 待补动作

其余动作（走路、攀爬、建造、挖掘、生活、情绪等）暂未生成；后续按新形象逐批补齐，保持高冷表情和书本设定。
"""
    open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write(text)


def main():
    os.makedirs(OUT, exist_ok=True)
    build_idle()
    build_rain()
    write_readme()


if __name__ == "__main__":
    main()