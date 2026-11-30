#!/usr/bin/env bash
# run.sh — 脚本选择器（bash兼容，不再依赖zsh）
set -uo pipefail

SCRIPT_DIR="./scripts"

# 收集 scripts 下 *.sh
candidates=()
while IFS= read -r f; do
  candidates+=("$f")
done < <(find "$SCRIPT_DIR" -maxdepth 1 -type f -name "*.sh" | sort)

if [ "${#candidates[@]}" -eq 0 ]; then
  echo "❌ $SCRIPT_DIR 下面没有找到任何 .sh 脚本" >&2
  exit 1
fi

echo "📜 可用脚本列表："
i=0
for f in "${candidates[@]}"; do
  display_name="${f#$SCRIPT_DIR/}"
  echo "  [$((i+1))] $display_name"
  i=$((i+1))
done

# 选择脚本
echo -n $'\n' "👉 请输入序号："
read -r sel
if ! [[ "$sel" =~ ^[0-9]+$ ]]; then
  echo "❌ 无效数字" >&2
  exit 1
fi
idx=$((sel - 1))
if [ "$idx" -lt 0 ] || [ "$idx" -ge "${#candidates[@]}" ]; then
  echo "❌ 序号超出范围" >&2
  exit 1
fi
target_script="${candidates[$idx]}"

# 输入参数
echo -n "✏️  输入传给脚本的参数（例如 agents / -L2 agents）："
read -r args

# 拼装最终命令
cmd="$target_script $args"

echo $'\n' "✅ 拼装好命令："
echo "   $cmd"
echo $'\n' "按回车执行，或者 Ctrl+C 退出"
read -r
eval "$cmd"
