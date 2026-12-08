import time, re

from app.util.utils.commom import generate_point_id

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

from app.util.client.embedClient import embedding_batch
from app.util.config.settings import settings

qdrant_client = QdrantClient(url="localhost", grpc_port=6333)

def init_collection(COLLECTION_NAME, VECTOR_SIZE):
    if not qdrant_client.collection_exists(COLLECTION_NAME):
        qdrant_client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)
        )

def upsert_chunks_batch(
        chunks, 
        file_md5, 
        COLLECTION_NAME, 
        CHUNK_VERSION, 
        EMBEDDING_MODEL_VERSION
    ):
    t0 = time.time()

    if not chunks:
        print("没有需要处理的 Chunk")
        return

    # 1. 生成候选 Point
    candidates = []

    for idx, c in enumerate(chunks):
        point_id, stable_key = generate_point_id(file_md5, CHUNK_VERSION, EMBEDDING_MODEL_VERSION, idx)

        candidates.append({
            "id": point_id,
            "stable_key": stable_key,
            "chunk_index": idx,
            "chunk": c
        })

    # 2. 分批查询已经存在的 Point
    existing_ids = set()
    all_ids = [item["id"] for item in candidates]

    for i in range(0, len(all_ids), settings.RETRIEVE_BATCH_SIZE):
        batch_ids = all_ids[i:i + settings.RETRIEVE_BATCH_SIZE]

        records = qdrant_client.retrieve(
            collection_name=COLLECTION_NAME,
            ids=batch_ids,
            with_payload=False,
            with_vectors=False
        )

        existing_ids.update(str(rec.id) for rec in records)

    # 3. 过滤已经存在的 Chunk
    need_embed = [
        item for item in candidates
        if item["id"] not in existing_ids
    ]

    if not need_embed:
        print("所有 Chunk 已存在，跳过 Embedding 和 Upsert")
        print(f"入库检查耗时：{time.time() - t0:.2f}s")
        return

    print(
        f"总 Chunk：{len(chunks)}，"
        f"已存在：{len(existing_ids)}，"
        f"待处理：{len(need_embed)}"
    )

    # 4. 分批 Embedding + 分批 Upsert
    for i in range(0, len(need_embed), settings.EMBED_BATCH_SIZE):

        batch_items = need_embed[i:i + settings.EMBED_BATCH_SIZE]

        batch_texts = [
            item["chunk"]["text"]
            for item in batch_items
        ]

        # Embedding
        batch_vecs = embedding_batch(batch_texts)

        # 数量校验
        if len(batch_vecs) != len(batch_items):
            raise ValueError(
                f"Embedding 数量异常："
                f"期望 {len(batch_items)}，"
                f"实际 {len(batch_vecs)}"
            )

        # 5. 构造 Point
        points = []

        for item, vec in zip(batch_items, batch_vecs):
            c = item["chunk"]

            payload = {
                **c["meta"],
                "_key": item["stable_key"],
                "doc_md5": file_md5,
                "chunk_index": item["chunk_index"],
                "chunk_version": CHUNK_VERSION,
                "embedding_model_version": EMBEDDING_MODEL_VERSION,
                "text": c["text"]
            }

            points.append(
                PointStruct(
                    id=item["id"],
                    vector=vec,
                    payload=payload
                )
            )

        # 6. 分批 Upsert
        for j in range(0, len(points), settings.UPSERT_BATCH_SIZE):

            batch_points = points[j:j + settings.UPSERT_BATCH_SIZE]

            qdrant_client.upsert(
                collection_name=COLLECTION_NAME,
                points=batch_points,
                wait=True
            )

            print(
                f"已写入："
                f"{min(i + j + len(batch_points), len(need_embed))}"
                f"/{len(need_embed)}"
            )

    print(
        f"批量处理完成，耗时：{time.time() - t0:.2f}s"
    )


# search_context
def split_sentences(text: str) -> list[str]:
    """按中英文标点切分句子。"""
    return [
        s.strip()
        for s in re.split(r"(?<=[。！？.!?；;])\s*", text)
        if s.strip()
    ]

# 
def normalize_sentence(text: str) -> str:
    """规范化句子，用于识别重复内容。"""
    return re.sub(r"\s+", "", text).strip()

def compress_context(results: list[dict]) -> str:
    """
    对 Top K 检索结果进行安全压缩：
    1. 保留所有不重复的句子
    2. 删除跨 Chunk 的完全重复句子
    3. 保留 Source 和 Page 信息
    """
    seen = set()
    context_parts = []

    for i, item in enumerate(results, 1):
        text = item.get("text", "")
        if not text:
            continue

        unique_sentences = []

        for sentence in split_sentences(text):
            key = normalize_sentence(sentence)

            if not key or key in seen:
                continue

            seen.add(key)
            unique_sentences.append(sentence)

        if unique_sentences:
            source = item.get("source", "unknown")
            page = item.get("page", "unknown")

            context_parts.append(
                f"[资料{i} | 来源:{source} | 页码:{page}]\n"
                + "".join(unique_sentences)
            )

    return "\n\n".join(context_parts)

# def search_context(query: str, COLLECTION_NAME, top_k=3):
#     """
#     检索上下文，并返回最相近的结果。
#     """
#     t0 = time.time()
#     vec = embedding_batch([query])[0]
#     res = qdrant_client.query_points(
#         collection_name=COLLECTION_NAME,
#         query=vec,
#         limit=top_k,
#         with_payload=True,
#     )
#     t1 = time.time()
#     print(f"⏱ 提问向量化 + 检索耗时：{t1 - t0:.2f} s")
#     print("res 类型:", type(res))
#     print("res.points 类型:", type(res.points))
#     print("结果数量:", len(res.points))

#     for i, point in enumerate(res.points, 1):
#         print(f"\n========== 检索结果 {i} ==========")
#         print("ID:", point.id)
#         print("Score:", point.score)
#         print("Source:", point.payload.get("source"))
#         print("Page:", point.payload.get("page"))
#         print("Text:", point.payload.get("text", "")[:500])

#     return [
#         point.payload or {}
#         for point in res.points
#     ]

def search_by_vector(
    vector,
    COLLECTION_NAME,
    top_k=3
):
    res = qdrant_client.query_points(
        collection_name=COLLECTION_NAME,
        query=vector,
        limit=top_k,
        with_payload=True,
    )

    return [
        {
            **(point.payload or {}),
            "_score": point.score,
            "_id": str(point.id)
        }
        for point in res.points
    ]
