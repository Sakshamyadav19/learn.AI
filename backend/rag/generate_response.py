"""
RAG Response Generation - Retrieve context and generate response using OpenAI.
"""

import logging
from typing import Optional

from .config import get_rag_config, OPENAI_MODEL
from .retrieve_data import get_query_results

logger = logging.getLogger(__name__)


def generate_response(
    query: str,
    user_id: str,
    limit: int = 5,
    system_prompt: Optional[str] = None,
) -> str:
    """
    Generate a response using RAG: retrieve relevant documents and generate with LLM.
    
    Args:
        query: User's query/question
        user_id: User ID for document filtering
        limit: Number of documents to retrieve
        system_prompt: Optional custom system prompt
        
    Returns:
        Generated response string
    """
    config = get_rag_config()
    if config.openai_client is None:
        logger.warning("OpenAI client not available for RAG generation")
        return ""
    
    # Retrieve relevant documents
    context_docs = get_query_results(query, user_id, limit)
    
    # Build context string
    if context_docs:
        context_string = "\n\n".join(doc.get("text", "") for doc in context_docs if doc.get("text"))
    else:
        context_string = ""
        logger.info("No relevant documents found for query")
    
    # Build prompt
    default_system = (
        "You are a helpful learning assistant. Use the provided context to answer questions "
        "accurately. If the context doesn't contain relevant information, say so clearly."
    )
    
    prompt = f"""Use the following pieces of context to answer the question at the end.

{context_string}

Question: {query}
"""
    
    try:
        completion = config.openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt or default_system},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=1000,
        )
        
        response = completion.choices[0].message.content
        logger.info(f"Generated RAG response ({len(response)} chars)")
        return response or ""
        
    except Exception as e:
        logger.error(f"RAG generation failed: {e}")
        return ""


def get_learning_context(query: str, user_id: str, limit: int = 5) -> str:
    """
    Get RAG context formatted for learning/lesson generation.
    Returns just the context without generating a response.
    
    Args:
        query: Topic to search for
        user_id: User ID
        limit: Max documents to retrieve
        
    Returns:
        Formatted context string for use in lesson generation
    """
    context_docs = get_query_results(query, user_id, limit)
    
    if not context_docs:
        return ""
    
    parts = []
    for doc in context_docs:
        text = doc.get("text", "").strip()
        if text:
            topic = doc.get("topic", "")
            if topic:
                parts.append(f"[Topic: {topic}]\n{text}")
            else:
                parts.append(text)
    
    if not parts:
        return ""
    
    return "KNOWLEDGE BASE (from uploaded documents):\n" + "\n\n---\n\n".join(parts)
