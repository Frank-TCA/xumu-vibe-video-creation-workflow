# 更新日志

当前版本为 **v2.4.0**。

## [v2.4.0] - 2026-12-20

- 保留导演中心制、两轮 340 项全量扫描、九项选择和六个人工关口。拆分启动入口、制作规范和阶段手册。
- 增加项目版本锁、技术回执、用户决定绑定、变更重开与当前轮次检查。前五镜按各自完整分镜前缀验收。
- 用《第一封回信》串联故事谱系、动作与因果时码、跨镜字幕、视觉连续性、渲染日志和盲看复述。重复布局交导演复核。
- 扫描区分方案与镜号，实测工具能力，记录演示、源码、试拍及未采用理由。高风险动作须对照片段。
- 解码预演、关键帧与每份交付媒体，逐镜重测、对比边界帧和摘要，核对声音与画幅。新增隔离全流程回归测试。
- 旧项目请用原版完成或先复制再评估迁移。历史版本说明只供追溯。

## [v2.3.0] - 2026-12-19

**运行门禁闭包 / 关口账本 / 真实 animatic / 帧级实测 / 故事谱系 / 参考转译 / 预算与学习闭环。**

### 新增与强制

- **关口账本 `00_brief/gates.json`**：记录 gate0..gate5 的 status/confirmed_by/confirmed_at/confirmed_artifact/artifact_hash；confirmed_by 必须真实用户（禁止 ai/auto/agent）；bundle stage3 需 gate0-2 confirmed & gate3 pending；stage4/6 需 gate0-3 confirmed & gate4 pending，且 gate3.artifact_hash 必须等于实际 storyboard.json sha256；stage9 需 gate0-4 confirmed & gate5 pending；run_state.pending_gate 必须匹配；关口3/4/5 仍必须向用户发回执并等确认。
- **`check_project_bundle.py` 全闭包**：
  - stage3 强制 run_state/gates/budget_preflight/story_actions/reference_scan_stage0/facts.md/visual_style.md/director_plan/rhythm_plan/dramatization_plan/storyboard.json+md/continuity_matrix/hook_variants/look_kit/toolchain_preflight/animatic_manifest/beatgrid；运行 check_story_actions、check_reference_scan、check_beatgrid、check_storyboard --beatgrid、check_director_plan --beatgrid、check_dramatization、check_story_lineage、check_storyboard_md、check_toolchain_preflight、check_animatic_manifest（--project-root）。
  - stage4 强制 scan_coverage/director_decision.md/toolchain_plan.json；运行 check_reference_scan/check_toolchain_plan。
  - stage6 强制 sample audit+trace+真实 sample_first5*.mp4≥2+check*.md；运行 check_story_lineage/check_anti_ppt(sample,--project-root)。
  - stage9 强制 render_trace/anti_ppt_audit/scene_cuts/video_feel_report/measured_metrics/OCR可读性/production_report/review_receipt/全片MP4；运行 check_story_lineage/check_anti_ppt(full,--video-feel,--measured,--project-root)/check_storyboard_md。
- **真实 animatic（阶段3）**：新增 `02_story/animatic/animatic_manifest.json` + `check_animatic_manifest.py`；≥4段真实可播放 animatic MP4（开场前5镜/首高潮/中段5–8s/收尾）+6–10张关键 stills；bundle --stage 3 强制文件存在；关口3回执必须给 animatic/关键帧路径+链接，让用户看运动；animatic 不替代阶段6样片/关口4。
- **故事谱系 `check_story_lineage.py`**：story_actions→dramatization_plan→storyboard 强制 beat 数/顺序/beat_id/beat_function 一致，visible_action/consequence/before→after 不被偷换（token/相似度守卫），dramatization_ref 一致；stage3/6/9 强制。
- **参考转译**：`check_reference_scan.py` 强制阶段0/4 `reference_translations[]`≥3（ref_id 来自 reference_hits，mechanism/applied_to_shots/translation/decision）；避免全量340扫描只列表。
- **帧级实测**：新增 `scripts/measure_render.py`（ffmpeg抽帧，纯标准库）生成 `07_qa/measured_metrics.json`（motion_energy/moving_ratio、边界 pixel_diff/hist_similarity）；`check_anti_ppt.py --measured` 校验 `audit.measured_metrics_hash`；stage9 强制 measured_metrics。
- **阈值单一源**：新增 `config/thresholds.json`，`check_anti_ppt.py` 从配置加载；`check_repo.py` 增加旧阈值残留 lint。
- **预算与学习**：新增模板 `budget_preflight.example.json`（阶段3强制）、`lessons.example.json`（阶段11复盘 lessons 结构化回写）；`gates.example.json`、`animatic_manifest.example.json`、`measured_metrics.example.json`。
- 更新 canonical workflow（新增 v2.3.0 章节，保留 v2.2.1 人工关口与连续执行规则）、SKILL、AGENTS、README、check_repo smoke tests；版本 v2.3.0。

## [v2.2.1] - 2026-12-19

**纠正 v2.2.0：保留人工关口3/4/5，不改成内部自检节点；“不要断/不退出任务”指阶段中途不得退出，到正式关口仍须向用户确认。**

### 变更

- **恢复原有用户关口**：关口0/1/2 继续；**关口3（分镜采用/修改）、关口4（A/B 样片采用/修改）、关口5（成片预览确认）仍必须发回执并请用户确认，不得改为内部自检自动放行**。
- 连续执行契约改为：阶段2 `brief.md` 确认后写 `00_brief/run_state.json`（`brief_confirmed=true, auto_continue=true, current_stage="3", target_stage=10, pending_gate="gate3", stop_only_on=["user_gate_confirmation","explicit_user_instruction","true_blocker"]`）；**自动连续完成当前阶段全部产物，不得只写一半/缺文件就退出任务，不得阶段中途停止**；到达正式关口时发回执+确认问题并等待用户回复；用户确认后立即自动进入下一阶段，不再问“要不要继续”。
- 禁止“退出任务”：阶段未完成就结束回复/半成品；缺 `storyboard.md` 等文件；未跑 bundle PASS 报完成；未发回执/未问正式关口就停；用户确认关口后不自动继续；把关口改内部自检。
- 允许停仅：正式关口已发回执+提问等用户确认；用户主动暂停/停止/先做到X/修改；真实阻断（付费/购买/授权/外部下载安装且无授权fallback；缺用户独占素材/录音/发布数据；事实/安全/法律/平台合规无法自行决定；用户改已确认brief关键项需新确认）。
- `gate3_mode=provisional`：阶段4 proof 失败/fallback 降低画面表达 → 自动修/重做后**回关口3重新请用户确认**，不得静默改文字卡或跳过确认。
- 更新 canonical workflow（从 v2.1.0 恢复原关口章节 + 插入 v2.2.1 连续执行/保留人工关口章节）、SKILL、AGENTS、README、brief/run_state 模板；版本 v2.2.1。

