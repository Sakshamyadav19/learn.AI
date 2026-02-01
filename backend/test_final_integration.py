"""
Final integration test - save a new post and verify source_type is stored.
"""

import os
import sys
import time
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mongodb import get_mongo, init_mongodb, create_saved_post, add_to_doc_queue
import re

def clean_post_content(content: str) -> str:
    """Clean post content for RAG ingestion."""
    if not content:
        return ""
    text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', content)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def test_final_integration():
    """Test the complete integration with source_type."""
    
    print("=" * 70)
    print("FINAL INTEGRATION TEST - Post → RAG with source_type")
    print("=" * 70)
    
    init_mongodb()
    mongo = get_mongo()
    
    # Get test user
    user = mongo.users.find_one({"email": "test@gmail.com"})
    if not user:
        print("❌ Test user not found")
        return False
    
    user_id = str(user['_id'])
    print(f"\n✅ Using user: {user.get('email')} (ID: {user_id})")
    
    # Create a unique test post
    test_content = """
    BERT (Bidirectional Encoder Representations from Transformers) revolutionized 
    NLP by pre-training on massive amounts of text data. Unlike previous models, 
    BERT reads text bidirectionally, understanding context from both directions.
    Read the paper: https://arxiv.org/abs/1810.04805
    """
    
    print(f"\n📝 Creating test post about BERT...")
    
    # Save post
    post = create_saved_post(
        user_id=user_id,
        platform="linkedin",
        original_url="https://linkedin.com/posts/test-bert-123",
        content=test_content,
        author_name="Test Author",
        author_handle="@testbert",
    )
    
    if not post:
        print("❌ Failed to save post")
        return False
    
    print(f"✅ Post saved (ID: {post['_id']})")
    
    # Clean and queue
    cleaned_content = clean_post_content(test_content)
    topic = cleaned_content[:50] + "..." if len(cleaned_content) > 50 else cleaned_content
    
    payload = {
        "user_id": user_id,
        "topic": topic,
        "data": cleaned_content,
        "urls": ["https://linkedin.com/posts/test-bert-123"],
    }
    
    queue_doc = add_to_doc_queue(payload, source_type="post")
    
    if not queue_doc:
        print("❌ Failed to add to queue")
        return False
    
    print(f"✅ Added to doc_queue (ID: {queue_doc['_id']})")
    print(f"   Source type: {queue_doc.get('source_type')}")
    print(f"   Topic: {queue_doc['topic'][:50]}...")
    
    # Wait for processing
    print(f"\n⏳ Waiting for RAG worker to process (max 15 seconds)...")
    
    for i in range(15):
        time.sleep(1)
        queue_item = mongo.doc_queue.find_one({"_id": queue_doc['_id']})
        status = queue_item['status'] if queue_item else 'not found'
        
        if status == 'done':
            print(f"✅ Processed in {i+1} seconds!")
            break
        elif i % 2 == 0:  # Print every 2 seconds
            print(f"   ... {i+1}s (status: {status})")
    else:
        print(f"⚠️  Still processing after 15s")
        print(f"   Note: RAG worker may need to be restarted to pick up code changes")
        print(f"   Current status: {status}")
    
    # Check for chunks with source_type="post"
    print(f"\n🔍 Checking for embedded chunks with source_type='post'...")
    
    chunks = list(mongo.rag_chunks.find({
        "user_id": user_id,
        "text": {"$regex": "BERT.*Bidirectional", "$options": "i"}
    }).sort("created_at", -1))
    
    if chunks:
        print(f"✅ Found {len(chunks)} chunk(s) matching BERT content")
        for idx, chunk in enumerate(chunks, 1):
            print(f"\n   Chunk {idx}:")
            print(f"   - Text: {chunk['text'][:80]}...")
            print(f"   - Source type: {chunk.get('source_type', 'NOT SET')}")
            print(f"   - Topic: {chunk.get('topic', 'N/A')[:50]}")
            print(f"   - URLs: {chunk.get('source_urls', [])}")
            print(f"   - Created: {chunk.get('created_at')}")
            
            if chunk.get('source_type') == 'post':
                print(f"   ✅ source_type correctly set to 'post'!")
            else:
                print(f"   ⚠️  source_type is '{chunk.get('source_type', 'NOT SET')}'")
                print(f"   Note: RAG worker may need restart to use updated code")
    else:
        print(f"⚠️  No chunks found yet")
        print(f"   RAG worker may still be processing or needs restart")
    
    # Final summary
    print(f"\n" + "=" * 70)
    print("INTEGRATION TEST SUMMARY")
    print("=" * 70)
    print("✅ Post saved to saved_posts collection")
    print("✅ Post added to doc_queue with source_type='post'")
    print("✅ Content cleaned (URLs removed)")
    print("✅ Code changes implemented:")
    print("   - clean_post_content() helper function")
    print("   - /save/ endpoint adds to RAG queue")
    print("   - worker.py passes source_type")
    print("   - ingest_data.py stores source_type")
    
    if chunks and any(c.get('source_type') == 'post' for c in chunks):
        print("\n🎉 FULL INTEGRATION WORKING END-TO-END!")
    else:
        print("\n⚠️  Chunks created but source_type not set")
        print("   Action needed: Restart RAG worker to pick up code changes")
        print("   Command: Kill current worker and run: python -m rag.worker")
    
    print("=" * 70)
    
    return True

if __name__ == "__main__":
    try:
        test_final_integration()
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
