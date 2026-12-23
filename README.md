# 行为准则
方向
1. 奥卡姆剃刀：如无必要，勿增实体
2. 第一性原理：回到不可推翻的基础事实推导，不盲从经验、惯例
3. 反脆弱原则：优先选择在波动、出错里反而获益的方案
执行
4. 帕累托法则（80/20）
5. 最小可行（MVP）：先跑通最小闭环，再迭代
6. 止损原则（沉没成本谬误）
7. 两分钟法则：两分钟内能做完的事，立刻做
风险
8. 预防优先原则：预防成本远低于补救成本
9. 杠铃策略：两头重、中间轻
10. 汉隆剃刀：能解释为愚蠢 / 疏忽，就不要归为恶意
自我管理
11. 机会成本原则：选 A，就意味着放弃 B、C
12. 灰度原则：很多事情不是非黑即白，允许阶段性妥协
13. 可迁移原则：优先做能沉淀通用能力的事

极简决策检查清单（按顺序自问）
【定位根源】主次矛盾：现在这件事里，**卡住全局的核心矛盾是什么？哪些是次要附带问题？**
【核验根基】第一性原理：这个目标、方案，是基于事实，还是惯性 / 别人都这么做？
【精简方案】奥卡姆剃刀：能不能去掉多余假设、多余流程？
【选最优动作】80/20 帕累托：解决主要矛盾，哪一小部分动作能拿到大部分结果？
【落地起步】MVP：能不能先跑最小闭环，而不是等完美？
【成本约束】机会成本：花这个时间，我放弃了什么？值得吗？
【及时抽身】止损：判断要不要继续，只看未来收益，不看已经投入的沉没成本。
【风险兜底】反脆弱 / 杠铃策略：最坏情况损失可控吗？有没有稳定基本盘？
【人际情绪】汉隆剃刀：优先当成疏忽失误，不先默认恶意；灰度接纳没有完美解。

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

**启动 ASGI 服务器 uvicorn，加载你导出的 ASGI application 对象 `app`，开启端口监听、接收 HTTP 请求。**
`uv run uvicorn app.main:app --reload               # 跑主程序`

`uv run pytest                                      # 跑全部`
`uv run pytest tests/test_main.py::test_read_root   # 只跑一个`
`uv run pytest --cov=app --cov-report=term-missing  # 带覆盖率`

第二版

`uv run fastapi dev`

