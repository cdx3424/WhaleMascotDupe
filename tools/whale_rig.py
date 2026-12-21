# -*- coding: utf-8 -*-
"""给任意原版 dupe anim 数据套上我们的新槽位（关节锚点版）。

核心思路（先用原版骨架量出关节轨迹，再把我们 Q 版部件的“衔接点”钉在原版关节上）：
  - 原版各关节在 idle f0 的画布坐标（704x832 画布，见 joints_report.py）：
      neck (335,410 我们的脖子衔接点) ；肩 L(250,470) R(424,468)；腕 L(125.4,559.3) R(521.6,556.6)；髋 L(255,710) R(373.4,723)
  - 每帧用原版对应元素的位移 ΔT / 角度 Δθ / 缩放 k，绕【我们素材自己的衔接点】做刚体变换，
    这样肢体旋转轴心就在部件接缝上，不会脱开：
      head_901 / hairback_901 : 跟 snapto_headshape 的 ΔT/Δθ/k，绕我们的脖子点（可选 turned 再加 8° 侧头）
      eyes_901 / mouth_901    : 跟头矩阵，序列帧由原版 snapto_eyes / snapto_mouth 决定
      armU*/armF*             : 上臂绕肩点跟 arm_sleeve；前臂腕点钉在上臂末端、朝向跟 arm_lower
      leg（原版 leg 元素矩阵原地改写）: 左右腿各自绕自己的髋点跟 leg#0/#1 的 ΔT/Δθ/k
"""
import math, os, struct
import numpy as np

S_SCALE, CX0, GY, GROUND = 0.46, 345.0, 810.0, 11.0
IDLE_ANIM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work", "anims_src", "anim_idles_default_anim.bytes")


def sdbm_lower(s: str) -> int:
    MASK = 0xFFFF_FFFF
    h = 0
    for ch in s.lower():
        h = (ord(ch) + (h << 6) + (h << 16) - h) & MASK
    return (h ^ 0x8000_0000) - 0x8000_0000