## [v2.2.0] - 2026-12-19

**阶段2 brief 确认后无人值守连续执行：阶段3→阶段10 自动连续到底，不再向用户停等确认/采用/修改/是否继续。**

### 变更

- 新增无人值守连续执行契约：阶段2 `brief.md` 确认后立即写 `00_brief/run_state.json`（`brief_confirmed=true, auto_continue=true, current_stage, target_stage=10, stop_only_on=["explicit_user_instruction","true_blocker"]`；模板 `templates/run_state.example.json`），持续更新。
- 内部关口3/4/5 不再是用户关口：自动运行 `check_project_bundle.py --stage 3|4|6|9`；PASS 自动继续；FAIL 自动修复/重做/重出（每节点最多3轮）后继续；样片 A/B 自动审计选择（优先 A；B 通过且客观分更高则 B，写 `07_qa/auto_select.md`）→自动进阶段8；样片/全片 PASS 自动出交付包。
- 进度回执（分镜/样片/审计）仅作通知，发完立即继续；不得以“回执之后才进入关口4提问”或“请确认/是否继续”收尾；不得阶段只写一半就停止。
- 真实阻断（唯一允许停/问一次）：需付费/购买/授权/外部下载/安装且无已授权 fallback；缺用户独占源素材/录音/发布数据；事实/安全/法律/平台合规无法自行决定；用户改已确认 brief 关键项需新确认。能 fallback 就继续并说明；用户主动指令“暂停/停止/先做到X/修改X”优先。
- `check_project_bundle.py` 现在强制校验 `00_brief/run_state.json`（brief_confirmed/auto_continue/target_stage）；否则阶段3/4/6/9 bundle FAIL。
- 更新 canonical workflow（新增 v2.2.0 连续执行章节 + 6.5/6/7/9 自动自检改写）、SKILL、AGENTS、README、brief/run_state 模板、check_repo；版本 v2.2.0。

## [v2.1.0] - 2026-12-19

**音效确认项新增候选项「不要音效」，并贯通阶段2→阶段9的 SFX 豁免规则。**

### 变更

- 阶段2 第8项「音效」候选项必须包含 **`不要音效`（无任何 SFX；保留已选背景音乐/口播）**，与电影冲击包/克制UI包/拟真环境包/本机19cue+Tone.js/CC0库/开源生成并列。
- 选定「不要音效」后的规则：`brief.md` 记 `音效=不要音效（SFX none）`；`director_plan.sound_design.enabled=false / sfx_events=[] / sfx_layer=[]`；storyboard 每镜 `sfx_layer=[]`、`sfx=[]`、`sound_bridge` 可用 BGM/口播停顿/静默；Look Kit 签名音效本片跳过；阶段5 不生成 `sfx.wav`，混音只用 `bgm.wav`+（有口播）`vo`。
- 阶段6/8/9 在「不要音效」时豁免：带声效转场、`SFX命中≥90%`、`主转场whoosh/riser`、视觉峰 hit/foley；改查 BGM/口播重拍对齐、画面运动/剪辑强调与 -14 LUFS/-1 dBTP 响度；不得为了过检偷偷生成 SFX。
- 更新 canonical workflow、SKILL、AGENTS、README、`templates/brief.example.md`、`check_repo.py` 关键主题检查；版本 v2.1.0。

## [v2.0.0] - 2026-12-19

**实现一致性硬审计 + 故事演出前置 + 运行时 bundle 强制：从自填 JSON 合规升级到真实证据/哈希/交叉校验。**

### 修复自检问题

- **故事演出前置（阶段0–1）**：新增 `01_rewrite/story_actions.json`（七拍每拍 actor/desire/obstacle/visible_action/reaction/consequence/before→after/proof/visual_type/screen_text_role + director_decision）与 `scripts/check_story_actions.py`，不再等到阶段3才补演出结构。
- **全量参考质量校验**：`check_reference_scan.py` 校验 `reference_hits` 的 VK id/name 真实存在于归档、`per_scheme_refs` 必须来自 hits；阶段4 `scan_coverage.json` 新增 `reference_hits≥3` + `director_decision_file` + `reference_basis`。
- **分镜前技术可行性预检**：新增 `02_story/toolchain_preflight.json` + `scripts/check_toolchain_preflight.py`；任何 proof_needed/blocked/medium/high risk → gate3_mode=provisional，且 fallback/降级改变画面表达必须回关口3。
- **dramatization 校验增强**：scenes 每场 3–5 镜（收尾小场可2镜）、禁止跨场重复 shot、可见动作/证据禁用词扩展。
- **样片级反伪 PPT 审计前置**：阶段6关口4前必须交 `07_qa/sample_render_trace.json` + `07_qa/sample_anti_ppt_audit.json`（scope=sample）并通过 `check_anti_ppt.py`；不再是全片渲染后才审计。
- **render_trace v2**：真实 `storyboard_hash`、`instrumentation{mode,evidence_files}`、每镜 `consumed_evidence`、非空 renderer_files/proof_refs/boundary_link.frames、已知 engine_route、每镜 depth_layers_real≥3；与 storyboard/dramatization 交叉校验 dramatization_ref/shot_id/visible_story_event。
- **anti_ppt_audit v2**：真实 `storyboard_hash`、`render_trace_hash`、`scene_cuts_file/hash`；`independent_review` 与 `muted_review` 结构化证据；`--project-root` 下所有证据文件必须存在、hash 必须匹配；`--video-feel` 统一分数与报告（只认 audit.video_feel_score）。
- **阈值收紧（P2）**：distinct_layout_count≥min(8,max(4,ceil(shot_count×0.25)))、max_template_share≤25%、pure_text_card≤15%、headline_card≤12%、background_only≤20%、hero_motion≥60%、boundary_match≥85%、depth_layers_measured_avg≥3.0、dramatized_shot_ratio≥75%、max_visible_story_event_gap_s≤10s、video_feel_score≥85。
- **运行时 bundle 强制**：新增 `scripts/check_project_bundle.py <project> --stage 3|4|6|9`，关口/回执前必须通过；未通过不得发回执/问采用/解锁下一阶段；并核对 storyboard.md 覆盖全部 shot_id。
- 新增模板：`story_actions.example.json`、`toolchain_preflight.example.json`、`sample_anti_ppt_audit.example.json`、`sample_render_trace.example.json`、`scene_cuts.example.json`；`check_repo.py` 接入新校验器与示例测试；README/SKILL/AGENTS/canonical workflow 同步。

## [v1.9.1] - 2026-12-19

**storyboard.md 格式硬校验：杜绝 Markdown 表格被空行切断。**

### 修复

