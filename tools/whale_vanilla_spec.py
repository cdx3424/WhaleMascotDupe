# -*- coding: utf-8 -*-
"""原版流程（vanilla flow）规格表。

思路：不再自造符号/不用 whale_rig 改 anim。直接把 body_comp_default 的符号名、序列帧槽位号、
bounds(枢轴/尺寸) 原样搬过来，只把贴图换成鲸鱼娘的；我们的 build 在 BuildRegistry 里后加载，
同名(同哈希)符号自动覆盖原版符号，anim 字节一个都不改 -> 398 个动作全部原生驱动。

本文件集中定义：要接管的符号清单（中文名/阶段/绘制提示/是否可留空），以及槽位扫描工具。
"""
import os
import collections

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
REF = os.path.join(ROOT, "reference")
VANILLA_BUILD = os.path.join(REF, "body_comp_default_build.bytes")
VANILLA_ATLAS = os.path.join(REF, "body_comp_default_0.png")
SRC_ANIMS = os.path.join(ROOT, "work", "anims_src")
WHALE_SRC = os.path.join(ROOT, "work", "art", "whale_src")
MANIFEST = os.path.join(WHALE_SRC, "manifest.json")
K = 0.5            # 1 局部单位 = 2 贴图像素（= 原版图集像素密度的 4 倍，与原 whale_parts 一致）
SHEET_BG = (0, 255, 0)      # 空白画布 sheet 的"绿幕"底色（build 时会自动抠掉这个颜色）
GUIDE_BG = (40, 44, 52)     # 底稿 guide 的底色

# phase: 1=身体(先画) 2=头脸 3=可选
# optional=True 的符号允许整张不画（不画->用原版占位；也可在 build 时 --blank 留空）
SYMBOLS = [
    # ---------------- 第一阶段：身体 ----------------
    dict(name="torso", cn="躯干", phase=1, hint=(
        "原版=粉色上衣方块(胸到胯)。鲸鱼版=上衣+领结/躯干。整块贴图都在枢轴(腰点)上方，"
        "下缘会被 pelvis/belt 压住。16 格是同一件衣服在不同弯腰/扭转姿势下的画法，照 guide 的轮廓画。")),
    dict(name="belt", cn="腰带", phase=1, hint=(
        "原版=黄色腰带+圆扣。鲸鱼版=腰带/围裙带/腰间装饰；不想要可以告诉我留空。17 格。")),
    dict(name="pelvis", cn="胯/内裤", phase=1, hint=(
        "原版=黑色底裤形状(上缘凹弧)。鲸鱼版=内裤+大腿根；它负责盖住远侧腿、被近侧腿压。16 格。")),
    dict(name="skirt", cn="裙摆", phase=1, optional=True, hint=(
        "原版=绿色裙摆。鲸鱼版=围裙/裙摆（后续加衣服再画）；现在先留空即可，不画我会按透明处理。16 格。")),
    dict(name="leg_skin", cn="腿·底色层", phase=1, hint=(
        "原版=白色腿条(在 leg 下面)。鲸鱼版=整条腿的皮肤/白袜底色。4 格：0 直腿下垂、1 迈步/抬腿、2 跪/蹲折腿、3 并拢伸直。")),
    dict(name="leg", cn="腿·外层", phase=1, hint=(
        "原版=黑色外轮廓(压在 leg_skin 上面)。鲸鱼版=袜子/腿部外层或描边；形状照 guide，4 格同上。")),
    dict(name="foot", cn="鞋", phase=1, hint=(
        "原版=黑鞋(盖在最上层)。鲸鱼版=小鞋/脚。4 格，随腿型(0 站、1 迈、2 跪、3 并拢)。")),
    dict(name="arm_upper", cn="上臂·皮肤层", phase=1, hint=(
        "原版=肤色整条手臂(最底层)。鲸鱼版=胳膊皮肤。8 格：0-2 自然下垂/摆动(短臂)，3-7 伸直长臂(上举/前伸/够东西)。")),
    dict(name="arm_sleeve", cn="上臂·袖子层", phase=1, hint=(
        "原版=袖子(压在 arm_upper 上，形状相同)。鲸鱼版=藏蓝分离袖套的上半段。8 格同 arm_upper。")),
    dict(name="arm_lower", cn="前臂·皮肤层", phase=1, hint=(
        "原版=前臂肤色块。鲸鱼版=前臂/手腕皮肤。3 格：0 常规、1 收拢/握拳向、2 极少用。")),
    dict(name="arm_lower_sleeve", cn="前臂·袖子层", phase=1, hint=(
        "原版=前臂袖层(压在 arm_lower 上)。鲸鱼版=袖套下半段。3 格。")),
    dict(name="cuff", cn="袖口", phase=1, hint=(
        "原版=袖口环(最上层)。鲸鱼版=白色荷叶边袖口。3 格。")),
    dict(name="hand_paint", cn="手", phase=1, optional=True, hint=(
        "原版=各种手势(56 格：张开/握拳/指/捏/端东西/摊手…)。鲸鱼版=Q版小手。"
        "最少先画 #0 自然手、#1 握拳/侧手、#2 常用手 三格就能跑多数动作，其余可暂用原版占位慢慢补。")),
    dict(name="neck", cn="脖子", phase=1, hint=(
        "原版=颈部(黄褐色领口块)。鲸鱼版=脖子+领口。2 格：正面/侧。")),
    dict(name="necklace", cn="项链", phase=1, optional=True, hint=(
        "原版=金色项链。鲸鱼版=项圈/领结链；不要可留空。2 格。")),
    # ---------------- 第二阶段：头与表情 ----------------
    dict(name="snapto_headshape", cn="头/脸底", phase=2, hint=(
        "原版=整颗头(不含眼嘴)。4 格：0 常规、1 微侧/低头、2 另一侧、3 惊讶拉长。"
        "鲸鱼版=头+脸底+耳鳍，别画眼睛嘴巴(它们走独立图层)。这一格最大(约 346x432 px)。")),
    dict(name="snapto_hair", cn="前发/刘海", phase=2, hint=(
        "原版=粉色刘海+鬓发(3 格摆动，压在眼睛上面、嘴巴下面)。鲸鱼版=蓝色刘海+两侧发。")),
    dict(name="snapto_eyes", cn="眼睛(表情)", phase=2, optional=True, hint=(
        "原版=眼睛表情 43 格(睁、闭、笑眼、怒、晕、>$<、哭、心…)。鲸鱼版照 guide 逐格画。"
        "至少先画 #0 睁眼、#18 闭眼/用力，其余可先原版占位。")),
    dict(name="snapto_mouth", cn="嘴(表情)", phase=2, optional=True, hint=(
        "原版=嘴巴表情 50 格(微笑、张嘴、嚼、咳、喊、O…)。鲸鱼版照 guide 逐格画。"
        "至少先画 #0 闭嘴微笑、#2/#3 常见、#8 小张嘴，其余可先原版占位。")),
    dict(name="snapto_hat_hair", cn="发箍/帽带", phase=2, optional=True, hint=(
        "原版=紫色帽带弧条(3 格)。鲸鱼版=发箍。")),
    dict(name="snapto_hat", cn="发饰顶", phase=2, optional=True, hint=(
        "原版=绿色小帽/呆毛(3 格)。鲸鱼版=鲸鱼小发饰。")),
    dict(name="snapto_goggles", cn="护目镜", phase=2, optional=True, hint=(
        "原版=绿色护目镜(3 格)。鲸鱼版可不画(留空)；要画就画鲸鱼小眼镜/耳机。")),
    dict(name="snapto_neck", cn="脖子小块", phase=2, optional=True, hint=(
        "原版=红色颈部小块(3 格)。鲸鱼版可留空，或画一小块颈部肤色填缝。")),
    dict(name="snapto_chest", cn="背后大件(原版背包)", phase=2, hint=(
        "原版=粉红背包，画在全身最后面(最底层)。鲸鱼版=背后长卷发+鲸尾！只有 1 格，268x276 px。")),
    # ---------------- 第三阶段：可选 ----------------
    dict(name="snapto_hair_always", cn="前发·常驻变体", phase=3, optional=True, hint=(
        "21 个动作用到，2 格(原版 3 格)，同 snapto_hair 的头发；画好 snapto_hair 后可复制一份过来，不画则用原版占位。")),
]

