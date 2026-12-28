#!/bin/bash

SRC_DIR="experiments"
OUT_DIR="build"
rm -rf "${OUT_DIR}" && mkdir -p "${OUT_DIR}"
# 创建输出目录
mkdir -p "${OUT_DIR}"

# 遍历所有 cpp 文件
for src in "${SRC_DIR}"/*.cpp; do
    # 取文件名（不带路径、不带后缀）
    name=$(basename "${src}" .cpp)
    out="${OUT_DIR}/${name}"

    echo "===== compiling ${src} -> ${out} ====="
    clang++ -std=c++17 -O0 -pthread "${src}" -o "${out}"

    if [ $? -ne 0 ]; then
        echo "❌ compile failed: ${src}"
    fi
done

echo "done"
