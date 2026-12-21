# -*- coding: utf-8 -*-
"""把 bury/climb/idle/walk/pole 五个基础贴图包合并成 1 个 skin_whale_base（1 张 4096 图集，5 个 symbol）。
目的：减少 Human 批次占用的 atlas 数量，修复 Atlas overflow / 游戏内红框。
"""
import os, sys, json, struct
import numpy as np
from PIL import Image

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_bury_gif import build_frames, cut_fake_bg, sdbm_lower, kstr, TW, TH, SCALE, FLOOR_Y, FLOOR_POLE_CLIPS, PIC, load_floor_fix
from build_extra_packs import KANIM_DIR, MAX_TEX
from kanimtool.parser import Parser

OUT_PACK = "skin_whale_base"
FLOOR_FIX = load_floor_fix()


def foot_and_ty(frames):
    bottoms = []
    for f in frames:
        ys = np.where(np.array(f)[..., 3] > 8)[0]
        if len(ys):
            bottoms.append(int(ys.max()))
    foot_py = max(bottoms) if bottoms else 341
    up = FLOOR_Y + (foot_py - 180.0) * 2.0 * SCALE
    return foot_py, -up


def make_item(kind, zh, gif, sym, frames, clips, src_anim, vanilla):
    foot_py, ty = foot_and_ty(frames)
    n = len(frames)
    mask = np.zeros((TH, TW), bool)
    for f in frames:
        mask |= np.array(f)[..., 3] > 8
    ys, xs = np.where(mask)
    x0 = max(0, int(xs.min()) - 8); x1 = min(TW, int(xs.max()) + 9)
    y0 = max(0, int(ys.min()) - 8); y1 = min(TH, int(ys.max()) + 9)
    cw, ch = x1 - x0, y1 - y0
    tiles = [f.crop((x0, y0, x1, y1)) for f in frames]
    dcx = (x0 + cw / 2.0) - TW / 2.0
    dcy = (y0 + ch / 2.0) - TH / 2.0
    item = {
        "kind": kind, "zh": zh, "gif": gif,
        "cfg": {"fps": 10.0, "src_anim": src_anim, "vanilla": vanilla},
        "frames": n, "cell": [cw, ch], "tiles": tiles,
        "foot_py": foot_py, "ty": ty,
        "w_s": cw * 2.0 * SCALE, "h_s": ch * 2.0 * SCALE,
        "bcx": dcx * 2.0 * SCALE, "bcy": -dcy * 2.0 * SCALE,
        "clips": clips, "offsets": {},
        "sym": sym, "h_sym": sdbm_lower(sym),
        "y_fix": float(FLOOR_FIX.get(kind, 0.0)),
    }
    return item


def pack_all_tiles(items, ts):
    """把 5 个动作的全部帧瓦片按高度做 shelf 装箱，尽量用高分辨率塞进单张 4096 图集。"""
    rects = []   # (tw, th, item_idx, frame_idx)
    for ii, it in enumerate(items):
        cw, ch = it["cell"]
        tw = max(1, int(round(cw * ts)))
        th = max(1, int(round(ch * ts)))
        if tw > MAX_TEX or th > MAX_TEX:
            return None
        for fi in range(it["frames"]):
            rects.append((tw, th, ii, fi))
    rects.sort(key=lambda r: (-r[1], -r[0], r[2], r[3]))
    shelves = []  # [height, used_w]
    places = {}   # (ii, fi) -> (x, y, tw, th)
    for tw, th, ii, fi in rects:
        best = -1; best_gap = None
        for si, (sh, sw) in enumerate(shelves):
            if th <= sh and sw + tw <= MAX_TEX:
                gap = sh - th
                if best_gap is None or gap < best_gap:
                    best_gap = gap; best = si
        if best >= 0:
            x = shelves[best][1]; y = sum(s[0] for s in shelves[:best])
            shelves[best][1] += tw
            places[(ii, fi)] = (x, y, tw, th)
        else:
            y = sum(s[0] for s in shelves)
            shelves.append([th, tw])
            places[(ii, fi)] = (0, y, tw, th)
    used_h = sum(s[0] for s in shelves)
    if used_h > MAX_TEX:
        return None
    return used_h, places


