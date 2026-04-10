from __future__ import annotations

from dataclasses import dataclass
import os

from app.agents.prompts import build_prompt
from app.agents.router import execute_tool
from app.config import settings
from app.llm.ollama import available_models, generate_reply, rewrite_reply
from app.memory.store import MemoryStore


@dataclass
class AssistantService:
    store: MemoryStore

    def _uses_local_backend(self) -> None:
        if os.environ.get("JAVIS_LOCAL_ONLY", "1") != "1":
            return
        if not settings.ollama_base_url.startswith(("http://localhost", "http://127.0.0.1", "http://[::1]")):
            raise RuntimeError("Local-only mode requires Ollama on localhost")

    def _select_model(self) -> str:
        preferred = settings.ollama_model
        try:
            models = available_models(settings.ollama_base_url)
        except Exception:
            return preferred
        if preferred in models:
            return preferred
        for fallback in ("qwen2.5:7b", "llama3.2:3b", "llama3.2:latest", "qwen2.5:latest"):
            if fallback in models:
                return fallback
        return models[0] if models else preferred

    def chat(self, session_id: str, message: str, language: str = "auto") -> tuple[str, list[str]]:
        self._uses_local_backend()
        memory = self.store.search(session_id, message)
        prompt = build_prompt(message, memory, language=language)
        model = self._select_model()
        reply = generate_reply(settings.ollama_base_url, model, prompt)
        reply = rewrite_reply(settings.ollama_base_url, model, reply, language)
        if language == "yue":
            reply = self._force_cantonese(reply)
        self.store.add_conversation(session_id, "user", message)
        self.store.add_conversation(session_id, "assistant", reply)
        return reply, memory

    def _force_cantonese(self, reply: str) -> str:
        return reply.replace("Hello", "你好").replace("How can I assist you today?", "我可以點樣幫你？").replace("How can I help you?", "我可以點樣幫你？").replace("What can I help you with?", "我可以點樣幫你？")

    def tool(self, name: str, arguments: dict) -> tuple[bool, str]:
        result = execute_tool(name, arguments)
        return result.ok, result.result