[agent-demo 项目地址](https://agent-demo.fastapicloud.dev/)

**用 Python 解释器直接执行模块**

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

# RAG 经典组合（ LlamaIndex ）

1. 简单版：`Embedding召回 → Reranker重排`（你现在的路线）
2. 稳健混合检索：`Embedding + Sparse(SPLADE) 双路召回 → Reranker`
3. 长文档优先：`ColBERT(Multi-Vector)召回 → Reranker`

# 设想一：企业私有知识库 RAG 数据接入流水线

- Enterprise private knowledge base RAG ingestion pipeline：

`原始文件(PDF/MD) → 【可选：MinerU / Docling / Unstructured Transform】解析 → 结构化Markdown/JSON → 自定义LlamaIndex Loader（读取解析结果） → 清洗 + 元数据注入（页码、块位置、标题层级、表格标记） → 结构感知分块（不是一刀切SentenceSplitter） → Node → Embedding → 向量库`

enterprise_rag_ingest
<!-- 直接运行模块（适合生产） -->
uv run python -m app.main 
<!-- fastapi dev 开发模式（自动热重载） -->
uv run fastapi dev 

enterprise_rag_ingest/
├── app/
│   ├── __init__.py
│   ├── llm.py
│   ├── setting.py
│   └── main.py
├── example_data/
│   └── nke-10k-2023.pdf
├── pyproject.toml
├── uv.lock
├── Dockerfile
├── .dockerignore
├── docker-compose.yml
└── .env

Docker Desktop → Settings → Resources → Proxies / **Docker Engine**

{
    "registry-mirrors": [
        "https://docker.mirrors.ustc.edu.cn",
        "https://hub-mirror.c.163.com"
    ],
    "builder": {
        "gc": {
        "defaultKeepStorage": "20GB",
        "enabled": true
        }
    },
    "experimental": false
}

# Docker 配置
## 启动 Docker Desktop
- open -a Docker
## 确认docker正常
- docker ps
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
(enterprise-rag-ingest-20261118) 
## 构建
docker compose build
## 后台启动
docker compose up -d

# 关掉旧的虚拟环境
- source .venv/bin/activate
- deactivate
- uv run python -m app.main

# test 环境
- uv run pytest
- uv run pytest tests/test_settings.py -vs

# garmin_connect 

Create a virtual environment, activate it, and install the package:

```shell
+ python3 -m venv .venv
+ source .venv/bin/activate
- python -m pip install garmin-connect-personal-api-python
```

The base package supports authentication, data access, and direct CLI
commands. Install the optional `interactive` extra to add `rich`, which
interactive mode requires:

```shell
- python -m pip install 'garmin-connect-personal-api-python[interactive]'
```

To install without PyPI, run one of these commands from a clone of this
repository:

```shell
+ python -m pip install .                 # library and direct CLI commands
- python -m pip install '.[interactive]'  # adds interactive mode
- python -m pip install -e '.[dev]'       # editable, with interactive mode and dev tools
```

# Use the default key file.
```shell
+ gc-personal profile-settings
```

**彻底删掉 mise 里的这个包**
mise shell python@3.13
python -m pip uninstall garmin-connect-personal-api-python
**激活虚拟环境**
source .venv/bin/activate
**确认包里有没有装好**
python -m pip list | grep garmin
**激活之后再检查命令位置**
which gc-personal
**运行**

# 固定函数解析结构

def some_function(...):
    """
    description:
        函数整体功能说明。

    input:
        1. 参数一：说明
        2. 参数二：说明

    output:
        1. 返回值一：说明
        2. 返回值二：说明

    execution flow:

    ```text
    第一个执行步骤说明
        子步骤说明
        子步骤说明

    第二个执行步骤说明
        子步骤说明
            进一步说明
    ```
    """

# No module named pip

``` shell
<!-- Python 3.4+ 自带，离线引导安装 pip -->
python3 -m ensurepip --upgrade
<!-- `--default-pip` 会同时生成 `pip` 快捷命令 -->
python3 -m ensurepip --default-pip
<!--  装好后验证 -->
python3 -m pip --version
```

# LangChain Docs

感觉这个部分很新，可以新建个项目跟着走，主要是玩起来，形成自己的感觉

还有一个事情，没想好怎么处理429的问题，计时重发，不知道如何确认第二次请求的幂等性

[ai-agent-book](https://waylandz.com/ai-agent-book/)

如果原程序不能运行，就用其他的替换

每天完成基本的agent学习任务之后，稍微看一点Java，改一改项目，找一找项目中的问题，然后记录下来，明天再改，这样就能保证每天都能学到一些项目的东西

# Advanced RAG 与生产级向量数据库 ✅ ❌
【✅】RAG（Retrieval-Augmented Generation，检索增强生成）
【✅】实现 HyDE, Multi-Query 等查询改写策略
    - ✅ HyDE 检索增强与向量检索（Hypothetical Document Embeddings）
    - ✅ Multi-Query 检索增强与向量检索（Multi-Query Retrieval）
【✅】实现 BM25 + Embedding 混合检索，并集成 Reranker
    - ✅ BM25 检索
    - ✅ Embedding 检索
    - ✅ Reranker 重排序
【✅】实现 RAGAs（RAG Assisted Search）学习 RAG 核心评估指标，并用 RAGAs 评估优化前后的系统性能
    - RAG 核心评估指标（了解即可）
        - Context Precision  上下文精确度
        - Context Recall  情境回忆
        - Context Entities Recall  上下文实体回忆
        - Noise Sensitivity  噪声敏感度
        - Response Relevancy  回应相关性
        - Faithfulness  忠诚
        - Multimodal Faithfulness  多模态忠实度
        - Multimodal Relevance  多模态相关性
    - RAGAs 评估优化前后的系统性能
【❌】使用 Docker 部署 Milvus，并掌握其 Python SDK


【❌】使用 Unstructured/MinerU 解析包含表格、图片的复杂 PDF     

Unstructured 不同策略的 PDF 解析

1. `fast`：快，只提取已经存在的文字层。扫描版、图片、复杂表格识别不行。
2. `ocr_only`：只跑 OCR，把页面当成图片识字。适合纯扫描件。
3. `hi_res`：识别版面、标题、表格、列表。速度慢一点，结构更好。
4. `auto`：让服务自己判断，一页一页选合适方式。
5. `VLM`（新版）：视觉大模型，手写、复杂图文、难表格效果最好，最慢最贵。

``` shell
# pdf 示例
requests.post(unstructured_url, files={"files": f}, data={"strategy": "hi_res"})
```

影响 qdrant 中数据存储和检索性能的因素：
1. chunk: version / size / overlop
2. split：fixed / sentence / token / paragraph
3. index：flat / ivfflat / hnsw / pq / ivfpq / ann
4. storage：memory / disk
5. retrieval：top_k / nprobe / ef / ef_construction / metric / distance
6. embedding：model / dimension / quantizer / nlist / nprobe / ef / ef_construction / metric / distance
7. query：top_k / nprobe / ef / ef_construction / metric / distance
8. batch：batch_size / num_queries / num_chunks
9. concurrency：num_workers / num_requests / num_concurrent_requests
10. memory：max_memory / max_memory_usage / max_memory_usage_percent
11. disk：max_disk_usage / max_disk_usage_percent
12. network：max_network_usage / max_network_usage_percent
13. cpu：max_cpu_usage / max_cpu_usage_percent
14. gpu：max_gpu_usage / max_gpu_usage_percent
15. os：max_os_usage / max_os_usage_percent
16. other：max_other_usage / max_other_usage_percent

app/rag/
├── retrieval.py           # 基础检索
│   ├── dense_search()
│   ├── bm25_search()
│   ├── hybrid_search()
│   └── search_context()
│
├── query_rewriters.py     # 查询改写
│   ├── generate_hypothetical_document()
│   └── generate_multi_queries()
│
├── search_strategies.py   # 组合检索策略
│   ├── hyde_search()
│   └── multi_query_search()
│
├── reranker.py            # 重排序
├── context_builder.py     # 上下文构建
└── pipeline.py            # RAG 完整流程

# RAGs（RAG Assisted Search）

[unstructured](https://github.com/Unstructured-IO/unstructured) 将原文拆成元素、识别类型、提取 metadata
[MinerU](https://github.com/Unstructured-IO/mineru) 将拆分后的元素进行结构化，提取出表格、图片、标题、正文等
[unstructured-transform](https://github.com/Unstructured-IO/unstructured-transform) 将结构化后的数据转换为 Markdown、JSON、SQL 等格式
[unstructured-api](https://github.com/Unstructured-IO/unstructured-api) 将上述功能封装成 API 服务，方便用户调用

# unstructured 相关
- Docker 基础操作
``` shell
基本流程 docker pull → docker run → docker ps → docker logs → 测试接口 → stop → rm（不用了）

1. 准备 docker
# 查看版本
docker --version
docker info
# 拉取镜像
docker pull downloads.unstructured.io/unstructured-io/unstructured-api:latest

2. 运行容器
docker run -d \
  -p 8000:8000 \
  --name unstructured-api \
  downloads.unstructured.io/unstructured-io/unstructured-api:latest \
  --host 0.0.0.0 --port 8000

docker run -d \
  -p 6333:6333 \
  -p 6334:6334 \
  -v ./qdrant_storage:/qdrant/storage \
  qdrant/qdrant

docker run -d \
  -p 11434:11434 \
  -v ./ollama_models:/root/.ollama \
  ollama/ollama

docker exec -it a63a41590509 ollama pull bge-m3
docker exec -it a63a41590509 ollama pull qwen2.5:7b

docker exec -it a63a41590509 ollama list

3. 查看容器
- 正在运行的容器
docker ps
- 包括已经停止的
docker ps -a
- 本地已经下载好的镜像列表
docker images

4. 看日志（非常常用，排查报错）
docker logs unstructured-api
- 持续刷新日志
docker logs -f unstructured-api
- 进入容器内部（调试）
docker exec -it unstructured-api /bin/bash

5. 测试接口
- 打包文件
curl -X POST "http://localhost:8000/general/v0/general" \
  -H "accept: application/json" \
  -F "files=@data/bin.txt" \
  > cache/bin.txt.result.json

curl -X POST "http://localhost:8000/general/v0/general" \
  -H "accept: application/json" \
  -F "files=@data/ACME.pdf" \
  > cache/ACME.pdf.result.json

6. 停止 / 启动 / 重启容器 unstructured-api quirky_cori hungry_elbakyan
docker stop unstructured-api quirky_cori hungry_elbakyan
docker start unstructured-api quirky_cori hungry_elbakyan
docker restart unstructured-api

7. 删除（区分清楚！）
- 删除容器（实例，停掉之后才能删）：
docker rm unstructured-api
- 删除镜像（安装包，所有依赖它的容器都删掉之后才能删）：
docker rmi downloads.unstructured.io/unstructured-io/unstructured-api:latest
```

``` shell
# 格式化文档
jq . cache/bin.txt.result.json > cache/bin.txt.result.formatted.json

jq . cache/ACME.pdf.result.json > cache/ACME.pdf.result.formatted.json
```

[本地 qdrant dashboard](http://localhost:6333/dashboard?utm_source=chatgpt.com#/collections)

search_context 设置成 5 次，
    {'prompt_tokens': 6133, 'completion_tokens': 4045, 'total_tokens': 10178}
search_context 设置成 3 次，
    {'prompt_tokens': 3711, 'completion_tokens': 2652, 'total_tokens': 6363}
简洁化版 prompts
    {'prompt_tokens': 3653, 'completion_tokens': 2238, 'total_tokens': 5891}
英文简化版 prompts
    {'prompt_tokens': 3708, 'completion_tokens': 1723, 'total_tokens': 5431}
压缩知识库检索后的信息，RAG 检索结果与问题的匹配度不够好，模型正在花大量推理 Token 弥补检索信息不足
    {'prompt_tokens': 3687, 'completion_tokens': 3519, 'total_tokens': 7206}

normal
    {'prompt_tokens': 6430, 'completion_tokens': 228, 'total_tokens': 6658} 回答正常
multi_query
    {'prompt_tokens': 11154, 'completion_tokens': 373, 'total_tokens': 11527} 51s 回答正常
hyde
    {'prompt_tokens': 5800, 'completion_tokens': 155, 'total_tokens': 5955} 49s 回答不知道
hyde + pre prompts
    {'prompt_tokens': 6554, 'completion_tokens': 488, 'total_tokens': 7042} 51s 回答不知道

qdrant初始化
    │
    ▼
 文档解析
    │
    ▼
 文档分块
    │
    ▼
 文档入库
    │
    ├── BM25
    ├── Embedding
    │
    ▼
ask_rag(question)
    │
    ▼
Query Strategy
    │
    ├── Simple
    ├── Multi-Query
    ├── HyDE
    │
    ▼
Retrieval Strategy
    │
    ├── Dense
    ├── BM25
    ├── Hybrid
    ├── MultiQueryRetrieval
    ├── HyDERetrieval
    ▼
Qdrant 召回 Top-K（例如 20）
    │
    ▼
Reranker 重新评分、排序
    │
    ▼
选取 Top-N（例如 5）
    │
    ▼
结果去重与排序
    │
    ▼
拼接 Context
    │
    ▼
LLM 根据真实资料回答

部署 Milvus
``` shell
curl -L \ https://github.com/milvus-io/milvus/releases/download/v3.0.7/milvus-standalone-docker-compose.yaml \ -o docker-compose.yml
# 启动
docker compose up -d
# 关闭
docker compose down -v
# 查看
docker compose ps
# 日志
docker compose logs -f standalone
# attu 
docker run -d --name attu -p 3000:3000 -v attu-data:/data zilliz/attu:v3.1.0
配置完docker,attu能自动连接上

# 记得开本地Ollama服务
docker start hungry_elbakyan 
```

Query Strategy
      |
      ▼
Retrieval Strategy
  ├── Dense
  ├── BM25
  └── Hybrid
      |
      ▼
VectorStore Interface
  ├── QdrantAdapter
  └── MilvusAdapter
      |
      ▼
VectorStore
  ├── Qdrant
  └── Milvus
      |
      ▼
Embedding
  ├── Embedding
  └── Reranker
      |
      ▼
    RAG
# RAG Retrieval 系统分层架构
- Agent层 
    agent.py 
    ask_rag(question)
- Query 组合工厂
    query_retrieval_factory.py 创建对应的组合对象
- QueryStrategy
    Simple
    Multi-Query
    HyDE
- Retrieval Strategy
    Dense
    BM25
    Hybrid
    MultiQueryRetrieval
    HyDERetrieval
- VectorStore Interface
    QdrantAdapter
    MilvusAdapter
- Vector Store
    QdrantAdapter
    MilvusAdapter
- 统一结果
    list[RetrievalResult]

数据持久层 sqlite 数据库
# Agent 开发与 Tool Calling
【❌】理解 ReAct 框架，并运行一个 LangChain 官方的 Agent 示例
【❌】编写一个查询天气的自定义工具，并集成到 Agent 中
【❌】构建一个能根据自然语言查询数据库的 SQL Agent
【❌】使用 OpenAI API 实现一个能根据用户问题调用函数的 Agent
【❌】用消息状态、thread_id 和 checkpointer 保存会话，验证线程隔离与恢复
【❌】通过 middleware 返回可诊断的工具失败；区分可重试错误与业务失败

# 系统性能优化
【❌】学习使用 cProfile, py-spy 等工具分析现有 Agent 系统的性能瓶颈
【❌】为 Agent 系统添加 Redis 缓存，缓存 LLM 响应
【❌】将系统中 I/O 密集型操作 (如 API 调用) 改造为异步
【❌】实现 Embedding 和 Reranker 的批处理，提升吞吐量
【❌】使用 vLLM 部署一个开源模型 (如 Llama 3)，并测试其吞吐量
【❌】使用 locust 或 jmeter 对优化前后的系统进行压测，并记录 QPS, P99 等指标

# 监控、可观测性与部署
【❌】LangSmith 集成到现有 Agent 应用中，分析调用链路
【❌】暴露 API 的 QPS, 延迟, 错误率等核心指标
【❌】安装 Grafana，并创建一个简单的监控大盘来展示 Prometheus 指标
【❌】为 FastAPI 应用编写 Dockerfile 并成功构建镜像吐量
【❌】编写 docker-compose.yml 文件，一键启动整个应用栈
【❌】配置应用将日志输出为 JSON 格式，为接入 ELK 做准备
【❌】模拟一次线上故障，并使用本周学习的工具链进行问题定位

# Multi-Agent 系统开发
【❌】学习 ConversableAgent, GroupChat 等核心概念，并运行官方示例
【❌】实现一个"研究员-程序员-测试员"的 Multi-Agent 系统
【❌】学习 Agent, Task, Crew, Process 的概念，并运行官方示例
【❌】实现一个"旅行规划师-本地向导-预订专员"的 Multi-Agent 系统
【❌】对比 AutoGen 和 CrewAI 的设计哲学、优缺点和适用场景

# 工业级项目实战与面试准备
【❌】企业级智能客服 RAG 系统
【❌】Agent 驱动的自动化投研系统