def emit_base_pack(items, ts, places):
    outdir = os.path.join(KANIM_DIR, OUT_PACK)
    os.makedirs(outdir, exist_ok=True)
    atlas = Image.new("RGBA", (MAX_TEX, MAX_TEX), (0, 0, 0, 0))
    for ii, it in enumerate(items):
        it["uv"] = []
        for fi, tile in enumerate(it["tiles"]):
            x, y, tw, th = places[(ii, fi)]
            if tile.size != (tw, th):
                tile = tile.resize((tw, th), Image.LANCZOS)
            atlas.paste(tile, (x, y))
            it["uv"].append((x / MAX_TEX, y / MAX_TEX, (x + tw) / MAX_TEX, (y + th) / MAX_TEX))
    atlas.save(os.path.join(outdir, OUT_PACK + "_0.png"))

    out = bytearray()
    out += b"BILD" + struct.pack("<iii", 10, len(items), 1) + kstr(OUT_PACK)
    for it in items:
        out += struct.pack("<iiiii", it["h_sym"], it["h_sym"], 0, 0, it["frames"])
        for fi in range(it["frames"]):
            out += struct.pack("<iii", fi, 1, 0)
            out += struct.pack("<4f", it["bcx"], it["bcy"], it["w_s"], it["h_s"])
            out += struct.pack("<4f", *it["uv"][fi])
    out += struct.pack("<i", len(items))
    for it in items:
        out += struct.pack("<i", it["h_sym"]) + kstr(it["sym"])
    open(os.path.join(outdir, OUT_PACK + "_build.bytes"), "wb").write(out)

    aout = bytearray()
    aout += b"ANIM" + struct.pack("<iiii", 5, 3650, 92, sum(len(it["clips"]) for it in items))
    for it in items:
        for cname, idxs in it["clips"]:
            aout += kstr(cname) + struct.pack("<if", 0, float(it["cfg"].get("fps", 10.0))) + struct.pack("<i", len(idxs))
            for fi in idxs:
                by = it["ty"] + it.get("y_fix", 0.0)
                aout += struct.pack("<4f", 0.0, by, it["w_s"], it["h_s"])
                aout += struct.pack("<i", 1)
                aout += struct.pack("<iiii", it["h_sym"], fi, 0, 0)
                aout += struct.pack("<4f", 1.0, 1.0, 1.0, 1.0)
                aout += struct.pack("<6f", 1.0, 0.0, 0.0, 1.0, 0.0, by)
                aout += struct.pack("<f", 0.0)
    aout += struct.pack("<i", 0)
    aout += struct.pack("<i", len(items))
    for it in items:
        aout += struct.pack("<i", it["h_sym"]) + kstr(it["sym"])
    open(os.path.join(outdir, OUT_PACK + "_anim.bytes"), "wb").write(aout)