- 修复 `视频项目/project-huawei-xu-xumu-v2/_tools/export_storyboard_md.py` 的行尾多余 `\n`：此前表头分隔行与每个数据行后都产生空行，GFM 表格在空行处终止，导致总表不能渲染；修复后 10 列、40 行连续无空行，校验通过。
- 新增 `scripts/check_storyboard_md.py`：校验所有 Markdown 表格表头/分隔/数据行连续、行间不得空行、列数一致、无 stray `|` 行；至少存在总表。
- `scripts/export_storyboard_md.py` 写出后自动调用该格式校验，失败即报错。
- 阶段3硬规则：`storyboard.md` 生成后必须通过 `check_storyboard_md.py`，未通过不得进入关口3/不得生成样片；自定义导出脚本也必须通过；推荐直接用仓库 `export_storyboard_md.py`。
- `check_repo.py` 自动校验示例 `storyboard.example.md` 的 Markdown 表格格式；README/SKILL/AGENTS/canonical workflow 同步；版本 v1.9.1。

## [v1.9.0] - 2026-12-19

**导演中心制修订：全量开源资产检索与参考是硬要求，最终采用/优化/自研由导演决定。**

### 变更

- **阶段0与阶段4必须全量检索与参考 340 个开源仓库**（按 16 能力域/关键词/逐条；不得只看 star/常用库）；检索与参考是强制过程，**采用不是强制的**。
- **阶段0**：写 `00_brief/reference_scan_stage0.json`（`scanned_total=340`、`scanned_by_category`、`reference_hits≥3`、`per_scheme_refs`、`director_decision`；`scripts/check_reference_scan.py` 校验）；每套方案至少列出 3 项参考资产（覆盖大远景/贴身细节/光时间；仅参考，不要求采用/评分）。
- **阶段4**：写 `04_assets/selection/scan_coverage.json`（全量340；`check_reference_scan.py` 校验）；六维评分/candidates/scoring 仍为可选参考工具；不强制逐项评分/3–5候选/安装/采用/`primary=eligible最高分`/固定 backup 数量。
- **导演最终综合判断权与决策权**：在完整参考基础上，导演最终决定 **采用 / 优化 / 改造 / 弃用 / 自研 / 本机 / 经批准商业方案**，记录在 `04_assets/selection/director_decision.md`（或 chosen_assets.json.director_decision），含参考依据、理由、取舍、风险、许可/成本。
- 新增 `templates/reference_scan_stage0.example.json`、`scripts/check_reference_scan.py`；更新 canonical workflow、SKILL、AGENTS、README、templates、check_repo；版本 v1.9.0。
- 不可越过：用户确认关口、事实、许可/付费、安全与交付约定。

## [v1.8.0] - 2026-12-19

**导演中心制：开源资产仅作参考，导演对创作拥有最终判断权与决策权。**

### 变更

- **导演中心制（最高创作原则）**：执行工作流的 AI 导演对“如何创作”拥有最终判断权和决策权；所有开源项目、开源资产、参考清单、模板、评分维度、历史案例、工具/引擎推荐、star 与许可标注仅作为参考、素材与可行性证据，不是必须采用、不是自动裁决、不是打分投票。
- 导演围绕 **反 PPT 感、故事感、画面感、电影感、记忆点、爆款潜力** 自主判断：可选择、改造、组合、弃用任何开源资产，也可自研/本机/经批准商业方案；可偏离评分/模板/默认建议，但须写清创作理由与取舍；用户确认关口、事实、许可/付费、安全与交付约定不可越过。
- **阶段 4 改为导演主导的参考资产与工具链准备**：不强制全量 340 仓检索/逐项六维评分/3–5 候选/安装/采用；不强制 `primary=eligible最高分`、固定 backup 数量、`scan_coverage.json`/`scoring.json` 必填。参考池按需检索；六维评分/候选/覆盖台账为可选参考工具；最终决策写 `04_assets/selection/director_decision.md`（或 chosen_assets.json.director_decision）。
- **阶段 0**：开源参考资产改为可选参考（不要求≥3项/采用/评分）；大远景/贴身特写/光时间/细节密度仍为默认质量基线，但导演可说明破格理由/取舍/风险并经用户确认；评分排序为决策辅助，可推荐非最高分并说明理由。
- **阶段 3/4/7/9** 相关“全量 340 仓+六维评分+proof”硬性重跑改为导演重新判断参考资产/工具链并按需验证；`templates/rewrite`、`narrative_arc` 同步。
- 同步 canonical workflow（v1.8 导演中心制）、SKILL、AGENTS、README、CHANGELOG；版本号 v1.8.0。

## [v1.7.0] - 2026-12-19

**叙幕Vibe视频创作工作流正式命名 + 阶段0电影感画面升级**

### 品牌与命名

### 变更

- 工作流中文名统一为 **「叙幕Vibe视频创作工作流」**；英文标识/Skill/仓库 slug 改为 **`xumu-vibe-video-creation-workflow`**。
- 根目录规范文档改为 `叙幕Vibe视频创作工作流.md`；Skill 名称、GitHub 仓库名与本地目录、README、CITATION、AGENTS 指引、schema `$id`、脚本与参考清单链接全部同步。
- 原「Vibe知识大赏」作为赛事/话题/发布规范及参考清单专名保留。

### 电影感画面升级

### 新增

- **爆款改写方案（阶段0）强化故事感/画面感/电影感**：每套方案必填 **大远景/建立镜头≥1**、**贴身特写/微距细节≥1**、**光线时间线**（time_range/光源/色温/阴影方向与长度变化/至少每幕一次可见光变）、**关键镜头≥3类细节**、**参考开源资产≥3项**（覆盖大远景/贴身细节/光时间；可引用 reelmimic、mg-styles-15、awesome-opus-5-5-video-styles、Cinema DNA VK-320、awesome-opus-5-5-video-prompts VK-322、Blender VK-311、gaussian-splat-to-blender-nodes VK-336、blender-geometry-nodes-collection VK-337、pmndrs/postprocessing VK-325 等）；缺项→画面感/电影感不合格不得推荐。
- 六维评分「画面证据与可视化/动效潜力」细分更新：母题可动性 6 + 景别跨度/大远景与贴身特写/微距细节密度 7 + 视觉峰值/光时间线/电影感 7；方案差异度增加电影视觉策略维度。
- **storyboard 必填 `light_time` 与 `detail_notes[]`**（每镜≥3条具体细节）；`check_storyboard.py` 校验全片至少1个大远景/远景/全景 + 1个特写/微距/近景，`light_time` 至少2种随时间变化；schema/示例/`storyboard.md` 同步。
- 反伪 PPT 审计 `consumed_fields` 扩展为必须消费 `light_time`/`detail_notes`；示例 trace 同步。
- 同步 canonical workflow、SKILL、AGENTS、README、rewrite/narrative 模板、check_repo。

