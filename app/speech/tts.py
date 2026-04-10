from __future__ import annotations

import logging
import os
import shutil
import subprocess
import tempfile


def _mac_voice_for_language(language: str) -> str | None:
    if language == "yue":
        voice = os.environ.get("JAVIS_MAC_VOICE", "Sinji")
        try:
            available = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, check=True).stdout
        except Exception as e:
            logging.warning(f"Failed to get voice list: {e}")
            available = ""
        if voice in available:
            return voice
        for fallback in ["Meijia", "Tingting", "Sinji"]:
            if fallback in available:
                logging.info(f"Using fallback voice: {fallback}")
                return fallback
        return voice if voice in available else None
    if language == "en":
        return os.environ.get("JAVIS_MAC_VOICE_EN", "Eddy (English (US))")
    return None


def speak_text(text: str, language: str = "auto") -> str:
    # Priority 1: Piper TTS
    piper = shutil.which("piper")
    piper_model = os.environ.get("PIPER_MODEL_YUE") if language == "yue" else os.environ.get("PIPER_MODEL")
    if piper and piper_model:
        logging.info(f"Using Piper TTS with model: {piper_model}")
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as audio_file:
            subprocess.run([piper, "--model", piper_model, "--output_file", audio_file.name], input=text.encode(), check=True)
            player = shutil.which("afplay") or shutil.which("ffplay")
            if player:
                subprocess.Popen([player, audio_file.name])
        return text

    # Priority 2: macOS say with voice (run synchronously to ensure it works)
    voice = _mac_voice_for_language(language)
    if voice:
        logging.info(f"Speaking with macOS voice: {voice}, text: {text[:30]}...")
        result = subprocess.run(["say", "-v", voice, text], capture_output=True, text=True, check=False)
        if result.returncode != 0:
            logging.warning(f"say failed: {result.stderr}")
        elif result.stderr:
            logging.warning(f"say stderr: {result.stderr}")
        return text

    # Priority 3: pyttsx3 fallback
    if os.environ.get("JAVIS_ENABLE_PYTTSX3", "1") == "1":
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            logging.warning(f"pyttsx3 failed: {e}")
    return text
