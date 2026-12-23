# -*- coding: utf-8 -*-
"""整理一套可复用的参考 GIF 素材库（中文命名 + 分类目录 + 提示词索引）。

来源：
1. work/gemini_gifs 中已经定稿的中文 GIF（直接复制）
2. work/preview_current/ours 中由已拆分 PNG/kanim 重新渲染的早期动画 webp（合成回 GIF）
3. manifest / 待补动作提示词 中的提示词整理成提示词文档
"""
import os, json, shutil
from pathlib import Path
from PIL import Image

ROOT = Path(r"D:\aiwork\queyang\AiMascotDupes")
GEM = ROOT / "work" / "gemini_gifs"
OURS = ROOT / "work" / "preview_current" / "ours"
OUT = ROOT / "gif_library" / "deepseek"

# (分类目录, 库内中文文件名, 源类型, 源文件, 说明/clip)
ITEMS = [
    # 01 基础移动
    ("01_基础移动", "待机.gif", "webp", "idle_default.webp", "idle_default；早期 3.gif，由已拆分 PNG/kanim 重新合成"),
    ("01_基础移动", "走路.gif", "webp", "walk.webp", "floor_floor_1_0_loop；早期 4.gif，由已拆分 PNG/kanim 重新合成"),
    # 02 攀爬与跳跃
    ("02_攀爬与跳跃", "爬梯.gif", "gif", "爬梯.gif", "loco_ladder / swim_climb 背面爬梯循环"),
    ("02_攀爬与跳跃", "抓杆过渡_站到抓.gif", "gif", "抓杆过渡_站到抓.gif", "floor_ladder / floor_pole 站立→抓杆"),
    ("02_攀爬与跳跃", "抓杆过渡_站到背爬.gif", "gif", "抓杆过渡_站到背爬.gif", "ladder_climb 正面站立→背面爬梯"),
    ("02_攀爬与跳跃", "背面跳_抓梯.gif", "gif", "背面跳_抓梯.gif", "ladder_ladder_1_0/2_0、ladder_pole 等梯子/杆之间背面跳跃"),
    ("02_攀爬与跳跃", "翻越.gif", "gif", "翻越.gif", "loco_jump / swim_trans 翻越与入水出水过渡"),
    ("02_攀爬与跳跃", "下落落地.gif", "gif", "下落落地.gif", "fall_pre / fall_loop / fall_pst / fall_hard_pst"),
    # 04 管道与游泳
    ("04_管道与游泳", "进入运载管道.gif", "gif", "进入运载管道.gif", "tube_launcher / loco_tube / tube_jump 管道进入与漂浮"),
    ("04_管道与游泳", "踩水.gif", "gif", "踩水.gif", "swim_tread 水中踩水/漂浮"),
    ("04_管道与游泳", "游泳.gif", "gif", "游泳.gif", "swim_swim 水平游泳（头朝右，可旋转用于斜向/上下）"),
    # 05 工作与建造
    ("05_工作与建造", "原地建造.gif", "gif", "原地建造.gif", "build_in_place_pre/pst/loop"),
    ("05_工作与建造", "建造_向前.gif", "gif", "建造_向前.gif", "build_fwd 向前远程建造"),
    ("05_工作与建造", "建造_向上.gif", "gif", "建造_向上.gif", "build_up 向上远程建造（斜上复用）"),
    ("05_工作与建造", "建造_向下.gif", "gif", "建造_向下.gif", "build_dn 向下远程建造（斜下复用）"),
    ("05_工作与建造", "向前挖掘.gif", "gif", "向前挖掘.gif", "dig_fwd 及梯子变体"),
    ("05_工作与建造", "向上挖掘.gif", "gif", "向上挖掘.gif", "dig_up 及梯子变体"),
    ("05_工作与建造", "向下挖掘.gif", "gif", "向下挖掘.gif", "dig_dn 及梯子变体；镜像用于斜向下"),
    ("05_工作与建造", "斜向上挖掘.gif", "gif", "斜向上挖掘.gif", "dig_diag_up 及梯子变体"),
    ("05_工作与建造", "拾取东西.gif", "gif", "拾取东西.gif", "pickup_pre/pst 普通拾取及梯子变体"),
    ("05_工作与建造", "放置东西.gif", "gif", "放置东西.gif", "place_pre/pst 普通放置及梯子变体"),
    ("05_工作与建造", "收获.gif", "gif", "收获.gif", "harvest 收获循环"),
    ("05_工作与建造", "操作机器.gif", "gif", "操作机器.gif", "back 背身侧面操作工业机器/面板；街机、地质调谐仪人物部分复用"),
    ("05_工作与建造", "穿装备.gif", "gif", "穿装备.gif", "equip / equip_clothing"),
    # 06 生活起居
    ("06_生活起居", "吃饭.gif", "gif", "吃饭.gif", "eat_floor / eat_table working_pre+pst（脱帽版复用）"),
    ("06_生活起居", "坐着吃.gif", "gif", "坐着吃.gif", "eat_loop / convo_loop 等吃饭循环"),
    ("06_生活起居", "上厕所.gif", "gif", "上厕所.gif", "toilet 正面坐姿，位置偏原点右侧"),
    ("06_生活起居", "憋尿.gif", "gif", "憋尿.gif", "bladder_idle 待机变体"),
    ("06_生活起居", "睡觉_侧躺被子.gif", "gif", "睡觉_侧躺被子.gif", "sleep_bed working_loop；侧躺盖被嘴巴呼吸"),
    ("06_生活起居", "睡觉_仰躺.gif", "gif", "睡觉.gif", "dead_dupe / healing_bed；仰面平躺"),
    ("06_生活起居", "上床.gif", "gif", "上床.gif", "sleep_bed_pre 站立→躺下过渡"),
    ("06_生活起居", "下床.gif", "gif", "下床.gif", "sleep_bed_pst 躺下→起身过渡"),
    ("06_生活起居", "伸懒腰.gif", "gif", "伸懒腰.gif", "morning_stretch 起床伸懒腰"),
    # 07 情绪表达
    ("07_情绪表达", "开心.gif", "gif", "开心.gif", "happy1-8 / highfive / 跳舞复用"),
    ("07_情绪表达", "难过.gif", "gif", "难过.gif", "emote_depressed / fetal / unhappy / 饥饿待机复用"),
    ("07_情绪表达", "生气.gif", "gif", "生气.gif", "kick / break 踢打循环"),
    ("07_情绪表达", "发抖.gif", "gif", "发抖.gif", "warm_default / 寒冷待机变体"),
    # 08 远程拾取与供应
    ("08_远程拾取供应", "拾取_向前.gif", "gif", "拾取_向前.gif", "remote_pickup_fwd 远程拾取向前"),
    ("08_远程拾取供应", "拾取_斜上.gif", "gif", "拾取_斜上.gif", "remote_pickup_diag_up 远程拾取斜上"),
    ("08_远程拾取供应", "拾取_向上.gif", "gif", "拾取_向上.gif", "remote_pickup_up 远程拾取向上"),
    ("08_远程拾取供应", "拾取_斜下.gif", "gif", "拾取_斜下.gif", "remote_pickup_diag_dn 远程拾取斜下"),
    ("08_远程拾取供应", "拾取_向下.gif", "gif", "拾取_向下.gif", "remote_pickup_dn 远程拾取向下"),
    ("08_远程拾取供应", "供应_向前.gif", "gif", "供应_向前.gif", "remote_store_fwd 远程供应向前"),
    ("08_远程拾取供应", "供应_斜上.gif", "gif", "供应_斜上.gif", "remote_store_diag_up 远程供应斜上"),
    ("08_远程拾取供应", "供应_向上.gif", "gif", "供应_向上.gif", "remote_store_up 远程供应向上"),
    ("08_远程拾取供应", "供应_斜下.gif", "gif", "供应_斜下.gif", "remote_store_diag_dn 远程供应斜下"),
    ("08_远程拾取供应", "供应_向下.gif", "gif", "供应_向下.gif", "remote_store_dn 远程供应向下"),
]

