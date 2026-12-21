# -*- coding: utf-8 -*-
"""把 704x832 画布上的分部件素材，按原版骨架槽位矩阵“逆变换”打包成一个多符号 kanim。

思路：
  1) 所有部件图共用同一张 704x832 画布（由同一张 1.png 拆件得到，位置一致）；
  2) 画布 -> 角色根空间 用一个统一仿射 S（等比缩放 + 平移）映射，保证部件间相对位置不变；
  3) 每个部件挂到原版骨架的某个槽位（torso/skirt/arm_sleeve/leg/snapto_headshape），
     该槽位在参考帧的矩阵为 M0；令 新符号某序列帧的 bounds 矩形 L 满足 M0(L) = S(画布矩形 + offset)，
     即 L = M0^-1 ∘ S(画布矩形 + offset)；
     于是参考帧时该帧外观 = 素材画布位置 + offset，其它帧由原版动画矩阵自动驱动旋转/位移。
  4) 变体帧(variants)：同一符号的不同序列帧可用不同素材/不同参考矩阵（如 表情变体、跪姿腿）。

输出: work/kanim/whale_parts/whale_parts_build.bytes, whale_parts_anim.bytes, whale_parts_0.png
"""
import argparse, os, struct
import numpy as np
from PIL import Image
from kanimtool.parser import Parser

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
REF = os.path.join(ROOT, "reference")
ART = os.path.join(ROOT, "work", "art")
EXPR = os.path.join(ART, "expr")
PIC = r"C:\Users\17563\Pictures"
SRC = os.path.join(ROOT, "work", "anims_src")

# 画布(704x832) -> 根空间：root_x = s*(cx-CX0), root_y = s*(cy-GY)+GROUND
S_SCALE, CX0, GY, GROUND = 0.46, 345.0, 810.0, 11.0
# 贴图分辨率：每输出像素对应的局部(≈根空间)单位数（0.5 => 2 纹素/单位，约为原版 4 倍精细度）
K = 0.5
FRAMES = 48          # 每个符号给足 48 个序列帧，覆盖 anim 里可能出现的 frame 序号
ATLAS = 2048

# 参考矩阵（用于变体帧）：(anim文件名, clip名或None, 帧号, 符号名, 第几个)
REF_BURY = ("anim_bury_dupe_anim.bytes", "working_pre")
# 跪姿腿(frame2)：原版 bury 在 f14~58 把 leg 序列帧切到 #2（跪姿），我们对应切到 21.png 拆出的跪腿画布素材
# 偏移把素材从“设计位置”平移到原版 f20 骨骼的世界位置（随躯干 A_torso 移动后的髋点 L(404,700)/R(519,705)）
LEG_OFF_X, LEG_OFF_Y = 104.0, 180.0       # 左腿跪姿（f20 世界目标 (404,700)）
LEGR_OFF_X, LEGR_OFF_Y = 89.0, 180.0      # 右腿跪姿（f20 世界目标 (519,705)）

