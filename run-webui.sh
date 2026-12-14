#!/bin/bash

set -euo pipefail

GREEN="\033[0;32m"
RED="\033[0;31m"
NC="\033[0m"

error_exit() {
    echo -e "${RED}❌ 错误：$1${NC}" >&2
    exit 1
}

echo_info() {
    echo -e "${GREEN}ℹ️  $1${NC}"
}

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
MLXASR_HOME="${MLXASR_HOME:-$HOME/mlx-qwen3-asr}"

if [ ! -f "$SCRIPT_DIR/webui/server.py" ]; then
    error_exit "找不到 webui/server.py，请确保项目结构完整"
fi

if [ ! -x "$MLXASR_HOME/venv/bin/python" ]; then
    error_exit "虚拟环境不存在，请先运行 ./install.sh 安装依赖"
fi

PYTHON_CMD="$MLXASR_HOME/venv/bin/python"

# 启动阶段绝不静默安装或访问网络；依赖缺失时给出明确指引。
if ! "$PYTHON_CMD" -c 'import fastapi, uvicorn, multipart' >/dev/null 2>&1; then
    error_exit "WebUI 依赖缺失，请在虚拟环境中执行：pip install -r requirements.txt"
fi

cd "$SCRIPT_DIR"
PORT=$("$PYTHON_CMD" -c 'from webui.config import Settings; print(Settings.load().port)')

echo_info "WebUI 仅在本机回环地址启动：http://127.0.0.1:$PORT"
echo_info "所有音频与转写都在本机处理，不会上传到云端"

exec "$PYTHON_CMD" -m webui.server