# 补充/覆盖提示词（最终版 GIF 实际使用的提示词；没有原始保存的早期动作给出建议提示词）
SUPPLEMENT_PROMPTS = {
    "待机.gif": "生成一个角色待机的 GIF：角色正面朝向画面站在中心，双臂自然放在身体两侧，身体随呼吸轻微起伏，偶尔眨眼，头发和裙摆有轻微摆动，动作轻柔自然、循环流畅。不要出现任何道具和场景物品，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "走路.gif": "生成一个角色原地走路的 GIF：角色全身侧面朝画面右侧，双臂自然前后摆动，双腿交替迈步，身体有轻微上下起伏，步伐轻快自然、循环流畅。不要出现地面、工具和任何场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "爬梯.gif": "生成一个角色背面向上爬梯子的 GIF：角色背对镜头，双手交替向上抓握，双腿交替踩踏向上攀爬，身体贴近竖直方向并有轻微起伏，动作循环流畅。不要出现梯子、工具和任何场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "睡觉_仰躺.gif": "生成一个角色仰面平躺睡觉的 GIF：角色整个身体横向平躺，头朝画面左侧，脚朝画面右侧，仰面朝天，双眼闭合，双手平放在身体两侧，胸口随呼吸轻微起伏，安静睡觉，动作循环流畅。不要出现床、枕头、被子和任何道具场景物品，只要人物。人物在画面正中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面",
    "背面跳_抓梯.gif": "生成一个角色背面抓着梯子向上/向下跳跃的 GIF：角色完全背对镜头，双手在头顶上方抓握，双腿收起再蹬伸，身体做蓄力下压→向上跃起→最高点收腿→下落→落地缓冲的垂直弹跳，起止都保持背面抓握姿势。不要出现梯子、消防杆、工具和任何场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "侧身跳.gif": "生成一个角色侧身跳跃的 GIF：角色全身侧面朝画面右侧（侧脸朝右），先快速下蹲蓄力，然后立刻向右上方跃起，身体在空中舒展、双臂前后摆动、双腿一前一后收起，短暂滞空后轻巧落地缓冲并恢复站立。整个动作连贯流畅，前后的站立姿势不要停留太久。不要出现任何障碍物、工具和场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "翻越.gif": "再生成一个角色翻越障碍的 GIF：角色先站立准备，然后下蹲向前跃起，双手向前撑住并抬起双腿翻过障碍，最后落地站稳。不要出现任何障碍物、工具和场景道具，只要人物。人物在画面中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面",
    "被埋钻地.gif": "生成一个角色被埋/钻地的 GIF：角色正面朝向画面，从站立慢慢下蹲弯腰蜷缩，双手在身前快速刨动像是在钻地，身体逐渐伏低，动作有节奏并循环流畅。不要出现泥土、地面、工具和任何场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "消防杆_跳上.gif": "生成一个角色跳上竖直消防杆的 GIF：角色先是站立，然后双手向前上方伸出抓住面前看不见的竖杆，双脚离地收腿并贴向杆身，身体略微侧转，最后抱住竖杆停住。不要出现消防杆、工具和任何场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "消防杆_上爬.gif": "生成一个角色抱着竖直消防杆向上爬的 GIF：角色双手在身前上下交替抓握，双腿夹住杆身交替向上蹬踏，身体贴杆并有节奏地上下起伏，动作循环流畅。不要出现消防杆、工具和任何场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "消防杆_下滑.gif": "生成一个角色抱着竖直消防杆向下滑的 GIF：角色双手在身前抓握手势，双腿夹住杆身，身体贴着杆身缓慢向下滑落，头发和裙摆因下滑微微上扬，动作循环流畅。不要出现消防杆、工具和任何场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "踩水.gif": "生成一个角色在水中踩水漂浮的 GIF：角色身体直立微微后仰，头部朝上，双臂向身体两侧张开轻轻上下划水，双腿在水中一上一下交替缓慢踢动，身体随水轻微上下浮动，动作循环流畅。不要出现水面、波浪、水花、气泡、泳池或任何道具场景物品，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "游泳.gif": "生成一个角色水平游泳的 GIF：角色身体呈水平俯卧姿势（头朝画面右侧、脚朝画面左侧，脸朝右看向前方），双臂向头顶前方伸直并交替划水，双腿在身后交替上下打水，身体随划水轻微起伏，动作循环流畅。不要出现水面、波浪、水花、气泡、泳池或任何道具场景物品，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "睡觉_侧躺被子.gif": "生成一个角色侧躺睡觉的 GIF：角色横向侧卧在画面中（头朝画面右侧、脚朝画面左侧，侧脸朝外，双眼闭合），身上盖着一床浅蓝白色小被子，被子盖到胸口，露出头部和肩膀，胸口随呼吸轻微起伏，嘴巴微微张开、一张一合地缓慢呼吸，动作安静循环流畅。不要出现床、枕头、床架或任何家具，只要人物和盖在身上的被子。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "上床.gif": "生成一个角色上床睡觉的过渡动作 GIF：角色先是站立在画面中心，然后弯身向前倒、躺下，最后横向平躺在画面中（头朝画面左侧，脚朝画面右侧，仰面朝天，双眼闭合，双手平放在身体两侧），停在睡觉姿势。不要出现床、枕头、被子和任何道具场景物品，只要人物。人物在画面中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面",
    "下床.gif": "生成一个角色下床起身的过渡动作 GIF：角色一开始横向平躺在画面中（头朝画面左侧，脚朝画面右侧，仰面朝天，双眼闭合），然后睁眼、抬身坐起来，最后站起来直立，停在站立姿势。不要出现床、枕头、被子和任何道具场景物品，只要人物。人物在画面中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面",
    "伸懒腰.gif": "生成一个角色起床伸懒腰的 GIF：角色先站立在画面中心，然后闭眼打哈欠、双手举过头顶向上高高伸展并张开，身体微微后仰，随后放下双手恢复站立。不要出现床、枕头、被子和任何道具场景物品，只要人物。人物在画面中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面",
    "抓杆过渡_站到抓.gif": "生成一个角色从站立转身抓杆的 GIF：角色先正面站立，然后转身背对/侧对画面并略微侧身，双手向前上方伸出呈上下抓握姿势抓住面前的竖直杆，头侧转，抓住后身体贴着竖杆停住。不要出现消防杆、梯子、工具和任何场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "抓杆过渡_站到背爬.gif": "生成一个角色从正面站立过渡到背面爬梯的 GIF：角色先正面站立，然后转身背对画面，双手向上伸出抓住面前的梯子，双脚离地踩上梯子，身体转为完全背面爬梯姿势，动作连贯。不要出现梯子、工具和任何场景道具，只要人物。人物在画面中心，只做动作，不移动。背景纯白，不要移动镜头，确保人物不超出画面",
    "操作机器.gif": "再生成一个角色操作工业机器的 GIF：角色背对镜头、身体略侧向右方，露出一点侧脸，站在画面中，双臂抬起在身前反复按压、拧动、操作看不见的机器面板，肩膀和身体有节奏地小幅前后晃动，手臂动作自然连贯，循环流畅。不要出现任何机器、工具、按钮和场景道具，只要人物。人物在画面正中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面",
    "上厕所.gif": "再生成一个角色上厕所的 GIF：角色正面朝向画面，保持坐姿（像坐在马桶上一样，膝盖弯曲、大腿向前、双手放在膝盖上），不要站立；身体微微前倾，头部和身体有轻微自然晃动，表情放松。不要出现马桶、卫生纸、工具和任何场景道具，只要人物。人物放在画面正中心，只做动作，不移动。背景透明，不要移动镜头，确保人物不超出画面",
}


