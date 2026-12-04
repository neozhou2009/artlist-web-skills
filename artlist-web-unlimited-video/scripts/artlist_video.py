#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Artlist 网页 Unlimited 视频生成（CDP + Playwright）

用法:
  python artlist_video.py --prompt-file prompt.txt --out out.mp4 \
      --model "Gemini Omni 1.2 Flash" --ratio 16:9 --res 720p [--prepare-only]

前提:
  1. 用独立 profile 启动 Chrome（登录过一次 Artlist），脚本也会自动拉起:
     chrome.exe --remote-debugging-port=9222 --user-data-dir="C:\\chrome-cdp-profile"
  2. 该窗口已登录 Artlist；本脚本不代替人工登录，也不处理验证码。
  3. 需要能运行 Playwright 的 Python 解释器（见同目录 requirements.txt）。

流程: 选模型 -> 设画幅/分辨率 -> 确认 Unlimited 开启
      -> set_input_files 挂参考素材（不弹系统文件框、不点上传菜单）
      -> 填提示词 -> Generate -> 等新素材 -> 打开详情 -> Download -> 存到 --out

注意: Unlimited 只覆盖网页显示 ∞ 的分辨率/时长档位；出现非 ∞ 档位会扣积分，脚本只提示不代扣。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

CDP = os.environ.get("ARTLIST_CDP", "http://127.0.0.1:9222")
if os.name == "nt":
    _default_chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    _default_profile = r"C:\chrome-cdp-profile"
elif sys.platform == "darwin":
    _default_chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    _default_profile = os.path.expanduser("~/.artlist-cdp-profile")
else:
    _default_chrome = shutil.which("google-chrome") or shutil.which("chromium") or "google-chrome"
    _default_profile = os.path.expanduser("~/.artlist-cdp-profile")