## [v1.6.0] - 2026-12-19

**Canvas 2.5D / 故事演出层 / 多引擎 + 反伪 PPT 审计 / 样片确认直达阶段 8 / 可读版 storyboard.md**

### Canvas 2.5D + 故事演出层

### 新增

- **Canvas 2.5D 引擎**：`master_engine` / `shot_routes.engine` 新增 `canvas25d`；`integration_mode` 新增 `embedded_canvas25d`。定义：≥3 个 Canvas 2D 独立视差层 + 前景遮挡/景深/尺度/体积光 + 相机 2D 变换，必须测到层间视差与主体运动，不得只是平面大字+光晕；强 3D hero 仍优先 WebGL/Three.js/Blender。
- **故事演出层 `dramatization_plan.json`（v1.6 硬规则）**：阶段3先写 `02_story/dramatization_plan.json` 再写 storyboard；`rule=show_dont_tell`；每 beat 有 actor/desire/obstacle/visible_action/reaction/consequence/before_state→after_state/proof/on_screen_text_role/shots[]/motif_transition/dramatization_type；**dramatized beat ratio≥70%**；连续 typography_only≤1；前3 beat 不全 typography_only；3–5镜小场（micro_arc + question_answered）覆盖全部 beats/shots；storyboard 每镜 `dramatization_ref=beat_id`。
- 新增 `schemas/dramatization_plan.schema.json`、`templates/dramatization_plan.example.json`、`scripts/check_dramatization.py`；`storyboard.schema.json`/`check_storyboard.py` 增加 `dramatization_ref`；示例补齐 5 beats/2 scenes。
- 反伪 PPT 审计扩展：`render_trace.json` 增加 `dramatization_ref`/`visible_story_event`，`consumed_fields` 需消费 `dramatization_ref`；`anti_ppt_audit.json` 增加 `dramatized_shot_ratio≥70%`、`headline_card_ratio_measured≤20%`、`max_visible_story_event_gap_s≤12s`、`muted_story_pass=true`；`check_anti_ppt.py` 同步校验。
- 文档同步 canonical workflow（6.2.-1、7.2、硬门槛、阶段3/8/9）、SKILL、AGENTS、README、check_repo、CHANGELOG。

### 多引擎 + 反伪 PPT 审计

### 新增

- **多引擎路由加入 Canvas 2D / WebGL / WebGPU**：`schemas/toolchain_plan.schema.json` 与 `scripts/check_toolchain_plan.py` 允许 `canvas2d`、`webgl`、`webgpu` 作 `master_engine` 或 `shot_routes.engine`；`integration_mode` 新增 `embedded_canvas`、`embedded_webgl`、`embedded_webgpu`；新增可选 `visual_role`（hero/space/data/typography/overlay/environment/other）。明确 Canvas 2D 要画主体变化/真实 2.5D 视差，WebGL 用于真实透视/着色器/实例化/强立体 hero，不得只做光晕背景。
- **反伪 PPT / 实现一致性审计（workflow 7.2）**：新增 `templates/render_trace.example.json`、`templates/anti_ppt_audit.example.json`、`scripts/check_anti_ppt.py`。阶段8必须输出 `07_qa/render_trace.json`，阶段9独立输出 `07_qa/anti_ppt_audit.json`；校验 `consumed_fields` 是否实际消费 `shot_function/state_change/shot_link/motion_plan/subject_action`，模板/布局多样性、纯文字卡/仅背景运动/hero 运动/边界连续性/独立切点检测，`self_assessed=false`、`downbeat_method` 不能只写 by construction，score≥80。
- 文档同步 canonical workflow（7.1/7.2、硬门槛、阶段8/9）、SKILL、AGENTS、README、check_repo；新增 `check_anti_ppt.py` 快速校验示例与阈值。
- 真实最新华为视频诊断结论见交付回复：渲染器未消费 storyboard 关键字段、自评 80 分且多项 `by construction`/自评；本提交从规则上封堵“纸面合规、成片仍 PPT”。

### 样片确认后直接进入阶段 8

- **样片确认后直接进入阶段 8**：关口4确认采用某版后即锁定已确认的9项/`brief.md`/`storyboard.json|md`/音效音频方案，直接进入全片渲染；**删除固定顺序的9项复核循环**，原关口5（样片锁定）并入关口4；关口总数 7→6，成片预览关口6→5。
- **阶段7改为“仅按需修订”**：仅当用户提出修改意见时按影响映射只重做受影响部分并重出受影响样片；先发《样片落盘回执》→再问关口4；如仅改某一已确认项，只重选该项，不顺带重问其他项；涉及分镜重写则先重走《分镜落盘回执》+关口3。用户确认采用/满意即直接解锁阶段8–11。
- 同步更新 canonical workflow、SKILL、AGENTS、README 流程图与阶段5–11概览、check_repo 校验所需关键词；`storyboard.md` 排版保持新格式。

### 人类可读分镜 storyboard.md

### 新增

- **人类可读分镜 `02_story/storyboard.md`**：与 `storyboard.json` 同时产出，作为用户/导演/剪辑直接阅读的审阅版；`storyboard.json` 仍是唯一事实来源，改 JSON 后用 `scripts/export_storyboard_md.py` 重新生成 md。
- md 内容：头部摘要、镜头总表、逐镜可读卡片（叙事目的、文案、state_change、景别构图、主体动作、镜头/焦段/光影、depth_layers、动效、声音、转场、shot_link、记忆符号、资产/安全/rewrite_ref、change_events）、连续性矩阵、读片自检点。
- **关口3 回执与提问必须同时报 `storyboard.json` 与 `storyboard.md` 的绝对路径+可点击链接，先让用户读 md 再确认采用/修改**；未交 md 不得过关口3/不得生成样片。
- 新增 `templates/storyboard.example.md`（示例自动生成）、`scripts/export_storyboard_md.py`；`check_repo.py` 校验示例 md 存在；README/SKILL/AGENTS/workflow 同步。
- **可读版 Markdown 排版整理**：总览表精简为 7 列，逐镜卡片采用固定分组（叙事与文案 / 画面与电影感 / 动效编排 / 记忆与符号 / 声音与转场 / 衔接下一镜 / 资产安全引用）与二级缩进；连续性矩阵改为紧凑 7 列；审片自检 checkbox；修复片尾/衔接块换行与 SFX 事件展示。

## [v1.4.0] - 2026-12-18

**分镜设计强度 + 镜头缝合连续性 + 音效确认 + 两道落盘回执关口 + 重点开源项目接入。**

### 变更（破坏性/规则）

