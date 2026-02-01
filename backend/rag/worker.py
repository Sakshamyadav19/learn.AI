"""
RAG Background Worker - Processes doc_queue and ingests documents into rag_chunks.
Run this as a separate process: python -m rag.worker
"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Optional

from .config import get_rag_config
from .ingest_data import ingest_document, create_vector_index

logger = logging.getLogger(__name__)

# Worker configuration
POLL_INTERVAL = 2  # seconds between queue checks
MAX_BATCH_SIZE = 10  # max items to process per cycle


class RAGWorker:
    """
    Background worker that processes the doc_queue and ingests documents.
    """
    
    def __init__(self):
        self.running = False
        self._config = None
    
    @property
    def config(self):
        if self._config is None:
            self._config = get_rag_config()
        return self._config
    
    def process_queue_item(self, item: dict) -> bool:
        """
        Process a single queue item: ingest the document.
        Item is one payload with user_id, topic, data, urls together.

        Args:
            item: Queue document (payload) with user_id, topic, data, urls

        Returns:
            True if successful, False otherwise
        """
        item_id = item.get("_id")
        user_id = item.get("user_id")
        data = item.get("data")

        if not user_id or not data:
            logger.warning("Invalid queue item: missing user_id or data")
            self._mark_item_done(item_id, error="Missing user_id or data")
            return False

        # Pass the full payload (user_id + topic + data + urls + source_type) to ingest so association is explicit
        payload = {
            "user_id": user_id,
            "topic": item.get("topic"),
            "data": data,
            "urls": item.get("urls") if isinstance(item.get("urls"), list) else [],
            "source_type": item.get("source_type", "upload"),
        }
        logger.info(f"Processing queue item: user_id={user_id}, topic={item.get('topic', '')[:50]}...")

        try:
            self._mark_item_processing(item_id)
            chunks_inserted = ingest_document(payload)
            
            if chunks_inserted > 0:
                logger.info(f"Successfully ingested {chunks_inserted} chunks for user={user_id}")
                self._mark_item_done(item_id)
                return True
            else:
                logger.warning(f"No chunks ingested for queue item")
                self._mark_item_done(item_id, error="No chunks ingested")
                return False
                
        except Exception as e:
            logger.error(f"Failed to process queue item: {e}", exc_info=True)
            self._mark_item_done(item_id, error=str(e))
            return False
    
    def _mark_item_processing(self, item_id) -> None:
        """Mark a queue item as being processed."""
        if self.config.doc_queue is None:
            return
        try:
            self.config.doc_queue.update_one(
                {"_id": item_id},
                {"$set": {"status": "processing", "processing_started_at": datetime.utcnow()}}
            )
        except Exception as e:
            logger.error(f"Failed to mark item as processing: {e}")
    
    def _mark_item_done(self, item_id, error: Optional[str] = None) -> None:
        """Mark a queue item as done (success or error)."""
        if self.config.doc_queue is None:
            return
        try:
            update = {
                "status": "done" if not error else "error",
                "completed_at": datetime.utcnow(),
            }
            if error:
                update["error"] = error
            
            self.config.doc_queue.update_one(
                {"_id": item_id},
                {"$set": update}
            )
        except Exception as e:
            logger.error(f"Failed to mark item as done: {e}")
    
    def process_pending_items(self) -> int:
        """
        Process all pending items in the queue.
        
        Returns:
            Number of items processed
        """
        if self.config.doc_queue is None:
            logger.warning("doc_queue collection not available")
            return 0
        
        # Find pending items
        try:
            pending_items = list(
                self.config.doc_queue.find({"status": "pending"})
                .sort("created_at", 1)
                .limit(MAX_BATCH_SIZE)
            )
        except Exception as e:
            logger.error(f"Failed to fetch pending items: {e}")
            return 0
        
        if not pending_items:
            return 0
        
        logger.info(f"Found {len(pending_items)} pending items to process")
        
        processed = 0
        for item in pending_items:
            if self.process_queue_item(item):
                processed += 1
        
        return processed
    
    def run_once(self) -> int:
        """Run one cycle of queue processing."""
        return self.process_pending_items()
    
    def run(self):
        """
        Run the worker loop indefinitely.
        Polls the queue every POLL_INTERVAL seconds.
        """
        logger.info("Starting RAG worker...")
        self.running = True
        
        # Ensure vector index exists
        logger.info("Checking/creating vector index...")
        create_vector_index()
        
        while self.running:
            try:
                processed = self.process_pending_items()
                if processed > 0:
                    logger.info(f"Processed {processed} items this cycle")
            except Exception as e:
                logger.error(f"Worker cycle error: {e}", exc_info=True)
            
            # Sleep before next poll
            time.sleep(POLL_INTERVAL)
    
    def stop(self):
        """Stop the worker loop."""
        logger.info("Stopping RAG worker...")
        self.running = False


def run_worker():
    """Entry point for running the worker."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    )
    
    worker = RAGWorker()
    
    try:
        worker.run()
    except KeyboardInterrupt:
        worker.stop()
        logger.info("Worker stopped by user")


# For running as a module: python -m rag.worker
if __name__ == "__main__":
    run_worker()
