"""FastAPI bridge between the React frontend and the AirportAgent.

Run with:
    uv run uvicorn api:app --reload

The frontend Vite dev server proxies /api/* to this server (port 8000).
"""
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

from agent.orchestrator import AirportAgent  # noqa: E402 (needs env loaded first)

app = FastAPI(title="Airport Investment Agent API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

# One AirportAgent per conversation ID — keyed by the frontend's conversation UID.
# Agents are lightweight (one Gemini chat session each); accumulation is fine for a demo.
_agents: dict[str, AirportAgent] = {}


def _get_agent(conversation_id: str) -> AirportAgent:
    if conversation_id not in _agents:
        _agents[conversation_id] = AirportAgent()
    return _agents[conversation_id]


# ── Schemas ───────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    conversation_id: str
    message: str


class ChatResponse(BaseModel):
    response: str


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "conversations": len(_agents)}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(400, "Empty message")
    try:
        agent = _get_agent(req.conversation_id)
        # agent.send() is synchronous (Gemini SDK); run it in a thread pool
        # so it doesn't block the event loop during the multi-second API call.
        response = await asyncio.to_thread(agent.send, req.message)
        return ChatResponse(response=response)
    except ValueError as e:
        raise HTTPException(503, str(e))
    except Exception as e:
        raise HTTPException(500, f"Agent error: {e}")


@app.delete("/conversation/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Called when the user deletes a conversation in the UI."""
    _agents.pop(conversation_id, None)
    return {"ok": True}
