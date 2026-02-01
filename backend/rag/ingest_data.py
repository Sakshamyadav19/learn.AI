"""
RAG Data Ingestion - Split text, embed with Voyage AI, insert into MongoDB rag_chunks.
"""

import logging
import time
from datetime import datetime
from typing import Dict, Any, List, Optional

from .config import (
    get_rag_config,
    VOYAGE_MODEL,
    VOYAGE_EMBED_DIM,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
)

logger = logging.getLogger(__name__)

# Import text splitter
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    HAS_SPLITTER = True
except ImportError:
    HAS_SPLITTER = False
    logger.warning("langchain-text-splitters not installed. pip install langchain-text-splitters")


# Batch size for embedding API calls (reduces round-trips)
BATCH_EMBED_SIZE = 32


def get_embedding(text: str, input_type: str = "document") -> Optional[List[float]]:
    """
    Get embedding for a single text using Voyage AI.
    
    Args:
        text: Text to embed
        input_type: "document" for indexing, "query" for retrieval
        
    Returns:
        Embedding vector or None if failed
    """
    config = get_rag_config()
    if config.voyage_client is None:
        logger.warning("Voyage client not available")
        return None
    
    try:
        result = config.voyage_client.embed(
            texts=[text],
            model=VOYAGE_MODEL,
            input_type=input_type,
        )
        return result.embeddings[0] if result.embeddings else None
    except Exception as e:
        logger.error(f"Embedding failed: {e}")
        return None


def get_embeddings_batch(texts: List[str], input_type: str = "document") -> List[Optional[List[float]]]:
    """
    Get embeddings for multiple texts in a single Voyage API call.
    
    Args:
        texts: List of texts to embed
        input_type: "document" for indexing, "query" for retrieval
        
    Returns:
        List of embedding vectors (None for failed chunks)
    """
    config = get_rag_config()
    if config.voyage_client is None:
        logger.warning("Voyage client not available")
        return [None] * len(texts)
    
    if not texts:
        return []
    
    try:
        result = config.voyage_client.embed(
            texts=texts,
            model=VOYAGE_MODEL,
            input_type=input_type,
        )
        embeddings = result.embeddings if result.embeddings else []
        # Pad with None if fewer returned than requested
        while len(embeddings) < len(texts):
            embeddings.append(None)
        return embeddings[:len(texts)]
    except Exception as e:
        logger.error(f"Batch embedding failed: {e}")
        return [None] * len(texts)


def split_text(text: str) -> List[str]:
    """
    Split text into chunks using RecursiveCharacterTextSplitter.
    
    Args:
        text: Text to split
        
    Returns:
        List of text chunks
    """
    if not HAS_SPLITTER:
        # Fallback: simple split by character count
        chunks = []
        for i in range(0, len(text), CHUNK_SIZE - CHUNK_OVERLAP):
            chunk = text[i:i + CHUNK_SIZE]
            if chunk.strip():
                chunks.append(chunk.strip())
        return chunks
    
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        is_separator_regex=False,
    )
    
    return splitter.split_text(text)


