# 使用指南

本指南覆盖手动安装、命令行参数、WebUI 配置、模型管理，以及更新与卸载。首次安装推荐直接运行 `./install.sh`，三步流程见 [README](README.md)。

## 1. 手动安装

适合需要自定义虚拟环境位置或镜像源的场景。

```bash
# 系统依赖
brew install python@3.12 ffmpeg

# 获取代码
git clone https://github.com/aaronTang98/MLX-Qwen-ASR-tool.git
cd MLX-Qwen-ASR-tool

# 创建虚拟环境（固定位置，便于脚本查找）
python3.12 -m venv ~/mlx-qwen3-asr/venv
source ~/mlx-qwen3-asr/venv/bin/activate

# 安装锁定版本的依赖；可设置 MLXASR_PIP_INDEX_URL 更换镜像源
pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 复制程序与配置样例
cp -R webui ~/mlx-qwen3-asr/
cp run-webui.sh config.example.json ~/mlx-qwen3-asr/
```

可选：手动添加 `mlxasr` 快捷命令（安装脚本会询问是否自动写入）。

```bash
cat >> ~/.zshrc <<'EOF'

# MLX-Qwen3-ASR 快捷命令
mlxasr() {
    "$HOME/mlx-qwen3-asr/venv/bin/mlx-qwen3-asr" "$@"
}
EOF
source ~/.zshrc
```

最后下载模型：`./download_models.sh`。安装脚本默认已下载 `Qwen/Qwen3-ASR-0.6B`，可与 1.7B 二选一或同时保留。

## 2. 命令行转写

### 常用场景

| 场景 | 命令 |
|---|---|
| 直接输出转写文本 | `mlxasr 录音.mp3` |
| 保存到文件 | `mlxasr 录音.mp3 > 笔记.txt` |
| 带时间戳 | `mlxasr 录音.mp3 --timestamps --stdout-only > 笔记.txt` |
| 更精准的模型 | `mlxasr 录音.mp3 --model Qwen/Qwen3-ASR-1.7B` |
| 指定语言 | `mlxasr 录音.mp3 --language zh` |
| 说话人分割 | `mlxasr 录音.mp3 --diarize --num-speakers 2 --stdout-only` |
| 批量并写入目录 | `mlxasr *.mp3 -o 转写结果/` |
| 只看正文、不写输出文件 | `mlxasr 录音.mp3 --stdout-only` |
| 查看全部参数 | `mlxasr --help` |
| 环境诊断 | `mlxasr --doctor` |
| 查看支持语言 | `mlxasr --list-languages` |

命令行参数由上游引擎 `mlx-qwen3-asr` 提供，本工具锁定其版本（见 `requirements.txt`）。完整列表以 `mlxasr --help` 为准。

### 参数速查

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--model` | 模型名称 | `Qwen/Qwen3-ASR-0.6B` |
| `-o` / `--output-dir` | 输出目录 | 当前目录 |
| `-f` / `--output-format` | 输出格式：`txt`、`srt`、`vtt`、`json`、`all` | `txt` |
| `--timestamps` | 输出时间戳 | 关闭 |
| `--language` | 识别语言 | 自动检测 |
| `--diarize` | 说话人分割（实验性） | 关闭 |
| `--num-speakers` | 说话人数量 | 自动检测 |
| `--stdout-only` | 只向标准输出打印正文，不写输出文件 | 关闭 |
| `--quiet` | 只写文件，不打印正文 | 关闭 |

> 隐私提示：上游命令默认可能同时写输出文件并打印正文。若不希望产生文件，请显式使用 `--stdout-only`。WebUI 已固定使用该方式。

### 支持格式

- 音频：mp3、wav、m4a、flac、aac、ogg、wma
- 视频：mp4、mov、avi、mkv、webm（自动提取音频）

## 3. 浏览器 WebUI

### 启动与使用

```bash
./run-webui.sh
# 浏览器打开 http://127.0.0.1:8000
```

启动脚本不会联网或静默安装依赖；若依赖缺失，会提示在虚拟环境中运行 `pip install -r requirements.txt`。

在页面中：拖拽或选择音频 → 选择模型 → 勾选是否带时间戳 → 等待结果 → 复制或下载文本。

WebUI 只监听本机回环地址，不对外暴露；上传文件与转写结果只存在于内存和受限临时目录，任务结束即删除。

### 配置

在 `run-webui.sh` 所在目录复制配置样例：

```bash
cp config.example.json config.json
```

常用配置项：

| 配置 | 说明 | 默认值 |
|---|---|---|
| `host` | 监听地址，**只能**为回环地址 | `127.0.0.1` |
| `port` | 监听端口 | `8000` |
| `engine.default_model` | 默认模型 | `Qwen/Qwen3-ASR-0.6B` |
| `engine.allowed_models` | 允许的模型白名单 | 0.6B 与 1.7B |
| `engine.timeout_seconds` | 单次识别超时（秒） | `1800` |
| `upload.max_bytes` | 上传大小上限（字节） | `524288000`（500 MB） |
| `upload.allowed_extensions` | 允许的扩展名 | 见「支持格式」 |
| `logging.level` | 日志级别 | `INFO` |
| `logging.dir` | 日志目录 | `~/mlx-qwen3-asr/logs` |
| `hf_endpoint` | 模型来源 | `https://hf-mirror.com` |

配置优先级：**内置默认值 < `config.json` < `MLXASR_*` 环境变量**。可用环境变量：

| 环境变量 | 覆盖项 |
|---|---|
| `MLXASR_HOST` / `MLXASR_PORT` | 监听地址与端口 |
| `MLXASR_HOME` | 虚拟环境与程序目录 |
| `MLXASR_LOG_DIR` / `MLXASR_LOG_LEVEL` | 日志目录与级别 |
| `MLXASR_MAX_UPLOAD_BYTES` | 上传上限 |
| `MLXASR_TIMEOUT` | 识别超时 |
| `MLXASR_HF_ENDPOINT` | 模型来源 |
| `MLXASR_PIP_INDEX_URL` | 安装阶段的 PyPI 镜像 |

出于隐私边界，配置层会拒绝非回环 `host`（如 `0.0.0.0`），启动脚本不会绕过该限制。

## 4. 模型管理

```bash
./download_models.sh
```

脚本会显示当前状态并提供四个选项：仅默认模型、两个模型都下载、仅 1.7B、仅查看状态。它会清理不完整的下载，并通过 `snapshots` 目录判断模型是否就绪。

国内网络可通过 `MLXASR_HF_ENDPOINT` 更换模型来源；该变量只在安装/下载阶段生效，转写时不需要联网。

## 5. 更新与卸载

```bash
# 更新到 requirements.txt 锁定的版本
cd ~/mlx-qwen3-asr && source venv/bin/activate
pip install -r requirements.txt

# 卸载
cd /path/to/MLX-Qwen-ASR-tool
./uninstall.sh
```

卸载会删除工作目录、`.zshrc` 中本工具添加的函数块，并在确认后删除本工具使用的两个模型目录；不会删除你的其他模型或整个 Hugging Face 缓存。

隐私与数据删除说明见 [PRIVACY.md](PRIVACY.md)；遇到问题时见 [故障排查](troubleshooting.md)。
