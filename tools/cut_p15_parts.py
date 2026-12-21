# -*- coding: utf-8 -*-
"""从 15.png（仅内衣的全身素材 704x832）仔细扣出纸偶分部件（边缘沿原图描边，带重叠防缝）：
  p15_torso.png   躯干（领结+内衣上下+腹+胯）
  p15_legL.png / p15_legR.png   左/右腿（大腿根延伸到内裤下面 → 袜 → 鞋）
  p15_armL_upper.png / p15_armL_fore.png / p15_armR_upper.png / p15_armR_fore.png
上臂 = 整条手臂完整形状（无缺口）；前臂 = 其中亮部（白袖口+手，L>135）外扩 1px 叠在上臂之上。
所有输出保持 704x832 画布坐标；检查图 work/art/_chk_bury/p15_parts.jpg
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
ART = os.path.join(ROOT, "work", "art")
CHK = os.path.join(ART, "_chk_bury")
W, H = 704, 832

SRC = Image.open(r"C:\Users\17563\Pictures\15.png").convert("RGBA")
A = np.array(SRC)
RGB = A[..., :3].astype(int)
R, G, B = RGB[..., 0], RGB[..., 1], RGB[..., 2]
L_LUM = 0.299 * R + 0.587 * G + 0.114 * B
ALPHA = A[..., 3] > 10
# 蓝色头发（含浅蓝高光/内裤那种高饱和蓝）——用它把部件周围的头发背景剥掉
hairlike = (B - R > 62) & (B > 120) & (G > 78)


def poly_mask(points):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(points, fill=255)
    return np.array(m) > 127


def smooth_bool(m, r=1):
    """开运算去毛刺 + 闭运算补小洞"""
    im = Image.fromarray((m * 255).astype(np.uint8))
    im = im.filter(ImageFilter.MinFilter(2 * r + 1)).filter(ImageFilter.MaxFilter(2 * r + 1))
    im = im.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.MinFilter(2 * r + 1))
    return np.array(im) > 127


def feather(m, blur=0.9):
    return np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255.0


def body_mask(poly, trim_hair=True, smooth=1, skin_top_y=0):
    m = poly_mask(poly) & ALPHA
    if trim_hair:
        m = m & (~hairlike)
    if skin_top_y:
        # 顶部藏在内裤下面的“大腿根”只保留皮肤像素（去掉内裤蕾丝/蓝边残留），再闭运算封口
        skin = (R > 180) & (G > 120) & (B > 100) & (R - B > 12)
        yy = np.arange(H)[:, None]
        m = np.where(yy < skin_top_y, m & skin, m)
    if smooth:
        m = smooth_bool(m, smooth)
    return m


def keep_big(m, minpx=300):
    """只保留面积 >= minpx 的连通块（去掉内裤边/头发等碎块）"""
    from collections import deque
    seen = np.zeros_like(m); out = np.zeros_like(m); HH, WW = m.shape
    for sy, sx in zip(*np.nonzero(m)):
        if seen[sy, sx]:
            continue
        q = deque([(sy, sx)]); seen[sy, sx] = 1; pts = []
        while q:
            y, x = q.popleft(); pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < HH and 0 <= xx < WW and m[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = 1; q.append((yy, xx))
        if len(pts) >= minpx:
            yy, xx = zip(*pts); out[list(yy), list(xx)] = True
    return out


def save_part(mask_bool, name, blur=0.9):
    out = A.copy()
    out[..., 3] = np.clip(out[..., 3].astype(np.float32) * feather(mask_bool, blur), 0, 255).astype(np.uint8)
    ys, xs = np.nonzero(out[..., 3] > 12)
    Image.fromarray(out, "RGBA").save(os.path.join(ART, name))
    print(f"{name:22s} bbox=({xs.min()},{ys.min()})-({xs.max()+1},{ys.max()+1}) px={len(xs)}")
    return out


# ---------------- 躯干 ----------------
TORSO = [(272, 406), (300, 400), (335, 398), (362, 400), (410, 411), (420, 440), (422, 468),
         (414, 486), (412, 510), (404, 530), (398, 548), (403, 565), (415, 586), (422, 612),
         (426, 636), (424, 648), (232, 648), (227, 622), (233, 596), (241, 566), (248, 538),
         (252, 512), (254, 490), (247, 470), (250, 446), (258, 424)]
tm = body_mask(TORSO, trim_hair=False, smooth=1)       # 躯干里含内衣蓝色，不能按 hair 过滤
save_part(tm, "p15_torso.png")

# ---------------- 左右腿（轮廓手描 + 自动剥头发；大腿根向上延伸到 y≈590 藏在内裤/躯干后面，转动不露缝）----------------
LEGL = [(238, 590), (292, 590), (294, 634), (322, 652), (322, 690), (316, 724), (318, 748),
        (315, 815), (227, 815), (225, 770), (228, 744), (236, 700), (224, 660), (222, 630)]
LEGR = [(358, 590), (424, 590), (424, 630), (425, 670), (428, 702), (438, 726), (443, 746),
        (454, 768), (454, 816), (352, 816), (347, 780), (345, 752), (372, 734), (357, 700),
        (350, 660), (356, 632)]
lm = keep_big(body_mask(LEGL, trim_hair=True, smooth=1, skin_top_y=640), 500)
save_part(lm, "p15_legL.png")
rm = keep_big(body_mask(LEGR, trim_hair=True, smooth=1, skin_top_y=640), 500)
save_part(rm, "p15_legR.png")

# ---------------- 手臂：上臂=整条手臂完整形状；前臂=亮部(白袖口+手)外扩1px ----------------
ER6 = ImageFilter.MinFilter(13)     # 6px 腐蚀，取边缘环


def arm_parts(poly, name_u, name_f, clear_rects=()):
    arm = body_mask(poly, trim_hair=True, smooth=1)
    # 边缘环上再剥一层“偏蓝的头发/阴影”（袖身内部灰蓝高光不动）
    er = np.array(Image.fromarray((arm * 255).astype(np.uint8)).filter(ER6)) > 127
    ring = arm & (~er)
    bluish = (B - R > 38) & (B > 100) & (G > 55) & (L_LUM > 55)
    arm = arm & (~(ring & bluish))
    for (x0, y0, x1, y1) in clear_rects:
        arm[y0:y1, x0:x1] = False
    arm = smooth_bool(arm, 1)
    arm = keep_big(arm, 400)
    fore_raw = arm & (L_LUM > 135)
    fore = keep_big(smooth_bool(fore_raw, 1), 60)
    # 外扩 1px 与前臂叠在上臂上，接缝无缝
    fg = np.array(Image.fromarray((fore * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 127
    fore = fg & arm
    save_part(arm, name_u)          # 上臂：整条手臂（被前臂盖住的部分也算它的，不会破洞）
    save_part(fore, name_f)
    return arm, fore


# 左臂（画面左侧，按 _z15_polyL 网格紧贴袖子描边，避开肩部皮肤块与腰侧头发）
POLY_L = [(170, 500), (186, 490), (204, 483), (222, 482), (238, 488), (247, 497), (254, 508),
          (258, 520), (254, 536), (244, 552), (232, 562), (215, 568), (202, 574), (193, 586),
          (176, 586), (158, 585), (148, 579), (124, 575), (103, 569), (96, 554), (99, 538),
          (112, 533), (134, 529), (139, 520), (154, 518), (168, 513)]
# 右臂（按 _z15_polyR 网格紧贴袖子描边，避开左侧头发）
POLY_R = [(451, 469), (469, 475), (486, 485), (500, 503), (507, 523), (531, 523), (549, 530),
          (556, 544), (552, 559), (540, 569), (522, 573), (508, 577), (498, 585), (488, 584),
          (480, 577), (468, 575), (450, 567), (433, 558), (418, 545), (409, 525), (410, 508),
          (422, 495), (438, 480)]
uL, fL = arm_parts(POLY_L, "p15_armL_upper.png", "p15_armL_fore.png",
                   clear_rects=[(232, 472, 262, 498)])     # 清掉肩部皮肤小块
uR, fR = arm_parts(POLY_R, "p15_armR_upper.png", "p15_armR_fore.png",
                   clear_rects=[(432, 452, 470, 480), (470, 462, 500, 486)])     # 清掉袖顶上方暗发丝

# ---------------- 检查拼图 ----------------
names = ["p15_torso.png", "p15_legL.png", "p15_legR.png", "p15_armL_upper.png", "p15_armL_fore.png",
         "p15_armR_upper.png", "p15_armR_fore.png"]
box = (80, 390, 580, 825)
cw, ch = box[2] - box[0], box[3] - box[1]
sc = 0.72
tw, th = int(cw * sc), int(ch * sc)
sheet = Image.new("RGB", (tw * 4, th * 2), (235, 235, 242))
sheet.paste(SRC.crop(box).resize((tw, th)), (0, 0), SRC.crop(box).resize((tw, th)))
slots = [(tw, 0), (2 * tw, 0), (3 * tw, 0), (0, th), (tw, th), (2 * tw, th), (3 * tw, th)]
for nm, (px, py) in zip(names, slots):
    im = Image.open(os.path.join(ART, nm)).crop(box).resize((tw, th), Image.LANCZOS)
    bg = Image.new("RGBA", (tw, th), (56, 58, 70, 255))
    bg = Image.alpha_composite(bg, im).convert("RGB")
    sheet.paste(bg, (px, py))
sheet.save(os.path.join(CHK, "p15_parts.jpg"), quality=90)
print("saved p15_parts.jpg", sheet.size)