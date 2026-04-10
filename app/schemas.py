from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(default="default")
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    memory: list[str] = Field(default_factory=list)


class VoiceResponseRequest(BaseModel):
    session_id: str = Field(default="default")
    transcript: str


class ToolRequest(BaseModel):
    name: str
    arguments: dict = Field(default_factory=dict)


class ToolResponse(BaseModel):
    ok: bool
    result: str
