from __future__ import annotations

import re
import subprocess
import webbrowser
import requests
from urllib.parse import quote
from dataclasses import dataclass


ALLOWED_APPS = {"Safari", "Notes", "Calendar", "Terminal", "Finder", "Messages", "Mail", "Preview", "TextEdit", "VS Code"}


@dataclass
class ToolResult:
    ok: bool
    result: str


def execute_tool(name: str, arguments: dict) -> ToolResult:
    if name == "open_app":
        app_name = arguments.get("app_name", "")
        if app_name not in ALLOWED_APPS:
            return ToolResult(False, f"App not allowed: {app_name}. Allowed: {', '.join(ALLOWED_APPS)}")
        try:
            subprocess.run(["open", "-a", app_name], check=True, capture_output=True, text=True)
            return ToolResult(True, f"Opened {app_name}")
        except subprocess.CalledProcessError as e:
            return ToolResult(False, f"Failed to open {app_name}: {e.stderr}")

    if name == "open_url":
        url = arguments.get("url", "")
        if not url.startswith(("http://", "https://")):
            return ToolResult(False, f"Invalid URL: {url}")
        try:
            webbrowser.open(url)
            return ToolResult(True, f"Opened {url}")
        except Exception as e:
            return ToolResult(False, f"Failed to open URL: {e}")

    if name == "create_note":
        title = arguments.get("title", "Javis Note")
        body = arguments.get("body", "")
        script = f'tell app "Notes" to activate\nmake new note with properties {{name:"{title}", body:"{body}"}}'
        try:
            subprocess.run(["osascript", "-e", script], check=True, capture_output=True, text=True)
            return ToolResult(True, f"Created note: {title}")
        except subprocess.CalledProcessError as e:
            return ToolResult(False, f"Failed to create note: {e.stderr}")

    if name == "clipboard_summary":
        try:
            result = subprocess.run(["pbpaste"], capture_output=True, text=True, check=True)
            text = result.stdout.strip()[:500] if result.stdout else "(empty)"
            return ToolResult(True, f"Clipboard: {text}")
        except subprocess.CalledProcessError as e:
            return ToolResult(False, f"Failed to read clipboard: {e.stderr}")

    if name == "web_search":
        return web_search_tool(arguments.get("query", ""))

    return ToolResult(False, f"Unknown tool: {name}")


def web_search_tool(query: str) -> ToolResult:
    if not query:
        return ToolResult(False, "No search query provided")
    try:
        url = f"https://duckduckgo.com/html/?q={quote(query)}"
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        titles = re.findall(r'class="result__snippet[^>]*>([^<]+)', resp.text)[:3]
        if titles:
            return ToolResult(True, "\n".join(f"- {t[:200]}" for t in titles))
        return ToolResult(True, "No results found")
    except Exception as e:
        return ToolResult(False, f"Search failed: {e}")