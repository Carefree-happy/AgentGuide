#!/usr/bin/env bash
# tree.sh —— 纯 find + awk 目录树（增强：支持项目名模糊匹配）
#
# 用法:
#   ./tree.sh                # 扫描脚本所在目录（原有）
#   ./tree.sh -L 2           # 最多看 2 层
#   ./tree.sh -F             # 目录名后加 "/"
#   ./tree.sh /some/dir      # 指定真实目录
#   ./tree.sh myproj         # 在当前工作目录一级子目录模糊匹配 *myproj*
#   ./tree.sh -L 2 myproj    # 组合：深度限制 + 模糊匹配项目名
#
# 过滤: 隐藏项(.开头，含 .git/.DS_Store)、venv、__pycache__、dist、build
# 说明: 同级排序按字节序（LC_ALL=C，结果稳定可复现）
#       文件名含制表符/换行极端情况不支持

set -uo pipefail
export LC_ALL=C   # 保证排序稳定（字节序）

# ---------- 0. 定位脚本所在目录 ----------
SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd -P) || {
printf 'tree.sh: 无法定位脚本所在目录\n' >&2
exit 1
}

ROOT="$SCRIPT_DIR"
MAXDEPTH=""
SHOW_SLASH=0
FUZZY_KEY=""

usage() {
cat <<EOF
用法: ${0##*/} [-L 深度] [-F] [目录 | 项目关键词]

  -L N      限制递归深度（1 = 只看直接子项）
  -F        目录名后追加 "/"
  目录      真实路径，扫描该目录
  关键词    在当前工作目录一级子目录模糊匹配 *关键词*
EOF
}

# ---------- 1. 预解析：先剥离选项，区分【路径】还是【模糊关键词】 ----------
REST=()
while [ $# -gt 0 ]; do
case $1 in
-L)
[ $# -ge 2 ] || { printf 'tree.sh: -L 需要一个数字参数\n' >&2; exit 2; }
MAXDEPTH=$2; shift 2 ;;
-L*) MAXDEPTH=${1#-L}; shift ;;
-F) SHOW_SLASH=1; shift ;;
-h|--help) usage; exit 0 ;;
-*) printf 'tree.sh: 未知选项 %s\n' "$1" >&2; exit 2 ;;
*) REST+=("$1"); shift ;;
esac
done