CHROME = os.environ.get("ARTLIST_CHROME", _default_chrome)
PROFILE = os.environ.get("ARTLIST_PROFILE", _default_profile)
VIDEO_URL = "https://toolkit.artlist.io/new?mode=video"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def ensure_chrome(url, timeout=45):
    """9222 没响应就用独立 profile 拉起 Chrome；登录态保存在 PROFILE 里。"""
    def alive():
        try:
            with urllib.request.urlopen(CDP + "/json/version", timeout=2) as r:
                return r.status == 200
        except Exception:
            return False

    if alive():
        log("cdp chrome: already running")
        return
    if not os.path.exists(CHROME):
        raise SystemExit(f"Chrome not found: {CHROME}")
    log("cdp chrome: starting")
    subprocess.Popen(
        [CHROME, f"--remote-debugging-port={CDP.split(':')[-1].rstrip('/')}", f"--user-data-dir={PROFILE}",
         "--no-first-run", "--no-default-browser-check", "--new-window", url],
        creationflags=getattr(subprocess, "DETACHED_PROCESS", 0)
        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + timeout
    while time.time() < deadline:
        if alive():
            log("cdp chrome: ready")
            return
        time.sleep(1)
    raise SystemExit("cdp chrome did not come up; check the profile and login state")


def connect(pw):
    """复用已打开的 Artlist 视频页，没有就新开。"""
    browser = pw.chromium.connect_over_cdp(CDP, no_defaults=True)
    ctx = browser.contexts[0]
    pages = [p for p in ctx.pages if "artlist.io" in p.url]
    page = pages[-1] if pages else (ctx.pages[0] if ctx.pages else ctx.new_page())
    page.bring_to_front()
    if "mode=video" not in page.url:
        page.goto(VIDEO_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
    return page


def reset_ui(page):
    """清掉残留弹层；面板开着时控件会被遮挡，读文本/点击都会超时。"""
    for _ in range(3):
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
    try:
        page.get_by_role("button", name="Close modal").click(timeout=1500)
        page.wait_for_timeout(500)
    except Exception:
        pass
    page.wait_for_timeout(800)


def select_model(page, model):
    cur = page.get_by_role("button", name="Select model").inner_text().strip()
    if cur.startswith(model):
        log(f"model already: {cur}")
        return
    page.get_by_role("button", name="Select model").click()
    page.wait_for_timeout(1200)
    # 模型列表项是 role=button 的 MUI 列表项，不是 menuitem；按首行前缀匹配
    ok = page.evaluate("""(n) => {
        const items = [...document.querySelectorAll('[role=button]')];
        const el = items.find(e => (e.innerText || '').trim().split('\\n')[0].trim().startsWith(n));
        if (!el) return false;
        el.click();
        return true;
    }""", model)
    page.wait_for_timeout(2000)
    cur = page.get_by_role("button", name="Select model").inner_text().strip()
    log(f"model: {cur}")
    if not ok and not cur.startswith(model):
        raise SystemExit(f"Model not found: {model} (current: {cur!r})")


def click_option(page, text):
    """设置面板的选项是 MUI label 包隐藏 radio，get_by_role('radio') 定位不到，
    必须按可见文案找 label 后点击。"""
    return page.evaluate("""(t) => {
        const labels = [...document.querySelectorAll('label')];
        const el = labels.find(l => (l.innerText || '').trim() === t);
        if (!el) return false;
        el.click();
        return true;
    }""", text)


def set_settings(page, ratio, res):
    page.get_by_role("button", name="Open generation settings").click()
    page.wait_for_timeout(900)
    for value in (ratio, res):
        if not value:
            continue
        if not click_option(page, value):
            page.keyboard.press("Escape")
            raise SystemExit(f"设置项不存在: {value}")
        page.wait_for_timeout(700)
    page.keyboard.press("Escape")
    page.wait_for_timeout(800)
    cur = page.evaluate("""() => {
        const b = document.querySelector('button[aria-label="Open generation settings"]');
        return b ? (b.innerText || '').trim() : '?';
    }""")
    log("settings: " + cur.replace("\n", " "))


def ensure_unlimited(page):
    sw = page.get_by_role("switch", name="Unlimited")
    state = sw.get_attribute("aria-checked")
    if state != "true":
        sw.click()
        page.wait_for_timeout(600)
        state = sw.get_attribute("aria-checked")
    log(f"unlimited: {state}")
    if state != "true":
        raise SystemExit("Unlimited 未开启，停止生成（不擅自改用付费档）")
    btn = page.get_by_role("button", name="Generate").inner_text().strip()
    if "∞" not in btn and "Unlimited" not in btn:
        log(f"warning: generate button text = {btn!r}")


def attach(page, kind, paths):
    """程序化上传：直接对隐藏 input 调 set_input_files，不点上传按钮、不弹文件选择框。"""
    if not paths:
        return 0
    accept_prefix = "image/" if kind == "image" else "video/"
    sel = f'input[type=file][accept^="{accept_prefix}"]'
    n = page.locator(sel).count()
    if n != 1:
        raise SystemExit(f"{kind} input 数量异常: {n}（页面结构变了，先重新核对 DOM）")
    page.locator(sel).set_input_files(paths)
    log(f"{kind} refs set: {len(paths)}")
    time.sleep(6)
    return len(paths)


def fill_prompt(page, prompt):
    editor = page.locator('[contenteditable="true"]').first
    editor.click()
    page.keyboard.press("Meta+A" if sys.platform == "darwin" else "Control+A")
    page.keyboard.press("Backspace")
    editor.fill(prompt)
    page.wait_for_timeout(600)
    log(f"prompt: {len(prompt)} chars")


def snapshot_assets(page):
    return set(page.locator('a[href*="assetId="]').evaluate_all(
        "els => els.map(e => e.getAttribute('href'))"))


def generate_and_wait(page, timeout=900):
    before = snapshot_assets(page)
    page.get_by_role("button", name="Generate").click()
    log("generate clicked")
    deadline = time.time() + timeout
    while time.time() < deadline:
        page.wait_for_timeout(6000)
        try:
            fresh = [h for h in snapshot_assets(page) - before]
            if fresh:
                log(f"new asset: {fresh[0][:120]}")
                return fresh[0]
        except Exception:
            pass
    raise SystemExit("等待超时；先去 Artlist 任务列表确认是否已提交，不要重复提交")


def download(page, href, out_path):
    asset_id = href.split("assetId=")[1].split("&")[0]
    page.locator(f'a[href*="assetId={asset_id}"]').first.click(timeout=30000)
    page.wait_for_timeout(4000)
    # no_defaults 连接下 Playwright 不接管下载事件，改用页面级 CDP 指定下载目录后轮询
    out_dir = os.path.dirname(os.path.abspath(out_path))
    before = set(os.listdir(out_dir))
    try:
        cdp = page.context.new_cdp_session(page)
        cdp.send("Page.setDownloadBehavior", {"behavior": "allow", "downloadPath": out_dir})
        log("download behavior: page-level allow")
    except Exception as exc:
        log(f"warning: set download behavior failed: {exc}")
    page.get_by_role("button", name="Download").first.click(timeout=30000)
    deadline = time.time() + 600
    while time.time() < deadline:
        page.wait_for_timeout(3000)
        fresh = [f for f in sorted(set(os.listdir(out_dir)) - before)
                 if not f.endswith(".crdownload") and not f.startswith(".")]
        if fresh:
            src = os.path.join(out_dir, fresh[0])
            os.replace(src, out_path)
            log(f"saved: {out_path} ({os.path.getsize(out_path)} bytes)")
            return
    raise SystemExit("Download timed out; check the Artlist asset page")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True, help="提示词文本文件（UTF-8）")
    ap.add_argument("--out", required=True, help="输出视频路径")
    ap.add_argument("--model", default="Gemini Omni 1.2 Flash")
    ap.add_argument("--ratio", default="16:9", help="Auto/16:9/9:16，以页面选项为准")
    ap.add_argument("--res", default="720p", help="360p/720p 通常带 ∞；1080p/4K 会扣积分")
    ap.add_argument("--image-refs", default="", help="图片参考，绝对路径，分号分隔")
    ap.add_argument("--video-refs", default="", help="视频参考，绝对路径，分号分隔")
    ap.add_argument("--prepare-only", action="store_true", help="只准备不提交")
    ap.add_argument("--shot", default="", help="准备完成后截图路径")
    args = ap.parse_args()

    prompt = open(args.prompt_file, encoding="utf-8").read().strip()
    if not prompt:
        raise SystemExit("prompt 为空")
    imgs = [p for p in args.image_refs.split(";") if p.strip()]
    vids = [p for p in args.video_refs.split(";") if p.strip()]
    for p in imgs + vids:
        if not os.path.isfile(p):
            raise SystemExit(f"缺少素材: {p}")
    if not args.prepare_only and os.path.exists(args.out):
        raise SystemExit(f"输出已存在: {args.out}")

    ensure_chrome(VIDEO_URL)
    pw = sync_playwright().start()
    try:
        page = connect(pw)
        reset_ui(page)
        select_model(page, args.model)
        set_settings(page, args.ratio, args.res)
        ensure_unlimited(page)
        attach(page, "image", imgs)
        attach(page, "video", vids)
        fill_prompt(page, prompt)
        if args.shot:
            page.screenshot(path=args.shot)
            log(f"screenshot: {args.shot}")
        if args.prepare_only:
            log("prepared only; no generation submitted")
            return
        href = generate_and_wait(page)
        download(page, href, args.out)
        print("RESULT " + json.dumps({"asset": href, "out": args.out,
                                      "model": args.model, "ratio": args.ratio,
                                      "res": args.res}, ensure_ascii=False))
    finally:
        pw.stop()


if __name__ == "__main__":
    main()
