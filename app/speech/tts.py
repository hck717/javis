from __future__ import annotations

import os
import shutil
import subprocess
import tempfile


def _mac_voice_for_language(language: str) -> str | None:
    if language == "yue":
        return os.environ.get("JAVIS_MAC_VOICE", "Sinji")
    if language == "en":
        return os.environ.get("JAVIS_MAC_VOICE_EN", "Eddy (English (US))")
    return None


def speak_text(text: str, language: str = "auto") -> str:
    piper = shutil.which("piper")
    model = os.environ.get("PIPER_MODEL")
    if piper and model:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as audio_file:
            subprocess.run([piper, "--model", model, "--output_file", audio_file.name], input=text.encode(), check=True)
            player = shutil.which("afplay") or shutil.which("ffplay")
            if player:
                subprocess.Popen([player, audio_file.name])
        return text

    voice = _mac_voice_for_language(language)
    if voice:
        subprocess.Popen(["say", "-v", voice, text])
        return text

    if os.environ.get("JAVIS_ENABLE_PYTTSX3", "1") == "1":
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass
    return text
