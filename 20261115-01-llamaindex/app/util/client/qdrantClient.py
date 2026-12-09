import time, re, httpx

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, SparseVectorParams, Modifier, Document
from qdrant_client.http.exceptions import UnexpectedResponse

from app.util.client.embedClient import embedding_batch
from app.util.config.settings import settings
from app.util.utils.commom import generate_point_id

qdrant_client = QdrantClient(url="localhost", grpc_port=6333)

def is_qdrant_running(client: QdrantClient) -> bool:
    try:
        client.get_collections()
        return True
    except (UnexpectedResponse, httpx.HTTPError, ConnectionError, TimeoutError):
        return False

def init_collection(collection_name, vector_size):
    if not is_qdrant_running(qdrant_client):
        raise RuntimeError("Qdrant 服务未启动或无法连接")
    if not qdrant_client.collection_exists(collection_name):
        qdrant_client.create_collection(
            collection_name,
            # vectors_config=VectorParams(size, distance=Distance.COSINE)
            vectors_config={
                "dense": VectorParams(
                    size=vector_size,
                    distance=Distance.COSINE
                )
            },
            sparse_vectors_config={
                "bm25": SparseVectorParams(
                    modifier=Modifier.IDF
                )
            }
        )

def upsert_chunks_batch(
        chunks, 
        file_md5, 
        collection_name, 
        chunk_version, 
        embedding_model_version
    ):
    t0 = time.time()

    if not chunks:
        print("没有需要处理的 Chunk")
        return

    # 1. 生成候选 Point
    candidates = []

    for idx, c in enumerate(chunks):
        point_id, stable_key = generate_point_id(file_md5, chunk_version, embedding_model_version, idx)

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
            collection_name=collection_name,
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
                "chunk_version": chunk_version,
                "embedding_model_version": embedding_model_version,
                "text": c["text"]
            }

            points.append(
                PointStruct(
                    id=item["id"],
                    vector={
                        "dense": vec,
                        "bm25": Document(
                            text=c["text"],
                            model="Qdrant/bm25"
                        )
                    },
                    payload=payload
                )
            )

        # 6. 分批 Upsert
        for j in range(0, len(points), settings.UPSERT_BATCH_SIZE):

            batch_points = points[j:j + settings.UPSERT_BATCH_SIZE]

            qdrant_client.upsert(
                collection_name=collection_name,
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