def main():
    items = []

    # bury: 1.gif -> 独立 clip 名 whale_bury_pre（避免和 eat/equip/tube 的 working_pre 冲突），
    # 游戏内由 ModInfo.Play 前缀在埋地状态下把 working_pre 重定向到它
    fr = build_frames(os.path.join(PIC, "1.gif"))
    items.append(make_item("bury", "埋地", "1.gif", "burygif_901", fr,
                           [("whale_bury_pre", list(range(len(fr))))],
                           "anim_bury_dupe_anim.bytes", "anim_bury_dupe_kanim"))

    # climb: 2.gif -> 6 个爬梯 clip（向下方向反向）
    fr = build_frames(os.path.join(PIC, "2.gif"))
    n = len(fr)
    clips = []
    for cname, m, rev in [
        ("ladder_ladder_0_1_pre", 1, False), ("ladder_ladder_0_1_loop", 30, False), ("ladder_ladder_0_1_pst", 1, False),
        ("ladder_ladder_0_-1_pre", 1, True), ("ladder_ladder_0_-1_loop", 30, True), ("ladder_ladder_0_-1_pst", 1, True),
    ]:
        cnt = min(m, n)
        if cname.endswith("_pre"): idx = list(range(cnt))
        elif cname.endswith("_pst"): idx = list(range(n - cnt, n))
        else: idx = list(range(n))
        if rev: idx = idx[::-1]
        clips.append((cname, idx))
    # 表情/状态复用：梯子上呼吸与疲劳沿用爬梯 GIF 的连续帧，避免静态帧看起来没动画
    clips += [
        ("ladder_breathe_pre", list(range(min(6, n)))),
        ("ladder_breathe_loop", list(range(n))),
        ("ladder_breathe_pst", list(range(max(0, n - 6), n))),
        ("ladder_fatigue_pre", list(range(min(6, n)))),
        ("ladder_fatigue_loop", list(range(n))),
        ("ladder_fatigue_pst", list(range(max(0, n - 6), n))),
    ]
    items.append(make_item("climb", "爬梯", "2.gif", "climbgif_901", fr, clips,
                           "anim_climb_slow_anim.bytes", "anim_climb_slow_kanim"))

    # idle: 3.gif + 5.gif#6 追加为梯子/滑竿待机帧
    fr = build_frames(os.path.join(PIC, "3.gif"))
    im5 = Image.open(os.path.join(PIC, "5.gif"))
    im5.seek(6)
    rgb5, al5 = cut_fake_bg(np.array(im5.convert("RGB")))
    f5 = Image.fromarray(np.dstack([rgb5, al5]), "RGBA")
    ys5, xs5 = np.where(al5 > 8)
    ma = np.zeros((TH, TW), bool)
    for f in fr: ma |= np.array(f)[..., 3] > 8
    _, xm = np.where(ma)
    dx = int(round((xm.min() + xm.max()) / 2.0 - (xs5.min() + xs5.max()) / 2.0))
    foot_py0, _ = foot_and_ty(fr)
    dy = foot_py0 - int(ys5.max())
    f5s = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    f5s.paste(f5, (dx, dy))
    fr.append(f5s)
    main_n = len(fr) - 1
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
    items.append(make_item("idle", "待机", "3.gif", "idlegif_901", fr, clips,
                           "anim_idles_default_anim.bytes", "anim_idles_default_kanim"))

    # walk: 4.gif 整帧水平镜像
    fr = [f.transpose(Image.FLIP_LEFT_RIGHT) for f in build_frames(os.path.join(PIC, "4.gif"))]
    n = len(fr)
    clips = [
        ("floor_floor_1_0_pre", list(range(1))),
        ("floor_floor_1_0_loop", list(range(n))),
        ("floor_floor_1_0_pst", [n - 1]),
    ]
    items.append(make_item("walk", "行走", "4.gif", "walkgif_901", fr, clips,
                           "anim_loco_new_anim.bytes", "anim_loco_new_kanim"))

    # pole: 5.gif 三段动作；覆盖原版 anim_loco_firepole 全部 34 个 clip（含跳上/跳下/跨竿/竿梯衔接），
    # 名称统一加 whale_pole_ 前缀，由 ModInfo.Play/Queue 重定向，避免与原版 firepole 基础动画同名。
    fr = build_frames(os.path.join(PIC, "5.gif"))
    jump = list(range(0, 12)); up = list(range(12, 22)); down = list(range(22, 30))
    fp = Parser().parse_anim(
        open(os.path.join(ROOT, "work", "anims_src", "anim_loco_firepole_anim.bytes"), "rb").read())
    clips = []
    for an in fp.animations:
        nm = an.name
        if nm == "pole_pole_0_1_pre": idx = up[:1]
        elif nm == "pole_pole_0_1_loop": idx = up
        elif nm == "pole_pole_0_1_pst": idx = up[-1:]
        elif nm == "pole_pole_0_-1_pre": idx = down[:1]
        elif nm == "pole_pole_0_-1_loop": idx = down
        elif nm == "pole_pole_0_-1_pst": idx = down[-1:]
        elif nm.startswith("pole_floor_"): idx = jump[::-1]   # 从竿跳下/下竿：跳上段倒放
        else: idx = jump                                    # 跳上竿/跨竿/竿梯衔接：跳上段
        clips.append(("whale_pole_" + nm, idx))
    items.append(make_item("pole", "消防杆", "5.gif", "polegif_901", fr, clips,
                           "anim_loco_firepole_anim.bytes", "anim_loco_firepole_kanim"))

    # 删除旧包输出目录
    outdir = os.path.join(KANIM_DIR, OUT_PACK)
    if os.path.isdir(outdir):
        for f in os.listdir(outdir):
            os.remove(os.path.join(outdir, f))
        os.rmdir(outdir)

    picked = None
    for pct in range(100, 29, -1):
        ts = pct / 100.0
        r = pack_all_tiles(items, ts)
        if r is not None:
            picked = (ts, r[0], r[1])
            break
    if picked is None:
        raise RuntimeError("无法塞进单张 4096 图集")
    tex_scale, used_h, places = picked
    emit_base_pack(items, tex_scale, places)
    pm = {it["kind"]: OUT_PACK for it in items}
    report = {
        "pack": OUT_PACK, "tex_scale": tex_scale, "used_h": used_h,
        "kinds": [
            {"kind": it["kind"], "zh": it["zh"], "frames": it["frames"], "cell": it["cell"],
             "clips": [c for c, _ in it["clips"]], "sym": it["sym"], "foot_py": it["foot_py"]}
            for it in items
        ],
    }
    json.dump(report, open(os.path.join(ROOT, "work", "gemini_gifs", "base_pack_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("packed", OUT_PACK, "tex_scale", tex_scale, "used_h", used_h, "kinds", [it["kind"] for it in items])
    print("pack_map", pm)


if __name__ == "__main__":
    main()