- **视频需求确认恢复为 9 项**：`视频时长、视觉风格、画幅、画质、帧率、背景音乐、口播音色、音效、交付物`（在口播音色后新增第8项音效、交付物第9项）。**音效包/方案由用户确认**（电影冲击包/克制 UI 包/拟真环境包、本机 19 cue+Tone.js、CC0 库、开源生成等候选，来源/理由/成本/许可/五维评分/推荐；选定写入 `brief.md`）；阶段3 `director_plan.sound_design` 只在该包内自动编排具体 SFX 事件/重拍/混音。原被移出确认的导演自动决策项缩为 5 项（剪辑节奏、动效、镜头语法、运镜、转场）。
- **关口由 6 改为 7**：新增 **关口 3 = 分镜落盘回执 + 分镜确认**（确认采用后才进阶段4/5/6与样片生成）；原样片确认→关口4、样片锁定→关口5、成片预览→关口6。
- **阶段3 分镜设计强度（6.2.0）**：每镜新增必填 `shot_function`（hook/setup/escalate/evidence/turn/payoff/breathe/callback）、`state_change`（必须写 `X→Y` 可见状态变化）、`visual_intensity` 1–5；强化 `subject_action` 必须具体可见动作；任意连续3镜 `shot_function`/`visual_intensity` 不得全同、不得全为 setup/evidence；每3镜小段有升级/转折/峰值/留白；禁止“标题+静态配图+字幕淡入”的常态镜头。
- **阶段3 镜头缝合层（6.2.1）**：每镜新增必填 `shot_link`（`to_shot, primary_link, secondary_links, carried_anchor, screen_anchor, motion_direction, cut_on_action, sound_bridge, beat_index, link_strength, notes`）；每对相邻镜必须≥1视觉/动作锚点(action/shape/object/motion/gaze/camera/color_match)+≥1声音/叙事锚点；`carried_anchor`/`sound_bridge`非空；每对 `link_strength≥3`、全片平均≥4.0；连续3切点不得同 `primary_link`、全片≥4种 primary_link；每个 `visual_peak`/情绪峰/记忆符号变形入点用视觉/动作主链且强度≥4；新增必需产物 `02_story/continuity_matrix.json`（`pair_pass_ratio=100%`）。
- **会话交付顺序硬规则**：
  - **分镜落盘回执**：阶段3产物完成后先在会话给 `storyboard.json`/`continuity_matrix.json`/`director_plan.json`/`rhythm_plan.json`/`hook_variants.json`/`animatic/animatic_report.md` 的绝对路径+可点击链接+存在性/大小+摘要，**回执发出之后才提问【关口3】采用还是修改**；确认采用前不得进入阶段4/5/6或生成样片；要改→改分镜→重发回执→重问。
  - **样片落盘回执**：阶段6样片生成后先给 A/B 样片与 `check.md`/`check_B.md` 的绝对路径+可点击链接+存在性/大小+ffprobe+摘要，**之后才提问【关口4】采用A/B哪版还是修改**；未确认不得继续；要改→重出受影响样片→重发回执→重问；确认采用后才走阶段7的9项确认（关口5提问同样在回执之后）；未先发回执/未报路径视为未交样片，不得提问关口4/5、不得解锁全片。

### 重点开源项目接入工作流（v1.4）

- **Cinema DNA（VK-320，未声明许可）**：阶段0/2/3风格/分镜灵感（机位/光线/色彩/胶片质感）；只参考、不复制/安装，fallback 本机 preset/mg-styles-15/reelmimic。
- **VoxCPM VK-331 / LuxTTS VK-332 / sopro VK-333 / ZONOS3-Mini VK-334 / yovoice VK-335**：加入「口播音色」候选池；Frank-V1 仍默认；需安装/许可评估+试配 proof；未获批/不达标 fallback Frank-V1。
- **dsh-video-storyboard VK-307**：参考片/样片分镜图+transcript+音频包络拆解，存 `07_qa/ref_storyboards/`；未装 fallback PySceneDetect/ffmpeg+WhisperX+人工。
- **FireRed-OpenStoryline VK-338**：参考 Style Skills/LLM planning/人机协同入 `look_kit.md`/`director_plan.visual_grammar`；不强制直接运行整仓。
- **claude-video-kit VK-308**：借鉴 brief/script→review receipt→成片；阶段8渲染前必须先写并签收 `07_qa/review_receipt.md`；不强制装其 Remotion 依赖。
- **fframes VK-312 / kinetograph VK-313 / VideoFlow VK-314**：加入 `toolchain_plan` 备选引擎（探测+0.5–2s proof+写入缓存依赖）；不达标/未获批 fallback HyperFrames/Remotion；schema/checker 允许这些 engine。
- **pmndrs/postprocessing VK-325**：Three.js 路线的默认后期候选（Bloom/DOF/SSAO/色差/调色），proof 质感/性能，不足降级轻量 shader/2.5D。
- **PySceneDetect VK-326 / TransNetV2 VK-327 / OmniShotCut VK-328**：阶段8–9真实切点检测，输出 `07_qa/scene_cuts.json`，与 `downbeats/change_events/continuity` 对照；未装 fallback ffmpeg scene detect+抽帧。
- **PaddleOCR VK-330 / Tesseract VK-329**：阶段9 OCR 可读性，输出 `07_qa/ocr_readability.json`；未装/不稳 fallback 人工抽帧。
- **Wan2.2 VK-323 / LTX-2 VK-324**：仅经用户明确批准且算力/下载可接受时作可选 AI 补充镜头；未批准不用，走纯代码/Three.js/Blender（若可用）。
- **P06衔接资产**：`gre/diaporama`、`jdnichollsc/seam`、`yaojie-shen/AutoTransition`、`gl-transitions` 作 `shot_link` 匹配转场实现/参考；不得无锚点硬切或把转场当连续性。

### 新增文件

- `templates/continuity_matrix.example.json`、`schemas/continuity_matrix.schema.json`
- `scripts/check_storyboard.py` 升级：校验 `shot_function/state_change/visual_intensity`、连续3镜设计变化、`shot_link` 链/视觉锚点/声音桥/strength/主链类型/连续性 avg；输出 pairs/avg strength。
- `schemas/storyboard.schema.json` 增加 `shot_function, state_change, visual_intensity, shot_link`。
- 示例：`templates/storyboard.example.json` 补齐上述字段与4对 `shot_link`（shape→motion→action→object，strength 4/4/4/5，avg 4.25）。
- 文档：workflow/SKILL/AGENTS/README/CHANGELOG/CITATION/scan_coverage 同步9项、7关口、回执规则、连续性与接入映射。

## [v1.3.0] - 2026-12-18

**参考清单 v2.0：结构重编 + 34 个深度搜索补充项目（306 → 340）。**

### 新增

