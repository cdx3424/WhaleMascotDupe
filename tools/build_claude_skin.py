# -*- coding: utf-8 -*-
"""构建 Claude（克洛德）皮肤：现有 13 个 GIF 素材 -> base 包 + extra3/extra4 + 皮肤页签图标，并同步到两份 Mod。
缺失动作（工作/生活/情绪等）不生成对应 whale_* clip，游戏内会自然回退原版动画。
用法: python build_claude_skin.py [--no-deploy]
"""
import os, sys, json, copy, shutil, subprocess, argparse
import numpy as np
from PIL import Image

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_bury_gif import build_frames, cut_fake_bg, TW, TH, sdbm_lower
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

CLAUDE_GIFS = {
    "loco_jump": "02_攀爬与跳跃/翻越.gif",
    "loco_fall": "02_攀爬与跳跃/下落落地.gif",
    "loco_ladder": "02_攀爬与跳跃/爬梯_向上.gif",
    "tube_launcher": "04_管道与游泳/进入运载管道.gif",
    "loco_tube": "04_管道与游泳/进入运载管道.gif",
    "tube_jump": "04_管道与游泳/进入运载管道.gif",
    "swim_trans": "02_攀爬与跳跃/翻越.gif",
    "swim_climb": "02_攀爬与跳跃/爬梯_向上.gif",
    "ladder_jump": "02_攀爬与跳跃/抓杆过渡_站到抓.gif",
    "ladder_back_jump": "02_攀爬与跳跃/背面跳_抓梯.gif",
    "ladder_climb": "02_攀爬与跳跃/抓杆过渡_站到背爬.gif",
    "swim_tread": "04_管道与游泳/踩水.gif",
    "swim_swim": "04_管道与游泳/游泳.gif",
    "swim_virtual": "04_管道与游泳/游泳.gif",
    "emote_swim": "04_管道与游泳/进入运载管道.gif",
}


def gif_path(rel):
    return os.path.join(CL_DIR, rel)


def align_extra_frame(src_path, ref_frames, frame_index=-1):
    """把附加静态帧按主体中心、脚底对齐到参考 idle 帧，做法与 deepseek base 的 5.gif#6 一致。"""
    im = Image.open(src_path)
    im.seek(im.n_frames - 1 if frame_index < 0 else min(frame_index, im.n_frames - 1))
    rgb, al = cut_fake_bg(np.array(im.convert("RGB")))
    f = Image.fromarray(np.dstack([rgb, al]), "RGBA")
    ys, xs = np.where(al > 8)
    mask = np.zeros((TH, TW), bool)
    for rf in ref_frames:
        mask |= np.array(rf)[..., 3] > 8
    rys, rxs = np.where(mask)
    cx = (rxs.min() + rxs.max()) / 2.0
    foot_py = max(int(np.where(np.array(rf)[..., 3] > 8)[0].max()) for rf in ref_frames)
    dx = int(round(cx - (xs.min() + xs.max()) / 2.0))
    dy = foot_py - int(ys.max())
    canvas = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    canvas.paste(f, (dx, dy))
    return canvas


