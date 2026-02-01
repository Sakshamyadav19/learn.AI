"""
FastAPI Backend for Learn.AI Lesson Generation
Uses Grok (via OpenRouter) + ElevenLabs + MongoDB
"""

import asyncio
import os
import re
import logging
from typing import Optional, List
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Depends, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from orchestrator import ContentOrchestrator
from mongodb import (
    init_mongodb,
    get_mongo,
    create_user,
    get_user_by_email,
    get_user_by_id,
    update_user_background,
    create_saved_post,
    get_saved_posts_by_user,
    delete_saved_post,
    add_to_doc_queue,
    get_user_queue_status,
    upsert_user_integration,
    get_user_integration,
    get_user_integrations,
    delete_user_integration,
    serialize_doc,
    UserModel,
)
from rag.retrieve_data import get_context_for_topic
from learning_memory import get_learning_memory
from reducto_client import get_reducto_client
from firecrawl_client import get_firecrawl_client
from mcp_client import get_mcp_client
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    get_optional_user,
)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Initialize clients
orchestrator = ContentOrchestrator()

# Initialize FastAPI app
app = FastAPI(
    title="Learn.AI Backend API",
    description="Backend API for lesson generation (Grok + MongoDB)",
    version="3.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600,
)

# --- DB startup ---

@app.on_event("startup")
def on_startup():
    init_mongodb()
    logger.info("MongoDB initialized")

# --- Helper Functions ---

def clean_post_content(content: str) -> str:
    """Clean post content for RAG ingestion by removing URLs and normalizing whitespace."""
    if not content:
        return ""
    # Remove URLs
    text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', content)
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

# --- Request/Response Models ---

class GenerateLessonRequest(BaseModel):
    userInput: str
    user_id: Optional[str] = None
    use_notion: Optional[bool] = False
    use_drive: Optional[bool] = False

class LessonSegment(BaseModel):
    segment_id: int
    imageUrl: Optional[str] = None
    audioBase64: Optional[str] = None
    narration: str
    duration: Optional[int] = 10

class LessonDataResponse(BaseModel):
    topic: str
    segments: List[LessonSegment]


class GenericResponse(BaseModel):
    success: bool
    message: str

# --- Learning Memory Request Models ---

class LessonCompleteRequest(BaseModel):
    topic: str
    summary: Optional[str] = None

class WrongQuestion(BaseModel):
    question: str
    correct_answer: str
    user_answer: str

class QuizSubmitRequest(BaseModel):
    topic: str
    score: int
    total: int
    wrong_questions: List[WrongQuestion] = []

class SignupRequest(BaseModel):
    email: str
    password: str
    name: str
    major: Optional[str] = None
    occupation: Optional[str] = None
    portfolio_url: Optional[str] = None

class SavePostRequest(BaseModel):
    platform: Optional[str] = None
    original_url: Optional[str] = None
    content: str
    author_name: Optional[str] = None
    author_handle: Optional[str] = None
    thread_id: Optional[str] = None

# --- Auth Endpoints ---

