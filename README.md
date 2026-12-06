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
