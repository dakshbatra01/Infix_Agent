"""
AutoStream Assistant — FastAPI Server
────────────────────────────────────────────────────────────────────────────
Exposes:
  POST /api/chat            → invoke the agent for a session
  GET  /api/session/{id}    → inspect current session state
  GET  /api/leads           → list all captured leads (debug)
  GET  /                    → serve the premium chat UI

Memory: LangGraph MemorySaver (in-process) keyed by session_id.
Each unique session_id gets its own isolated conversation thread.
"""
from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel

from agent.graph import create_graph
from agent.tools import get_all_leads

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# App + graph initialisation
# ──────────────────────────────────────────────────────────────────────────────

app = FastAPI(title="AutoStream Assistant API", version="1.0.0")

_memory = MemorySaver()
_graph  = create_graph(checkpointer=_memory)

# ──────────────────────────────────────────────────────────────────────────────
# Request / Response models
# ──────────────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    session_id: Optional[str] = None   # auto-generated if not provided
    message: str


class ChatResponse(BaseModel):
    session_id: str
    response: str
    intent: str
    fit_scores: Optional[dict] = None
    lead_captured: bool = False
    slots: dict = {}


# ──────────────────────────────────────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────────────────────────────────────

@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    session_id = req.session_id or str(uuid.uuid4())
    config     = {"configurable": {"thread_id": session_id}}

    try:
        result = _graph.invoke(
            {"messages": [HumanMessage(content=req.message)]},
            config=config,
        )
    except Exception as e:
        logger.exception("Graph invocation error")
        raise HTTPException(status_code=500, detail=str(e))

    return ChatResponse(
        session_id=session_id,
        response=result.get("response", "I'm sorry, something went wrong."),
        intent=result.get("intent", "unknown"),
        fit_scores=result.get("fit_scores"),
        lead_captured=result.get("lead_captured", False),
        slots={
            "name":     result.get("lead_name"),
            "email":    result.get("lead_email"),
            "platform": result.get("lead_platform"),
        },
    )


@app.get("/api/session/{session_id}")
async def get_session(session_id: str):
    """Return the full state snapshot for a session (debugging)."""
    config = {"configurable": {"thread_id": session_id}}
    try:
        snapshot = _graph.get_state(config)
        state    = snapshot.values if snapshot else {}
        return JSONResponse(content={
            k: v for k, v in state.items()
            if k != "messages"
        })
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/api/leads")
async def list_leads():
    """Return all leads captured this session (demo endpoint)."""
    return {"leads": get_all_leads(), "count": len(get_all_leads())}


# ──────────────────────────────────────────────────────────────────────────────
# Static UI
# ──────────────────────────────────────────────────────────────────────────────

_BASE_DIR = Path(__file__).resolve().parent.parent
_UI_DIR = _BASE_DIR / "ui"

if _UI_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(_UI_DIR)), name="static")

    @app.get("/")
    async def serve_ui():
        return FileResponse(str(_UI_DIR / "index.html"))
else:
    @app.get("/")
    async def no_ui():
        return {"message": "AutoStream Assistant API is running. UI directory not found."}


# ──────────────────────────────────────────────────────────────────────────────
# Entrypoint
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.server:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=True,
    )
