---
name: artlist-web-unlimited-video
description: Generate videos in Artlist website Unlimited mode using Seedance 2.0 Mini, Gemini Omni 1.2 Flash, or MiniMax H3 Max, including reference uploads, clip tracking, downloads, and assembly.
---

# Artlist 网页 Unlimited 视频工作流

当用户要求用 Artlist 网页的免费或 Unlimited 视频额度生成视频时使用。通过浏览器操作 Artlist 网站；先检查当前登录账户、套餐和网页显示的 Unlimited 状态。MCP 生成与网页 Unlimited 的计费资格可能不同，不能假定 MCP 调用免费。

## 准备

1. 确认用户要求的模型、镜头、提示词、画幅、时长、音频和交付方式。用户指定的模型和参数优先；未指定时默认使用 Gemini Omni 1.2 Flash、720p、5 秒、原生音频方案。画幅按项目要求选择。
2. 图片、视频和音频参考均按镜头需要选择，并非必选。只有需要时，才从用户指定位置或 Toonflow 素材中找到并上传对应参考，核对素材身份和用途。首帧不是必需项；需要首帧时明确选为 Start Frame。参考能力和数量以网页当前模型界面为准。
3. 对多镜头任务，先整理镜头编号、提示词、参考素材和提交顺序。将长动作拆为可剪辑的镜头；有连续动作时按需求衔接，但不要默认所有镜头都使用上一片尾帧。
4. 用户要求保留完整提示词或测试其效果时，把适用的完整全局指导（如人物表演和风格）逐段保留，再附该段具体画面、动作、台词与声音；尽量保留相关原文，不擅自压缩。按段分配原台词，避免将全片同时塞入每个 5 秒镜头；时长与台词密度可能限制实际效果，不能保证模型逐字执行。
5. 建立原始素材、上传类型、界面引用标签和用途的对应表。标签以网页实际分配为准，不假定文件顺序、图片顺序或不同模型的标签规则相同。确认提示词里的标签是网页识别的引用，且对应正确素材。

若图片参考是故事板或分镜图，实际提交的提示词须说明：仅提取镜头内容，不复制格线、标签、字幕、拼贴版式；本条视频只表现指定镜头。提交前核对防混入约束已写入提示词正文。

## 模型分支

- **Seedance 2.0 Mini**：本次实测 480p、5 秒、16:9、Unlimited 可生成含音轨视频；五张图片和一段音频可作为参考。2026-11 的一次操作中，Recreate 恢复了图片却没有恢复音频，因此复用时逐项检查实际素材和标签，缺失则重新上传。音频超过网页当时限制时，在保留原件的前提下制作适合的副本，并记录实际上传版本；曾使用 14.8 秒副本，不能把它当作永久限制。
- **Gemini Omni 1.2 Flash**：2026-11 在网页模型列表中显示支持多类型参考及原生音频；已在选择器设置 9:16、720p、5 秒，生成面板 Unlimited 开关显示开启。切换模型后逐一核验参考缩略图、实际标签、时长、分辨率与 Unlimited；模型列表的常规积分标价不等于 Unlimited 实际扣费，提交前以生成面板当前状态为准。EP002 S065 已生成，用户认为该镜头效果优于 Seedance 2.0 Mini；这是单镜头主观评价，后续结果仍须逐条核验。
- **MiniMax H3 Max**：2026-11-05 在当前账户网页中选定 16:9、480p、5 秒后，Unlimited 显示开启；这只是设置与界面资格检查，并非该分支实际免费生成测试。当前素材菜单可选择图片和视频，音频参考呈禁用状态；这不代表生成视频必然无音轨。提交前重新检查素材类型、数量、音频生成选项和 Unlimited 资格，不把 Seedance 的多模态能力或操作结果直接套用到本模型。不要与 MiniMax H3 或 H3 Max Turbo 混淆。

## 网页提交

### 本地参考素材上传规则

