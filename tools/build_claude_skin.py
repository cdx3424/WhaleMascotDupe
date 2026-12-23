# -*- coding: utf-8 -*-
"""构建新版 Claude（高冷橙发抱书）皮肤：gif_library/claude 新素材 -> 合并单包 skin_claude_base，并同步到两份 Mod。
缺失动作不生成对应 clip，游戏内自然回退原版；哀悼 bury 暂无新素材，以待机帧兜底避免 bury 覆写落空。
用法: python build_claude_skin.py [--no-deploy]
"""
import os, sys, json, copy, shutil, subprocess, argparse
import numpy as np
from PIL import Image

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_bury_gif import cut_fake_bg, sdbm_lower, TW, TH
import merge_base_pack as mb

CL_DIR = os.path.join(ROOT, "gif_library", "claude")
CL_WORK = os.path.join(ROOT, "work", "claude_skin")
CL_KANIM = os.path.join(ROOT, "work", "kanim")
DEEP_MANIFEST = os.path.join(ROOT, "work", "gemini_gifs", "manifest.json")
MOD_DIRS = [
    os.path.join(ROOT, "mod", "WhaleMascotDupe"),
    r"C:\Users\17563\Documents\Klei\OxygenNotIncluded\mods\Dev\WhaleMascotDupe",
]
BASE_PACK = "skin_claude_base"
SKIN_PREFIX = "skin_claude_"
SYMBOL_PREFIX = "cl_"

