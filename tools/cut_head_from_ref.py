# -*- coding: utf-8 -*-
"""从用户提供的三视图参考图里抠出正面角色的「头+头发」。
输入: 参考图 (960x720)
输出: work/art/whale_head_from_ref.png (透明底 RGBA)
思路:
 1) 从外侧泛洪去掉近白背景(发箍有黑色描边封住,不会漏进去)
 2) y>=198 的区域只保留"头发蓝"像素(按 HSV 的明度+蓝偏量区分: 头发 V>=118, 衣服深蓝 V<=110)
 3) 头发掩码膨胀 2px 吃掉描边线, 再封闭孔洞
 4) 用多边形排除右下角的鲸鱼尾巴
"""
import sys
from collections import deque
from PIL import Image

SRC = r"C:\Users\17563\AppData\Local\Doubao\User Data\ClipboardTemp\721939c7-fc52-4423-b1d3-7928a4ffd194.png"
DST = r"D:\aiwork\queyang\AiMascotDupes\work\art\whale_head_from_ref.png"
PREVIEW = r"D:\aiwork\queyang\AiMascotDupes\work\art\_cut_preview.png"

CW, CH = 360, 352          # 裁剪范围(原图坐标左上角 0,0); 下边界 352 截掉裙摆下露出的碎发丝
HEAD_Y = 198               # 这条线以上全部保留(头/脸/耳朵/发箍)
V_MIN = 118                # 头发蓝色明度下限
DR_MIN = 22                # b-r 蓝偏下限
B_MIN = 105
S_MIN = 0.30               # 头发饱和度下限(排掉白色蕾丝上的偏蓝阴影)
DILATE = 2                 # 掩码膨胀像素(吃描边)
# 右下角鲸鱼尾巴(在头发前面)排除多边形(原图坐标)
TAIL_POLY = [(288, 300), (296, 270), (316, 292), (324, 282), (346, 265), (360, 258),
             (360, 358), (230, 358), (230, 345), (255, 340), (272, 334), (282, 330), (286, 322), (288, 310)]
MIN_COMP = 300             # 小于该面积的孤立碎片(纽扣/手/蕾丝残渣)一律丢掉


