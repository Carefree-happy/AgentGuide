#!/bin/bash

TEMPLATE="template.md"
NOT_FOUND=()
OUT_CONTENT=""

# 逐行读取
while IFS= read -r line; do
  # 去掉首尾空白
  file=$(echo "$line" | xargs)
  [[ -z "$file" ]] && continue

  if [[ -f "$file" ]]; then
    # 存在：路径 + 代码块
    OUT_CONTENT+="$file"$'\n'
    OUT_CONTENT+='```python'$'\n'
    OUT_CONTENT+="$(cat "$file")"$'\n'
    OUT_CONTENT+='```'$'\n\n'
  else
    # 找不到的先收集
    NOT_FOUND+=("$file")
  fi
done < "$TEMPLATE"

# 先输出所有找不到的文件
FINAL=""
for f in "${NOT_FOUND[@]}"; do
  FINAL+="$f"$'\n\n'
done
FINAL+="$OUT_CONTENT"

# 覆盖原文件
echo -n "$FINAL" > "$TEMPLATE"

echo "done. 未找到数量：${#NOT_FOUND[@]}"
for f in "${NOT_FOUND[@]}"; do
  echo "  - $f"
done
