"""
MongoDB connection and collections for Learn.AI
Provides get_mongo(), user/saved_posts/doc_queue/integrations CRUD, and UserModel.
"""

import os
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)

try:
    from pymongo import MongoClient
    from pymongo.collection import Collection
    from pymongo.database import Database
    from bson import ObjectId
    import certifi
    HAS_PYMONGO = True
except ImportError:
    HAS_PYMONGO = False
    certifi = None
    MongoClient = None
    Collection = None
    Database = None
    ObjectId = None


@dataclass
class UserModel:
    """Typed user object for auth and API responses."""
    id: str
    email: str
    name: str
    hashed_password: str
    major: Optional[str] = None
    occupation: Optional[str] = None
    portfolio_url: Optional[str] = None
    user_background: Optional[str] = None


class MongoDBClient:
    """
    MongoDB client wrapper. Exposes collections:
    users, saved_posts, doc_queue, rag_chunks, lesson_history, quiz_history, user_integrations
    """

    def __init__(self):
        self._client: Optional[MongoClient] = None
        self._db: Optional[Database] = None
        self._connected = False

        if not HAS_PYMONGO:
            logger.error("pymongo not installed. pip install pymongo")
            return

        uri = os.getenv("MONGODB_URI")
        if not uri:
            logger.warning("MONGODB_URI not set. MongoDB features will be disabled.")
            return

        db_name = os.getenv("MONGODB_DB", "learnai")

        try:
            # Use system CA store (avoids TLSV1_ALERT_INTERNAL_ERROR with Atlas from AWS/App Runner)
            client_kwargs = {"tls": True, "retryWrites": True}

            logger.info("Connecting to MongoDB...")
            self._client = MongoClient(uri, **client_kwargs)
            self._db = self._client[db_name]
            self._client.admin.command("ping")

            self._connected = True
            logger.info(f"Connected to MongoDB database: {db_name}")
            self._setup_indexes()
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def users(self) -> Optional[Collection]:
        return self._db["users"] if self._db is not None else None

    @property
    def saved_posts(self) -> Optional[Collection]:
        return self._db["saved_posts"] if self._db is not None else None

    @property
    def doc_queue(self) -> Optional[Collection]:
        return self._db["doc_queue"] if self._db is not None else None

    @property
    def rag_chunks(self) -> Optional[Collection]:
        return self._db["rag_chunks"] if self._db is not None else None

    @property
    def lesson_history(self) -> Optional[Collection]:
        return self._db["lesson_history"] if self._db is not None else None

    @property
    def quiz_history(self) -> Optional[Collection]:
        return self._db["quiz_history"] if self._db is not None else None

    @property
    def user_integrations(self) -> Optional[Collection]:
        return self._db["user_integrations"] if self._db is not None else None

    def _setup_indexes(self):
        if self._db is None:
            return
        try:
            if self.users is not None:
                self.users.create_index("email", unique=True)
            if self.doc_queue is not None:
                self.doc_queue.create_index([("user_id", 1), ("status", 1)])
                self.doc_queue.create_index("created_at")
            if self.rag_chunks is not None:
                self.rag_chunks.create_index([("user_id", 1)])
            if self.saved_posts is not None:
                self.saved_posts.create_index([("user_id", 1)])
            if self.user_integrations is not None:
                self.user_integrations.create_index(
                    [("user_id", 1), ("provider", 1)],
                    unique=True,
                )
        except Exception as e:
            logger.warning(f"Index setup error: {e}")


_mongo_client: Optional[MongoDBClient] = None


def get_mongo() -> MongoDBClient:
    """Get the singleton MongoDB client."""
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoDBClient()
    return _mongo_client


def init_mongodb():
    """Initialize MongoDB connection at startup."""
    client = get_mongo()
    if client.is_connected:
        logger.info("MongoDB initialized successfully")
    else:
        logger.warning("MongoDB not connected - some features may be unavailable")
    return client


# --- User CRUD ---

