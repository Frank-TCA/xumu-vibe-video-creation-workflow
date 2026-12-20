# 叙幕 · Vibe 视频创作工作流

**v2.4.0**　｜　DeepSeek Harness 技能　｜　知识短片、科普动画与 Vibe知识大赏

**关掉声音，遮住字幕，观众还能说出哪一下改变了结果吗？**

叙幕从一段文案出发，让观众跟着一个人或一件物品经历阻碍、选择和后果，在画面里看懂原理。你决定讲什么、采用哪一版。AI 导演负责怎么拍。配套脚本记录每次选择，核对分镜、样片和成片，帮助发现“稿子写到了，画面却没演出来”的地方。

[开始创作](#开始创作) · [六个确认关口](#六个确认关口) · [环境依赖与安装自检](#环境依赖与安装自检) · [制作规范](references/workflow.md) · [执行手册](references/runbook.md)

## 开始创作

已安装技能时，在 DeepSeek Harness 新会话里发来原文或文稿路径，再说明受众、必须保留的事实和已有素材。已经确定的限制可以直接写进第一条消息，其余选择留到看过方案后再做。

> 请用「叙幕」v2.4.0 把下面的文案做成一条给普通观众看的知识短片。观众看完要能解释，两端设备都通着电，为什么消息还是发不过去。保留文中的数据和来源。先给我 2–3 个不同的故事方案，指出每个方案最难拍的一秒，等我选定再改写。
>
> 原文放在这条消息下方，或附上本地文稿路径。

导演会先给出各方案的主角、阻力、可见证据、记忆符号、实现风险和推荐理由。你可以选一套、换一批或自定义。**方案评分用于比较创作选择，传播效果要等实际发布后才能验证。**

已有工程直接给出项目目录，让叙幕读取版本锁、当前轮次和待确认关口。无需重建项目或重答已确认的问题。

## 一个知识点如何拍成七镜

[《第一封回信》可读分镜](templates/storyboard.example.md) 用 18 秒演示一次通信故障。白环代表发出的消息，金色回执代表对端的回应。两岸的电源灯始终亮着，观众可以据此排除停电这个解释。

| 时间与镜头 | 画面里发生了什么 | 观众能据此判断什么 |
| --- | --- | --- |
| 0–4 秒 · S01–02 | 缺角白环离开发送端，接收槽仍空着 | 消息已经发出，回信还没来 |
| 4–8 秒 · S03–04 | 白环撞回。镜头移近，侧光照出接头间的细缝 | 阻碍就在白环被挡住的地方 |
| 8–12 秒 · S05 | 手指从侧面压合接头，白环穿过原来的缝隙 | 接头闭合改变了传输结果 |
| 12–18 秒 · S06–07 | 金色回执沿反方向返回，补齐缺角，等待的队列重新前行 | 发送端等到了对方的回应 |

第五镜最值得试拍。保持机位和时长不变，撤掉压合动作，白环应该仍被挡住。如果它照样穿过，先修正动画里控制白环通行的条件。最后一镜回到开场机位，让观众自己看出缺角被补齐了。

**前五镜怎么选？** A 版先陈述“两边都在运转”，B 版开口就问“通了电，就能传信吗？”两版只换第一句，前五镜各长 12 秒。正式项目按各镜实际时长制作。

**七拍描述故事如何推进。** 从钩子、常态、冲突、升级与代价，到机制证据、顿悟、回扣与行动，一拍可以拍成多镜。音乐重拍则用来安排剪切和动作发生的时间。

沿着示例查看 [故事动作](templates/story_actions.example.json) → [两版上屏定稿](templates/approved_copy.example.json) → [关键动作与时码](templates/direction.example.json) → [样片清单](templates/sample_manifest.example.json)。这些文件演示填写方法，实际媒体、审片意见和确认记录都要从当前项目取得。

## 六个确认关口

制作分为阶段 0–11，其中六处需要你明确决定。**阶段编号标记制作进度，关口编号标记用户决定。** 例如，阶段 6 完成前五镜样片，进入关口 4 选版。

| 关口 | 制作阶段 | 你会看到什么 | 由你决定 |
| --- | --- | --- | --- |
| 0 | 0 · 故事方案 | 第一轮全库检索后的 2–3 套故事方案、风险和推荐依据 | 选方案、换一批或自定义 |
| 1 | 1 · 改写 | 原意保留表、七拍叙事、改写稿、开场 A/B 及逐句上屏定稿 | 确认内容与口播模式 |
| 2 | 2 · 需求 | 九项选择汇总、成本与每个交付版本的规格 | 确认制作要求 |
| 3 | 3 · 分镜与预演 | 可读分镜、两版开场设计、至少四段可播放的预演和 6–10 张关键帧 | 采用或修改分镜 |
| 4 | 4–6 · 试拍与样片 | 第二轮检索与试拍结论、当前轮前五镜 A/B、各版审片记录 | 选 A、选 B 或提出修改 |
| 5 | 8–9 · 全片与终审 | 按所选开场制作的各画幅成片预览、实测结果与问题处理记录 | 确认交付或提出修改 |

**九项需求**依次为视频时长、视觉风格、画幅、画质、帧率、背景音乐、口播音色、音效、交付物。选择“不要音效”会关闭全部音效，保留选定的配乐和口播。选择“不要口播”时，确认的文案要完整上屏，每句连续可读至少 2.2 秒，同时最多两行，可以跨镜保持。

确认需求后，导演在各关口之间连续推进。阶段 7 只在需要修改时启用，重新确认从最早受影响的一关开始。选定样片后直接制作全片。阶段 10 按约定交付影片、工程、许可记录、封面或发布文案。**交付不会自动发布。** 有真实发布数据后，阶段 11 再复盘跳出、回看、收藏和观众能否复述原理。

## 导演怎样使用开源参考

叙幕采用**导演中心制**。剪辑节奏、动作、机位、转场与工具都由导演决定。每个决定都要能回答一个画面问题，例如“手指压住接头的瞬间，手机屏幕上的观众还能看清那条缝吗？”

两轮检索都遍历[本地归档](references/archive/projects.json)的全部 **340 项、16 类**，包括匹配分为零的条目。命令行最多展示 10 个正分命中，草稿最多预填 5 个候选。完整排序保存在检索记录里。

| 时机 | 用什么检索 | 记录在哪里 |
| --- | --- | --- |
| 阶段 0，选方案前 | 故事问题与候选方案名。每套方案分别关联至少 3 个不同来源，说明借鉴或拒绝的理由 | `00_brief/reference_scan_stage0.json` |
| 阶段 4，分镜确认后 | 实际镜号、动作难点与试拍限制。记录借用的机制、证据位置、适用限制和导演决定 | `04_assets/selection/scan_coverage.json` 与 `director_decision.md` |

脚本检索本地元数据和可选的案例索引，生成待补充的草稿。看过演示、读过源码、跑过试拍和实际采用要分别留证。导演可以在完整考察后全部弃用，选择自研。直接采用或改造时要核查实际版本的许可和试拍证据。详见[参考指南](references/reference-guide.md)与[中文参考清单](references/Vibe知识大赏视频创作开源项目参考清单.md)。

## 如何判断画面真的讲清了

1. **预演时看动作。** 开场覆盖前五镜，另外交高潮、中段 5–8 秒和结尾。前五镜内至少出现一次完整的触发和可见结果。高风险或标记为 `proof_needed` 的镜头，在选型时交正常版与取消触发版对照。
2. **出片后查文件。** 按当前轮清单逐版解码 MP4，核对画幅、帧率、音轨、时长、镜头顺序及文件摘要。样片检查各自完整分镜的前五镜，全片检查用户选定版本的全部镜头。剪切、字幕入场等离散变化与重拍的允许误差为一帧。
3. **独立看片时先藏起答案。** 审片者先看隐去字幕的静音版，记录谁在等什么、哪里受阻、哪一下改变了结果。再看带字幕和实际声音的版本，最后对照分镜核实时间码和误读。缺少独立看片条件时要如实说明，不能由作者代签。

帧差能说明像素发生了变化。字幕飞入、背景粒子和角色动作都可能让数值升高，所以还要对照渲染日志与画面，判断变化究竟来自哪里。重复构图会提示导演复核，允许回到同一机位呈现前后反差。详见[导演工作台](references/director-guide.md)、[媒体验证](references/media-validation.md)和[验收阈值](config/thresholds.json)。

## 环境依赖与安装自检

### 1. 最低环境

| 依赖 | 版本/要求 | 用在哪里 | 是否随本技能安装 |
| --- | --- | --- | --- |
| **操作系统** | Windows 10/11、macOS、Linux | 全部脚本与项目目录 | — |
| **Python** | **3.10 或以上**（`python --version`） | `scripts/*.py`、`xumu.py`、各校验器；核心脚本只用 **Python 标准库**，无需 `pip install` 第三方包 | 否，需要本机已有 |
| **FFmpeg + ffprobe** | 命令行 PATH 可找到；完整测试需 **libx264** 编码器；视频音轨使用 **AAC** | 阶段 6/9 媒体验证、`prepare_review.py`、`measure_render.py`、抽帧/解码/时长/帧率/音轨/响度检查、`check_repo.py --full` | 否，需要本机已有 |
| **Git**（可选） | 2.x | 仅更新仓库/推送远端时使用；运行工作流脚本不依赖 Git remote | 否 |
| **DeepSeek Harness** | 已安装并启用本技能 | 在 DSH 会话中加载 `xumu-vibe-video-creation-workflow` | 否 |
| **`openmontage-video-knowledge`** | 独立技能，不在本技能包内 | 开工前查镜头、动作、光影、声音与动效知识 | 否，需另行安装 |

**最小可运行检查（不需要 FFmpeg）**：

```powershell
python -B -X utf8 scripts/check_repo.py
```

**完整检查（需要 FFmpeg/ffprobe 与 libx264/AAC）**：

```powershell
python -B -X utf8 scripts/check_repo.py --full
```

完整测试会在临时目录生成可解码的测试视频，验证正常与失败流程；不会修改已有工程，也不会访问网络。

### 2. DeepSeek Harness 安装位置

将完整的 `xumu-vibe-video-creation-workflow` 文件夹复制到 Harness 技能目录。Windows 默认位置：

```text
%USERPROFILE%\.dsh\skills\xumu-vibe-video-creation-workflow\
```

确认该目录下能直接看到 `SKILL.md`，并保留 `.gitignore`、`.github`、`scripts`、`config`、`references`、`templates`、`schemas`、`tests` 与隐藏文件。不要只复制 `SKILL.md`；验证已安装副本：

```powershell
$env:PYTHONUTF8 = '1'
$skill = Join-Path $HOME '.dsh/skills/xumu-vibe-video-creation-workflow'
python -B -X utf8 "$skill/scripts/check_repo.py" --full
```

### 3. 实际渲染引擎（按项目探测，不是固定安装全部）

本技能包**不包含**渲染引擎，也不自动安装、下载或购买它们。实际项目在阶段 3/4 用 `probe_toolchain.py` 探测本机，写入项目 `capabilities.json` 与 `toolchain_plan.json`；只有探测到且获批的引擎才可路由。

| 引擎/工具 | 额外环境依赖 | 典型用途 | 许可/费用提示 |
| --- | --- | --- | --- |
| **HyperFrames** | Node.js（建议 18+）、Chrome/Chromium 无头环境；本机 `hyperframes` 命令或可用的 Node 包路径 | 默认主时间线；HTML/CSS/SVG/Canvas/GSAP、2D/2.5D 动字、图表、转场、字幕 | Apache-2.0；首次使用先 `probe_toolchain.py` 实测 |
| **Remotion** | Node.js、npm/React 工程、Chromium/Chrome Headless Shell | 复用 React 组件/复杂 UI 的备选主时间线 | 个人/小团队 MIT；**>3 人公司商业使用需授权** |
| **Three.js** | Node.js（用于模块验证）、浏览器/无头浏览器 WebGL；或嵌入 HyperFrames 的 canvas | 3D/2.5D 空间、相机、景深、shader、粒子、3D 模型、强立体 hero | MIT |
| **Blender** | 独立安装的 `blender`/`blender.exe`（通常 CPU/GPU 渲染资源较高） | 离线高保真 3D hero、光线追踪、体积光、物理/流体、复杂材质；预渲为 PNG 序列/带透明通道素材 | GPL；输出与脚本义务按其许可核对；不默认安装 |
| **Canvas 2D / Canvas 2.5D** | 浏览器或无头 Chrome；无需额外 3D 包 | 程序化 2D 图形、数据可视化、粒子、纹理；Canvas 2.5D 需 ≥3 个独立视差层、遮挡/景深/体积光与相机 2D 变换 | 浏览器原生 |
| **WebGL / WebGPU** | 无头 Chrome/Chromium 的 GPU/软件渲染支持；**WebGPU 仅本机实测支持时启用**，否则回退 WebGL/Canvas/预渲 | 原生 WebGL 着色器、实例化、强立体 hero；WebGPU 高密度粒子/实例化 | 开放标准；实际兼容性以 `probe_toolchain.py` 结果为准 |
| **fframes / kinetograph / VideoFlow** | 本机已安装的对应命令/包（不是本技能内置） | 高性能程序化渲染/动效/代码视频备选引擎 | 分别按项目许可（如 MIT/Apache-2.0）；需对本项目试拍后采用 |
| **GSAP / SVG / Canvas** | 浏览器/主时间线环境；GSAP 使用本机 vendored 或已批准版本 | 子层动效、矢量图形、描边/变形、时间线动画 | 按实际版本许可 |
| **Custom / Other** | 自研或第三方工具，由导演在 `toolchain_plan.json` 说明版本、许可、命令与 fallback | 特殊场景 | 必须经许可与可重复性核对 |

**重要**：`check_project_bundle.py` 只接受已知引擎标识（`hyperframes / remotion / threejs / blender / canvas2d / canvas25d / webgl / webgpu / fframes / kinetograph / videoflow / gsap / canvas / svg / other`）；主时间线可用 `hyperframes / remotion / threejs / blender / canvas2d / canvas25d / webgl / webgpu / fframes / kinetograph / videoflow / custom`。未安装或未授权的引擎不得写进可用路线。

### 4. 典型运行环境

- **快速创作/校验**：Python 3.10+ 即可运行结构检查、工作流状态与关卡校验；不需要 Node、Chrome、Blender 或第三方 Python 包。
- **带媒体实测的完整流程**：再加 FFmpeg、ffprobe（含 libx264 与 AAC），以及至少一个本机可用渲染引擎（默认 HyperFrames 路线需要 Node + Chrome/Chromium）。
- **高质量 3D/离线 hero**：按需安装 Blender；需要 GPU 时由本机探测决定，不能用“安装了 Blender”假设渲染一定可用。
- **磁盘/内存**：渲染前在 `00_brief/budget_preflight.json` 记录预计帧数、时长、重试次数、磁盘与 CPU/GPU 情况；建议至少预留 10 GB 可用磁盘（具体以项目预算为准），4K/60fps/多次重渲需更多。
- **网络与 API Key**：核心工作流与全部校验脚本均可离线运行；使用外部 AI/TTS/素材 API 时才需要对应服务凭据，凭据由宿主环境持有，不写入仓库、项目文件、日志或 README。未经用户批准不得付费、下载或安装。

### 5. 项目级探测与环境记录

开始真实项目时先检查本机能力：

```powershell
python -B -X utf8 "$skill/scripts/probe_toolchain.py" "$project" --search-root "D:\dsh_workspace\多模态任务"
```

探测结果只代表“找到某工具/版本”，不代表镜头效果或 WebGL 支持已通过；仍需按流程做正常版/取消触发版试拍并记录在 `toolchain_plan.json` / `trials.json`。项目环境、版本、路径和探测时间写入 `capabilities.json`、`workflow.lock.json` 与 `budget_preflight.json`。

### 6. 可选工具（不构成最低依赖）

- `PySceneDetect`、`TransNetV2`、`OmniShotCut`、`PaddleOCR`、`Tesseract`：真实切点检测、OCR 可读性检查；未安装时按流程使用 ffmpeg 抽帧/人工复核。
- `IndexTTS / Frank-V1`、`Kokoro`、`CosyVoice`、`Fish-Speech` 等 TTS：需要口播时按用户已选音色安装/调用；默认不自动安装或下载。
- 本机字体（Noto Sans/Serif SC、文楷等）、图标、纹理、BGM/SFX 素材：需自行核实许可并放在项目素材目录；字体禁止依赖运行时联网加载。
- 其他场景检测、音频处理或模型工具：只在阶段 4 通过探测、许可与试拍后采用，不写入本技能最低环境要求。

## 新建、恢复与排错

在 Harness 对话中，通常由执行者运行下列命令。手动操作时，先设置上文的 `$skill`。为新项目选一个技能目录外的空目录，`--model` 填会话中实际显示的模型标识。

```powershell
$project = Join-Path $HOME 'Videos/第一封回信'
$model = Read-Host '输入本次会话的模型标识'
python -B -X utf8 "$skill/scripts/xumu.py" init "$project" --model "$model"
```

已有项目仅需将 `$project` 指向原目录，再查看当前关口。`status` 会复核工作流版本和已确认材料。

```powershell
python -B -X utf8 "$skill/scripts/xumu.py" status "$project"
```

| 遇到的情况 | 处理方法 |
| --- | --- |
| 检索完成，阶段 0 仍未通过 | 补齐每套方案的参考、转译和导演决定，再核对方案名与检索目标 |
| 出现 `USER DECISION REQUIRED` | 技术回执已生成。展示对应文件，等待本关真实回复，再用 `confirm` 记录。`gateN.ready.json` 只代表技术检查通过 |
| 已确认的分镜需要修改 | 先用 `reopen` 重开最早受影响的关口，保留旧轮材料，完成修改后重新检查 |
| 项目锁不匹配 | 查看 `00_brief/workflow.lock.json`，使用原版本完整包恢复。旧工程需要迁移时先复制，避免覆盖原确认记录 |

单独校验参考记录时，带上 `--project-root` 和 `--stage` 才能核对项目证据。各关口统一用 `check_project_bundle.py` 做工程检查。具体命令、每阶段的文件清单和回执要求见[执行手册](references/runbook.md)。完整创作规则见[工作流规范](references/workflow.md)，摄影与声音示例见[创作参考手册](references/craft-handbook.md)。

## 许可与版本

本工作流采用 [MIT License](LICENSE)。音乐、字体、模型、影片和第三方项目按各自条款使用。公开可查的项目也要核实复用权限。参阅[第三方说明](THIRD_PARTY_NOTICES.md)和[更新日志](CHANGELOG.md)。
