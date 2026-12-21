# -*- coding: utf-8 -*-
"""改写原版 kanim anim 文件：给每一帧新增一个元素（新槽位），引用我们自制 kanim 里的符号。

思路：原版 anim 的元素列表顺序 = 绘制层级（列表靠前 = 画在上层）。每个元素记录
  符号 hash + 帧序号 + mult_alpha + 变换矩阵(2x3)。
只要往列表中间插入一条新的元素记录、符号指向我们自制的符号 hash，就等于“新加了一个槽位”，
并且可以放在任意两层之间、沿用任意一个原版槽位当帧的矩阵（甚至自定义矩阵）。

用法:
  python patch_anim.py --in reference/anim_idles_default_anim.bytes \
      --out work/kanim/whale_parts/anim_idles_whale.bytes \
      --add head_901=snapto_headshape@after:pelvis
"""
import argparse, math, os, struct
from kanimtool.parser import Parser

ROOT = r"D:\aiwork\queyang\AiMascotDupes"

# 与 build_parts.py 相同的画布->根空间映射：root_x = s*(cx-CX0), root_y = s*(cy-GY)+GROUND
S_SCALE, CX0, GY, GROUND = 0.46, 345.0, 810.0, 11.0


def m3(mat):
    """anim 里存的 [m00,m10,m01,m11,m02,m12] -> 3x3 齐次矩阵 (行主序)"""
    import numpy as np
    m00, m10, m01, m11, m02, m12 = mat
    return np.array([[m00, m01, m02], [m10, m11, m12], [0.0, 0.0, 1.0]])


def to_mat(M):
    return [float(M[0, 0]), float(M[1, 0]), float(M[0, 1]), float(M[1, 1]), float(M[0, 2]), float(M[1, 2])]


def rot_about(S, ang):
    """绕根空间点 S 旋转 ang（弧度）的齐次矩阵：v' = S + R(a)(v-S)"""
    import numpy as np
    c, s = math.cos(ang), math.sin(ang)
    Sx, Sy = S
    return np.array([[c, -s, Sx - c * Sx + s * Sy], [s, c, Sy - s * Sx - c * Sy], [0.0, 0.0, 1.0]])


def sdbm_lower(s: str) -> int:
    MASK = 0xFFFF_FFFF
    h = 0
    for ch in s.lower():
        h = (ord(ch) + (h << 6) + (h << 16) - h) & MASK
    return (h ^ 0x8000_0000) - 0x8000_0000


