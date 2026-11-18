# 项目简介

学习AgentGuide

# 项目脚手架
project
├── app/
│   ├── __init__.py
│   └── main.py
├── tests/
│   ├── conftest.py        ← 共享 fixture（TestClient）
│   └── test_main.py       ← 示例测试
├── pyproject.toml         ← 新增 dev 依赖组 + pytest 配置
└── .gitignore

第一版

`uv sync` 默认会安装 dev 组；上线时可用 `uv sync --no-dev` 去掉测试依赖

`uv run uvicorn app.main:app --reload               # 跑主程序`
`uv run pytest                                      # 跑全部`
`uv run pytest tests/test_main.py::test_read_root   # 只跑一个`
`uv run pytest --cov=app --cov-report=term-missing  # 带覆盖率`

第二版

`uv run fastapi dev`

[agent-demo 项目地址](https://agent-demo.fastapicloud.dev/)

单独运行 python 程序

`uv run python app/main.py`

# 项目简介

## LangChain 当前 API 中跑通模型/消息调用与 create_agent，理解工具、状态和 middleware

[免费的LLM API](https://openapi.felo.ai/zh-CN/free-llm-api)
[free-llm-api-resources 指南](https://my.oschina.net/u/9487999/blog/19721096)


[LangChain Quickstart](https://docs.langchain.com/oss/python/langchain/quickstart)
[Google AI Studio example](https://aistudio.google.com/docs/get-started)
[Google AI Studio api keys](https://aistudio.google.com/api-keys)

## agent Key
[七牛云 KEY](https://portal.qiniu.com/)

# 问题一：返回的信息会出现卡断

# 问题二：指数退避，随机抖动
- 指数退避让请求间隔越来越长
- 随机抖动可以避免大量客户端在同一时间发生错误后，又在同一时间重新请求服务器，造成第二次流量拥堵。
- 指数退避解决的是请求频率问题，随机抖动解决的是请求同步问题

agent 如何解决 fetch 尝试因 SSL 证书验证失败而未能获取文本
- `https://www.gutenberg.org/files/64317/64317-0.txt`：老路径，经常 SSL EOF、断连
- `https://www.gutenberg.org/cache/epub/64317/pg64317.txt`：缓存镜像，稳定性强很多

===== GATSBY TEXT STATS (正文，剔除Gutenberg版权头尾) =====
1:33 总行数： 6408
1:34 总字符(含换行空格)： 270822
1:35 总字符(不含空白)： 220109
1:36 单词总数： 49979
1:37 Gatsby 出现次数： 264
1:38 Daisy 出现次数： 186
1:39 第一行包含 Daisy： Buchanans. Daisy was my second cousin once removed, and I’d known Tom

## 生成目录树

`chmod +x tree.sh && ./tree.sh`

#  LlamaIndex Loaders

- **Unstructured**：通用多格式，自带元素分区（标题 / 段落 / 表格），有官方 API，适合快速原型、异构文档
- **MinerU（OpenDataLab）**：中文、论文、公式、跨页表格、扫描 PDF 最强，输出干净 Markdown，国内 RAG 圈首选
- **Docling（IBM）**：MIT 协议、本地部署友好、结构化文档树，和 LlamaIndex 原生集成很好，适合私有化、海外文档

## Embedding Key
[bigmodel](https://bigmodel.cn/apikey/platform)

# RAG Capabilities：检索增强生成（retrieval-augmented generation）

A Document is a generic container around any data source - for instance, a PDF, an API output

A Node represents a "chunk" of a source Document, whether that is a text chunk, an image

1. Document = 单个源文件；Node = 文件切出来的小段（RAG 最小单元）
2. Embedding 只跑在 Node 上，产出向量，用于相似度检索
3. `from_documents` = 推倒重来（全量）；`insert/delete/update` = 增量
4. 增量的核心：维护一张【文件路径 - 指纹 - doc_id】对照表，对比磁盘状态，只处理变动文件
5. 文档量大、频繁进出，一定要用这套增量逻辑；文档少随便全量重建

# index = VectorStoreIndex.from_documents(documents)
# 🔥🔥🔥 就在这一行内部：
# 1. from_documents 把 documents 切分成 Node(chunk)
# 2. 遍历每一个Node文本，调用 Settings.embed_model.get_text_embedding()
# 3. 你的 embed_model 是 ZhipuAIEmbedding，于是一条一条POST请求发给智谱embedding接口

文档chunk文本
    ↓
1.  发给智谱embed
    ↓
2.  得到node向量
    ↓
3.  保存到本地json

用户问题
    ↓
1. Embedding（智谱/BGE）→ 问题向量（ 单编码器 ）
    ↓
2. 向量检索（本地余弦比对）→ 取出相似度最高的 10～20 条候选chunk（这一步叫召回，recall）
    ↓
3. ✅ Reranker：输入【问题 + 单个chunk文本】，输出一个0~1的相关性分数 （ 交叉编码器 ）
    注意：Reranker模型**同时看问题原文和chunk原文**，不是向量比对！它是交叉编码器 Cross-Encoder
    ↓
4. 按Reranker给的分数重新排序，丢掉低分的，只取前 2～4 条交给LLM
    ↓
5. 把这几条最好的chunk + 问题拼成prompt，发给Chat LLM生成答案

[z-library](https://z-library.sk/)

[ebook-treasure-chest]https://github.com/jbiaojerry/ebook-treasure-chest/blob/main/README.md

# 设想一：企业私有知识库 RAG 数据接入流水线

- Enterprise private knowledge base RAG ingestion pipeline：

`原始文件(PDF/MD) → 【可选：MinerU / Docling / Unstructured Transform】解析 → 结构化Markdown/JSON → 自定义LlamaIndex Loader（读取解析结果） → 清洗 + 元数据注入（页码、块位置、标题层级、表格标记） → 结构感知分块（不是一刀切SentenceSplitter） → Node → Embedding → 向量库`

enterprise_rag_ingest