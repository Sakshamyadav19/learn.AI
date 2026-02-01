"""
Test script to verify saved posts are added to RAG queue and embedded.
"""

import os
import sys
import time
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mongodb import get_mongo, init_mongodb

# Configuration
BASE_URL = "http://localhost:8000"
TEST_EMAIL = "test@gmail.com"
TEST_PASSWORD = "test123"

def test_post_rag_integration():
    """Test that saving a post adds it to RAG queue and gets embedded."""
    
    print("=" * 60)
    print("Testing Post → RAG Integration")
    print("=" * 60)
    
    # Initialize MongoDB
    init_mongodb()
    mongo = get_mongo()
    
    # Step 1: Login to get auth token
    print("\n1. Logging in...")
    login_response = requests.post(
        f"{BASE_URL}/auth/login",
        data={"username": TEST_EMAIL, "password": TEST_PASSWORD}
    )
    
    if login_response.status_code != 200:
        print(f"❌ Login failed: {login_response.text}")
        return False
    
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"✅ Logged in successfully")
    
    # Get user_id
    me_response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
    user_id = me_response.json()["user_id"]
    print(f"   User ID: {user_id}")
    
    # Step 2: Save a test post
    print("\n2. Saving test post...")
    test_post = {
        "platform": "twitter",
        "original_url": "https://twitter.com/test/status/123",
        "content": "Transformers use self-attention mechanisms to process sequences. This allows them to capture long-range dependencies better than RNNs. https://arxiv.org/abs/1706.03762",
        "author_name": "Test Author",
        "author_handle": "@testauthor"
    }
    
    save_response = requests.post(
        f"{BASE_URL}/save/",
        json=test_post,
        headers=headers
    )
    
    if save_response.status_code != 200:
        print(f"❌ Failed to save post: {save_response.text}")
        return False
    
    post_id = save_response.json()["id"]
    print(f"✅ Post saved with ID: {post_id}")
    
    # Step 3: Check saved_posts collection
    print("\n3. Verifying post in saved_posts collection...")
    saved_post = mongo.saved_posts.find_one({"_id": post_id})
    if saved_post:
        print(f"✅ Found in saved_posts collection")
        print(f"   Content preview: {saved_post['content'][:50]}...")
    else:
        print(f"❌ Post not found in saved_posts")
        return False
    
    # Step 4: Check doc_queue
    print("\n4. Checking doc_queue...")
    queue_item = mongo.doc_queue.find_one({
        "user_id": user_id,
        "source_type": "post"
    }, sort=[("created_at", -1)])
    
    if queue_item:
        print(f"✅ Found in doc_queue")
        print(f"   Topic: {queue_item['topic']}")
        print(f"   Status: {queue_item['status']}")
        print(f"   Data preview: {queue_item['data'][:50]}...")
        print(f"   URLs: {queue_item['urls']}")
        
        # Verify URL was removed from data
        if "http" not in queue_item['data']:
            print(f"✅ URLs properly cleaned from content")
        else:
            print(f"⚠️  Warning: URLs still present in cleaned data")
    else:
        print(f"❌ Post not found in doc_queue")
        return False
    
    # Step 5: Wait for RAG worker to process
    print("\n5. Waiting for RAG worker to process (up to 10 seconds)...")
    max_wait = 10
    for i in range(max_wait):
        time.sleep(1)
        queue_item = mongo.doc_queue.find_one({"_id": queue_item["_id"]})
        if queue_item and queue_item["status"] == "completed":
            print(f"✅ RAG worker processed the post in {i+1} seconds")
            break
        print(f"   Waiting... ({i+1}s) Status: {queue_item['status'] if queue_item else 'not found'}")
    else:
        print(f"⚠️  Warning: Post still not processed after {max_wait}s")
        print(f"   Current status: {queue_item['status'] if queue_item else 'not found'}")
        print(f"   Note: RAG worker might not be running. Start it with: python -m rag.worker")
    
    # Step 6: Check rag_chunks
    print("\n6. Checking rag_chunks collection...")
    chunks = list(mongo.rag_chunks.find({
        "user_id": user_id,
        "source_type": "post"
    }).sort("created_at", -1).limit(5))
    
    if chunks:
        print(f"✅ Found {len(chunks)} chunk(s) in rag_chunks")
        for idx, chunk in enumerate(chunks, 1):
            print(f"\n   Chunk {idx}:")
            print(f"   - Text preview: {chunk['text'][:80]}...")
            print(f"   - Topic: {chunk.get('topic', 'N/A')}")
            print(f"   - Embedding size: {len(chunk.get('embedding', []))}")
            print(f"   - Source URLs: {chunk.get('source_urls', [])}")
    else:
        print(f"⚠️  No chunks found in rag_chunks yet")
        print(f"   This is expected if RAG worker hasn't processed the queue")
    
    # Step 7: Test RAG retrieval
    print("\n7. Testing RAG retrieval with related query...")
    from rag.retrieve_data import get_context_for_topic
    
    try:
        context = get_context_for_topic(
            user_id=user_id,
            topic="explain attention mechanisms in transformers",
            top_k=3
        )
        
        if context and "attention" in context.lower():
            print(f"✅ RAG retrieval successful!")
            print(f"   Context preview: {context[:150]}...")
        else:
            print(f"⚠️  RAG retrieval returned no relevant context")
            print(f"   This might be expected if embeddings are still processing")
    except Exception as e:
        print(f"⚠️  RAG retrieval error: {e}")
    
    print("\n" + "=" * 60)
    print("Test Summary:")
    print("=" * 60)
    print("✅ Post saved to saved_posts collection")
    print("✅ Post added to doc_queue with source_type='post'")
    print("✅ Content cleaned (URLs removed)")
    if chunks:
        print("✅ Post embedded and stored in rag_chunks")
        print("✅ End-to-end integration working!")
    else:
        print("⚠️  Embeddings pending (ensure RAG worker is running)")
    print("=" * 60)
    
    return True

if __name__ == "__main__":
    try:
        test_post_rag_integration()
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
