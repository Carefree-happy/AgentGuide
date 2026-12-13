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

def build_knowledge_base():
    """
        知识库构建函数
        该函数负责初始化向量数据库、解析文档并将文档分块后存入知识库
    """
    # 创建缓存目录，如果目录已存在则不会报错
    os.makedirs(cache_dir, exist_ok=True)
    print("📚 qdrant_client初始化\n")  # 打印初始化提示信息
    # 初始化集合，设置集合名称和向量维度
    init_collection(
        settings.COLLECTION_NAME,   # 从设置中获取集合名称
        settings.VECTOR_SIZE      # 从设置中获取向量维度
    )
    print("✅ 初始化完成\n")  # 打印初始化完成提示

    # 获取文件路径和计算文件的MD5值
    file = settings.FILE_PATH  # 从设置中获取文件路径
    md5 = file_md5(file)       # 计算文件的MD5值
    print(f"文件 md5: {md5}")   # 打印文件的MD5值

    print("📄 开始解析文档\n")  # 打印文档解析开始提示

    # 使用缓存解析文档，避免重复解析
    elems = parse_document_cached(file, md5, unstructured_url, cache_dir)  # 解析文档并缓存结果
    print("✅ 文档解析完成\n")  # 打印文档解析完成提示

    print("📦 开始入库\n")  # 打印入库开始提示

    # 使用缓存对文档元素进行分块处理
    chunk_list = chunk_elements_cached(elems, md5, chunk_size, cache_dir)  # 分块处理并缓存结果

    # 批量将文档块插入到向量数据库中
    upsert_chunks_batch(chunk_list, md5, collection_name, chunk_version, embedding_version)  # 批量插入文档块
    print("✅ 文档入库完成\n")  # 打印入库完成提示

def run_task():
    total_start = time.time()
    # HyDE + BM25 暂不支持，因为 HyDE 文档更适合 Dense 检索。
    # multi_query 更适合 dense 检索，因为 BM25 检索结果可能不包含答案，所以需要多轮检索。

    # 1 # normal + Dense          原始问题 → Embedding → Qdrant 6s, {'prompt_tokens': 1508, 'completion_tokens': 417, 'total_tokens': 1925}
    # ans = ask_rag(question, "normal", "dense")

    # 4 # normal + BM25           原始问题 → BM25 → Qdrant None
    # ans = ask_rag(question, "normal", "bm25")

    # 2 # normal + Hybrid         原始问题同时进入两种检索 → RRF 26s, {'prompt_tokens': 1551, 'completion_tokens': 1173, 'total_tokens': 2724}
    # ans = ask_rag(question, "normal", "hybrid") 

    # 5 # hyde + dense
    # ans = ask_rag(question, "hyde", "dense")

    # 6 # HyDE + Hybrid           HyDE 文本进入 Dense，原始问题进入 BM25 → RRF 50s {'prompt_tokens': 1507, 'completion_tokens': 597, 'total_tokens': 2104}
    ans = ask_rag(question, "hyde", "hybrid")

    # 3 # Multi-Query + Hybrid    多个改写问题分别进行混合检索 → 合并结果 35.01s  {'prompt_tokens': 3119, 'completion_tokens': 1256, 'total_tokens': 4375}
    # ans = ask_rag(question, "multi_query", "hybrid") 

    print("\n🤖 回答：")
    print(ans)

    total_end = time.time()
    print(f"\n⏱ 脚本总运行耗时：{total_end - total_start:.2f} s")
    print("🎉 完成任务！")

if __name__ == '__main__':
    run_task()
# uv run python -m app.task