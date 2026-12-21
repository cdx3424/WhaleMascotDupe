# -*- coding: utf-8 -*-
"""把 work/anims_src 下全部 dupe 动作 anim 渲染成动图 webp，按类目分文件夹整理。
  --mode ours : 套上我们的新槽位（apply_rig）→ 我们的贴图
  --mode orig : 原版动画 + 原版贴图（对照用，同名同分段，画布同样固定）
输出: <out>/<类目>/<动作名>[__pN].webp + <out>/records.json
用法: python render_all.py --mode ours|orig [--workers N] [--only 关键] [--limit N] [--skip-existing]
"""
import os, sys, json, time, argparse, traceback

ROOT = r"D:\aiwork\queyang\AiMascotDupes"
REF = os.path.join(ROOT, "reference")
SRC = os.path.join(ROOT, "work", "anims_src")
KAN = os.path.join(ROOT, "work", "kanim", "whale_parts")
MAP = {"belt": "torso_901", "leg": "leg_901", "pelvis": "hip_901", "skirt": "skirt_901"}   # torso=12.png 上衣+围裙（自带领口，脖子贴图不再映射免得出界）；skirt=13.png 蓝裙+鲸尾；pelvis 下胯
FIXED = (-165.0, -215.0, 165.0, 100.0)      # 根空间固定保底画布 x0,y0,x1,y1
PART_BUDGET = 84                              # 每个 webp 最多帧数（超长动作分段）

_reg = None
_known = None
_mode = None

def _init_worker(mode):
    global _reg, _known, _mode
    _mode = mode
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from pathlib import Path
    from kanimtool.builder import BuildRegistry
    from kanimtool.parser import Parser
    p = Parser()
    body_bytes = open(os.path.join(REF, "body_comp_default_build.bytes"), "rb").read()
    body = p.parse_build(body_bytes)
    body_names = sorted(set(body.strings.values()))
    specs = [(Path(REF) / "body_comp_default_build.bytes", Path(REF) / "body_comp_default_0.png")]
    if mode == "ours":
        specs.append((Path(KAN) / "whale_parts_build.bytes", Path(KAN) / "whale_parts_0.png"))
        for gname in ("bury_gif", "climb_gif"):
            gifdir = Path(ROOT) / "work" / "kanim" / gname
            if (gifdir / (gname + "_build.bytes")).exists():
                specs.append((gifdir / (gname + "_build.bytes"), gifdir / (gname + "_0.png")))
    elif mode == "vanilla":
        # 原版流程：我们的 build 用原版同名符号(同哈希)后加载，直接覆盖原版符号；anim 一字不改
        vk = Path(ROOT) / "work" / "kanim" / "whale_vanilla"
        specs.append((vk / "whale_vanilla_build.bytes", vk / "whale_vanilla_0.png"))
    reg = BuildRegistry.from_files(specs, parser=p)
    if mode == "ours":
        reg.apply_mapping([(nm, MAP.get(nm)) for nm in body_names])
    known = set(s.hashes if False else () for s in [])
    known = set()
    for nm in body_names:
        known.add(nm)
    if mode == "ours":
        known.update(["head_901", "hairback_901", "eyes_901", "mouth_901",
                      "armUL_901", "armUR_901", "armFL_901", "armFR_901", "handL_901", "handR_901",
                      "leg_901", "legR_901", "burygif_901", "climbgif_901"])
    _reg = reg; _known = known

def _union_with_fixed(frames):
    x0, y0, x1, y1 = FIXED
    for fr in frames:
        cx, cy, w, h = fr.bbox
        x0 = min(x0, cx - w / 2); x1 = max(x1, cx + w / 2)
        y0 = min(y0, cy - h / 2); y1 = max(y1, cy + h / 2)
    return [((x0 + x1) / 2), ((y0 + y1) / 2), (x1 - x0), (y1 - y0)]

