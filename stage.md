# V6：RAG 检索链路优化与评估

## 一、项目背景

我正在开发一个本地 RAG 项目，目前已经完成 V1～V5。

技术栈：

- Python
- LlamaIndex
- Qdrant
- Milvus
- Dense Retrieval
- BM25
- Hybrid Retrieval
- RRF
- Reranker
- LLM

## 二、已经完成的阶段

### V1：统一检索接口

- VectorStore Protocol
- RetrievalResult 统一结果结构
- Qdrant Adapter
- DenseRetrieval
- 工厂模式

### V2：Milvus Adapter

- Milvus Adapter
- Qdrant / Milvus 统一接口
- Dense 检索兼容

### V3：BM25 检索

- Qdrant BM25
- Milvus BM25
- BM25Retrieval

### V4：Hybrid + RRF

- 应用层 RRF
- 权重支持
- HybridRetrieval
- Dense / BM25 融合

### V5：Query Strategy

- Simple Query
- Multi-Query
- HyDE
- HyDE + Dense
- HyDE + Hybrid
- QueryRetrieval
- MultiQueryRetrieval
- QueryRetrievalFactory
- ask_rag() 统一入口
- test_agent.py 单元测试通过

当前支持的检索组合：

| Query Strategy | Retrieval Strategy |
| -------------- | ------------------ |
| Simple         | Dense              |
| Simple         | BM25               |
| Simple         | Hybrid             |
| Multi-Query    | Hybrid             |
| HyDE           | Dense              |
| HyDE           | Hybrid             |

## 三、V6 开发目标

希望围绕以下方向逐步完善：

1. 检索性能监控
   - Query 改写耗时
   - Dense 检索耗时
   - BM25 检索耗时
   - RRF 融合耗时
   - Reranker 耗时
   - LLM 生成耗时
   - 总耗时
2. 检索结果评估
   - Hit Rate
   - Recall@K
   - MRR
   - NDCG@K
3. RAG 效果评估
   - Faithfulness
   - Answer Relevancy
   - Context Precision
   - Context Recall
4. 检索参数优化
   - Dense Top-K
   - BM25 Top-K
   - RRF K
   - RRF 权重
   - Reranker Top-N
5. 实验对比
   - Simple Dense
   - Simple BM25
   - Simple Hybrid
   - Multi-Query
   - HyDE Dense
   - HyDE Hybrid

## 四、开发要求

请严格遵循以下开发方式：

1. 一次只开发一个明确步骤。
2. 每一步先解释设计目的。
3. 明确给出文件路径。
4. 提供完整代码，不只给代码片段。
5. 代码添加必要的中文注释。
6. 给出对应 pytest 测试。
7. 说明测试命令和预期结果。
8. 等我反馈测试结果后再继续。
9. 不要一次性输出整个阶段的代码。
10. 不要擅自重构已经通过测试的代码。
11. 不要为了互联网代码规范而修改代码，只修改有实际功能价值的部分。
12. 每个阶段完成后，额外生成一份完整的《阶段开发交接文档》。

## 五、第一步要求

先分析当前项目架构，制定 V6 开发顺序。



优先考虑先实现检索链路耗时统计与结构化日志，再做检索评估。



不要直接开始编写代码。



请先给出：

- V6 阶段划分
- 每个阶段的目标
- 涉及的文件
- 阶段之间的依赖关系
- 推荐开发顺序

注意：如果当前上下文缺少必要的代码，请明确告诉我需要提供哪些文件，不要猜测现有实现。

继续我的本地 RAG 项目开发。

目前 V1～V5 已完成，V6.1 可观测性也已全部测试通过，包括：

- V6.1.1：Timer
- V6.1.2：Metrics
- V6.1.3：ContextVar 请求上下文
- V6.1.4：监控装饰器
- V6.1.5：Dense / BM25 / RRF 监控
- V6.1.6：Simple / Multi-Query / HyDE 监控
- V6.1.7：LLM 重试和 Reranker 监控
- V6.1.8：JSON Logger、请求级生命周期、墙钟耗时、context_count、端到端验证

当前技术栈：Python、LlamaIndex、Qdrant、Milvus、Dense Retrieval、BM25、Hybrid Retrieval、RRF、Reranker、LLM。

接下来进入 **V6.2：检索效果评估**。

请遵循以下开发方式：

1. 严格按照阶段规划，一次只推进一个明确步骤。
2. 每一步先说明目的，再提供具体实现。
3. 提供完整代码、中文注释和 pytest 测试命令。
4. 不要猜测我现有代码，涉及修改时先让我提供相关文件。
5. 不要擅自重构已经测试通过的代码。
6. 每完成一步，等待我反馈测试结果，再继续下一步。
7. 语言简洁，少讲理论，多做项目实现。
8. 每个大阶段完成后，输出一份完整的《阶段开发交接文档》。

请先整理 V6.1 的《阶段开发交接文档》，然后给出 V6.2 的整体开发规划，暂时不要直接开始写代码。

# 创建完新 ollama 容器后，需要拉取模型，否则会报错
# docker exec -it ragguides-ollama-1 ollama pull bge-m3
# curl http://localhost:11434/api/tags

# 迁移 Qdrant 数据 备份 -> 移动 -> 检查

$ mv data/qdrant data/qdrant.before-migration
(langchain-20261115) 

# AgentGuide/docker on git:fast-api-20261113 x .venv [16:15:36] 
$ cp -a ~/workspace/learning/AgentGuide/20261115-01-llamaindex/qdrant_storage data/qdrant
(langchain-20261115) 

# AgentGuide/docker on git:fast-api-20261113 x .venv [16:15:51] 
$ du -sh data/qdrant
 65M    data/qdrant
(langchain-20261115) 

# AgentGuide/docker on git:fast-api-20261113 x .venv [16:16:08] 
$ find data/qdrant/collections -maxdepth 1 -mindepth 1 -type d
data/qdrant/collections/rag_docs
data/qdrant/collections/rag_docs_v2
(langchain-20261115) 