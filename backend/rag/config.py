"""
RAG Configuration - MongoDB, Voyage AI, and OpenAI clients for RAG pipeline.
Uses the main app's MongoDB connection (mongodb.get_mongo()) for doc_queue and rag_chunks
so the worker and API share the same database when run as separate processes.
"""

import os
import logging
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)


def _load_dotenv_from_backend():
    """Load .env from backend directory (parent of rag package) so env is set regardless of cwd."""
    try:
        from dotenv import load_dotenv
        load_dotenv()
        _rag_dir = Path(__file__).resolve().parent
        _backend_dir = _rag_dir.parent
        _env_path = _backend_dir / ".env"
        if _env_path.exists():
            load_dotenv(_env_path)
    except Exception:
        pass


# Load .env from backend directory so worker finds MONGODB_URI when run as python -m rag.worker
_load_dotenv_from_backend()


# --- Environment variables (after loading .env) ---
VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# --- Model configuration ---
VOYAGE_MODEL = os.getenv("VOYAGE_EMBEDDING_MODEL", "voyage-4-large")
VOYAGE_EMBED_DIM = 1024  # voyage-3 default dimensions
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# --- Chunking configuration ---
CHUNK_SIZE = 400
CHUNK_OVERLAP = 20


class RAGConfig:
    """
    RAG configuration singleton that holds MongoDB, Voyage AI, and OpenAI clients.
    """

    _instance: Optional["RAGConfig"] = None

    def __init__(self):
        self._voyage_client = None
        self._openai_client = None
        self._initialized = False

    def _init_clients(self):
        """Lazily initialize clients on first access."""
        if self._initialized:
            return

        # Voyage AI
        if VOYAGE_API_KEY:
            try:
                import voyageai
                self._voyage_client = voyageai.Client(api_key=VOYAGE_API_KEY)
                logger.info("RAG: Voyage AI client initialized")
            except ImportError:
                logger.warning("RAG: voyageai not installed. pip install voyageai")
        else:
            logger.warning("RAG: VOYAGE_API_KEY not set")

        # OpenAI
        if OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self._openai_client = OpenAI(api_key=OPENAI_API_KEY)
                logger.info("RAG: OpenAI client initialized")
            except ImportError:
                logger.warning("RAG: openai not installed. pip install openai")
        else:
            logger.warning("RAG: OPENAI_API_KEY not set - RAG generation will be disabled")

        self._initialized = True

    @property
    def voyage_client(self):
        self._init_clients()
        return self._voyage_client

    @property
    def openai_client(self):
        self._init_clients()
        return self._openai_client

    @property
    def rag_chunks(self):
        """Collection for RAG document chunks. Uses main app MongoDB so worker and API share same DB."""
        try:
            from mongodb import get_mongo
            mongo = get_mongo()
            return mongo.rag_chunks if mongo.rag_chunks is not None else None
        except Exception as e:
            logger.debug(f"RAG: could not get rag_chunks: {e}")
            return None

    @property
    def doc_queue(self):
        """Collection for document processing queue. Uses main app MongoDB so worker and API share same DB."""
        try:
            from mongodb import get_mongo
            mongo = get_mongo()
            return mongo.doc_queue if mongo.doc_queue is not None else None
        except Exception as e:
            logger.debug(f"RAG: could not get doc_queue: {e}")
            return None

    @property
    def is_ready(self) -> bool:
        """Check if RAG is ready (MongoDB collections and Voyage available)."""
        self._init_clients()
        return self.doc_queue is not None and self.rag_chunks is not None and self._voyage_client is not None


# --- Singleton instance ---
_rag_config: Optional[RAGConfig] = None


def get_rag_config() -> RAGConfig:
    """Get the singleton RAG configuration instance."""
    global _rag_config
    if _rag_config is None:
        _rag_config = RAGConfig()
    return _rag_config
