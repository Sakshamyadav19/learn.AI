"""
Self-learning memory: Voyage AI embeddings + MongoDB Atlas Vector Search.
Stores what the user watched (lesson completions) and how they performed (quiz results),
then retrieves relevant memory for personalized content and quizzes.
Uses MongoDB Atlas Vector Search for efficient similarity search.
"""

import os
import logging
import time
from datetime import datetime
from typing import List, Optional, Dict, Any

from mongodb import get_mongo

logger = logging.getLogger(__name__)

# Optional deps: fail gracefully if not installed
try:
    import voyageai
    HAS_VOYAGE = True
except ImportError:
    HAS_VOYAGE = False
    voyageai = None  # type: ignore

# --- Config ---
VOYAGE_MODEL = os.getenv("VOYAGE_EMBEDDING_MODEL", "voyage-4-large")
EMBED_DIM = 1024  # voyage-3 default
TOP_K_DEFAULT = 5

# Vector index names for lesson and quiz history
LESSON_VECTOR_INDEX = "lesson_vector_index"
QUIZ_VECTOR_INDEX = "quiz_vector_index"


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    """Compute cosine similarity between two embedding vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(x * x for x in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class LearningMemory:
    """
    Learning memory service that stores and retrieves user learning history.
    Uses Voyage AI for embeddings and MongoDB for storage.
    """

    def __init__(self):
        self._voyage_client = None

        if HAS_VOYAGE:
            api_key = os.getenv("VOYAGE_API_KEY")
            if api_key:
                self._voyage_client = voyageai.Client(api_key=api_key)
                logger.info("Voyage AI client initialized")
            else:
                logger.warning("VOYAGE_API_KEY not set. Embeddings will be disabled.")
        else:
            logger.warning("voyageai not installed. pip install voyageai")

    def _embed(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of texts using Voyage AI."""
        if not self._voyage_client or not texts:
            return []
        try:
            result = self._voyage_client.embed(
                texts=texts,
                model=VOYAGE_MODEL,
                input_type="document",
            )
            return result.embeddings
        except Exception as e:
            logger.warning(f"Voyage embed failed: {e}")
            return []

    def _embed_one(self, text: str) -> Optional[List[float]]:
        """Embed a single text string."""
        emb = self._embed([text])
        return emb[0] if emb else None

    def store_lesson_completion(
        self,
        user_id: str,
        topic: str,
        summary: Optional[str] = None,
    ) -> bool:
        """
        Record that the user completed a lesson (what they watched).
        
        Args:
            user_id: User's ID (MongoDB ObjectId as string)
            topic: Lesson topic
            summary: Optional summary of the lesson content
        
        Returns:
            True if successful, False otherwise
        """
        mongo = get_mongo()
        if mongo.lesson_history is None:
            return False

        text_to_embed = f"{topic}. {summary or ''}".strip()
        embedding = self._embed_one(text_to_embed)

        doc = {
            "user_id": user_id,
            "topic": topic,
            "summary": summary or "",
            "embedding": embedding,
            "completed_at": datetime.utcnow(),
        }

        try:
            mongo.lesson_history.insert_one(doc)
            logger.info(f"Stored lesson completion for user={user_id} topic={topic}")
            return True
        except Exception as e:
            logger.warning(f"Store lesson failed: {e}")
            return False

    def store_quiz_result(
        self,
        user_id: str,
        topic: str,
        score: int,
        total: int,
        wrong_questions: List[Dict[str, Any]],
    ) -> bool:
        """
        Record quiz result. 
        
        Args:
            user_id: User's ID
            topic: Quiz topic
            score: Number of correct answers
            total: Total number of questions
            wrong_questions: List of {question, correct_answer, user_answer} for wrong answers
        
        Returns:
            True if successful, False otherwise
        """
        mongo = get_mongo()
        if mongo.quiz_history is None:
            return False

        # Embed topic + weak areas (wrong Q&A) for retrieval
        weak_text = topic
        if wrong_questions:
            parts = [topic]
            for w in wrong_questions[:10]:
                q = w.get("question", "")
                a = w.get("correct_answer", "")
                parts.append(f"Struggled: Q: {q} Correct: {a}")
            weak_text = " ".join(parts)

        embedding = self._embed_one(weak_text)

        doc = {
            "user_id": user_id,
            "topic": topic,
            "score": score,
            "total": total,
            "wrong_questions": wrong_questions,
            "embedding": embedding,
            "completed_at": datetime.utcnow(),
        }

        try:
            mongo.quiz_history.insert_one(doc)
            logger.info(f"Stored quiz result for user={user_id} topic={topic} score={score}/{total}")
            return True
        except Exception as e:
            logger.warning(f"Store quiz failed: {e}")
            return False

    def get_relevant_memory(
        self,
        user_id: str,
        query: str,
        top_k: int = TOP_K_DEFAULT,
        include_lessons: bool = True,
        include_quizzes: bool = True,
    ) -> str:
        """
        Vector-search user's lesson and quiz history using MongoDB Atlas Vector Search.
        Falls back to in-memory cosine similarity if vector search is not available.
        
        Args:
            user_id: User's ID
            query: Topic or question to find relevant memory for
            top_k: Number of top results to include
            include_lessons: Whether to search lesson history
            include_quizzes: Whether to search quiz history
        
        Returns:
            A single string summary for use as learning_memory_context in prompts
        """
        mongo = get_mongo()
        if not self._voyage_client or mongo.lesson_history is None or mongo.quiz_history is None:
            return ""

        query_emb = self._embed_one(query)
        if not query_emb:
            return ""

        parts: List[str] = []
        seen_topics = set()

        if include_lessons:
            lessons = self._vector_search_lessons(user_id, query_emb, top_k)
            for doc in lessons:
                score = doc.get("score", 0)
                if score < 0.3:
                    continue
                t = (doc.get("topic") or "").strip()
                if t and t.lower() not in seen_topics:
                    seen_topics.add(t.lower())
                    s = doc.get("summary") or ""
                    parts.append(f"Previously learned: {t}. {s[:200]}")

        if include_quizzes:
            quizzes = self._vector_search_quizzes(user_id, query_emb, top_k)
            for doc in quizzes:
                score = doc.get("score", 0)
                if score < 0.3:
                    continue
                t = (doc.get("topic") or "").strip()
                quiz_score = doc.get("quiz_score", 0)
                total = doc.get("total", 1)
                wrong = doc.get("wrong_questions") or []
                line = f"Quiz on '{t}': score {quiz_score}/{total}."
                if wrong:
                    line += " Struggled with: " + "; ".join(
                        (w.get("question") or "")[:80] for w in wrong[:3]
                    )
                # Only add if topic not already seen
                if t.lower() not in seen_topics:
                    seen_topics.add(t.lower())
                    parts.append(line)

        if not parts:
            return ""
        return "LEARNING MEMORY (use to personalize content and difficulty):\n" + "\n".join(parts)

    def _vector_search_lessons(
        self, 
        user_id: str, 
        query_embedding: List[float], 
        limit: int
    ) -> List[Dict[str, Any]]:
        """
        Search lesson history using MongoDB Atlas Vector Search.
        Falls back to in-memory cosine similarity if vector search fails.
        """
        mongo = get_mongo()
        if mongo.lesson_history is None:
            return []
        
        # Try Atlas Vector Search first
        try:
            pipeline = [
                {
                    "$vectorSearch": {
                        "index": LESSON_VECTOR_INDEX,
                        "queryVector": query_embedding,
                        "path": "embedding",
                        "filter": {"user_id": user_id},
                        "numCandidates": limit * 10,
                        "limit": limit,
                    }
                },
                {
                    "$project": {
                        "_id": 0,
                        "topic": 1,
                        "summary": 1,
                        "completed_at": 1,
                        "score": {"$meta": "vectorSearchScore"},
                    }
                },
            ]
            results = list(mongo.lesson_history.aggregate(pipeline))
            if results:
                return results
        except Exception as e:
            logger.debug(f"Vector search for lessons failed, using fallback: {e}")
        
        # Fallback: in-memory cosine similarity
        return self._fallback_search_lessons(user_id, query_embedding, limit)

    def _fallback_search_lessons(
        self, 
        user_id: str, 
        query_embedding: List[float], 
        limit: int
    ) -> List[Dict[str, Any]]:
        """Fallback search using in-memory cosine similarity."""
        mongo = get_mongo()
        if mongo.lesson_history is None:
            return []
        
        cursor = mongo.lesson_history.find({"user_id": user_id}).limit(200)
        lessons = list(cursor)
        
        if not lessons:
            return []
        
        scored = []
        for doc in lessons:
            emb = doc.get("embedding")
            if emb:
                sim = _cosine_similarity(query_embedding, emb)
                scored.append({
                    "topic": doc.get("topic", ""),
                    "summary": doc.get("summary", ""),
                    "completed_at": doc.get("completed_at"),
                    "score": sim,
                })
        
        scored.sort(key=lambda x: -x["score"])
        return scored[:limit]

    def _vector_search_quizzes(
        self, 
        user_id: str, 
        query_embedding: List[float], 
        limit: int
    ) -> List[Dict[str, Any]]:
        """
        Search quiz history using MongoDB Atlas Vector Search.
        Falls back to in-memory cosine similarity if vector search fails.
        """
        mongo = get_mongo()
        if mongo.quiz_history is None:
            return []
        
        # Try Atlas Vector Search first
        try:
            pipeline = [
                {
                    "$vectorSearch": {
                        "index": QUIZ_VECTOR_INDEX,
                        "queryVector": query_embedding,
                        "path": "embedding",
                        "filter": {"user_id": user_id},
                        "numCandidates": limit * 10,
                        "limit": limit,
                    }
                },
                {
                    "$project": {
                        "_id": 0,
                        "topic": 1,
                        "quiz_score": "$score",
                        "total": 1,
                        "wrong_questions": 1,
                        "completed_at": 1,
                        "score": {"$meta": "vectorSearchScore"},
                    }
                },
            ]
            results = list(mongo.quiz_history.aggregate(pipeline))
            if results:
                return results
        except Exception as e:
            logger.debug(f"Vector search for quizzes failed, using fallback: {e}")
        
        # Fallback: in-memory cosine similarity
        return self._fallback_search_quizzes(user_id, query_embedding, limit)

    def _fallback_search_quizzes(
        self, 
        user_id: str, 
        query_embedding: List[float], 
        limit: int
    ) -> List[Dict[str, Any]]:
        """Fallback search using in-memory cosine similarity."""
        mongo = get_mongo()
        if mongo.quiz_history is None:
            return []
        
        cursor = mongo.quiz_history.find({"user_id": user_id}).limit(200)
        quizzes = list(cursor)
        
        if not quizzes:
            return []
        
        scored = []
        for doc in quizzes:
            emb = doc.get("embedding")
            if emb:
                sim = _cosine_similarity(query_embedding, emb)
                scored.append({
                    "topic": doc.get("topic", ""),
                    "quiz_score": doc.get("score", 0),
                    "total": doc.get("total", 1),
                    "wrong_questions": doc.get("wrong_questions", []),
                    "completed_at": doc.get("completed_at"),
                    "score": sim,
                })
        
        scored.sort(key=lambda x: -x["score"])
        return scored[:limit]

    def create_vector_indexes(self) -> bool:
        """
        Create vector search indexes for lesson_history and quiz_history.
        Call this once during setup or when indexes need to be created.
        """
        mongo = get_mongo()
        success = True
        
        # Create lesson_history vector index
        if mongo.lesson_history is not None:
            if not self._create_collection_vector_index(
                mongo.lesson_history, LESSON_VECTOR_INDEX
            ):
                success = False
        
        # Create quiz_history vector index
        if mongo.quiz_history is not None:
            if not self._create_collection_vector_index(
                mongo.quiz_history, QUIZ_VECTOR_INDEX
            ):
                success = False
        
        return success

    def _create_collection_vector_index(self, collection, index_name: str) -> bool:
        """Create a vector search index on a collection."""
        try:
            from pymongo.operations import SearchIndexModel
            
            # Check if index exists
            existing = list(collection.list_search_indexes(index_name))
            if existing:
                logger.info(f"Vector index '{index_name}' already exists")
                return True
            
            # Create the index
            logger.info(f"Creating vector index '{index_name}'...")
            search_index_model = SearchIndexModel(
                definition={
                    "fields": [
                        {
                            "type": "vector",
                            "numDimensions": EMBED_DIM,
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
            
            collection.create_search_index(model=search_index_model)
            logger.info(f"Vector index '{index_name}' created")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create vector index '{index_name}': {e}")
            return False

    def get_weak_topics(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Return topics where the user scored poorly (for review recommendations).
        
        Args:
            user_id: User's ID
            limit: Maximum number of weak topics to return
        
        Returns:
            List of {topic, avg_pct, count} sorted by lowest average percentage first
        """
        mongo = get_mongo()
        if mongo.quiz_history is None:
            return []

        cursor = (
            mongo.quiz_history.find({"user_id": user_id})
            .sort("completed_at", -1)
            .limit(100)
        )

        by_topic: Dict[str, Dict[str, Any]] = {}
        for doc in cursor:
            t = (doc.get("topic") or "").strip()
            if not t:
                continue
            score = doc.get("score", 0)
            total = doc.get("total", 1)
            pct = (score / total * 100) if total else 0
            if t not in by_topic:
                by_topic[t] = {"topic": t, "avg_pct": 0, "count": 0, "total_pct": 0}
            by_topic[t]["count"] += 1
            by_topic[t]["total_pct"] += pct

        for t, v in by_topic.items():
            v["avg_pct"] = round(v["total_pct"] / v["count"], 1)
            del v["total_pct"]

        weak = [v for v in by_topic.values() if v["avg_pct"] < 70]
        weak.sort(key=lambda x: x["avg_pct"])
        return weak[:limit]

    def get_lesson_history(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent lesson history for a user."""
        mongo = get_mongo()
        if mongo.lesson_history is None:
            return []

        cursor = (
            mongo.lesson_history.find({"user_id": user_id})
            .sort("completed_at", -1)
            .limit(limit)
        )

        results = []
        for doc in cursor:
            results.append({
                "id": str(doc["_id"]),
                "topic": doc.get("topic", ""),
                "summary": doc.get("summary", ""),
                "completed_at": doc.get("completed_at").isoformat() if doc.get("completed_at") else None,
            })
        return results

    def get_quiz_history(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent quiz history for a user."""
        mongo = get_mongo()
        if mongo.quiz_history is None:
            return []

        cursor = (
            mongo.quiz_history.find({"user_id": user_id})
            .sort("completed_at", -1)
            .limit(limit)
        )

        results = []
        for doc in cursor:
            results.append({
                "id": str(doc["_id"]),
                "topic": doc.get("topic", ""),
                "score": doc.get("score", 0),
                "total": doc.get("total", 0),
                "completed_at": doc.get("completed_at").isoformat() if doc.get("completed_at") else None,
            })
        return results


# --- Singleton instance ---

_learning_memory: Optional[LearningMemory] = None


def get_learning_memory() -> LearningMemory:
    """Get the singleton LearningMemory instance."""
    global _learning_memory
    if _learning_memory is None:
        _learning_memory = LearningMemory()
    return _learning_memory
