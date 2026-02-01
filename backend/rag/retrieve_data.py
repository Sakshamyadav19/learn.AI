"""
RAG Data Retrieval - Query MongoDB Atlas Vector Search for relevant documents.
"""

import logging
from typing import List, Dict, Any, Optional

from .config import get_rag_config
from .ingest_data import get_embedding

logger = logging.getLogger(__name__)


def get_query_results(
    query: str,
    user_id: str,
    limit: int = 5,
    index_name: str = "vector_index",
) -> List[Dict[str, Any]]:
    """
    Retrieve relevant documents using MongoDB Atlas Vector Search.
    
    Args:
        query: Query text to find similar documents
        user_id: User ID to filter results
        limit: Maximum number of results to return
        index_name: Name of the vector search index
        
    Returns:
        List of documents with text content
    """
    config = get_rag_config()
    if config.rag_chunks is None:
        logger.warning("RAG chunks collection not available")
        return []
    
    # Generate query embedding
    query_embedding = get_embedding(query, input_type="query")
    if not query_embedding:
        logger.warning("Failed to generate query embedding")
        return []
    
    # Define the aggregation pipeline for vector search
    pipeline = [
        {
            "$vectorSearch": {
                "index": index_name,
                "queryVector": query_embedding,
                "path": "embedding",
                "filter": {"user_id": user_id},
                "numCandidates": limit * 10,  # Search more candidates for better results
                "limit": limit,
            }
        },
        {
            "$project": {
                "_id": 0,
                "text": 1,
                "topic": 1,
                "source_urls": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]
    
    try:
        results = list(config.rag_chunks.aggregate(pipeline))
        logger.info(f"Retrieved {len(results)} documents for user={user_id}")
        return results
    except Exception as e:
        logger.error(f"Vector search failed: {e}")
        # If vector search fails, try fallback
        return _fallback_search(query_embedding, user_id, limit)


def _fallback_search(
    query_embedding: List[float],
    user_id: str,
    limit: int,
) -> List[Dict[str, Any]]:
    """
    Fallback search using in-memory cosine similarity.
    Used when Atlas Vector Search index is not available.
    """
    config = get_rag_config()
    if config.rag_chunks is None:
        return []
    
    try:
        # Fetch user's documents
        cursor = config.rag_chunks.find({"user_id": user_id}).limit(200)
        docs = list(cursor)
        
        if not docs:
            return []
        
        # Calculate cosine similarity
        scored = []
        for doc in docs:
            emb = doc.get("embedding")
            if emb:
                sim = _cosine_similarity(query_embedding, emb)
                scored.append((doc, sim))
        
        # Sort by similarity
        scored.sort(key=lambda x: -x[1])
        
        results = []
        for doc, score in scored[:limit]:
            results.append({
                "text": doc.get("text", ""),
                "topic": doc.get("topic"),
                "source_urls": doc.get("source_urls"),
                "score": score,
            })
        
        logger.info(f"Fallback search returned {len(results)} results")
        return results
        
    except Exception as e:
        logger.error(f"Fallback search failed: {e}")
        return []


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(x * x for x in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def get_context_for_topic(
    query: str,
    user_id: str,
    limit: int = 5,
) -> str:
    """
    Get RAG context as a formatted string for use in prompts.
    
    Args:
        query: Topic/query to search for
        user_id: User ID
        limit: Max documents to retrieve
        
    Returns:
        Formatted context string
    """
    results = get_query_results(query, user_id, limit)
    
    if not results:
        return ""
    
    parts = []
    for i, doc in enumerate(results, 1):
        text = doc.get("text", "").strip()
        if text:
            topic = doc.get("topic", "")
            prefix = f"[{topic}] " if topic else ""
            parts.append(f"{prefix}{text}")
    
    if not parts:
        return ""
    
    return "UPLOADED DOCUMENTS:\n" + "\n\n".join(parts)
