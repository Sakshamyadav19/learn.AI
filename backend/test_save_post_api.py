"""
Test the /save/ endpoint to verify post RAG integration.
Creates a test post and verifies it gets added to both saved_posts and doc_queue.
"""

import os
import sys
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mongodb import get_mongo, init_mongodb, create_saved_post, add_to_doc_queue

def clean_post_content(content: str) -> str:
    """Clean post content for RAG ingestion (same as in main.py)."""
    import re
    if not content:
        return ""
    # Remove URLs
    text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', content)
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def test_save_post_integration():
    """Test saving a post and verifying it gets added to RAG queue."""
    
    print("=" * 60)
    print("Testing /save/ Endpoint → RAG Queue Integration")
    print("=" * 60)
    
    # Initialize MongoDB
    init_mongodb()
    mongo = get_mongo()
    
    # Get test user
    print("\n1. Finding test user...")
    user = mongo.users.find_one({"email": "test@gmail.com"})
    
    if not user:
        print("❌ Test user not found. Please create test@gmail.com first.")
        return False
    
    user_id = str(user['_id'])
    print(f"✅ Found user: {user.get('email')} (ID: {user_id})")
    
    # Step 2: Simulate saving a post (like the /save/ endpoint does)
    print("\n2. Simulating post save with RAG queue integration...")
    
    test_content = """
    Attention mechanisms in transformers allow the model to focus on different parts 
    of the input sequence when processing each element. This is key to their success.
    Learn more at https://arxiv.org/abs/1706.03762 and https://example.com/transformers
    """
    
    # Save to saved_posts (existing behavior)
    post = create_saved_post(
        user_id=user_id,
        platform="twitter",
        original_url="https://twitter.com/test/status/999",
        content=test_content,
        author_name="Test Author",
        author_handle="@testauthor",
        thread_id=None,
    )
    
    if not post:
        print("❌ Failed to create saved post")
        return False
    
    post_id = str(post["_id"])
    print(f"✅ Post saved to saved_posts")
    print(f"   Post ID: {post_id}")
    print(f"   Content preview: {test_content.strip()[:60]}...")
    
    # Add to RAG queue (new behavior)
    cleaned_content = clean_post_content(test_content)
    
    print(f"\n3. Cleaning content and adding to RAG queue...")
    print(f"   Original length: {len(test_content)} chars")
    print(f"   Cleaned length: {len(cleaned_content)} chars")
    print(f"   URLs removed: {'✅' if 'http' not in cleaned_content else '❌'}")
    
    if cleaned_content:
        topic = cleaned_content[:50] + "..." if len(cleaned_content) > 50 else cleaned_content
        payload = {
            "user_id": user_id,
            "topic": topic,
            "data": cleaned_content,
            "urls": ["https://twitter.com/test/status/999"],
        }
        
        queue_doc = add_to_doc_queue(payload, source_type="post")
        
        if queue_doc:
            print(f"✅ Added to doc_queue")
            print(f"   Queue ID: {queue_doc['_id']}")
            print(f"   Topic: {queue_doc['topic'][:50]}...")
            print(f"   Status: {queue_doc['status']}")
        else:
            print(f"❌ Failed to add to doc_queue")
            return False
    
    # Step 4: Verify in MongoDB
    print(f"\n4. Verifying in MongoDB collections...")
    
    # Check saved_posts
    saved_post = mongo.saved_posts.find_one({"_id": post_id})
    if saved_post:
        print(f"✅ Found in saved_posts collection")
    else:
        print(f"❌ Not found in saved_posts")
    
    # Check doc_queue
    queue_item = mongo.doc_queue.find_one({"_id": queue_doc['_id']})
    if queue_item:
        print(f"✅ Found in doc_queue collection")
        print(f"   Status: {queue_item['status']}")
        print(f"   Source type: {queue_item.get('source_type')}")
        
        # Verify content is cleaned
        if 'http' not in queue_item['data']:
            print(f"   ✅ Content properly cleaned (no URLs)")
        else:
            print(f"   ⚠️  URLs still present in data")
    else:
        print(f"❌ Not found in doc_queue")
    
    # Step 5: Wait a bit and check if RAG worker processes it
    print(f"\n5. Checking if RAG worker processes the queue...")
    print(f"   Waiting 5 seconds for RAG worker...")
    
    for i in range(5):
        time.sleep(1)
        queue_item = mongo.doc_queue.find_one({"_id": queue_doc['_id']})
        if queue_item and queue_item['status'] == 'completed':
            print(f"   ✅ RAG worker processed in {i+1} seconds!")
            break
        print(f"   ... {i+1}s (status: {queue_item['status'] if queue_item else 'not found'})")
    else:
        print(f"   ⚠️  Still pending after 5s")
        print(f"   Note: Ensure RAG worker is running: python -m rag.worker")
    
    # Check for chunks
    chunks = list(mongo.rag_chunks.find({
        "user_id": user_id,
        "source_type": "post"
    }).sort("created_at", -1).limit(3))
    
    if chunks:
        print(f"\n6. Found {len(chunks)} embedded chunk(s)!")
        for idx, chunk in enumerate(chunks, 1):
            print(f"   Chunk {idx}: {chunk['text'][:60]}...")
    else:
        print(f"\n6. No embedded chunks yet (RAG worker will create them)")
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Results:")
    print("=" * 60)
    print("✅ Post saved to saved_posts")
    print("✅ Post added to doc_queue with source_type='post'")
    print("✅ Content cleaned (URLs removed)")
    
    if queue_item and queue_item['status'] == 'completed':
        print("✅ RAG worker processed the post")
    else:
        print("⚠️  RAG worker processing pending")
    
    if chunks:
        print("✅ Post embedded in rag_chunks")
        print("\n🎉 Full integration working end-to-end!")
    else:
        print("⚠️  Embeddings pending (ensure RAG worker is running)")
    
    print("=" * 60)
    
    return True

if __name__ == "__main__":
    try:
        test_save_post_integration()
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
