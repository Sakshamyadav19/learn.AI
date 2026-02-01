"""
Simple test to verify post RAG integration by directly checking MongoDB.
"""

import os
import sys
from dotenv import load_dotenv
from bson import ObjectId

# Load environment variables
load_dotenv()

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mongodb import get_mongo, init_mongodb

def test_post_rag_flow():
    """Test the post RAG integration by checking MongoDB collections."""
    
    print("=" * 60)
    print("Testing Post → RAG Integration (MongoDB Check)")
    print("=" * 60)
    
    # Initialize MongoDB
    init_mongodb()
    mongo = get_mongo()
    
    # Step 1: Check if any users exist
    print("\n1. Checking for existing users...")
    users = list(mongo.users.find().limit(5))
    
    if not users:
        print("❌ No users found. Please create a user first via signup.")
        return False
    
    print(f"✅ Found {len(users)} user(s)")
    for user in users:
        print(f"   - {user.get('email')} (ID: {user['_id']})")
    
    # Use the first user for testing
    test_user_id = str(users[0]['_id'])
    test_user_email = users[0].get('email', 'unknown')
    
    print(f"\n   Using user: {test_user_email} (ID: {test_user_id})")
    
    # Step 2: Check saved_posts
    print("\n2. Checking saved_posts collection...")
    saved_posts = list(mongo.saved_posts.find({"user_id": test_user_id}).sort("saved_at", -1).limit(5))
    
    if saved_posts:
        print(f"✅ Found {len(saved_posts)} saved post(s)")
        for idx, post in enumerate(saved_posts, 1):
            print(f"\n   Post {idx}:")
            print(f"   - ID: {post['_id']}")
            print(f"   - Platform: {post.get('platform', 'N/A')}")
            print(f"   - Content preview: {post.get('content', '')[:60]}...")
            print(f"   - Saved at: {post.get('saved_at')}")
    else:
        print(f"⚠️  No saved posts found for this user")
        print(f"   Save a post via the extension to test the integration")
    
    # Step 3: Check doc_queue for posts
    print("\n3. Checking doc_queue for posts...")
    queue_items = list(mongo.doc_queue.find({
        "user_id": test_user_id,
        "source_type": "post"
    }).sort("created_at", -1).limit(5))
    
    if queue_items:
        print(f"✅ Found {len(queue_items)} post(s) in doc_queue")
        for idx, item in enumerate(queue_items, 1):
            print(f"\n   Queue Item {idx}:")
            print(f"   - ID: {item['_id']}")
            print(f"   - Topic: {item.get('topic', 'N/A')[:50]}...")
            print(f"   - Status: {item.get('status')}")
            print(f"   - Data preview: {item.get('data', '')[:60]}...")
            print(f"   - URLs: {item.get('urls', [])}")
            print(f"   - Created at: {item.get('created_at')}")
            
            # Check if URL was cleaned
            if item.get('data') and 'http' not in item['data']:
                print(f"   ✅ Content cleaned (no URLs)")
            elif item.get('data'):
                print(f"   ⚠️  URLs still present in data")
    else:
        print(f"⚠️  No posts found in doc_queue")
        print(f"   Posts are added to queue when saved via /save/ endpoint")
    
    # Step 4: Check rag_chunks for posts
    print("\n4. Checking rag_chunks for embedded posts...")
    chunks = list(mongo.rag_chunks.find({
        "user_id": test_user_id,
        "source_type": "post"
    }).sort("created_at", -1).limit(5))
    
    if chunks:
        print(f"✅ Found {len(chunks)} embedded chunk(s) from posts")
        for idx, chunk in enumerate(chunks, 1):
            print(f"\n   Chunk {idx}:")
            print(f"   - Text preview: {chunk.get('text', '')[:80]}...")
            print(f"   - Topic: {chunk.get('topic', 'N/A')[:50]}...")
            print(f"   - Embedding size: {len(chunk.get('embedding', []))}")
            print(f"   - Source URLs: {chunk.get('source_urls', [])}")
            print(f"   - Created at: {chunk.get('created_at')}")
    else:
        print(f"⚠️  No embedded chunks from posts found")
        print(f"   Chunks are created by RAG worker. Ensure it's running:")
        print(f"   python -m rag.worker")
    
    # Step 5: Summary
    print("\n" + "=" * 60)
    print("Integration Status Summary:")
    print("=" * 60)
    
    has_posts = len(saved_posts) > 0
    has_queue = len(queue_items) > 0
    has_chunks = len(chunks) > 0
    
    if has_posts:
        print("✅ Posts are being saved to saved_posts collection")
    else:
        print("⚠️  No posts saved yet")
    
    if has_queue:
        print("✅ Posts are being added to doc_queue")
        
        # Check if any are processed
        processed = [item for item in queue_items if item.get('status') == 'completed']
        pending = [item for item in queue_items if item.get('status') == 'pending']
        
        if processed:
            print(f"   - {len(processed)} processed")
        if pending:
            print(f"   - {len(pending)} pending (RAG worker will process)")
    else:
        print("⚠️  No posts in doc_queue yet")
    
    if has_chunks:
        print("✅ Posts are being embedded and stored in rag_chunks")
        print("✅ Integration fully working!")
    else:
        print("⚠️  No embedded chunks yet")
        if has_queue:
            print("   Ensure RAG worker is running: python -m rag.worker")
    
    print("=" * 60)
    
    # Instructions
    if not has_posts:
        print("\n📝 To test the integration:")
        print("1. Save a post via the Chrome extension")
        print("2. Or use curl to POST to /save/ endpoint")
        print("3. Run this script again to see the results")
    
    return True

if __name__ == "__main__":
    try:
        test_post_rag_flow()
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