@app.post("/auth/signup")
async def signup(body: SignupRequest):
    """Create a new user account and return a JWT."""
    existing = get_user_by_email(body.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = create_user(
        email=body.email,
        hashed_password=hash_password(body.password),
        name=body.name,
        major=body.major,
        occupation=body.occupation,
        portfolio_url=body.portfolio_url,
    )

    if not user:
        raise HTTPException(status_code=500, detail="Failed to create user")

    if body.portfolio_url and body.portfolio_url.strip():
        async def _scrape_and_store_background():
            try:
                firecrawl = get_firecrawl_client()
                if firecrawl.is_available:
                    bg = await firecrawl.scrape_for_user_background(body.portfolio_url.strip())
                    if bg:
                        update_user_background(user.id, bg)
                        logger.info(f"Stored user_background from portfolio for user={user.id}")
            except Exception as e:
                logger.warning(f"Portfolio scrape failed (non-critical): {e}")

        asyncio.create_task(_scrape_and_store_background())

    token = create_access_token(sub=user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": user.id,
        "email": user.email,
        "name": user.name,
    }


@app.post("/auth/login")
async def login(form: OAuth2PasswordRequestForm = Depends()):
    """Authenticate with email (as username) + password, returns JWT."""
    user = get_user_by_email(form.username)
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(sub=user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": user.id,
        "email": user.email,
        "name": user.name,
    }


@app.get("/auth/me")
async def auth_me(current_user: UserModel = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return {
        "user_id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
    }

# --- Saved Posts Endpoints ---

@app.post("/save/")
async def save_post(body: SavePostRequest, current_user: UserModel = Depends(get_current_user)):
    """Save a post and add to RAG queue for embedding."""
    # 1. Save to saved_posts collection
    post = create_saved_post(
        user_id=current_user.id,
        platform=body.platform,
        original_url=body.original_url,
        content=body.content,
        author_name=body.author_name,
        author_handle=body.author_handle,
        thread_id=body.thread_id,
    )

    if not post:
        raise HTTPException(status_code=500, detail="Failed to save post")

    # 2. Add to RAG queue for embedding
    cleaned_content = clean_post_content(body.content)
    if cleaned_content:  # Only queue if there's actual content
        topic = cleaned_content[:50] + "..." if len(cleaned_content) > 50 else cleaned_content
        payload = {
            "user_id": current_user.id,
            "topic": topic,
            "data": cleaned_content,
            "urls": [body.original_url] if body.original_url else [],
        }
        add_to_doc_queue(payload, source_type="post")
        logger.info(f"Added post to RAG queue: user={current_user.id}, topic={topic[:30]}")

    return {"id": str(post["_id"]), "saved_at": post["saved_at"].isoformat()}


@app.get("/saved-posts")
async def get_saved_posts(current_user: UserModel = Depends(get_current_user)):
    """Return all saved posts for the authenticated user."""
    posts = get_saved_posts_by_user(current_user.id)
    return [serialize_doc(p) for p in posts]


@app.delete("/saved-posts/{post_id}")
async def delete_saved_post_endpoint(post_id: str, current_user: UserModel = Depends(get_current_user)):
    """Delete a saved post if it belongs to the authenticated user."""
    success = delete_saved_post(current_user.id, post_id)
    if not success:
        raise HTTPException(status_code=404, detail="Post not found")
    return {"success": True}

# --- Learning Memory Endpoints ---

@app.post("/lesson/complete", response_model=GenericResponse)
async def lesson_complete(request: LessonCompleteRequest, current_user: UserModel = Depends(get_current_user)):
    """
    Record that the user completed a lesson.
    Stores in learning memory for future personalization.
    """
    logger.info(f"Recording lesson completion for user={current_user.email} topic={request.topic}")
    
    learning_memory = get_learning_memory()
    success = learning_memory.store_lesson_completion(
        user_id=current_user.id,
        topic=request.topic,
        summary=request.summary,
    )
    
    if success:
        return GenericResponse(success=True, message="Lesson completion recorded")
    else:
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "Failed to record lesson completion"}
        )


@app.post("/quiz/submit", response_model=GenericResponse)
async def quiz_submit(request: QuizSubmitRequest, current_user: UserModel = Depends(get_current_user)):
    """
    Record quiz results for learning memory.
    Stores score and wrong answers for future personalization.
    """
    logger.info(f"Recording quiz result for user={current_user.email} topic={request.topic} score={request.score}/{request.total}")
    
    learning_memory = get_learning_memory()
    wrong_questions = [
        {
            "question": wq.question,
            "correct_answer": wq.correct_answer,
            "user_answer": wq.user_answer,
        }
        for wq in request.wrong_questions
    ]
    
    success = learning_memory.store_quiz_result(
        user_id=current_user.id,
        topic=request.topic,
        score=request.score,
        total=request.total,
        wrong_questions=wrong_questions,
    )
    
    if success:
        return GenericResponse(success=True, message="Quiz result recorded")
    else:
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "Failed to record quiz result"}
        )


@app.get("/learning/weak-topics")
async def get_weak_topics(current_user: UserModel = Depends(get_current_user)):
    """Get topics where the user performed poorly on quizzes."""
    learning_memory = get_learning_memory()
    weak_topics = learning_memory.get_weak_topics(current_user.id)
    return {"weak_topics": weak_topics}


