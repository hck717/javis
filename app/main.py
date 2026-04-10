from __future__ import annotations

from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI, HTTPException

from app.config import settings
from app.memory.store import MemoryStore
from app.schemas import ChatRequest, ChatResponse, ToolRequest, ToolResponse, VoiceResponseRequest
from app.service import AssistantService


@asynccontextmanager
async def lifespan(app: FastAPI):
    from pathlib import Path
    schema_sql = Path(__file__).with_name("memory").joinpath("schema.sql").read_text(encoding="utf-8")
    store.init_schema(schema_sql)
    yield


app = FastAPI(title="Javis", version="0.1.0", lifespan=lifespan)
store = MemoryStore(settings.database_url)
service = AssistantService(store)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "assistant": settings.assistant_name}


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    try:
        reply, memory = service.chat(payload.session_id, payload.message)
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=503, detail=f"LLM unavailable: {exc}") from exc
    return ChatResponse(session_id=payload.session_id, reply=reply, memory=memory)


@app.post("/voice/respond", response_model=ChatResponse)
def voice_respond(payload: VoiceResponseRequest) -> ChatResponse:
    return chat(ChatRequest(session_id=payload.session_id, message=payload.transcript))


@app.get("/memory/search")
def memory_search(session_id: str, q: str) -> dict[str, list[str]]:
    return {"results": store.search(session_id, q)}


@app.post("/tools/execute", response_model=ToolResponse)
def tools_execute(payload: ToolRequest) -> ToolResponse:
    ok, result = service.tool(payload.name, payload.arguments)
    return ToolResponse(ok=ok, result=result)


def main() -> None:
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