# 新素材库 -> 额外包 manifest 的 kind 映射
CLAUDE_GIFS = {
    "loco_jump": "02_攀爬与跳跃/翻越.gif",
    "loco_fall": "02_攀爬与跳跃/下落落地.gif",
    "swim_swim": "04_管道与游泳/游泳.gif",
    "build_in_place": "05_工作与建造/原地建造.gif",
    "build_fwd": "05_工作与建造/建造_向前.gif",
    "dig_fwd": "05_工作与建造/挖掘_向前.gif",
    "harvest": "05_工作与建造/收获.gif",
    "pickup": "05_工作与建造/拾取东西.gif",
    "place": "05_工作与建造/放置东西.gif",
    "machine": "05_工作与建造/操作机器.gif",
    "eat": "06_生活起居/吃饭.gif",
    "morning_stretch": "06_生活起居/伸懒腰.gif",
    "sleep": "06_生活起居/睡觉_仰躺.gif",
    "shiver": "07_情绪表达/发抖.gif",
    "idle_cold_variant": "07_情绪表达/发抖.gif",
    # Claude 配色手持工具版动作（Gemini + 工具骨架合成）
    "dig_up": "05_工作与建造/挖掘_向上.gif",
    "dig_dn": "05_工作与建造/挖掘_向下.gif",
    "build_up": "05_工作与建造/建造_向上.gif",
    "build_dn": "05_工作与建造/建造_向下.gif",
    "remote_pickup_fwd": "05_工作与建造/拾取_向前.gif",
    "remote_pickup_up": "05_工作与建造/拾取_向上.gif",
    "remote_pickup_dn": "05_工作与建造/拾取_向下.gif",
    "remote_store_fwd": "05_工作与建造/供应_向前.gif",
    "remote_store_up": "05_工作与建造/供应_向上.gif",
    "remote_store_dn": "05_工作与建造/供应_向下.gif",
    # aboutme-pets Claude 精灵表补的动作
    "swim_tread": "04_管道与游泳/踩水.gif",
    "tube_launcher": "04_管道与游泳/进入运载管道.gif",
    "swim_virtual": "04_管道与游泳/游泳.gif",
    "swim_trans": "02_攀爬与跳跃/翻越.gif",
    "ladder_jump": "02_攀爬与跳跃/抓杆过渡_站到抓.gif",
    "ladder_climb": "02_攀爬与跳跃/抓杆过渡_站到背爬.gif",
    "ladder_back_jump": "02_攀爬与跳跃/背面跳_抓梯.gif",
    "loco_tube": "04_管道与游泳/进入运载管道.gif",
    "tube_jump": "04_管道与游泳/进入运载管道.gif",
    "dance": "06_生活起居/跳舞.gif",
    "arcade": "05_工作与建造/打游戏.gif",
    "happy": "07_情绪表达/开心欢呼.gif",
    "sad": "07_情绪表达/难过叹气.gif",
    "angry": "07_情绪表达/生气.gif",
    "highfive": "07_情绪表达/元气挥手.gif",
    "thumbsup": "07_情绪表达/赞赏.gif",
    # 生活起居 / 装备补齐（Gemini 整帧生成）
    "equip": "05_工作与建造/穿装备.gif",
    "eat_loop": "06_生活起居/坐着吃.gif",
    "toilet": "06_生活起居/上厕所.gif",
    "bladder": "06_生活起居/憋尿.gif",
    "idle_bladder_variant": "06_生活起居/憋尿.gif",
    # 复用已有动作的虚拟 clip
    "healing_bed": "06_生活起居/睡觉_仰躺.gif",
    "dead_dupe": "06_生活起居/睡觉_仰躺.gif",
    "idle_happy_variant": "07_情绪表达/开心欢呼.gif",
    "idle_food_variant": "07_情绪表达/难过叹气.gif",
    "geotuner": "05_工作与建造/操作机器.gif",
    "sleep_bed_pre": "06_生活起居/上床.gif",
    "sleep_bed_pst": "06_生活起居/下床.gif",
    "react_pip": "07_情绪表达/抱小动物.gif",
}
# 工具版动作的额外包分配（避免 extra1 已满；斜向复用同一 GIF，直接并进正上/正下 clips）
PACK_OVERRIDES = {
    "dig_up": "extra3",
    "dig_dn": "extra3",
    "build_up": "extra4",
    "build_dn": "extra4",
    "remote_pickup_fwd": "extra5",
    "remote_pickup_up": "extra5",
    "remote_store_fwd": "extra5",
    "remote_pickup_dn": "extra6",
    "remote_store_up": "extra6",
    "remote_store_dn": "extra6",
    "swim_tread": "extra4",
    "swim_virtual": "extra4",
    "tube_launcher": "extra3",
    "swim_trans": "extra3",
    "ladder_jump": "extra7",
    "ladder_climb": "extra7",
    "thumbsup": "extra7",
    "equip": "extra7",
    "eat_loop": "extra7",
    "toilet": "extra7",
    "bladder": "extra7",
    "idle_bladder_variant": "extra7",
    "idle_happy_variant": "extra5",
    "idle_food_variant": "extra6",
    "sleep_bed_pre": "extra6",
    "sleep_bed_pst": "extra6",
    "loco_tube": "extra3",
    "tube_jump": "extra3",
    "dance": "extra5",
    "arcade": "extra5",
    "happy": "extra5",
    "highfive": "extra5",
    "ladder_back_jump": "extra5",
    "sad": "extra6",
    "angry": "extra6",
    "react_pip": "extra6",
}
# 用单张 aboutme 精灵表直接映射的 clips（去掉 DeepSeek 虚拟复用，避免缺源）
CUSTOM_CLIPS = {
    "swim_tread": ["treading_loop", "swim_breathe_loop"],
    "dance": ["working_pre", "working_loop", "working_pst"],
    "arcade": ["working_pre", "working_loop_one_p", "working_loop_two_p", "working_pst",
               "r_working_pre", "r_working_loop_two_p", "r_working_pst"],
    "happy": ["cheer_pre", "cheer_loop", "cheer_pst",
              "clapcheer_pre", "clapcheer_loop", "clapcheer_pst"] + ["happy%d" % i for i in range(1, 9)],
    "sad": ["emote_depressed", "fatigue_pre", "fatigue_loop", "fatigue_pst",
            "fetal_pre", "fetal_loop", "fetal_pst"] + ["unhappy%d" % i for i in range(1, 9)],
    "angry": ["kick_pre", "kick_loop", "kick_pst",
              "break_pre", "break_loop_punch", "break_loop_kick", "break_pst"],
}
# DeepSeek 中依赖其它源或索引越界的键，Claude 改为独立 GIF / 简化处理
STRIP_CFG_KEYS = ("virtual_clips", "clip_sequences", "clip_frame_offsets", "anchor_family", "flip_clips")
# 斜上直接复用正上、斜下直接复用正下：把斜向 clip 名并入对应正上/正下配置
DIAG_ALIAS_SRC = {
    "dig_up": "dig_diag_up",
    "remote_pickup_up": "remote_pickup_diag_up",
    "remote_pickup_dn": "remote_pickup_diag_dn",
    "remote_store_up": "remote_store_diag_up",
    "remote_store_dn": "remote_store_diag_dn",
}
# 这些键是鲸鱼专属的比例/位移/镜像/挂点微调，Claude 统一规范化素材不套用
DROP_KEYS = ("mirror_frames", "size_scale", "y_fix", "foot_py", "clip_frame_offsets", "anchor_family", "flip_clips", "clip_y_fix")
SLEEP_OFFSETS = json.load(open(os.path.join(ROOT, "tools", "claude_sleep_offsets.json"), encoding="utf-8"))


