from dataclasses import dataclass, field
from typing import Any

@dataclass(slots=True)
class RetrievalResult:
    """单条检索结果实体，用于保存向量召回 / 混合检索得到的一条文档片段信息。

    Attributes:
        id: 本条 chunk 的唯一标识 ID。
        score: 检索相似度分数，不同检索器值域可能不一样（向量一般 0~1，BM25 无固定上限）。
        text: 检索到的原文片段内容。
        metadata: 附加元数据，例如来源文件名、页码、分块索引、文件 md5 等。
    
    Example:
        RetrievalResult(
            id="123",
            score=0.92,
            text="RAG 是检索增强生成技术...",
            metadata={
                "source": "rag.pdf",
                "page": 10,
            },
        )
    """
    id: str
    score: float
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True, slots=True)
class QueryResult:
    """查询策略生成的统一结果"""

    queries: tuple[str, ...]

    def __post_init__(self) -> None:
        normalized = tuple(
            query.strip()
            for query in self.queries
            if isinstance(query, str) and query.strip()
        )

        if not normalized:
            raise ValueError("QueryResult 至少需要一个有效查询")

        object.__setattr__(self, "queries", normalized)