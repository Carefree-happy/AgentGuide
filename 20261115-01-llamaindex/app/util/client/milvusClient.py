from pymilvus import MilvusClient, DataType, Function, FunctionType
from app.util.config.settings import settings

# ========== 1. 客户端单例 ==========
milvus_client = MilvusClient(
    uri=settings.MILVUS_CLIENT_URL,
    token=settings.MILVUS_CLIENT_TOKEN
)
# 跑起来服务器
# docker compose -f docker-compose.yml up -d

# milvus_client = MilvusClient(
#     uri="http://localhost:19530",
#     user="root",
#     password="Milvus",
# )

# ========== 2. 建表 ==========
def init_collection(collection_name, vector_size):
    """初始化 Milvus Collection"""

    # 1. 检查 Collection 是否存在
    if milvus_client.has_collection(collection_name=collection_name):
        print(f"Collection 已存在：{collection_name}")
        return

    # 2. 定义 Schema
    schema = milvus_client.create_schema(
        auto_id=False,
        enable_dynamic_field=False,
    )
    # ========== 字段定义（配置式） ==========
    fields = [
        # (字段名, 数据类型, 参数)
        ("id", DataType.VARCHAR, {
            "is_primary": True,
            "max_length": 128,
        }),
        ("dense", DataType.FLOAT_VECTOR, {
            "dim": vector_size,
        }),
        # 开启 Analyzer，供 BM25 使用
        ("text", DataType.VARCHAR, {
            "max_length": 65535,
            "enable_analyzer": True,
        }),
        ("_key", DataType.VARCHAR, {
            "max_length": 256,
        }),
        ("doc_md5", DataType.VARCHAR, {
            "max_length": 64,
        }),
        ("chunk_index", DataType.INT64, {}),
        ("chunk_version", DataType.VARCHAR, {
            "max_length": 64,
        }),
        ("embedding_model_version", DataType.VARCHAR, {
            "max_length": 128,
        }),
        ("source", DataType.VARCHAR, {
            "max_length": 512,
        }),
        ("page", DataType.VARCHAR, {
            "max_length": 64,
            "nullable": True,
        }),
        # BM25 输出字段
        ("bm25", DataType.SPARSE_FLOAT_VECTOR, {}),
    ]

    for name, dtype, kwargs in fields:
        schema.add_field(
            field_name=name,
            datatype=dtype,
            **kwargs,
        )

    # 3. 定义 BM25 Function
    bm25_function = Function(
        name="text_bm25",
        function_type=FunctionType.BM25,
        input_field_names=["text"],
        output_field_names=["bm25"],
    )

    schema.add_function(bm25_function)

    # 4. 创建索引
    index_params = milvus_client.prepare_index_params()

    index_params.add_index(
        field_name="dense", index_type="HNSW", metric_type="COSINE",
        params={ "M": 16, "efConstruction": 100 },
    )

    index_params.add_index(
        field_name="bm25", index_type="SPARSE_INVERTED_INDEX", metric_type="BM25",
        params={ "inverted_index_algo": "DAAT_MAXSCORE" },
    )

    # 5. 创建 Collection
    milvus_client.create_collection(
        collection_name=collection_name,
        schema=schema,
        index_params=index_params,
    )

    print(f"Collection 创建成功：{collection_name}")

    # 6. 加载 Collection
    milvus_client.load_collection(
        collection_name=collection_name,
    )

    print(f"Collection 加载成功：{collection_name}")
