#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"

tree_content=$(cat <<'EOF'
├── .env
├── requirements.txt
├── main.py                 # 入口：批量导入文档
├── config.py               # 全局配置｜解析器开关、降级策略、chunk参数
├── parsers/
│   ├── __init__.py
│   ├── base_parser.py      # 解析器抽象基类（统一接口，重点！）
│   ├── mineru_parser.py
│   ├── docling_parser.py
│   └── unstructured_parser.py
├── loaders/
│   ├── __init__.py
│   ├── base_loader.py
│   ├── mineru_loader.py
│   ├── docling_loader.py
│   └── unstructured_loader.py
├── chunking/
│   ├── __init__.py
│   ├── strategy.py         # 分块策略工厂：根据文档类型自动选分块器
│   └── filters.py          # 文本清洗、页眉页脚过滤、脏块过滤
├── utils/
│   ├── __init__.py
│   ├── logger.py
│   ├── cache.py            # 解析缓存，避免重复跑GPU解析
│   └── eval_helper.py      # 简单解析质量评测脚本
├── data/
│   ├── raw/                # 原始文件：pdf / md
│   └── parsed/             # 各个parser输出缓存目录
└── vector_store/           # chroma持久化目录（gitignore）
EOF
)

skip_files=("main.py" "requirements.txt")
declare -a path_stack=()

should_skip() {
    local file_name="$1"
    local skipped_file
    for skipped_file in "${skip_files[@]}"; do
        [[ "$file_name" == "$skipped_file" ]] && return 0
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
        target_dir="$SCRIPT_DIR${base_path:+/$base_path}/$dir_name"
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
    if should_skip "$file_name"; then
        printf '⏭️ 跳过保留文件：%s\n' "$file_name"
        continue
    fi

    target_file="$SCRIPT_DIR${base_path:+/$base_path}/$file_name"
    if [[ -e "$target_file" ]]; then
        printf 'ℹ️ 已存在，跳过文件：%s\n' "${target_file#"$SCRIPT_DIR"/}"
    else
        mkdir -p "$(dirname "$target_file")"
        printf '📄 创建空文件：%s\n' "${target_file#"$SCRIPT_DIR"/}"
        : > "$target_file"
    fi
done <<< "$tree_content"

printf '\n✅ 完成！已有文件保持不变，main.py 和 requirements.txt 未修改。\n'