@app.get("/learning/history")
async def get_learning_history(current_user: UserModel = Depends(get_current_user)):
    """Get user's lesson and quiz history."""
    learning_memory = get_learning_memory()
    lessons = learning_memory.get_lesson_history(current_user.id)
    quizzes = learning_memory.get_quiz_history(current_user.id)
    return {"lessons": lessons, "quizzes": quizzes}

# --- Document Upload Endpoints (RAG Pipeline) ---

class SourceUrlRequest(BaseModel):
    url: str
    topic: Optional[str] = None


@app.post("/sources/batch-upload")
async def batch_upload_sources(
    files: List[UploadFile] = File(...),
    current_user: UserModel = Depends(get_current_user),
):
    """
    Upload multiple documents (max 5) to be processed and added to the RAG knowledge base.
    Documents are parsed by Reducto and queued for embedding/ingestion.
    
    Returns immediately with queued count; documents are processed asynchronously.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    if len(files) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 files allowed per upload")
    
    logger.info(f"Batch uploading {len(files)} files for user {current_user.email}")

    # Read all file contents
    file_data = []
    for f in files:
        file_bytes = await f.read()
        if not file_bytes:
            logger.warning(f"Skipping empty file: {f.filename}")
            continue
        if len(file_bytes) > 10 * 1024 * 1024:
            logger.warning(f"Skipping file too large: {f.filename}")
            continue
        file_data.append((file_bytes, f.filename or "unknown", f.content_type))

    if not file_data:
        raise HTTPException(status_code=400, detail="No valid files to process")

    reducto = get_reducto_client()
    if not reducto.is_available:
        raise HTTPException(status_code=503, detail="Document parsing service unavailable")

    # Parse and queue each file as it finishes (stream into doc_queue; RAG worker can start sooner)
    sem = asyncio.Semaphore(5)

    async def parse_and_queue(file_tuple: tuple) -> int:
        file_bytes, filename, mime_type = file_tuple
        async with sem:
            try:
                result = await reducto.parse_document(file_bytes, filename, mime_type)
                if result and result.get("data"):
                    payload = {
                        "user_id": current_user.id,
                        "topic": result.get("topic", filename),
                        "data": result.get("data", ""),
                        "urls": result.get("urls") if isinstance(result.get("urls"), list) else [],
                    }
                    if add_to_doc_queue(payload, source_type="upload"):
                        return 1
            except Exception as e:
                logger.error(f"Batch item failed for {filename}: {e}")
        return 0

    results = await asyncio.gather(*(parse_and_queue(f) for f in file_data))
    queued_count = sum(results)

    if queued_count == 0:
        raise HTTPException(status_code=400, detail="Could not extract content from any documents")

    return {
        "success": True,
        "queued": queued_count,
        "total": len(file_data),
        "message": f"{queued_count} document(s) queued for processing",
    }


@app.post("/sources/url")
async def add_url_source(
    request: SourceUrlRequest,
    current_user: UserModel = Depends(get_current_user),
):
    """
    Add a URL to be scraped and added to the RAG knowledge base.
    Uses Firecrawl to extract content, then queues for embedding.
    """
    logger.info(f"Adding URL source: {request.url} for user {current_user.email}")

    # Scrape URL using Firecrawl
    firecrawl = get_firecrawl_client()
    if not firecrawl.is_available:
        raise HTTPException(status_code=503, detail="URL scraping service unavailable")

    parsed_text = await firecrawl.scrape_url(request.url)

    if not parsed_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract content from URL")

    # Add to doc_queue for RAG ingestion (one payload: user_id + topic + data + urls)
    payload = {
        "user_id": current_user.id,
        "topic": request.topic or request.url,
        "data": parsed_text,
        "urls": [request.url],
    }
    doc = add_to_doc_queue(payload, source_type="url")

    if not doc:
        raise HTTPException(status_code=500, detail="Failed to queue URL for processing")

    return {
        "success": True,
        "queued": 1,
        "message": "URL queued for processing",
    }


@app.get("/sources/status")
async def get_sources_status(
    current_user: UserModel = Depends(get_current_user),
):
    """
    Get the processing status of user's documents in the queue.
    """
    status = get_user_queue_status(current_user.id)
    return status

# --- Integrations (Notion, Google Drive) OAuth Endpoints ---

# OAuth configuration - these should be set in environment
NOTION_CLIENT_ID = os.getenv("NOTION_CLIENT_ID")
NOTION_CLIENT_SECRET = os.getenv("NOTION_CLIENT_SECRET")
NOTION_REDIRECT_URI = os.getenv("NOTION_REDIRECT_URI", "http://localhost:8000/integrations/notion/callback")

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/integrations/drive/callback")


@app.get("/integrations")
async def list_integrations(current_user: UserModel = Depends(get_current_user)):
    """List all connected integrations for the current user."""
    integrations = get_user_integrations(current_user.id)
    return {
        "notion": any(i["provider"] == "notion" for i in integrations),
        "google_drive": any(i["provider"] == "google_drive" for i in integrations),
    }


@app.get("/integrations/notion/connect")
async def notion_connect(current_user: UserModel = Depends(get_current_user)):
    """
    Start Notion OAuth flow. Returns the URL to redirect the user to.
    Frontend should open this URL in a popup or redirect.
    """
    if not NOTION_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Notion OAuth not configured")

    # Notion OAuth URL
    auth_url = (
        f"https://api.notion.com/v1/oauth/authorize"
        f"?client_id={NOTION_CLIENT_ID}"
        f"&response_type=code"
        f"&owner=user"
        f"&redirect_uri={NOTION_REDIRECT_URI}"
        f"&state={current_user.id}"  # Use user ID as state for validation
    )

    return {"auth_url": auth_url}


@app.get("/integrations/notion/callback")
async def notion_callback(code: str, state: str):
    """
    Notion OAuth callback. Exchange code for access token and store.
    Note: state contains the user_id.
    """
    if not NOTION_CLIENT_ID or not NOTION_CLIENT_SECRET:
        raise HTTPException(status_code=503, detail="Notion OAuth not configured")

    user_id = state  # state contains user_id

    try:
        import httpx
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.notion.com/v1/oauth/token",
                auth=(NOTION_CLIENT_ID, NOTION_CLIENT_SECRET),
                json={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": NOTION_REDIRECT_URI,
                },
            )

            if response.status_code != 200:
                logger.error(f"Notion token exchange failed: {response.text}")
                raise HTTPException(status_code=400, detail="Failed to connect Notion")

            data = response.json()
            access_token = data.get("access_token")

            if not access_token:
                raise HTTPException(status_code=400, detail="No access token received")

            # Store the token
            success = upsert_user_integration(
                user_id=user_id,
                provider="notion",
                access_token=access_token,
            )

            if not success:
                raise HTTPException(status_code=500, detail="Failed to save integration")

            # Return HTML that closes the popup and notifies the parent
            return JSONResponse(content={
                "success": True,
                "message": "Notion connected successfully",
            })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Notion callback error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="OAuth callback failed")


@app.delete("/integrations/notion")
async def disconnect_notion(current_user: UserModel = Depends(get_current_user)):
    """Disconnect Notion integration."""
    success = delete_user_integration(current_user.id, "notion")
    return {"success": success}


@app.get("/integrations/drive/connect")
async def drive_connect(current_user: UserModel = Depends(get_current_user)):
    """
    Start Google Drive OAuth flow. Returns the URL to redirect the user to.
    """
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Google OAuth not configured")

    # Google OAuth URL
    scopes = "https://www.googleapis.com/auth/drive.readonly"
    auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={GOOGLE_CLIENT_ID}"
        f"&redirect_uri={GOOGLE_REDIRECT_URI}"
        f"&response_type=code"
        f"&scope={scopes}"
        f"&access_type=offline"
        f"&prompt=consent"
        f"&state={current_user.id}"
    )

    return {"auth_url": auth_url}


@app.get("/integrations/drive/callback")
async def drive_callback(code: str, state: str):
    """
    Google Drive OAuth callback. Exchange code for access token and store.
    """
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=503, detail="Google OAuth not configured")

    user_id = state

    try:
        import httpx
        from datetime import timedelta

        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": GOOGLE_CLIENT_ID,
                    "client_secret": GOOGLE_CLIENT_SECRET,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": GOOGLE_REDIRECT_URI,
                },
            )

            if response.status_code != 200:
                logger.error(f"Google token exchange failed: {response.text}")
                raise HTTPException(status_code=400, detail="Failed to connect Google Drive")

            data = response.json()
            access_token = data.get("access_token")
            refresh_token = data.get("refresh_token")
            expires_in = data.get("expires_in", 3600)

            if not access_token:
                raise HTTPException(status_code=400, detail="No access token received")

            # Calculate expiry time
            from datetime import datetime
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

            # Store the token
            success = upsert_user_integration(
                user_id=user_id,
                provider="google_drive",
                access_token=access_token,
                refresh_token=refresh_token,
                expires_at=expires_at,
            )

            if not success:
                raise HTTPException(status_code=500, detail="Failed to save integration")

            return JSONResponse(content={
                "success": True,
                "message": "Google Drive connected successfully",
            })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Drive callback error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="OAuth callback failed")


@app.delete("/integrations/drive")
async def disconnect_drive(current_user: UserModel = Depends(get_current_user)):
    """Disconnect Google Drive integration."""
    success = delete_user_integration(current_user.id, "google_drive")
    return {"success": success}

# --- Lesson Generation ---

@app.post("/generateLesson", response_model=LessonDataResponse)
async def generate_lesson(request: GenerateLessonRequest, current_user: Optional[UserModel] = Depends(get_optional_user)):
    """
    Generate a lesson using the unified pipeline.
    
    Pipeline:
    1. Extract intent/topic from user input
    2. Retrieve learning memory (what they watched, quiz results)
    3. Retrieve RAG knowledge base (uploaded documents, saved posts)
    4. Fetch content from Notion/Drive if enabled
    5. Assemble knowledge base and generate script
    """
    logger.info(f"Received lesson request: {request.userInput}")

    # Determine user identifier
    user_id = current_user.id if current_user else None

    # Check if we have any additional sources (unified pipeline)
    has_sources = bool(
        request.use_notion or
        request.use_drive or
        user_id  # Always use RAG if user is logged in
    )

    # --- Step 1: Extract intent/topic ---
    intent_data = await orchestrator.extract_intent(request.userInput)
    
    canonical_topic = intent_data.get("topic", request.userInput)
    logger.info(f"Extracted topic: {canonical_topic}")

    # --- Steps 3-6: Parallel context retrieval ---
    async def _get_learning_memory() -> str:
        if not user_id:
            return ""
        try:
            return await asyncio.to_thread(
                get_learning_memory().get_relevant_memory, user_id, canonical_topic
            )
        except Exception as e:
            logger.warning(f"Learning memory failed (non-critical): {e}")
            return ""

    async def _get_rag_context() -> str:
        if not user_id:
            return ""
        try:
            return await asyncio.to_thread(
                get_context_for_topic, canonical_topic, user_id, 5
            )
        except Exception as e:
            logger.warning(f"RAG retrieval failed (non-critical): {e}")
            return ""

    async def _get_notion() -> str:
        if not user_id or not request.use_notion:
            return ""
        mcp = get_mcp_client()
        if not mcp.notion_available:
            return ""
        try:
            return await mcp.get_notion_content_for_topic(user_id, canonical_topic)
        except Exception as e:
            logger.warning(f"Notion fetch failed (non-critical): {e}")
            return ""

    async def _get_drive() -> str:
        if not user_id or not request.use_drive:
            return ""
        mcp = get_mcp_client()
        if not mcp.drive_available:
            return ""
        try:
            return await mcp.get_drive_content_for_topic(user_id, canonical_topic)
        except Exception as e:
            logger.warning(f"Drive fetch failed (non-critical): {e}")
            return ""

    (
        learning_memory_text,
        rag_context,
        notion_text,
        drive_text,
    ) = await asyncio.gather(
        _get_learning_memory(),
        _get_rag_context(),
        _get_notion(),
        _get_drive(),
    )
    logger.info(
        f"Context lengths - learning: {len(learning_memory_text)}, RAG: {len(rag_context)}, "
        f"Notion: {len(notion_text)}, Drive: {len(drive_text)}"
    )

    # --- Step 7: Assemble knowledge base ---
    knowledge_base_parts = []
    
    if learning_memory_text:
        knowledge_base_parts.append(f"LEARNING MEMORY:\n{learning_memory_text}")
    
    if user_id:
        user_profile = get_user_by_id(user_id)
        if user_profile and (user_profile.user_background or user_profile.major or user_profile.occupation):
            parts = []
            if user_profile.user_background:
                parts.append(user_profile.user_background)
            if user_profile.major:
                parts.append(f"Major: {user_profile.major}")
            if user_profile.occupation:
                parts.append(f"Occupation: {user_profile.occupation}")
            if parts:
                knowledge_base_parts.append(f"USER BACKGROUND:\n" + "\n".join(parts))
    
    if rag_context:
        knowledge_base_parts.append(rag_context)  # Already formatted as "UPLOADED DOCUMENTS:\n..."
    
    if notion_text:
        knowledge_base_parts.append(f"STUDENT'S NOTION NOTES:\n{notion_text}")
    
    if drive_text:
        knowledge_base_parts.append(f"STUDENT'S DRIVE FILES:\n{drive_text}")

    knowledge_base = "\n\n---\n\n".join(knowledge_base_parts)

    # --- Step 8: Generate Content ---
    try:
        if has_sources and knowledge_base:
            # Use unified pipeline for rich content (~1 min lessons)
            result = await orchestrator.process_unified_lesson(
                topic=canonical_topic,
                knowledge_base=knowledge_base
            )
        else:
            # Simple path: just text input
            combined_context = learning_memory_text or ""
            if user_id:
                user_profile = get_user_by_id(user_id)
                if user_profile and (user_profile.user_background or user_profile.major or user_profile.occupation):
                    parts = []
                    if user_profile.user_background:
                        parts.append(user_profile.user_background)
                    if user_profile.major:
                        parts.append(f"Major: {user_profile.major}")
                    if user_profile.occupation:
                        parts.append(f"Occupation: {user_profile.occupation}")
                    if parts:
                        user_bg = "USER BACKGROUND:\n" + "\n".join(parts)
                        combined_context = f"{user_bg}\n\n{combined_context}" if combined_context else user_bg
            
            result = await orchestrator.process_full_lesson(
                user_input=request.userInput,
                user_context=combined_context
            )
        
        return LessonDataResponse(**result)

    except Exception as e:
        logger.error(f"Lesson generation failed: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": f"Internal generation error: {str(e)}"}
        )

# --- Quiz Generation ---

class GenerateQuizRequest(BaseModel):
    userInput: str  # Topic to generate quiz on
    user_id: Optional[str] = None

class QuizQuestion(BaseModel):
    id: int
    question: str
    options: List[str]
    correctAnswer: int

class QuizDataResponse(BaseModel):
    questions: List[QuizQuestion]


@app.post("/generateQuiz", response_model=QuizDataResponse)
async def generate_quiz_endpoint(
    request: GenerateQuizRequest,
    current_user: Optional[UserModel] = Depends(get_optional_user),
):
    """
    Generate a personalized quiz based on topic and learning memory.
    Uses the user's quiz history to focus on weak areas.
    """
    logger.info(f"Generating quiz for topic: {request.userInput}")

    # Determine user identifier
    user_id = None
    if current_user:
        user_id = current_user.id
    
    # Retrieve Learning Memory context for personalization
    learning_memory_context = ""
    if user_id:
        learning_memory = get_learning_memory()
        learning_memory_context = learning_memory.get_relevant_memory(
            user_id, 
            request.userInput,
            include_lessons=True,
            include_quizzes=True,
        )
        logger.info(f"Learning memory for quiz: {len(learning_memory_context)} chars")

    # Generate quiz
    try:
        result = await orchestrator.generate_quiz(
            topic=request.userInput,
            learning_memory_context=learning_memory_context,
        )
        
        questions = result.get("questions", [])
        if not questions:
            raise HTTPException(status_code=500, detail="No quiz questions generated")
        
        return QuizDataResponse(questions=questions)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Quiz generation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Quiz generation failed: {str(e)}"
        )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": f"Internal server error: {str(exc)}"},
        headers={"Access-Control-Allow-Origin": "*"}
    )