def kstr(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<i", len(b)) + b


class _Rd:
    def __init__(self, buf): self.b = buf; self.p = 0
    def i(self): v = struct.unpack_from("<i", self.b, self.p)[0]; self.p += 4; return v
    def f(self): v = struct.unpack_from("<f", self.b, self.p)[0]; self.p += 4; return v
    def s(self):
        n = self.i(); b = self.b[self.p:self.p + n]; self.p += n; return b.decode("utf-8", "replace")


def _m3(mat):
    """raw anim 矩阵 [m00,m10,m01,m11,m02,m12] -> 3x3"""
    m00, m10, m01, m11, m02, m12 = mat
    return np.array([[m00, m01, m02], [m10, m11, m12], [0.0, 0.0, 1.0]])


def _to_mat(M):
    return [float(M[0, 0]), float(M[1, 0]), float(M[0, 1]), float(M[1, 1]), float(M[0, 2]), float(M[1, 2])]


def _rot_about(S, ang):
    c, s = math.cos(ang), math.sin(ang)
    Sx, Sy = S
    return np.array([[c, -s, Sx - c * Sx + s * Sy], [s, c, Sy - s * Sx - c * Sy], [0.0, 0.0, 1.0]])


def _scale_about(S, k):
    Sx, Sy = S
    return np.array([[k, 0.0, Sx - k * Sx], [0.0, k, Sy - k * Sy], [0.0, 0.0, 1.0]])


def _trans(tx, ty):
    return np.array([[1.0, 0.0, tx], [0.0, 1.0, ty], [0.0, 0.0, 1.0]])


def _pivot(cx, cy):
    return (S_SCALE * (cx - CX0), S_SCALE * (cy - GY) + GROUND)


# ---- 我们 Q 版素材的衔接点（画布坐标，由素材 alpha 边缘量得）----
NECK_ANCHOR = (335.0, 410.0)      # 头部底边中点 / 躯干领口
# 头部规则：(新符号, 模板(矩阵来源), 位置, 锚点兜底列表)
HEAD_RULES = [
    ("head_901", "snapto_headshape", "after", ["neck", "snapto_headshape", "pelvis"]),
    ("hairback_901", "snapto_headshape", "after", ["snapto_pivot", "pelvis"]),
]
# 表情层规则：(新符号, 原版表情符号(取序列帧号), 帧号映射, 默认帧)
FACE_RULES = [
    ("eyes_901", "snapto_eyes", {18: 1}, 0),                 # 0=睁眼(原图) 1=用力闭眼 ><
    ("mouth_901", "snapto_mouth", {37: 3, 38: 3, 39: 3}, 2),  # 2=闭嘴小微笑（平时） 3=小张嘴咳嗽（用力段）
]
# 手臂：按原版两段骨骼——上臂(arm_upper/arm_sleeve 同一根肩骨) 驱动肤色胶囊；前臂(arm_lower 骨) 驱动袖子+手，
# 绕肘点 elbow 相对上臂弯折；肘点跟随上臂末端保证始终连着
ARM_RULES = [
    dict(side="L", upper="armUL_901", fore="armFL_901", hand_sym="handL_901", shoulder=(241.0, 472.0), elbow=(211.0, 499.0), hand=(116.0, 582.0), nth=0),
    dict(side="R", upper="armUR_901", fore="armFR_901", hand_sym="handR_901", shoulder=(423.0, 479.0), elbow=(450.0, 509.0), hand=(552.0, 580.0), nth=1),
]
ARM_NAMES = ["armUL_901", "armUR_901", "armFL_901", "armFR_901"]
# 腿规则：髋点 = 15.png 大腿根（内裤下沿）；右腿改写成独立符号 legR_901
LEG_RULES = [
    dict(side="L", hip=(272.0, 624.0), nth=0, ours="leg_901", kneel=(404.0, 700.0)),
    dict(side="R", hip=(383.0, 626.0), nth=1, ours="legR_901", kneel=(519.0, 705.0)),
]
# 跪姿帧贴图打包用的原版 bury f20 腿骨矩阵（raw 顺序 [m00,m10,m01,m11,m02,m12]）
KNEEL_REF = {
    "L": [0.99, 0.55, -0.41, 0.77, 34.27, -31.45],
    "R": [1.08, 0.35, -0.09, 0.66, 76.07, -26.16],
}
NEW_NAMES = [r[0] for r in HEAD_RULES] + [r[0] for r in FACE_RULES] + ARM_NAMES + ["handL_901", "handR_901", "leg_901", "legR_901"]

# 轻微“侧头”附加矩阵（仅 apply_rig(..., turned=True) 的动作启用）
TURNED_DEG = 8.0
TURNED_SHIFT_ROOT = (-4.0, 0.0)


def _head_tilt_E():
    return _trans(*TURNED_SHIFT_ROOT) @ _rot_about(_pivot(*NECK_ANCHOR), math.radians(TURNED_DEG))


_BIND = None


def _load_bindings():
    """从 idle_default f0 取 build_parts 打包时用的绑定矩阵：snapto_headshape / leg#0 / leg#1（raw 6f 矩阵）。"""
    global _BIND
    if _BIND is not None:
        return _BIND
    rd = _Rd(open(IDLE_ANIM, "rb").read())
    rd.p = 4
    rd.i(); rd.i(); rd.i()
    n_anim = rd.i()
    anims = {}
    for _ in range(n_anim):
        name = rd.s(); rd.i(); rd.f(); nf = rd.i()
        frames = []
        for _ in range(nf):
            rd.f(); rd.f(); rd.f(); rd.f()
            ne = rd.i(); elems = []
            for _ in range(ne):
                sym = rd.i(); rd.i(); rd.i(); rd.i()
                rd.f(); rd.f(); rd.f(); rd.f()
                mat = [rd.f() for _ in range(6)]
                rd.f()
                elems.append((sym, mat))
            frames.append(elems)
        anims[name] = frames
    # 跳字符串表（不需要名字，用定长顺序 hardcode？还是读一下）
    rd.i(); ns = rd.i(); strings = {}
    for _ in range(ns):
        h = rd.i(); strings[h] = rd.s()
    fr0 = anims["idle_default"][0]
    out = {}
    for sym, mat in fr0:
        nm = strings.get(sym)
        out.setdefault(nm, []).append(mat)
    hp_list = out.get("hand_paint", [])
    _BIND = dict(head=_m3(out["snapto_headshape"][0]),
                 leg0=_m3(out["leg"][0]), leg1=_m3(out["leg"][1]),
                 handL=_m3(hp_list[0]) if len(hp_list) > 0 else None,
                 handR=_m3(hp_list[1]) if len(hp_list) > 1 else None)
    return _BIND


def _m23(mat):
    # 原版元素矩阵 raw6 顺序为 [m00,m10,m01,m11,m02,m12] -> 线性部分 [[m00,m01],[m10,m11]]
    m00, m10, m01, m11, _tx, _ty = mat
    return [[m00, m01], [m10, m11]]


def _rigid_step(T0, th0, s0, mat):
    """由原版元素矩阵算 ΔT / Δθ / 缩放比 k。"""
    dT = (mat[4] - T0[0], mat[5] - T0[1])
    s = math.hypot(mat[0], mat[1])
    return dT, math.atan2(mat[1], mat[0]) - th0, (s / s0 if s0 else 1.0)


def apply_rig(data: bytes, body_sym="torso", arm_sym="arm_sleeve", lower_sym="arm_lower", turned=False):
    rd = _Rd(data)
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
                mat = [rd.f() for _ in range(6)]
                u6 = rd.f()
                elems.append(dict(sym=sym, fr=fr, u4=u4, u5=u5, alpha=alpha, mat=mat, u6=u6))
            frames.append(dict(bbox=bbox, elems=elems))
        anims.append(dict(name=name, root=root, rate=rate, frames=frames))
    u7 = rd.i(); ns = rd.i(); strings = []
    for _ in range(ns):
        h = rd.i(); strings.append((h, rd.s()))
    assert rd.p == len(rd.b), (rd.p, len(rd.b))

    name_of = {h: s for h, s in strings}
    for nm in NEW_NAMES:
        if sdbm_lower(nm) not in name_of:
            strings.append((sdbm_lower(nm), nm))
            name_of[sdbm_lower(nm)] = nm

    bind = _load_bindings()
    stats = dict(frames=0, arms=0, heads=0, faces=0, legs=0, misses={})

    def pick(elems, nm):
        for e in elems:
            if name_of.get(e["sym"]) == nm:
                return e
        return None

    def pick_nth(elems, nm, k):
        lst = [e for e in elems if name_of.get(e["sym"]) == nm]
        return lst[k] if k < len(lst) else None

    def phys_angle(mat):
        det = mat[0] * mat[3] - mat[2] * mat[1]
        ang = math.atan2(mat[1], mat[0])
        return ang + (0.0 if det > 0 else math.pi)

    def _rs_angle(D):
        # D 为 2x2 旋转*等比缩放矩阵：提出旋转角与缩放
        ang = math.atan2(D[1][0] - D[0][1], D[0][0] + D[1][1])
        sc = math.sqrt(abs(D[0][0] * D[1][1] - D[0][1] * D[1][0]))
        return ang, sc

    def _m2inv(D):
        det = D[0][0] * D[1][1] - D[0][1] * D[1][0]
        return [[D[1][1] / det, -D[0][1] / det], [-D[1][0] / det, D[0][0] / det]]

    def _m2mul(A, B):
        return [[A[0][0] * B[0][0] + A[0][1] * B[1][0], A[0][0] * B[0][1] + A[0][1] * B[1][1]],
                [A[1][0] * B[0][0] + A[1][1] * B[1][0], A[1][0] * B[0][1] + A[1][1] * B[1][1]]]

    def wrap(a):
        return math.atan2(math.sin(a), math.cos(a))

    def pick_arm(elems, nm, side):
        # 原版同帧里左右臂元素的列表顺序可能随层级重排而交换，按 tx 从小到大稳定区分左(0)/右(1)
        lst = [e for e in elems if name_of.get(e["sym"]) == nm]
        if not lst:
            return None
        lst = sorted(lst, key=lambda e: e["mat"][4])
        return lst[0 if side == "L" else 1] if len(lst) > 1 else None

    def find_anchor(elems, anchors):
        for an in anchors:
            idx = next((i for i, e in enumerate(elems) if name_of.get(e["sym"]) == an), None)
            if idx is not None:
                return idx
        return None

    def insert_by_anchor(elems, ne, where, anchors):
        for an in anchors:
            idx = None
            if where == "after":
                for i, e in enumerate(elems):
                    if name_of.get(e["sym"]) == an:
                        idx = i
            else:
                idx = next((i for i, e in enumerate(elems) if name_of.get(e["sym"]) == an), None)
            if idx is not None:
                elems.insert(idx + 1 if where == "after" else idx, ne)
                return an
        elems.append(ne)
        return None

    for anim in anims:
        frames = anim["frames"]
        if not frames:
            continue
        f0 = frames[0]["elems"]
        # ---- 记录 f0 基准（关节位移/角度/缩放都以 f0 为零点）----
        st = dict(head=None, sides={}, legs={})
        st["torso0"] = _m3(pick(f0, "torso")["mat"]) if pick(f0, "torso") is not None else None
        st["fore_rot"] = {}
        st["wrist"] = {}
        def _axis_ang(m):
            return math.atan2(m[1], m[0])
        if st["torso0"] is not None:
            # 预计算每帧前臂朝向：肘点随躯干刚性移动，前臂指向原版手掌 hand_paint 的目标位置。
            # 原版 bury 的躯干会大幅位移/起伏，之前直接把 arm_sleeve/arm_lower 的世界增量套在固定肩肘锚点上，
            # 导致手臂脱离身体；这里改为“挂在躯干上 + 指向手掌目标”。
            for rule in ARM_RULES:
                side = rule["side"]
                E3 = np.array([*_pivot(*rule["elbow"]), 1.0])
                H0 = np.array([*_pivot(*rule["hand"]), 1.0])
                v0 = (H0 - E3)[:2]
                a0 = math.atan2(v0[1], v0[0])
                rots, oks = [], []
                for ff in frames:
                    tp = pick(ff["elems"], "torso")
                    hp = pick_arm(ff["elems"], "hand_paint", side)
                    if tp is None or hp is None:
                        rots.append(0.0); oks.append(False); continue
                    B = _m3(tp["mat"]) @ np.linalg.inv(st["torso0"])
                    Ep = (B @ E3)[:2]
                    vt = np.array([hp["mat"][4], hp["mat"][5]]) - Ep
                    if math.hypot(vt[0], vt[1]) / S_SCALE < 20.0:
                        rots.append(0.0); oks.append(False); continue
                    rots.append(wrap(math.atan2(vt[1], vt[0]) - a0)); oks.append(True)
                # 手势目标穿过肘点的极近帧（方向抖动）用相邻帧角度线性插值
                for i in range(len(rots)):
                    if not oks[i]:
                        p = next((j for j in range(i - 1, -1, -1) if oks[j]), None)
                        q = next((j for j in range(i + 1, len(rots)) if oks[j]), None)
                        if p is None and q is None: rots[i] = 0.0
                        elif p is None: rots[i] = rots[q]
                        elif q is None: rots[i] = rots[p]
                        else:
                            while rots[q] - rots[p] > math.pi: rots[q] -= 2 * math.pi
                            while rots[q] - rots[p] < -math.pi: rots[q] += 2 * math.pi
                            rots[i] = rots[p] + (rots[q] - rots[p]) * (i - p) / (q - p)
                st["fore_rot"][side] = rots
                # 手掌相对前臂的腕部转角（原版 hand_paint 相对 arm_lower 的朝向差，相对 f0）
                hp0 = pick_arm(f0, "hand_paint", side); low0 = pick_arm(f0, lower_sym, side)
                wrel0 = (_axis_ang(hp0["mat"]) - _axis_ang(low0["mat"])) if (hp0 is not None and low0 is not None) else 0.0
                wr = []
                for ff in frames:
                    hpe = pick_arm(ff["elems"], "hand_paint", side); lowe = pick_arm(ff["elems"], lower_sym, side)
                    if hpe is None or lowe is None:
                        wr.append(0.0)
                    else:
                        wr.append(wrap((_axis_ang(hpe["mat"]) - _axis_ang(lowe["mat"])) - wrel0))
                st["wrist"][side] = wr
        hs = pick(f0, "snapto_headshape")
        if hs is not None:
            st["head"] = (hs["mat"][4], hs["mat"][5], phys_angle(hs["mat"]), math.hypot(hs["mat"][0], hs["mat"][1]))
        for rule in ARM_RULES:
            sg = pick_arm(f0, arm_sym, rule["side"])
            low = pick_arm(f0, lower_sym, rule["side"])
            st["sides"][rule["side"]] = dict(
                u=(sg["mat"][4], sg["mat"][5], phys_angle(sg["mat"]), math.hypot(sg["mat"][0], sg["mat"][1])) if sg is not None else None,
                u_lin=_m23(sg["mat"]) if sg is not None else None,
                l_th0=phys_angle(low["mat"]) if low is not None else None,
                l_lin=_m23(low["mat"]) if low is not None else None)
        for rule in LEG_RULES:
            lg = pick_nth(f0, "leg", rule["nth"])
            st["legs"][rule["side"]] = (lg["mat"][4], lg["mat"][5], phys_angle(lg["mat"]), math.hypot(lg["mat"][0], lg["mat"][1])) if lg is not None else None

        for fi, fr in enumerate(frames):
            elems = fr["elems"]
            stats["frames"] += 1
            # 躯干世界变换增量（原版 bury 下跪/起身时躯干整体平移，手臂必须跟着走）
            tp_cur = pick(elems, "torso")
            B_body = (_m3(tp_cur["mat"]) @ np.linalg.inv(st["torso0"])) if (tp_cur is not None and st["torso0"] is not None) else np.eye(3)
            # ---- 头部两层：绕我们脖子点跟原版 snapto_headshape 的位移/角度/缩放 ----
            tm = pick(elems, "snapto_headshape")
            if tm is not None and st["head"] is not None:
                T0x, T0y, th0, s0 = st["head"]
                dT, dth, k = _rigid_step((T0x, T0y), th0, s0, tm["mat"])
                J = _pivot(*NECK_ANCHOR)
                A = _trans(*dT) @ _rot_about(J, dth) @ _scale_about(J, k)
                if turned:
                    A = _head_tilt_E() @ A
                Nh = A @ bind["head"]
                for newsym, tmpl, where, anchors in HEAD_RULES:
                    ne = dict(tm); ne["sym"] = sdbm_lower(newsym); ne["fr"] = 0
                    ne["alpha"] = [1.0, 1.0, 1.0, 1.0]
                    ne["mat"] = _to_mat(Nh)
                    insert_by_anchor(elems, ne, where, anchors)
                    stats["heads"] += 1
            else:
                stats["misses"]["head_shape"] = stats["misses"].get("head_shape", 0) + 1
            # ---- 表情层（跟头矩阵；帧号取自原版 snapto_eyes / snapto_mouth）----
            head_el = pick(elems, "head_901")
            for newsym, tmpl, fmap, fdef in FACE_RULES:
                tm2 = pick(elems, tmpl)
                base_el = head_el if head_el is not None else pick(elems, "snapto_headshape")
                if base_el is None:
                    stats["misses"]["face_" + tmpl] = stats["misses"].get("face_" + tmpl, 0) + 1
                    continue
                our_fr = fmap.get(tm2["fr"], fdef) if tm2 is not None else fdef
                ne = dict(base_el); ne["sym"] = sdbm_lower(newsym); ne["fr"] = our_fr
                ne["alpha"] = [1.0, 1.0, 1.0, 1.0]
                idx = None
                for i, e in enumerate(elems):
                    if name_of.get(e["sym"]) == "head_901":
                        idx = i
                if idx is None:
                    insert_by_anchor(elems, ne, "after", ["neck", "snapto_headshape", "pelvis"])
                else:
                    elems.insert(idx, ne)
                stats["faces"] += 1
            # ---- 左右臂：上臂刚性跟躯干；前臂肘点钉在上臂末端，整根袖子+手转向原版手掌目标 ----
            for rule in ARM_RULES:
                low = pick_arm(elems, lower_sym, rule["side"])
                hp = pick_arm(elems, "hand_paint", rule["side"])
                anchors = ["skirt", "torso", "belt", "pelvis"]
                Nu = None
                E3 = np.array([*_pivot(*rule["elbow"]), 1.0])
                if tp_cur is not None and st["torso0"] is not None:
                    Nu = B_body
                    ne = dict(tp_cur); ne["sym"] = sdbm_lower(rule["upper"]); ne["fr"] = 0
                    ne["alpha"] = [1.0, 1.0, 1.0, 1.0]; ne["mat"] = _to_mat(Nu)
                    # 上臂画在躯干后一层：肩头从躯干边缘后无缝伸出，不叠一条描边在躯干上
                    ti = find_anchor(elems, ["torso"])
                    if ti is None:
                        elems.append(ne)
                    else:
                        elems.insert(ti + 1, ne)
                    stats["arms"] += 1
                else:
                    stats["misses"]["armU_" + rule["side"]] = stats["misses"].get("armU_" + rule["side"], 0) + 1
                if rule.get("fore") and Nu is not None and low is not None:
                    Ep = (Nu @ E3)[:2]
                    E = E3[:2]
                    dth_f = st["fore_rot"][rule["side"]][fi]
                    Nf = _trans(Ep[0] - E[0], Ep[1] - E[1]) @ _rot_about(E, dth_f)
                    ne = dict(low); ne["sym"] = sdbm_lower(rule["fore"]); ne["fr"] = 0
                    ne["alpha"] = [1.0, 1.0, 1.0, 1.0]; ne["mat"] = _to_mat(Nf)
                    insert_by_anchor(elems, ne, "before", ["torso"])
                    stats["arms"] += 1
                    # 手掌单独一层：挂到原版 hand_paint 槽位对应的新符号，位置跟随我们袖子末端（手掌区）
                    if hp is not None and bind.get("handL" if rule["side"] == "L" else "handR") is not None:
                        M0h = bind["handL" if rule["side"] == "L" else "handR"]
                        # 腕部绕我们手掌中心独立旋转（原版 hand_paint 相对前臂的转角），位置仍贴在袖口末端
                        H0 = np.array([*_pivot(*rule["hand"]), 1.0])
                        HC = (Nf @ H0)[:2]
                        wang = st["wrist"][rule["side"]][fi]
                        G_hand = _rot_about(HC, wang) @ Nf
                        hp["sym"] = sdbm_lower(rule["hand_sym"]); hp["fr"] = 0
                        hp["alpha"] = [1.0, 1.0, 1.0, 1.0]
                        hp["mat"] = _to_mat(G_hand @ M0h)
                elif rule.get("fore"):
                    stats["misses"]["armF_" + rule["side"]] = stats["misses"].get("armF_" + rule["side"], 0) + 1
            # ---- 腿：改写原版 leg 元素（左→leg_901 经 MAP，右→legR_901 独立符号）；先右后左，避免改完后序号错位
            for rule in reversed(LEG_RULES):
                lg = pick_nth(elems, "leg", rule["nth"])
                l0 = st["legs"][rule["side"]]
                if lg is None or l0 is None:
                    stats["misses"]["leg_" + rule["side"]] = stats["misses"].get("leg_" + rule["side"], 0) + 1
                    continue
                orig_mat = list(lg["mat"])
                # 跪姿帧(#2, 20.png 素材)：贴图按 bury f20 原版腿骨矩阵打包。运行时保留原版腿骨的位置/旋转，
                # 但丢掉过渡帧(f14/15/57/58)的拉压形变（只做绕髋锚点的刚性旋转+平移），避免腿被拉长
                if lg.get("fr") == 2:
                    mref = _m3(KNEEL_REF[rule["side"]])
                    mcur = _m3(orig_mat)  # whale_rig 内部 mat 就是 raw 顺序 [m00,m10,m01,m11,m02,m12]
                    D = mcur @ np.linalg.inv(mref)
                    th = math.atan2(D[1, 0] - D[0, 1], D[0, 0] + D[1, 1])
                    ax, ay = _pivot(*rule["kneel"])
                    p2 = D @ np.array([ax, ay, 1.0])
                    Wr = _trans(p2[0] - ax, p2[1] - ay) @ _rot_about((ax, ay), th) @ mref
                    lg["mat"] = _to_mat(Wr)
                    lg["sym"] = sdbm_lower(rule["ours"])
                    stats["legs"] += 1
                    continue
                T0x, T0y, th0, s0 = l0
                dT, dth, k = _rigid_step((T0x, T0y), th0, s0, orig_mat)
                if turned:
                    # bury 起身过渡段腿骨在原版里有较大扭转/缩放，Q 版短腿会被拉歪成黑块；只保留位移，不做旋转/缩放
                    dth, k = 0.0, 1.0
                H = _pivot(*rule["hip"])
                A = _trans(*dT) @ _rot_about(H, dth) @ _scale_about(H, k)
                base = bind["leg0"] if rule["nth"] == 0 else bind["leg1"]
                lg["mat"] = _to_mat(A @ base)
                lg["sym"] = sdbm_lower(rule["ours"])   # 左=leg_901(经 MAP 映射) 右=legR_901(直出)
                stats["legs"] += 1
            # ---- 图层顺序：脖子挪到躯干前一层；下胯挪到列表末尾（实测该渲染器“靠前=靠前画/靠后=更靠前”，放末尾才会被躯干盖住）----
            necks = [e for e in elems if name_of.get(e["sym"]) == "neck"]
            if necks:
                elems[:] = [e for e in elems if name_of.get(e["sym"]) != "neck"]
                idx = next((i for i, e in enumerate(elems) if name_of.get(e["sym"]) in ("belt", "torso", "skirt")), len(elems))
                elems[idx:idx] = necks
            # ---- 下肢层序：躯干(前) → 下胯 → 左腿 → 右腿(后)，内裤盖住大腿根、双腿不压躯干 ----
            body_lower = [e for e in elems if name_of.get(e["sym"]) in ("pelvis", "leg_901", "legR_901")]
            if body_lower:
                elems[:] = [e for e in elems if name_of.get(e["sym"]) not in ("pelvis", "leg_901", "legR_901")]
                order = {"pelvis": 0, "leg_901": 1, "legR_901": 2}
                body_lower.sort(key=lambda e: order.get(name_of.get(e["sym"]), 9))
                ti = next((i for i, e in enumerate(elems) if name_of.get(e["sym"]) == "torso"), None)
                ins = (ti + 1) if ti is not None else len(elems)
                elems[ins:ins] = body_lower

    # ---- 手掌与袖子整组放最前层（列表最开头 = 画在最上面）；手掌在袖子之上 ----
            hand_syms = ("handL_901", "handR_901")
            fore_syms = ("armFL_901", "armFR_901")
            hands = [e for e in elems if name_of.get(e["sym"]) in hand_syms]
            fores = [e for e in elems if name_of.get(e["sym"]) in fore_syms]
            if hands or fores:
                elems[:] = [e for e in elems if name_of.get(e["sym"]) not in hand_syms + fore_syms]
                elems[0:0] = hands + fores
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
    return bytes(out), stats