def create_user(
    email: str,
    hashed_password: str,
    name: str,
    major: Optional[str] = None,
    occupation: Optional[str] = None,
    portfolio_url: Optional[str] = None,
) -> Optional[UserModel]:
    """Create a new user. Returns UserModel or None."""
    mongo = get_mongo()
    if mongo.users is None:
        return None
    try:
        doc = {
            "email": email.lower().strip(),
            "hashed_password": hashed_password,
            "name": name or "",
            "major": major or "",
            "occupation": occupation or "",
            "portfolio_url": portfolio_url or "",
            "user_background": "",
            "created_at": datetime.utcnow(),
        }
        result = mongo.users.insert_one(doc)
        return UserModel(
            id=str(result.inserted_id),
            email=doc["email"],
            name=doc["name"],
            hashed_password=doc["hashed_password"],
            major=major,
            occupation=occupation,
            portfolio_url=portfolio_url,
            user_background="",
        )
    except Exception as e:
        logger.error(f"create_user failed: {e}")
        return None


def get_user_by_email(email: str) -> Optional[UserModel]:
    """Get user by email. Returns UserModel or None."""
    mongo = get_mongo()
    if mongo.users is None:
        return None
    doc = mongo.users.find_one({"email": email.lower().strip()})
    if not doc:
        return None
    return _doc_to_user_model(doc)


def get_user_by_id(user_id: str) -> Optional[UserModel]:
    """Get user by ID. Returns full profile including user_background, major, occupation."""
    mongo = get_mongo()
    if mongo.users is None:
        return None
    try:
        doc = mongo.users.find_one({"_id": ObjectId(user_id)})
    except Exception:
        return None
    if not doc:
        return None
    return _doc_to_user_model(doc)


def update_user_background(user_id: str, user_background: str) -> bool:
    """Update user_background for a user. Returns True on success."""
    mongo = get_mongo()
    if mongo.users is None:
        return False
    try:
        result = mongo.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"user_background": user_background or "", "updated_at": datetime.utcnow()}},
        )
        return result.modified_count > 0 or result.matched_count > 0
    except Exception as e:
        logger.error(f"update_user_background failed: {e}")
        return False


def _doc_to_user_model(doc: Dict[str, Any]) -> UserModel:
    """Convert MongoDB user doc to UserModel."""
    return UserModel(
        id=str(doc["_id"]),
        email=doc.get("email", ""),
        name=doc.get("name", ""),
        hashed_password=doc.get("hashed_password", ""),
        major=doc.get("major"),
        occupation=doc.get("occupation"),
        portfolio_url=doc.get("portfolio_url") or None,
        user_background=doc.get("user_background") or None,
    )


# --- Saved Posts CRUD ---

