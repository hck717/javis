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
        recent = self.store.get_recent(session_id)
        global_reminders = self.store.get_reminders(status="pending")
        prompt = build_prompt(message, memory, recent, language=language, global_reminders=global_reminders)
        model = self._select_model()
        reply = generate_reply(settings.ollama_base_url, model, prompt)
        
        # Extract reminders from reply
        self._extract_reminders(reply)
        
        reply = rewrite_reply(settings.ollama_base_url, model, reply, language)
        self.store.add_conversation(session_id, "user", message)
        self.store.add_conversation(session_id, "assistant", reply)
        return reply, [m["content"] for m in memory]

    def _extract_reminders(self, reply: str) -> None:
        import re
        # Match [REMINDER: title | detail | date]
        pattern = r"\[REMINDER:\s*([^|]+)\s*\|\s*([^|]*)\s*(?:\|([^]]*))?\]"
        matches = re.findall(pattern, reply)
        for match in matches:
            title = match[0].strip()
            detail = match[1].strip() if len(match) > 1 else ""
            remind_at = match[2].strip() if len(match) > 2 and match[2].strip() else None
            if title:
                self.store.add_reminder(title, detail, remind_at)

    def tool(self, name: str, arguments: dict) -> tuple[bool, str]:
        result = execute_tool(name, arguments)
        return result.ok, result.result
