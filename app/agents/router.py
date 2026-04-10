from __future__ import annotations

from dataclasses import dataclass


ALLOWED_APPS = {"Safari", "Notes", "Calendar", "Terminal", "Finder"}


@dataclass
class ToolResult:
    ok: bool
    result: str


def execute_tool(name: str, arguments: dict) -> ToolResult:
    if name == "open_app":
        app_name = arguments.get("app_name", "")
        if app_name not in ALLOWED_APPS:
            return ToolResult(False, f"Blocked app: {app_name}")
        return ToolResult(True, f"Would open app: {app_name}")

    if name == "open_url":
        url = arguments.get("url", "")
        return ToolResult(True, f"Would open URL: {url}")

    if name == "create_note":
        title = arguments.get("title", "Untitled")
        return ToolResult(True, f"Would create note: {title}")

    if name == "clipboard_summary":
        return ToolResult(True, "Would summarize clipboard contents")

    return ToolResult(False, f"Unknown tool: {name}")
