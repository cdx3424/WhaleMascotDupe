# -*- coding: utf-8 -*-
"""把 aboutme-pets Claude 精灵表（8x15, 640x360, 120帧）转成 30 帧透明 GIF 并入库。
来源已按 640x360/脚底 320/身高 ~281 对齐，直接抽帧即可。
"""
import os, sys, json
from PIL import Image

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
SRC = r"D:\aiwork\queyang\素材库\aboutme_pets_claude"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_claude_library import save_transparent_gif, TW, TH

LIB = os.path.join(ROOT, "gif_library", "claude")

# 源精灵表名 -> 目标库相对路径
MAP = {
    "原地漂浮踏步": "04_管道与游泳/踩水.gif",
    "被鼠标拖拽悬空反馈": "04_管道与游泳/进入运载管道.gif",
    "轻快摇摆舞": "06_生活起居/跳舞.gif",
    "玩游戏气急败坏": "05_工作与建造/打游戏.gif",
    "工作状态-雀跃庆祝": "07_情绪表达/开心欢呼.gif",
    "工作状态-垂头叹气冒汗": "07_情绪表达/难过叹气.gif",
    "点击回应-傲娇生气": "07_情绪表达/生气.gif",
    "点击回应-元气挥手": "07_情绪表达/元气挥手.gif",
}


def convert(name, rel, n_out=30):
    jp = os.path.join(SRC, name + ".json")
    wp = os.path.join(SRC, name + ".webp")
    meta = json.load(open(jp, encoding="utf-8"))
    cols, rows, fw, fh, total = meta["Columns"], meta["Rows"], meta["FrameWidth"], meta["FrameHeight"], meta["FrameCount"]
    im = Image.open(wp).convert("RGBA")
    idxs = [int(round(i * (total - 1) / float(n_out - 1))) for i in range(n_out)]
    frames = []
    for fi in idxs:
        x = (fi % cols) * fw
        y = (fi // cols) * fh
        f = im.crop((x, y, x + fw, y + fh))
        if f.size != (TW, TH):
            f = f.resize((TW, TH), Image.LANCZOS)
        frames.append(f)
    dst = os.path.join(LIB, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    save_transparent_gif(frames, dst, duration=100)
    print("wrote", rel, len(frames), "frames")


def main():
    for name, rel in MAP.items():
        convert(name, rel)


if __name__ == "__main__":
    main()