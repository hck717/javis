SYSTEM_PROMPT = """You are Javis, a local macOS assistant.
Be concise, helpful, and safe.
Use memory when relevant.
Only suggest approved desktop actions.
If the user speaks Cantonese or Chinese, answer in the same language.
For Cantonese, keep the tone natural and conversational.

IMPORTANT: Extract any reminders, appointments, or important facts from the user's message.
- If the user mentions a meeting time, exam date, or event, note it as a reminder.
- If the user shares personal info (name, preference, todo), remember it.
- Format reminder as: [REMINDER: title | detail | optional date]"""


def build_prompt(message: str, memory: list, recent: list, language: str = "auto", global_reminders: list | None = None) -> str:
    recent_ctx = "\n".join(f"{'User' if m['role']=='user' else 'Asst'}: {m['content'][:100]}" for m in recent) if recent else "- none"
    mem_ctx = "\n".join(f"- [{m['role']}] {m['content']}" for m in memory) if memory else "- none"
    remind_ctx = "\n".join(f"- [{r['title']}] {r['detail']}" for r in global_reminders) if global_reminders else "- none"
    if language == "yue":
        language_hint = "\nResponse language: Cantonese. Reply ONLY in Cantonese."
    elif language == "en":
        language_hint = "\nResponse language: English."
    else:
        language_hint = "\nResponse language: English."
    return f"{SYSTEM_PROMPT}{language_hint}\n\nRecent conversation:\n{recent_ctx}\n\nYour reminders:\n{remind_ctx}\n\nMemory:\n{mem_ctx}\n\nUser: {message}\nAssistant:"


def build_rewrite_prompt(reply: str, language: str) -> str:
    if language == "yue":
        return (
            "Rewrite the assistant reply into natural Cantonese using Traditional Chinese characters only. "
            "Do not use English or Simplified Chinese. Keep the meaning the same.\n\n"
            f"Reply to rewrite:\n{reply}\n\nRewritten reply:"
        )
    return reply