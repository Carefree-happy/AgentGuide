AgentGuide/
├── docker/                         # 统一管理 Docker
│   ├── compose.yaml                # 统一 Compose 配置
│   ├── .env                        # 环境变量
│   ├── rag                         # 管理脚本
│   ├── README.md                   # 使用说明
│   │
│   ├── data/                       # 持久化数据
│   │   ├── ollama/
│   │   ├── qdrant/
│   │   └── milvus/
│   │
│   └── backup/                     # 数据迁移备份
│       ├── ollama/
│       └── qdrant/
│
├── 20261115-01-llamaindex/
│   ├── app/
│   ├── ollama_models/              # 旧目录，迁移验证后再处理
│   └── qdrant_storage/             # 旧目录，迁移验证后再处理
│
└── 其他学习项目/

容器	                     作用	                           建议归类
attu	                    Milvus 可视化管理界面	            Milvus 管理工具
hungry_elbakyan	            Ollama 大模型服务	               AI 基础设施
vibrant_hugle	            Qdrant 向量数据库	               向量数据库
quirky_cori	                Qdrant 向量数据库（已停止）	         待确认
unstructured-api	        文档解析服务	                   文档处理
Milvus	                    当前没有发现服务容器	             待部署


命令	                    功能
./rag up ollama	        单独启动 Ollama
./rag up qdrant	        单独启动 Qdrant
./rag up milvus	        启动 Milvus
./rag up all-qdrant	    启动完整 Qdrant 环境
./rag up all-milvus	    启动完整 Milvus 环境
./rag down	            停止全部服务
./rag ps	            查看服务状态
./rag logs ollama	    查看 Ollama 日志