- **参考清单结构重编**：由按历史检索批次堆叠的 20 节，重构为按工作流落点组织的 **16 个能力域 P00–P15**；新增「工作流阶段 → 能力域导航」「分类总览」「许可风险与使用边界」「本次新增速览」「维护方式」等。
- **新增 34 个 GitHub 项目（VK-307–VK-340，`orig_ref=DEEP-2026-12-18`）**：
  - P00（+4）：dsh-video-storyboard、runesleo/claude-video-kit、OYYH-Apple/video-storyboard-generator、ChangWenC/understanding-ladder
  - P01（+4）：blender/blender、dmtrKovalenko/fframes、0xS4N4TG/kinetograph、ybouane/VideoFlow
  - P02（+5）：wshuyi/remotion-video-skill、imMamdouhaboammar/motion-graphics-skills、GovinduSasanka/opus-motion-library、kekkorider/threejs-audio-reactive-visual、tgcnzn/Interactive-Particles-Music-Visualizer
  - P03（+3）：dacnay816y62-hub/cinema-dna-21x9x3、frankxai/awesome-motion-design-agent-skills、X-RayLuan/awesome-opus-5-5-video-prompts
  - P04（+2）：Wan-Video/Wan2.2、Lightricks/LTX-2
  - P06（+1）：pmndrs/postprocessing
  - P08（+5）：Breakthrough/PySceneDetect、soCzech/TransNetV2、UVA-Computer-Vision-Lab/OmniShotCut、tesseract-ocr/tesseract、PaddlePaddle/PaddleOCR
  - P11（+5）：OpenBMB/VoxCPM、ysharma3501/LuxTTS、samuel-vitorino/sopro、Zyphra/ZONOS3-Mini、leemysw/yovoice
  - P14（+2）：gokayfem/gaussian-splat-to-blender-nodes、cgvirus/blender-geometry-nodes-collection
  - P15（+3）：FireRedTeam/FireRed-OpenStoryline、yogendra-yatnalkar/storyboard-ai、receptron/mulmocast-cli
- **当前数据**：340 个规范仓库；分类计数 P00 46 / P01 13 / P02 60 / P03 14 / P04 11 / P05 13 / P06 18 / P07 7 / P08 17 / P09 8 / P10 22 / P11 34 / P12 20 / P13 13 / P14 20 / P15 24；许可风险桶 **91/340（26.8%）**。
- **新增数据生成器**（工作区）：`开源项目归档/export_reference.py`，以 `projects.json` 为唯一数据源，一次生成 workspace 清单、审计版归档、CSV 与仓库副本（`reference-projects.md`、中文名副本、`reference-archive.md`、`archive/projects.json|csv`），避免多处手改不一致。
- **文档同步**：工作流/SKILL/AGENTS/README/scan_coverage 示例全量计数更新为 340；`check_repo.py` 校验新分类计数与 91 个许可风险，并校验 `reference-projects.md` 与中文名清单逐字节一致。
- **许可变化**：新增 3 个未声明许可项目（cinema-dna、wshuyi/remotion-video-skill、imMamdouhaboammar/motion-graphics-skills，仅候选/灵感）；GPL/AGPL 项（Blender、GPL geometry nodes、storyboard-ai、mulmocast-cli 等）单独标注 copyleft 注意事项。

### 变更

- 根清单名称不变：**《Vibe知识大赏视频创作开源项目参考清单》**；仓库内主文件名 `references/reference-projects.md`，中文名文件保留兼容。
- 历史 306 基线、原清单解析规则与别名修正均在归档 README 中保留说明；历史 CHANGELOG v1.0–v1.2 条目不改写。

## [v1.2.0] - 2026-12-18

**多引擎工具链按场景选择**：根据实际拍摄/制作场景选择 HyperFrames、Remotion、Three.js、Blender 与开源项目资产，不再开工即锁死单一引擎。

### 新增

- **阶段 4.7.1 工具链 / 引擎路由（必须）**：每片先做真实环境探测，按每镜的叙事目的、立体/电影感/记忆点需求、本机可用性、许可、成本与团队复用，选择 `master_engine`（HyperFrames 默认 / Remotion 备选，二选一主时间线）+ `shot_routes[]`（每镜 engine/integration_mode/purpose/asset_ids/成本/本机就绪/许可/fallback）+ 允许混合（HyperFrames + 嵌入 Three.js + Blender 预渲 hero 素材）。
- **新产物 `02_story/toolchain_plan.json`**：字段 `master_engine, master_engine_why, master_license_status, local_probe, shot_routes[], external_tools[], proof_refs[], decision_basis, fallback_plan`；并同步 `brief.md` 的付费/外装授权状态。
- **场景路由表**：
  - HyperFrames（默认主时间线，Apache-2.0）：HTML/CSS/SVG/Canvas/GSAP 的 2D/2.5D 动字、图表、流程图、转场、快速迭代；
  - Remotion（备选主时间线，React 组件/复杂 UI 复用收益高时；个人/小团队 MIT，>3 人公司商业使用需授权；不建双主时间线）；
  - Three.js（MIT）：实时 WebGL 3D/2.5D 空间、可旋转相机/景深/透视、shader/后处理、粒子、3D 模型/数据、强立体 hero 镜头，嵌入主时间线 canvas 显式时间驱动或同参预渲；
  - Blender（离线预渲 hero 素材，不直接做样片主时间线）：复杂几何/光线追踪/体积光/玻璃金属布料/物理流体烟雾；预渲 PNG 序列或带 alpha ProRes/WebM，显式估算渲染成本；GPL 工程/脚本义务与输出用法自查；
  - 允许混合：如 HyperFrames 主时间线 + Three.js 嵌入 + Blender 预渲 hero 素材；统一帧率/分辨率/色彩/透明通道/时间码/重拍，一个主时间线最终合成。
- **环境/许可/成本纪律**：真实探测本机已装工具/版本/路径；不得声称未安装引擎可用；缺失工具/下载/安装/付费/Remotion 公司授权/Blender 插件/未声明许可先取得用户明确同意，否则走记录的 fallback。简单 2D 不强行上 3D，重 3D/仿真不硬用 2D 糊弄；不为用工具而用。
- **proof 要求**：每种拟用引擎/混合路线至少对目标镜头做 0.5–2s 低清 proof（Blender 可低采样/单帧短段、Three.js 嵌 HTML、Remotion 仅所需组件），验证立体层次/电影质感/记忆点且不破可读/安全框/重拍对齐；不达标/成本超预期换 fallback。
- **缓存与报告**：引擎/工具版本与路线进入 `manifest.json` 依赖哈希；路线/工具变更使受影响镜头失效并重出受影响镜头/样片；`production_report.md` 与 `video_feel_report.json` 增加实际引擎/路线/fallback 统计。
- **阶段 6/7/8/硬门槛/目录/启动方式**全部同步：阶段6新增引擎/路线自检；阶段7新增引擎路由调整影响映射；硬门槛新增「工具链 / 引擎路由」；`engine_compatibility` 明确列 HyperFrames/Remotion/Three.js/Blender/GSAP/Canvas/SVG。
- **新文件**：`templates/toolchain_plan.example.json`、`schemas/toolchain_plan.schema.json`、`scripts/check_toolchain_plan.py`；README/校验命令同步。

