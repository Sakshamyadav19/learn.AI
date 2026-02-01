"""
RAG (Retrieval Augmented Generation) module for LearnAI.
Handles document ingestion, embedding, and retrieval using MongoDB Atlas Vector Search.
"""

from .config import get_rag_config
from .ingest_data import ingest_document, create_vector_index
from .retrieve_data import get_query_results
from .generate_response import generate_response

__all__ = [
    "get_rag_config",
    "ingest_document",
    "create_vector_index",
    "get_query_results",
    "generate_response",
]