- **遇到「打开菜单 → 选文件」被重渲染打断时，停止重试这一流程。** 首选真实 Chrome 独立登录 profile + Playwright CDP，重新定位对应类型的文件 input，使用 `locator.set_input_files(绝对路径或列表)`；这不需要系统选择框。若有多个 input，依据当前入口、accept/multiple 和所在容器确认目标，不盲用 first()/nth()。上传前清理本次无关素材，上传后确认完成状态、缩略图、类型与实际标签。
- 这要求宿主可运行 Playwright 并连接本机 Chrome；只有截图点击的环境应先说明能力缺口，改从素材库选已入库素材。不能把 Artlist MCP 上传的 assetId 视为已挂载到网页，也不能推定 MCP 生成享有网页 Unlimited。
- 本仓库生图脚本只覆盖 Nano Banana 2.1 图片参考，**不能用来生成视频或声称视频/音频上传已验证**。视频按当前模型入口定位 input；下面保留 Start Frame JPG 的历史单次 chooser 成功记录，仅作为限定备用路径。

- 不要把图像生成页遇到的上传错误简单套到视频页：当前已有一次实测，Artlist Video 的 Start Frame → Upload Image 使用 Playwright `filechooser` / `chooser.setFiles` 上传本地 JPG 成功，并显示 Start Frame 缩略图。但这只证明该页面、该素材类型和该次状态可用，不保证其他模型、视频/音频参考入口或未来页面都相同。
- 若当前 CDP 页面存在对应的 `input[type=file]`，优先通过 Playwright `set_input_files` 直接赋值，避免系统文件窗口；上传后确认素材缩略图、类型和网页实际标签。若对应输入不存在或路径不适用，Start Frame 图片可按下方已验证的 chooser 路径操作一次。
- chooser 路径只在 Artlist 视频页面可见对应上传入口时使用：先监听 filechooser，再点击对应上传控件并 `chooser.setFiles(绝对路径)`；等待完成并核实缩略图。若出现 `element not visible`、页面状态变化、未出现 chooser 或上传未完成，不要连续重试同一路径，也不要提交缺少素材的生成；改用 CDP 隐藏 input（若存在），否则从网页素材库选择已入库素材；仍不可用时说明阻碍并停下。不要把 Image 页的历史失败当作视频页必然失败，也不要把视频 Start Frame 的成功推广成所有类型已验证。
- 使用 Artlist 的 Use as → Extract Frame → Use Frame 路径时，素材由网页内部转接；仍需确认正确帧已作为 Start Frame 添加。

1. 使用已登录的 Artlist 网页，在 Video 中选择用户指定的模型，设置实际支持的分辨率、时长、画幅和音频。检查 Unlimited 开关处于开启状态，且网页对本次设置显示适用 Unlimited 免费生成；不能根据旧记录推断当前价格或资格。
2. 填入该镜头提示词，并按需要添加参考素材。提交前从网页实际状态核对模型、参数、参考和 Unlimited。若 Unlimited 不可用、额度受限或网页显示需要扣点，不要擅自改用付费生成；说明具体情况，由用户决定。
3. 用户已授权本次生成时，正常完成网页上的普通确认；受工具或平台强制约束的确认和登录要求按实际规则处理，不尝试绕过。网页布局、模型能力和套餐可能变化，以当前界面为准。
4. 按项目约定提交并跟踪任务。单条失败可记录并继续；多个连续失败时停止，诊断原因。重试前核对对应镜头与参考，避免重复提交已成功任务。
5. 每段提交前核对镜号、完整实际提示词、所有参考及参数；生成后查看该任务详情，核对镜号、提示词与素材。提交按钮暂时禁用或任务停留在高进度时先查看队列并等待，不重复提交仍在运行的任务；将队列限制、失败和重试与对应镜头记录在案。
6. 新任务优先使用干净的生成面板，检查并清除旧任务残留的素材和提示词。切换模型、使用 Recreate 或重新打开面板后，重新核对模型、画幅、时长、分辨率、音频及 Unlimited，不能沿用之前的界面设置。曾出现切换到 Seedance 2.0 Mini 后默认 4 秒的情况，需按本次任务设置时长。
7. 若任务长时间停在高进度，先等待并在新的 Artlist 页面查看任务列表；已有成片时，按段号、实际提示词和参考素材核对后下载。原页面可能显示过时进度，不能因此认定失败或重复提交；只有确认任务失败或不存在时才考虑重试。

## 结果与交付

