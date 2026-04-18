"""FastAPI server for Lamoda support bot."""

import os
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .knowledge import get_store, load_faq
from .agent import chat


# In-memory session store (for demo; use Redis in production)
sessions: dict[str, list[dict]] = {}

# ChromaDB collection (initialized on startup)
faq_collection = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load FAQ into ChromaDB on startup."""
    global faq_collection
    faq_collection = get_store()
    count = load_faq(faq_collection)
    print(f"FAQ loaded: {count} items in knowledge base")
    yield


app = FastAPI(
    title="Lamoda Support Bot",
    description="AI-powered customer support agent for Lamoda (demo)",
    version="1.0.0",
    lifespan=lifespan,
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(
        default=None,
        description="Session ID for conversation continuity. If not provided, a new session is created.",
    )


class ChatResponse(BaseModel):
    response: str
    session_id: str
    latency_ms: float


class HealthResponse(BaseModel):
    status: str
    faq_count: int
    active_sessions: int


@app.get("/api/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        faq_count=faq_collection.count() if faq_collection else 0,
        active_sessions=len(sessions),
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    if faq_collection is None:
        raise HTTPException(status_code=503, detail="Knowledge base not loaded")

    # Get or create session
    session_id = req.session_id or str(uuid.uuid4())
    history = sessions.get(session_id, [])

    # Process message
    start = time.time()
    try:
        response_text, updated_history = chat(
            user_message=req.message,
            conversation_history=history,
            faq_collection=faq_collection,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    latency_ms = (time.time() - start) * 1000

    # Save session (keep last 20 messages to prevent memory bloat)
    sessions[session_id] = updated_history[-40:]

    # Cleanup old sessions (simple LRU: max 1000 sessions)
    if len(sessions) > 1000:
        oldest_key = next(iter(sessions))
        del sessions[oldest_key]

    return ChatResponse(
        response=response_text,
        session_id=session_id,
        latency_ms=round(latency_ms, 1),
    )


@app.get("/")
async def root():
    return {
        "name": "Lamoda Support Bot",
        "version": "1.0.0",
        "endpoints": {
            "chat": "POST /api/chat",
            "health": "GET /api/health",
        },
    }
