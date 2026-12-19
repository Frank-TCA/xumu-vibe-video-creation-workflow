# 两轮全量参考与工具探测 · v2.4.0

每次检索对本机 `references/archive/projects.json` 的 340 条记录逐条重新计算匹配情况，零分项也在内。可以附加本地的镜头案例索引。脚本不联网，不发起外部下载或安装。读过索引、看过演示、读过源码和本机试拍要分开记录。最终取舍始终归导演，包括全部弃用后自研。

## 从画面问题开始

以下命令在技能根目录执行。把 `$p` 改成当前项目的绝对路径。Windows 终端建议设置 `$env:PYTHONUTF8='1'`。

```powershell
$p = 'D:\作品\测试工程'
python scripts/scan_references.py "$p" --stage 0 --query "如何让回信改变等待者的决定 方向 轮廓 讲解 动画" --target "第一封回信" --target "传不过去的圆环"
```

阶段 0 先列动作问题与候选方案或事件名，检索后再定改写方案。此时分镜尚未形成，不能杜撰 S01 等镜号。脚本输出 `00_brief/reference_scan_stage0.json` 草稿。导演查看候选，按需要回看演示或源码，对比至少三项不同来源。每套方案分别保留至少三个不同编号，各自关联转译记录。对每个方案说明会怎样拍、有什么限制、为什么保留或否决。换一批也要重新检索，已确认的版本不能被静默覆盖。

阶段 4 读取已确认的实际分镜，使用交付预算、试拍中暴露的问题和当前镜号重新查询。可重复指定 `--target`，省略时以全板镜号为目标集合。结果写入 `04_assets/selection/scan_coverage.json` 并锁定分镜文件摘要。另在 `04_assets/selection/director_decision.md` 写最终决定，记录究竟是哪个动作的可读性改善了，或为什么保留自研做法。

```powershell
python scripts/scan_references.py "$p" --stage 4 --query "手套挡住接口 接触 阴影 景深 WebGL Blender" --target S04 --target S05
```

两个查询都在仓库全名、说明、分类以及本地案例机制和结果中检索。英文按词，中文按相邻双字匹配。星数、模型偏好和预填候选不参与打分。建议在自然语言问题后补上具体术语。匹配分数只帮助决定先阅读什么。命令行显示前十个正分项，草稿预填最多五个正分候选。可按 `ranked` 里的 ID 去原库查找其余条目，导演可以考察任何项目。无匹配时更换术语，不自动推荐。

## 保存案例，记录真实采用情况

附加 `--casebook "路径\片段索引.json"` 读入自建案例列表。每条需有唯一 `case_id`、原库 `ref_id`、证据级别 `level`、可回访 `source`、精确到演示时间段或源码位置的 `locator`、动作机制 `mechanism` 和适用限制 `limit`。试拍还需写 `result`。以下只展示格式，示例位置不能直接充当审片证据。

```json
[
  {
    "case_id": "C01",
    "ref_id": "VK-052",
    "level": "demo",
    "source": "填写实际演示来源或本地路径",
    "locator": "00:02.1–00:03.8",
    "mechanism": "侧光穿过接头缺口，接合后漏光消失",
    "limit": "近看明显，缩到手机大小还需确认"
  }
]
```

索引在每轮台账保留快照，镜头复盘后将验证过的片段写回自己的案例库。不要把新案例直接改进已锁定的台账。禁止把他人未授权的视频、素材、密钥或带令牌的地址打包进入工程。

1. 核对 `reference_hits` 中的来源、原名、类型以及要解决的问题。至少三个不同编号。可换候选，不需要全数采用。
2. 完成 `reference_translations`。同来源、同机制、同目标不能重复计数。阶段 0 用 `applied_to_schemes` 对应目标名，同时补齐 `per_scheme_refs`、`director_decision`。阶段 4 用 `applied_to_shots` 对应真实镜号，另填 `reference_basis`。
3. 每条写明机制、目标、转译方案、理由、证据级别和决定。仅查归档时填 `level=metadata` 和原库 URL，可选 `reference_only`、`reject`、`self_create`。即使只读元数据也要解释它没有证明什么。逐条记录实际观察结果，不能预先声明试拍成功。
4. 看过源码、演示或做过试拍后，用 `level=source/demo/trial` 及与案例一致的 `case_id`、`source`。可选 `borrow_mechanism` 仅借鉴机制。阶段 4 直接复用或改造用 `adopt/adapt`，必须有 `trial` 案例、`license_check`、项目内试拍文件 `proof` 及 `proof_sha256`。许可和金额按用户授权核实，不能依据元数据自行推断。哈希可由 `(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()` 取得。
5. 原始查询、候选排序、案例快照与板摘要由程序写入。需要改检索输入时重新运行，附加 `--decisions 旧台账路径` 可读取已写决定并重新全量计算。脚本在输出目录的 `.xumu-history` 中保留被替换的文件。旧决定仍需导演复核，旧确认不得沿用。

```powershell
python scripts/check_reference_scan.py "$p/00_brief/reference_scan_stage0.json" --project-root "$p" --stage 0
python scripts/check_reference_scan.py "$p/04_assets/selection/scan_coverage.json" --project-root "$p" --stage 4
```

每轮只在相应阶段执行。省略 `--project-root` 仅用于示例结构检查。真实项目模式会重算全库匹配、核对检索摘要并检查镜号和试拍文件关联。它无法自动证明导演真的看过某段演示，最终仍需独立审片。

## 工具到哪一步才算可用

```powershell
python scripts/probe_toolchain.py "$p" --search-root "D:\作品"
python scripts/probe_toolchain.py "$p" --check
```

`02_story/capabilities.json` 记录 PATH、当前项目、npm 本机缓存、HyperFrames 浏览器缓存和附加搜索目录。文件发现默认限六层、5000 个目录，未发现只表示在本次范围未找到。用重复的 `--search-root` 指定便携工具或相邻工作区，不要扫整块磁盘。

仅发现路径标记为 `candidate`，仅读取包版本为 `manifest_read`。脚本不会直接启动搜索目录下的未知程序。若确认便携 Blender 和 Three.js 的来源可信，再显式传 `--blender "完整的 blender.exe 路径"` 和 `--verify-three "完整的 node_modules\three 路径"` 做版本与模块导入测试。附加参数需同一次带上搜索根。`verified` 仅针对相应版本或导入检查。真正将引擎用于高风险镜头前，在当前项目试拍 1–2 秒，核对接触点、遮挡、时基、性能和授权，保留通过或拒绝的依据。失败时解释影响，明显改变已批准镜头需回关口 3。
