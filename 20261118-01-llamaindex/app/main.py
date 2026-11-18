from fastapi import FastAPI

app = FastAPI()

import numpy as np
import torch
import faiss
from sentence_transformers import SentenceTransformer

# 三个句子
sentences = [
    "猫在追老鼠",          # A
    "一只猫咪追赶耗子",    # B
    "今天天气很好"         # C
]

# 加载文本嵌入模型（all-MiniLM-L6-v2，输出384维向量，工业RAG最常用）
model = SentenceTransformer('all-MiniLM-L6-v2')

# 把句子转为向量
print("\n==== 内积检索（归一化向量，越大越相似） ====")
embeddings = model.encode(sentences, normalize_embeddings=False)
print(f"向量shape: {embeddings.shape}")  # (3, 384) 3条句子，每条384维
embeddings = embeddings.astype(np.float32)  # faiss强制float32

# 构建 FlatL2 暴力索引
dim = embeddings.shape[1]
index = faiss.IndexFlatL2(dim)
index.add(embeddings)
print(f"index里面向量数量：{index.ntotal}")

# 拿 A【猫在追老鼠】作为查询向量，召回top3
query = embeddings[0:1]
k = 3
D, I = index.search(query, k)

print("\n==== 用 A 去检索 ====")
for rank, (idx, dist) in enumerate(zip(I[0], D[0])):
    print(f"第{rank+1}近 | 距离={dist:.4f} | 句子：{sentences[idx]}")

# 手动计算A-B、A-C L2距离，直观对比
def l2_dist(v1, v2):
    return np.sqrt(np.sum((v1 - v2) ** 2))

d_ab = l2_dist(embeddings[0], embeddings[1])
d_ac = l2_dist(embeddings[0], embeddings[2])
print(f"\nA <-> B L2距离：{d_ab:.4f}")
print(f"A <-> C L2距离：{d_ac:.4f}")