def process(name, outdir, scale=2.0):
    from kanimtool.parser import Parser
    from kanimtool.builder import AnimationBuilder, save_animation
    from PIL import Image
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    t0 = time.time()
    data = open(os.path.join(SRC, name + ".bytes"), "rb").read()
    stats = {}
    gif_actions = {"anim_bury_dupe_anim": ("bury_gif", "burygif_901"),
                   "anim_climb_slow_anim": ("climb_gif", "climbgif_901")}
    gif_sym = None
    if _mode == "ours" and name in gif_actions:
        gdir, gsym = gif_actions[name]
        ganim = os.path.join(ROOT, "work", "kanim", gdir, name + ".bytes")
        if os.path.exists(ganim):
            gif_sym = gsym
            # 整段改用完整 GIF 的整帧序列（单一符号），不再套骨架
            data = open(ganim, "rb").read()
            patched = data
    is_gif = gif_sym is not None
    if is_gif:
        pass
    elif _mode == "ours":
        from whale_rig import apply_rig
        # 轻微侧头（turned）动作集合：目前仅 bury_dupe
        patched, stats = apply_rig(data, turned=(name == "anim_bury_dupe_anim"))
    else:
        patched = data
    g = Parser().parse_anim(patched)
    name_of = g.strings
    # 只保留模板库里认识的符号（未知符号如服装附件直接丢）；非 dupe 动作（无躯干/头）跳过
    has_rig = False
    segs = []
    for an in g.animations:
        fr_ok = []
        for f in an.frames:
            if not len(f.elements):
                continue
            keep = []
            for e in f.elements:
                nm = name_of.get(e.symbol)
                if nm is not None and nm in _known:
                    keep.append(e)
                    if nm in ("torso", "arm_sleeve", "snapto_headshape", "head_901") or (gif_sym and nm == gif_sym):
                        has_rig = True
            f.elements = keep
            if keep:
                fr_ok.append(f)
        if not fr_ok:
            continue
        rep = 2 if an.name.endswith("_loop") else 1
        segs.append((an.name, fr_ok * rep))
    if not segs or not has_rig:
        return dict(name=name, ok=False, err="not a dupe body anim / no frames")
    parts = []; cur = []; cur_n = 0; cur_clips = []
    for cname, fr in segs:
        if cur and cur_n + len(fr) > PART_BUDGET:
            parts.append((cur, cur_clips)); cur = []; cur_n = 0; cur_clips = []
        cur.extend(fr); cur_n += len(fr); cur_clips.append(cname)
    if cur:
        parts.append((cur, cur_clips))
    base = name[5:-5] if name.startswith("anim_") and name.endswith("_anim") else name
    cat = base.split("_")[0]
    os.makedirs(os.path.join(outdir, cat), exist_ok=True)
    files = []
    for pi, (frames, clips) in enumerate(parts):
        bb = [0.0, 0.0, 320.0, 180.0] if is_gif else _union_with_fixed(frames)
        for fr in frames:
            fr.bbox = list(bb)
        builder = AnimationBuilder(_reg, frames, scale=scale, margins=0,
                                   resampling=Image.Resampling.BICUBIC, measure_methods=("frame",))
        images = [builder.draw_frame(i) for i in range(len(frames))]
        if is_gif:
            # 1.gif 每帧 100ms，原样保留；无损 WebP 以免整帧背景/细线发糊
            import io
            buf = io.BytesIO()
            images[0].save(buf, format="webp", save_all=True, append_images=images[1:],
                           duration=100, loop=0, lossless=True, quality=80, method=4)
            blob = buf.getvalue()
        else:
            blob = save_animation(images, format="webp", frame_rate=30.0)
        fn = base + ("" if len(parts) == 1 else f"__p{pi + 1}") + ".webp"
        rel = cat + "/" + fn
        open(os.path.join(outdir, rel), "wb").write(blob)
        files.append(dict(file=rel, frames=len(frames), clips=clips, bytes=len(blob)))
        del images, builder
    return dict(name=name, ok=True, cat=cat, files=files, sec=round(time.time() - t0, 2),
                misses=stats.get("misses", {}))

def _worker(args):
    name, outdir, scale = args
    try:
        return process(name, outdir, scale)
    except Exception as e:
        return dict(name=name, ok=False, err=f"{type(e).__name__}: {e}", tb=traceback.format_exc()[-600:])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("ours", "orig", "vanilla"), default="ours")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--scale", type=float, default=2.0)
    ap.add_argument("--skip-existing", action="store_true")
    a = ap.parse_args()
    out = a.out or os.path.join(ROOT, "work",
                                "preview_all" if a.mode == "ours" else ("preview_orig" if a.mode == "orig" else "preview_vanilla"))
    os.makedirs(out, exist_ok=True)
    names = sorted(x[:-6] for x in os.listdir(SRC) if x.endswith(".bytes"))
    if a.only:
        kws = [k for k in a.only.split(",") if k]
        names = [n for n in names if any(k in n for k in kws)]
    rec_path = os.path.join(out, "records.json")
    records = {}
    if os.path.exists(rec_path):
        try:
            records = {r["name"]: r for r in json.load(open(rec_path, encoding="utf-8"))}
        except Exception:
            records = {}
    if a.skip_existing:
        names = [n for n in names if not (records.get(n, {}).get("ok"))]
    if a.limit:
        names = names[:a.limit]
    todo = [(n, out, a.scale) for n in names]
    t0 = time.time(); done = 0; ok = 0
    if a.workers <= 1:
        _init_worker(a.mode)
        it = map(_worker, todo); pool = None
    else:
        import multiprocessing as mp
        pool = mp.Pool(a.workers, initializer=_init_worker, initargs=(a.mode,))
        it = pool.imap_unordered(_worker, todo, chunksize=1)
    logf = open(os.path.join(out, "render_log.txt"), "a", encoding="utf-8")
    for r in it:
        done += 1
        records[r["name"]] = r
        if r.get("ok"):
            ok += 1
        else:
            line = f"[FAIL] {r['name']}: {r.get('err')}"
            print(line, flush=True); logf.write(line + "\n"); logf.flush()
        if done % 5 == 0 or done == len(todo):
            json.dump(list(records.values()), open(rec_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            el = time.time() - t0
            msg = f"[{done}/{len(todo)}] ok={ok} fail={done-ok} elapsed={el:.0f}s eta={el/done*(len(todo)-done):.0f}s"
            print(msg, flush=True); logf.write(msg + "\n"); logf.flush()
    if pool:
        pool.close(); pool.join()
    logf.close()
    json.dump(list(records.values()), open(rec_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("ALL DONE ok=", sum(1 for r in records.values() if r.get("ok")), "of", len(records), flush=True)

if __name__ == "__main__":
    main()