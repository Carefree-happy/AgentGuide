#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"

if [ $# -lt 1 ]; then
  echo "👉 用法: $0 <项目模糊名>"
  exit 1
fi

TARGET_KEY="$1"
echo "===== 开始 ====="
echo "输入关键词：$TARGET_KEY"

echo "👉 正在执行 find 命令..."
CANDIDATES=()
while IFS= read -r line || [[ -n "$line" ]]; do
  echo "✅ 读到候选：$line"
  CANDIDATES+=("$line")
done < <(
    find . -maxdepth 1 -type d -name "*${TARGET_KEY}*" |
    grep -v '^\./\.'
)

COUNT="${#CANDIDATES[@]}"
echo "👉 候选总数：$COUNT"

if [ "$COUNT" -eq 0 ]; then
  echo "❌ 0 个匹配，退出"
  exit 1
fi

if [ "$COUNT" -ge 2 ]; then
  echo "⚠️ 多个匹配："
  for item in "${CANDIDATES[@]}"; do
    echo "  - $item"
  done
  echo "退出"
  exit 1
fi

PROJ_DIR="${CANDIDATES[0]}"
echo "🎉 唯一匹配到：$PROJ_DIR"
PROJ_DIR="${PROJ_DIR#./}"
ABS_DIR="$(cd -- "$PROJ_DIR" && pwd)"
echo "绝对路径：$ABS_DIR"
cd -- "$ABS_DIR"
echo "cd 返回码：$?"
echo "脚本内当前目录：$(pwd)"
echo "===== 查找流程结束 ====="

tree_content=$(cat <<'EOF'
├── app/
│   ├── main.py
│   ├── models/
│   │   ├── product.py
│   │   └── order.py
│   ├── schemas/
│   │   ├── product.py
│   │   └── order.py
│   ├── routers/
│   │   ├── products.py
│   │   └── orders.py
│   ├── services/
│   │   └── order_service.py
│   └── dependencies/
│       └── common.py
├── tests/
│   ├── test_products.py
│   ├── test_orders.py
│   ├── test_validation_errors.py
│   └── test_response_validation.py
├── requirements.txt
└── README.md
EOF
)

skip_files=("main.py" "requirements.txt")
declare -a path_stack=()

should_skip() {
    local file_name="$1"
    local target_path="$2"
    local skipped_file
    for skipped_file in "${skip_files[@]}"; do
        if [[ "$file_name" == "$skipped_file" && -e "$target_path" ]]; then
            return 0
        fi
    done
    return 1
}

while IFS= read -r line; do
    [[ -z "$line" ]] && continue

    if [[ "$line" =~ ^((│\ \ \ |[[:space:]]{4})*)(├──|└──)[[:space:]]+(.*)$ ]]; then
        indent="${BASH_REMATCH[1]}"
        entry="${BASH_REMATCH[4]}"
    else
        continue
    fi

    depth=$((${#indent} / 4))

    # Discard stale descendants when moving to a sibling or ancestor.
    for index in "${!path_stack[@]}"; do
        if (( index >= depth )); then
            unset 'path_stack[index]'
        fi
    done

    # Trailing tree comments are annotations, not file contents.
    entry="${entry%%#*}"
    entry="${entry%"${entry##*[![:space:]]}"}"
    entry="${entry#"${entry%%[![:space:]]*}"}"
    [[ -z "$entry" ]] && continue

    base_path=""
    for ((index = 0; index < depth; index++)); do
        [[ -n "${path_stack[$index]:-}" ]] || {
            printf '错误：目录树层级无效：%s\n' "$line" >&2
            exit 1
        }
        base_path="${base_path:+$base_path/}${path_stack[$index]}"
    done

    if [[ "$entry" == */ ]]; then
        dir_name="${entry%/}"
        target_dir="$PWD${base_path:+/$base_path}/$dir_name"
        if [[ -d "$target_dir" ]]; then
            printf 'ℹ️ 已存在，跳过目录：%s\n' "${target_dir#"$SCRIPT_DIR"/}"
        else
            printf '📁 创建目录：%s\n' "${target_dir#"$SCRIPT_DIR"/}"
            mkdir -p "$target_dir"
        fi
        path_stack[$depth]="$dir_name"
        continue
    fi

    file_name="$entry"
    target_file="$PWD${base_path:+/$base_path}/$file_name"

    if should_skip "$file_name" "$target_file"; then
        printf '⏭️ 跳过保留文件：%s\n' "$file_name"
        continue
    fi

    if [[ -e "$target_file" ]]; then
        printf 'ℹ️ 已存在，跳过文件：%s\n' "${target_file#"$SCRIPT_DIR"/}"
    else
        mkdir -p "$(dirname "$target_file")"
        printf '📄 创建空文件：%s\n' "${target_file#"$SCRIPT_DIR"/}"
        : > "$target_file"
    fi
done <<< "$tree_content"

printf '\n✅ 完成！\n'
