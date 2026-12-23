RAG Knowledge Base Platform
面向多知识库的本地 RAG 管理与检索系统

核心能力：
- 多格式文档解析与管理
- 文档版本与索引生命周期管理
- 可恢复的异步索引任务
- 可组合的检索引擎
- RAG 质量评估
- 系统监控与性能测试

1. 文档管理（Document Management）
P0 必须完成
验收项	通过标准
文档上传	支持 PDF、DOCX、MD、TXT
文档去重	相同文件重复上传能够识别
文档删除	能清理对应索引数据
文档更新	能创建新的 DocumentVersion
文档查询	能查询文档及处理状态
文档隔离	不同知识库之间数据隔离

2. Indexing Pipeline（索引构建）
P0 必须完成
验收项	通过标准
Parser	支持多种解析器
DocumentBlock	统一解析输出结构
Splitter	支持不同内容类型切分
Embedding	支持批量向量化
Indexer	支持分批 Upsert
幂等性	重复执行不会产生重复 Chunk
失败恢复	支持从失败阶段重试
模型版本	记录 Embedding 模型及版本

3. Index Lifecycle（索引生命周期）
P0 必须完成
这是我认为整个项目最值得重点投入的部分。
验收项	通过标准
索引创建	能创建索引版本
增量索引	新文档不需要重建整个知识库
删除索引	能按 document_id 清理
索引重建	支持更换 Chunk 策略后重建
模型迁移	支持更换 Embedding 模型
版本切换	新索引验证通过后再切换

4. Retrieval Engine（检索引擎）
P0 必须完成
你已经在这个方向积累了不少工作，不需要推倒重来。
验收项	通过标准
Dense	正常召回
BM25	正常召回
Hybrid	Dense + BM25 组合
RRF	多路结果融合
HyDE	查询转换
MultiQuery	多查询召回
Reranker	二次排序
Filter	支持知识库、文档、版本过滤
另外需要验证组件组合，而不只是每个算法单独运行

Dense + Reranker
BM25
Dense + BM25 + RRF
HyDE + Dense
MultiQuery + Hybrid + RRF
HyDE + Hybrid + RRF + Reranker

5. Evaluation & Monitoring（评估和监控）
P1 强烈建议
验收项	通过标准
评估数据集	建立固定测试集
Retrieval Evaluation	Recall@K、MRR
Generation Evaluation	Faithfulness、Answer Relevancy
实验对比	能比较不同检索策略
日志	记录完整请求链路
指标	记录耗时、成功率、错误率
Trace	能定位具体阶段耗时

特别建议保留一套固定的评估集：
Dataset
  ├── 普通事实问题
  ├── 跨段落问题
  ├── 多文档问题
  ├── 表格问题
  ├── 无答案问题
  └── 复杂推理问题

6. Engineering Quality（工程质量）
P1 强烈建议
验收项	通过标准
API	FastAPI 接口完整
数据库	SQLite 数据模型合理
Docker	核心依赖可以部署
测试	单元测试、集成测试
异常处理	统一异常体系
配置管理	环境变量和配置分离
代码结构	模块职责清晰
文档	架构、部署、API 文档

P2 可以考虑：
- 多用户权限管理
- 分布式任务队列
- 高可用部署
- 多租户资源配额
- 多节点向量数据库
- 更复杂的 Agent 工作流
这些不应该成为当前项目的开发负担。


当前阶段：RAG 技术验证项目
重点是理解模型、Embedding、向量数据库、检索算法和 RAG Pipeline。


目标阶段：RAG Knowledge Base Platform
重点是文档生命周期、任务调度、索引管理、检索服务、评估和监控。


基础功能
- 使用 LlamaIndex 构建 RAG。
- 使用 Qdrant 存储向量。
- 支持 Dense、BM25、Hybrid。
- 实现 HyDE、MultiQuery、RRF、Reranker。
- 使用 RAGAS 评估检索和生成效果。

企业亮点
1. 一万份文档如何导入？导入失败怎么办？
2. 同一份文档重复上传，如何避免重复索引？
3. 文档更新后，如何保证新旧版本切换的一致性？
4. Embedding 模型升级，如何迁移已有索引？
5. 数百万 Chunk 如何管理和检索？
6. 多个用户如何隔离知识库？
7. 检索效果如何量化？如何证明优化有效？
8. 系统发生故障，如何定位、恢复和重试


第一：架构设计能力

能解释为什么这样分层，模块如何组合，为什么选择 SQLite、Qdrant，以及如何处理存储之间的一致性。

第二：工程实现能力

能展示任务失败恢复、幂等写入、文档版本切换、索引重建等真实代码。

第三：量化结果

例如：
- 处理多少份文档、多少个 Chunk。
- 批量索引耗时多少。
- 检索 P95 延迟多少。
- Recall@K、MRR、Faithfulness 优化了多少。
- 故障重试和恢复成功率是多少。
数字必须来自实际测试，不要为了简历好看而编造。