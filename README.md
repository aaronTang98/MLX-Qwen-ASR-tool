# MLX-Qwen3-ASR

面向 macOS Apple Silicon 的**单机本地语音转文字工具**。音频与转写内容默认只留在你的设备上，不上传、不联网推理、无账号与遥测。

## 产品能力

- **两种使用方式**：命令行 `mlxasr` 与浏览器 WebUI，共用同一套模型与配置。
- **两种模型**：`0.6B` 更快，`1.7B` 更精准，可随时切换。
- **多格式输入**：mp3、wav、m4a、flac、aac、ogg、wma，以及 mp4、mov、avi、mkv、webm（自动提取音频）。
- **常用选项**：时间戳、指定语言、说话人分割、批量转写、输出格式与目录。
- **隐私边界**：WebUI 只监听 `127.0.0.1`，临时文件任务结束即删除，日志不含转写正文。

## 运行环境

| 项目 | 要求 |
|---|---|
| 操作系统 | macOS 14.0（Sonoma）或更高 |
| 芯片 | Apple Silicon M1 / M2 / M3 / M4 |
| 内存 | 建议 8 GB 以上，16 GB 更佳 |
| 存储 | 至少 10 GB 可用空间（用于模型与依赖） |
| 运行时 | Python 3.12、ffmpeg（安装脚本负责准备） |

## 快速开始

```bash
# 1. 获取代码并安装（安装阶段联网下载依赖与模型，之后可离线使用）
git clone https://github.com/aaronTang98/MLX-Qwen-ASR-tool.git
cd MLX-Qwen-ASR-tool
./install.sh
```

安装脚本会询问是否把 `mlxasr` 快捷命令写入 `~/.zshrc`；若跳过，可直接调用虚拟环境中的命令。

```bash
# 2. 命令行转写
mlxasr 录音.mp3
mlxasr 录音.mp3 --timestamps > 笔记.txt

# 3. 或启动浏览器界面
./run-webui.sh
# 打开 http://127.0.0.1:8000
```

更多用法见 [使用指南](quickStart.md)。

## 文档

| 文档 | 内容 |
|---|---|
| [使用指南](quickStart.md) | 手动安装、CLI 参数、WebUI 配置、模型管理、更新与卸载 |
| [故障排查](troubleshooting.md) | 常见症状、错误码、日志位置 |
| [隐私说明](PRIVACY.md) | 数据处理、联网行为、保存与删除 |
| [开发与发布](DEVELOPMENT.md) | 开发环境、测试门禁、版本流程 |

## 版本与许可

- 当前版本：`v0.4.0`（语义化版本）
- 许可证：Apache-2.0，详见 [LICENSE](LICENSE)
- 项目地址：https://github.com/aaronTang98/MLX-Qwen-ASR-tool
- 问题反馈：在该仓库提交 Issue，并附上系统版本、芯片型号和错误码（不要附上真实音频或转写内容）
