# 叙幕 v2.4.0 执行手册

## 一次只执行当前阶段

从技能根运行以下 PowerShell 示例。`$p` 是独立项目绝对路径。`templates/*.example.json` 展示格式，不能直接当作用户选择、证据、设备清单或审片结果。完整示范可读 `tests/test_pipeline.py`，该文件构造临时测试信号与模拟记录，严禁将它用于生产项目。

```powershell
$env:PYTHONUTF8='1'
Set-Location (Join-Path $HOME '.dsh/skills/xumu-vibe-video-creation-workflow')
$p='D:\作品\我的新项目'
python -B scripts/check_repo.py
python -B scripts/xumu.py init "$p" --model "此处填会话显示的实际模型ID"
python -B scripts/xumu.py status "$p"
```

仅新项目运行 init。用 `00_brief/workflow.lock.json` 查安装根、运行文件摘要、归档摘要与模型。复工先 status。锁不匹配用原完整包，旧版无锁项目回原工作流。迁移只在副本逐步复核。不要把新版模板覆盖到旧片。原始资料放 00_input，作者代码放 06_video。清单内文件均用项目相对路径，不含盘符，建议用 /。哈希为实际文件字节的 SHA-256 小写十六进制值。文件最后一次落盘后计算。

## 关口通用操作

- 按下表用 `python -B scripts/check_project_bundle.py "$p" --stage 0`，将最后的数字换为当前阶段。返回非零就修复后重跑。只在对应关口生成 `00_brief/gateN.ready.json`。向用户展示同一批证据，提出明确选择并等待。
- 收到真实选择后，按当前关口运行 `python -B scripts/xumu.py confirm "$p" --gate 0 --reply-ref "$replyRef" --choice "$choice"`。`$replyRef` 引用本次实际会话和消息，`$choice` 在关口 0 是获选方案原名，关口 4 是 A 或 B。关口 1、2、3、5 只填真实回复引用，省略 --choice。命令复核文件后更新 gates.json 与 run_state.json。脚本无法鉴定会话身份，严禁填模拟值。禁止批量串联确认。
- 修改已过关的材料前执行 `python -B scripts/xumu.py reopen "$p" --gate 3 --reason "$reason"`，按实际影响选最早关口，保留历史，后续确认失效。已有样片清单时重开关口 0–4 会递增当前轮次，核对后再渲染；保留旧轮目录。只修全片时使用新的证据子目录与新输出名，保留已选样片轮次。改故事、音乐、画幅、事实或降低表达须回相应关口。审批之后不得在已经锁定的 brief 或 storyboard 末尾追加笔记，复盘另存。

| stage | 需要准备或复核 | 技术通过后 |
| --- | --- | --- |
| 0 | 方案与全量扫描，参照 [参考指南](reference-guide.md) 编辑草稿、补齐真实取舍 | 关口 0 |
| 1 | 01_rewrite 的三份 Markdown、story_actions.json、approved_copy.json，用 story_actions 示例核对七拍 | 关口 1 |
| 2 | 00_brief/brief.md 和 delivery.json。needs 九项文字，outputs 逐个写 id、宽、高、帧率、是否带音轨。第一项用于样片。所有输出共享确认帧率。未选口播时 needs.voice 统一写“不要口播”，无音效写“不要音效” | 关口 2 |
| 3 | 完成下文的导演计划、两板、预演和全部证据 | 关口 3 |
| 4 | 确认后用 --stage 4 重扫全库，补齐决策、工具选型和配对试验 | 直接做音频和 A/B |
| 6 | 两个当前轮前五镜及逐版独立证据 | 关口 4 |
| 8 | 核对已选版本、试验和工具链 | 直接做全片 |
| 9 | 全片交付清单、终审及逐版证据 | 关口 5 |
| 10 | 预览确认后复核同版文件 | 整理交付物，不自动发布 |

关口 1 前按 approved_copy.example.json 列出 A 与 B 的完整上屏句 ID 和原文，scheme 填关口 0 选定名称，voice_mode 与导演计划一致。两套文字都要在 rewrite.md 逐字列明并随稿交确认。无口播时核对原文覆盖后再锁定。有口播只列上屏的部分，无字可留空数组。

## 关口 3 前的工程文件

