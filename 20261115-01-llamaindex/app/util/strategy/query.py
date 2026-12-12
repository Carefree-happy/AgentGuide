import json

from app.util.client.embedClient import embedding_batch

from app.util.agents.llm_retry import call_with_retry
from app.util.strategy.query_rewriters import generate_hypothetical_document
from app.util.strategy.engine_store import vector_store


"""
def search_context    
    ...
def multi_query_search
        generate search queries list
    ...
def hyde_search
        generate Search text
    ...

def search_by_vector
        search engine
    ...
"""
def search_context(
    query,
    collection_name,
    top_k=3
):
    vec = embedding_batch([query])[0]

    return vector_store.search(
        vec,
        collection_name,
        top_k
    )

"""
def generate_queries(query, llm):
    ...

def multi_query_search():
    generate_queries()
    ...
"""
def generate_queries(query, llm, num_queries=3):
    prompt = f"""
    Generate {num_queries} different search queries
    for the user's question.

    Preserve the original meaning.
    Use different wording and perspectives.
    Do not answer the question.

    Question:
    {query}

    Return only a JSON array of strings.
    """

    response = call_with_retry(
        llm.complete,
        prompt,
        max_retries=5,
        base_delay=1,
        max_delay=30,
    )

    queries = json.loads(str(response))

    return list(dict.fromkeys([query] + queries))

def multi_query_search(
    query,
    llm,
    collection_name,
    top_k=3
):
    queries = generate_queries(query, llm)

    all_results = {}

    for q in queries:
        vec = embedding_batch([q])[0]

        results = vector_store.search(
            vec,
            collection_name,
            top_k
        )

        for item in results:
            point_id = item["_id"]

            if point_id not in all_results:
                all_results[point_id] = {
                    **item,
                    "_matched_queries": [q]
                }
            else:
                all_results[point_id][
                    "_matched_queries"
                ].append(q)

    # 暂时使用简单的相似度排序
    ranked = sorted(
        all_results.values(),
        key=lambda x: x["_score"],
        reverse=True
    )

    return ranked

"""
def generate_hypothetical_document(query, llm):
    ...

def hyde_search():
    generate_hypothetical_document()
    ...
"""

def hyde_search(
    query,
    llm,
    collection_name,
    top_k=3
):
    hypothetical_doc = generate_hypothetical_document(
        query,
        llm
    )

    print("\n========== HyDE 假设文档 ==========")
    print(hypothetical_doc)

    vec = embedding_batch([hypothetical_doc])[0]

    results = vector_store.search(
        vec,
        collection_name,
        top_k
    )

    return results