def kstr(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<i", len(b)) + b


class Reader:
    def __init__(self, buf): self.b = buf; self.p = 0
    def i(self): v = struct.unpack_from("<i", self.b, self.p)[0]; self.p += 4; return v
    def f(self): v = struct.unpack_from("<f", self.b, self.p)[0]; self.p += 4; return v
    def s(self):
        n = self.i(); b = self.b[self.p:self.p + n]; self.p += n; return b.decode("utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--add", action="append", default=[],
                    help="newsymbol=template@after:anchor  或  newsymbol=template@before:anchor")
    ap.add_argument("--add-arm", action="append", default=[],
                    help="自定义矩阵的独立臂槽位: newsymbol=L|R@before|after:anchor。"
                         "每帧矩阵 = Δ躯干(相对第0帧) ∘ 绕肩点S旋转(该侧上臂摆角相对第0帧的变化)。"
                         "肩点 S 用 --pivot-L / --pivot-R 以画布坐标给出。")
    ap.add_argument("--pivot-L", default="240,486", help="左肩旋转点(画布坐标 cx,cy)")
    ap.add_argument("--pivot-R", default="447,485", help="右肩旋转点(画布坐标 cx,cy)")
    ap.add_argument("--body-sym", default="torso", help="提供躯干整体位移/微转的模板符号(默认 torso)")
    ap.add_argument("--arm-sym", default="arm_sleeve", help="提供摆角信号的模板符号(默认 arm_sleeve)")
    ap.add_argument("--anim", default=None, help="只处理指定 clip（默认全部 clip 都加）")
    ap.add_argument("--only-clip", action="store_true", help="只保留 --anim 指定的 clip，其它 clip 丢弃")
    a = ap.parse_args()

    rd = Reader(open(a.src, "rb").read())
    assert rd.b[:4] == b"ANIM"
    rd.p = 4
    version = rd.i(); u1 = rd.i(); u2 = rd.i(); n_anim = rd.i()
    anims = []
    for _ in range(n_anim):
        name = rd.s(); root = rd.i(); rate = rd.f(); nf = rd.i()
        frames = []
        for _ in range(nf):
            bbox = [rd.f() for _ in range(4)]; ne = rd.i(); elems = []
            for _ in range(ne):
                sym = rd.i(); fr = rd.i(); u4 = rd.i(); u5 = rd.i()
                alpha = [rd.f() for _ in range(4)]
                mat = [rd.f() for _ in range(6)]     # m00,m10,m01,m11,m02,m12 (读取顺序)
                u6 = rd.f()
                elems.append(dict(sym=sym, fr=fr, u4=u4, u5=u5, alpha=alpha, mat=mat, u6=u6))
            frames.append(dict(bbox=bbox, elems=elems))
        anims.append(dict(name=name, root=root, rate=rate, frames=frames))
    u7 = rd.i(); ns = rd.i(); strings = []
    for _ in range(ns):
        h = rd.i(); strings.append((h, rd.s()))
    assert rd.p == len(rd.b), (rd.p, len(rd.b))

    name_of = {h: s for h, s in strings}
    # 解析 --add 规则
    rules = []
    for spec in a.add:
        newsym, rest = spec.split("=", 1)
        tmpl, place = rest.split("@", 1)
        where, anchor = place.split(":", 1)
        rules.append(dict(new=newsym, new_hash=sdbm_lower(newsym), tmpl=tmpl, where=where, anchor=anchor))
        if sdbm_lower(newsym) not in name_of:
            strings.append((sdbm_lower(newsym), newsym))

    arm_rules = []
    for spec in a.add_arm:
        newsym, rest = spec.split("=", 1)
        side, place = rest.split("@", 1)
        where, anchor = place.split(":", 1)
        cx, cy = [float(v) for v in (a.pivot_L if side == "L" else a.pivot_R).split(",")]
        S = (S_SCALE * (cx - CX0), S_SCALE * (cy - GY) + GROUND)
        arm_rules.append(dict(new=newsym, new_hash=sdbm_lower(newsym), side=side, where=where,
                              anchor=anchor, S=S))
        if sdbm_lower(newsym) not in name_of:
            strings.append((sdbm_lower(newsym), newsym))

    import numpy as _np

    def pick(elems, nm, sign=None):
        for e in elems:
            if name_of.get(e["sym"]) != nm:
                continue
            det = e["mat"][0] * e["mat"][3] - e["mat"][2] * e["mat"][1]
            if sign is not None and (det > 0) != (sign > 0):
                continue
            return e
        return None

    def pick_nth(elems, nm, k):
        # 第 k 个同名元素。固定按出现序号区分左右（第1个=左槽，第2个=右槽），
        # 因为转身/抬臂的 pose 里 det 符号会翻转，不能拿 det 正负当左右判据。
        lst = [e for e in elems if name_of.get(e["sym"]) == nm]
        return lst[k] if k < len(lst) else None

    def phys_angle(mat):
        # 肢体在根空间里的“物理朝向角”。det<0 表示素材被镜像绘制，此时局部 +x 方向反了，
        # 要 +pi 校正；这样镜像翻转的相邻帧角度保持连续，不会突然跳 180°。
        det = mat[0] * mat[3] - mat[2] * mat[1]
        ang = math.atan2(mat[1], mat[0])
        return ang + (0.0 if det > 0 else math.pi)

    for anim in anims:
        if a.anim and anim["name"] != a.anim:
            continue
        # 自定义臂：先取第0帧基准（原版矩阵），再逐帧算增量
        arm_state = None
        if arm_rules and anim["frames"]:
            f0 = anim["frames"][0]["elems"]
            tb0 = pick(f0, a.body_sym)   # 躯干元素不管镜像与否，取首个
            sig0 = {sd: pick_nth(f0, a.arm_sym, 0 if sd == "L" else 1) for sd in ("L", "R")}
            if tb0 is not None and all(v is not None for v in sig0.values()):
                arm_state = dict(Tb0=m3(tb0["mat"]),
                                 th0={sd: phys_angle(e["mat"]) for sd, e in sig0.items()})
            else:
                print(f"[skip-arm] {anim['name']}: 第0帧缺 {a.body_sym}/{a.arm_sym} 模板，该 clip 不加自定义臂")
        for fr in anim["frames"]:
            elems = fr["elems"]
            if arm_state is not None:
                tb = pick(elems, a.body_sym)
                for r in arm_rules:
                    sg = pick_nth(elems, a.arm_sym, 0 if r["side"] == "L" else 1)
                    if tb is None or sg is None:
                        print(f"[skip-arm] {anim['name']}: 缺 {a.body_sym}/{a.arm_sym}，该帧不加 {r['new']}")
                        continue
                    dth = phys_angle(sg["mat"]) - arm_state["th0"][r["side"]]
                    dth = math.atan2(math.sin(dth), math.cos(dth))     # 归一化到 (-pi,pi]
                    d_body = m3(tb["mat"]) @ _np.linalg.inv(arm_state["Tb0"])
                    N = d_body @ rot_about(r["S"], dth)
                    ne = dict(sg)
                    ne["sym"] = r["new_hash"]; ne["fr"] = 0
                    ne["alpha"] = [1.0, 1.0, 1.0, 1.0]
                    ne["mat"] = to_mat(N)
                    idx = next((i for i, e in enumerate(elems) if name_of.get(e["sym"]) == r["anchor"]), None)
                    if idx is None:
                        print(f"[skip-arm] {anim['name']}: 锚点 {r['anchor']} 不在帧元素里，该帧不加 {r['new']}")
                        continue
                    elems.insert(idx + 1 if r["where"] == "after" else idx, ne)
            for r in rules:
                tmpl = None
                for e in elems:
                    if name_of.get(e["sym"]) == r["tmpl"]:
                        tmpl = e; break
                if tmpl is None:
                    print(f"[skip] {anim['name']}: 模板符号 {r['tmpl']} 不在帧元素里，该 clip 不插入")
                    continue
                ne = dict(tmpl); ne["sym"] = r["new_hash"]
                idx = None
                for i, e in enumerate(elems):
                    if name_of.get(e["sym"]) == r["anchor"]:
                        idx = i
                if idx is None:
                    print(f"[skip] {anim['name']}: 锚点 {r['anchor']} 不在帧元素里，该帧不插入")
                    continue
                pos = idx + 1 if r["where"] == "after" else idx
                elems.insert(pos, ne)

    if a.only_clip and a.anim:
        anims = [an for an in anims if an["name"] == a.anim]

    out = bytearray()
    out += b"ANIM" + struct.pack("<iiii", version, u1, u2, len(anims))
    for an in anims:
        out += kstr(an["name"]) + struct.pack("<ifi", an["root"], an["rate"], len(an["frames"]))
        for fr in an["frames"]:
            out += struct.pack("<4fi", *fr["bbox"], len(fr["elems"]))
            for e in fr["elems"]:
                out += struct.pack("<iiii", e["sym"], e["fr"], e["u4"], e["u5"])
                out += struct.pack("<4f", *e["alpha"])
                out += struct.pack("<6f", *e["mat"])
                out += struct.pack("<f", e["u6"])
    out += struct.pack("<i", u7) + struct.pack("<i", len(strings))
    for h, s in strings:
        out += struct.pack("<i", h) + kstr(s)

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    open(a.out, "wb").write(out)
    # 校验：能被原来的 parser 正常读回
    g = Parser().parse_anim(bytes(out))
    names = [an.name for an in g.animations]
    print(f"[ok] {a.out}: {len(out)}B anims={len(names)} ({names[:3]}...)")
    for an in g.animations[:1]:
        el = [g.strings.get(e.symbol) for e in an.frames[0].elements]
        print(" frame0 元素顺序:", el)


if __name__ == "__main__":
    main()