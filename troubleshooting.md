# 故障排查

按症状定位问题。所有示例命令均在 `~/mlx-qwen3-asr/venv` 环境中执行；若未配置 `mlxasr` 快捷命令，请用虚拟环境中的绝对路径。

## 先做三项检查

```bash
# 1. 运行时版本
python3.12 --version
pip show mlx-qwen3-asr

# 2. 模型是否就绪（选择选项 4 只查看状态）
./download_models.sh

# 3. 查看 WebUI 元数据日志（不含转写正文）
cat ~/mlx-qwen3-asr/logs/server.log
```

命令行环境诊断可直接运行 `mlxasr --doctor`。

## 安装与命令

### Homebrew、Python 或依赖安装失败

- 确认网络可访问官方源；安装脚本不再使用第三方 Homebrew 镜像脚本。
- 单独安装系统依赖：`brew install python@3.12 ffmpeg`。
- 依赖版本冲突时，在虚拟环境中重新安装锁定版本：`pip install -r requirements.txt`。
- 不要使用 `sudo` 运行安装脚本；如遇权限问题，先检查 `~/mlx-qwen3-asr` 与 Homebrew 目录的属主。

### `mlxasr: command not found`

安装时若跳过了写入 `~/.zshrc`，快捷命令不会生效。执行 `source ~/.zshrc`，或直接使用：

```bash
~/mlx-qwen3-asr/venv/bin/mlx-qwen3-asr 录音.mp3
```

### 启动 WebUI 提示依赖缺失

启动脚本不会联网安装依赖。请在虚拟环境中执行 `pip install -r requirements.txt`，然后重新运行 `./run-webui.sh`。

## 模型问题

### 提示模型未下载或识别报 `ENGINE_FAILED`

运行 `./download_models.sh`，用选项 4 查看状态。模型就绪的标志是：

```bash
ls ~/.cache/huggingface/hub/models--Qwen--Qwen3-ASR-0.6B/snapshots
```

若国内网络下载失败，设置模型来源后重试：

```bash
export MLXASR_HF_ENDPOINT=https://hf-mirror.com
./download_models.sh
```

### 下载中断或状态显示未完成

脚本会清理不完整的下载目录；重新运行并选择对应模型即可。模型较大（0.6B 约 1.2 GB，1.7B 约 3.4 GB），请保持网络稳定。

## 音频与识别

### 文件无法识别或解码报错

检查文件是否真实为支持的格式，必要时转换为 16 kHz 单声道 WAV：

```bash
file 录音.mp3
ffmpeg -i 录音.mp3 -ac 1 -ar 16000 录音.wav
mlxasr 录音.wav
```

WebUI 会拒绝不在白名单内的扩展名（`INVALID_FILE`）；命令行上游支持的输出格式见 `mlxasr --help`。

### 转写结果为空（`EMPTY_RESULT`）

确认音频中确有人声、音量正常且未损坏；可先用短片段测试，再处理长文件。

### 文件过大（`FILE_TOO_LARGE`）

WebUI 默认上传上限为 500 MB。可切分音频后分别转写，或通过 `MLXASR_MAX_UPLOAD_BYTES` 调整（仅在确认本机资源充足时）。

## WebUI 问题

### 打不开页面或连接被拒

- 服务只监听 `http://127.0.0.1:8000`，请用 `localhost` 或 `127.0.0.1` 访问，不要使用局域网 IP。
- 修改过端口时，请用配置中的实际端口（`config.json` 的 `port` 或 `MLXASR_PORT`）。
- 确认 `./run-webui.sh` 仍在运行。

### 返回 `403 FORBIDDEN_ORIGIN`

说明请求来自非本机来源或外部网页。请直接在浏览器地址栏打开 `http://127.0.0.1:<端口>`；不要从其他网站页面调用本地接口。

### 页面显示模型未下载

点击状态提示后运行 `./download_models.sh` 下载对应模型，刷新页面即可。

## 性能问题

- 优先使用 `Qwen/Qwen3-ASR-0.6B`；需要更高准确率时再切换到 `1.7B`。
- 长音频建议切分后逐段处理，避免单次占用过多内存。
- 关闭其他高占用应用；上游支持的调优参数请以 `mlxasr --help` 为准，不要沿用旧文档中的未验证参数。

## 错误码速查

| 错误码 | 含义 | 建议动作 |
|---|---|---|
| `INVALID_MODEL` | 模型不在白名单 | 使用 0.6B 或 1.7B |
| `INVALID_FILE` | 扩展名不支持 | 转换为支持的格式 |
| `FILE_TOO_LARGE` | 超过上传上限 | 切分文件或调整上限 |
| `ENGINE_TIMEOUT` | 识别超时 | 缩短音频或增大 `MLXASR_TIMEOUT` |
| `ENGINE_FAILED` | 引擎执行失败 | 检查模型与音频，查看日志 |
| `EMPTY_RESULT` | 未获得正文 | 检查音频是否有人声 |
| `FORBIDDEN_ORIGIN` | 非本机/跨站访问 | 用本机浏览器直接访问 |
| `INTERNAL` | 服务内部错误 | 查看日志并反馈错误码 |

## 仍无法解决

在 GitHub 提交 Issue 时请提供：macOS 版本、芯片型号、`pip show mlx-qwen3-asr` 的版本、错误码和日志片段。**不要**附上真实音频或转写内容。

隐私相关的数据处理说明见 [PRIVACY.md](PRIVACY.md)。