- 核对每个任务的成功或失败状态，记录镜头号、实际提示词、参考素材、模型设置、生成记录或文件 ID、重试和结果。不能只凭生成时间给视频指定剧本镜号。
- 用户要求下载或导入 Toonflow 时，保留原始文件和来源清单；逐项匹配镜头，无法确认的标记待匹配。通过 Toonflow 实时节点工具导入，不直接修改画布 JSON，不覆盖已有素材。
- 汇报提交数、成功数、失败数和未完成项；区分生成成功、下载、导入、剪辑和视听审片。必要时检查视频时长、尺寸和音轨；技术检查不等于画面与声音内容已通过评审。
- 曾以六段 Seedance 2.0 Mini 生成项羽誓师片段，每段包含完整自然表演指导，五图与声音参考经逐段核对，用户认可合成版效果。此为具体案例，不证明完整长提示词必然优于精简提示词，也不保证其他素材、模型或台词得到相同效果。

## 已验证的浏览器素材上传与衔接

- 2026-11 实测：Chrome 的 Artlist Video 页面打开 Start Frame → Upload Image，使用 Playwright filechooser 事件和 `chooser.setFiles` 上传本地 JPG，页面从 `Uploading start` 变为 `start — Start Frame`。这是**单次、限定入口和 JPG 的验证**；遇到状态变化时遵循上方失败规则，不能声称视频、音频和其他模型入口均已验证。
- 需要连续片段时，可在视频详情选择 Use as → Extract Frame，移动 Frame position 到末尾，使用 Use Frame → Start Frame；检查第二段的首帧已添加。尾帧引用有助于画面衔接，但生成后仍需检查运动、画面和音频接点。
- 用户要求下载时，通过视频详情中的 Download 或支持的下载事件保存原片，记录文件与片段的对应关系。用户要求合成时保留原片，按目标时长剪接，检查分辨率、帧率、音轨、时长与实际接缝；清晰说明是否完成视听审片。

## 豆包（Doubao）宿主：程序化单镜头脚本

本节只补充豆包宿主的执行方式，上文面向其他宿主的流程、判断规则和停止条件不变，未作修改。

- `scripts/artlist_video.py` 是可运行的完整流水线：选模型 → 设画幅/分辨率 → 确认 Unlimited → `set_input_files` 挂图片/视频参考 → 填提示词 → Generate → 轮询新素材 → 详情页 Download。
- 依赖见同目录 `requirements.txt`（Playwright + 本机 Chrome CDP）。默认连接 `127.0.0.1:9222`，未启动时用独立 profile `C:\chrome-cdp-profile` 拉起 Chrome；可用环境变量 `ARTLIST_CDP`、`ARTLIST_CHROME`、`ARTLIST_PROFILE` 覆盖。
- 首次仍须在该 Chrome 窗口**人工登录** Artlist。脚本不输密码、不处理验证码，遇到登录墙应把浏览器控制权交还用户。
- 用法：`python scripts/artlist_video.py --prompt-file p.txt --out out.mp4 --model "Gemini Omni 1.2 Flash" --ratio 16:9 --res 720p [--image-refs "a.jpg;b.jpg"] [--video-refs "c.mp4"] [--prepare-only] [--shot preview.png]`。参考素材写分号分隔的绝对路径，直接赋值给隐藏 `input[type=file]`，不点界面上的上传按钮、不弹系统选文件框。
- 停止条件：Unlimited 未开启、参考 `input[type=file]` 数量不为 1、设置项不存在、输出文件已存在时停止；不退回付费档、不重复提交。
- 页面细节（2026-12 实测）：参数面板选项是 MUI `label` 包隐藏 radio，`get_by_role("radio")` 定位不到，需按可见文案点 `label`；面板打开时读取设置按钮文案会超时，须先 Escape 再用 JS 取文本；`1080p`/`4K` 不带 ∞，会扣积分。
- 2026-12-03 豆包宿主实测：Gemini Omni 1.2 Flash / 16:9 / 720p / 5 秒，Unlimited 开启，约 60 秒出片，1280×720 H.264 + AAC 立体声（RMS −33.2 dB、峰值 −0.1 dB，逐 0.5 秒能量 −66.8 ~ −24.6 dB）；图片与视频参考分别以 `@img1`、`@vid1` 标签挂载成功。
- 豆包宿主安装：把 `artlist-web-unlimited-video/` 整目录放入宿主 skills 目录（Windows 默认 `%USERPROFILE%\.agents\skills\`），`pip install -r requirements.txt`，并用装有 Playwright 的解释器运行（如 `py -3.12`，默认 `python` 可能是没有 Playwright 的版本）。