def build_base_pack():
    mb.OUT_PACK = BASE_PACK
    items = []

    # bury
    fr = build_frames(gif_path("02_攀爬与跳跃/被埋钻地.gif"))
    items.append(mb.make_item(
        "bury", "埋地", "被埋钻地.gif", SYMBOL_PREFIX + "burygif_901", fr,
        [("whale_bury_pre", list(range(len(fr))))],
        "anim_bury_dupe_anim.bytes", "anim_bury_dupe_kanim"))

    # climb：向上用 爬梯_向上.gif，向下用 爬梯_向下.gif（同包追加，按索引区分）
    up = build_frames(gif_path("02_攀爬与跳跃/爬梯_向上.gif"))
    dn = build_frames(gif_path("02_攀爬与跳跃/爬梯_向下.gif"))
    n1, n2 = len(up), len(dn)
    fr = up + dn
    clips = [
        ("ladder_ladder_0_1_pre", [0]),
        ("ladder_ladder_0_1_loop", list(range(0, n1))),
        ("ladder_ladder_0_1_pst", [n1 - 1]),
        ("ladder_ladder_0_-1_pre", [n1]),
        ("ladder_ladder_0_-1_loop", list(range(n1, n1 + n2))),
        ("ladder_ladder_0_-1_pst", [n1 + n2 - 1]),
    ]
    clips += [
        ("ladder_breathe_pre", list(range(min(6, n1)))),
        ("ladder_breathe_loop", list(range(n1))),
        ("ladder_breathe_pst", list(range(max(0, n1 - 6), n1))),
        ("ladder_fatigue_pre", list(range(min(6, n1)))),
        ("ladder_fatigue_loop", list(range(n1))),
        ("ladder_fatigue_pst", list(range(max(0, n1 - 6), n1))),
    ]
    items.append(mb.make_item(
        "climb", "爬梯", "爬梯_向上/向下.gif", SYMBOL_PREFIX + "climbgif_901", fr, clips,
        "anim_climb_slow_anim.bytes", "anim_climb_slow_kanim"))

    # idle：待机.gif + 抓杆过渡_站到背爬.gif 末帧作为梯子/滑竿待机静态帧
    idle_fr = build_frames(gif_path("01_基础移动/待机.gif"))
    main_n = len(idle_fr)
    idle_fr = idle_fr + [align_extra_frame(gif_path("02_攀爬与跳跃/抓杆过渡_站到背爬.gif"), idle_fr)]
    clips = [
        ("idle_default", list(range(main_n))),
        ("idle_pst", [main_n - 1]),
        ("idle_emote", list(range(main_n))),
        ("idle_pre", list(range(min(12, main_n)))),
        ("idle", list(range(main_n))),
        ("breathe_pre", list(range(min(10, main_n)))),
        ("breathe_loop", list(range(main_n))),
        ("breathe_pst", list(range(max(0, main_n - 15), main_n))),
        ("ladder_idle", [main_n]), ("ladder_idle_pst", [main_n]),
        ("pole_idle", [main_n]), ("pole_idle_pst", [main_n]),
    ]
    items.append(mb.make_item(
        "idle", "待机", "待机.gif", SYMBOL_PREFIX + "idlegif_901", idle_fr, clips,
        "anim_idles_default_anim.bytes", "anim_idles_default_kanim"))

    # walk：Claude 走路由 AI 直接生成朝右侧面，不再水平镜像
    walk_fr = build_frames(gif_path("01_基础移动/走路.gif"))
    n = len(walk_fr)
    clips = [
        ("floor_floor_1_0_pre", [0]),
        ("floor_floor_1_0_loop", list(range(n))),
        ("floor_floor_1_0_pst", [n - 1]),
    ]
    items.append(mb.make_item(
        "walk", "行走", "走路.gif", SYMBOL_PREFIX + "walkgif_901", walk_fr, clips,
        "anim_loco_new_anim.bytes", "anim_loco_new_kanim"))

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
        if k not in man:
            raise KeyError("deepseek manifest missing kind: " + k)
        cfg = copy.deepcopy(man[k])
        cfg["gif"] = rel
        # Claude 生成素材本身为朝右侧面/背面，不再套用 deepseek 的水平镜像
        cfg.pop("mirror_frames", None)
        out[k] = cfg
    os.makedirs(CL_WORK, exist_ok=True)
    p = os.path.join(CL_WORK, "manifest.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", p, "kinds", len(out))
    return p


def build_extra_packs(manifest_path):
    cmd = [
        sys.executable, os.path.join(ROOT, "tools", "build_extra_packs.py"),
        "--manifest", manifest_path,
        "--gif-dir", CL_DIR,
        "--skin-prefix", SKIN_PREFIX,
        "--symbol-prefix", SYMBOL_PREFIX,
    ]
    print("run:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    report = json.load(open(os.path.join(CL_WORK, "build_report.json"), encoding="utf-8"))
    return [r["pack"] for r in report], report


def build_icon():
    im = Image.open(gif_path("01_基础移动/待机.gif"))
    im.seek(0)
    rgb, al = cut_fake_bg(np.array(im.convert("RGB")))
    f = Image.fromarray(np.dstack([rgb, al]), "RGBA")
    ys, xs = np.where(al > 8)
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
    # 只同步 Claude 自己的包，不动 deepseek 文件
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
    # 合并成单个 8192x4096 图集：Human 批次最多 11 个 atlas 槽位，单包可避免红框
    import merge_skin_packs
    merge_skin_packs.merge_skin("claude", copy_to_mods=False)
    all_packs = [BASE_PACK]
    if not args.no_deploy:
        merge_skin_packs.deploy_merged("claude")
        deploy([], icon)
    print("DONE packs:", all_packs)


if __name__ == "__main__":
    main()