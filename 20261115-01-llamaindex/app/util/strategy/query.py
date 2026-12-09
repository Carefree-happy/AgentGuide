import json

from app.util.client.qdrantClient import qdrant_client
from app.util.client.embedClient import embedding_batch

from app.util.agents.llm_retry import call_with_retry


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

    return search_by_vector(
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

        results = search_by_vector(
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
def generate_hypothetical_document(query, llm):
    prompt = f"""
    You are a document retrieval assistant.

    Generate a short search-oriented text based on the user's question.

    Rules:
    1. Preserve all names, entities, and key terms.
    2. Do not invent events, locations, dates, dialogue, or relationships.
    3. Do not answer the question.
    4. Use neutral keywords and semantic descriptions only.
    5. If details are unknown, retain the original question's meaning.
    6. Output only a short search phrase, preferably 5-12 words.
    7. Keep proper names unchanged.

    User question:
    {query}

    Search text:
    """

    response = call_with_retry(
        llm.complete,
        prompt,
        max_retries=5,
        base_delay=1,
        max_delay=30,
    )

    return str(response).strip()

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

    results = search_by_vector(
        vec,
        collection_name,
        top_k
    )

    return results

# search engine
def search_by_vector(
    vector,
    COLLECTION_NAME,
    top_k=3
):
    res = qdrant_client.query_points(
        collection_name=COLLECTION_NAME,
        query=vector,
        limit=top_k,
        with_payload=True,
    )

    return [
        {
            **(point.payload or {}),
            "_score": point.score,
            "_id": str(point.id)
        }
        for point in res.points
    ]