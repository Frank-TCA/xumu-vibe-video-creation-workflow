# v2.4.0 媒体验证

从工作流根目录调用脚本。项目可以在任意目录。需要 Python 3.10+、ffmpeg 和 ffprobe，不依赖额外 Python 包。所有媒体检查只访问本机文件。校验失败先修源文件，再重新生成当前轮次的证据。

## 阶段 3　让导演和用户看见真实运动

1. 复制 `templates/animatic_manifest.example.json` 的结构，换成实际故事和镜头区间。使用项目相对路径。片段按全片时间填写，列出区间内有交集的所有镜号，左闭右开。预演文件本身从零开始播放。
2. 至少四段不同的 MP4，分别设 `role` 为 `opening`、`climax`、`middle`、`ending`。开场覆盖前五镜，首高潮测试最难的动作，中段取片中连续 5–8 秒，结尾覆盖最后一镜的收束。补充片段可使用 `extra`。低清、低帧率可用。预演不要求配乐。
3. 用 `key_stills` 逐张列出 6–10 张可解码、内容不同的 PNG、JPEG、BMP 或 WebP 静帧。优先保留触发前、触发时、结果出现后三个时点，以及构图、尺度、遮挡或光线改变的关键帧。
4. 实际调用时带上 `--project-root`，否则只检查清单结构。脚本逐项解码，拒绝文本伪装、缺失、截断、重复、全静态预演、镜号不符、越界和时长偏差超过一帧。重复判断依据缩小后像素的完全一致，改码、增加噪声或改帧率仍需人工判断。回执列出各片段与静帧的可打开路径，等待原有关口 3 的用户确认。

```powershell
$project = 'D:\视频项目\我的项目'
python scripts/check_animatic_manifest.py "$project/02_story/animatic/animatic_manifest.json" --project-root "$project"
```

## 阶段 6 和 9　重测当前轮次的每个输出

对每个样片和画幅分别执行，输出文件路径要和对应清单匹配。A/B 各自用已批准的分镜与素材版本。若 A/B 共用同一时序和分镜，仍按各自实际 MP4 生成独立测量。以下是调用格式，目录和文件名以项目实际清单为准。

```powershell
$board = "$project/02_story/storyboard.json"
$preview = "$project/03_preview/round-01"
python scripts/measure_render.py "$preview/sample_first5.mp4" --scope sample --storyboard "$board" --out "$preview/metrics_A.json"
python scripts/measure_render.py "$preview/sample_first5_B.mp4" --scope sample --storyboard "$board" --out "$preview/metrics_B.json"
python scripts/measure_render.py "$project/08_export/master_16x9.mp4" --scope full --storyboard "$board" --out "$project/07_qa/measured_metrics.json"
```

- 样片把整板前五镜作为范围，仍绑定整份分镜文件的 SHA-256。全片包含全部镜头，中间不能跳过镜头。旧的 `--max-shots` 仅作为显式上限，若会截断则报错。无默认 80 镜上限。
- 使用从零开始的固定帧率 MP4，画幅旋转要烘焙进画面。实际宽高、视频流时长、声明与解码帧数、音频轨存在情况、音轨时长和采样率写入 `ffprobe`。无声轨不会被伪装成静音音频。是否应该有声轨按已确认的需求和交付类型判断。
- ffmpeg 依次解码全片，音轨存在时一并校验。默认灰度长边 64 像素，按比例自动适配竖屏。可用 `--size` 指定长边 64–256 像素的等比例尺寸。每次测量最多处理 256 MiB 的下采样数据，超出请减小采样尺寸。检测失败时返回非零码，任何旧文件均不得复用。
- 每镜选择首尾和按约每秒 8 个间隔均匀分布的采样帧，记录真实索引和平均、峰值归一化灰度差。平均值达到 0.004 记录 `moving_proxy`。每个计划切点单独比较相邻两帧与直方图。与旧版三帧法采样频率不同，数值不宜混用。纯黑过场可以存在；整片没有画面变化或无法完整解码则拒绝。
- 测量文件同时绑定视频与分镜 SHA-256、范围和工具版本。`validate_measurement` 在本机重新解码、重算并逐字段比对。换版本、转码或更改分镜后重新生成证据。示例 `templates/measured_metrics.example.json` 来自 18 秒 12 fps 测试图视频，供字段演示，不能用于项目验收。

## 画面判断与反例

帧差能发现像素变化。字幕、闪光或背景粒子同样会提高帧差。实际切点须由检测或逐切审片另外确认。独立看片时先隐去解释文字、静音，看懂目标、阻碍、行动和结果，再打开实际交付版检查文字、声音和误读。若画面中灯在光点到达前就亮，记下时码，退回实现层改为同一事件驱动。程序化镜头可以再关闭触发器一次，检查结果是否随之消失。即使所有测量都通过，这些审片与人工确认仍不可省略。

执行 `python -B tests/test_media.py -v` 可用临时文件复测解码、重复素材、假媒体、时长、竖屏、81 镜和篡改指标等案例。
