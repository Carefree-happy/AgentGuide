import time, os
from typing import Literal
from app.util.config.settings import settings
from app.util.client.qdrantClient import init_collection, upsert_chunks_batch
from app.util.utils.commom import file_md5, parse_document_cached, chunk_elements_cached
from app.util.agents.agent import ask_rag

cache_dir = settings.CACHE_DIR
unstructured_url = settings.UNSTRUCTURED_URL

collection_name = settings.COLLECTION_NAME
chunk_version = settings.CHUNK_VERSION
chunk_size = settings.CHUNK_SIZE
embedding_version = settings.EMBEDDING_MODEL_VERSION

question = settings.QUESTION

def run_task():
    """
        知识库构建
    """
    os.makedirs(cache_dir, exist_ok=True)
    total_start = time.time()
    print("📚 qdrant_client初始化\n")
    init_collection(
        settings.COLLECTION_NAME, 
        settings.VECTOR_SIZE
    )
    print("✅ 初始化完成\n")
    file = settings.FILE_PATH
    md5 = file_md5(file)
    print(f"文件 md5: {md5}")

    print("📄 开始解析文档\n")
    elems = parse_document_cached(file, md5, unstructured_url, cache_dir)
    print("✅ 文档解析完成\n")

    print("📦 开始入库\n")
    chunk_list = chunk_elements_cached(elems, md5, chunk_size, cache_dir)
    upsert_chunks_batch(chunk_list, md5, collection_name, chunk_version, embedding_version)
    print("✅ 文档入库完成\n")

    # # normal + Dense          原始问题 → Embedding → Qdrant 6s, {'prompt_tokens': 1508, 'completion_tokens': 417, 'total_tokens': 1925}
    # ans = ask_rag(question, "normal", "dense")

    # # normal + BM25           原始问题 → BM25 → Qdrant None
    # ans = ask_rag(question, "normal", "bm25")

    # # normal + Hybrid         原始问题同时进入两种检索 → RRF 26s, {'prompt_tokens': 1551, 'completion_tokens': 1173, 'total_tokens': 2724}
    ans = ask_rag(question, "normal", "hybrid") 

    # # HyDE + Hybrid           HyDE 文本进入 Dense，原始问题进入 BM25 → RRF 50s {'prompt_tokens': 1507, 'completion_tokens': 597, 'total_tokens': 2104}
    # ans = ask_rag(question, "hyde", "hybrid")

    # # Multi-Query + Hybrid    多个改写问题分别进行混合检索 → 合并结果 35.01s  {'prompt_tokens': 3119, 'completion_tokens': 1256, 'total_tokens': 4375}
    # ans = ask_rag(question, "multi_query", "hybrid") 

    print("\n🤖 回答：")
    print(ans)

    total_end = time.time()
    print(f"\n⏱ 脚本总运行耗时：{total_end - total_start:.2f} s")
    print("🎉 完成任务！")

if __name__ == '__main__':
    run_task()
# uv run python -m app.task