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

    def search(self, session_id: str, query_text: str, limit: int = 5) -> list[str]:
        query = text(
            """
            select content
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
        return [row[0] for row in rows]