# 默认不接管、保留原版贴图的符号（说明用）：
KEEP_VANILLA = ["snapto_headfx", "snapto_cheek", "snapto_rgthand", "snapto_pivot"]


def scan_used_slots(parser=None):
    """扫描 work/anims_src 全部 anim，返回 {symbol: [实际生效的槽位号...]}（越界帧号钳到末帧）"""
    from kanimtool.parser import Parser
    if parser is None:
        parser = Parser()
    gb, _atlas, syms = load_vanilla(parser)
    names = {s["name"] for s in SYMBOLS if s["name"] in syms}
    seqlens = {nm: len(syms[nm].sequence) for nm in names}
    use = {k: set() for k in names}
    for fn in sorted(os.listdir(SRC_ANIMS)):
        if not fn.endswith(".bytes"):
            continue
        try:
            g = parser.parse_anim(open(os.path.join(SRC_ANIMS, fn), "rb").read())
        except Exception:
            continue
        for an in g.animations:
            for fr in an.frames:
                for e in fr.elements:
                    nm = g.strings.get(e.symbol)
                    if nm in use:
                        use[nm].add(min(e.frame, seqlens[nm] - 1))
    return {k: sorted(v) for k, v in use.items()}


def load_vanilla(parser=None):
    """返回 (build, atlas_image, {symname: Symbol})"""
    from kanimtool.parser import Parser
    from PIL import Image
    if parser is None:
        parser = Parser()
    gb = parser.parse_build(open(VANILLA_BUILD, "rb").read())
    atlas = Image.open(VANILLA_ATLAS).convert("RGBA")
    syms = {gb.strings.get(s.hash): s for s in gb.symbols}
    return gb, atlas, syms


def vanilla_crop(atlas, frame, out_w, out_h):
    """从原版图集裁出某帧并放大到 (out_w, out_h) px（占位用）。"""
    from PIL import Image
    W, H = atlas.size
    u0, v0, u1, v1 = frame.uvbox
    x0, y0 = int(round(u0 * W)), int(round(v0 * H))
    x1, y1 = int(round(u1 * W)), int(round(v1 * H))
    if x1 <= x0:
        x1 = x0 + 1
    if y1 <= y0:
        y1 = y0 + 1
    cr = atlas.crop((x0, y0, x1, y1))
    return cr.resize((out_w, out_h), Image.Resampling.LANCZOS)

