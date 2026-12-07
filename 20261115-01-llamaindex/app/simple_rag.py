import time
import json
import hashlib
import os
import requests
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

# ========== 配置 ==========
FILE_PATH="./data/bin.txt"
UNSTRUCTURED_URL = "http://localhost:8000/general/v0/general"
OLLAMA_EMBED_URL = "http://localhost:11434/api/embed"
OLLAMA_CHAT_URL = "http://localhost:11434/api/generate"
QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "rag_docs"
EMBED_MODEL = "bge-m3"
LLM_MODEL = "qwen2.5:7b"
VECTOR_SIZE = 1024
BATCH_SIZE = 16
CACHE_DIR = "./cache"

os.makedirs(CACHE_DIR, exist_ok=True)
client = QdrantClient(url="localhost", grpc_port=6333)
# client = QdrantClient(host=, port=6333)


def file_md5(file_path: str) -> str:
    h = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: str):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def init_collection():
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)
        )


def parse_document_cached(file_path: str, md5: str):
    cache_path = os.path.join(CACHE_DIR, f"{md5}.parsed.json")
    cached = load_json(cache_path)
    if cached is not None:
        print("✅ 使用缓存：unstructured 解析结果")
        return cached

    t0 = time.time()
    with open(file_path, "rb") as f:
        resp = requests.post(UNSTRUCTURED_URL, files={"files": f})
    resp.raise_for_status()
    data = resp.json()
    save_json(cache_path, data)
    t1 = time.time()
    print(f"⏱ unstructured 解析耗时：{t1 - t0:.2f} s")
    return data


def chunk_elements_cached(elements, md5: str, chunk_size=1600):
    cache_path = os.path.join(CACHE_DIR, f"{md5}.chunks.json")
    cached = load_json(cache_path)
    if cached is not None:
        print("✅ 使用缓存：分块结果")
        return cached

    t0 = time.time()
    chunks = []
    buf = ""
    meta = {"source": None, "page": None}
    for el in elements:
        text = el.get("text", "").strip()
        if not text:
            continue
        meta["source"] = el.get("metadata", {}).get("filename")
        meta["page"] = el.get("metadata", {}).get("page_number")
        if len(buf) + len(text) > chunk_size:
            chunks.append({"text": buf, "meta": meta.copy()})
            buf = text
        else:
            buf += "\n" + text
    if buf:
        chunks.append({"text": buf, "meta": meta.copy()})
    save_json(cache_path, chunks)
    t1 = time.time()
    print(f"⏱ 分块耗时：{t1 - t0:.2f} s，一共 {len(chunks)} 个 chunk")
    return chunks


def embed_batch(text_list: list[str]) -> list[list[float]]:
    resp = requests.post(OLLAMA_EMBED_URL, json={
        "model": EMBED_MODEL,
        "input": text_list
    })
    resp.raise_for_status()
    return resp.json()["embeddings"]



import time
import uuid

CHUNK_VERSION = "v1"
EMBEDDING_MODEL_VERSION = "embedding-model-v1"

RETRIEVE_BATCH_SIZE = 256
EMBED_BATCH_SIZE = 64
UPSERT_BATCH_SIZE = 64


def generate_point_id(file_md5, chunk_index):
    """
    根据文件版本、分块版本、Embedding 模型版本和 Chunk 索引
    生成确定性 UUID。
    """
    stable_key = (
        f"{file_md5}:"
        f"{CHUNK_VERSION}:"
        f"{EMBEDDING_MODEL_VERSION}:"
        f"{chunk_index}"
    )

    point_id = str(
        uuid.uuid5(uuid.NAMESPACE_URL, stable_key)
    )

    return point_id, stable_key


