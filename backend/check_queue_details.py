"""Check queue item details and rag_chunks."""

import os
import sys
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mongodb import get_mongo, init_mongodb

init_mongodb()
mongo = get_mongo()

# Find the most recent queue item
queue_item = mongo.doc_queue.find_one(
    {"source_type": "post"},
    sort=[("created_at", -1)]
)

if queue_item:
    print("Queue Item Details:")
    print(f"  ID: {queue_item['_id']}")
    print(f"  User ID: {queue_item.get('user_id')}")
    print(f"  Status: {queue_item.get('status')}")
    print(f"  Error: {queue_item.get('error', 'None')}")
    print(f"  Topic: {queue_item.get('topic')}")
    print(f"  Data length: {len(queue_item.get('data', ''))}")
    print(f"  URLs: {queue_item.get('urls')}")
    print()
    
    user_id = queue_item.get('user_id')
    
    # Check all rag_chunks for this user
    print(f"All rag_chunks for user {user_id}:")
    chunks = list(mongo.rag_chunks.find({"user_id": user_id}).sort("created_at", -1))
    print(f"  Total chunks: {len(chunks)}")
    
    if chunks:
        for idx, chunk in enumerate(chunks[:5], 1):
            print(f"\n  Chunk {idx}:")
            print(f"    Source type: {chunk.get('source_type', 'N/A')}")
            print(f"    Text: {chunk.get('text', '')[:80]}...")
            print(f"    Topic: {chunk.get('topic', 'N/A')[:50]}")
            print(f"    Created: {chunk.get('created_at')}")