def gif_path(rel):
    return os.path.join(CL_DIR, rel)


def load_gif_frames(rel):
    """读取新素材：真透明 GIF 直接用 alpha，烘焙棋盘格才走 cut_fake_bg。"""
    im = Image.open(gif_path(rel))
    frames = []
    for i in range(im.n_frames):
        im.seek(i)
        f = im.convert("RGBA")
        if f.size != (TW, TH):
            f = f.resize((TW, TH), Image.LANCZOS)
        arr = np.array(f)
        if (arr[..., 3] < 128).mean() > 0.30:
            frames.append(Image.fromarray(arr, "RGBA"))
        else:
            rgb, alpha = cut_fake_bg(arr[..., :3].copy())
            frames.append(Image.fromarray(np.dstack([rgb, alpha]), "RGBA"))
    return frames


def build_base_pack():
    mb.OUT_PACK = BASE_PACK
    # Claude 基础包不继承鲸鱼 FLOOR_FIX：那是按鲸鱼素材逐动作调的偏移，
    # 会让待机/走路/爬梯等被整体上下平移，脚对不上地板。
    orig_floor_fix = mb.FLOOR_FIX
    mb.FLOOR_FIX = {}
    items = []

    idle_fr = load_gif_frames("01_基础移动/待机.gif")
    main_n = len(idle_fr)
    static_idx = main_n - 1
    idle_fr_plus = idle_fr + [idle_fr[-1]]
    ladder_idle_fr = load_gif_frames("02_攀爬与跳跃/梯上待机.gif")
    ladder_start = len(idle_fr_plus)
    ladder_idx = list(range(ladder_start, ladder_start + len(ladder_idle_fr)))
    idle_all_fr = idle_fr_plus + ladder_idle_fr

    # bury：新素材暂无哀悼动作，以待机帧兜底，避免 Mod 埋地重定向时找不到 clip
    items.append(mb.make_item(
        "bury", "哀悼/埋地(待机兜底)", "待机.gif(兜底)", SYMBOL_PREFIX + "burygif_901",
        idle_fr, [("whale_bury_pre", list(range(main_n)))],
        "anim_bury_dupe_anim.bytes", "anim_bury_dupe_kanim"))

    # climb：新版 爬梯.gif 向上循环，向下用反向帧，避免缺少向下素材时退回原版
    up = load_gif_frames("02_攀爬与跳跃/爬梯.gif")
    n = len(up)
    clips = [
        ("ladder_ladder_0_1_pre", [0]),
        ("ladder_ladder_0_1_loop", list(range(n))),
        ("ladder_ladder_0_1_pst", [n - 1]),
        ("ladder_ladder_0_-1_pre", [n - 1]),
        ("ladder_ladder_0_-1_loop", list(range(n - 1, -1, -1))),
        ("ladder_ladder_0_-1_pst", [0]),
        ("ladder_breathe_pre", list(range(min(6, n)))),
        ("ladder_breathe_loop", list(range(n))),
        ("ladder_breathe_pst", list(range(max(0, n - 6), n))),
        ("ladder_fatigue_pre", list(range(min(6, n)))),
        ("ladder_fatigue_loop", list(range(n))),
        ("ladder_fatigue_pst", list(range(max(0, n - 6), n))),
    ]
    # 水中爬梯/消防杆的 8 个衔接 clip：直接复用爬梯帧序列，避免额外占一张图集
    def climb_swim_frames(cnt):
        if cnt <= 1:
            return [0]
        return [int(round(i * (n - 1) / (cnt - 1))) for i in range(cnt)]
    clips += [
        ("ladder_swim_0_0", climb_swim_frames(23)),
        ("ladder_swim_0_1", climb_swim_frames(25)),
        ("pole_swim_0_-1", climb_swim_frames(19)),
        ("pole_swim_0_0", climb_swim_frames(14)),
        ("swim_ladder_0_0", climb_swim_frames(20)),
        ("swim_ladder_0_1", climb_swim_frames(20)),
        ("swim_pole_0_0", climb_swim_frames(14)),
        ("swim_pole_0_1", climb_swim_frames(19)),
    ]
    items.append(mb.make_item(
        "climb", "爬梯", "爬梯.gif", SYMBOL_PREFIX + "climbgif_901", up, clips,
        "anim_climb_slow_anim.bytes", "anim_climb_slow_kanim"))

    clips = [
        ("idle_default", list(range(main_n))),
        ("idle_pst", [main_n - 1]),
        ("idle_emote", list(range(main_n))),
        ("idle_pre", list(range(main_n))),
        ("idle", list(range(main_n))),
        ("breathe_pre", list(range(main_n))),
        ("breathe_loop", list(range(main_n))),
        ("breathe_pst", list(range(main_n))),
        ("ladder_idle", ladder_idx), ("ladder_idle_pst", [ladder_idx[-1]]),
        ("pole_idle", ladder_idx), ("pole_idle_pst", [ladder_idx[-1]]),
    ]
    items.append(mb.make_item(
        "idle", "待机", "待机.gif", SYMBOL_PREFIX + "idlegif_901", idle_all_fr, clips,
        "anim_idles_default_anim.bytes", "anim_idles_default_kanim"))

    walk_fr = load_gif_frames("01_基础移动/走路.gif")
    nw = len(walk_fr)
    clips = [
        ("floor_floor_1_0_pre", [0]),
        ("floor_floor_1_0_loop", list(range(nw))),
        ("floor_floor_1_0_pst", [nw - 1]),
    ]
    items.append(mb.make_item(
        "walk", "行走", "走路.gif", SYMBOL_PREFIX + "walkgif_901", walk_fr, clips,
        "anim_loco_new_anim.bytes", "anim_loco_new_kanim"))
    mb.FLOOR_FIX = orig_floor_fix

    outdir = os.path.join(CL_KANIM, BASE_PACK)
    if os.path.isdir(outdir):
        for f in os.listdir(outdir):
            os.remove(os.path.join(outdir, f))
        os.rmdir(outdir)

    picked = None
    for pct in range(100, 29, -1):
        ts = pct / 100.0
        r = mb.pack_all_tiles(items, ts)
        if r is not None:
            picked = (ts, r[0], r[1])
            break
    if picked is None:
        raise RuntimeError("Claude base 无法塞进单张 4096 图集")
    tex_scale, used_h, places = picked
    mb.emit_base_pack(items, tex_scale, places)
    report = {
        "pack": BASE_PACK, "tex_scale": tex_scale, "used_h": used_h,
        "kinds": [
            {"kind": it["kind"], "zh": it["zh"], "frames": it["frames"], "cell": it["cell"],
             "clips": [c for c, _ in it["clips"]], "sym": it["sym"], "foot_py": it["foot_py"]}
            for it in items
        ],
    }
    os.makedirs(CL_WORK, exist_ok=True)
    json.dump(report, open(os.path.join(CL_WORK, "base_pack_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("packed", BASE_PACK, "tex_scale", tex_scale, "used_h", used_h,
          "kinds", [it["kind"] for it in items])
    return report


def write_extra_manifest():
    man = json.load(open(DEEP_MANIFEST, encoding="utf-8"))
    out = {}
    for k, rel in CLAUDE_GIFS.items():
        if k == "thumbsup":
            # 赞赏/点赞：直接生成 react clip（地面与原版 thumbsup / 水中 thumbsup_swim 共用同一段动作）
            out[k] = {
                "zh": "赞赏/点赞",
                "gif": rel,
                "src_anim": "anim_react_thumbsup_anim.bytes",
                "vanilla": "anim_react_thumbsup_kanim",
                "pack": PACK_OVERRIDES.get(k, "extra7"),
                "fps": 10.0,
                "clips": ["whale_thumbsup_react", "whale_thumbsup_swim_react"],
            }
            continue
        if k not in man:
            raise KeyError("deepseek manifest missing kind: " + k)
        cfg = copy.deepcopy(man[k])
        cfg["gif"] = rel
        for dk in DROP_KEYS:
            cfg.pop(dk, None)
        if k in ("sleep", "sleep_bed_pre", "sleep_bed_pst"):
            # 床铺对齐：Claude 素材朝向与原版相反，先左右镜像；再按原版 anim_sleep_bed 的
            # 逐帧身体中心轨迹补偏移（sleep_offsets_calc.json 由 Claude 当前渲染 bbox 反算）。
            cfg["mirror_frames"] = True
            cfg["clip_frame_offsets"] = SLEEP_OFFSETS[k]
        if k in PACK_OVERRIDES:
            cfg["pack"] = PACK_OVERRIDES[k]
        if k in DIAG_ALIAS_SRC:
            extra = man[DIAG_ALIAS_SRC[k]]
            for c in extra.get("clips", []):
                if c not in cfg.setdefault("clips", []):
                    cfg["clips"].append(c)
        if k in CUSTOM_CLIPS:
            for dk in STRIP_CFG_KEYS:
                cfg.pop(dk, None)
            cfg["clips"] = list(CUSTOM_CLIPS[k])
            if k == "arcade":
                cfg["clip_prefix"] = "whale_arcade_"
                cfg["prefix_clips"] = list(CUSTOM_CLIPS[k])
                cfg["flip_clips"] = ["whale_arcade_" + c for c in CUSTOM_CLIPS[k] if c.startswith("r_")]
                # 打游戏 GIF 中途掉落的游戏机比鞋底低 13px，不能用整段最低点当脚底；
                # 固定按人物脚底 y=320 对地，否则人物整体悬空。
                # 实际像素渲染后人物脚底仍比待机高 19 个世界单位（构建按整段裁剪中心偏移），
                # 额外下移 19 对齐待机脚底线。
                cfg["foot_py"] = 320
                cfg["y_fix"] = 19.0
        if k == "react_pip":
            # 9 帧拥抱动画：pre 完整靠近，loop 停在后半段拥抱并冒爱心，pst 倒放收回
            for dk in STRIP_CFG_KEYS:
                cfg.pop(dk, None)
            cfg["clips"] = ["hug_dupe_pre", "hug_dupe_loop", "hug_dupe_pst"]
            cfg["clip_sequences"] = {
                "hug_dupe_pre": [0, 1, 2, 3, 4, 5, 6, 7, 8],
                "hug_dupe_loop": [4, 5, 6, 7, 8],
                "hug_dupe_pst": [8, 7, 6, 5, 4, 3, 2, 1, 0],
            }
            cfg["fps"] = 5.5556
            # 当前素材裁剪中心使人物像素脚底落在 -15/-16（待机 -12/-13），整体下移 3~4 对齐地线
            cfg["y_fix"] = 4.0
        if k == "highfive":
            for dk in STRIP_CFG_KEYS:
                cfg.pop(dk, None)
            cfg["clips"] = ["high_five_l", "high_five_r"]
        if k == "ladder_back_jump":
            cfg.pop("clip_sequences", None)
            cfg.pop("clip_frame_offsets", None)
        # 原版 emotes 里剩余的死亡/冻结/困住表情：复用已有素材的 clip 名
        if k == "shiver":
            cfg["clips"] = list(cfg.get("clips") or []) + ["warm_default", "death_freeze_trans", "death_freeze_solid"]
        elif k == "sleep":
            cfg["clips"] = list(cfg.get("clips") or []) + ["death_suffocation", "dead_on_back"]
        elif k == "build_in_place":
            cfg["clips"] = list(cfg.get("clips") or []) + ["entombed_floor", "entombed_ceiling", "entombed_total"]
        out[k] = cfg
    os.makedirs(CL_WORK, exist_ok=True)
    p = os.path.join(CL_WORK, "manifest.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", p, "kinds", len(out), sorted(out))
    return p


def build_extra_packs(manifest_path):
    cmd = [
        sys.executable, os.path.join(ROOT, "tools", "build_extra_packs.py"),
        "--manifest", manifest_path,
        "--gif-dir", CL_DIR,
        "--skin-prefix", SKIN_PREFIX,
        "--symbol-prefix", SYMBOL_PREFIX,
        "--no-floor-fix",
    ]
    print("run:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    report = json.load(open(os.path.join(CL_WORK, "build_report.json"), encoding="utf-8"))
    return [r["pack"] for r in report], report


def build_icon():
    f = load_gif_frames("01_基础移动/待机.gif")[0]
    arr = np.array(f)
    ys, xs = np.where(arr[..., 3] > 8)
    f = f.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    w, h = f.size
    scale = 214.0 / max(w, h)
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    f = f.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    canvas.alpha_composite(f, ((256 - nw) // 2, (256 - nh) // 2))
    icon_dir = os.path.join(ROOT, "work", "skin_icons")
    os.makedirs(icon_dir, exist_ok=True)
    out = os.path.join(icon_dir, "claude.png")
    canvas.save(out)
    print("icon", out, canvas.size)
    return out


def deploy(packs, icon_path):
    for md in MOD_DIRS:
        if not os.path.isdir(md):
            print("skip missing mod dir", md)
            continue
        for pack in packs:
            src = os.path.join(CL_KANIM, pack)
            for dst in (os.path.join(md, "anim", pack), os.path.join(md, "anim", "assets", pack)):
                if os.path.isdir(dst):
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
        os.makedirs(os.path.join(md, "skin_icons"), exist_ok=True)
        shutil.copy2(icon_path, os.path.join(md, "skin_icons", "claude.png"))
        sp = os.path.join(md, "skins.txt")
        lines = []
        if os.path.exists(sp):
            lines = [ln for ln in open(sp, encoding="utf-8").read().splitlines() if ln.strip()]
        lines = [ln for ln in lines if not ln.strip().startswith("claude=")]
        lines.append("claude=Claude")
        open(sp, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("deployed", md, packs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-deploy", action="store_true")
    args = ap.parse_args()
    base = build_base_pack()
    manifest_path = write_extra_manifest()
    packs, extra_report = build_extra_packs(manifest_path)
    icon = build_icon()
    import merge_skin_packs
    merge_skin_packs.merge_skin("claude", copy_to_mods=False)
    import add_greeting_clips
    add_greeting_clips.add_aliases_for_pack("skin_claude_base", deploy=False, rebuild=False)
    if not args.no_deploy:
        merge_skin_packs.deploy_merged("claude")
        deploy([], icon)
    print("DONE packs:", packs, "-> merged", BASE_PACK)


if __name__ == "__main__":
    main()
