import hashlib, os, json, time, requests, uuid

def format_points_output(res):
    return [
        {
            **(point.payload or {}),
            "_score": point.score,
            "_id": str(point.id)
        }
        for point in res.points
    ]

def format_milvus_output(res):
    results = []

    for hits in res:
        for hit in hits:
            results.append({
                **hit.entity.to_dict(),
                "_score": hit.score,
                "_id": str(hit.id),
            })

    return results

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

# 
def generate_point_id(file_md5, chunk_version, embedding_model_version, chunk_index):
    """
    根据文件版本、分块版本、Embedding 模型版本和 Chunk 索引生成确定性 UUID。

    args:
        file_md5: 文件的 MD5 值
        chunk_version: 分块版本
        embedding_model_version: 向量化
        chunk_index: Chunk 索引
    return:
        确定性 UUID
    """
    stable_key = (
        f"{file_md5}:"
        f"{chunk_version}:"
        f"{embedding_model_version}:"
        f"{chunk_index}"
    )

    point_id = str(
        uuid.uuid5(uuid.NAMESPACE_URL, stable_key)
    )

    return point_id, stable_key

def parse_document_cached(file_path: str, md5: str, unstructured_url: str, cache_dir: str = "./cache"):
    """"
    解析文档，使用缓存避免重复解析

    args:
        file_path: 文档路径
        md5: 文档的 md5 值，用于缓存命名
        unstructured_url: unstructured API 地址
        cache_dir: 缓存目录
    return:
        解析后的文档数据
    """
    cache_path = os.path.join(cache_dir, f"{md5}.parsed.json")
    cached = load_json(cache_path)
    if cached is not None:
        print("✅ 使用缓存：unstructured 解析结果")
        return cached

    t0 = time.time()
    with open(file_path, "rb") as f:
        resp = requests.post(unstructured_url, files={"files": f})
    resp.raise_for_status()
    data = resp.json()
    save_json(cache_path, data)
    t1 = time.time()
    print(f"⏱ unstructured 解析耗时：{t1 - t0:.2f} s")
    return data

def chunk_elements_cached(elements, md5: str, chunk_size=1600, cache_dir: str = "./cache"):
    """
    将解析后的文档分块，使用缓存避免重复分块
    args:
        elements: 解析后的文档数据
        md5: 文档的 md5 值，用于缓存命名
        chunk_size: 分块大小，默认 1600 字符
        cache_dir: 缓存目录
    return: 分块后的文档数据
    """
    cache_path = os.path.join(cache_dir, f"{md5}.chunks.json")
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

def normalize(item):
    # 已经是扁平结构
    # if "_id" in item or "text" in item:
    #     return item
    # Milvus 嵌套
    if "entity" in item:
        flat = {"_id": item.get("id"), "_score": item.get("distance")}
        flat.update(item["entity"])
        return flat
    # Qdrant ScoredPoint
    if hasattr(item, "payload"):
        flat = {"_id": item.id, "_score": item.score}
        flat.update(item.payload or {})
        return flat
    return item

def inspect_results(strategy, results):
    """
    打印检索结果
    args:
        strategy: 检索策略
        results: 检索结果
    """
    print(f"\n========== {strategy} ==========")
    normalized = []
    for i, raw in enumerate(results, 1):
        item = normalize(raw)
        normalized.append(item)

        print(f"\n--- Result {i} ---")
        print("ID:", item.get("_id"))
        print("Score:", item.get("_score"))
        print("Chunk:", item.get("chunk_index"))
        print("Text:", item.get("text", "")[:10])
    return normalized