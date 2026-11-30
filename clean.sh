#!/usr/bin/env bash
set -euo pipefail

if [ $# -ne 1 ]; then
    echo "用法: $0 <项目模糊名>"
    echo "示例: $0 hello_agents  匹配 20261129-01-hello_agents"
    exit 1
fi

TARGET_KEY="$1"
CANDIDATES=$(find . -maxdepth 1 -type d -name "*${TARGET_KEY}*" | grep -v "^\./\.")
COUNT=$(echo "${CANDIDATES}" | wc -l)

if [ "${COUNT}" -eq 0 ]; then
    echo "❌ 没有找到名字包含【${TARGET_KEY}】的项目目录"
    exit 1
fi

if [ "${COUNT}" -gt 1 ]; then
    echo "⚠️ 匹配到多个目录，请更精确："
    echo "${CANDIDATES}"
    exit 1
fi

PROJ_DIR=$(echo "${CANDIDATES}" | head -n1)
PROJ_DIR=${PROJ_DIR#./}
echo "✅ 找到项目目录: ${PROJ_DIR}"
cd "${PROJ_DIR}"

echo "🧹 开始清理: ${PWD}"
rm -rf dist build *.egg-info
find . -name "__pycache__" -type d -exec rm -rf {} +
find . -name "*.pyc" -delete

# rm -rf .venv

echo "✅ 清理完成"
