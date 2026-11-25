from sentence_transformers import CrossEncoder

# 1. Load a multimodal CrossEncoder model
model = CrossEncoder(
        # 多模态 Reranker 和 GPU 加速
        "Qwen/Qwen3-VL-Reranker-2B",
        cache_folder="./hf_cache",
        device="cpu",
        trust_remote_code=False,
    )

def run():
# 2. Rank images by relevance to a text query
    query = "A green car parked in front of a yellow building"
    documents = [
        # Image documents (URL or local file path)
        "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/transformers/tasks/car.jpg",
        "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/bee.jpg",
        # Text document
        "A vintage Volkswagen Beetle painted in bright green sits in a driveway.",
        # Combined text + image document
        {
            "text": "A car in a European city",
            "image": "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/transformers/tasks/car.jpg",
        },
    ]
    # 检查模型是否支持图片
    print("支持的模态:", model.modalities)
    print("支持图片:", model.supports("image"))

    rankings = model.rank(query, documents)
    for rank in rankings:
        print(f"{rank['score']:.4f}\t(document {rank['corpus_id']})")
"""
0.9375  (document 0)
0.5000  (document 3)
-1.2500 (document 2)
-2.4375 (document 1)
"""