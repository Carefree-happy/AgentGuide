from app.util.agents.llm_retry import call_with_retry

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