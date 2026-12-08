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

    # ans = ask_rag("文强为什么在考试时分心？", settings.OLLAMA_CHAT_URL, settings.LLM_MODEL)
    # # ans = ask_rag("这份文档的作者获得过诺贝尔奖吗？")
    """
    ### 事实类（核对原文信息，最适合测试）
    1. 文强考试分心主要是哪些原因？
    2. 文强在什么时候容易走神？
    3. 文强分心的时候脑子里在想什么？
    4. 文强分心带来了哪些后果？
    5. 文强之前有没有尝试过改善考试分心？怎么做的？

    ### 细节深挖类
    6. 文强是哪一门考试容易分心？
    7. 有没有外界因素导致文强考试分心？
    8. 文强分心一般出现在考试的哪个阶段（开头 / 中途 / 快交卷）？
    9. 文强自己知不知道为什么会分心？

    ### 反问、总结类
    10. 怎么判断文强考试分心不是单纯的紧张？
    11. 文强考试分心这件事，有什么办法可以改善？
    12. 原文里提到了哪些区分分心和不会做题的线索？

    ### 边界测试（重点！用来测你的 "不知道" 逻辑）
    13. 文强平时喜欢吃什么？
    14. 文强的班主任是谁？
    15. 文强这次考试得了多少分？
    16. 文强家住在哪里？
    """
    # ans = ask_rag("依违反住宿公约第一条，不能带男朋友回家，依的舍友是谁？")
    # question = "安安跟阿宾发生了啥？"
    question = "跟依被阿宾蒙着棉被发生性关系的过程？"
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