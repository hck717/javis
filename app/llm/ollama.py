from __future__ import annotations

import requests


def available_models(base_url: str) -> list[str]:
    ensure_local_url(base_url)
    response = requests.get(f"{base_url.rstrip('/')}/api/tags", timeout=30)
    response.raise_for_status()
    data = response.json()
    return [item.get("name", "") for item in data.get("models", []) if item.get("name")]


def ensure_local_url(base_url: str) -> None:
    if not base_url.startswith(("http://localhost", "http://127.0.0.1", "http://[::1]")):
        raise RuntimeError("Remote LLM endpoints are disabled. Use local Ollama only.")


def generate_reply(base_url: str, model: str, prompt: str) -> str:
    ensure_local_url(base_url)
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
    }
    response = requests.post(f"{base_url.rstrip('/')}/api/generate", json=payload, timeout=120)
    if response.status_code == 404:
        raise RuntimeError(f"Ollama endpoint not available at {base_url}")
    response.raise_for_status()
    data = response.json()
    return data.get("response", "")


def stream_reply(base_url: str, model: str, prompt: str):
    ensure_local_url(base_url)
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": True,
    }
    response = requests.post(f"{base_url.rstrip('/')}/api/generate", json=payload, timeout=120, stream=True)
    if response.status_code == 404:
        raise RuntimeError(f"Ollama endpoint not available at {base_url}")
    response.raise_for_status()
    for line in response.iter_lines():
        if line:
            data = line.decode("utf-8")
            if data.strip() == "":
                continue
            import json
            try:
                chunk = json.loads(data)
                if "response" in chunk and chunk["response"]:
                    yield chunk["response"]
            except Exception:
                continue


def rewrite_reply(base_url: str, model: str, reply: str, language: str) -> str:
    if language != "yue":
        return reply
    prompt = (
        "Rewrite the assistant reply into natural Cantonese (粵語) using Traditional Chinese characters only. "
        "Do not use English or Simplified Chinese. Keep the meaning the same.\n\n"
        f"Reply to rewrite:\n{reply}\n\nRewritten reply:"
    )
    return generate_reply(base_url, model, prompt)
