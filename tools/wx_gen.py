# -*- coding: utf-8 -*-
"""调用本机 Unsloth Studio API（Edit 模式）生成部件图。
用法: python wx_gen.py <init_image> <out_png> "<prompt>" [seed] [width] [height]
prompt 会自动在前面加上固定的透明底指令（若未以 This is 开头）。
"""
import sys, os, json, time, base64, urllib.request, urllib.error

BASE = "http://127.0.0.1:8888"
SECRET_FILE = r"C:\Users\17563\.unsloth\studio\auth\.desktop_secret"
MODEL = "unsloth/Qwen-Image-2.1-Turbo-GGUF"
PREF = "This is an RGBA image with transparency."


def _req(path, data=None, token=None, method=None, raw=False, timeout=120):
    url = BASE + path
    headers = {}
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    if token:
        headers["Authorization"] = "Bearer " + token
    r = urllib.request.Request(url, data=body, headers=headers, method=method or ("POST" if body is not None else "GET"))
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            b = resp.read()
            return b if raw else json.loads(b.decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            print("[HTTP]", e.code, e.read().decode("utf-8", "replace")[:800], file=sys.stderr)
        except Exception:
            pass
        raise


def login():
    sec = open(SECRET_FILE, encoding="utf-8").read().strip()
    j = _req("/api/auth/desktop-login", {"secret": sec})
    tok = None
    for k in ("token", "access_token", "accessToken", "jwt"):
        if isinstance(j, dict) and j.get(k):
            tok = j[k]; break
    if not tok and isinstance(j, dict) and isinstance(j.get("data"), dict):
        for k in ("token", "access_token", "accessToken"):
            if j["data"].get(k):
                tok = j["data"][k]; break
    if not tok:
        raise SystemExit(f"login resp no token: {str(j)[:400]}")
    return tok


def generate(init_image_path, prompt, out_path, seed=1, width=704, height=832, timeout=180):
    tok = login()
    if not prompt.startswith("This is"):
        prompt = PREF + prompt
    ext = os.path.splitext(init_image_path)[1].lower().lstrip(".") or "png"
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"
    b64 = base64.b64encode(open(init_image_path, "rb").read()).decode("ascii")
    body = {"prompt": prompt, "init_image": f"data:{mime};base64,{b64}", "workflow": "edit",
            "width": width, "height": height, "reference_resolution": 512,
            "steps": 8, "guidance": 1.0, "seed": seed, "model": MODEL, "allow_oversized": True}
    t0 = time.time()
    j = _req("/api/inference/images/generate", body, token=tok, timeout=timeout)
    img_id = None
    if isinstance(j, dict):
        if j.get("images"):
            img_id = j["images"][0].get("id") or j["images"][0].get("image_id")
        if not img_id:
            for k in ("id", "image_id", "job_id"):
                if j.get(k):
                    img_id = j[k]; break
    if not img_id:
        raise SystemExit(f"generate resp no id: {str(j)[:500]}")
    # 轮询：直接按 gallery/<id>/file 下载；404 时稍等重试
    data = None
    for _ in range(60):
        try:
            data = _req(f"/api/inference/images/gallery/{img_id}/file", token=tok, raw=True, timeout=120)
            if data[:4] == b"\x89PNG" or data[:3] == b"\xff\xd8\xff":
                break
            data = None
        except urllib.error.HTTPError as e:
            if e.code not in (404, 202, 409, 425):
                raise
        time.sleep(2)
    if not data:
        raise SystemExit(f"download failed id={img_id}")
    open(out_path, "wb").write(data)
    print(f"[ok] {os.path.basename(out_path)} <- id={img_id} {len(data)}B {time.time()-t0:.1f}s")
    # 不再自动卸载图片模型：保持常驻（用户要求，别动生图模型）


if __name__ == "__main__":
    a = sys.argv[1:]
    init, out, prompt = a[0], a[1], a[2]
    seed = int(a[3]) if len(a) > 3 else 1
    w = int(a[4]) if len(a) > 4 else 704
    h = int(a[5]) if len(a) > 5 else 832
    generate(init, prompt, out, seed, w, h)