from pymilvus import MilvusClient

from app.util.config.settings import settings

def run_pymilvus():

    # 1. 连接 Milvus
    client = MilvusClient(
        uri=settings.MILVUS_CLIENT_URL,
        token=settings.MILVUS_CLIENT_TOKEN
    )

    # client = MilvusClient(
    #     uri="http://localhost:19530",
    #     user="root",
    #     password="Milvus",
    # )

    # 2. 创建 Collection
    collection_name = settings.MILVUS_CLIENT_COLLECTION_NAME

    # if client.has_collection(collection_name):
    #     client.drop_collection(collection_name)

    # client.create_collection(
    #     collection_name=collection_name,
    #     dimension=4
    # )

    # 3. 插入数据
    data = [
        {
            "id": 1,
            "vector": [0.1, 0.2, 0.3, 0.4],
        },
        {
            "id": 2,
            "vector": [0.2, 0.3, 0.4, 0.5],
        },
    ]

    result = client.insert(
        collection_name=collection_name,
        data=data
    )

    print("插入结果:", result)

    # 4. 向量搜索
    results = client.search(
        collection_name=collection_name,
        data=[[0.1, 0.2, 0.3, 0.4]],
        limit=2,
    )

    print("搜索结果:", results)

    # 5. 查看 Collection
    print(client.list_collections())

    client.close()

if __name__ == "__main__":
    run_pymilvus()
# uv run python -m app.main