```powershell
python -B scripts/probe_toolchain.py "$p" --search-root "D:\dsh_workspace\多模态任务"
python -B scripts/export_storyboard_md.py "$p/02_story/storyboard.json" -o "$p/02_story/storyboard.md"
python -B scripts/check_project_bundle.py "$p" --stage 3
```

第一行应在选路之前运行。后两行只在以下材料形成后运行。

- 00_brief/budget_preflight.json、01_rewrite/facts.md 或 02_story/facts.md、05_audio/doc/beatgrid.json 和 downbeats.md。写实际音乐时基、预算、风险与事实核查依据。
- 02_story 下的 visual_style.md、look_kit.md、rhythm_plan.json、director_plan.json、dramatization_plan.json、continuity_matrix.json、toolchain_preflight.json 以及自动探测结果 capabilities.json。节奏计划记录段落时间、重拍来源、视觉峰值、留白和理由。详见 [导演工作台](director-guide.md)。
- A 用 storyboard.json、direction.json，B 用 storyboard_B.json、direction_B.json，均为全板。hook_variants.json 指定变量与假设。storyboard.md 由 A 版导出，另列 B 差异。两板共用故事、演出、连续性与镜号。无口播逐句从已确认改写核对字幕表，不能只审表内自洽。
- 02_story/animatic/animatic_manifest.json 指向真实预演与静帧。[媒体验证](media-validation.md) 说明解码规则。阶段 4 填 02_story/toolchain_plan.json 逐镜确定实际执行引擎。04_assets/selection/trials.json 对应高风险和待验证镜头，绑定分镜与设备摘要、常规与取消触发视频、导演实际观察。proof_refs 引用正常试拍。试拍失败先修动作。

## 每次样片或全片渲染后

1. 参考 sample_manifest 或 full_manifest 示例写 `07_qa/sample_manifest.json` 或 `07_qa/full_manifest.json`。轮次须与 run_state.current_round 一致。样片用 `03_preview/round-01/sample_first5.mp4` 与同目录 `sample_first5_B.mp4`，A/B 记录分别为 check.md、check_B.md。全片 chosen_hook 等于关口 4 的选择，outputs 依交付清单次序列出，均使用已选钩子的板。每个输出使用自己的 QA 子目录、审片文件及报告。
2. 执行 `python -B scripts/prepare_review.py "$p" --scope sample`，全片改为 `--scope full`。它解码实片，写 measured_metrics.json 和 frames/frames.json。旧证据不可覆盖。重新渲染时使用新目录。
3. 从渲染器真实日志生成 render_trace.json。填写 scope、variant（样片 A/B 或交付输出 id）、round、video_sha256、storyboard_hash、作者标识、执行文件与日志。按本次范围对应每镜，写 engine_route、实际层与字段消费依据，逐镜 observed_change_frames 按 change_events 顺序写实测的全片帧号（从 0 起，按实际重拍和计划时间各校验一帧误差，不能抄计划），照 frames.json 引用 proof_refs 与 boundary_link.frames。记录可见字幕文本、时段、行数、遮挡和实际 SFX。对照画面核实关键动作和离散变化是否真落重拍。
4. 独立复核者按 muted_review、independent_review 示例先盲看后核对，每个事件标出前态、触发、结果与可见证据。只交去字静音预览给初看者，之后再给实际交付视频，最终才出示计划。审片记录绑定对应交付视频摘要。缺真实独立看片就直说缺少什么，不能自己换名字签字。scene_cuts.json 填检测或逐切观察，漏检的切口写真实证据。全片另填 ocr_readability.json 与 video_feel_report.json，分别绑定实片。用实际字号和手机画面复查文字、遮挡与安全区。
5. 最后写 anti_ppt_audit.json，关联分镜、实测、切点、日志及相应报告的实际摘要，列出独立看片记录。每个样片只审该版全板前五镜，全片全部审。07_qa/production_report.md 和 07_qa/review_receipt.md 汇总各版结果、异常和处理依据。样片执行 --stage 6，全片执行 --stage 9。检查会重新解码、重取证据帧并比对。不可拿单文件结构检查代替工程检查。
6. 新工程出现缺字段时，先按同名模板和实际错误定位。严禁复制示例哈希、时码、作者或观众。实测能发现错误版本、静帧和时序问题。字幕是否真被读清、演员是否真做了选择和观众如何理解，需要实际看片。
