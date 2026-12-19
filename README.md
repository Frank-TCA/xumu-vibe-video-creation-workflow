# 叙幕 Vibe 视频创作工作流 · v2.4.0

从文案到知识短片。用观众能看见的动作证明一个判断，让一个记忆符号在结尾兑现开场的承诺。适用于 Vibe知识大赏和其他知识型视频。导演中心制、两轮全量检索、9 项需求及六个用户确认关口贯穿全程。

## 安装与验证

完整复制 `xumu-vibe-video-creation-workflow` 到 Harness 的技能目录。保留隐藏文件、scripts、config、references、templates、schemas 和 tests。使用 Python 3.10+，媒体和完整测试另需 PATH 中的 FFmpeg 和 ffprobe，测试编码使用 libx264 与 AAC。核心脚本使用 Python 标准库。渲染工具按项目选择，技能自身不安装或下载它们。

```powershell
$env:PYTHONUTF8='1'
$skill = Join-Path $HOME '.dsh/skills/xumu-vibe-video-creation-workflow'
python -B -X utf8 "$skill/scripts/check_repo.py" --full
```

新项目与技能包分开放置。对已有工程先查项目锁。备份后在副本上做迁移评估，不用新版覆盖已确认的旧工程。开发者可从仓库根运行同一命令。去掉 `--full` 做快速检查。完整测试在临时目录生成可解码的测试信号，模拟回复、观众记录和工程数据，结束后清理。它不调用真实发布平台。

## 使用入口

- [SKILL.md](SKILL.md) 负责启动和恢复。[工作流](references/workflow.md) 说明阶段、决策与回执。[执行手册](references/runbook.md) 列出命令与证据路径。
- [导演工作台](references/director-guide.md) 以《第一封回信》演示七拍、视觉因果和跨镜字幕。18 秒七镜模板只作工程示例。
- [参考指南](references/reference-guide.md) 说明如何检索本地 340 项归档并保留弃用依据。[中文清单](references/Vibe知识大赏视频创作开源项目参考清单.md) 与 [结构化索引](references/archive/projects.json) 供进一步查阅。
- [媒体验证](references/media-validation.md) 说明如何重测实际 MP4。[阈值配置](config/thresholds.json) 约束可重算项目。画面是否有说服力还需看片，传播效果需根据真实受众数据评估。

[版本记录](CHANGELOG.md) · [MIT License](LICENSE) · [第三方说明](THIRD_PARTY_NOTICES.md)。项目许可不涵盖第三方音乐、字体、模型、影片和素材。
