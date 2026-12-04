# 跨平台运行说明（Windows / macOS / Linux）

两个脚本原先按 Windows 写死了 Chrome 路径与快捷键，并且依赖 Playwright 的默认注入。本次更新后可在 macOS、Linux 上直接运行，Windows 行为保持不变。以下为 macOS 实测记录（2026-12-03）。

## 依赖

```bash
python3 -m pip install -r requirements.txt   # playwright>=1.50,<2
```

不需要 `playwright install`：脚本连接本机已安装的 Chrome/Chromium，不下载自带内核。

## 浏览器路径与登录 profile

脚本按操作系统给默认值，均可被环境变量覆盖：

| 系统 | 默认 CHROME | 默认 PROFILE |
| --- | --- | --- |
| Windows | `C:\Program Files\Google\Chrome\Application\chrome.exe` | `C:\chrome-cdp-profile` |
| macOS | `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` | `~/.artlist-cdp-profile` |
| Linux | `google-chrome` 或 `chromium`（自动探测） | `~/.artlist-cdp-profile` |

覆盖方式：`ARTLIST_CHROME`、`ARTLIST_PROFILE`、`ARTLIST_CDP`。启动端口由 `ARTLIST_CDP` 的端口决定，便于避开本机已被占用的 9222。

首次运行会拉起一个独立 Chrome 窗口，需要在该窗口**人工登录**一次 Artlist；登录态保存在上面这个 profile 目录里，不要删除它。脚本不处理密码、验证码与两步验证。

macOS 示例：

```bash
python3 scripts/artlist_storyboard.py --name TEST --prompt-file ./prompt.txt \
  --out ./candidate.png --ratio 16:9 --prepare-only
```

## 本次改动对应的三个兼容问题

1. **Chrome 路径 / profile 写死 Windows**：改成分平台默认值 + 环境变量覆盖。
2. **提示词全选 `Control+A`**：macOS 无效，改为 `Meta+A`，其他系统仍用 `Control+A`。
3. **Playwright 与新版 Chrome 不兼容**：Chrome 158 + Playwright 1.65 在 `connect_over_cdp` 默认注入下报 `Browser.setDownloadBehavior: Browser context management is not supported`。改用 `no_defaults=True` 连接后，Playwright 不再接管下载事件，因此下载改为页面级 CDP `Page.setDownloadBehavior` 指定目录后轮询新文件。

## 与旧版文档不一致的当前页面结构

2026-12 实测网页已经和 SKILL.md 里 2026-11 的记录不同，脚本已按新结构适配并保留旧结构兜底：

- 模型列表项是 `role=button` 的 MUI 列表项，不是 `menuitem`；
- 生成设置项是 `label` 包裹的隐藏 radio，`get_by_role("radio")` 定位不到，需按可见文案点 `label`；
- 张数选项文案是 `1`，不是 `1 image`。

## 实测记录

- 生图：Nano Banana 2.1 / 1K / 16:9 / Medium，Unlimited 开启，约 25 秒出图，1376×768 PNG。
- 视频：Gemini Omni 1.2 Flash / 720p / 16:9 / 5 秒，Unlimited 开启，约 48 秒出片，1280×720 H.264 + AAC。

以上为单次实测，不代表其他账户或后续页面结构仍然可用；提交前仍以网页实际显示的 Unlimited 与参数为准。
