import asyncio
import os
import pypdf
from app.llm import embedding
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter

from typing import List
from langchain_core.runnables import chain

os.environ["LANGSMITH_TRACING"] = "false"

# 创建文档
documents = [
    Document(
        page_content="Dogs are great companions, known for their loyalty and friendliness.",
        metadata={"source": "mammal-pets-doc"},
    ),
    Document(
        page_content="Cats are independent pets that often enjoy their own space.",
        metadata={"source": "mammal-pets-doc"},
    ),
]

# 生成文档 embedding
vector_1 = embedding.get_general_text_embedding(documents[0].page_content)
vector_2 = embedding.get_general_text_embedding(documents[1].page_content)

# 向量存储
vector_store = InMemoryVectorStore(embedding)

assert len(vector_1) == len(vector_2)
print(f"Generated vectors of length {len(vector_1)}\n")
print(vector_1[:10])

# 加载 PDF
def load_pdf_pages(file_path: str) -> list[Document]:
    reader = pypdf.PdfReader(file_path)
    return [
        Document(
            page_content=page.extract_text() or "",
            metadata={"source": file_path, "page": i},
        )
        for i, page in enumerate(reader.pages)
    ]

file_path = "example_data/nke-10k-2023.pdf"

docs = load_pdf_pages(file_path)
print(f"pdf总页数: {len(docs)}")

# 数据切块
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    add_start_index=True
)

all_splits = text_splitter.split_documents(docs)
print(f"切分后chunk数量: {len(all_splits)}")

# 索引数据块
ids = vector_store.add_documents(documents=all_splits)
print(f"入库成功，共{len(ids)}条")

# 字符串搜索
# async def query():
#     # 同步
#     results = vector_store.similarity_search("How many distribution centers does Nike have in the US?")
#     print("===== similar search =====")
#     print(results[0])

#     # 异步带分数
#     results_with_score = await vector_store.asimilarity_search_with_score("What was Nike's revenue in 2023?")
#     doc, score = results_with_score[0]
#     print("\n===== similar search with score =====")
#     print(f"Score: {score}\n")
#     print(doc)

# 返回分数
# async def query():
#     results = vector_store.similarity_search_with_score("What was Nike's revenue in 2023?")
#     doc, score = results[0]
#     print(f"Score: {score}\n")
#     print(doc)

# 按向量搜索，得到问题嵌入向量，然后在向量库里面查询相似结果
# async def query():
#     embeddings = embedding.embed_query("How were Nike's margins impacted in 2023?")
#     results = vector_store.similarity_search_by_vector(embeddings)
#     print(results[0])


@chain
def retriever(query: str) -> List[Document]:
    return vector_store.similarity_search(query, k=1)

# batch 批量查询两个问题
batch_queries = [
    "How many distribution centers does Nike have in the US?",
    "When was Nike incorporated?",
]

batch_result = retriever.batch(batch_queries)

# 打印批量结果
async def query():
    for q, docs in zip(batch_queries, batch_result):
        print(f"\n==== Query: {q} ====")
        for d in docs:
            print(f"page:{d.metadata['page']}, start_index:{d.metadata.get('start_index')}")
            print(d.page_content[:300] + "...")

# 通过相似性和最大边际相关性 （以平衡相似性和多样性）
if __name__ == "__main__":
    asyncio.run(query())
