# 构建阶段：安装依赖
FROM python:3.11-slim AS builder

WORKDIR /app

# 直接pip安装uv，不再拉ghcr镜像
RUN pip install --no-cache-dir uv

# 安装faiss需要的系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖清单，利用docker缓存
COPY pyproject.toml uv.lock ./

# 把依赖安装到虚拟环境（后续拷贝到运行镜像）
RUN uv sync --frozen --no-cache --no-install-project

# 复制源码
COPY ./app ./app

# 把项目本身也安装进venv
RUN uv sync --frozen --no-cache

# 运行阶段：轻量镜像
FROM python:3.11-slim AS runtime

WORKDIR /app

# 安装faiss依赖 + curl（健康检查需要）
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 创建非root用户，安全规范（不使用root跑服务）
RUN groupadd -r appgroup && useradd -r -g appgroup appuser

# 从builder拷贝预装好的虚拟环境
COPY --from=builder --chown=appuser:appgroup /app/.venv .venv
COPY --from=builder --chown=appuser:appgroup /app/app ./app

# 向量持久化目录，后续挂载volume
RUN mkdir -p /app/vector_store && chown -R appuser:appgroup /app

USER appuser

# 环境变量：让python直接使用venv
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000

# 健康检查，compose/k8s都能用
HEALTHCHECK --interval=10s --timeout=5s --retries=3 \
CMD curl -fs http://127.0.0.1:8000/health || exit 1

# 生产启动命令，和你本地 uv run python -m app.main 行为一致
CMD ["python", "-m", "app.main"]
