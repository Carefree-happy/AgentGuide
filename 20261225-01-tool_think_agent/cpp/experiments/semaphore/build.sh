
#!/bin/bash

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

mkdir -p "$PROJECT_ROOT/build"

clang++ \
    -std=c++17 \
    -O2 \
    -fPIC \
    -dynamiclib \
    -pthread \
    "$SCRIPT_DIR/semaphore.cpp" \
    -o "$PROJECT_ROOT/build/libsemaphore.dylib"

echo "Semaphore 编译成功"