def create_saved_post(
    user_id: str,
    platform: Optional[str] = None,
    original_url: Optional[str] = None,
    content: str = "",
    author_name: Optional[str] = None,
    author_handle: Optional[str] = None,
    thread_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Create a saved post. Returns the inserted document or None."""
    mongo = get_mongo()
    if mongo.saved_posts is None:
        return None
    try:
        doc = {
            "user_id": user_id,
            "platform": platform or "",
            "original_url": original_url or "",
            "content": content or "",
            "author_name": author_name or "",
            "author_handle": author_handle or "",
            "thread_id": thread_id or "",
            "saved_at": datetime.utcnow(),
        }
        result = mongo.saved_posts.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc
    except Exception as e:
        logger.error(f"create_saved_post failed: {e}")
        return None


def get_saved_posts_by_user(user_id: str) -> List[Dict[str, Any]]:
    """Get all saved posts for a user."""
    mongo = get_mongo()
    if mongo.saved_posts is None:
        return []
    return list(
        mongo.saved_posts.find({"user_id": user_id}).sort("saved_at", -1)
    )


def get_saved_posts_by_ids(
    user_id: str, post_ids: List[str]
) -> List[Dict[str, Any]]:
    """Get saved posts by IDs that belong to the user."""
    mongo = get_mongo()
    if mongo.saved_posts is None or not post_ids:
        return []
    try:
        oids = [ObjectId(pid) for pid in post_ids if pid]
    except Exception:
        return []
    return list(
        mongo.saved_posts.find(
            {"_id": {"$in": oids}, "user_id": user_id}
        )
    )


def delete_saved_post(user_id: str, post_id: str) -> bool:
    """Delete a saved post if it belongs to the user."""
    mongo = get_mongo()
    if mongo.saved_posts is None:
        return False
    try:
        result = mongo.saved_posts.delete_one(
            {"_id": ObjectId(post_id), "user_id": user_id}
        )
        return result.deleted_count > 0
    except Exception as e:
        logger.error(f"delete_saved_post failed: {e}")
        return False


# --- Doc Queue (RAG) ---

def add_to_doc_queue(
    payload: Dict[str, Any],
    source_type: str = "upload",
) -> Optional[Dict[str, Any]]:
    """Add a document payload to the RAG queue. Returns inserted doc or None."""
    mongo = get_mongo()
    if mongo.doc_queue is None:
        return None
    try:
        doc = {
            "user_id": payload.get("user_id"),
            "topic": payload.get("topic", ""),
            "data": payload.get("data", ""),
            "urls": payload.get("urls") if isinstance(payload.get("urls"), list) else [],
            "status": "pending",
            "source_type": source_type,
            "created_at": datetime.utcnow(),
        }
        result = mongo.doc_queue.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc
    except Exception as e:
        logger.error(f"add_to_doc_queue failed: {e}")
        return None


def get_user_queue_status(user_id: str) -> Dict[str, Any]:
    """Get queue status counts for a user."""
    mongo = get_mongo()
    if mongo.doc_queue is None:
        return {"pending": 0, "processing": 0, "done": 0, "error": 0}
    try:
        pipeline = [
            {"$match": {"user_id": user_id}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        ]
        results = list(mongo.doc_queue.aggregate(pipeline))
        counts = {"pending": 0, "processing": 0, "done": 0, "error": 0}
        for r in results:
            s = r.get("_id", "")
            if s in counts:
                counts[s] = r.get("count", 0)
        return counts
    except Exception as e:
        logger.error(f"get_user_queue_status failed: {e}")
        return {"pending": 0, "processing": 0, "done": 0, "error": 0}


# --- User Integrations ---

def upsert_user_integration(
    user_id: str,
    provider: str,
    access_token: str,
    refresh_token: Optional[str] = None,
    expires_at: Optional[datetime] = None,
) -> bool:
    """Create or update an integration (notion, google_drive)."""
    mongo = get_mongo()
    if mongo.user_integrations is None:
        return False
    try:
        update = {
            "access_token": access_token,
            "updated_at": datetime.utcnow(),
        }
        if refresh_token is not None:
            update["refresh_token"] = refresh_token
        if expires_at is not None:
            update["expires_at"] = expires_at

        mongo.user_integrations.update_one(
            {"user_id": user_id, "provider": provider},
            {"$set": update},
            upsert=True,
        )
        return True
    except Exception as e:
        logger.error(f"upsert_user_integration failed: {e}")
        return False


def get_user_integration(
    user_id: str, provider: str
) -> Optional[Dict[str, Any]]:
    """Get a single integration for a user."""
    mongo = get_mongo()
    if mongo.user_integrations is None:
        return None
    return mongo.user_integrations.find_one(
        {"user_id": user_id, "provider": provider}
    )


def get_user_integrations(user_id: str) -> List[Dict[str, Any]]:
    """Get all integrations for a user."""
    mongo = get_mongo()
    if mongo.user_integrations is None:
        return []
    return list(mongo.user_integrations.find({"user_id": user_id}))


def delete_user_integration(user_id: str, provider: str) -> bool:
    """Delete an integration for a user."""
    mongo = get_mongo()
    if mongo.user_integrations is None:
        return False
    try:
        result = mongo.user_integrations.delete_one(
            {"user_id": user_id, "provider": provider}
        )
        return result.deleted_count > 0
    except Exception as e:
        logger.error(f"delete_user_integration failed: {e}")
        return False


# --- Serialization ---

def serialize_doc(doc: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Convert MongoDB document for JSON (ObjectId -> id, dates to ISO)."""
    if doc is None:
        return {}
    result = dict(doc)
    if "_id" in result:
        result["id"] = str(result.pop("_id"))
    for key in ("saved_at", "created_at", "completed_at", "updated_at"):
        if key in result and result[key]:
            val = result[key]
            result[key] = val.isoformat() if hasattr(val, "isoformat") else val
    if "embedding" in result:
        del result["embedding"]
    if "hashed_password" in result:
        del result["hashed_password"]
    if "access_token" in result:
        del result["access_token"]
    if "refresh_token" in result:
        del result["refresh_token"]
    return result