### 兼容性

- 不改变 8 项视频需求确认、叙事弧线、七拍、双模式纪律、重拍对齐 100%、记忆符号与立体/电影硬门槛；仅增加工具链选择自由度与证据要求。
- 现有 `video_feel_score` 权重、模板字段保持兼容；`toolchain_plan.json` 为阶段4新增必需。

## [v1.1.0] - 2026-12-18

**叙事驱动 / 电影感升级版**：目标函数改为先去 PPT 感、有明确故事线、强立体感、强电影视觉感、强记忆点、能成为爆款。**

### 破坏性调整

- **视频需求确认由 14 项收敛为 8 项（固定顺序）**：`视频时长、视觉风格、画幅、画质、帧率、背景音乐、口播音色、交付物`。原「剪辑节奏、动效、镜头语法、运镜、转场、音效」6 项不再由用户确认，改由阶段 3 **故事导演组自动决策**写入 `02_story/director_plan.json`（仍受硬门槛约束，用户通过样片/成片意见调整）。「配音」并入「口播音色（含是否口播）」；「配乐」改为「背景音乐」；「音效」不再单独确认；「风格」明确为「视觉风格」。
- **阶段 0 评分改为六维制作分 + 传播力留存分**：叙事弧线力 30 / 钩子与传播力 20 / 画面证据与可视化动效潜力 20 / 记忆符号与回扣 10 / 口播·无口播适配 10 / 本机落地与成本 10；另 100 分传播力/留存评分；`爆款综合分 = 制作六维×70% + 传播力×30%`。**叙事弧线力<18/30、制作<60、传播<60、缺关键拍、无主角/欲望/阻力/代价、纯信息罗列不得推荐**。
- **阶段 4 六维资产评分重定义**：电影感与立体感增益（键 `video_feel_gain`）30 / 叙事与镜头节奏适配 20 / 风格母题统一 15 / 可控性与可组合 15 / 记忆点与回扣 10 / 落地成本与性能 10；proof 必须验证空间层次/镜头运动/光影质感/记忆符号效果。
- **`video_feel_score` 权重重算**：镜头语法与叙事目的 20 + 动效编排与持续运动 15 + 节奏与重拍 15 + **空间立体与电影视觉 25** + 声画协同 15 + **记忆符号与回扣 10**（≥80）。

### 新增

