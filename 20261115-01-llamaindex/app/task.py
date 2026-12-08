import time, os
from app.util.config.settings import settings
from app.util.client.qdrantClient import init_collection, upsert_chunks_batch
from app.util.utils.commom import file_md5, parse_document_cached, chunk_elements_cached
from app.util.agents.agent import ask_rag


def run_task():
    """
        知识库构建
    """
    print("📚 开始构建知识库\n")
    os.makedirs(settings.CACHE_DIR, exist_ok=True)
    total_start = time.time()
    init_collection(settings.COLLECTION_NAME, settings.VECTOR_SIZE)
    print("✅ 初始化完成\n")
    file = settings.FILE_PATH
    md5 = file_md5(file)
    print(f"文件 md5: {md5}")
    print("📄 开始解析文档\n")
    elems = parse_document_cached(file, md5, settings.UNSTRUCTURED_URL, settings.CACHE_DIR)
    print("✅ 文档解析完成\n")
    print("📦 开始入库\n")
    chunk_list = chunk_elements_cached(elems, md5, chunk_size=1600, CACHE_DIR=settings.CACHE_DIR)
    upsert_chunks_batch(chunk_list, md5, settings.COLLECTION_NAME, settings.CHUNK_VERSION, settings.EMBEDDING_MODEL_VERSION)
    print("✅ 文档入库完成\n")
    question = settings.QUESTION
    # ans = ask_rag(
    #     question,
    #     strategy="normal"
    # )

    # ans = ask_rag(
    #     question,
    #     strategy="multi_query"
    # )

    ans = ask_rag(
        question,
        strategy="hyde"
    )

    print("\n🤖 回答：")
    print(ans)

    total_end = time.time()
    print(f"\n⏱ 脚本总运行耗时：{total_end - total_start:.2f} s")
    print("🎉 完成任务！")

if __name__ == '__main__':
    run_task()
# uv run python -m app.task