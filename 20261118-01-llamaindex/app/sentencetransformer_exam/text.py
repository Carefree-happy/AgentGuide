import os
# 放在第一行！
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["HF_HUB_DISABLE_EXPLICIT_VERIFICATION"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"

import warnings
warnings.filterwarnings("ignore", category=FutureWarning)

from sentence_transformers import SentenceTransformer
import numpy as np

def run_bge_small():
    # 用 **BAAI/bge-small-zh-v1.5** 中文 Embedding 模型，对问题和文档向量化，手动计算余弦相似度做检索，
    # 适配锁定 `torch==2.2.2` 的环境，同时规避 HuggingFace 网络超时、SSL 断连问题
    model = SentenceTransformer("BAAI/bge-small-zh-v1.5")

    query = "Which planet is known as the Red Planet?"
    documents = [
        "Jupiter is the largest planet in our solar system.",
        "Mars gets its reddish color from iron minerals in its soil.",
        "Photosynthesis lets plants turn sunlight into energy.",
    ]

    query_texts = [f"query: {query}"]
    doc_texts = [f"passage: {d}" for d in documents]

    query_embedding = model.encode(query_texts, normalize_embeddings=True)
    document_embeddings = model.encode(doc_texts, normalize_embeddings=True)

    print(query_embedding.shape, document_embeddings.shape)
    scores = np.dot(query_embedding, document_embeddings.T)[0]
    sorted_idx = np.argsort(-scores)
    for idx in sorted_idx:
        print(f"{scores[idx]:.4f}: {documents[idx]}")