- **叙事弧线为改写核心**：故事母题公式（大家以为 A，但真相 B；因为 C，所以 D；如果你正在做 E，必须记住 F）、主角/处境/欲望/阻力/代价、七拍弧线（钩子 0–3s → 常态代入 3–8s → 冲突/打破 8.6s → 升级/代价 → 机制与画面证据 → 顿悟/记忆句 → 回扣/行动）、张力/情绪曲线、**冲突/画面证据/情绪转折/记忆符号**四要素。
- **新产物**：`01_rewrite/narrative_arc.md`、`02_story/director_plan.json`、`hook_variants.json`、`look_kit.md`、`04_assets/selection/scan_coverage.json`、`07_qa/production_report.md`、`09_growth/experiments.json`、`09_growth/post_publish_review.md`。
- **记忆符号 `memory_symbol`**：简单、可重复≥3 次、有变化、可截图、可口播；初始→形变→回报态；开头/中段/结尾 ≥3 次出现镜头；封面/至少 1 标题/置顶评论复用；`memory_points[]` ≥2 类且含反常识金句或可截图知识装置之一。
- **立体/电影硬门槛**：默认 `spatial_depth ≥2.5D`；每镜 `depth_layers ≥3`（前景/主体/背景/氛围）；≥60% 镜头有前景遮挡/分层视差/景深/体积光/尺度层次之一；每 30s ≥1 hero 镜头；连续平光/无景深/无运动层 ≤2 镜；每镜必须填 `lighting` 与 `lens`；审片新增「立体感与电影视觉审片」。
- **双模式纪律**：有口播（每句≤18–25 汉字、一意一句、术语解释、每 10–15s 新悬念/证据/转折、关键句前后 0.3–0.8s 停顿、字幕只关键词/数字/结论≤2 行、画面不逐字配图、不机械念稿）；无口播（一镜一信息、改写句 100% 上屏且≥2.2s/句、主副字幕层级/关键词/知识装置、音乐/音效/画面证据承担叙事、禁止图片轮播/文字堆砌/无动作静镜）。
- **镜头表六问**：每镜 `narrative_purpose / gaze_target / subject_action / camera_move+lens / sfx_layer+sfx / narrative_link_to_next`；新增 `depth_layers, lighting, lens, memory_symbol_ref` 字段与校验。
- **样片叙事/立体必过项**：前 5 镜覆盖七拍前三拍并留 open loop；每镜 `depth_layers≥3`；至少 2 镜有前景遮挡/视差/景深/体积光之一且 ≥1 镜主动运镜；至少 1 次记忆符号。
- **阶段 8 统计/报告增项**：`depth_layers_avg / depth_cue_shot_ratio / hero_shot_count / flat_light_run_max / memory_symbol_appearances / narrative_beats_covered / voice_mode_rule_pass`。
- **阶段 10 封面/标题**：封面主视觉复用成片记忆符号/母题；标题/置顶评论回扣故事母题/金句；每版封面 2–3 张候选含 A/B 双主推各 1 张 + 备选。
- **新脚本/模板/Schema**：`scripts/check_director_plan.py`、`templates/narrative_arc.example.md`、`templates/director_plan.example.json`、`schemas/director_plan.schema.json`；`check_storyboard.py` 增加叙事目的/深度层/光镜/记忆符号校验。
- **外部方法论参考（取长补短）**：借鉴豆包文章《知识视频爆款制作方法》(https://www.doubao.com/thread/xjZ0Qesqfy2IH8Nxh) 的冲突/证据/情绪转折/记忆符号、故事母题、镜头六问与双模式纪律；外链仅作参考，非官方背书，不复制原文。

### 修订

- `retention_curve.md` 的钩子/奖励节奏由「每 15–20s」改为「**每 10–15s 新悬念/证据/转折或奖励**」，并禁止 >20s 疲软段。
- 阶段 1 改写稿由单一 `rewrite.md` 升级为三件套（`narrative_arc.md` + `retention_curve.md` + `rewrite.md`），交稿需报三者/改写稿绝对路径，未报视为未交稿。
- 阶段 7 确认循环由重走 14 项改为重走 8 项；样片意见（节奏/动效/镜头/运镜/转场/音效/立体/记忆符号）进导演组自动调整；叙事弧线/故事母题问题回阶段 0/1 改稿并重新确认。
- 阶段 4 输入由「14 项需求」改为「8 项需求 + narrative_arc/retention_curve + director_plan」。
- 资产选型 `视频感六维评分` 更名为「电影感/立体感/记忆点六维评分」，标签更新但 JSON 键名保持向后兼容（`video_feel_gain` 等 6 个键不变）。
- 阶段 0/1/2/3/4/6/7/8/9/10/11、硬门槛、工程目录、启动方式全部同步；`SKILL.md` 重写为 v1.1 叙事驱动版。

## [v1.0.0] - 2026-12-18

首个公开版本：把“叙幕Vibe 风格知识短片”的完整制作方法整理为可加载的 DSH Skill、可阅读的规范、可验证的模板与项目库。

### 新增

- **完整工作流（阶段 0–11，6 个确认关口）**：爆款改写方案 → 改写稿确认 → 14 项视频需求确认 → 事实核查、导演设计与分镜 → 全量资产深挖与选型 → 音频轨 → 前 5 镜样片 A/B → 样片确认循环 → 全片渲染 → 审片 → 交付包 → 发布后复盘。
- **传播力 / 留存评分**：阶段 0 在五维制作分之外增加 100 分制传播力/留存评分（受众清晰 20 / 钩子与留存曲线 30 / 情绪唤起与可转述 25 / 互动收藏 25），按 `制作五维 × 70% + 传播力 × 30%` 计算爆款综合分；制作或传播 <60 不得推荐。
- **口径升级**：阶段 1 新增留存曲线 `retention_curve.md`、`memory_points[]`（至少 2 类，含反常识金句或可截图知识装置之一）与钩子 A/B。
- **14 项视频需求确认**：时长、风格、画幅、画质、帧率、配乐、配音、音效、剪辑节奏、动效、镜头语法、运镜、转场、交付物。逐项弹选；候选附来源、理由、就绪/成本、许可/付费状态、五维评分和明确推荐；选项末尾先 `换一批`、后 `自定义`；`换一批` 排除已出现候选。
- **重拍驱动硬规则**：配乐确认后分析 BPM、拍号、`beats[]` 与全部重拍 `downbeats[]`（`bar_index/time_sec/timecode`），输出 `beatgrid.json` + `downbeats.md`；**每一次离散画面变化都落在重拍上（误差 ≤1 帧，样片与全片 `downbeat_hit_ratio = 100%`）**。
- **视频感 / 反幻灯片体系**：平均镜长、镜长标准差、最长镜、连续同景别/构图上限、连续静态机位、无可感知运动上限、运动层数量、主动运动覆盖、纯文字卡占比、视觉峰值间隔、`change_budget[]`/`quiet_downbeats[]`、`video_feel_score ≥80` 等。
- **阶段 4 全量资产深挖与选型**：按当前文案与 14 项需求，对本仓库归档的 **306 个规范开源仓库 + 本机素材 + HyperFrames registry** 同池检索并拆解 `subcomponent`；采用视频感六维评分（视频感增益 30 / 镜头节奏适配 20 / 风格母题统一 15 / 可控性与可组合 15 / 记忆点峰值 10 / 落地成本 10），许可/付费为资格门槛，出 primary + backups + fallback 并做小样 proof；记录写入 `04_assets/selection/`，并附 `scan_coverage.json` 可审计全量扫描。
- **A/B 样片与封面/标题**：阶段 6 输出 A/B 双版前 5 镜样片 `sample_first5.mp4` / `sample_first5_B.mp4`；阶段 10 每版封面 2–3 张候选含 A/B 双主推各 1 张 + 至少 1 张备选；`publish.md` 提供 3 条标题候选（A/B 双主推 + 备选）、置顶评论 CTA 与实验假设/ID；`experiments.json` 登记实验。
- **阶段 11 发布后复盘**：发布 24–72h 后采集 2s 跳出、5s 完播、完播率、平均播放、互动率、封面点击等，形成 `post_publish_review.md` 并回写 `look_kit.md`、钩子库与模板。
- **系列 Look Kit**：2–3 套标题/字体系统、1 个母题变形语法、5–7 个签名动效/转场、1 个签名音效、2–3 个镜头模板；后续每集复用 70–80%。
- **必备内部 animatic**：开场前 5 镜、首次视觉高潮、中段 5–8s、收尾四段低清预演；不新增人工关口，不替代阶段 6 真实样片。
- **资产与参考项目库**：从原清单 308 个 GitHub 链接条目去重合并得 **306 个规范仓库**（`VK-001`–`VK-306`，16 个能力域 P00–P15），附许可风险与采用建议；保留原始参考清单、分类归档全表与视频感优化分析报告。
- **工程化文件**：`schemas/`（beatgrid / storyboard / selection JSON Schema）、`templates/`（brief、rewrite、look kit、publish、beatgrid、storyboard、selection 五件套、experiments）、`scripts/`（三个标准库校验脚本）、`README.md`、`LICENSE`（MIT）、`CHANGELOG.md`、`CONTRIBUTING.md`、`CODE_OF_CONDUCT.md`、`SECURITY.md`、`CITATION.cff`、`.gitignore`、`.editorconfig`、Issue 模板。

### 修订

- 样片由“固定 10 秒”改为“前 N 镜（本版本为前 5 镜）连续渲染，时长 = 该版前 5 镜 `duration` 之和”；原固定 10 秒/3 镜规则废止。
- 原“卡点得分 ≥90%”废止，改为画面变化-重拍对齐率 100%（误差 ≤1 帧，样片与全片同标准）。
- 样片配音与混音试配由“前 10 秒”改为“前 5 镜总时长”：`vo_sample.wav` / `mix_sample.wav`；B 版有差异时 `vo_sample_B.wav` / `mix_sample_B.wav`。样片锁定后阶段 8 再补全 `vo.wav`、`final_mix.wav`。
- 组件/素材 / 是否允许 AI 生视频仍不列入 14 项需求确认；默认不调用付费 AI 生视频。
- 确认项交互保持逐题不跳题，但推荐项置顶并支持“采用推荐并下一题”。

### 许可与第三方说明

- 本项目自身代码与文档：MIT（见 `LICENSE`）。
- `references/` 中的 306 个第三方 GitHub 仓库仅被索引、链接与分析，未随本仓库分发源码；其许可各自独立（其中 88/306 为未标注/未声明或自定义/非 OSI 许可，采用前必须自行核对）。详见 `references/archive/README.md` 与 `references/reference-archive.md`。
- “Vibe知识大赏”、抖音及其他名称/商标归其各自权利人所有；本项目为非官方项目，无隶属或背书关系。
