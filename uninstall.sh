#!/bin/bash

set -uo pipefail

# 颜色定义
GREEN="\033[0;32m"
YELLOW="\033[1;33m"
RED="\033[0;31m"
NC="\033[0m" # No Color

# 错误处理函数
error_exit() {
    echo -e "${RED}❌ 错误：$1${NC}"
    exit 1
}

# 信息输出函数
echo_info() {
    echo -e "${GREEN}ℹ️  $1${NC}"
}

echo_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

echo_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

# 卸载 MLX-Qwen3-ASR
uninstall_mlx_qwen3_asr() {
    echo ""
    echo "🗑️  MLX-Qwen3-ASR 卸载脚本"
    echo "====================================="
    
    # 确认卸载
    echo_warning "此操作将删除以下内容："
    echo "  1. 工作目录：~/mlx-qwen3-asr"
    echo "  2. .zshrc 中的快捷命令配置"
    echo "  3. 下载的模型文件（可选）"
    echo ""
    read -p "是否继续卸载？(y/N): " confirm
    
    if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
        echo_info "已取消卸载"
        exit 0
    fi
    
    # 删除工作目录
    if [ -d ~/mlx-qwen3-asr ]; then
        echo_info "删除工作目录 ~/mlx-qwen3-asr..."
        rm -rf ~/mlx-qwen3-asr
        if [ $? -eq 0 ]; then
            echo_success "工作目录已删除"
        else
            error_exit "删除工作目录失败"
        fi
    else
        echo_warning "工作目录不存在，跳过"
    fi
    
    # 删除 .zshrc 中的配置
    if [ -f ~/.zshrc ]; then
        echo_info "清理 .zshrc 配置..."
        
        # 仅删除本工具添加的函数块，不触碰用户其他 alias/函数
        sed -i '' '/^mlxasr()/,/^}/d' ~/.zshrc
        
        # 删除注释行
        sed -i '' '/# MLX-Qwen3-ASR 快捷命令/d' ~/.zshrc
        
        echo_success ".zshrc 配置已清理"
    fi
    
    # 询问是否删除模型文件
    echo ""
    read -p "是否删除下载的模型文件？(y/N): " delete_models
    
    if [[ "$delete_models" =~ ^[Yy]$ ]]; then
        # 只删除本工具使用的两个模型，绝不删除整个 Hugging Face 缓存。
        for slug in "Qwen--Qwen3-ASR-0.6B" "Qwen--Qwen3-ASR-1.7B"; do
            local target="$HOME/.cache/huggingface/hub/models--$slug"
            if [ -d "$target" ]; then
                echo_info "删除模型 $slug ..."
                rm -rf "$target"
            fi
        done
        echo_success "本工具模型已删除（其他模型未受影响）"
    else
        echo_info "保留模型文件"
    fi
    
    # 显示完成信息
    echo ""
    echo "====================================="
    echo_success "卸载完成！"
    echo ""
    echo_info "已删除的内容："
    echo "  ✅ 工作目录 ~/mlx-qwen3-asr"
    echo "  ✅ .zshrc 中的快捷命令配置"
    
    if [[ "$delete_models" =~ ^[Yy]$ ]]; then
        echo "  ✅ 下载的模型文件"
    fi
    
    echo ""
    echo_info "请重新加载配置或重新打开终端："
    echo "  source ~/.zshrc"
    echo "====================================="
}

# 执行卸载
uninstall_mlx_qwen3_asr
