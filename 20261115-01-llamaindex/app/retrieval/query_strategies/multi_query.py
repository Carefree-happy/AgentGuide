from app.monitoring.decorators import monitor_time
from app.retrieval.interfaces import QueryStrategy
from app.retrieval.schemas import QueryResult
from app.util.agents.llm import llm
from app.util.agents.llm_retry import call_with_retry


class MultiQueryStrategy:
    """多查询改写策略"""

    def __init__(self, num_queries: int = 3) -> None:
        if num_queries <= 0:
            raise ValueError("num_queries 必须大于 0")

        self.num_queries = num_queries

    @monitor_time(metric_path="llm.query_rewrite_llm_ms")
    def _call_llm(self, prompt: str):
        """调用 LLM 生成多查询结果。"""
        return call_with_retry(
            llm.complete,
            prompt,
            max_retries=5,
            base_delay=1,
            max_delay=30,
        )

    @monitor_time(
        metric_path="query.query_rewrite_ms",
        result_count_path="query.query_count",
    )
    def generate(self, query: str) -> QueryResult:
        if not isinstance(query, str):
            raise TypeError("Query 必须是字符串")

        query = query.strip()

        if not query:
            raise ValueError("Query 不能为空")

        prompt = f"""
你是一个专业的搜索查询改写助手。

请将用户问题改写为 {self.num_queries} 个不同角度的搜索查询。

要求：
1. 保留用户问题的核心意图。
2. 每个查询关注不同角度。
3. 不要回答问题。
4. 每行输出一个查询。
5. 不要输出编号、解释或其他内容。

用户问题：
{query}
"""

        response = self._call_llm(prompt)

        queries = []
        seen = set()

        for line in str(response).splitlines():
            normalized = line.strip().lstrip("-•0123456789.、）) ").strip()

            if not normalized or normalized in seen:
                continue

            seen.add(normalized)
            queries.append(normalized)

        # 保留原始问题，避免改写结果丢失用户意图
        if query not in seen:
            queries.insert(0, query)

        return QueryResult(queries=tuple(queries))