def webp_to_gif(src: Path, dst: Path, size=(640, 360), duration=100):
    im = Image.open(src)
    n = getattr(im, "n_frames", 1)
    frames = []
    for i in range(n):
        im.seek(i)
        fr = im.convert("RGBA")
        bg = Image.new("RGBA", fr.size, (255, 255, 255, 255))
        bg.alpha_composite(fr)
        rgb = bg.convert("RGB")
        rgb.thumbnail(size, Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", size, (255, 255, 255))
        canvas.paste(rgb, ((size[0] - rgb.width) // 2, (size[1] - rgb.height) // 2))
        frames.append(canvas)
    # 统一调色板，避免逐帧闪烁
    pal = frames[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    qframes = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    qframes[0].save(dst, save_all=True, append_images=qframes[1:], duration=duration, loop=0, optimize=True, disposal=2)


def main():
    if OUT.exists():
        # 仅覆盖本脚本管理的输出目录
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    manifest = json.loads((GEM / "manifest.json").read_text(encoding="utf-8"))
    by_gif = {}
    for v in manifest.values():
        g = v.get("gif")
        if g and v.get("prompt"):
            by_gif.setdefault(g, v["prompt"])

    rows = []
    prompts = []
    for cat, zh, kind, srcname, note in ITEMS:
        d = OUT / cat
        d.mkdir(parents=True, exist_ok=True)
        dst = d / zh
        src = (GEM / srcname) if kind == "gif" else (OURS / srcname)
        if not src.exists():
            print("MISSING", src)
            continue
        if kind == "gif":
            shutil.copy2(src, dst)
        else:
            webp_to_gif(src, dst)
        im = Image.open(dst)
        n = getattr(im, "n_frames", 1)
        prompt = SUPPLEMENT_PROMPTS.get(zh) or by_gif.get(srcname) or ""
        rows.append((cat, zh, n, im.size, note, srcname))
        prompts.append((cat, zh, prompt, note, srcname))
        print("OK", cat, zh, n, im.size)

    # README
    lines = [
        "# 角色动作参考 GIF 素材库",
        "",
        "用于给其它角色生成动作 GIF 时作为动作/姿态参考。共 %d 个 GIF，中文命名，按类别分目录。" % len(rows),
        "",
        "- 只收录当前在用的动作：待机、走路由 `work/preview_current/ours` 重新合成 GIF，其余为已定稿的 Gemini GIF。",
        "- 已移除停用素材：拆分版爬梯上下、被埋钻地；未采用的斜向建造 GIF 不收录。",
        "- 远程拾取/供应按五方向单独分类到 `08_远程拾取供应`；普通拾取/放置仍保留在 `05_工作与建造`。",
        "- 已有 Gemini 提示词与补充提示词见 `提示词.md`。",
        "- 原始来源：`work/gemini_gifs`、`work/preview_current/ours`、`work/kanim`。",
        "- 可用 `tools/build_gif_library.py` 重新生成本目录。",
        "",
        "## 目录",
        "",
    ]
    cur = None
    for cat, zh, n, size, note, srcname in rows:
        if cat != cur:
            cur = cat
            lines += ["", "### " + cat, "", "| 文件 | 帧数 | 尺寸 | 对应动作/说明 |", "|---|---:|---|---|"]
        lines.append("| %s/%s | %d | %dx%d | %s |" % (cat, zh, n, size[0], size[1], note))
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 提示词汇总
    plines = [
        "# 角色动作 GIF 提示词",
        "",
        "## 通用模板",
        "",
        "```",
        "生成一个角色{动作描述}的 GIF：{分步骤描述姿态变化、朝向、手部腿部动作、循环与节奏}。不要出现{不需要的道具/场景物品}，只要人物。人物在画面中心，只做动作，不移动。背景纯白（或透明），不要移动镜头，确保人物不超出画面",
        "```",
        "",
        "要点：",
        "- 明确朝向（正面 / 背面 / 侧面朝左或朝右）和起止姿势。",
        "- 只描述人物动作，避免提到具体道具，防止画面里生成道具。",
        "- 强调画面中心、只做动作不移动、固定镜头、不超出画面。",
        "- 沿用同一 Gemini 对话保持角色外观一致；下载文件按动作中文释义命名。",
        "- 镜像动作（如左右跳跃、斜向下挖掘）优先用已有 GIF 水平翻转，不必重新生成。",
        "",
        "## 按动作分类",
    ]
    cur = None
    for cat, zh, prompt, note, srcname in prompts:
        if cat != cur:
            cur = cat
            plines += ["", "### " + cat, ""]
        plines += ["#### " + zh, "", "- 说明：" + note, ""]
        if prompt:
            plines += ["```", prompt, "```", ""]
        else:
            plines += ["（未找到对应提示词）", ""]
    (OUT / "提示词.md").write_text("\n".join(plines), encoding="utf-8")

    # 附带 manifest 备份
    shutil.copy2(GEM / "manifest.json", OUT / "manifest.json")
    print("DONE", len(rows), "gifs ->", OUT)


if __name__ == "__main__":
    main()