def upsert_chunks_batch(chunks, file_md5):
    t0 = time.time()

    if not chunks:
        print("没有需要处理的 Chunk")
        return

    # 1. 生成候选 Point
    candidates = []

    for idx, c in enumerate(chunks):
        point_id, stable_key = generate_point_id(file_md5, idx)

        candidates.append({
            "id": point_id,
            "stable_key": stable_key,
            "chunk_index": idx,
            "chunk": c
        })

    # 2. 分批查询已经存在的 Point
    existing_ids = set()
    all_ids = [item["id"] for item in candidates]

    for i in range(0, len(all_ids), RETRIEVE_BATCH_SIZE):
        batch_ids = all_ids[i:i + RETRIEVE_BATCH_SIZE]

        records = client.retrieve(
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
    for i in range(0, len(need_embed), EMBED_BATCH_SIZE):

        batch_items = need_embed[i:i + EMBED_BATCH_SIZE]

        batch_texts = [
            item["chunk"]["text"]
            for item in batch_items
        ]

        # Embedding
        batch_vecs = embed_batch(batch_texts)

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
        for j in range(0, len(points), UPSERT_BATCH_SIZE):

            batch_points = points[j:j + UPSERT_BATCH_SIZE]

            client.upsert(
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


def search_context(query: str, top_k=5):
    t0 = time.time()
    vec = embed_batch([query])[0]
    res = client.query_points(
        collection_name=COLLECTION_NAME,
        query=vec,
        limit=top_k,
        with_payload=True,
    )
    t1 = time.time()
    print(f"⏱ 提问向量化 + 检索耗时：{t1 - t0:.2f} s")
    print("res 类型:", type(res))
    print("res.points 类型:", type(res.points))
    print("结果数量:", len(res.points))

    for i, point in enumerate(res.points, 1):
        print(f"\n========== 检索结果 {i} ==========")
        print("ID:", point.id)
        print("Score:", point.score)
        print("Source:", point.payload.get("source"))
        print("Page:", point.payload.get("page"))
        print("Text:", point.payload.get("text", "")[:500])

    return [
        point.payload or {}
        for point in res.points
    ]


def ask_rag(question: str):
    context_items = search_context(question)

    context_text = "\n\n".join([
        f"【来源】{c.get('source')} 页{c.get('page')}\n{c['text']}"
        for c in context_items
    ])

    prompt = f"""
你是文档问答助手，只根据下面给的上下文回答。
上下文：
{context_text}

用户问题：{question}
如果上下文没有答案，直接说不知道，不要编造。
"""

    t0 = time.time()

    resp = requests.post(
        OLLAMA_CHAT_URL,
        json={
            "model": LLM_MODEL,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "10m",
            "options": {
                "temperature": 0,
                "num_predict": 256
            }
        },
        timeout=600
    )

    resp.raise_for_status()
    data = resp.json()

    t1 = time.time()

    print("\n========== Ollama 性能报告 ==========")
    print(f"总耗时：{(t1-t0):.2f}s")
    print(f"模型加载：{data['load_duration']/1e9:.2f}s")
    print(f"Prompt 处理：{data['prompt_eval_duration']/1e9:.2f}s")
    print(f"生成耗时：{data['eval_duration']/1e9:.2f}s")
    print(f"输入 Token：{data['prompt_eval_count']}")
    print(f"输出 Token：{data['eval_count']}")

    eval_duration = data["eval_duration"]

    if eval_duration:
        speed = data["eval_count"] / (eval_duration / 1e9)
        print(f"生成速度：{speed:.2f} tokens/s")

    print("====================================\n")

    return data["response"]


if __name__ == "__main__":
    total_start = time.time()
    init_collection()

    file = FILE_PATH
    md5 = file_md5(file)
    print(f"文件 md5: {md5}")

    elems = parse_document_cached(file, md5)
    chunk_list = chunk_elements_cached(elems, md5, chunk_size=1600)
    upsert_chunks_batch(chunk_list, md5)
    print("✅ 文档入库完成\n")

    ans = ask_rag("阿宾和老师做爱在那一章？")
    # ans = ask_rag("这份文档的作者获得过诺贝尔奖吗？")
    print("\n🤖 回答：")
    print(ans)

    total_end = time.time()
    print(f"\n⏱ 脚本总运行耗时：{total_end - total_start:.2f} s")
    print("🎉 完成任务！")

