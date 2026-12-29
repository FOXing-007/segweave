# Segweave

[English](README.md)

**把 AI 生成的短视频片段，织成一条清晰、可直接发布的长视频。**

AI 视频模型通常一次只能生成 4–15 秒。做一条 30 秒、60 秒甚至更长的片子，
就要反复做几件事：提取上一段的末帧、拿它当下一段的起始帧、把所有片段
拼起来、检查每个接缝、最后编码成在手机上看依然清晰的文件。

Segweave 就是为这套“生成之后”的流程做的小型本地命令行工具。它不绑定任何
模型：Veo、Kling、Runway、Seedance、Luma、本地模型，甚至普通相机素材都可以。
它不调用模型 API、不上传你的素材、不打包模型权重，也不需要 GPU。

## 为什么不直接用 FFmpeg？

当然可以直接用，Segweave 本身也透明地建立在 FFmpeg 之上。它省掉的是创作者
反复踩的坑：

- 不同片段的分辨率、帧率、采样率经常不一致，有的甚至没有音轨；拼接前会先统一。
- 末帧续接的片段应该硬切，画面对不齐的独立镜头才适合短交叉淡化；Segweave 把
  这个选择做成明确命令，不用手写一长串滤镜图。
- 没有声音的片段会自动补一条等长静音轨，拼接不会中途因为缺音轨失败。
- 交付编码默认不降分辨率，使用 H.264/yuv420p、AAC 和 `faststart`，避免压成糊文件。
- 接缝联系表可以在发布前快速检查每个拼接点。

## 环境要求

- Python 3.10+
- 系统 `PATH` 中有带 `libx264` 的 `ffmpeg` 和 `ffprobe`

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg
```

## 安装

首个 PyPI 版本发布前，先从本地源码安装：

```bash
git clone https://github.com/FOXing-007/segweave.git
cd segweave
python -m pip install .
segweave --help
```

## 末帧续接工作流

先用你喜欢的模型生成第一段，再提取交接帧：

```bash
segweave probe seg1.mp4
segweave last-frame seg1.mp4 seg1-last.png
```

把 `seg1-last.png` 作为第二段的起始图，逐段重复。全部生成完后硬切拼接——
相邻帧本来就对齐，交叉淡化只会产生重影：

```bash
segweave concat joined.mp4 seg1.mp4 seg2.mp4 seg3.mp4
```

检查接缝，再编码交付：

```bash
segweave seams joined.mp4 seam-sheet.png --at 8,16
segweave scenes joined.mp4
segweave deliver joined.mp4 final.mp4 --crf 20
```

## 命令一览

| 命令 | 用途 |
|---|---|
| `segweave probe VIDEO` | 以 JSON 显示分辨率、帧率、时长、编码和是否有音频。 |
| `segweave last-frame VIDEO OUT.png` | 提取末帧，用于下一段续接。 |
| `segweave first-frame VIDEO OUT.png` | 提取首帧。 |
| `segweave concat OUT.mp4 SEG1 SEG2 [...]` | 统一规格后硬切拼接，适合末帧续接。 |
| `segweave stitch OUT.mp4 SEG1 SEG2 [...] --fade 0.35` | 每个接缝做短视频/音频交叉淡化。 |
| `segweave seams VIDEO OUT.png --at 8,16` | 生成接缝附近帧的联系表。 |
| `segweave scenes VIDEO` | 列出可能的场景切换时间点。 |
| `segweave deliver IN.mp4 OUT.mp4 --crf 20` | 编码清晰、手机友好的 H.264/AAC MP4。 |

默认不覆盖已有输出文件，需要覆盖时加 `--force`。

## concat 还是 stitch？

下一段是以上一段末帧为起始图生成的，或者你本来就想要干净的剪辑切点，用
**`concat`**。

独立生成的镜头画面接近但硬切会跳，用 **`stitch`**，淡化保持在 0.25–0.4 秒左右。
淡化太长，运动主体会变半透明并出现重影。

## 可选外部工具

Segweave 不打包大型二进制或模型。某一张交接帧需要修复或放大时，可以先用
Real-ESRGAN 等外部工具处理静态图，再生成下一段；极短的问题片段也可以在外部
用 RIFE 等补帧工具处理。它们都是可选的，有各自的许可证，核心流程不依赖它们。

## 项目状态

Segweave 目前是早期的 `0.1.0` 版本。核心命令已用 FFmpeg 合成片段测试，
覆盖分辨率/帧率不一致和缺失音轨等情况。真实创作者素材是最好的测试数据：
如果某个接缝、时间戳或音频情况出问题，欢迎提 issue，并附上每段的
`segweave probe` 输出（不要分享私人素材或凭据）。

后续计划见 [ROADMAP.md](ROADMAP.md)，参与方式见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可证

MIT，见 [LICENSE](LICENSE)。