# REST 最多只能有一个非选项参数
if [ ${#REST[@]} -gt 1 ]; then
  printf 'tree.sh: 只能传一个目录/关键词\n' >&2
  exit 2
fi

if [ ${#REST[@]} -eq 1 ]; then
  CAND=${REST[0]}
  if [ -d "$CAND" ]; then
    # 是真实目录，沿用老逻辑
    ROOT="$CAND"
  else
    # 不是目录 → 当成模糊关键词，在 $PWD 一级子目录匹配
    FUZZY_KEY="$CAND"
  fi
fi

# ========== 模糊匹配分支 ==========
if [ -n "$FUZZY_KEY" ]; then
  # 只匹配当前工作目录下一级子文件夹
  MATCHES=()
  while IFS= read -r -d '' d; do
    MATCHES+=("$d")
  done < <(find "$PWD" -maxdepth 1 -type d -name "*${FUZZY_KEY}*" -print0)

  cnt=${#MATCHES[@]}
  if [ "$cnt" -eq 0 ]; then
    printf 'tree.sh: 在当前目录下没有找到名称包含 "%s" 的一级子目录\n' "$FUZZY_KEY" >&2
    exit 1
  elif [ "$cnt" -eq 1 ]; then
    ROOT="${MATCHES[0]}"
  else
    printf 'tree.sh: 找到多个匹配 "%s" 的目录，请选择序号：\n' "$FUZZY_KEY" >&2
    for i in "${!MATCHES[@]}"; do
      printf '  [%d] %s\n' "$((i+1))" "${MATCHES[$i]}" >&2
    done
    read -r sel
    if ! [[ "$sel" =~ ^[0-9]+$ ]] || [ "$sel" -lt 1 ] || [ "$sel" -gt "$cnt" ]; then
      printf 'tree.sh: 无效选择\n' >&2
      exit 1
    fi
    ROOT="${MATCHES[$((sel-1))]}"
  fi
fi

# ---------- 校验 ROOT ----------
[ -d "$ROOT" ] || { printf 'tree.sh: 目录不存在: %s\n' "$ROOT" >&2; exit 1; }
ROOT=$(cd -- "$ROOT" && pwd -P) || exit 1

if [ -n "$MAXDEPTH" ]; then
case $MAXDEPTH in
''|*[!0-9]*) printf 'tree.sh: -L 必须是非负整数\n' >&2; exit 2 ;;
esac
[ "$MAXDEPTH" -ge 1 ] || { printf 'tree.sh: -L 必须 >= 1\n' >&2; exit 2; }
fi

# 根目录显示名
ROOTNAME=${ROOT##*/}
[ -n "$ROOTNAME" ] || ROOTNAME='/'

# ---------- 2. 组装 find 表达式 ----------
FIND_BASE=( "$ROOT" -mindepth 1 )
[ -n "$MAXDEPTH" ] && FIND_BASE+=( -maxdepth "$MAXDEPTH" )

PRUNE=( \( -name '.?*' \
-o -name 'venv' \
-o -name '__pycache__' \
-o -name 'dist' \
-o -name 'cache' \
-o -name 'data' \
-o -name 'files' \
-o -name 'ollama_models' \
-o -name 'qdrant_storage' \
-o -name 'storage' \
-o -name 'tests' \
-o -name 'volumes' \
-o -name 'build' \) -prune )

# ---------- 3. find + awk 建树（内核完全复用你原来的，只改外层） ----------
{
find "${FIND_BASE[@]}" "${PRUNE[@]}" -o -type d -print | awk '{ printf "d\t%s\n", $0 }'
find "${FIND_BASE[@]}" "${PRUNE[@]}" -o ! -type d -print | awk '{ printf "f\t%s\n", $0 }'
} | awk -v root="$ROOT" -v showname="$ROOTNAME" -v dslash="$SHOW_SLASH" '
BEGIN {
  FS = "\t"
  prefix = (root == "/") ? "/" : root "/"
  n_dir = 0; n_file = 0
}

{
  type = $1
  path = $2
  if (type == "" || path == "") next
  if (substr(path, 1, length(prefix)) != prefix) next
  rel = substr(path, length(prefix) + 1)
  if (rel == "" || rel == ".") next

  n = split(rel, seg, "/")
  name = seg[n]

  parent = ""
  for (i = 1; i < n; i++) parent = (i == 1) ? seg[1] : parent "/" seg[i]

  if (type == "d") n_dir++; else n_file++
  label[rel] = name
  isdir[rel] = (type == "d")
  kids[parent, ++cnt[parent]] = rel
}

function sort_children(p,    n, i, j, cur) {
  n = cnt[p] + 0
  for (i = 2; i <= n; i++) {
    cur = kids[p, i]
    for (j = i - 1; j >= 1; j--) {
      if (label[kids[p, j]] <= label[cur]) break
      kids[p, j + 1] = kids[p, j]
    }
    kids[p, j + 1] = cur
  }
}

function walk(p, indent,    n, i, key, is_last, child_indent) {
  sort_children(p)
  n = cnt[p] + 0
  for (i = 1; i <= n; i++) {
    key = kids[p, i]
    is_last = (i == n)
    printf "%s%s%s%s\n", indent, (is_last ? "└── " : "├── "), label[key], \
           ((dslash && isdir[key]) ? "/" : "")
    child_indent = indent (is_last ? "    " : "│   ")
    walk(key, child_indent)
  }
}

END {
  print showname
  walk("", "")
  printf "\n%d director%s, %d file%s\n", \
         n_dir, (n_dir == 1 ? "y" : "ies"), n_file, (n_file == 1 ? "" : "s")
}
'
