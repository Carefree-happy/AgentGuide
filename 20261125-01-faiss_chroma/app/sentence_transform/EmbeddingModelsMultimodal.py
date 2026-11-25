from sentence_transformers import SentenceTransformer
import torch
import numpy as np
import os

# ========== 规避HuggingFace SSL/超时配置 ==========
# 设置HF国内镜像，优先从镜像拉取，减少超时
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
# 关闭不必要SSL校验（仅内网/调试场景，生产谨慎）
os.environ["CURL_CA_BUNDLE"] = ""

# os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
# # 增加下载重试、关掉代理干扰
# os.environ["HF_HUB_DOWNLOAD_TIMEOUT"] = "120"
# os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"

def run():
    # ========== 加载 BAAI/bge-small-zh-v1.5 ==========
    # cache_folder 指定缓存目录，下次直接本地加载不用重下
    model = SentenceTransformer(
        "BAAI/bge-small-zh-v1.5",
        # "google/embeddinggemma-2",
        cache_folder="./hf_cache",
        device="cuda" if torch.cuda.is_available() else "cpu"
    )

    # ========== 样本数据（原英文示例保留，你后续可以换成中文） ==========
    raw_queries = [
        "A green car parked in front of a yellow building",
        "A bee on a pink flower",
    ]
    raw_docs = [
        "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/transformers/tasks/car.jpg",
        "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/bee.jpg",
    ]

    # BGE 重要：query 需要加指定前缀，文档不加
    queries = [f"为这个句子生成表示以用于检索相关文章：{q}" for q in raw_queries]
    documents = raw_docs

    # ========== 向量化 ==========
    # normalize_embeddings=True：BGE推荐开启，向量归一化，余弦相似度等价于点积，加速计算
    query_embeddings = model.encode(queries, normalize_embeddings=True, convert_to_tensor=True)
    document_embeddings = model.encode(documents, normalize_embeddings=True, convert_to_tensor=True)

    print("query shape:", query_embeddings.shape)
    print("doc shape:", document_embeddings.shape)

    # ========== 手动计算余弦相似度（核心：不用model.similarity） ==========
    # 归一化后，cos_sim = q @ d.T
    def cosine_similarity(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
        # a: [N, dim], b: [M, dim]
        return torch.matmul(a, b.T)

    similarities = cosine_similarity(query_embeddings, document_embeddings)
    print("\n余弦相似度矩阵：")
    print(similarities)