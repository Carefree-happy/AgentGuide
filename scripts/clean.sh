#!/usr/bin/env bash
set -euo pipefail

# 初始化标记
DELETE_VENV=true

if [ $# -lt 1 ]; then
    echo "用法: $0 <项目模糊名> [--venv]"
    echo "示例:"
    echo "  $0 hello_agents          # 只清缓存、dist，保留 .venv"
    echo "  $0 faiss_chroma --venv   # 清理 + 删除 .venv"
    exit 1
fi

TARGET_KEY="$1"

for arg in "$@"; do
  if [[ $arg == "--venv" ]]; then
    DELETE_VENV=false
    break
  fi
done

CANDIDATES=$(find . -maxdepth 1 -type d -name "*${TARGET_KEY}*" | grep -v "^\./\.")
COUNT=$(echo "${CANDIDATES}" | wc -l)

if [ "${COUNT}" -eq 0 ]; then
    echo "❌ 没有找到名字包含【${TARGET_KEY}】的项目目录"
    exit 1
fi

if [ "${COUNT}" -gt 1 ]; then
    echo "⚠️ 匹配到多个目录，请换更精确关键词："
    echo "${CANDIDATES}"
    exit 1
fi

PROJ_DIR=$(echo "${CANDIDATES}" | head -n1)
PROJ_DIR=${PROJ_DIR#./}
echo "✅ 目标项目目录: ${PROJ_DIR}"
cd "${PROJ_DIR}"

echo "🧹 开始清理 ${PWD}"
# 清除根目录
rm -rf dist build *.egg-info
# 清除子目录
find . -name "*.egg-info" -type d -exec rm -rf {} +
find . \( -name "__pycache__" -o -name ".pytest_cache" -o -name ".coverage" -o -name ".mypy_cache" \) -exec rm -rf {} +
find . -name "*.pyc" -delete

if [ "${DELETE_VENV}" = true ]; then
    echo "🔥 一并删除 .venv"
    rm -rf .venv
fi

echo "✅ 清理完毕"
if [ "${DELETE_VENV}" = true ]; then
    echo "👉 下次运行需要先：uv sync"
fi
echo "👉 然后：uv run python -m app.main"
echo "👉 若终端仍在虚拟环境，执行：deactivate"