def in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def main():
    im = Image.open(SRC).convert("RGB").crop((0, 0, CW, CH))
    w, h = im.size
    px = im.load()

    def bgish(p):
        r, g, b = p
        return min(r, g, b) >= 228 and (max(r, g, b) - min(r, g, b)) <= 22

    bg = bytearray(w * h)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            if bgish(px[x, y]) and not bg[y * w + x]:
                bg[y * w + x] = 1
                dq.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if bgish(px[x, y]) and not bg[y * w + x]:
                bg[y * w + x] = 1
                dq.append((x, y))
    while dq:
        x, y = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and not bg[ny * w + nx] and bgish(px[nx, ny]):
                bg[ny * w + nx] = 1
                dq.append((nx, ny))

    # 头发色掩码
    hair = bytearray(w * h)
    for y in range(HEAD_Y, h):
        for x in range(w):
            if bg[y * w + x]:
                continue
            if in_poly(x, y, TAIL_POLY):
                continue
            if not (x <= 133 or x >= 228):
                continue
            r, g, b = px[x, y]
            v = max(r, g, b)
            sat = (v - min(r, g, b)) / v if v else 0
            if v >= V_MIN and (b - r) >= DR_MIN and b >= B_MIN and b >= g and sat >= S_MIN:
                hair[y * w + x] = 1

    # 膨胀(方形核)
    d = DILATE
    grown = bytearray(w * h)
    for y in range(HEAD_Y, h):
        for x in range(w):
            if hair[y * w + x]:
                for yy in range(max(0, y - d), min(h, y + d + 1)):
                    for xx in range(max(0, x - d), min(w, x + d + 1)):
                        grown[yy * w + xx] = 1
    # 膨胀后去掉背景/尾巴/头部线以上不动
    for y in range(h):
        for x in range(w):
            i = y * w + x
            if bg[i] or (y >= HEAD_Y and in_poly(x, y, TAIL_POLY)):
                grown[i] = 0
            if y < HEAD_Y:
                grown[i] = 0

    # 最终掩码: y<HEAD_Y 取非背景; 下巴/脸颊皮肤带(y<=CHIN_Y 且 x∈[CHIN_X0,CHIN_X1])取非背景;
    # 其余 y>=HEAD_Y 区域只取头发掩码(grown)
    CHIN_Y, CHIN_X0, CHIN_X1 = 209, 116, 214

    def skinish(p):
        r, g, b = p
        return r >= 150 and (r - b) >= 10 and (r - g) >= 5

    keep = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            i = y * w + x
            if bg[i]:
                continue
            if y < HEAD_Y:
                keep[i] = 1
            elif y <= CHIN_Y and CHIN_X0 <= x <= CHIN_X1:
                r, g, b = px[x, y]
                if skinish((r, g, b)) or max(r, g, b) <= 120:   # 皮肤 或 下颌深色描边
                    keep[i] = 1
            else:
                keep[i] = grown[i]

    # 封闭小孔洞(只填面积 < HOLE_MAX 且不是背景白的洞 —— 头发内部被阈值漏掉的深色发丝线)
    out0 = bytearray(w * h)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            i = y * w + x
            if not keep[i] and not out0[i]:
                out0[i] = 1
                dq.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            i = y * w + x
            if not keep[i] and not out0[i]:
                out0[i] = 1
                dq.append((x, y))
    while dq:
        x, y = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h:
                j = ny * w + nx
                if not keep[j] and not out0[j]:
                    out0[j] = 1
                    dq.append((nx, ny))
    HOLE_MAX = 24
    seen = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            i = y * w + x
            if keep[i] or out0[i] or seen[i]:
                continue
            comp = []
            dq = deque([(x, y)])
            seen[i] = 1
            while dq:
                cx, cy = dq.popleft()
                ci = cy * w + cx
                comp.append(ci)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        j = ny * w + nx
                        if not keep[j] and not out0[j] and not seen[j]:
                            seen[j] = 1
                            dq.append((nx, ny))
            if len(comp) <= HOLE_MAX and not any(bg[c] for c in comp):
                for c in comp:
                    keep[c] = 1

    # 清理孤立碎片: 只保留面积 >= MIN_COMP 的连通块(主体头发)
    seen2 = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            i = y * w + x
            if not keep[i] or seen2[i]:
                continue
            comp = []
            dq = deque([(x, y)])
            seen2[i] = 1
            while dq:
                cx, cy = dq.popleft()
                comp.append(cy * w + cx)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        j = ny * w + nx
                        if keep[j] and not seen2[j]:
                            seen2[j] = 1
                            dq.append((nx, ny))
            if len(comp) < MIN_COMP:
                for c in comp:
                    keep[c] = 0

    if "--debug" in sys.argv:
        dbg = Image.new("RGB", (w, h), (0, 0, 0))
        dp = dbg.load()
        for yy in range(h):
            for xx in range(w):
                i = yy * w + xx
                if grown[i]:
                    dp[xx, yy] = (255, 0, 0)
                elif hair[i]:
                    dp[xx, yy] = (0, 255, 0)
        dbg.save(PREVIEW.replace(".png", "_mask.png"))
        print("hair px", sum(hair), "grown px", sum(grown), "keep px", sum(keep), "out0 px", sum(out0))

    rgba = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    o = rgba.load()
    for y in range(h):
        for x in range(w):
            if keep[y * w + x]:
                r, g, b = px[x, y]
                o[x, y] = (r, g, b, 255)
    bbox = rgba.getbbox()
    cropped = rgba.crop(bbox)
    cropped.save(DST)
    print("bbox", bbox, "size", cropped.size)

    # 预览: 放在灰底上放大2倍 + 青色底检查边缘
    for tag, col in (("gray", (120, 130, 140, 255)), ("white", (255, 255, 255, 255))):
        bgi = Image.new("RGBA", cropped.size, col)
        bgi.alpha_composite(cropped)
        bgi.convert("RGB").resize((cropped.size[0] * 2, cropped.size[1] * 2), Image.LANCZOS).save(PREVIEW.replace(".png", f"_{tag}.png"))


if __name__ == "__main__":
    main()