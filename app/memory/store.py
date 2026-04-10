from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4
from typing import Any, cast

from sqlalchemy import create_engine, text


@dataclass
class MemoryStore:
    database_url: str
    engine: Any = None

    def __post_init__(self) -> None:
        self.engine = create_engine(self.database_url, pool_pre_ping=True)

    def init_schema(self, schema_sql: str) -> None:
        statements = [statement.strip() for statement in schema_sql.split(";") if statement.strip()]
        engine = cast(Any, self.engine)
        with engine.begin() as conn:
            for statement in statements:
                conn.execute(text(statement))

    def add_conversation(self, session_id: str, role: str, content: str) -> None:
        query = text(
            """
            insert into conversations (id, session_id, role, content)
            values (:id, :session_id, :role, :content)
            """
        )
        engine = cast(Any, self.engine)
        with engine.begin() as conn:
            conn.execute(query, {"id": str(uuid4()), "session_id": session_id, "role": role, "content": content})

    def search(self, session_id: str, query_text: str, limit: int = 5) -> list[dict]:
        query = text(
            """
            select role, content
            from conversations
            where session_id = :session_id
              and content ilike :needle
            order by created_at desc
            limit :limit
            """
        )
        needle = f"%{query_text}%"
        engine = cast(Any, self.engine)
        with engine.begin() as conn:
            rows = conn.execute(query, {"session_id": session_id, "needle": needle, "limit": limit}).all()
        return [{"role": row[0], "content": self._truncate(row[1])} for row in rows]

    def get_recent(self, session_id: str, limit: int = 6) -> list[dict]:
        query = text(
            """
            select role, content
            from conversations
            where session_id = :session_id
            order by created_at desc
            limit :limit
            """
        )
        engine = cast(Any, self.engine)
        with engine.begin() as conn:
            rows = conn.execute(query, {"session_id": session_id, "limit": limit}).all()
        result = [{"role": row[0], "content": row[1]} for row in rows]
        result.reverse()
        return result

    def _truncate(self, text: str, max_len: int = 120) -> str:
        if len(text) <= max_len:
            return text
        return text[:max_len].rsplit(" ", 1)[0] + "..."

    def list_memories(self, session_id: str, limit: int = 20) -> list[dict]:
        query = text(
            """
            select id, role, content, created_at
            from conversations
            where session_id = :session_id
            order by created_at desc
            limit :limit
            """
        )
        engine = cast(Any, self.engine)
        with engine.begin() as conn:
            rows = conn.execute(query, {"session_id": session_id, "limit": limit}).all()
        return [{"id": str(row[0]), "role": row[1], "content": row[2], "created_at": str(row[3])} for row in rows]

    def add_reminder(self, title: str, detail: str = "", remind_at: str | None = None) -> str:
        reminder_id = str(uuid4())
        query = text(
            """
            insert into reminders (id, title, detail, remind_at)
            values (:id, :title, :detail, :remind_at)
            """
        )
        engine = cast(Any, self.engine)
        with engine.begin() as conn:
            conn.execute(query, {"id": reminder_id, "title": title, "detail": detail, "remind_at": remind_at})
        return reminder_id

    def get_reminders(self, status: str = "pending", limit: int = 20) -> list[dict]:
        query = text(
            """
            select id, title, detail, remind_at, status, created_at
            from reminders
            where status = :status
            order by remind_at nulls first, created_at desc
            limit :limit
            """
        )
        engine = cast(Any, self.engine)
        with engine.begin() as conn:
            rows = conn.execute(query, {"status": status, "limit": limit}).all()
        return [{"id": str(row[0]), "title": row[1], "detail": row[2], "remind_at": str(row[3]) if row[3] else None, "status": row[4], "created_at": str(row[5])} for row in rows]

    def complete_reminder(self, reminder_id: str) -> None:
        query = text("update reminders set status = 'completed' where id = :id")
        engine = cast(Any, self.engine)
        with engine.begin() as conn:
            conn.execute(query, {"id": reminder_id})
