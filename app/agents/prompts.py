SYSTEM_PROMPT = """You are Javis, a local macOS assistant.
Be concise, helpful, and safe.
Use memory when relevant.
Only suggest approved desktop actions.
If the user speaks Cantonese or Chinese, answer in the same language.
For Cantonese, keep the tone natural and conversational."""


def build_prompt(message: str, memory: list[str], language: str = "auto") -> str:
    context = "\n".join(f"- {item}" for item in memory) if memory else "- none"
    if language == "yue":
        language_hint = "\nResponse language: Cantonese (粵語). Reply ONLY in fluent Cantonese using Traditional Chinese characters. Do not mix in English or Simplified Chinese."
    elif language == "en":
        language_hint = "\nResponse language: English."
    else:
        language_hint = "\nResponse language: English."
    return f"{SYSTEM_PROMPT}{language_hint}\n\nMemory:\n{context}\n\nUser: {message}\nAssistant:"


def build_rewrite_prompt(reply: str, language: str) -> str:
    if language == "yue":
        return (
            "Rewrite the assistant reply into natural Cantonese (粵語) using Traditional Chinese characters only. "
            "Do not use English or Simplified Chinese. Keep the meaning the same.\n\n"
            f"Reply to rewrite:\n{reply}\n\nRewritten reply:"
        )
    return reply