# 每个部件：
#   name, slot, src, variants={帧号: dict(src=..., offset=(ox,oy), ref=(anim,clip,frame,sym,nth))}
PARTS = [
    dict(name="skirt_901", slot="skirt", src=os.path.join(PIC, "13.png")),
    # 躯干/上衣：改用 12.png 的女仆装上衣+围裙（704x832 画布，已对齐躯干位置），原皮肤躯干被衣服覆盖
    dict(name="torso_901", slot="torso", src=os.path.join(PIC, "12.png")),
    # 脖子：连接下巴与领口（肤色圆柱，接原版 neck 槽位矩阵，画在躯干上、头下巴之下）
    dict(name="neck_901", slot="neck", src=os.path.join(ART, "p18_neck_canvas.png")),
    dict(name="head_901", slot="snapto_headshape", src=os.path.join(EXPR, "gen_head_base.png")),
    dict(name="hairback_901", slot="snapto_headshape", src=os.path.join(ART, "part_hairback_p11.png")),
    # 表情层（挂 snapto_headshape 槽，矩阵由 whale_rig 从原版 snapto_eyes / snapto_mouth 逐帧复制）
    dict(name="eyes_901", slot="snapto_headshape", src=os.path.join(EXPR, "part_eyes_open.png"),
         variants={1: dict(src=os.path.join(EXPR, "part_eyes_shut.png"))}),
    dict(name="mouth_901", slot="snapto_headshape", src=os.path.join(EXPR, "part_mouth_smile_s.png"),
         variants={0: dict(src=os.path.join(EXPR, "part_mouth_flat_s.png")),
                   1: dict(src=os.path.join(EXPR, "part_mouth_grit_s.png")),
                   2: dict(src=os.path.join(EXPR, "part_mouth_smile_s.png")),
                   3: dict(src=os.path.join(EXPR, "part_mouth_cough_s.png")),
                   4: dict(src=os.path.join(EXPR, "part_mouth_open_smile.png"))}),
    # 手臂：按原版两段结构——上臂(armUL/UR_901, 肤色胶囊) + 前臂(armFL/FR_901, 17.png袖+手)，
# 参考帧静止姿态摆在同一画布上(@identity)，动画中由 whale_rig 分别用上臂骨/前臂骨驱动，肘部绕 E 点弯
    dict(name="armUL_901", slot="@identity", src=os.path.join(ART, "aug_armL_canvas_thick.png")),
    dict(name="armUR_901", slot="@identity", src=os.path.join(ART, "aug_armR_canvas_thick.png")),
    # 前臂：袖子(不含手)+手掌单独拆出；手掌挂到原版 hand_paint 槽位（手掌区）
    dict(name="armFL_901", slot="@identity", src=os.path.join(ART, "p17_sleeveL_canvas.png")),
    dict(name="armFR_901", slot="@identity", src=os.path.join(ART, "p17_sleeveR_canvas.png")),
    dict(name="handL_901", slot="hand_paint", src=os.path.join(ART, "p17_handL_canvas.png"),
         ref=("anim_idles_default_anim.bytes", "idle_default", 0, "hand_paint", 0)),
    dict(name="handR_901", slot="hand_paint", src=os.path.join(ART, "p17_handR_canvas.png"),
         ref=("anim_idles_default_anim.bytes", "idle_default", 0, "hand_paint", 1)),
    # 下胯（16.png 的蓝色内裤+胯部），绑定原版 pelvis 槽位
    dict(name="hip_901", slot="pelvis", src=os.path.join(ART, "p16_hip_canvas.png")),
    # 腿：15.png 内衣版拆出的左右腿（白袜+蓝鞋）为站立帧0；21.png 的跪姿腿为 frame2（原版 bury 下蹲段 f14~58）
    dict(name="leg_901", slot="leg", src=os.path.join(ART, "p15_legL.png"),
         variants={2: dict(src=os.path.join(ART, "p21_kneeL_canvas.png"), offset=(LEG_OFF_X, LEG_OFF_Y),
                           ref=REF_BURY + (20, "leg", 0))}),
    dict(name="legR_901", slot="@legR", src=os.path.join(ART, "p15_legR.png"),
         variants={2: dict(src=os.path.join(ART, "p21_kneeR_canvas.png"), offset=(LEGR_OFF_X, LEGR_OFF_Y),
                           ref=REF_BURY + (20, "leg", 1))}),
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


def inv2(m00, m01, m10, m11):
    det = m00 * m11 - m01 * m10
    return (m11 / det, -m01 / det, -m10 / det, m00 / det)


def slot_matrices(parser, anim_path, clip, frame, cache={}):
    """返回 {符号名: 左侧(det>0)首个元素的标准矩阵 (a,b,tx,c,d,ty)}"""
    key = (anim_path, clip, frame)
    if key in cache:
        return cache[key]
    grp = parser.parse_anim(open(anim_path, "rb").read())
    an = None
    for a in grp.animations:
        if clip is None or a.name == clip:
            an = a; break
    if an is None:
        raise SystemExit(f"clip {clip} not found in {anim_path}")
    fr = an.frames[frame]
    M = {}
    for e in fr.elements:
        nm = grp.strings.get(e.symbol)
        if nm is None or nm in M:
            continue
        t = e.transform  # (a,b,tx,c,d,ty)
        if t[0] * t[4] - t[1] * t[3] < 0:
            continue
        M[nm] = t
    cache[key] = M
    return M


def ref_matrix(parser, ref, def_anim, def_clip):
    """ref=(anim文件名, clip, frame, sym, nth)：取该元素矩阵（任意 det，按出现序号）"""
    if ref is None:
        path, clip, frame, sym, nth = def_anim, def_clip, 0, None, 0
    else:
        a, c, frame, sym, nth = ref
        path, clip = a, c
    if not os.path.isabs(path):
        path = os.path.join(SRC, path)
    key = ("elems", path, clip, frame)
    if key not in _ELEM_CACHE:
        grp = parser.parse_anim(open(path, "rb").read())
        an = grp.get_animation(clip) if hasattr(grp, "get_animation") else [x for x in grp.animations if x.name == clip][0]
        _ELEM_CACHE[key] = (grp, an.frames[frame])
    grp, fr = _ELEM_CACHE[key]
    if sym is None:
        M = slot_matrices(parser, path, clip, frame)
        return M
    lst = [e.transform for e in fr.elements if grp.strings.get(e.symbol) == sym]
    if nth >= len(lst):
        raise SystemExit(f"ref {ref} not found (have {len(lst)})")
    return lst[nth]


_ELEM_CACHE = {}


def render_variant(im_src, M0, offset, tag=""):
    """把 704x832 画布素材用矩阵 M0 逆变换为局部贴图。返回 (PIL RGBA 贴图, bounds(cx,cy,w,h))"""
    m00, m01, m02, m10, m11, m12 = M0
    ia, ib, ic, id_ = inv2(m00, m01, m10, m11)
    im = Image.open(im_src).convert("RGBA")
    if im.size != (704, 832):
        im = im.resize((704, 832), Image.LANCZOS)
    arr = np.array(im)
    arr[arr[..., 3] < 12, 3] = 0
    ys, xs = np.nonzero(arr[..., 3])
    if len(xs) == 0:
        raise SystemExit(f"{im_src} 是空图")
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    arr = arr[y0:y1, x0:x1]
    im = Image.fromarray(arr, "RGBA")
    ox, oy = offset

    def canvas_to_local(cx_, cy_):
        rx = S_SCALE * (cx_ + ox - CX0)
        ry = S_SCALE * (cy_ + oy - GY) + GROUND
        dx, dy = rx - m02, ry - m12
        return (ia * dx + ib * dy, ic * dx + id_ * dy)

    corners = [canvas_to_local(x0, y0), canvas_to_local(x1, y0), canvas_to_local(x1, y1), canvas_to_local(x0, y1)]
    lxs = [c[0] for c in corners]; lys = [c[1] for c in corners]
    lx0, lx1, ly0, ly1 = min(lxs), max(lxs), min(lys), max(lys)
    out_w = max(1, int(round((lx1 - lx0) / K)))
    out_h = max(1, int(round((ly1 - ly0) / K)))

    def local_to_canvas(lx, ly):
        rx = m00 * lx + m01 * ly + m02
        ry = m10 * lx + m11 * ly + m12
        return ((rx - 0.0) / S_SCALE + CX0 - ox, (ry - GROUND) / S_SCALE + GY - oy)

    F0x, F0y = local_to_canvas(lx0, ly0)
    F1x, F1y = local_to_canvas(lx0 + K, ly0)
    F2x, F2y = local_to_canvas(lx0, ly0 + K)
    A_, B_ = F1x - F0x, F2x - F0x
    D_, E_ = F1y - F0y, F2y - F0y
    coeff = (A_, B_, F0x - 0.5 * (A_ + B_) - x0, D_, E_, F0y - 0.5 * (D_ + E_) - y0)
    out = im.transform((out_w, out_h), Image.Transform.AFFINE, coeff, resample=Image.Resampling.BICUBIC,
                       fillcolor=(0, 0, 0, 0))
    oarr = np.array(out)
    oarr[oarr[..., 3] < 10, :] = 0
    out = Image.fromarray(oarr, "RGBA")
    bb = out.getchannel("A").getbbox()
    if bb is None:
        raise SystemExit(f"{tag} 变换后为空")
    ox2, oy2 = bb[0], bb[1]
    out = out.crop(bb)
    lx0 += ox2 * K
    ly0 += oy2 * K
    w_u, h_u = out.size[0] * K, out.size[1] * K
    cx_u, cy_u = lx0 + w_u / 2, ly0 + h_u / 2
    return out, (cx_u, cy_u, w_u, h_u)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clip", default="idle_default")
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--anim", default=os.path.join(REF, "anim_idles_default_anim.bytes"))
    ap.add_argument("--outdir", default=os.path.join(ROOT, "work", "kanim", "whale_parts"))
    ap.add_argument("--name", default="whale_parts")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    p = Parser()
    base_M = slot_matrices(p, a.anim, a.clip, a.frame)
    base_M["@identity"] = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
    # @legR：参考帧里第二条腿（原版 leg 第 2 个 det>0 元素）的矩阵
    _g = p.parse_anim(open(a.anim, "rb").read())
    _an = [x for x in _g.animations if a.clip is None or x.name == a.clip][0]
    _legs = [e.transform for e in _an.frames[a.frame].elements
             if _g.strings.get(e.symbol) == "leg" and e.transform[0] * e.transform[4] - e.transform[1] * e.transform[3] > 0]
    if len(_legs) >= 2:
        base_M["@legR"] = _legs[1]

    # rendered: (sym, seq) -> (key, out, bd) ；相同 key 的帧共用一张贴图/一个 uv 区域
    rendered = {}
    uniq = {}  # key -> (out, bd)
    for part in PARTS:
        sym, slot, src = part["name"], part["slot"], part["src"]
        variants = part.get("variants", {})
        for seq in range(FRAMES):
            spec = variants.get(seq)
            src_i = spec.get("src", src) if spec else src
            offset = spec.get("offset", (0.0, 0.0)) if spec else (0.0, 0.0)
            ref = spec.get("ref") if spec else part.get("ref")
            key = (sym, src_i, tuple(offset), repr(ref))
            if key not in uniq:
                if ref is None:
                    if slot not in base_M:
                        raise SystemExit(f"槽位 {slot} 不在 {a.clip} 第{a.frame}帧里")
                    M0 = base_M[slot]
                else:
                    M0 = ref_matrix(p, ref, None, None)
                out, bd = render_variant(src_i, M0, offset, tag=f"{sym}[{seq}]")
                uniq[key] = (out, bd)
                if spec is not None:
                    print(f"[variant] {sym}[{seq}] <- {os.path.basename(src_i)} off={offset} bbox=({bd[0]:.1f},{bd[1]:.1f},{bd[2]:.1f},{bd[3]:.1f})")
            rendered[(sym, seq)] = key
        d = uniq[rendered[(sym, 0)]]
        print(f"[part] {sym:10s} slot={slot:16s} frames={FRAMES} tex0={d[0].size} bounds0=({d[1][0]:.1f},{d[1][1]:.1f},{d[1][2]:.1f},{d[1][3]:.1f})")

    # ---- 货架式打包进图集（每张唯一贴图放一次） ----
    W = ATLAS
    atlas = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    x = y = shelf_h = 0
    placed = {}
    keys = list(uniq.keys())
    order = sorted(range(len(keys)), key=lambda i: -uniq[keys[i]][0].size[1])
    for i in order:
        key = keys[i]
        out, bd = uniq[key]
        w, h = out.size
        if x + w > W:
            x = 0; y += shelf_h + 2; shelf_h = 0
        if y + h > W:
            raise SystemExit("图集 2048 不够大")
        atlas.paste(out, (x, y))
        placed[key] = (x, y, w, h)
        x += w + 2
        shelf_h = max(shelf_h, h)
    atlas.save(os.path.join(a.outdir, a.name + "_0.png"))

    # ---- 写 build ----
    out = bytearray()
    out += b"BILD" + struct.pack("<iii", 10, len(PARTS), FRAMES) + kstr(a.name)
    strings = []
    for part in PARTS:
        sym = part["name"]
        h_sym = sdbm_lower(sym)
        out += struct.pack("<iiiii", h_sym, h_sym, 0, 0, FRAMES)
        for seq in range(FRAMES):
            key = rendered[(sym, seq)]
            cx_u, cy_u, w_u, h_u = uniq[key][1]
            ax, ay, aw, ah = placed[key]
            uv = (ax / W, ay / W, (ax + aw) / W, (ay + ah) / W)
            out += struct.pack("<iii", seq, 1, 0)
            out += struct.pack("<4f", cx_u, cy_u, w_u, h_u)
            out += struct.pack("<4f", *uv)
        strings.append((h_sym, sym))
    out += struct.pack("<i", len(strings))
    for h_sym, sym in strings:
        out += struct.pack("<i", h_sym) + kstr(sym)
    with open(os.path.join(a.outdir, a.name + "_build.bytes"), "wb") as f:
        f.write(out)
    with open(os.path.join(a.outdir, a.name + "_anim.bytes"), "wb") as f:
        f.write(struct.pack("<4si5i", b"ANIM", 5, 0, 0, 0, 0, 0))
    print(f"[ok] {a.name}: symbols={[p['name'] for p in PARTS]} unique_tex={len(uniq)} atlas={W} build={len(out)}B -> {a.outdir}")


if __name__ == "__main__":
    main()