from app.retrieval.interfaces import QueryStrategy
from app.retrieval.schemas import QueryResult
from app.util.agents.llm import llm
from app.util.agents.llm_retry import call_with_retry


class HyDEStrategy:
    """Hypothetical Document Embeddings 查询策略"""

    def generate(self, query: str) -> QueryResult:
        if not isinstance(query, str):
            raise TypeError("Query 必须是字符串")

        query = query.strip()

        if not query:
            raise ValueError("Query 不能为空")

        prompt = f"""
你是一个专业的知识库问答助手。

请针对用户的问题，生成一段可能出现在专业知识库中的假设性答案文档。

要求：
1. 直接围绕问题生成内容。
2. 尽可能包含具体概念、术语和相关信息。
3. 不要解释生成过程。
4. 不要重复用户的问题。
5. 只输出假设性文档，不要添加标题。

用户问题：
{query}
"""

        response = call_with_retry(
            llm.complete,
            prompt,
            max_retries=5,
            base_delay=1,
            max_delay=30,
        )

        hypothetical_document = str(response).strip()

        if not hypothetical_document:
            raise ValueError("HyDE 未生成有效的假设性文档")

        return QueryResult(
            queries=(hypothetical_document,)
        )