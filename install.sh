#!/bin/bash

set -uo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
MLXASR_HOME="${MLXASR_HOME:-$HOME/mlx-qwen3-asr}"
PIP_INDEX_URL="${MLXASR_PIP_INDEX_URL:-https://pypi.tuna.tsinghua.edu.cn/simple}"
export HF_ENDPOINT="${MLXASR_HF_ENDPOINT:-${HF_ENDPOINT:-https://hf-mirror.com}}"

GREEN="\033[0;32m"
YELLOW="\033[1;33m"
RED="\033[0;31m"
NC="\033[0m"

error_exit() {
    echo -e "${RED}❌ 错误：$1${NC}" >&2
    exit 1
}

echo_info() {
    echo -e "${GREEN}ℹ️  $1${NC}"
}

echo_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

echo_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

check_system() {
    echo_info "检查系统架构..."
    local arch
    arch=$(uname -m)
    if [[ "$arch" != "arm64" ]]; then
        echo_warning "本工具针对 Apple Silicon 优化，当前架构为 $arch"
    else
        echo_success "已检测到 Apple Silicon（$arch）"
    fi
}

check_macos_version() {
    echo_info "检查 macOS 版本..."
    local version major
    version=$(sw_vers -productVersion)
    major=${version%%.*}
    if [[ "$major" -lt 14 ]]; then
        echo_warning "推荐使用 macOS 14.0+，当前版本 $version"
    else
        echo_success "macOS 版本符合要求：$version"
    fi
}

install_homebrew() {
    if command -v brew >/dev/null 2>&1; then
        echo_success "Homebrew 已安装"
        return
    fi
    echo_info "正在从官方源安装 Homebrew..."
    if ! /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"; then
        error_exit "Homebrew 安装失败，请手动安装后重试（不使用第三方脚本）"
    fi
    eval "$(/opt/homebrew/bin/brew shellenv)"
}

install_dependencies() {
    echo_info "安装 Python 3.12 和 ffmpeg..."
    brew install python@3.12 ffmpeg || error_exit "依赖安装失败"
    echo_success "依赖安装完成"
}

create_workspace() {
    echo_info "创建工作目录：$MLXASR_HOME"
    mkdir -p "$MLXASR_HOME" || error_exit "无法创建工作目录"
    cd "$MLXASR_HOME" || error_exit "无法进入工作目录"
}

create_venv() {
    echo_info "准备虚拟环境..."
    if [ -d venv ]; then
        echo_warning "虚拟环境已存在，将复用（不会删除已有数据）"
    else
        python3.12 -m venv venv || error_exit "虚拟环境创建失败"
    fi
    source venv/bin/activate || error_exit "虚拟环境激活失败"
    echo_success "虚拟环境就绪"
}

install_app() {
    local requirements="$SCRIPT_DIR/requirements.txt"
    [ -f "$requirements" ] || error_exit "缺少 requirements.txt，无法进行可复现安装"

    echo_info "安装固定版本依赖..."
    pip install --upgrade pip -i "$PIP_INDEX_URL" || error_exit "pip 升级失败"
    pip install -r "$requirements" -i "$PIP_INDEX_URL" || error_exit "依赖安装失败"
    echo_info "复制程序文件..."
    mkdir -p "$MLXASR_HOME/webui"
    (cd "$SCRIPT_DIR" && tar cf - webui --exclude='__pycache__' --exclude='*.pyc') |
        (cd "$MLXASR_HOME" && tar xf -) || error_exit "复制 WebUI 失败"
    cp "$requirements" "$MLXASR_HOME/requirements.txt"
    if [ -f "$SCRIPT_DIR/config.example.json" ]; then
        cp "$SCRIPT_DIR/config.example.json" "$MLXASR_HOME/config.example.json"
    fi
    cp "$SCRIPT_DIR/run-webui.sh" "$MLXASR_HOME/run-webui.sh"
}

configure_alias() {
    local answer
    read -p "是否将 mlxasr 快捷命令写入 ~/.zshrc？(y/N): " answer
    if [[ ! "$answer" =~ ^[Yy]$ ]]; then
        echo_info "已跳过；也可以直接调用虚拟环境中的 mlx-qwen3-asr"
        return
    fi
    touch ~/.zshrc
    sed -i '' '/# MLX-Qwen3-ASR 快捷命令/,/^}/d' ~/.zshrc
    cat >> ~/.zshrc <<EOF

# MLX-Qwen3-ASR 快捷命令
mlxasr() {
    "$MLXASR_HOME/venv/bin/mlx-qwen3-asr" "\$@"
}
EOF
    echo_success "快捷命令配置完成（仅新增标记块，未改动其他配置）"
}

model_is_ready() {
    local slug=${1//\//--}
    local snapshots="$HOME/.cache/huggingface/hub/models--$slug/snapshots"
    [ -d "$snapshots" ] && [ -n "$(ls -A "$snapshots" 2>/dev/null)" ]
}

trigger_model_download() {
    local model=$1
    local tmp_audio
    tmp_audio=$(mktemp "${TMPDIR:-/tmp}/mlxasr.XXXXXX.wav") || return 1
    echo "" > "$tmp_audio"
    if "$MLXASR_HOME/venv/bin/python" -m mlx_qwen3_asr --model "$model" "$tmp_audio"; then
        rm -f "$tmp_audio"
        return 0
    fi
    rm -f "$tmp_audio"
    return 1
}

pre_download_default_model() {
    echo ""
    echo_info "预下载默认模型 Qwen/Qwen3-ASR-0.6B（约 1.2GB）..."
    if trigger_model_download "Qwen/Qwen3-ASR-0.6B" && model_is_ready "Qwen/Qwen3-ASR-0.6B"; then
        echo_success "默认模型已就绪"
    else
        echo_warning "默认模型下载未完成，请稍后运行 ./download_models.sh"
    fi
}

ask_download_large_model() {
    local answer
    echo ""
    read -p "是否同时下载 1.7B 模型（约 3.4GB）？(y/N): " answer
    if [[ "$answer" =~ ^[Yy]$ ]]; then
        if trigger_model_download "Qwen/Qwen3-ASR-1.7B" && model_is_ready "Qwen/Qwen3-ASR-1.7B"; then
            echo_success "1.7B 模型已就绪"
        else
            echo_warning "1.7B 模型下载未完成，请稍后运行 ./download_models.sh"
        fi
    else
        echo_info "跳过 1.7B 模型"
    fi
}

show_completion() {
    echo ""
    echo "====================================="
    echo_success "安装完成！"
    echo ""
    echo_info "隐私说明：仅在本次安装/模型下载阶段联网；此后转写全部在本机完成。"
    echo_info "WebUI 只监听 127.0.0.1，音频与转写文本不落盘、不上传、无遥测。"
    echo ""
    echo "  转写：mlxasr 你的音频.mp3"
    echo "  WebUI：./run-webui.sh"
    echo "详细用法请查看 quickStart.md 与 PRIVACY.md"
    echo "====================================="
}

main() {
    echo ""
    echo "🚀 MLX-Qwen3-ASR 单机本地工具 安装脚本"
    echo "====================================="
    echo_info "安装阶段会访问 PyPI/Hugging Face 镜像下载依赖与模型。"
    echo_info "安装完成后默认离线运行，不上传音频或转写结果。"

    check_system
    check_macos_version
    install_homebrew
    install_dependencies
    create_workspace
    create_venv
    install_app
    configure_alias
    pre_download_default_model
    ask_download_large_model
    show_completion
}

main
