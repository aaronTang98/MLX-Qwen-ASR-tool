#!/bin/bash

set -uo pipefail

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

MLXASR_HOME="${MLXASR_HOME:-$HOME/mlx-qwen3-asr}"
export HF_ENDPOINT="${MLXASR_HF_ENDPOINT:-${HF_ENDPOINT:-https://hf-mirror.com}}"

check_venv() {
    if [ ! -x "$MLXASR_HOME/venv/bin/python" ]; then
        error_exit "虚拟环境不存在，请先运行 ./install.sh 安装"
    fi
}

model_dir_for() {
    local slug=${1//\//--}
    echo "$HOME/.cache/huggingface/hub/models--$slug"
}

model_is_ready() {
    local snapshots
    snapshots="$(model_dir_for "$1")/snapshots"
    [ -d "$snapshots" ] && [ -n "$(ls -A "$snapshots" 2>/dev/null)" ]
}

download_model() {
    local model_name=$1
    local model_size=$2
    local tmp_audio

    echo_info "开始下载 $model_name ($model_size)..."
    tmp_audio=$(mktemp "${TMPDIR:-/tmp}/mlxasr.XXXXXX.wav") || error_exit "无法创建临时文件"
    trap 'rm -f "$tmp_audio"' RETURN

    echo "" > "$tmp_audio"
    if ! "$MLXASR_HOME/venv/bin/python" -m mlx_qwen3_asr --model "$model_name" "$tmp_audio"; then
        echo_warning "$model_name 下载失败，请检查网络或 HF_ENDPOINT 设置"
        return 1
    fi

    if model_is_ready "$model_name"; then
        echo_success "$model_name 下载完成！"
        return 0
    fi
    echo_warning "$model_name 下载可能不完整"
    return 1
}

cleanup_incomplete() {
    local cache_dir="$HOME/.cache/huggingface/hub"
    echo_info "检查不完整的模型下载..."
    for slug in "Qwen--Qwen3-ASR-0.6B" "Qwen--Qwen3-ASR-1.7B"; do
        local dir="$cache_dir/models--$slug"
        if [ -d "$dir" ] && [ ! -d "$dir/snapshots" ]; then
            echo_warning "发现不完整的 $slug，正在清理..."
            rm -rf "$dir"
        fi
    done
}

show_download_status() {
    echo ""
    echo_info "当前下载状态："
    for model in "Qwen/Qwen3-ASR-0.6B" "Qwen/Qwen3-ASR-1.7B"; do
        if model_is_ready "$model"; then
            echo "  ✅ $model 已下载（$(du -sh "$(model_dir_for "$model")" | cut -f1)）"
        else
            echo "  ❌ $model 未下载"
        fi
    done
    echo ""
}

main() {
    echo ""
    echo "🚀 MLX-Qwen3-ASR 模型下载脚本"
    echo "====================================="
    echo_info "模型来源：$HF_ENDPOINT（仅安装/下载阶段联网）"

    check_venv
    cleanup_incomplete
    show_download_status

    echo "请选择下载选项："
    echo "  1. 只下载默认模型（Qwen/Qwen3-ASR-0.6B，约 1.2GB）"
    echo "  2. 下载默认模型 + 1.7B 模型（约 4.6GB）"
    echo "  3. 只下载 1.7B 模型（约 3.4GB）"
    echo "  4. 只显示当前状态，不下载"
    echo ""
    read -p "请输入选项 (1/2/3/4): " choice

    case $choice in
        1) download_model "Qwen/Qwen3-ASR-0.6B" "1.2GB" ;;
        2)
            download_model "Qwen/Qwen3-ASR-0.6B" "1.2GB"
            download_model "Qwen/Qwen3-ASR-1.7B" "3.4GB"
            ;;
        3) download_model "Qwen/Qwen3-ASR-1.7B" "3.4GB" ;;
        4) echo_info "已退出，不进行下载" ;;
        *) error_exit "无效选项，请重新运行脚本" ;;
    esac

    show_download_status
    echo_success "操作完成！"
}

main