def ingest_document(
    payload: Dict[str, Any],
) -> int:
    """
    Ingest a document into the RAG chunks collection.
    Accepts a single payload with user_id, topic, data, urls, source_type so the association
    is explicit: which data/urls belong to which topic and user.

    Args:
        payload: Dict with keys: user_id (str), topic (str), data (str), urls (list), source_type (str)

    Returns:
        Number of chunks inserted
    """
    user_id = payload.get("user_id")
    topic = payload.get("topic")
    data = payload.get("data")
    urls = payload.get("urls")
    source_type = payload.get("source_type", "upload")

    config = get_rag_config()
    if config.rag_chunks is None:
        logger.error("RAG chunks collection not available")
        return 0

    if not user_id or not data:
        logger.warning("ingest_document: payload missing user_id or data")
        return 0

    data_str = data if isinstance(data, str) else str(data)
    if not data_str.strip():
        logger.warning("Empty data provided for ingestion")
        return 0

    source_urls = urls if isinstance(urls, list) else ([urls] if urls else None)
    topic_val = str(topic).strip() if topic else ""

    # Split the text into chunks
    chunks = split_text(data_str)
    if not chunks:
        logger.warning("No chunks generated from text")
        return 0

    topic_preview = (topic_val[:50] + "…") if len(topic_val) > 50 else topic_val or "n/a"
    logger.info(
        f"Ingesting {len(chunks)} chunks for user_id={user_id}, topic={topic_preview}, urls={len(source_urls) if source_urls else 0}"
    )

    # Generate embeddings in batches (fewer API calls)
    docs_to_insert = []
    created_at = datetime.utcnow()
    for batch_start in range(0, len(chunks), BATCH_EMBED_SIZE):
        batch_chunks = chunks[batch_start : batch_start + BATCH_EMBED_SIZE]
        embeddings = get_embeddings_batch(batch_chunks, input_type="document")
        for i, (chunk_text, embedding) in enumerate(zip(batch_chunks, embeddings)):
            if embedding:
                doc = {
                    "user_id": user_id,
                    "text": chunk_text,
                    "embedding": embedding,
                    "topic": topic_val,
                    "source_urls": source_urls,
                    "source_type": source_type,
                    "chunk_index": batch_start + i,
                    "created_at": created_at,
                }
                docs_to_insert.append(doc)
            else:
                logger.warning(f"Failed to embed chunk {batch_start + i}")

    # Insert documents
    if docs_to_insert:
        try:
            result = config.rag_chunks.insert_many(docs_to_insert)
            logger.info(f"Inserted {len(result.inserted_ids)} chunks for user_id={user_id}")
            return len(result.inserted_ids)
        except Exception as e:
            logger.error(f"Failed to insert chunks: {e}")
            return 0

    return 0


def create_vector_index(index_name: str = "vector_index") -> bool:
    """
    Create a vector search index on the rag_chunks collection.
    Uses MongoDB Atlas Search.
    
    Args:
        index_name: Name for the vector index
        
    Returns:
        True if index exists or was created, False on error
    """
    config = get_rag_config()
    if config.rag_chunks is None:
        logger.error("RAG chunks collection not available")
        return False
    
    try:
        # Check if index already exists
        existing_indexes = list(config.rag_chunks.list_search_indexes(index_name))
        if existing_indexes:
            if existing_indexes[0].get("queryable"):
                logger.info(f"Vector index '{index_name}' already exists and is queryable")
                return True
            else:
                logger.info(f"Vector index '{index_name}' exists but not yet queryable")
                # Wait for it to become queryable
                return _wait_for_index(config.rag_chunks, index_name)
        
        # Create the search index
        logger.info(f"Creating vector search index '{index_name}'...")
        
        from pymongo.operations import SearchIndexModel
        
        search_index_model = SearchIndexModel(
            definition={
                "fields": [
                    {
                        "type": "vector",
                        "numDimensions": VOYAGE_EMBED_DIM,
                        "path": "embedding",
                        "similarity": "dotProduct",
                    },
                    {
                        "type": "filter",
                        "path": "user_id",
                    },
                ]
            },
            name=index_name,
            type="vectorSearch",
        )
        
        config.rag_chunks.create_search_index(model=search_index_model)
        
        # Wait for index to become queryable
        return _wait_for_index(config.rag_chunks, index_name)
        
    except Exception as e:
        logger.error(f"Failed to create vector index: {e}")
        return False


def _wait_for_index(collection, index_name: str, timeout: int = 120) -> bool:
    """Wait for a search index to become queryable."""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            indexes = list(collection.list_search_indexes(index_name))
            if indexes and indexes[0].get("queryable"):
                logger.info(f"Vector index '{index_name}' is now queryable")
                return True
        except Exception as e:
            logger.warning(f"Error checking index status: {e}")
        
        time.sleep(5)
    
    logger.warning(f"Timeout waiting for index '{index_name}' to become queryable")
    return False
